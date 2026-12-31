package com.omniscreen.agent

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import java.util.Calendar
import kotlin.math.abs

data class PhoneWeeklySummary(
    val weekKey: String,
    val thisWeekSeconds: Double,
    val lastWeekSeconds: Double,
    val lastWeekActiveDays: Int,
    val notificationTitle: String,
    val notificationBody: String
)

object WeeklyReportHelper {

    private const val CHANNEL_ID = "omniscreen_weekly_report"
    private const val CHANNEL_NAME = "Weekly Report"
    private const val NOTIFICATION_ID = 9501
    private const val ALARM_REQUEST_CODE = 9502
    private const val PREF_WEEKLY_ENABLED = "weekly_report_enabled"
    private const val PREF_LAST_NOTIF_WEEK = "last_weekly_notif_week"

    fun isEnabled(context: Context): Boolean {
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        return prefs.getBoolean(PREF_WEEKLY_ENABLED, true)
    }

    fun setEnabled(context: Context, enabled: Boolean) {
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        prefs.edit().putBoolean(PREF_WEEKLY_ENABLED, enabled).apply()
    }

    fun formatWeeklyDelta(minutes: Int): String {
        val absMins = abs(minutes)
        if (absMins == 0) return "0 minutes"
        if (absMins < 60) {
            return if (absMins == 1) "1 minute" else "$absMins minutes"
        }
        val hours = absMins / 60
        val remMins = absMins % 60
        return if (remMins > 0) "${hours}h ${remMins}m" else "${hours}h"
    }

    fun buildNotificationCopy(
        thisWeekSeconds: Double,
        lastWeekSeconds: Double,
        lastWeekActiveDays: Int
    ): Pair<String, String> {
        val title = "OmniScreen Weekly Report"
        if (lastWeekActiveDays <= 0) {
            return Pair(title, "Check your weekly report")
        }
        val diffSeconds = thisWeekSeconds - lastWeekSeconds
        val diffMinutes = Math.round(abs(diffSeconds) / 60.0).toInt()
        if (diffMinutes == 0) {
            return Pair(title, "Check your weekly report")
        }
        val deltaLabel = formatWeeklyDelta(diffMinutes)
        val body = if (diffSeconds > 0) {
            "You've used your phone $deltaLabel more than last week"
        } else {
            "You've used your phone $deltaLabel less than last week"
        }
        return Pair(title, body)
    }

    private fun startOfDay(cal: Calendar): Long {
        val c = (cal.clone() as Calendar).apply {
            set(Calendar.HOUR_OF_DAY, 0)
            set(Calendar.MINUTE, 0)
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
        }
        return c.timeInMillis
    }

    private fun isoWeekKey(cal: Calendar): String {
        val iso = (cal.clone() as Calendar).apply {
            firstDayOfWeek = Calendar.MONDAY
            minimalDaysInFirstWeek = 4
        }
        return String.format("%04d-W%02d", iso.weekYear, iso.get(Calendar.WEEK_OF_YEAR))
    }

    fun computePhoneWeeklySummary(
        context: Context,
        nowMs: Long = System.currentTimeMillis()
    ): PhoneWeeklySummary {
        val nowCal = Calendar.getInstance().apply { timeInMillis = nowMs }
        val dayOfWeek = nowCal.get(Calendar.DAY_OF_WEEK)
        val daysElapsed = if (dayOfWeek == Calendar.SUNDAY) 7 else (dayOfWeek - Calendar.MONDAY + 1)

        val thisMondayStart = startOfDay(
            (nowCal.clone() as Calendar).apply { add(Calendar.DAY_OF_YEAR, -(daysElapsed - 1)) }
        )
        val prevMondayStart = startOfDay(
            (nowCal.clone() as Calendar).apply { add(Calendar.DAY_OF_YEAR, -(daysElapsed - 1 + 7)) }
        )
        val oneDayMs = 24 * 3600 * 1000L

        var thisWeekSec = 0.0
        for (i in 0 until daysElapsed) {
            val dStart = thisMondayStart + i * oneDayMs
            val dEnd = minOf(dStart + oneDayMs, nowMs)
            val (intervals, _) = UsageExtractor.extractUsageRange(context, dStart, dEnd)
            thisWeekSec += UsageExtractor.calculateMergedSeconds(intervals)
        }

        val todayStart = thisMondayStart + (daysElapsed - 1) * oneDayMs
        val elapsedTodayMs = (nowMs - todayStart).coerceIn(0L, oneDayMs)

        var prevWeekSec = 0.0
        var prevActiveDays = 0
        for (i in 0 until daysElapsed) {
            val dStart = prevMondayStart + i * oneDayMs
            val dEnd = if (i == daysElapsed - 1) {
                minOf(dStart + oneDayMs, dStart + elapsedTodayMs)
            } else {
                dStart + oneDayMs
            }
            val (intervals, _) = UsageExtractor.extractUsageRange(context, dStart, dEnd)
            val daySec = UsageExtractor.calculateMergedSeconds(intervals)
            if (daySec >= 60.0) {
                prevActiveDays++
            }
            prevWeekSec += daySec
        }

        val (title, body) = buildNotificationCopy(thisWeekSec, prevWeekSec, prevActiveDays)
        return PhoneWeeklySummary(
            weekKey = isoWeekKey(nowCal),
            thisWeekSeconds = thisWeekSec,
            lastWeekSeconds = prevWeekSec,
            lastWeekActiveDays = prevActiveDays,
            notificationTitle = title,
            notificationBody = body
        )
    }

    fun ensureChannel(context: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return
            val existing = nm.getNotificationChannel(CHANNEL_ID)
            if (existing == null) {
                val channel = NotificationChannel(
                    CHANNEL_ID,
                    CHANNEL_NAME,
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Sunday summary comparing this week's screen time to last week."
                }
                nm.createNotificationChannel(channel)
            }
        }
    }

    fun scheduleSundayWeeklyAlarm(context: Context) {
        val alarmMgr = context.getSystemService(Context.ALARM_SERVICE) as? AlarmManager ?: return
        val intent = Intent(context, WeeklyReportReceiver::class.java)
        val pending = PendingIntent.getBroadcast(
            context,
            ALARM_REQUEST_CODE,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val cal = Calendar.getInstance().apply {
            set(Calendar.HOUR_OF_DAY, 8)
            set(Calendar.MINUTE, 0)
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
            val daysUntilSunday = (Calendar.SUNDAY - get(Calendar.DAY_OF_WEEK) + 7) % 7
            add(Calendar.DAY_OF_YEAR, daysUntilSunday)
            if (timeInMillis <= System.currentTimeMillis()) {
                add(Calendar.DAY_OF_YEAR, 7)
            }
        }

        alarmMgr.setInexactRepeating(
            AlarmManager.RTC_WAKEUP,
            cal.timeInMillis,
            AlarmManager.INTERVAL_DAY * 7,
            pending
        )
    }

    fun maybeNotifySundayWeeklyReport(
        context: Context,
        nowMs: Long = System.currentTimeMillis(),
        force: Boolean = false
    ): Boolean {
        if (!isEnabled(context)) return false
        val cal = Calendar.getInstance().apply { timeInMillis = nowMs }
        if (!force && (cal.get(Calendar.DAY_OF_WEEK) != Calendar.SUNDAY || cal.get(Calendar.HOUR_OF_DAY) < 8)) {
            return false
        }
        if (Build.VERSION.SDK_INT >= 33) {
            val granted = ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) return false
        }

        val summary = computePhoneWeeklySummary(context, nowMs)
        val prefs = context.getSharedPreferences("omniscreen_prefs", Context.MODE_PRIVATE)
        val lastWeek = prefs.getString(PREF_LAST_NOTIF_WEEK, "") ?: ""
        if (!force && summary.weekKey == lastWeek) {
            return false
        }

        ensureChannel(context)
        val launchIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val tapPending = PendingIntent.getActivity(
            context,
            NOTIFICATION_ID,
            launchIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(summary.notificationTitle)
            .setContentText(summary.notificationBody)
            .setStyle(NotificationCompat.BigTextStyle().bigText(summary.notificationBody))
            .setContentIntent(tapPending)
            .setAutoCancel(true)
            .build()

        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return false
        nm.notify(NOTIFICATION_ID, notification)
        prefs.edit().putString(PREF_LAST_NOTIF_WEEK, summary.weekKey).apply()
        return true
    }
}
