package com.nulljosh.samantha

import android.content.Context
import android.util.AtomicFile
import org.json.JSONArray
import org.json.JSONException
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.util.UUID

/** One line in a chat. [tool] is the exact tool that answered; [model] is what answered on the Mac. */
data class Message(val mine: Boolean, val text: String, val tool: String? = null, val model: String? = null, val id: String = UUID.randomUUID().toString())

/** A chat, named after the first thing you said. */
data class Chat(val id: String = UUID.randomUUID().toString(), val started: Long = System.currentTimeMillis(), val messages: List<Message> = emptyList()) {
    val title: String get() = messages.firstOrNull { it.mine }?.text?.take(48) ?: "New chat"
}

/** Past chats: one JSON file each, in this app's own folder and nowhere else. */
class Chats(app: Context) {
    private val folder = File(app.filesDir, "chats").apply { mkdirs() }

    /** Every chat, newest first. A damaged file is skipped, never a crash. */
    fun all(): List<Chat> = folder.listFiles { f -> f.extension == "json" }.orEmpty().mapNotNull { read(it) }.sortedByDescending { it.started }

    /** Keeps [chat]. An empty one is not worth a file. */
    fun save(chat: Chat) {
        if (chat.messages.isEmpty()) return
        val lines = JSONArray()
        chat.messages.forEach { m ->
            lines.put(JSONObject().put("id", m.id).put("mine", m.mine).put("text", m.text).putOpt("tool", m.tool).putOpt("model", m.model))
        }
        val file = AtomicFile(File(folder, "${chat.id}.json"))
        try {
            val out = file.startWrite()
            out.write(JSONObject().put("id", chat.id).put("started", chat.started).put("messages", lines).toString().toByteArray())
            file.finishWrite(out)
        } catch (e: IOException) {
            // the phone is full: the chat stays on screen, it just isn't kept
        }
    }

    /** Removes [chat] from the phone. */
    fun delete(chat: Chat) {
        AtomicFile(File(folder, "${chat.id}.json")).delete()
    }

    private fun read(file: File): Chat? = try {
        val o = JSONObject(String(AtomicFile(file).readFully()))
        val lines = o.getJSONArray("messages")
        Chat(o.getString("id"), o.getLong("started"), (0 until lines.length()).map { i ->
            val m = lines.getJSONObject(i)
            Message(m.getBoolean("mine"), m.getString("text"), m.optString("tool").ifEmpty { null }, m.optString("model").ifEmpty { null }, m.getString("id"))
        })
    } catch (e: JSONException) {
        null
    } catch (e: IOException) {
        null
    }
}
