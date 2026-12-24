package com.nulljosh.samantha

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Past chats, a search that looks inside them, and the way to settings. */
@Composable
fun Drawer(store: Store, pick: (Chat) -> Unit, settings: () -> Unit) {
    val l = look()
    var find by rememberSaveable { mutableStateOf("") }
    val found = if (find.isBlank()) store.chats else store.chats.filter { c -> c.messages.any { find.trim().lowercase() in it.text.lowercase() } }
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()) {
        Row(Modifier.padding(20.dp, 16.dp, 20.dp, 12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Image(painterResource(R.drawable.mark), null, Modifier.size(30.dp))
            Text("Samantha", fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 20.sp, color = l.ink)
        }
        Box(Modifier.padding(horizontal = 16.dp)) { Field("Search chats", find) { find = it } }
        if (found.isEmpty()) {
            Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                Text(if (find.isBlank()) "Your chats will be here." else "Nothing about $find.", fontFamily = Sans, fontSize = 15.sp, color = l.muted)
            }
        } else {
            LazyColumn(Modifier.weight(1f).padding(top = 8.dp)) {
                items(found, key = { it.id }) { c ->
                    Row(Modifier.fillMaxWidth().clickable { pick(c) }.padding(start = 20.dp, end = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(c.title, Modifier.weight(1f), fontFamily = Sans, fontSize = 16.sp, color = l.ink, maxLines = 1, overflow = TextOverflow.Ellipsis,
                            fontWeight = if (c.id == store.chat.id) FontWeight.SemiBold else FontWeight.Normal)
                        IconButton({ store.delete(c) }) { Icon(Icons.Default.Close, "Delete ${c.title}", Modifier.size(18.dp), tint = l.muted) }
                    }
                }
            }
        }
        Row(Modifier.fillMaxWidth().clickable(onClick = settings).padding(horizontal = 20.dp, vertical = 14.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Icon(Icons.Default.Settings, null, tint = l.muted)
            Column {
                Text("Settings", fontFamily = Sans, fontWeight = FontWeight.Medium, fontSize = 16.sp, color = l.ink)
                Text(store.pairing?.let { "Paired with ${it.host}" } ?: "Your Mac", fontFamily = Sans, fontSize = 13.sp, color = l.muted)
            }
        }
    }
}

@Composable
private fun Field(label: String, value: String, number: Boolean = false, secret: Boolean = false, change: (String) -> Unit) {
    val l = look()
    Box(Modifier.fillMaxWidth().heightIn(min = 48.dp).clip(RoundedCornerShape(16.dp)).background(l.card).padding(horizontal = 16.dp, vertical = 12.dp), contentAlignment = Alignment.CenterStart) {
        if (value.isEmpty()) Text(label, fontFamily = Sans, fontSize = 16.sp, color = l.muted)
        BasicTextField(
            value, change, Modifier.fillMaxWidth().semantics { contentDescription = label }, singleLine = true,
            textStyle = TextStyle(fontFamily = Sans, fontSize = 16.sp, color = l.ink), cursorBrush = SolidColor(l.link),
            keyboardOptions = KeyboardOptions(autoCorrectEnabled = false, keyboardType = if (number) KeyboardType.Number else if (secret) KeyboardType.Password else KeyboardType.Uri),
            visualTransformation = if (secret) PasswordVisualTransformation() else VisualTransformation.None,
        )
    }
}

/** Your Mac, and what this app is. */
@Composable
fun Settings(store: Store, close: () -> Unit) {
    val l = look()
    val now = store.pairing
    var host by rememberSaveable { mutableStateOf("") }
    var port by rememberSaveable { mutableStateOf("8128") }
    var token by rememberSaveable { mutableStateOf("") }
    val typed = Pairing.of(host, port.toIntOrNull() ?: 0, token)
    Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().imePadding()) {
        Row(Modifier.height(60.dp).padding(horizontal = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(close) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back", tint = l.ink) }
            Text("Settings", fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 20.sp, color = l.ink)
        }
        Column(Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 20.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Title("Your Mac")
            if (now != null) {
                Words("Paired with ${now.host}. Questions that need a computer go there, over your own network, signed so nobody else can ask.")
                Wide("Forget this Mac", false) { store.unpair() }
            } else {
                Words("In Samantha on your Mac, choose File > Pair iPhone and point this phone's camera at the code. Or type what it says:")
                Field("Address", host) { host = it }
                Field("Port", port, number = true) { port = it }
                Field("Secret", token, secret = true) { token = it }
                if (host.isNotBlank() && !Pairing.isNear(host.trim().lowercase())) Words("That address is not on your own network, so I won't send anything there.")
                Wide("Pair", true, typed != null) { typed?.let { store.use(it) } }
            }
            store.trouble?.let { Words(it) }
            Title("Private")
            Words("Chats and what you ask me to remember stay in this app on this phone. There is no account, and nothing goes to a server of mine. Sites and searches open in your own browser.")
            Title("About")
            Words("Turing ${BuildConfig.VERSION_NAME}. Free and open source, Apache License 2.0.")
        }
    }
}

@Composable
private fun Title(text: String) = Text(text, Modifier.padding(top = 16.dp), fontFamily = Sans, fontWeight = FontWeight.SemiBold, fontSize = 18.sp, color = look().ink)

@Composable
private fun Words(text: String) = Text(text, fontFamily = Sans, fontSize = 16.sp, lineHeight = 23.sp, color = look().muted)
