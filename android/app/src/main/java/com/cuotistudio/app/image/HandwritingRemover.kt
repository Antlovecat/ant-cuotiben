package com.cuotistudio.app.image

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import android.graphics.Bitmap
import java.io.File
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * 端侧 AI 手写分割（IS-Net 4 类：背景 / 印刷 / 手写 / 重叠）。
 * 与桌面版共用 Apache-2.0 开源模型 guoguo27/handwriting-segmenter，
 * 高置信手写决策 + 印刷体类保护，避免误删印刷题干。
 */
class HandwritingRemover(private val context: Context) : AutoCloseable {

    private val env = OrtEnvironment.getEnvironment()
    private var session: OrtSession? = null

    val ready: Boolean get() = session != null

    fun init(): String {
        if (ready) return "AI 手写分割已就绪"
        return try {
        val dir = File(context.filesDir, "models").apply { mkdirs() }
        val f = File(dir, "handwriting_segmenter.onnx")
        if (!f.exists() || f.length() == 0L) {
            context.assets.open("models/handwriting_segmenter.onnx").use { inp ->
                f.outputStream().use { inp.copyTo(it) }
            }
        }
        val opts = OrtSession.SessionOptions().apply { setIntraOpNumThreads(2) }
        session = env.createSession(f.absolutePath, opts)
        "AI 手写分割已就绪"
        } catch (e: Exception) {
            "AI 手写分割不可用：${e.message}"
        }
    }

    /** 返回与 src 同尺寸的手写掩码（BooleanArray，true 表示手写像素）。 */
    fun predictMask(src: Bitmap, strength: Int = 0): BooleanArray? {
        val sess = session ?: return null
        val longEdge = 1024
        val scale = longEdge.toFloat() / max(src.width, src.height)
        val w = max(32, (src.width * scale).roundToInt())
        val h = max(32, (src.height * scale).roundToInt())
        val small = Bitmap.createScaledBitmap(src, w, h, true)
        val argb = IntArray(w * h)
        small.getPixels(argb, 0, w, 0, 0, w, h)
        // RGB CHW: pixel/255 - 0.5
        val input = FloatArray(3 * w * h)
        for (i in 0 until w * h) {
            val p = argb[i]
            input[i] = ((p shr 16) and 0xff) / 255f - 0.5f
            input[w * h + i] = ((p shr 8) and 0xff) / 255f - 0.5f
            input[2 * w * h + i] = (p and 0xff) / 255f - 0.5f
        }
        val shape = longArrayOf(1, 3, h.toLong(), w.toLong())
        return try {
            val hwThresh = if (strength <= 0) 0.80f else if (strength == 1) 0.65f else 0.55f
            val printThresh = if (strength <= 0) 0.15f else if (strength == 1) 0.25f else 0.35f
            var probs: FloatArray? = null
            OnnxTensor.createTensor(env, java.nio.FloatBuffer.wrap(input), shape).use { t ->
                sess.run(mapOf(sess.inputNames.first() to t)).use { res ->
                    val ot = res[0] as OnnxTensor
                    probs = FloatArray(ot.floatBuffer.remaining()).also { ot.floatBuffer.get(it) }
                }
            }
            val pr = probs ?: return null
            val plane = w * h
            val out = BooleanArray(src.width * src.height)
            for (y in 0 until h) {
                val sy = (y.toFloat() / h * src.height).roundToInt().coerceIn(0, src.height - 1)
                for (x in 0 until w) {
                    val sx = (x.toFloat() / w * src.width).roundToInt().coerceIn(0, src.width - 1)
                    val off = y * w + x
                    val l0 = pr[off]; val l1 = pr[plane + off]
                    val l2 = pr[2 * plane + off]; val l3 = pr[3 * plane + off]
                    val m = max(max(l0, l1), max(l2, l3))
                    val e0 = exp(l0 - m); val e1 = exp(l1 - m)
                    val e2 = exp(l2 - m); val e3 = exp(l3 - m)
                    val sum = e0 + e1 + e2 + e3
                    val p1 = e1 / sum
                    val inkProb = (e2 + e3) / sum
                    if (inkProb > hwThresh && p1 < printThresh) {
                        out[sy * src.width + sx] = true
                    }
                }
            }
            // 1 像素膨胀覆盖抗锯齿边缘
            val dil = out.copyOf()
            for (y in 1 until src.height - 1) {
                val row = y * src.width
                for (x in 1 until src.width - 1) {
                    val i = row + x
                    if (out[i - 1] || out[i + 1] || out[i - src.width] || out[i + src.width]) dil[i] = true
                }
            }
            dil
        } catch (e: Exception) {
            null
        }
    }

    override fun close() {
        session?.close()
        session = null
    }
}
