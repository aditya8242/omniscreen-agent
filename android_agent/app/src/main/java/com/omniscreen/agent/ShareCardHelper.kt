package com.omniscreen.agent

import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RadialGradient
import android.graphics.RectF
import android.graphics.Shader
import android.graphics.Typeface
import androidx.core.content.FileProvider
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Renders a crisp Obsidian Reality Card PNG matching the Desktop hub style
 * and builds an ACTION_SEND chooser Intent via FileProvider.
 */
object ShareCardHelper {

    private fun formatMinutes(seconds: Double): String {
        val totalMins = Math.round(seconds / 60.0).toInt().coerceAtLeast(0)
        val hours = totalMins / 60
        val mins = totalMins % 60
        return if (hours > 0) "${hours}h ${mins}m" else "${mins}m"
    }

    fun renderCardBitmap(context: Context): Bitmap {
        val width = 1200
        val height = 675
        val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)

        // 1. Obsidian base canvas
        canvas.drawColor(Color.parseColor("#0D0D12"))

        // Subtle atmospheric radial glow
        val glowPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            shader = RadialGradient(
                width / 2f,
                0f,
                560f,
                intArrayOf(
                    Color.argb(52, 10, 132, 255),
                    Color.argb(20, 191, 90, 242),
                    Color.TRANSPARENT
                ),
                floatArrayOf(0f, 0.5f, 1f),
                Shader.TileMode.CLAMP
            )
        }
        canvas.drawRect(0f, 0f, width.toFloat(), height.toFloat(), glowPaint)

        // Perimeter border
        val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            color = Color.argb(26, 255, 255, 255)
            strokeWidth = 2f
        }
        canvas.drawRect(24f, 24f, width - 24f, height - 24f, borderPaint)

        // 2. Dual-ring emblem + branding
        val rx = 76f
        val ry = 74f
        val ringPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeWidth = 5f
        }
        ringPaint.color = Color.parseColor("#0A84FF")
        canvas.drawCircle(rx, ry, 18f, ringPaint)
        ringPaint.color = Color.parseColor("#BF5AF2")
        canvas.drawCircle(rx + 20f, ry, 18f, ringPaint)

        val dotPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.FILL
            color = Color.parseColor("#30D158")
        }
        canvas.drawCircle(rx + 10f, ry, 5f, dotPaint)

        val brandPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = 27f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        canvas.drawText("OmniScreen Reality", rx + 52f, ry + 9f, brandPaint)

        val dateStr = SimpleDateFormat("EEEE, MMM d, yyyy", Locale.US).format(Date())
        val datePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#8E8E93")
            textSize = 19f
            textAlign = Paint.Align.RIGHT
        }
        canvas.drawText(dateStr, width - 72f, ry + 7f, datePaint)

        // Header divider
        val divPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.argb(22, 255, 255, 255)
            strokeWidth = 1.5f
        }
        canvas.drawLine(72f, 120f, width - 72f, 120f, divPaint)

        // 3. Load combined synced reality if available, else local phone usage
        val cached = HubSyncWorker.getCachedRealityForToday(context)
        val reality: JSONObject? = cached?.first

        val kickerPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#8E8E93")
            textSize = 15f
            letterSpacing = 0.08f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        val heroPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = 84f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        val subPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#98989E")
            textSize = 19f
        }

        val colY = 344f
        val colH = 156f
        val colGap = 18f
        val colW = (width - 144f - colGap * 2f) / 3f

        if (reality != null) {
            val trueFmt = reality.optString("true_exposure_formatted", "0m")
            val rawFmt = reality.optString("raw_total_formatted", "0m")
            val overlapFmt = reality.optString("second_screening_formatted", "0m")
            val ssiPct = reality.optDouble("ssi_percent", 0.0)
            val ssiStatus = reality.optString("ssi_status", "Good Focus")
            val ssiColor = try {
                Color.parseColor(reality.optString("ssi_color", "#30D158"))
            } catch (_: Exception) {
                Color.parseColor("#30D158")
            }
            val devCount = reality.optInt("device_count", 1)
            val devLabel = if (devCount == 1) "1 active device" else "$devCount active devices"

            canvas.drawText("COMBINED SCREEN TIME (NO DOUBLE-COUNTING)", 72f, 168f, kickerPaint)
            canvas.drawText(trueFmt, 72f, 256f, heroPaint)
            canvas.drawText("Combined active time across $devLabel", 72f, 296f, subPaint)

            drawMetricBox(canvas, 72f, colY, colW, colH, "ADDED SEPARATELY", rawFmt, "Naive single-device sum", Color.WHITE)
            drawMetricBox(canvas, 72f + colW + colGap, colY, colW, colH, "SCREEN OVERLAP", overlapFmt, "Simultaneous screen use", Color.parseColor("#FF9F0A"))
            drawMetricBox(canvas, 72f + (colW + colGap) * 2f, colY, colW, colH, "FRAGMENTATION", "$ssiPct%", ssiStatus, ssiColor)
        } else {
            val (intervals, topApps) = UsageExtractor.extractTodayUsage(context)
            val phoneFmt = formatMinutes(UsageExtractor.calculateMergedSeconds(intervals))
            val weekly = WeeklyReportHelper.computePhoneWeeklySummary(context)
            val topApp = topApps.firstOrNull()?.let { "${it.appName} (${formatMinutes(it.seconds)})" } ?: "No apps yet"

            canvas.drawText("PHONE SCREEN TIME TODAY (LOCAL)", 72f, 168f, kickerPaint)
            canvas.drawText(phoneFmt, 72f, 256f, heroPaint)
            canvas.drawText(weekly.notificationBody, 72f, 296f, subPaint)

            drawMetricBox(canvas, 72f, colY, colW, colH, "TOP APP", topApps.firstOrNull()?.appName ?: "--", topApp, Color.WHITE)
            drawMetricBox(canvas, 72f + colW + colGap, colY, colW, colH, "THIS WEEK", formatMinutes(weekly.thisWeekSeconds), "7-day phone total", Color.parseColor("#0A84FF"))
            drawMetricBox(canvas, 72f + (colW + colGap) * 2f, colY, colW, colH, "SYNC MODE", "Local LAN", "Zero cloud telemetry", Color.parseColor("#30D158"))
        }

        // 4. Footer
        canvas.drawLine(72f, 558f, width - 72f, 558f, divPaint)
        val footerLeftPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#8E8E93")
            textSize = 18f
        }
        val footerRightPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#0A84FF")
            textSize = 18f
            textAlign = Paint.Align.RIGHT
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        canvas.drawText("100% Open Source  |  Zero Cloud Telemetry", 72f, 608f, footerLeftPaint)
        canvas.drawText("getomniscreen.vercel.app", width - 72f, 608f, footerRightPaint)

        return bitmap
    }

    private fun drawMetricBox(
        canvas: Canvas,
        x: Float,
        y: Float,
        w: Float,
        h: Float,
        label: String,
        value: String,
        sub: String,
        valColor: Int
    ) {
        val rect = RectF(x, y, x + w, y + h)
        val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#16161C")
        }
        val strokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            color = Color.argb(24, 255, 255, 255)
            strokeWidth = 2f
        }
        canvas.drawRoundRect(rect, 18f, 18f, bgPaint)
        canvas.drawRoundRect(rect, 18f, 18f, strokePaint)

        val lPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#8E8E93")
            textSize = 13f
            letterSpacing = 0.06f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        val vPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = valColor
            textSize = 36f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        val sPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.parseColor("#98989E")
            textSize = 15f
        }
        canvas.drawText(label, x + 24f, y + 38f, lPaint)
        canvas.drawText(value.take(16), x + 24f, y + 92f, vPaint)
        canvas.drawText(sub.take(30), x + 24f, y + 128f, sPaint)
    }

    fun buildShareIntent(context: Context): Intent {
        val bitmap = renderCardBitmap(context)
        val sharedDir = File(context.cacheDir, "shared")
        if (!sharedDir.exists()) sharedDir.mkdirs()

        val outFile = File(sharedDir, "omniscreen_reality_card.png")
        FileOutputStream(outFile).use { fos ->
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, fos)
        }
        bitmap.recycle()

        val uri = FileProvider.getUriForFile(
            context,
            "${context.packageName}.fileprovider",
            outFile
        )

        val sendIntent = Intent(Intent.ACTION_SEND).apply {
            type = "image/png"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_TEXT, "My daily screen time via OmniScreen (local-first, zero cloud): https://getomniscreen.vercel.app")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        return Intent.createChooser(sendIntent, "Share Reality Card")
    }
}
