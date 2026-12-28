package com.cuotistudio.app.ocr

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.Rect
import android.graphics.RectF
import com.cuotistudio.app.image.ImageProcessor
import java.io.File
import java.util.ArrayDeque
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** 端侧离线 PP-OCRv3（ONNX Runtime Mobile）：文字检测 + 识别 + 题号分题。 */
class PpOcrEngine(private val context: Context) : AutoCloseable {

    data class OcrLine(val box: RectF, val text: String, val score: Float) {
        val centerY: Float get() = (box.top + box.bottom) / 2f
        val centerX: Float get() = (box.left + box.right) / 2f
    }

    data class QRegion(
        val number: String,
        val rect: Rect,
        val text: String,
        val formulas: List<String>
    )

    private val env = OrtEnvironment.getEnvironment()
    private var detSession: OrtSession? = null
    private var recSession: OrtSession? = null
    private val chars = ArrayList<String>(6625)

    val ready: Boolean get() = detSession != null && recSession != null

    fun init(): String {
        if (ready) return "PP-OCRv3 离线引擎已就绪"
        return try {
            val modelDir = File(context.filesDir, "models").apply { mkdirs() }
            val detFile = copyAsset("models/ch_PP-OCRv3_det_infer.onnx", modelDir)
            val recFile = copyAsset("models/ch_PP-OCRv3_rec_infer.onnx", modelDir)
            val opts = OrtSession.SessionOptions().apply { setIntraOpNumThreads(2) }
            detSession = env.createSession(detFile.absolutePath, opts)
            recSession = env.createSession(recFile.absolutePath, opts)
            val keys = File(modelDir, "ppocr_keys_v1.txt").readText(Charsets.UTF_8)
            chars.clear()
            chars.add("<blank>")
            for (ch in keys) if (ch != '\n' && ch != '\r') chars.add(ch.toString())
            chars.add(" ")
            "PP-OCRv3 离线引擎已就绪（字典 ${chars.size} 项）"
        } catch (e: Exception) {
            "OCR 初始化失败：${e.message}"
        }
    }

    private fun copyAsset(name: String, dir: File): File {
        val f = File(dir, name.substringAfterLast('/'))
        if (!f.exists() || f.length() == 0L) {
            context.assets.open(name).use { input -> f.outputStream().use { input.copyTo(it) } }
        }
        return f
    }

    fun recognize(src: Bitmap): List<OcrLine> {
        if (!ready) return emptyList()
        val boxes = detectBoxes(src)
        if (boxes.isEmpty()) return emptyList()
        val result = mutableListOf<OcrLine>()
        for (b in boxes) {
            val l = max(0f, b.left).roundToInt(); val t = max(0f, b.top).roundToInt()
            val r = min(src.width.toFloat(), b.right).roundToInt()
            val bot = min(src.height.toFloat(), b.bottom).roundToInt()
            if (r - l < 8 || bot - t < 8) continue
            val crop = Bitmap.createBitmap(src, l, t, r - l, bot - t)
            val (text, score) = recognizeCrop(crop)
            if (text.isNotEmpty()) result.add(OcrLine(b, text, score))
        }
        return result.sortedWith(compareBy<OcrLine> { it.centerY / 18f }.thenBy { it.centerX })
    }

    /** 检测文本框：min side >= 736 且整除 32，归一化与 RapidOCR 配置一致。 */
    private fun detectBoxes(src: Bitmap): List<RectF> {
        val session = detSession ?: return emptyList()
        val scale = max(736f / src.width.toFloat(), 736f / src.height.toFloat())
            .coerceAtMost(2048f / max(src.width, src.height).toFloat())
        val dw = (src.width * scale).roundToInt().let { ((it + 31) / 32) * 32 }
        val dh = (src.height * scale).roundToInt().let { ((it + 31) / 32) * 32 }
        val sx = dw.toFloat() / src.width
        val sy = dh.toFloat() / src.height

        val small = Bitmap.createScaledBitmap(src, dw, dh, true)
        val px = IntArray(dw * dh)
        small.getPixels(px, 0, dw, 0, 0, dw, dh)
        val input = FloatArray(3 * dw * dh)
        val mean = floatArrayOf(0.485f, 0.456f, 0.406f)
        val std = floatArrayOf(0.229f, 0.224f, 0.225f)
        for (i in 0 until dw * dh) {
            val p = px[i]
            input[i] = (((p shr 16) and 0xff) / 255f - mean[0]) / std[0]
            input[dw * dh + i] = (((p shr 8) and 0xff) / 255f - mean[1]) / std[1]
            input[2 * dw * dh + i] = ((p and 0xff) / 255f - mean[2]) / std[2]
        }
        val shape = longArrayOf(1, 3, dh.toLong(), dw.toLong())
        val tensor = OnnxTensor.createTensor(env, java.nio.FloatBuffer.wrap(input), shape)
        var probs: FloatArray? = null
        tensor.use { t ->
            val inputs = HashMap<String, OnnxTensor>()
            inputs[session.inputNames.first()] = t
            session.run(inputs).use { out ->
                val ot = out[0] as OnnxTensor
                val buf = ot.floatBuffer
                probs = FloatArray(buf.remaining()).also { buf.get(it) }
            }
        }
        val probArr = probs ?: return emptyList()
        val bin = BooleanArray(dw * dh)
        for (i in bin.indices) bin[i] = probArr[i] >= 0.30f

        val visited = BooleanArray(bin.size)
        val boxes = mutableListOf<RectF>()
        val queue = ArrayDeque<Int>()
        for (y in 0 until dh) {
            for (x in 0 until dw) {
                val start = y * dw + x
                if (!bin[start] || visited[start]) continue
                visited[start] = true
                queue.clear(); queue.add(start)
                var minX = x; var maxX = x; var minY = y; var maxY = y
                var area = 0
                while (queue.isNotEmpty()) {
                    val idx = queue.removeFirst()
                    val cx = idx % dw; val cy = idx / dw
                    area++
                    if (cx < minX) minX = cx; if (cx > maxX) maxX = cx
                    if (cy < minY) minY = cy; if (cy > maxY) maxY = cy
                    if (cx > 0 && bin[idx - 1] && !visited[idx - 1]) { visited[idx - 1] = true; queue.add(idx - 1) }
                    if (cx < dw - 1 && bin[idx + 1] && !visited[idx + 1]) { visited[idx + 1] = true; queue.add(idx + 1) }
                    if (cy > 0 && bin[idx - dw] && !visited[idx - dw]) { visited[idx - dw] = true; queue.add(idx - dw) }
                    if (cy < dh - 1 && bin[idx + dw] && !visited[idx + dw]) { visited[idx + dw] = true; queue.add(idx + dw) }
                }
                val bw = maxX - minX + 1; val bh = maxY - minY + 1
                if (area < 18 || bw < 8 || bh < 5) continue
                val padX = bw * 0.16f; val padY = bh * 0.22f
                val l = ((minX - padX) / sx).roundToInt()
                val t = ((minY - padY) / sy).roundToInt()
                val r = ((maxX + padX) / sx).roundToInt()
                val b = ((maxY + padY) / sy).roundToInt()
                boxes.add(RectF(l.toFloat(), t.toFloat(), r.toFloat(), b.toFloat()))
            }
        }
        return boxes.sortedWith(compareBy<RectF> { it.top / 20f }.thenBy { it.left }).take(80)
    }

    /** 单行识别：48x320，CTC 贪心解码。 */
    private fun recognizeCrop(crop: Bitmap): Pair<String, Float> {
        val session = recSession ?: return Pair("", 0f)
        val h = 48
        val ratio = crop.width.toFloat() / max(1, crop.height)
        val w = min(320, max(16, (h * ratio).roundToInt()))
        val resized = Bitmap.createScaledBitmap(crop, w, h, true)
        val out = Bitmap.createBitmap(320, h, Bitmap.Config.ARGB_8888)
        val c = android.graphics.Canvas(out)
        c.drawColor(Color.WHITE)
        c.drawBitmap(resized, 0f, 0f, null)

        val px = IntArray(320 * h)
        out.getPixels(px, 0, 320, 0, 0, 320, h)
        val input = FloatArray(3 * 320 * h)
        val mean = floatArrayOf(0.485f, 0.456f, 0.406f)
        val std = floatArrayOf(0.229f, 0.224f, 0.225f)
        for (i in 0 until 320 * h) {
            val p = px[i]
            input[i] = (((p shr 16) and 0xff) / 255f - mean[0]) / std[0]
            input[320 * h + i] = (((p shr 8) and 0xff) / 255f - mean[1]) / std[1]
            input[2 * 320 * h + i] = ((p and 0xff) / 255f - mean[2]) / std[2]
        }
        var probs: FloatArray? = null
        val shape = longArrayOf(1, 3, h.toLong(), 320L)
        OnnxTensor.createTensor(env, java.nio.FloatBuffer.wrap(input), shape).use { t ->
            val inputs = HashMap<String, OnnxTensor>()
            inputs[session.inputNames.first()] = t
            session.run(inputs).use { res ->
                val ot = res[0] as OnnxTensor
                val buf = ot.floatBuffer
                probs = FloatArray(buf.remaining()).also { buf.get(it) }
            }
        }
        val probArr = probs ?: return Pair("", 0f)
        val p = probArr
        val classes = 6625
        val steps = p.size / classes
        val sb = StringBuilder()
        var prev = 0
        var confSum = 0f; var confCnt = 0
        for (s in 0 until steps) {
            val off = s * classes
            var best = 0; var bestVal = -1f
            for (k in 0 until classes) {
                val v = p[off + k]
                if (v > bestVal) { bestVal = v; best = k }
            }
            if (best != 0 && best != prev && best < chars.size) {
                sb.append(chars[best])
                confSum += bestVal; confCnt++
            }
            prev = best
        }
        return Pair(sb.toString().trim(), if (confCnt > 0) confSum / confCnt else 0f)
    }

    /** 题号识别与分题（支持单栏/双栏、跳号容错）。 */
    fun splitQuestions(lines: List<OcrLine>, imgWidth: Int, forceColumns: Int = 0): List<QRegion> {
        if (lines.isEmpty()) return emptyList()
        val ncols = if (forceColumns in 1..2) forceColumns else detectColumns(lines, imgWidth)
        val splitX = imgWidth / 2
        val colLists = List(ncols) { mutableListOf<OcrLine>() }
        for (ln in lines) {
            val idx = if (ln.box.width() > splitX * 0.75f) 0
            else min(ncols - 1, max(0, (ln.centerX / max(1, splitX)).toInt()))
            colLists[idx].add(ln)
        }
        val numRegex = Regex("""^\s*(?:第\s*)?(\d{1,2})\s*(?:[.、．)）]|\s*题\b)|^\s*[（(]\s*(\d{1,2})\s*[)）]""")
        val out = mutableListOf<QRegion>()
        for (ci in colLists.indices) {
            val sorted = colLists[ci].sortedBy { it.centerY }
            val colX1 = if (ncols == 1) 0 else if (ci == 0) 0 else splitX
            val colX2 = if (ncols == 1) imgWidth else if (ci == 0) splitX else imgWidth
            val candidates = sorted.mapIndexedNotNull { i, ln ->
                val m = numRegex.find(ln.text) ?: return@mapIndexedNotNull null
                val n = m.groupValues[1].ifEmpty { m.groupValues[2] }.toIntOrNull() ?: return@mapIndexedNotNull null
                if (n in 1..99) Pair(i, n) else null
            }
            val valid = mutableListOf<Pair<Int, Int>>()
            for (c in candidates) {
                if (valid.isEmpty()) {
                    if (c.second in 1..10) valid.add(c)
                } else if (c.second > valid.last().second && c.second - valid.last().second <= 5) {
                    valid.add(c)
                }
            }
            val starts = if (valid.isEmpty()) listOf(0) else valid.map { it.first }
            for (k in starts.indices) {
                val start = starts[k]
                val end = if (k + 1 < starts.size) starts[k + 1] else sorted.size
                val group = sorted.subList(start, end)
                if (group.isEmpty()) continue
                val number = if (valid.isEmpty()) "" else valid[k].second.toString()
                val text = group.joinToString("\n") { it.text }
                val rect = Rect(
                    max(colX1, group.minOf { it.box.left }.roundToInt() - 12),
                    max(0, group.minOf { it.box.top }.roundToInt() - 10),
                    min(colX2, group.maxOf { it.box.right }.roundToInt() + 12),
                    group.maxOf { it.box.bottom }.roundToInt() + 12
                )
                val formulas = detectFormulas(text)
                out.add(QRegion(number, rect, text, formulas))
            }
        }
        return out.sortedWith(compareBy<QRegion> { it.rect.left / max(1, splitX) }.thenBy { it.rect.top })
    }

    private fun detectColumns(lines: List<OcrLine>, w: Int): Int {
        if (w < 600 || lines.size < 8) return 1
        var left = 0; var right = 0; var cross = 0
        for (ln in lines) {
            if (ln.box.left < w * 0.4f && ln.box.right > w * 0.6f) cross++
            else if (ln.centerX < w * 0.5f) left++
            else right++
        }
        val total = left + right + cross
        return if (left >= 3 && right >= 3 && cross.toFloat() / total < 0.18f) 2 else 1
    }

    private fun detectFormulas(text: String): List<String> {
        val segRegex = Regex("""[0-9a-zA-Z+\-*/=≠≈≤≥><()（）²³¹⁴π√°^,.：:\s]{3,}""")
        val out = mutableListOf<String>()
        for (line in text.split("\n")) {
            for (m in segRegex.findAll(line)) {
                val s = m.value.trim(' ', '，', '。', '、', '：', ':', '.', ',', ';', '；')
                if (s.length < 3) continue
                if (!Regex("""[=≠≈≤≥><+\-*/×÷√²³^π°]""").containsMatchIn(s)) continue
                if (!Regex("""\d""").containsMatchIn(s)) continue
                val norm = s.replace(Regex("""\s+"""), " ")
                if (norm !in out) out.add(norm)
            }
        }
        return out.take(4)
    }

    fun normalizeLatex(s: String): String {
        var t = s.trim()
        t = t.replace("×", "\\times ").replace("÷", "\\div ").replace("≤", "\\le ")
            .replace("≥", "\\ge ").replace("≠", "\\ne ").replace("√", "\\sqrt{}")
            .replace("π", "\\pi ").replace("°", "^\\circ ").replace("²", "^2").replace("³", "^3")
        return if (t.contains("=") || t.contains("+") || t.contains("-") || t.contains("\\times")) "$$t$" else t
    }

    override fun close() {
        detSession?.close(); recSession?.close()
        detSession = null; recSession = null
    }
}
