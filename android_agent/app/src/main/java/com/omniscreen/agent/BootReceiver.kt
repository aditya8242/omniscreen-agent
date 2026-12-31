package com.omniscreen.agent

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import kotlin.concurrent.thread

/** Re-arms the Sunday 08:00 Weekly Report alarm after device reboot or app update. */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val action = intent?.action ?: return
        if (action != Intent.ACTION_BOOT_COMPLETED && action != Intent.ACTION_MY_PACKAGE_REPLACED) {
            return
        }
        val appCtx = context.applicationContext
        val pending = goAsync()
        thread {
            try {
                WeeklyReportHelper.scheduleSundayWeeklyAlarm(appCtx)
                WeeklyReportHelper.maybeNotifySundayWeeklyReport(appCtx)
            } finally {
                pending.finish()
            }
        }
    }
}
