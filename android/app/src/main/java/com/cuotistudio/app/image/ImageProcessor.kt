package com.cuotistudio.app.image

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.Rect
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** 原生 Bitmap 图像处理：去手写、纠偏、正立、清晰化、裁剪与拼合。 */
object ImageProcessor {

    fun rotate90(src: Bitmap, ccwTimes: Int): Bitmap {
        val t = ((ccwTimes % 4) + 4) % 4
        if (t == 0) return src
        val m = Matrix().apply { postRotate((-90 * t).toFloat()) }
        return Bitmap.createBitmap(src, 0, 0, src.width, src.height, m, true)
    }

    fun rotateDegrees(src: Bitmap, deg: Float): Bitmap {
        if (abs(deg) < 0.1f) return src
        val m = Matrix().apply { postRotate(deg) }
        val cos = abs(cosDeg(deg)); val sin = abs(sinDeg(deg))
        val nw = (src.height * sin + src.width * cos).roundToInt()
        val nh = (src.height * cos + src.width * sin).roundToInt()
        m.postTranslate((nw - src.width) / 2f, (nh - src.height) / 2f)
        val out = Bitmap.createBitmap(nw, nh, Bitmap.Config.ARGB_8888)
        val c = Canvas(out)
        c.drawColor(Color.WHITE)
        val paint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
        c.drawBitmap(src, m, paint)
        return out
    }

    private fun cosDeg(d: Float) = kotlin.math.cos(Math.toRadians(d.toDouble())).toFloat()
    private fun sinDeg(d: Float) = kotlin.math.sin(Math.toRadians(d.toDouble())).toFloat()

    fun scaleToMaxSide(src: Bitmap, maxSide: Int): Bitmap {
        val m = max(src.width, src.height)
        if (m <= maxSide) return src
        val s = maxSide.toFloat() / m
        return Bitmap.createScaledBitmap(src, (src.width * s).roundToInt(), (src.height * s).roundToInt(), true)
    }

    /** 去除蓝/红/绿笔手写笔迹（学生常用彩色笔），返回 (清理图, 擦除像素数)。 */
    fun removeColorHandwriting(src: Bitmap): Pair<Bitmap, Int> {
        val work = scaleToMaxSide(src, 1800).copy(Bitmap.Config.ARGB_8888, true)
        val w = work.width; val h = work.height
        val pixels = IntArray(w * h)
        work.getPixels(pixels, 0, w, 0, 0, w, h)
        val mask = BooleanArray(w * h)
        var count = 0
        for (i in pixels.indices) {
            val p = pixels[i]
            val r = (p shr 16) and 0xff
            val g = (p shr 8) and 0xff
            val b = p and 0xff
            val bluePen = b > r + 35 && b > g + 15 && b > 80
            val redPen = r > g + 45 && r > b + 45 && r > 100
            val greenPen = g > r + 35 && g > b + 25 && g > 90
            if (bluePen || redPen || greenPen) {
                mask[i] = true
                count++
            }
        }
        if (count == 0) return Pair(src, 0)
        // 膨胀 2 像素覆盖笔迹边缘
        repeat(2) {
            val copy = mask.copyOf()
            for (y in 1 until h - 1) {
                val row = y * w
                for (x in 1 until w - 1) {
                    val idx = row + x
                    if (copy[idx - 1] || copy[idx + 1] || copy[idx - w] || copy[idx + w]) mask[idx] = true
                }
            }
        }
        for (i in mask.indices) if (mask[i]) pixels[i] = 0xFFFFFFFF.toInt()
        work.setPixels(pixels, 0, w, 0, 0, w, h)
        val out = if (work.width != src.width || work.height != src.height) {
            Bitmap.createScaledBitmap(work, src.width, src.height, true)
        } else work
        return Pair(out, count)
    }

    /** 快速可分离均值滤波（用于纸张背景/局部色度估计）。 */
    private fun boxBlur(src: FloatArray, w: Int, h: Int, r: Int): FloatArray {
        val tmp = FloatArray(src.size)
        val dst = FloatArray(src.size)
        val win = 2 * r + 1
        for (y in 0 until h) {
            val row = y * w
            var sum = 0f
            for (k in -r..r) sum += src[row + k.coerceIn(0, w - 1)]
            for (x in 0 until w) {
                tmp[row + x] = sum / win
                sum += src[row + (x + r + 1).coerceIn(0, w - 1)] - src[row + (x - r).coerceIn(0, w - 1)]
            }
        }
        for (x in 0 until w) {
            var sum = 0f
            for (k in -r..r) sum += tmp[k.coerceIn(0, h - 1) * w + x]
            for (y in 0 until h) {
                dst[y * w + x] = sum / win
                sum += tmp[(y + r + 1).coerceIn(0, h - 1) * w + x] - tmp[(y - r).coerceIn(0, h - 1) * w + x]
            }
        }
        return dst
    }

    private fun resizeFloat(src: FloatArray, sw: Int, sh: Int, dw: Int, dh: Int): FloatArray {
        val out = FloatArray(dw * dh)
        for (y in 0 until dh) {
            val sy = ((y + 0.5) * sh / dh).toInt().coerceIn(0, sh - 1)
            for (x in 0 until dw) {
                val sx = ((x + 0.5) * sw / dw).toInt().coerceIn(0, sw - 1)
                out[y * dw + x] = src[sy * sw + sx]
            }
        }
        return out
    }

    /** 扫描全能王式页面漂白：背景归一化到纯白，抑制阴影、发黄与背面透字。 */
    fun bleach(src: Bitmap): Bitmap {
        val work = scaleToMaxSide(src, 1200).copy(Bitmap.Config.ARGB_8888, true)
        val w = work.width; val h = work.height
        val px = IntArray(w * h)
        work.getPixels(px, 0, w, 0, 0, w, h)
        val gray = FloatArray(w * h)
        for (i in px.indices) {
            val p = px[i]
            gray[i] = (((p shr 16) and 0xff) * 0.299f + ((p shr 8) and 0xff) * 0.587f + (p and 0xff) * 0.114f)
        }
        val sw = max(1, w / 6); val sh = max(1, h / 6)
        var bg = resizeFloat(gray, w, h, sw, sh)
        bg = boxBlur(boxBlur(bg, sw, sh, 4), sw, sh, 4)
        bg = resizeFloat(bg, sw, sh, w, h)
        val outPx = IntArray(w * h)
        for (i in px.indices) {
            val norm = (gray[i] * 245f / max(60f, bg[i])).coerceIn(0f, 255f)
            val t = ((norm - 135f) / 50f).coerceIn(0f, 1f)
            val v = (255f * t * t * (3f - 2f * t)).roundToInt()
            outPx[i] = 0xFF000000.toInt() or (v shl 16) or (v shl 8) or v
        }
        work.setPixels(outPx, 0, w, 0, 0, w, h)
        return if (work.width != src.width || work.height != src.height)
            Bitmap.createScaledBitmap(work, src.width, src.height, true) else work
    }

    /** 相对局部色度差检测彩色笔迹，避免纸张整体偏黄被误判为红笔。 */
    private fun colorPenMask(work: Bitmap): BooleanArray {
        val w = work.width; val h = work.height
        val px = IntArray(w * h)
        work.getPixels(px, 0, w, 0, 0, w, h)
        val redness = FloatArray(w * h); val blueness = FloatArray(w * h)
        val greenness = FloatArray(w * h); val sat = FloatArray(w * h)
        val gray = FloatArray(w * h)
        for (i in px.indices) {
            val p = px[i]
            val r = ((p shr 16) and 0xff).toFloat()
            val g = ((p shr 8) and 0xff).toFloat()
            val b = (p and 0xff).toFloat()
            redness[i] = r - (g + b) / 2f
            blueness[i] = b - (r + g) / 2f
            greenness[i] = g - (r + b) / 2f
            sat[i] = max(r, max(g, b)) - min(r, min(g, b))
            gray[i] = r * 0.299f + g * 0.587f + b * 0.114f
        }
        val sw = max(1, w / 5); val sh = max(1, h / 5)
        val bRed = resizeFloat(boxBlur(resizeFloat(redness, w, h, sw, sh), sw, sh, 5), sw, sh, w, h)
        val bBlue = resizeFloat(boxBlur(resizeFloat(blueness, w, h, sw, sh), sw, sh, 5), sw, sh, w, h)
        val bGreen = resizeFloat(boxBlur(resizeFloat(greenness, w, h, sw, sh), sw, sh, 5), sw, sh, w, h)
        val bSat = resizeFloat(boxBlur(resizeFloat(sat, w, h, sw, sh), sw, sh, 5), sw, sh, w, h)
        val bGray = resizeFloat(boxBlur(resizeFloat(gray, w, h, sw, sh), sw, sh, 3), sw, sh, w, h)
        val mask = BooleanArray(w * h)
        for (i in px.indices) {
            val ds = sat[i] - bSat[i]
            val darker = gray[i] < bGray[i] - 10f || gray[i] < 150f
            val red = redness[i] - bRed[i] > 9f && ds > 16f
            val blue = blueness[i] - bBlue[i] > 15f && ds > 20f
            val green = greenness[i] - bGreen[i] > 12f && ds > 18f
            if (darker && (red || blue || green)) mask[i] = true
        }
        return dilate(dilate(mask, w, h), w, h)
    }

    private fun dilate(mask: BooleanArray, w: Int, h: Int): BooleanArray {
        val out = mask.copyOf()
        for (y in 1 until h - 1) {
            val row = y * w
            for (x in 1 until w - 1) {
                val i = row + x
                if (mask[i - 1] || mask[i + 1] || mask[i - w] || mask[i + w]) out[i] = true
            }
        }
        return out
    }

    /** 完整清理：AI 手写掩码 + 彩色笔迹 + 页面漂白，返回 (清理图, 擦除像素数)。 */
    fun cleanPage(src: Bitmap, aiMask: BooleanArray? = null): Pair<Bitmap, Int> {
        val work = scaleToMaxSide(src, 1200).copy(Bitmap.Config.ARGB_8888, true)
        val w = work.width; val h = work.height
        val mask = colorPenMask(work)
        if (aiMask != null && aiMask.size == src.width * src.height) {
            for (y in 0 until h) {
                val sy = (y.toFloat() / h * src.height).roundToInt().coerceIn(0, src.height - 1)
                for (x in 0 until w) {
                    val sx = (x.toFloat() / w * src.width).roundToInt().coerceIn(0, src.width - 1)
                    if (aiMask[sy * src.width + sx]) mask[y * w + x] = true
                }
            }
        }
        val bleached = bleach(work)
        val px = IntArray(w * h)
        bleached.getPixels(px, 0, w, 0, 0, w, h)
        var count = 0
        for (i in px.indices) if (mask[i]) { px[i] = 0xFFFFFFFF.toInt(); count++ }
        bleached.setPixels(px, 0, w, 0, 0, w, h)
        val out = if (w != src.width || h != src.height)
            Bitmap.createScaledBitmap(bleached, src.width, src.height, true) else bleached
        return Pair(out, count)
    }

    /** 手动涂抹/框选擦除黑色手写（填充白色背景，可重复多次）。 */
    fun eraseRect(src: Bitmap, rect: Rect): Bitmap {
        val out = src.copy(Bitmap.Config.ARGB_8888, true)
        val c = Canvas(out)
        c.drawColor(Color.WHITE)
        c.drawBitmap(src, 0f, 0f, null)
        c.drawRect(rect, Paint().apply { color = Color.WHITE })
        return out
    }

    /** 清晰化：对比度与锐度轻度增强，保留印刷灰度层次。 */
    fun enhance(src: Bitmap): Bitmap {
        val cm = ColorMatrix().apply {
            set(floatArrayOf(
                1.18f, 0f, 0f, 0f, -24f,
                0f, 1.18f, 0f, 0f, -24f,
                0f, 0f, 1.18f, 0f, -24f,
                0f, 0f, 0f, 1f, 0f
            ))
        }
        val out = Bitmap.createBitmap(src.width, src.height, Bitmap.Config.ARGB_8888)
        val c = Canvas(out)
        c.drawBitmap(src, 0f, 0f, Paint().apply { colorFilter = ColorMatrixColorFilter(cm) })
        return out
    }

    /** 判断文字是否需要旋转 90°：横向排版的行投影方差大于列投影方差。 */
    fun quarterTurns(src: Bitmap): Int {
        val small = scaleToMaxSide(src, 500)
        val w = small.width; val h = small.height
        val px = IntArray(w * h)
        small.getPixels(px, 0, w, 0, 0, w, h)
        val row = FloatArray(h); val col = FloatArray(w)
        for (y in 0 until h) {
            for (x in 0 until w) {
                val p = px[y * w + x]
                val r = (p shr 16) and 0xff; val g = (p shr 8) and 0xff; val b = p and 0xff
                if ((r + g + b) / 3 < 170) { row[y] = row[y] + 1f; col[x] = col[x] + 1f }
            }
        }
        val rv = varianceDiff(row); val cv = varianceDiff(col)
        return if (cv > rv * 1.35f) 1 else 0
    }

    private fun varianceDiff(a: FloatArray): Float {
        if (a.size < 2) return 0f
        var sum = 0f; var sumSq = 0f
        for (i in 1 until a.size) {
            val d = a[i] - a[i - 1]
            sum += d; sumSq += d * d
        }
        val n = (a.size - 1).toFloat()
        return max(0f, sumSq / n - (sum / n) * (sum / n))
    }

    /** 根据题号自上而下递增动量判断是否需要 180° 翻转。 */
    fun upsideDownTurns(src: Bitmap, lines: List<com.cuotistudio.app.ocr.PpOcrEngine.OcrLine>): Int {
        val nums = lines.mapNotNull { ln ->
            val m = Regex("""^\s*(?:第\s*)?(\d{1,2})\s*[.、．)）]""").find(ln.text)
            if (m != null) Pair(ln.box.centerY(), m.groupValues[1].toInt()) else null
        }.sortedBy { it.first }
        var momentum = 0
        for (i in 0 until nums.size - 1) {
            val a = nums[i].second; val b = nums[i + 1].second
            if (b == a + 1) momentum += 3
            else if (b < a) momentum -= 2
        }
        return if (momentum < -1) 2 else 0
    }

    /** 用投影方差最大化估计 ±10° 内的倾斜角。 */
    fun estimateSkew(src: Bitmap): Float {
        val small = scaleToMaxSide(src, 420)
        var bestAngle = 0f; var bestVar = -1f
        for (ang in -10..10) {
            val rotated = rotateDegrees(small, ang.toFloat())
            val w = rotated.width; val h = rotated.height
            val px = IntArray(w * h)
            rotated.getPixels(px, 0, w, 0, 0, w, h)
            val row = FloatArray(h)
            for (y in 0 until h) {
                var c = 0
                val off = y * w
                for (x in 0 until w) {
                    val p = px[off + x]
                    if (((p shr 16 and 0xff) + (p shr 8 and 0xff) + (p and 0xff)) / 3 < 170) c++
                }
                row[y] = c.toFloat()
            }
            val v = varianceDiff(row)
            if (v > bestVar) { bestVar = v; bestAngle = ang.toFloat() }
        }
        return bestAngle
    }

    fun crop(src: Bitmap, rect: Rect): Bitmap {
        val l = max(0, min(src.width - 1, rect.left))
        val t = max(0, min(src.height - 1, rect.top))
        val r = max(l + 1, min(src.width, rect.right))
        val b = max(t + 1, min(src.height, rect.bottom))
        return Bitmap.createBitmap(src, l, t, r - l, b - t)
    }

    fun trimWhite(src: Bitmap): Bitmap {
        val w = src.width; val h = src.height
        val px = IntArray(w * h)
        src.getPixels(px, 0, w, 0, 0, w, h)
        var x1 = w; var y1 = h; var x2 = 0; var y2 = 0
        for (y in 0 until h) {
            for (x in 0 until w) {
                val p = px[y * w + x]
                if (((p shr 16 and 0xff) + (p shr 8 and 0xff) + (p and 0xff)) / 3 < 230) {
                    if (x < x1) x1 = x; if (x > x2) x2 = x
                    if (y < y1) y1 = y; if (y > y2) y2 = y
                }
            }
        }
        if (x1 >= x2 || y1 >= y2) return src
        val pad = 8
        return crop(src, Rect(max(0, x1 - pad), max(0, y1 - pad), min(w, x2 + pad), min(h, y2 + pad)))
    }

    /** 跨列/跨页多段拼合为整题。 */
    fun stitch(parts: List<Bitmap>): Bitmap {
        require(parts.isNotEmpty())
        val crops = parts.map { trimWhite(it) }
        val tw = crops.maxOf { it.width }
        val scaled = crops.map {
            if (it.width == tw) it else Bitmap.createScaledBitmap(it, tw, (it.height.toFloat() * tw / it.width).roundToInt(), true)
        }
        val gap = 18
        val th = scaled.sumOf { it.height } + gap * (scaled.size - 1)
        val out = Bitmap.createBitmap(tw, th, Bitmap.Config.ARGB_8888)
        val c = Canvas(out)
        c.drawColor(Color.WHITE)
        var y = 0
        for (b in scaled) { c.drawBitmap(b, 0f, y.toFloat(), null); y += b.height + gap }
        return out
    }

    /** 清晰度评分（相邻像素差分能量 * 分辨率因子），用于挑清晰配图。 */
    fun clarityScore(src: Bitmap): Float {
        val small = scaleToMaxSide(src, 400)
        val w = small.width; val h = small.height
        val px = IntArray(w * h)
        small.getPixels(px, 0, w, 0, 0, w, h)
        var acc = 0.0
        for (y in 1 until h - 1) {
            for (x in 1 until w - 1) {
                val i = y * w + x
                val g = { k: Int -> val p = px[k]; ((p shr 16 and 0xff) + (p shr 8 and 0xff) + (p and 0xff)) / 3.0 }
                val lap = 4 * g(i) - g(i - 1) - g(i + 1) - g(i - w) - g(i + w)
                acc += lap * lap
            }
        }
        val res = min(1.0, kotlin.math.sqrt((src.width * src.height).toDouble() / 480000.0))
        return (acc / max(1, (w - 2) * (h - 2)) * res).toFloat()
    }
}
