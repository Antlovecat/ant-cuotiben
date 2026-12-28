package com.cuotistudio.app.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import android.graphics.Bitmap
import java.io.File
import java.io.FileOutputStream

data class Notebook(val id: String, val name: String, val subject: String, val createdAt: String)
data class Question(
    val id: String,
    val notebookId: String,
    val number: String,
    val text: String,
    val latex: String,
    val imagePath: String,
    val source: String,
    val blankLines: Int = 2,
    val createdAt: String
)

class DbHelper(context: Context) : SQLiteOpenHelper(context, "cuoti.db", null, 1) {
    private val imageDir = File(context.filesDir, "images").apply { mkdirs() }

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("""CREATE TABLE notebooks (id TEXT PRIMARY KEY, name TEXT, subject TEXT, created_at TEXT)""")
        db.execSQL("""CREATE TABLE questions (
            id TEXT PRIMARY KEY, notebook_id TEXT, number TEXT, text TEXT, latex TEXT,
            image_path TEXT, source TEXT, blank_lines INTEGER, created_at TEXT)""")
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {}

    fun saveImage(bitmap: Bitmap, id: String): String {
        val f = File(imageDir, "$id.jpg")
        FileOutputStream(f).use { bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it) }
        return f.absolutePath
    }

    fun listNotebooks(): List<Notebook> {
        readableDatabase.rawQuery(
            "SELECT n.*, (SELECT COUNT(*) FROM questions q WHERE q.notebook_id=n.id) AS cnt FROM notebooks n ORDER BY n.created_at DESC",
            null
        ).use { c ->
            val out = mutableListOf<Notebook>()
            while (c.moveToNext()) {
                out.add(Notebook(c.getString(0), c.getString(1), c.getString(2), c.getString(3)))
            }
            return out
        }
    }

    fun notebookQuestionCount(id: String): Int {
        writableDatabase.rawQuery("SELECT COUNT(*) FROM questions WHERE notebook_id=?", arrayOf(id)).use {
            return if (it.moveToFirst()) it.getInt(0) else 0
        }
    }

    fun createNotebook(name: String, subject: String = ""): Notebook {
        val id = java.util.UUID.randomUUID().toString().take(12)
        val now = java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss", java.util.Locale.CHINA).format(java.util.Date())
        val v = ContentValues().apply {
            put("id", id); put("name", name); put("subject", subject); put("created_at", now)
        }
        writableDatabase.insert("notebooks", null, v)
        return Notebook(id, name, subject, now)
    }

    fun deleteNotebook(id: String) {
        writableDatabase.delete("questions", "notebook_id=?", arrayOf(id))
        writableDatabase.delete("notebooks", "id=?", arrayOf(id))
    }

    fun listQuestions(notebookId: String): List<Question> {
        writableDatabase.rawQuery(
            "SELECT * FROM questions WHERE notebook_id=? ORDER BY created_at DESC", arrayOf(notebookId)
        ).use { c ->
            val out = mutableListOf<Question>()
            while (c.moveToNext()) {
                out.add(Question(
                    id = c.getString(0), notebookId = c.getString(1), number = c.getString(2),
                    text = c.getString(3) ?: "", latex = c.getString(4) ?: "",
                    imagePath = c.getString(5) ?: "", source = c.getString(6) ?: "",
                    blankLines = c.getInt(7), createdAt = c.getString(8) ?: ""
                ))
            }
            return out
        }
    }

    fun addQuestion(q: Question): Question {
        val v = ContentValues().apply {
            put("id", q.id); put("notebook_id", q.notebookId); put("number", q.number)
            put("text", q.text); put("latex", q.latex); put("image_path", q.imagePath)
            put("source", q.source); put("blank_lines", q.blankLines); put("created_at", q.createdAt)
        }
        writableDatabase.insert("questions", null, v)
        return q
    }

    fun updateQuestion(id: String, number: String, text: String, latex: String) {
        val v = ContentValues().apply {
            put("number", number); put("text", text); put("latex", latex)
        }
        writableDatabase.update("questions", v, "id=?", arrayOf(id))
    }

    fun updateQuestionImage(id: String, imagePath: String) {
        writableDatabase.update("questions", ContentValues().apply { put("image_path", imagePath) }, "id=?", arrayOf(id))
    }

    fun deleteQuestion(id: String) {
        writableDatabase.delete("questions", "id=?", arrayOf(id))
    }
}
