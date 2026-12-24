package com.nulljosh.samantha

import android.content.Context
import android.net.Uri
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.withContext
import org.json.JSONException
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.UUID
import javax.crypto.Mac as Hmac
import javax.crypto.spec.SecretKeySpec

/** Where your Mac is, and the secret that proves this phone is yours. */
data class Pairing(val host: String, val port: Int, val token: String) {
    /** Remembers it in this app's private settings. */
    fun save(app: Context) = settings(app).edit().putString("host", host).putInt("port", port).putString("token", token).apply()

    companion object {
        private fun settings(app: Context) = app.getSharedPreferences("mac", Context.MODE_PRIVATE)

        /** The saved Mac, if there is one. */
        fun load(app: Context): Pairing? = settings(app).run { of(getString("host", ""), getInt("port", 8128), getString("token", "")) }

        /** Forgets the Mac. */
        fun forget(app: Context) = settings(app).edit().clear().apply()

        /** A usable pairing, or null. The address must be on your own network: plain HTTP goes nowhere else. */
        fun of(host: String?, port: Int, token: String?): Pairing? {
            val h = host?.trim()?.lowercase().orEmpty()
            val t = token?.trim().orEmpty()
            return if (isNear(h) && port in 1..65535 && t.isNotEmpty() && t.length <= 256) Pairing(h, port, t) else null
        }

        /** samantha://pair?host=...&port=...&token=..., the code the Mac app shows. */
        fun of(link: Uri): Pairing? {
            if (link.scheme != "samantha" || link.host != "pair" || link.isOpaque) return null
            return of(link.getQueryParameter("host"), link.getQueryParameter("port")?.toIntOrNull() ?: 8128, link.getQueryParameter("token"))
        }

        /** Home networks, this phone, Tailscale's range, and .local names. */
        fun isNear(host: String): Boolean {
            if (Regex("[a-z0-9-]+\\.local").matches(host)) return true
            if (!Regex("\\d{1,3}(\\.\\d{1,3}){3}").matches(host)) return false
            val (a, b, c, d) = host.split(".").map { it.toInt() }
            if (listOf(a, b, c, d).any { it > 255 }) return false
            return a == 10 || a == 127 || a == 192 && b == 168 || a == 172 && b in 16..31 || a == 100 && b in 64..127 || a == 169 && b == 254
        }
    }
}

/** One line of the Mac's answer as it comes. */
sealed interface MacSays {
    data class Working(val what: String) : MacSays
    data class Confirm(val name: String, val args: List<String>, val note: String?) : MacSays
    data class Answer(val text: String) : MacSays
}

/** Something to tell you, in a sentence. */
class MacTrouble(message: String) : IOException(message)

/** The wire to your Mac: app/phone_bridge.py's three routes, every request signed, answers streamed as they are written. */
class MacBridge(private val pairing: Pairing) {
    @Volatile private var open: HttpURLConnection? = null

    private fun hex(bytes: ByteArray) = bytes.joinToString("") { "%02x".format(it) }

    private fun request(method: String, path: String, body: String, wait: Int): HttpURLConnection {
        val stamp = (System.currentTimeMillis() / 1000).toString()
        val nonce = UUID.randomUUID().toString().replace("-", "")
        val bytes = body.toByteArray()
        val hash = hex(MessageDigest.getInstance("SHA-256").digest(bytes))
        val hmac = Hmac.getInstance("HmacSHA256").apply { init(SecretKeySpec(pairing.token.toByteArray(), "HmacSHA256")) }
        val c = URL("http", pairing.host, pairing.port, path).openConnection() as HttpURLConnection
        c.requestMethod = method
        c.instanceFollowRedirects = false
        c.connectTimeout = 8_000
        c.readTimeout = wait
        c.setRequestProperty("X-Samantha-Time", stamp)
        c.setRequestProperty("X-Samantha-Nonce", nonce)
        c.setRequestProperty("X-Samantha-Sig", hex(hmac.doFinal("$method|$path|$stamp|$nonce|$hash".toByteArray())))
        c.setRequestProperty("Content-Type", "application/json")
        if (bytes.isNotEmpty()) {
            c.doOutput = true
            c.outputStream.use { it.write(bytes) }
        }
        when (val code = c.responseCode) {
            200 -> return c
            401 -> throw MacTrouble("Your Mac did not accept this phone. Pair it again from File > Pair iPhone on the Mac.")
            409 -> throw MacTrouble("She is still on the last question.")
            else -> throw MacTrouble("Your Mac answered with an error ($code).")
        }
    }

    /** One question to the Mac, and everything it says on the way to the answer. */
    fun ask(text: String): Flow<MacSays> = flow {
        val c = request("POST", "/v1/ask", JSONObject().put("ask", text).toString(), 300_000)
        open = c
        try {
            c.inputStream.bufferedReader().useLines { lines ->
                for (line in lines) {
                    currentCoroutineContext().ensureActive()
                    if (!line.startsWith("data: ")) continue
                    val says = parse(line.drop(6)) ?: continue
                    emit(says)
                    if (says is MacSays.Answer) return@flow
                }
            }
            throw MacTrouble("The connection dropped before she answered.")
        } finally {
            open = null
            c.disconnect()
        }
    }.flowOn(Dispatchers.IO)

    private fun parse(json: String): MacSays? = try {
        val o = JSONObject(json)
        val confirm = o.optJSONObject("confirm")
        when {
            o.has("working") -> MacSays.Working(o.getString("working"))
            confirm != null -> {
                val args = confirm.optJSONArray("args")
                MacSays.Confirm(confirm.optString("name"), (0 until (args?.length() ?: 0)).map { args!!.get(it).toString() }, if (confirm.isNull("note")) null else confirm.optString("note").ifEmpty { null })
            }
            o.has("answer") -> MacSays.Answer(o.getString("answer"))
            else -> null
        }
    } catch (e: JSONException) {
        null
    }

    /** Your yes or no to what she wants to do. No answer at all is a no: the Mac waits two minutes. */
    suspend fun confirm(yes: Boolean) = withContext(Dispatchers.IO) { request("POST", "/v1/confirm", JSONObject().put("yes", yes).toString(), 15_000).disconnect() }

    /** The version of the Mac that answered. */
    suspend fun ping(): String = withContext(Dispatchers.IO) {
        val c = request("GET", "/v1/ping", "", 8_000)
        try {
            JSONObject(c.inputStream.bufferedReader().readText()).optString("version", "?")
        } catch (e: JSONException) {
            "?"
        } finally {
            c.disconnect()
        }
    }

    /** Hangs up now, whatever it is waiting for. */
    fun drop() {
        open?.disconnect()
    }
}
