package com.omniscreen.agent

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat

/**
 * On-demand foreground monitor for Smart TV watching when the PC Hub is off
 * (works on home Wi-Fi or Android phone hotspot). Automatically stops itself
 * once the TV goes into standby/unreachable state for ~60 seconds.
 */
class TvMonitorService : Service() {

    companion object {
        const val ACTION_START = "com.omniscreen.agent.ACTION_TV_MONITOR_START"
        const val ACTION_STOP = "com.omniscreen.agent.ACTION_TV_MONITOR_STOP"
        const val ACTION_STATE_CHANGED = "com.omniscreen.agent.TV_MONITOR_STATE"
        private const val CHANNEL_ID = "omniscreen_tv_monitor"
        private const val NOTIF_ID = 9503
        private const val POLL_INTERVAL_MS = 15_000L
        private const val MAX_CONSECUTIVE_MISSES = 4

        @Volatile
        var isRunning: Boolean = false
            private set

        @Volatile
        var statusLine: String = ""
            private set
    }

    @Volatile
    private var stopRequested = false
    private val wakeLockObj = Object()
    private var workerThread: Thread? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            requestStop()
            return START_NOT_STICKY
        }

        val tv = SmartTvHelper.getSavedTv(applicationContext)
        if (tv == null) {
            stopSelf()
            return START_NOT_STICKY
        }

        if (!isRunning) {
            stopRequested = false
            isRunning = true
            statusLine = "Connecting to ${tv.name}..."
            ensureChannel()
            val notif = buildNotification("Checking ${tv.name}...", "Will auto-stop when TV turns off")
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                startForeground(NOTIF_ID, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC)
            } else {
                startForeground(NOTIF_ID, notif)
            }
            broadcastState()
            startPollingLoop(tv)
        }
        return START_NOT_STICKY
    }

    private fun startPollingLoop(tv: DiscoveredTv) {
        workerThread = Thread {
            var sessionStartSec: Double? = null
            var lastSeenSec = 0.0
            var trackedSessionSec = 0.0
            var consecutiveMisses = 0

            try {
                while (!stopRequested) {
                    val nowSec = System.currentTimeMillis() / 1000.0
                    val active = SmartTvHelper.isTvActive(tv.ip, tv.port)

                    if (active) {
                        consecutiveMisses = 0
                        lastSeenSec = nowSec
                        if (sessionStartSec == null) {
                            sessionStartSec = nowSec
                            statusLine = "${tv.name} active — recording session"
                            updateNotification(tv.name, "Active • Auto-stops when TV turns off")
                            broadcastState()
                        } else {
                            val elapsed = nowSec - sessionStartSec
                            if (elapsed >= 10.0) {
                                SmartTvHelper.recordTvInterval(applicationContext, tv.ip, tv.name, sessionStartSec, nowSec)
                                trackedSessionSec += elapsed
                                sessionStartSec = nowSec
                                val mins = Math.round(trackedSessionSec / 60.0).toInt()
                                statusLine = "Recording ${tv.name} (${mins}m this session)"
                                updateNotification(tv.name, "Active (${mins}m logged) • Auto-stops when off")
                                broadcastState()
                            }
                        }
                    } else {
                        consecutiveMisses++
                        if (sessionStartSec == null && consecutiveMisses >= 2) {
                            statusLine = "${tv.name} is in standby or unreachable — monitor stopped"
                            break
                        }
                        if (sessionStartSec != null && consecutiveMisses >= MAX_CONSECUTIVE_MISSES) {
                            if (lastSeenSec > sessionStartSec + 4.0) {
                                SmartTvHelper.recordTvInterval(applicationContext, tv.ip, tv.name, sessionStartSec, lastSeenSec)
                                trackedSessionSec += (lastSeenSec - sessionStartSec)
                            }
                            sessionStartSec = null
                            val mins = Math.round(trackedSessionSec / 60.0).toInt()
                            statusLine = "${tv.name} turned off (${mins}m saved for Hub sync)"
                            break
                        }
                    }

                    synchronized(wakeLockObj) {
                        if (!stopRequested) {
                            wakeLockObj.wait(POLL_INTERVAL_MS)
                        }
                    }
                }

                // Final flush on manual Stop
                if (stopRequested && sessionStartSec != null) {
                    val endSec = maxOf(lastSeenSec, sessionStartSec)
                    if (endSec > sessionStartSec + 4.0) {
                        SmartTvHelper.recordTvInterval(applicationContext, tv.ip, tv.name, sessionStartSec, endSec)
                    }
                    statusLine = "TV monitor stopped (sessions saved locally)"
                }

                // Opportunistic immediate sync if PC Hub is online
                val prefs = getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
                val savedHub = HubSyncWorker.normalizeHostPort(prefs.getString("hub_address", "") ?: "")
                if (savedHub.isNotEmpty()) {
                    SmartTvHelper.syncBufferedTvSessions(applicationContext, savedHub)
                }
            } finally {
                isRunning = false
                broadcastState()
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
                    stopForeground(STOP_FOREGROUND_REMOVE)
                } else {
                    @Suppress("DEPRECATION")
                    stopForeground(true)
                }
                stopSelf()
            }
        }.also { it.start() }
    }

    private fun requestStop() {
        stopRequested = true
        synchronized(wakeLockObj) {
            wakeLockObj.notifyAll()
        }
    }

    override fun onDestroy() {
        requestStop()
        isRunning = false
        broadcastState()
        super.onDestroy()
    }

    private fun broadcastState() {
        val intent = Intent(ACTION_STATE_CHANGED).apply {
            setPackage(packageName)
        }
        sendBroadcast(intent)
    }

    private fun ensureChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return
            if (nm.getNotificationChannel(CHANNEL_ID) == null) {
                nm.createNotificationChannel(
                    NotificationChannel(
                        CHANNEL_ID,
                        "Smart TV Monitor",
                        NotificationManager.IMPORTANCE_LOW
                    ).apply {
                        description = "On-demand TV watch session tracking when PC Hub is off."
                    }
                )
            }
        }
    }

    private fun buildNotification(title: String, body: String): Notification {
        val openIntent = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val stopIntent = PendingIntent.getService(
            this,
            1,
            Intent(this, TvMonitorService::class.java).apply { action = ACTION_STOP },
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title)
            .setContentText(body)
            .setOngoing(true)
            .setContentIntent(openIntent)
            .addAction(0, "Stop", stopIntent)
            .build()
    }

    private fun updateNotification(title: String, body: String) {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return
        nm.notify(NOTIF_ID, buildNotification(title, body))
    }
}
