package com.omniscreen.agent

import android.app.AppOpsManager
import android.app.job.JobInfo
import android.app.job.JobParameters
import android.app.job.JobScheduler
import android.app.job.JobService
import android.content.ComponentName
import android.content.Context
import android.os.Build
import android.os.Process
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.concurrent.thread

/**
 * Periodic background Wi-Fi sync job backed by Android's built-in JobScheduler.
 * Zero extra dependencies; skips metered connections and low-battery states automatically.
 */
class AutoSyncJobService : JobService() {

    private val cancelled = AtomicBoolean(false)

    companion object {
        const val JOB_ID = 9502
        const val PREF_AUTO_SYNC = "auto_sync_wifi_enabled"
        private const val INTERVAL_MS = 15L * 60L * 1000L

        fun isEnabled(context: Context): Boolean {
            val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
            return prefs.getBoolean(PREF_AUTO_SYNC, true)
        }

        fun setEnabled(context: Context, enabled: Boolean) {
            val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
            prefs.edit().putBoolean(PREF_AUTO_SYNC, enabled).apply()
            syncSchedule(context)
        }

        fun hasUsageStatsPermission(context: Context): Boolean {
            val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as? AppOpsManager ?: return false
            val mode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                appOps.unsafeCheckOpNoThrow(
                    AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(),
                    context.packageName
                )
            } else {
                appOps.checkOpNoThrow(
                    AppOpsManager.OPSTR_GET_USAGE_STATS,
                    Process.myUid(),
                    context.packageName
                )
            }
            return mode == AppOpsManager.MODE_ALLOWED
        }

        fun syncSchedule(context: Context) {
            val appCtx = context.applicationContext
            val scheduler = appCtx.getSystemService(Context.JOB_SCHEDULER_SERVICE) as? JobScheduler ?: return
            val prefs = appCtx.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
            val savedHost = HubSyncWorker.normalizeHostPort(prefs.getString("hub_address", "") ?: "")

            if (!isEnabled(appCtx) || savedHost.isEmpty()) {
                scheduler.cancel(JOB_ID)
                return
            }

            if (scheduler.getPendingJob(JOB_ID) != null) {
                return
            }

            val jobInfo = JobInfo.Builder(JOB_ID, ComponentName(appCtx, AutoSyncJobService::class.java))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_UNMETERED)
                .setRequiresBatteryNotLow(true)
                .setPeriodic(INTERVAL_MS)
                .setPersisted(true)
                .build()

            scheduler.schedule(jobInfo)
        }
    }

    override fun onStartJob(params: JobParameters?): Boolean {
        val appCtx = applicationContext
        val prefs = appCtx.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        val savedHost = HubSyncWorker.normalizeHostPort(prefs.getString("hub_address", "") ?: "")

        if (!isEnabled(appCtx) || savedHost.isEmpty() || !hasUsageStatsPermission(appCtx)) {
            return false
        }

        cancelled.set(false)
        thread(isDaemon = true) {
            try {
                if (!cancelled.get()) {
                    WeeklyReportHelper.maybeNotifySundayWeeklyReport(appCtx)
                }
                if (!cancelled.get()) {
                    val result = HubSyncWorker.syncWithHubOrRediscover(appCtx, savedHost)
                    if (result.success && !cancelled.get()) {
                        OmniScreenWidgetProvider.refreshAllWidgets(appCtx)
                    }
                }
            } catch (_: Exception) {
                // Silent retry on next periodic Wi-Fi window
            } finally {
                params?.let { jobFinished(it, false) }
            }
        }
        return true
    }

    override fun onStopJob(params: JobParameters?): Boolean {
        cancelled.set(true)
        return false
    }
}
