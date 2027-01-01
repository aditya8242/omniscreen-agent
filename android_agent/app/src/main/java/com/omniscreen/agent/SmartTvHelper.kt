package com.omniscreen.agent

import android.app.UiModeManager
import android.content.Context
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.net.wifi.WifiManager
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.NetworkInterface
import java.net.Socket
import java.net.URL
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference
import java.util.regex.Pattern

data class DiscoveredTv(
    val ip: String,
    val name: String,
    val port: Int
)

object SmartTvHelper {

    private const val PREFS_NAME = "omniscreen_prefs"
    private const val KEY_TV_IP = "saved_tv_ip"
    private const val KEY_TV_NAME = "saved_tv_name"
    private const val KEY_TV_PORT = "saved_tv_port"
    private const val KEY_TV_BUFFER = "buffered_tv_sessions"
    private const val MAX_BUFFER_AGE_SEC = 7.0 * 86400.0

    private val COMMON_TV_PORTS = intArrayOf(8001, 8002, 3000, 3001, 8060, 8008, 8009, 7000)
    private val ROKU_POWER_REGEX = Pattern.compile("<power-mode>\\s*([^<]+?)\\s*</power-mode>", Pattern.CASE_INSENSITIVE)
    private val bufferLock = Any()

    fun isTelevision(context: Context): Boolean {
        val pm = context.packageManager
        if (pm.hasSystemFeature(PackageManager.FEATURE_LEANBACK)) {
            return true
        }
        val uiMode = context.getSystemService(Context.UI_MODE_SERVICE) as? UiModeManager
        return uiMode?.currentModeType == Configuration.UI_MODE_TYPE_TELEVISION
    }

    fun getSavedTv(context: Context): DiscoveredTv? {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val ip = prefs.getString(KEY_TV_IP, "")?.trim().orEmpty()
        if (ip.isEmpty()) return null
        val name = prefs.getString(KEY_TV_NAME, "")?.trim().orEmpty().ifEmpty { "Smart TV ($ip)" }
        val port = prefs.getInt(KEY_TV_PORT, 8001)
        return DiscoveredTv(ip = ip, name = name, port = port)
    }

    fun saveTv(context: Context, ip: String, name: String? = null, port: Int = 8001) {
        val cleanIp = ip.trim()
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        if (cleanIp.isEmpty()) {
            prefs.edit().remove(KEY_TV_IP).remove(KEY_TV_NAME).remove(KEY_TV_PORT).apply()
            return
        }
        val cleanName = name?.trim().orEmpty().ifEmpty { "Smart TV ($cleanIp)" }
        prefs.edit()
            .putString(KEY_TV_IP, cleanIp)
            .putString(KEY_TV_NAME, cleanName)
            .putInt(KEY_TV_PORT, port)
            .apply()
    }

    private fun portLabel(port: Int): String = when (port) {
        8001, 8002 -> "Samsung Smart TV"
        3000, 3001 -> "LG webOS Smart TV"
        8060 -> "Roku TV / Player"
        8008, 8009 -> "Android TV / Cast"
        7000 -> "Apple TV"
        else -> "Smart TV"
    }

    fun isTvActive(ip: String, preferredPort: Int = 8001, timeoutMs: Int = 800): Boolean {
        val ports = linkedSetOf(preferredPort)
        for (p in COMMON_TV_PORTS) ports.add(p)
        ports.add(80)

        for (port in ports) {
            if (probeSinglePortActive(ip, port, timeoutMs)) {
                return true
            }
        }
        return false
    }

    private fun probeSinglePortActive(ip: String, port: Int, timeoutMs: Int): Boolean {
        var sock: Socket? = null
        try {
            sock = Socket()
            sock.connect(InetSocketAddress(ip, port), timeoutMs)
        } catch (_: Exception) {
            return false
        } finally {
            try { sock?.close() } catch (_: Exception) {}
        }

        if (port == 8001) {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("http://$ip:8001/api/v2/").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = timeoutMs
                    readTimeout = timeoutMs
                }
                if (conn.responseCode == 200) {
                    val body = BufferedReader(InputStreamReader(conn.inputStream)).use { it.readText() }
                    val dev = JSONObject(body).optJSONObject("device")
                    val powerState = dev?.optString("PowerState", "")?.trim().orEmpty()
                    if (powerState.isNotEmpty()) {
                        return powerState.equals("active", ignoreCase = true)
                    }
                }
            } catch (_: Exception) {
                // Fall through if older Samsung doesn't expose JSON PowerState
            } finally {
                conn?.disconnect()
            }
        } else if (port == 8060) {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("http://$ip:8060/query/device-info").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = timeoutMs
                    readTimeout = timeoutMs
                }
                if (conn.responseCode == 200) {
                    val body = BufferedReader(InputStreamReader(conn.inputStream)).use { it.readText() }
                    val matcher = ROKU_POWER_REGEX.matcher(body)
                    if (matcher.find()) {
                        return matcher.group(1).orEmpty().trim().equals("PowerOn", ignoreCase = true)
                    }
                }
            } catch (_: Exception) {
                // Fall through
            } finally {
                conn?.disconnect()
            }
        }

        return true
    }

    fun discoverSmartTv(context: Context): DiscoveredTv? {
        val localIps = collectLocalLanIps()

        // Stage 1: SSDP DIAL multicast probe (finds Samsung, LG, Sony, Roku on Wi-Fi or Hotspot)
        val ssdpTv = probeSsdpDialTv(context.applicationContext)
        if (ssdpTv != null) {
            saveTv(context, ssdpTv.ip, ssdpTv.name, ssdpTv.port)
            return ssdpTv
        }

        // Stage 2: Parallel subnet sweep across TV control ports
        val prefixes = localIps.mapNotNull { ip ->
            val parts = ip.split(".")
            if (parts.size == 4) "${parts[0]}.${parts[1]}.${parts[2]}." else null
        }.distinct()
        if (prefixes.isEmpty()) return null

        val found = AtomicReference<DiscoveredTv?>(null)
        val executor = Executors.newFixedThreadPool(48)
        try {
            for (prefix in prefixes) {
                for (host in 1..254) {
                    val ip = "$prefix$host"
                    if (localIps.contains(ip)) continue
                    executor.execute {
                        if (found.get() != null) return@execute
                        for (port in COMMON_TV_PORTS) {
                            var sock: Socket? = null
                            try {
                                sock = Socket()
                                sock.connect(InetSocketAddress(ip, port), 240)
                                sock.close()
                                val tv = DiscoveredTv(ip = ip, name = "${portLabel(port)} ($ip)", port = port)
                                found.compareAndSet(null, tv)
                                return@execute
                            } catch (_: Exception) {
                                // Closed or timeout
                            } finally {
                                try { sock?.close() } catch (_: Exception) {}
                            }
                        }
                    }
                }
            }
            executor.shutdown()
            executor.awaitTermination(3800, TimeUnit.MILLISECONDS)
        } catch (_: Exception) {
            // Timeout
        } finally {
            executor.shutdownNow()
        }

        val discovered = found.get()
        if (discovered != null) {
            saveTv(context, discovered.ip, discovered.name, discovered.port)
        }
        return discovered
    }

    private fun probeSsdpDialTv(appCtx: Context): DiscoveredTv? {
        var multicastLock: WifiManager.MulticastLock? = null
        var socket: DatagramSocket? = null
        try {
            val wifi = appCtx.getSystemService(Context.WIFI_SERVICE) as? WifiManager
            multicastLock = wifi?.createMulticastLock("omniscreen_tv_ssdp")?.apply {
                setReferenceCounted(true)
                acquire()
            }
            socket = DatagramSocket().apply { soTimeout = 1400 }
            val query = (
                "M-SEARCH * HTTP/1.1\r\n" +
                    "HOST: 239.255.255.250:1900\r\n" +
                    "MAN: \"ssdp:discover\"\r\n" +
                    "MX: 1\r\n" +
                    "ST: urn:dial-multiscreen-org:service:dial:1\r\n\r\n"
                ).toByteArray(Charsets.UTF_8)
            socket.send(DatagramPacket(query, query.size, InetAddress.getByName("239.255.255.250"), 1900))
            val buf = ByteArray(2048)
            val reply = DatagramPacket(buf, buf.size)
            socket.receive(reply)
            val ip = reply.address?.hostAddress ?: return null
            if (ip.startsWith("127.")) return null
            val payload = String(reply.data, 0, reply.length).lowercase(Locale.US)
            val (label, defaultPort) = when {
                "samsung" in payload || "tizen" in payload -> "Samsung Smart TV" to 8001
                "webos" in payload || "lge" in payload -> "LG webOS Smart TV" to 3000
                "roku" in payload -> "Roku TV" to 8060
                "android" in payload || "chromecast" in payload || "google" in payload || "bravia" in payload -> "Android TV / Cast" to 8008
                else -> "Smart TV" to 8001
            }
            return DiscoveredTv(ip = ip, name = "$label ($ip)", port = defaultPort)
        } catch (_: Exception) {
            return null
        } finally {
            try { socket?.close() } catch (_: Exception) {}
            try { multicastLock?.release() } catch (_: Exception) {}
        }
    }

    private fun collectLocalLanIps(): List<String> {
        val ips = mutableListOf<String>()
        try {
            val interfaces = NetworkInterface.getNetworkInterfaces() ?: return ips
            for (nif in interfaces) {
                if (!nif.isUp || nif.isLoopback) continue
                for (ia in nif.interfaceAddresses) {
                    val addr = ia.address
                    if (addr is Inet4Address && !addr.isLoopbackAddress) {
                        val ip = addr.hostAddress ?: continue
                        if (ip.startsWith("192.168.") || ip.startsWith("10.") ||
                            (ip.startsWith("172.") && (ip.split(".").getOrNull(1)?.toIntOrNull() in 16..31))
                        ) {
                            ips.add(ip)
                        }
                    }
                }
            }
        } catch (_: Exception) {
            // Ignore
        }
        return ips
    }

    fun recordTvInterval(context: Context, ip: String, tvName: String, startSec: Double, endSec: Double) {
        if (endSec <= startSec + 4.0) return
        val devId = "tv_${ip.replace(".", "_")}"
        val nowSec = System.currentTimeMillis() / 1000.0
        synchronized(bufferLock) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            val arr = try {
                JSONArray(prefs.getString(KEY_TV_BUFFER, "[]") ?: "[]")
            } catch (_: Exception) {
                JSONArray()
            }

            val retained = JSONArray()
            var mergedLast = false
            for (i in 0 until arr.length()) {
                val obj = arr.optJSONObject(i) ?: continue
                val objEnd = obj.optDouble("end_ts", 0.0)
                if (nowSec - objEnd > MAX_BUFFER_AGE_SEC) continue
                if (i == arr.length() - 1 &&
                    obj.optString("device_id") == devId &&
                    startSec - objEnd <= 25.0
                ) {
                    obj.put("end_ts", maxOf(objEnd, endSec))
                    mergedLast = true
                }
                retained.put(obj)
            }

            if (!mergedLast) {
                retained.put(JSONObject().apply {
                    put("device_id", devId)
                    put("device_name", tvName)
                    put("start_ts", Math.round(startSec * 100.0) / 100.0)
                    put("end_ts", Math.round(endSec * 100.0) / 100.0)
                })
            }
            prefs.edit().putString(KEY_TV_BUFFER, retained.toString()).apply()
        }
    }

    fun getBufferedTotalSeconds(context: Context): Double {
        synchronized(bufferLock) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            val arr = try {
                JSONArray(prefs.getString(KEY_TV_BUFFER, "[]") ?: "[]")
            } catch (_: Exception) {
                return 0.0
            }
            var total = 0.0
            for (i in 0 until arr.length()) {
                val obj = arr.optJSONObject(i) ?: continue
                total += (obj.optDouble("end_ts", 0.0) - obj.optDouble("start_ts", 0.0)).coerceAtLeast(0.0)
            }
            return total
        }
    }

    fun syncBufferedTvSessions(context: Context, cleanHost: String): Double {
        val rawSnapshot: String
        synchronized(bufferLock) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            rawSnapshot = prefs.getString(KEY_TV_BUFFER, "[]") ?: "[]"
            if (rawSnapshot == "[]") return 0.0
        }

        val arr = try { JSONArray(rawSnapshot) } catch (_: Exception) { return 0.0 }
        if (arr.length() == 0) return 0.0

        val grouped = linkedMapOf<String, Pair<String, MutableList<JSONObject>>>()
        var syncedSeconds = 0.0
        for (i in 0 until arr.length()) {
            val obj = arr.optJSONObject(i) ?: continue
            val did = obj.optString("device_id", "")
            val dname = obj.optString("device_name", "Smart TV")
            val s = obj.optDouble("start_ts", 0.0)
            val e = obj.optDouble("end_ts", 0.0)
            if (did.isEmpty() || e <= s) continue
            syncedSeconds += (e - s)
            val entry = grouped.getOrPut(did) { Pair(dname, mutableListOf()) }
            entry.second.add(JSONObject().apply {
                put("start_ts", s)
                put("end_ts", e)
                put("app_name", "Smart TV Streaming")
                put("category", "screen_on")
            })
        }
        if (grouped.isEmpty()) return 0.0

        val syncedIds = mutableSetOf<String>()
        for ((did, pair) in grouped) {
            val payload = JSONObject().apply {
                put("device_id", did)
                put("device_name", pair.first)
                put("device_type", "tv")
                put("sessions", JSONArray(pair.second))
            }
            var conn: HttpURLConnection? = null
            try {
                conn = (URL("http://$cleanHost/api/sync").openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 2000
                    readTimeout = 4000
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json")
                }
                OutputStreamWriter(conn.outputStream, "UTF-8").use { it.write(payload.toString()) }
                if (conn.responseCode == 200) {
                    syncedIds.add(did)
                }
            } catch (_: Exception) {
                // Keep unsynced entries in buffer
            } finally {
                conn?.disconnect()
            }
        }

        if (syncedIds.isEmpty()) return 0.0
        synchronized(bufferLock) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            val current = try { JSONArray(prefs.getString(KEY_TV_BUFFER, "[]") ?: "[]") } catch (_: Exception) { JSONArray() }
            val remaining = JSONArray()
            for (i in 0 until current.length()) {
                val obj = current.optJSONObject(i) ?: continue
                if (obj.optString("device_id") !in syncedIds) {
                    remaining.put(obj)
                }
            }
            prefs.edit().putString(KEY_TV_BUFFER, remaining.toString()).apply()
        }
        return syncedSeconds
    }

    fun pullHubTvIfUnset(context: Context, cleanHost: String) {
        if (getSavedTv(context) != null) return
        var conn: HttpURLConnection? = null
        try {
            conn = (URL("http://$cleanHost/api/tv/status").openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 1000
                readTimeout = 1000
            }
            if (conn.responseCode == 200) {
                val body = BufferedReader(InputStreamReader(conn.inputStream)).use { it.readText() }
                val tvs = JSONObject(body).optJSONArray("tvs") ?: return
                if (tvs.length() > 0) {
                    val first = tvs.optJSONObject(0) ?: return
                    val ip = first.optString("ip_address", "").trim()
                    val name = first.optString("device_name", "").trim()
                    if (ip.isNotEmpty() && !ip.equals("Unknown", ignoreCase = true)) {
                        saveTv(context, ip = ip, name = name)
                    }
                }
            }
        } catch (_: Exception) {
            // Optional helper
        } finally {
            conn?.disconnect()
        }
    }
}
