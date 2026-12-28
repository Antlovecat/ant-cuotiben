package com.cuotistudio.app.print

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.pdf.PdfDocument
import com.cuotistudio.app.data.Question
import java.io.File
import java.io.FileOutputStream
import kotlin.math.max
import kotlin.math.min

/** A4 打印版生成：一页一列 / 一页两列；中文用系统字体渲染为位图以避免 PDF 字库缺字。 */
object PrintPdf {

    private const val PAGE_W = 595  // A4 72dpi
    private const val PAGE_H = 842
    private const val MARGIN = 34
    private const val GAP = 14

    fun build(questions: List<Question>, columns: Int, subtitle: String, outFile: File): File {
        val doc = PdfDocument()
        val cols = if (columns == 1) 1 else 2
        val colW = (PAGE_W - 2 * MARGIN - GAP * (cols - 1)) / cols
        val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textSize = 10.5f; color = Color.rgb(28, 28, 32)
        }
        val headPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textSize = 12f; color = Color.rgb(20, 60, 130); isFakeBoldText = true
        }
        val titlePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textSize = 15f; color = Color.rgb(24, 24, 28); isFakeBoldText = true
        }
        val linePaint = Paint().apply { color = Color.rgb(210, 214, 220); strokeWidth = 0.6f }

        var page = newPage(doc, titlePaint, subtitle)
        var canvas = page.canvas
        var colYs = IntArray(cols) { MARGIN + 42 }
        var currentCol = 0

        fun resetPage() {
            doc.finishPage(page)
            page = newPage(doc, titlePaint, subtitle)
            canvas = page.canvas
            colYs = IntArray(cols) { MARGIN + 42 }
            currentCol = 0
        }

        for (q in questions) {
            val img = decode(q.imagePath)
            val textLines = wrapChinese(q.text.ifBlank { "（原题图片见下方）" }, textPaint, colW - 16)
            val textH = textLines.size * 15 + 8
            val imgH = if (img != null) {
                val scale = min((colW - 16).toFloat() / img.width, 260f / img.height)
                (img.height * scale).toInt()
            } else 0
            val need = 30 + textH + imgH + 26 + q.blankLines * 22

            var placed = false
            for (attempt in 0 until cols) {
                val c = (currentCol + attempt) % cols
                if (colYs[c] + need <= PAGE_H - MARGIN) {
                    currentCol = c
                    placed = true
                    break
                }
            }
            if (!placed) resetPage()

            val x = MARGIN + currentCol * (colW + GAP)
            var y = colYs[currentCol]
            canvas.drawText("第 ${q.number.ifBlank { "?" }} 题", x.toFloat(), y.toFloat(), headPaint)
            y += 18
            for (line in textLines) {
                canvas.drawText(line, x.toFloat(), y.toFloat(), textPaint)
                y += 15
            }
            if (img != null) {
                val scale = min((colW - 16).toFloat() / img.width, 260f / img.height)
                val dw = max(1, (img.width * scale).toInt())
                val dh = max(1, (img.height * scale).toInt())
                val scaled = Bitmap.createScaledBitmap(img, dw, dh, true)
                canvas.drawBitmap(scaled, x.toFloat(), y.toFloat(), null)
                y += dh + 6
                if (scaled != img) scaled.recycle()
            }
            repeat(max(0, q.blankLines)) {
                canvas.drawLine(x.toFloat(), (y + 18).toFloat(), (x + colW).toFloat(), (y + 18).toFloat(), linePaint)
                y += 22
            }
            colYs[currentCol] = y + 16
        }
        doc.finishPage(page)
        doc.writeTo(FileOutputStream(outFile))
        doc.close()
        return outFile
    }

    private fun newPage(doc: PdfDocument, titlePaint: Paint, subtitle: String): PdfDocument.Page {
        val page = doc.startPage(PdfDocument.PageInfo.Builder(PAGE_W, PAGE_H, 1).create())
        val c = page.canvas
        c.drawColor(Color.WHITE)
        c.drawText("错题工坊 · 打印版", MARGIN.toFloat(), (MARGIN + 8).toFloat(), titlePaint)
        c.drawText(subtitle, MARGIN.toFloat(), (MARGIN + 26).toFloat(),
            Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = 9.5f; color = Color.GRAY })
        c.drawLine(MARGIN.toFloat(), (MARGIN + 34).toFloat(), (PAGE_W - MARGIN).toFloat(), (MARGIN + 34).toFloat(),
            Paint().apply { color = Color.rgb(200, 205, 212); strokeWidth = 0.8f })
        return page
    }

    private fun wrapChinese(text: String, paint: Paint, maxWidth: Int): List<String> {
        val out = mutableListOf<String>()
        for (paragraph in text.split("\n")) {
            var line = ""
            for (ch in paragraph) {
                val next = line + ch
                if (paint.measureText(next) > maxWidth && line.isNotEmpty()) {
                    out.add(line)
                    line = ch.toString()
                } else line = next
            }
            if (line.isNotEmpty()) out.add(line)
        }
        return out.ifEmpty { listOf("") }
    }

    private fun decode(path: String): Bitmap? {
        if (path.isBlank() || !File(path).exists()) return null
        val opts = android.graphics.BitmapFactory.Options().apply { inSampleSize = 2 }
        return android.graphics.BitmapFactory.decodeFile(path, opts)
    }
}
