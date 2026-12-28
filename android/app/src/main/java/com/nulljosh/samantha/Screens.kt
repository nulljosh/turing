package com.nulljosh.samantha

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.ime
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.union
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DrawerValue
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.ModalNavigationDrawer
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberDrawerState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch
import java.util.Calendar

private class Starter(val title: String, val ask: String)

private val starters = listOf(
    Starter("Time in Tokyo", "What time is it in Tokyo"), Starter("Days until Christmas", "How many days until Christmas"),
    Starter("5 miles in km", "Convert 5 miles to km"), Starter("15% of 240", "What's 15% of 240"),
)

/** The app: the bar, a greeting or the conversation, the composer, past chats in a drawer, and settings over it all. */
@Composable
fun Root(store: Store) {
    val l = look()
    val drawer = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()
    val keys = LocalSoftwareKeyboardController.current
    var settings by rememberSaveable { mutableStateOf(false) }
    BackHandler(settings) { settings = false }
    BackHandler(drawer.isOpen) { scope.launch { drawer.close() } }

    ModalNavigationDrawer(
        drawerState = drawer,
        gesturesEnabled = !settings,
        drawerContent = {
            ModalDrawerSheet(drawerContainerColor = l.paper) {
                Drawer(store, pick = { store.open(it); scope.launch { drawer.close() } }, settings = { settings = true; scope.launch { drawer.close() } })
            }
        },
    ) {
        Box(Modifier.fillMaxSize().background(l.paper)) {
            if (settings) {
                Settings(store) { settings = false }
            } else {
                Column(Modifier.fillMaxSize().statusBarsPadding().windowInsetsPadding(WindowInsets.ime.union(WindowInsets.navigationBars))) {
                    Bar(store, menu = { keys?.hide(); scope.launch { drawer.open() } })
                    Box(Modifier.weight(1f).fillMaxWidth()) { if (store.chat.messages.isEmpty()) Home(store) else Conversation(store) }
                    Composer(store)
                }
            }
        }
    }

    store.offer?.let { mac ->
        Ask("Pair with this Mac?", "${mac.host}\n\nOnly say yes if you just scanned the code on your own Mac. It will see what you ask her.", "Pair", "Cancel") { store.pair(it) }
    }
    store.question?.let { q ->
        val what = "${q.name}(${q.args.joinToString(", ")})"
        Ask("Go ahead?", listOfNotNull(what, q.note).joinToString("\n\n"), "Yes, do it", "No") { store.confirm(it) }
    }
}

@Composable
private fun Ask(title: String, text: String, yes: String, no: String, answer: (Boolean) -> Unit) {
    val l = look()
    AlertDialog(
        onDismissRequest = { answer(false) },
        title = { Text(title) },
        text = { Column(Modifier.heightIn(max = 320.dp).verticalScroll(rememberScrollState())) { Text(text, color = l.ink) } },
        confirmButton = { TextButton({ answer(true) }) { Text(yes, color = l.link) } },
        dismissButton = { TextButton({ answer(false) }) { Text(no, color = l.ink) } },
        containerColor = l.card,
    )
}

@Composable
private fun Bar(store: Store, menu: () -> Unit) {
    val l = look()
    Row(Modifier.fillMaxWidth().height(60.dp).padding(horizontal = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        IconButton(menu) { Icon(Icons.Default.Menu, "Past chats", tint = l.ink) }
        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
            Text("Samantha", fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, color = l.ink)
            Text(if (store.pairing != null) "With your Mac" else "On this phone", fontFamily = Sans, fontSize = 13.sp, color = l.muted)
        }
        val fresh = store.chat.messages.isEmpty()
        IconButton({ store.newChat() }, enabled = !fresh && !store.busy) { Icon(Icons.Default.Add, "New chat", tint = if (fresh || store.busy) l.line else l.ink) }
    }
}

@Composable
private fun Home(store: Store) {
    val l = look()
    val hello = when (Calendar.getInstance().get(Calendar.HOUR_OF_DAY)) { in 5..11 -> "Good morning"; in 12..16 -> "Good afternoon"; else -> "Good evening" }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        Box(Modifier.fillMaxWidth().widthIn(max = 560.dp).height(168.dp).clip(RoundedCornerShape(24.dp)).oldScreen(l.field, l.ink), contentAlignment = Alignment.Center) {
            Image(painterResource(R.drawable.mark), null, Modifier.size(88.dp))
        }
        Text(hello, Modifier.padding(top = 24.dp).semantics { heading() }, fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 30.sp, letterSpacing = (-0.5).sp, color = l.ink)
        Text(
            if (store.pairing != null) "Ask me anything. It stays between this phone and your Mac." else "Ask me anything. It stays on this phone.",
            Modifier.padding(top = 8.dp, bottom = 24.dp), fontFamily = Sans, fontSize = 16.sp, lineHeight = 23.sp, color = l.muted, textAlign = TextAlign.Center,
        )
        starters.chunked(2).forEachIndexed { r, row ->
            Row(Modifier.fillMaxWidth().widthIn(max = 560.dp).padding(bottom = 12.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                row.forEachIndexed { c, s ->
                    Column(Modifier.weight(1f).clip(RoundedCornerShape(16.dp)).background(l.card).clickable(role = Role.Button) { store.send(s.ask) }.padding(16.dp)) {
                        Box(Modifier.size(18.dp).clip(RoundedCornerShape(5.dp)).background(l.cells[r * 2 + c]))
                        Text(s.title, Modifier.padding(top = 16.dp), fontFamily = Sans, fontWeight = FontWeight.Medium, fontSize = 15.sp, color = l.ink)
                    }
                }
            }
        }
    }
}

@Composable
private fun Composer(store: Store) {
    val l = look()
    var text by rememberSaveable { mutableStateOf("") }
    fun send() {
        if (text.isBlank()) return
        store.send(text)
        text = ""
    }
    Column(Modifier.fillMaxWidth().padding(horizontal = 12.dp).padding(top = 4.dp, bottom = 10.dp)) {
        store.trouble?.let { Text(it, Modifier.padding(horizontal = 10.dp, vertical = 8.dp), fontFamily = Sans, fontSize = 14.sp, lineHeight = 20.sp, color = l.ink) }
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(28.dp)).background(l.card).padding(start = 18.dp, end = 5.dp, top = 5.dp, bottom = 5.dp), verticalAlignment = Alignment.Bottom) {
            Box(Modifier.weight(1f).heightIn(min = 48.dp).padding(vertical = 12.dp), contentAlignment = Alignment.CenterStart) {
                if (text.isEmpty()) Text("Ask Samantha", fontFamily = Sans, fontSize = 17.sp, color = l.muted)
                BasicTextField(
                    text, { text = it }, Modifier.fillMaxWidth().semantics { contentDescription = "Ask Samantha" },
                    textStyle = TextStyle(fontFamily = Sans, fontSize = 17.sp, lineHeight = 24.sp, color = l.ink), cursorBrush = SolidColor(l.link), maxLines = 6,
                    keyboardOptions = KeyboardOptions(KeyboardCapitalization.Sentences, imeAction = ImeAction.Send), keyboardActions = KeyboardActions(onSend = { send() }),
                )
            }
            val stop = store.busy && text.isBlank()  // with words in the box it sends: they wait their turn
            val on = store.busy || text.isNotBlank()
            Box(
                Modifier.size(48.dp).clip(CircleShape).background(if (on) l.accent else l.line).clickable(enabled = on, role = Role.Button) { if (stop) store.stop() else send() },
                contentAlignment = Alignment.Center,
            ) { Icon(if (stop) Icons.Default.Close else Icons.AutoMirrored.Filled.Send, if (stop) "Stop" else "Send", Modifier.size(20.dp), tint = if (on) l.onAccent else l.muted) }
        }
    }
}

/** One button the width of the screen. */
@Composable
fun Wide(label: String, filled: Boolean, on: Boolean = true, press: () -> Unit) {
    val l = look()
    Box(
        Modifier.fillMaxWidth().height(50.dp).clip(CircleShape).background(if (!filled) l.card else if (on) l.accent else l.line).clickable(enabled = on, onClick = press),
        contentAlignment = Alignment.Center,
    ) { Text(label, fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 16.sp, color = if (filled && on) l.onAccent else if (filled) l.muted else l.ink) }
}
