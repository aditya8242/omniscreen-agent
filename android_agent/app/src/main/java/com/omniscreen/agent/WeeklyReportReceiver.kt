package com.omniscreen.agent

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import kotlin.concurrent.thread

class WeeklyReportReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        val pending = goAsync()
        thread {
            try {
                WeeklyReportHelper.maybeNotifySundayWeeklyReport(context.applicationContext)
            } finally {
                pending.finish()
            }
        }
    }
}
