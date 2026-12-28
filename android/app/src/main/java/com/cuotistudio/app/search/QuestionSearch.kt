package com.cuotistudio.app.search

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import com.cuotistudio.app.image.ImageProcessor
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.util.concurrent.TimeUnit
import kotlin.math.min

data class SearchCandidate(val url: String, val bitmap: Bitmap, val clarity: Float)

/** 全网搜索题目原型配图，并按清晰度排序筛选。 */
object QuestionSearch {

    private const val UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"

    fun search(query: String, topN: Int = 6): List<SearchCandidate> {
        val q = query.trim().take(120).replace(Regex("\\s+"), " ")
        if (q.isEmpty()) return emptyList()
        val html = fetch("https://www.bing.com/images/search?q=" + URLEncoder.encode(q, "UTF-8") + "&form=HDRSC3")
            ?: return emptyList()
        // Bing 图片结果以 m="{...murl...}" 或 murl&quot;:&quot;... 形式出现
        val urls = LinkedHashSet<String>()
        val mRegex = Regex("""m="(\{[^"]+\})"|murl&quot;:&quot;([^&]+)&quot;""")
        for (m in mRegex.findAll(html)) {
            val raw = m.groupValues[1].ifEmpty { m.groupValues[2] }
                .replace("&quot;", "\"").replace("\\/", "/")
            val u = if (raw.startsWith("{")) {
                Regex(""""murl"\s*:\s*"([^"]+)"""").find(raw)?.groupValues?.get(1)
            } else raw
            if (u != null && u.startsWith("http") && !u.contains("bing.com/th?")) urls.add(u)
            if (urls.size >= 14) break
        }
        val out = mutableListOf<SearchCandidate>()
        for (u in urls.take(14)) {
            val bmp = fetchBitmap(u) ?: continue
            if (bmp.width < 120 || bmp.height < 80) continue
            out.add(SearchCandidate(u, bmp, ImageProcessor.clarityScore(bmp)))
            if (out.size >= topN * 2) break
        }
        return out.sortedByDescending { it.clarity }.take(topN)
    }

    private fun fetch(urlStr: String): String? = try {
        val conn = URL(urlStr).openConnection() as HttpURLConnection
        conn.connectTimeout = 6000
        conn.readTimeout = 8000
        conn.setRequestProperty("User-Agent", UA)
        conn.setRequestProperty("Accept-Language", "zh-CN,zh;q=0.9")
        if (conn.responseCode in 200..299) {
            BufferedReader(InputStreamReader(conn.inputStream, Charsets.UTF_8)).use { br ->
                val sb = StringBuilder()
                var line: String?
                while (br.readLine().also { line = it } != null) {
                    sb.append(line).append('\n')
                    if (sb.length > 1_200_000) break
                }
                sb.toString()
            }
        } else null
    } catch (_: Exception) { null }

    private fun fetchBitmap(urlStr: String): Bitmap? = try {
        val conn = URL(urlStr).openConnection() as HttpURLConnection
        conn.connectTimeout = 5000
        conn.readTimeout = 7000
        conn.setRequestProperty("User-Agent", UA)
        if (conn.responseCode in 200..299) {
            val bytes = java.io.ByteArrayOutputStream().use { bos ->
                conn.inputStream.use { input ->
                    val buf = ByteArray(16 * 1024)
                    var total = 0
                    while (true) {
                        val n = input.read(buf)
                        if (n <= 0 || total + n > 4_000_000) break
                        bos.write(buf, 0, n)
                        total += n
                    }
                }
                bos.toByteArray()
            }
            val opts = BitmapFactory.Options().apply { inSampleSize = 2 }
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, opts)
        } else null
    } catch (_: Exception) { null }
}
