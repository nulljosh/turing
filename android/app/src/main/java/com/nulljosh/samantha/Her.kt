package com.nulljosh.samantha

import android.annotation.SuppressLint
import android.content.Context
import android.webkit.JavascriptInterface
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebView
import android.webkit.WebViewClient
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONObject
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.atomic.AtomicInteger

/** What her router makes of one line. */
sealed interface Route {
    /** An exact command: the tool, its argument, and whether her script can run it without a computer. */
    data class Tool(val name: String, val arg: String, val here: Boolean) : Route

    /** A quick exact answer that needs no tool: arithmetic, a percentage, the time. */
    data class Say(val text: String) : Route

    /** Several steps, which the Mac plans. */
    data object Agent : Route

    /** Not a command. */
    data object None : Route
}

/**
 * Her exact router and tools, straight from web/samantha.js: the file the landing page runs and the Mac is checked against
 * word for word. It runs in a hidden web view with the network switched off, because that is the JavaScript engine every
 * Android phone already has. What you ask her to remember stays in that view's own storage on this phone.
 */
class Her(private val app: Context) {
    private var web: WebView? = null
    private var ready = CompletableDeferred<Unit>()
    private val waiting = ConcurrentHashMap<Int, CompletableDeferred<String?>>()
    private val count = AtomicInteger()

    private inner class Ear {
        /** Her script's answer to call [id], as {"v": ...}. */
        @JavascriptInterface
        fun said(id: Int, json: String?) {
            waiting.remove(id)?.complete(json)
        }
    }

    @SuppressLint("SetJavaScriptEnabled", "JavascriptInterface")
    private fun open(): WebView = web ?: WebView(app).also { view ->
        ready = CompletableDeferred()
        view.settings.run {
            javaScriptEnabled = true
            domStorageEnabled = true
            blockNetworkLoads = true
            allowFileAccess = false
            allowContentAccess = false
        }
        view.addJavascriptInterface(Ear(), "Ear")
        view.webViewClient = object : WebViewClient() {
            override fun onPageFinished(v: WebView, url: String?) {
                val script = app.assets.open("samantha.js").bufferedReader().use { it.readText() }
                v.evaluateJavascript(script) { ready.complete(Unit) }
            }

            // Android may end the web view's process to get memory back. The next question opens a fresh one.
            override fun onRenderProcessGone(v: WebView, detail: RenderProcessGoneDetail): Boolean {
                web = null
                v.destroy()
                waiting.values.forEach { it.complete(null) }
                waiting.clear()
                return true
            }
        }
        view.loadDataWithBaseURL("https://samantha.invalid/", "<!doctype html><title>Samantha</title>", "text/html", "utf-8", null)
        web = view
    }

    /** Evaluates one expression in her script and returns what it gives, waiting if it is a promise. Null when it fails. */
    private suspend fun eval(expression: String): Any? = withContext(Dispatchers.Main) {
        val view = open()
        withTimeoutOrNull(10_000) {
            ready.await()
            val id = count.incrementAndGet()
            val answer = CompletableDeferred<String?>().also { waiting[id] = it }
            view.evaluateJavascript("Promise.resolve().then(()=>($expression)).then(v=>Ear.said($id,JSON.stringify({v:v===undefined?null:v})),()=>Ear.said($id,null))", null)
            answer.await()?.let { JSONObject(it).opt("v") }?.takeIf { it != JSONObject.NULL }
        }
    }

    /** What the exact router makes of [text], the same answer the Mac gives. */
    suspend fun route(text: String): Route {
        val r = eval(
            "(q=>{const S=window.Samantha,r=S.route(q);if(r&&r.agent)return{agent:true};" +
                "if(r&&r.tool)return{tool:r.tool,arg:String(r.arg==null?'':r.arg),here:typeof S.util[r.tool]==='function'&&S.util.NEEDS_MAC.indexOf(r.tool)<0};" +
                "const e=S.exact(q);return e?{say:String(e)}:null})(${JSONObject.quote(text)})",
        ) as? JSONObject ?: return Route.None
        return when {
            r.optBoolean("agent") -> Route.Agent
            r.has("tool") -> Route.Tool(r.getString("tool"), r.getString("arg"), r.optBoolean("here"))
            else -> Route.Say(r.getString("say"))
        }
    }

    /** Runs one exact tool: the same words the Mac's Python version says. */
    suspend fun run(tool: String, arg: String): String? =
        eval("window.Samantha.util[${JSONObject.quote(tool)}](${JSONObject.quote(arg)})")?.toString()

    /** The address a name or a link means, or null when it is neither. */
    suspend fun address(target: String): String? = eval("window.Samantha.urlOf(${JSONObject.quote(target)})") as? String
}
