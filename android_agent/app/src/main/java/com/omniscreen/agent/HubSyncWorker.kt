package com.omniscreen.agent

import android.content.Context
import android.net.wifi.WifiManager
import android.os.Build
import android.provider.Settings
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.ConnectException
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.NetworkInterface
import java.net.NoRouteToHostException
import java.net.Socket
import java.net.SocketTimeoutException
import java.net.URL
import java.net.UnknownHostException
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale
import java.util.UUID
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference

data class SyncResult(
    val success: Boolean,
    val message: String,
    val sessionsCount: Int = 0,
    val totalSeconds: Double = 0.0,
    val realityJson: JSONObject? = null,
    val resolvedHost: String? = null,
    val reachable: Boolean = true
)

object HubSyncWorker {

    fun getDeviceType(context: Context): String {
        return if (SmartTvHelper.isTelevision(context)) "tv" else "android"
    }

    fun getOrGenerateStableDeviceId(context: Context): String {
        val isTv = SmartTvHelper.isTelevision(context)
        val prefKey = if (isTv) "stable_tv_device_id" else "stable_device_id"
        val prefix = if (isTv) "tv_" else "android_"
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        var deviceId = prefs.getString(prefKey, null)
        if (deviceId.isNullOrEmpty()) {
            val androidId = Settings.Secure.getString(context.contentResolver, Settings.Secure.ANDROID_ID) ?: ""
            deviceId = if (androidId.isNotEmpty()) {
                "$prefix${androidId.take(8)}"
            } else {
                "$prefix${UUID.randomUUID().toString().take(8)}"
            }
            prefs.edit().putString(prefKey, deviceId).apply()
        }
        return deviceId
    }

    fun getResolvedDeviceName(context: Context): String {
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        val customName = prefs.getString("custom_device_name", "")?.trim()
        if (!customName.isNullOrEmpty()) {
            return customName
        }

        val isTv = SmartTvHelper.isTelevision(context)
        val systemName = try {
            Settings.Global.getString(context.contentResolver, "device_name")
        } catch (e: Exception) {
            null
        }

        if (!systemName.isNullOrEmpty() && !systemName.startsWith("SM-", ignoreCase = true)) {
            return systemName
        }

        if (isTv) {
            return "Android TV"
        }

        val manufacturer = Build.MANUFACTURER?.replaceFirstChar {
            if (it.isLowerCase()) it.titlecase() else it.toString()
        } ?: "Android"
        return if (manufacturer.equals("samsung", ignoreCase = true)) {
            "Galaxy Phone"
        } else {
            "$manufacturer Phone"
        }
    }

    fun normalizeHostPort(raw: String): String {
        var clean = raw.trim()
            .removePrefix("http://")
            .removePrefix("https://")
            .substringBefore("/")
            .trim()
        if (clean.isNotEmpty() && !clean.contains(":")) {
            clean = "$clean:8765"
        }
        return clean
    }

    /**
     * Checks whether an active OmniScreen Reality Hub is reachable at rawHostPort.
     * Returns the PC's friendly display name (e.g. "PC (mamba)" or custom name) on success, or null if unreachable.
     */
    fun fetchHubPcName(rawHostPort: String, timeoutMs: Int = 700): String? {
        val cleanHost = normalizeHostPort(rawHostPort)
        if (cleanHost.isEmpty()) return null
        var conn: HttpURLConnection? = null
        return try {
            val url = URL("http://$cleanHost/api/status")
            conn = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = timeoutMs
                readTimeout = timeoutMs
                setRequestProperty("Accept", "application/json")
            }
            if (conn.responseCode == 200) {
                val body = BufferedReader(InputStreamReader(conn.inputStream)).use { it.readText() }
                if (body.contains("OmniScreen Reality Hub")) {
                    val json = JSONObject(body)
                    val pcName = json.optString("pc_name", "").trim()
                    if (pcName.isNotEmpty()) pcName else "PC Hub"
                } else {
                    null
                }
            } else {
                null
            }
        } catch (e: Exception) {
            null
        } finally {
            conn?.disconnect()
        }
    }

    fun getTodayDateString(): String {
        return SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())
    }

    /**
     * Returns the last on-demand synced Combined Reality snapshot ONLY if it belongs to today.
     * Prevents stale previous-day numbers from displaying on a new morning before syncing.
     */
    fun getCachedRealityForToday(context: Context): Pair<JSONObject, Long>? {
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        val raw = prefs.getString("last_reality_json", null) ?: return null
        val syncTs = prefs.getLong("last_reality_sync_ts", 0L)
        return try {
            val obj = JSONObject(raw)
            val dateStr = obj.optString("date", "")
            if (dateStr == getTodayDateString()) {
                Pair(obj, syncTs)
            } else {
                null
            }
        } catch (e: Exception) {
            null
        }
    }

    private const val PREF_COMPLETED_PAST_DAYS = "completed_past_days"
    private const val MAX_BACKFILL_DAYS = 6

    private fun getDayBoundsAndKey(daysAgo: Int): Triple<Long, Long, String> {
        val cal = Calendar.getInstance().apply {
            set(Calendar.HOUR_OF_DAY, 0)
            set(Calendar.MINUTE, 0)
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
            add(Calendar.DAY_OF_YEAR, -daysAgo)
        }
        val startMs = cal.timeInMillis
        val key = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date(startMs))
        cal.add(Calendar.DAY_OF_YEAR, 1)
        val endMs = cal.timeInMillis
        return Triple(startMs, endMs, key)
    }

    private fun postDaySync(
        context: Context,
        endpoint: String,
        deviceId: String,
        deviceName: String,
        replaceDayStartSec: Double,
        intervals: List<SessionInterval>,
        cacheTodayReality: Boolean
    ): SyncResult {
        val totalDurationSeconds = UsageExtractor.calculateMergedSeconds(intervals)
        var conn: HttpURLConnection? = null
        try {
            val rootJson = JSONObject().apply {
                put("device_id", deviceId)
                put("device_name", deviceName)
                put("device_type", getDeviceType(context))
                put("replace_day_start_ts", replaceDayStartSec)

                val sessionsArray = JSONArray()
                for (item in intervals) {
                    val sObj = JSONObject().apply {
                        put("start_ts", item.startTs)
                        put("end_ts", item.endTs)
                        put("app_name", item.appName)
                        put("category", item.category)
                    }
                    sessionsArray.put(sObj)
                }
                put("sessions", sessionsArray)
            }

            val url = URL(endpoint)
            conn = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 2000
                readTimeout = 6000
                doOutput = true
                doInput = true
                setRequestProperty("Content-Type", "application/json")
                setRequestProperty("Accept", "application/json")
            }

            OutputStreamWriter(conn.outputStream, "UTF-8").use { writer ->
                writer.write(rootJson.toString())
                writer.flush()
            }

            val responseCode = conn.responseCode
            return if (responseCode == 200) {
                val responseBody = try {
                    BufferedReader(InputStreamReader(conn.inputStream)).use { it.readText() }
                } catch (e: Exception) {
                    ""
                }

                val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
                var pcName = prefs.getString("hub_pc_name", "")?.trim().orEmpty()
                var realityObj: JSONObject? = null

                if (responseBody.isNotEmpty()) {
                    try {
                        val respJson = JSONObject(responseBody)
                        val serverPcName = respJson.optString("pc_name", "").trim()
                        if (serverPcName.isNotEmpty()) {
                            pcName = serverPcName
                            prefs.edit().putString("hub_pc_name", serverPcName).apply()
                        }
                        if (cacheTodayReality) {
                            val rObj = respJson.optJSONObject("reality")
                            if (rObj != null) {
                                realityObj = rObj
                                prefs.edit()
                                    .putString("last_reality_json", rObj.toString())
                                    .putLong("last_reality_sync_ts", System.currentTimeMillis())
                                    .apply()
                            }
                        }
                    } catch (_: Exception) {
                        // Ignore optional response parse errors; sync itself succeeded
                    }
                }

                val displayPc = pcName.ifEmpty { "your PC" }
                val totalMins = Math.round(totalDurationSeconds / 60.0).toInt()
                val hours = totalMins / 60
                val mins = totalMins % 60
                val formatted = if (hours > 0) "${hours}h ${mins}m" else "${mins}m"
                SyncResult(
                    success = true,
                    message = "Synced $formatted with $displayPc.",
                    sessionsCount = intervals.size,
                    totalSeconds = totalDurationSeconds,
                    realityJson = realityObj
                )
            } else {
                SyncResult(false, "PC Hub responded with error code $responseCode. Please restart OmniScreen on your PC.")
            }
        } catch (e: SocketTimeoutException) {
            return SyncResult(
                false,
                "Could not reach PC Hub at $endpoint. Confirm OmniScreen is open on your PC and both devices share the same Wi-Fi.",
                reachable = false
            )
        } catch (e: ConnectException) {
            return SyncResult(
                false,
                "PC Hub is not accepting connections. Start OmniScreen on your PC and try again.",
                reachable = false
            )
        } catch (e: NoRouteToHostException) {
            return SyncResult(
                false,
                "PC is not on your current Wi-Fi network. Tap Auto-Detect PC Hub to refresh.",
                reachable = false
            )
        } catch (e: UnknownHostException) {
            return SyncResult(
                false,
                "Invalid PC address. Tap Auto-Detect PC Hub or scan the QR code from your PC.",
                reachable = false
            )
        } catch (e: Exception) {
            return SyncResult(
                false,
                "Could not connect to PC Hub. Ensure OmniScreen is running on your PC and try again.",
                reachable = false
            )
        } finally {
            conn?.disconnect()
        }
    }

    fun syncWithHub(context: Context, rawHubAddress: String): SyncResult {
        val cleanHost = normalizeHostPort(rawHubAddress)
        if (cleanHost.isEmpty()) {
            return SyncResult(false, "Enter your PC Hub address or tap Auto-Detect PC Hub.")
        }

        val endpoint = "http://$cleanHost/api/sync"
        val deviceId = getOrGenerateStableDeviceId(context)
        val deviceName = getResolvedDeviceName(context)
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        val completedDays = (prefs.getStringSet(PREF_COMPLETED_PAST_DAYS, emptySet()) ?: emptySet())
            .toMutableSet()

        // Chronological backfill (oldest -> yesterday) catches missed weekend/travel days
        // and late-night post-sync phone hours cleanly without touching older finalized days.
        var backfilledCount = 0
        for (daysAgo in MAX_BACKFILL_DAYS downTo 1) {
            val (dayStartMs, dayEndMs, dayKey) = getDayBoundsAndKey(daysAgo)
            if (dayKey in completedDays) continue

            val (dayIntervals, _) = UsageExtractor.extractUsageRange(context, dayStartMs, dayEndMs)
            if (dayIntervals.isNotEmpty()) {
                val pastRes = postDaySync(
                    context = context,
                    endpoint = endpoint,
                    deviceId = deviceId,
                    deviceName = deviceName,
                    replaceDayStartSec = dayStartMs / 1000.0,
                    intervals = dayIntervals,
                    cacheTodayReality = false
                )
                if (!pastRes.success) {
                    return pastRes
                }
                backfilledCount++
            }
            if (dayIntervals.isNotEmpty() || AutoSyncJobService.hasUsageStatsPermission(context)) {
                completedDays.add(dayKey)
                val trimmed = completedDays.sorted().takeLast(14).toSet()
                prefs.edit().putStringSet(PREF_COMPLETED_PAST_DAYS, trimmed).apply()
            }
        }

        SmartTvHelper.pullHubTvIfUnset(context, cleanHost)
        val syncedTvSec = SmartTvHelper.syncBufferedTvSessions(context, cleanHost)

        val (todayIntervals, _) = UsageExtractor.extractTodayUsage(context)
        val startOfDaySeconds = UsageExtractor.getStartOfDayMs() / 1000.0
        val todayResult = postDaySync(
            context = context,
            endpoint = endpoint,
            deviceId = deviceId,
            deviceName = deviceName,
            replaceDayStartSec = startOfDaySeconds,
            intervals = todayIntervals,
            cacheTodayReality = true
        )
        if (todayResult.success) {
            val extras = mutableListOf<String>()
            if (backfilledCount > 0) {
                val dayLabel = if (backfilledCount == 1) "1 past day" else "$backfilledCount past days"
                extras.add("+$dayLabel synced")
            }
            if (syncedTvSec >= 30.0) {
                val tvMins = Math.round(syncedTvSec / 60.0).toInt()
                extras.add("+${tvMins}m TV synced")
            }
            if (extras.isNotEmpty()) {
                return todayResult.copy(message = "${todayResult.message} (${extras.joinToString(", ")})")
            }
        }
        return todayResult
    }

    /**
     * Syncs with the configured PC Hub and automatically falls back to LAN discovery
     * when the saved address is empty or stale (e.g., after a Windows DHCP IP change).
     */
    fun syncWithHubOrRediscover(
        context: Context,
        rawHubAddress: String,
        allowRediscover: Boolean = true
    ): SyncResult {
        val cleanHost = normalizeHostPort(rawHubAddress)
        if (cleanHost.isNotEmpty()) {
            val initial = syncWithHub(context, cleanHost)
            if (initial.success || initial.reachable || !allowRediscover) {
                return initial.copy(resolvedHost = cleanHost)
            }
        } else if (!allowRediscover) {
            return SyncResult(false, "Enter your PC Hub address or tap Auto-Detect PC Hub.", reachable = false)
        }

        val discovered = discoverPcHubOnLan(context, cleanHost)
        if (discovered != null) {
            val (newHost, pcName) = discovered
            val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
            prefs.edit()
                .putString("hub_address", newHost)
                .putString("hub_pc_name", pcName)
                .apply()
            if (newHost != cleanHost) {
                val retried = syncWithHub(context, newHost)
                return retried.copy(resolvedHost = newHost)
            }
        }

        return if (cleanHost.isNotEmpty()) {
            SyncResult(
                false,
                "Could not reach OmniScreen on Wi-Fi (last IP: $cleanHost). Confirm OmniScreen is running on your PC and both devices share the same Wi-Fi.",
                resolvedHost = cleanHost,
                reachable = false
            )
        } else {
            SyncResult(
                false,
                "No PC Hub found on this Wi-Fi. Confirm OmniScreen is open on your PC, then retry or scan the QR code.",
                reachable = false
            )
        }
    }

    private fun collectLocalIpv4Interfaces(): Pair<List<String>, List<InetAddress>> {
        val localIps = mutableListOf<String>()
        val broadcasts = mutableListOf<InetAddress>()
        try {
            val interfaces = NetworkInterface.getNetworkInterfaces() ?: return Pair(localIps, broadcasts)
            for (nif in interfaces) {
                if (!nif.isUp || nif.isLoopback) continue
                for (ia in nif.interfaceAddresses) {
                    val addr = ia.address
                    if (addr is Inet4Address && !addr.isLoopbackAddress) {
                        val ip = addr.hostAddress ?: continue
                        if (isPrivateLanIp(ip)) {
                            localIps.add(ip)
                            ia.broadcast?.let { broadcasts.add(it) }
                        }
                    }
                }
            }
        } catch (_: Exception) {
            // Ignore interface enumeration errors
        }
        return Pair(localIps, broadcasts)
    }

    private fun isPrivateLanIp(ip: String): Boolean {
        return ip.startsWith("192.168.") || ip.startsWith("10.") ||
            (ip.startsWith("172.") && (ip.split(".").getOrNull(1)?.toIntOrNull() in 16..31))
    }

    /**
     * 2-Stage PC Hub Discovery:
     *   0. Fast check of currently saved/entered address (<500ms).
     *   1. UDP broadcast across all Wi-Fi + Hotspot subnet broadcast addresses AND 255.255.255.255.
     *   2. Parallel TCP port 8765 sweep on local /24 subnet (succeeds even when Windows Firewall blocks UDP 8766).
     */
    fun discoverPcHubOnLan(context: Context, savedCandidate: String): Pair<String, String>? {
        val normalizedSaved = normalizeHostPort(savedCandidate)
        if (normalizedSaved.isNotEmpty()) {
            val pcName = fetchHubPcName(normalizedSaved, 500)
            if (pcName != null) {
                return Pair(normalizedSaved, pcName)
            }
        }

        val (localIps, broadcasts) = collectLocalIpv4Interfaces()

        val udpResult = probeViaUdp(context.applicationContext, broadcasts)
        if (udpResult != null) {
            val pcName = fetchHubPcName(udpResult.first, 600) ?: udpResult.second
            return Pair(udpResult.first, pcName)
        }

        return probeViaSubnetTcpSweep(localIps)
    }

    private fun probeViaUdp(appCtx: Context, broadcasts: List<InetAddress>): Pair<String, String>? {
        var multicastLock: WifiManager.MulticastLock? = null
        var socket: DatagramSocket? = null
        try {
            val wifi = appCtx.getSystemService(Context.WIFI_SERVICE) as? WifiManager
            multicastLock = wifi?.createMulticastLock("omniscreen_discovery")?.apply {
                setReferenceCounted(true)
                acquire()
            }

            socket = DatagramSocket().apply {
                broadcast = true
                soTimeout = 1000
            }

            val targets = linkedSetOf<InetAddress>()
            targets.addAll(broadcasts)
            targets.add(InetAddress.getByName("255.255.255.255"))

            val msg = "OMNISCREEN_DISCOVER".toByteArray()
            for (target in targets) {
                try {
                    socket.send(DatagramPacket(msg, msg.size, target, 8766))
                } catch (_: Exception) {
                    // Continue probing remaining targets
                }
            }

            val buf = ByteArray(1024)
            val reply = DatagramPacket(buf, buf.size)
            socket.receive(reply)
            val text = String(reply.data, 0, reply.length).trim()

            if (text.startsWith("OMNISCREEN_OFFER|")) {
                val parts = text.split("|")
                if (parts.size >= 3) {
                    val hostPort = "${parts[1]}:${parts[2]}"
                    val fallbackName = if (parts.size >= 4 && parts[3].isNotBlank()) parts[3] else "PC Hub"
                    return Pair(hostPort, fallbackName)
                }
            }
        } catch (_: Exception) {
            // Fall through to Stage 2 TCP sweep
        } finally {
            try { socket?.close() } catch (_: Exception) {}
            try { multicastLock?.release() } catch (_: Exception) {}
        }
        return null
    }

    private fun probeViaSubnetTcpSweep(localIps: List<String>): Pair<String, String>? {
        val prefixes = localIps.mapNotNull { ip ->
            val parts = ip.split(".")
            if (parts.size == 4) "${parts[0]}.${parts[1]}.${parts[2]}." else null
        }.distinct()

        if (prefixes.isEmpty()) return null

        val found = AtomicReference<Pair<String, String>?>(null)
        val executor = Executors.newFixedThreadPool(48)

        try {
            for (prefix in prefixes) {
                for (host in 1..254) {
                    val candidateIp = "$prefix$host"
                    if (localIps.contains(candidateIp)) continue
                    executor.execute {
                        if (found.get() != null) return@execute
                        var sock: Socket? = null
                        try {
                            sock = Socket()
                            sock.connect(InetSocketAddress(candidateIp, 8765), 320)
                            sock.close()
                            val addr = "$candidateIp:8765"
                            val pcName = fetchHubPcName(addr, 600)
                            if (pcName != null) {
                                found.compareAndSet(null, Pair(addr, pcName))
                            }
                        } catch (_: Exception) {
                            // Host closed or unreachable
                        } finally {
                            try { sock?.close() } catch (_: Exception) {}
                        }
                    }
                }
            }
            executor.shutdown()
            executor.awaitTermination(3500, TimeUnit.MILLISECONDS)
        } catch (_: Exception) {
            // Timeout reached
        } finally {
            executor.shutdownNow()
        }

        return found.get()
    }
}
