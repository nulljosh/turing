package com.nulljosh.samantha

import android.content.ActivityNotFoundException
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.net.Uri
import android.os.BatteryManager
import android.provider.AlarmClock
import kotlin.math.roundToInt

/** What she does with the phone itself: open an app or a site, start a timer, set the volume, read the battery. */
class Phone(private val app: Context, private val her: Her) {
    private val tools = setOf("open_app", "open_url", "web_search", "timer", "set_volume", "battery", "clipboard")

    /** True when this phone can do [tool] on its own. */
    fun can(tool: String) = tool in tools

    /** Does it, and says what happened. */
    suspend fun run(tool: String, arg: String): String = when (tool) {
        "open_app" -> openApp(arg) ?: missing(arg)
        "open_url" -> her.address(arg)?.let { openSite(it) } ?: openApp(arg) ?: if (arg.trim().endsWith(" app", true)) missing(arg) else search(arg)
        "web_search" -> search(arg)
        "timer" -> timer(arg)
        "set_volume" -> volume(arg)
        "battery" -> battery()
        "clipboard" -> clipboard()
        else -> "I can't do that on a phone yet."
    }

    private fun start(intent: Intent) = try {
        app.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        true
    } catch (e: ActivityNotFoundException) {
        false
    } catch (e: SecurityException) {
        false
    }

    private fun openApp(name: String): String? {
        val wanted = name.trim().lowercase().removePrefix("the ").removePrefix("my ").removeSuffix(" app")
        if (wanted.isEmpty()) return null
        val pm = app.packageManager
        val found = pm.queryIntentActivities(Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0)
            .map { it.loadLabel(pm).toString() to it.activityInfo.packageName }
            .filter { it.second != app.packageName }
        val hit = found.firstOrNull { it.first.lowercase() == wanted }
            ?: found.filter { it.first.lowercase().startsWith(wanted) }.minByOrNull { it.first.length } ?: return null
        val intent = pm.getLaunchIntentForPackage(hit.second) ?: return null
        return if (start(intent)) "Opened ${hit.first}." else null
    }

    private fun missing(name: String) = "There is no app called \"${name.trim().removeSuffix(" app")}\" on this phone."

    private fun openSite(url: String): String? {
        val uri = Uri.parse(url)
        if (uri.scheme != "https" && uri.scheme != "http") return null   // a link may open a page, never another app's door
        return if (start(Intent(Intent.ACTION_VIEW, uri))) "Opened ${uri.host?.removePrefix("www.") ?: url}." else "There is no browser on this phone."
    }

    private fun search(words: String): String {
        val url = Uri.parse("https://www.google.com/search").buildUpon().appendQueryParameter("q", words).build()
        return if (start(Intent(Intent.ACTION_VIEW, url))) "Searching for \"$words\"." else "There is no browser on this phone."
    }

    private fun timer(minutes: String): String {
        val seconds = minutes.trim().toDoubleOrNull()?.let { it * 60 } ?: return "\"$minutes\" is not a length of time."
        if (seconds < 1 || seconds > 86_400) return "A timer runs from a second to a day."
        val whole = seconds.roundToInt()
        val intent = Intent(AlarmClock.ACTION_SET_TIMER).putExtra(AlarmClock.EXTRA_LENGTH, whole).putExtra(AlarmClock.EXTRA_SKIP_UI, true)
        val said = if (whole % 60 == 0) (whole / 60).let { "$it minute${if (it == 1) "" else "s"}" } else "$whole second${if (whole == 1) "" else "s"}"
        return if (start(intent)) "Timer set for $said." else "This phone has no clock app that takes a timer from me."
    }

    private fun volume(level: String): String {
        val audio = app.getSystemService(AudioManager::class.java)
        val top = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        val now = audio.getStreamVolume(AudioManager.STREAM_MUSIC) * 100 / top
        val to = when (level.trim().lowercase()) {
            "up" -> now + 10
            "down" -> now - 10
            else -> level.trim().removeSuffix("%").toDoubleOrNull()?.roundToInt() ?: return "Give me a number from 0 to 100."
        }.coerceIn(0, 100)
        return try {
            audio.setStreamVolume(AudioManager.STREAM_MUSIC, (to * top / 100.0).roundToInt(), 0)
            "Volume at $to."
        } catch (e: SecurityException) {
            "Do Not Disturb is on, so I can't change the volume."
        }
    }

    private fun battery(): String {
        val power = app.getSystemService(BatteryManager::class.java)
        val left = power.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        return "Battery at $left percent${if (power.isCharging) ", charging" else ""}."
    }

    private fun clipboard(): String {
        val clip = app.getSystemService(ClipboardManager::class.java).primaryClip
        val text = clip?.takeIf { it.itemCount > 0 }?.getItemAt(0)?.coerceToText(app)?.toString().orEmpty()
        return text.ifBlank { "Your clipboard is empty." }
    }
}
