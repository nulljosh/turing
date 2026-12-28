package com.nulljosh.samantha

import android.app.Application
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.IOException

/** Everything on screen, and one turn of the conversation: her exact tools first, then the phone's own, then your Mac. */
class Store(app: Application) : AndroidViewModel(app) {
    private val shelf = Chats(app)
    private val her = Her(app)
    private val phone = Phone(app, her)
    private var turn: Job? = null
    private var line: MacBridge? = null

    var chats by mutableStateOf(emptyList<Chat>())
        private set
    var chat by mutableStateOf(Chat())
        private set
    var pairing by mutableStateOf(Pairing.load(app))
        private set

    /** A scanned code, waiting for your yes. */
    var offer by mutableStateOf<Pairing?>(null)
        private set

    /** What the Mac wants to do, waiting for your yes. */
    var question by mutableStateOf<MacSays.Confirm?>(null)
        private set

    /** "time_in(tokyo)" while she works. */
    var working by mutableStateOf<String?>(null)
        private set
    var busy by mutableStateOf(false)
        private set

    /** Sent while she was busy: each goes when the one before it is done. */
    var waiting by mutableStateOf(listOf<String>())
        private set
    var trouble by mutableStateOf<String?>(null)
        private set

    init {
        viewModelScope.launch { chats = withContext(Dispatchers.IO) { shelf.all() } }
    }

    /** One turn. */
    fun send(text: String) {
        // phone keyboards curl quotes, and her router expects straight ones
        val said = text.trim().replace(Regex("[\u2018\u2019]"), "'").replace(Regex("[\u201C\u201D]"), "\"").take(4000)
        if (said.isEmpty()) return
        if (busy) {
            waiting = waiting + said
            return
        }
        busy = true
        trouble = null
        chat = chat.copy(messages = chat.messages + Message(true, said))
        turn = viewModelScope.launch {
            try {
                answer(said)
            } catch (e: CancellationException) {
                throw e
            } catch (e: IOException) {
                trouble = if (e is MacTrouble) e.message else "I can't reach your Mac. Is it on, on the same Wi-Fi, with Pair iPhone open?"
            } finally {
                busy = false
                working = null
                question = null
                keep()
                waiting.firstOrNull()?.let { next ->
                    waiting = waiting.drop(1)
                    send(next)
                }
            }
        }
    }

    /** Takes back one that waits. */
    fun takeBack(i: Int) {
        waiting = waiting.filterIndexed { n, _ -> n != i }
    }

    private suspend fun answer(said: String) {
        when (val route = her.route(said)) {
            is Route.Say -> reply(route.text)
            is Route.Tool -> {
                val call = "${route.name}(${route.arg})"
                working = call
                when {
                    route.here -> reply(her.run(route.name, route.arg) ?: "That did not work.", tool = call)
                    phone.can(route.name) -> reply(phone.run(route.name, route.arg), tool = call)
                    pairing != null -> askMac(said)
                    else -> reply("That one needs your computer. Pair your Mac in Settings and ask again.")
                }
            }
            Route.Agent, Route.None -> if (pairing != null) askMac(said) else reply(
                if (route == Route.Agent) "That takes a few steps on a computer. Pair your Mac in Settings and ask again."
                else "I can't answer that on the phone alone yet. Pair your Mac in Settings, or ask me for a time, a sum, a conversion or an app.",
            )
        }
    }

    private suspend fun askMac(said: String) {
        val bridge = MacBridge(pairing ?: return).also { line = it }
        var tool: String? = null
        working = "Asking your Mac"
        bridge.ask(said).collect { says ->
            when (says) {
                is MacSays.Working -> {
                    working = says.what
                    if ('(' in says.what) tool = says.what
                }
                is MacSays.Confirm -> question = says
                is MacSays.Answer -> {
                    val by = Regex("\\s*\\(Answered by (.+?) on this Mac(?:, not by me)?\\.\\)\\s*$").find(says.text)
                    reply(if (by == null) says.text else says.text.substring(0, by.range.first), tool, by?.let { "${it.groupValues[1]} on your Mac" })
                }
            }
        }
    }

    private fun reply(text: String, tool: String? = null, model: String? = null) {
        chat = chat.copy(messages = chat.messages + Message(false, text, tool, model))
    }

    /** Stops her. What is on screen stays, and anything waiting for a yes gets a no. */
    fun stop() {
        val was = question != null
        question = null
        val bridge = line
        turn?.cancel()
        viewModelScope.launch(Dispatchers.IO) {
            if (was) runCatching { bridge?.confirm(false) }
            bridge?.drop()
        }
    }

    /** Your answer to her question. */
    fun confirm(yes: Boolean) {
        question = null
        val bridge = line ?: return
        viewModelScope.launch {
            try {
                bridge.confirm(yes)
            } catch (e: IOException) {
                trouble = "Your answer did not reach the Mac, so nothing was done."
            }
        }
    }

    private fun keep() {
        val now = chat
        viewModelScope.launch {
            chats = withContext(Dispatchers.IO) {
                shelf.save(now)
                shelf.all()
            }
        }
    }

    /** An empty page. */
    fun newChat() {
        if (!busy) chat = Chat()
        trouble = null
    }

    /** Back to an old one. */
    fun open(old: Chat) {
        if (!busy) chat = old
        trouble = null
    }

    /** Gone for good. */
    fun delete(old: Chat) {
        if (busy && old.id == chat.id) return
        if (old.id == chat.id) chat = Chat()
        viewModelScope.launch {
            chats = withContext(Dispatchers.IO) {
                shelf.delete(old)
                shelf.all()
            }
        }
    }

    /** A link was opened. Any web page could open one, so it only ever asks. */
    fun heard(link: Uri) {
        val mac = Pairing.of(link)
        if (mac == null) trouble = "That pairing code is not one of mine." else offer = mac
    }

    /** Your answer to "Pair with this Mac?". */
    fun pair(yes: Boolean) {
        val mac = offer
        offer = null
        if (yes && mac != null) use(mac)
    }

    /** Keeps [mac] and tries it, a few times, because the Mac may still be opening its door. */
    fun use(mac: Pairing) {
        mac.save(getApplication())
        pairing = mac
        trouble = null
        viewModelScope.launch {
            repeat(3) { go ->
                try {
                    MacBridge(mac).ping()
                    return@launch
                } catch (e: IOException) {
                    if (go == 2 && pairing == mac) trouble = if (e is MacTrouble) e.message else "I can't reach your Mac at ${mac.host} yet."
                }
                delay(1500)
            }
        }
    }

    /** Forgets the Mac. */
    fun unpair() {
        Pairing.forget(getApplication())
        pairing = null
        trouble = null
    }
}
