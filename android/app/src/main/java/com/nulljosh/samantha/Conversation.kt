package com.nulljosh.samantha

import android.content.ClipData
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.ClipEntry
import androidx.compose.ui.platform.LocalClipboard
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

/** The lines so far, the newest in view. */
@Composable
fun Conversation(store: Store) {
    val l = look()
    val list = rememberLazyListState()
    val lines = store.chat.messages
    // built from the bottom up, so the newest line stays in view when the keyboard opens and takes half the screen
    LaunchedEffect(store.chat.id, lines.size, store.working, store.waiting.size) { list.requestScrollToItem(0) }
    LazyColumn(Modifier.fillMaxSize(), list, contentPadding = PaddingValues(16.dp, 12.dp, 16.dp, 20.dp), reverseLayout = true, verticalArrangement = Arrangement.spacedBy(20.dp, Alignment.Top)) {
        itemsIndexed(store.waiting.asReversed()) { i, text -> Waits(text) { store.takeBack(store.waiting.lastIndex - i) } }
        store.working?.let { item("working") { Text(it, fontFamily = FontFamily.Monospace, fontSize = 13.sp, color = l.muted, maxLines = 1, overflow = TextOverflow.Ellipsis) } }
        items(lines.asReversed(), key = { it.id }) { if (it.mine) Yours(it) else Hers(it) }
    }
}

@Composable
private fun Yours(m: Message) {
    val l = look()
    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.CenterEnd) {
        SelectionContainer(Modifier.padding(start = 56.dp).widthIn(max = 480.dp).clip(RoundedCornerShape(22.dp)).background(l.accent)) {
            Text(m.text, Modifier.padding(horizontal = 16.dp, vertical = 11.dp), fontFamily = Sans, fontSize = 17.sp, lineHeight = 24.sp, color = l.onAccent)
        }
    }
}

/** One you sent while she was busy: your words in outline. A tap takes it back. */
@Composable
private fun Waits(text: String, takeBack: () -> Unit) {
    val l = look()
    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.CenterEnd) {
        Text(
            "$text  \u00D7",
            Modifier.padding(start = 56.dp).widthIn(max = 480.dp).clip(RoundedCornerShape(22.dp)).border(1.dp, l.line, RoundedCornerShape(22.dp))
                .clickable(onClickLabel = "Take back", role = Role.Button) { takeBack() }.padding(horizontal = 16.dp, vertical = 11.dp),
            fontFamily = Sans, fontSize = 17.sp, lineHeight = 24.sp, color = l.muted,
        )
    }
}

@Composable
private fun Hers(m: Message) {
    val l = look()
    Column(Modifier.fillMaxWidth().widthIn(max = 680.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        m.tool?.let { Text(it, fontFamily = FontFamily.Monospace, fontSize = 13.sp, color = l.muted, maxLines = 1, overflow = TextOverflow.Ellipsis) }
        pieces(m.text).forEach { (code, text) ->
            if (code) Code(text) else SelectionContainer { Text(text, fontFamily = Sans, fontSize = 17.sp, lineHeight = 25.sp, color = l.ink) }
        }
        m.model?.let { Text(it, fontFamily = Sans, fontSize = 13.sp, color = l.muted) }
    }
}

@Composable
private fun Code(text: String) {
    val l = look()
    val clip = LocalClipboard.current
    val scope = rememberCoroutineScope()
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(l.card)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
            TextButton({ scope.launch { clip.setClipEntry(ClipEntry(ClipData.newPlainText("Code", text))) } }) { Text("Copy", color = l.link) }
        }
        SelectionContainer(Modifier.horizontalScroll(rememberScrollState()).padding(start = 16.dp, end = 16.dp, bottom = 16.dp)) {
            Text(text, fontFamily = FontFamily.Monospace, fontSize = 14.sp, lineHeight = 21.sp, color = l.ink, softWrap = false)
        }
    }
}

/** A reply cut into prose (false) and fenced code (true), in order. */
fun pieces(text: String): List<Pair<Boolean, String>> = text.split("```").mapIndexedNotNull { i, part ->
    val body = if (i % 2 == 1) part.substringAfter('\n', part) else part
    body.trim('\n', ' ').takeIf { it.isNotEmpty() }?.let { (i % 2 == 1) to it }
}.ifEmpty { listOf(false to text) }
