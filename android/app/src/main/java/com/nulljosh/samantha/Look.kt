package com.nulljosh.samantha

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Pale or deep blue, soft cards, raspberry for what you press and what you said: the same look as the site and the other apps. */
class Look(val paper: Color, val ink: Color, val muted: Color, val line: Color, val card: Color, val link: Color, val field: Color, val cells: List<Color>)

private val light = Look(
    Color(0xFFF6FBFD), Color(0xFF00233D), Color(0xFF3F5D70), Color(0xFFC8E2EA), Color.White, Color(0xFFB4244E), Color(0xFF84D9D8),
    listOf(Color(0xFF1F6FB2), Color(0xFF007779), Color(0xFF8A6A00), Color(0xFFB4540A)),
)
private val dark = Look(
    Color(0xFF001F38), Color(0xFFEEF6FB), Color(0xFFA7C4D6), Color(0xFF1C4A67), Color(0xFF052B47), Color(0xFFFD9EB1), Color(0xFF007779),
    listOf(Color(0xFF56A3E8), Color(0xFF35BFB8), Color(0xFFF8D03C), Color(0xFFF99A4B)),
)

val Raspberry = Color(0xFFCE325D)

/** Samantha Sans, the face of the icon's wordmark and every other place she lives. */
val Sans = FontFamily(Font(R.font.samantha_regular), Font(R.font.samantha_medium, FontWeight.Medium), Font(R.font.samantha_semibold, FontWeight.SemiBold))

/** The colours for the phone's light or dark setting. */
@Composable
fun look() = if (isSystemInDarkTheme()) dark else light

/** Hands her colours and type to the stock controls too. */
@Composable
fun SamanthaTheme(content: @Composable () -> Unit) {
    val l = look()
    val scheme = (if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()).copy(
        primary = Raspberry, onPrimary = Color.White, background = l.paper, onBackground = l.ink, surface = l.paper, onSurface = l.ink,
        onSurfaceVariant = l.muted, outline = l.line, outlineVariant = l.line, surfaceContainerHigh = l.paper, surfaceContainerLow = l.paper,
        surfaceContainer = l.paper, surfaceTint = Color.Transparent,
    )
    val t = Typography()
    MaterialTheme(
        scheme,
        typography = Typography(
            headlineMedium = t.headlineMedium.copy(letterSpacing = 0.sp, fontFamily = Sans, fontWeight = FontWeight.SemiBold), headlineSmall = t.headlineSmall.copy(letterSpacing = 0.sp, fontFamily = Sans, fontWeight = FontWeight.SemiBold),
            titleLarge = t.titleLarge.copy(letterSpacing = 0.sp, fontFamily = Sans, fontWeight = FontWeight.SemiBold), titleMedium = t.titleMedium.copy(letterSpacing = 0.sp, fontFamily = Sans, fontWeight = FontWeight.SemiBold),
            bodyLarge = t.bodyLarge.copy(letterSpacing = 0.sp, fontFamily = Sans), bodyMedium = t.bodyMedium.copy(letterSpacing = 0.sp, fontFamily = Sans), bodySmall = t.bodySmall.copy(letterSpacing = 0.sp, fontFamily = Sans),
            labelLarge = t.labelLarge.copy(letterSpacing = 0.sp, fontFamily = Sans, fontWeight = FontWeight.SemiBold), labelMedium = t.labelMedium.copy(letterSpacing = 0.sp, fontFamily = Sans), labelSmall = t.labelSmall.copy(letterSpacing = 0.sp, fontFamily = Sans),
        ),
        content = content,
    )
}

/** The old screen look from the landing page, the twin of gui/OldScreen.swift: flat teal, dots that swell toward the bottom, and scanlines. Only ever behind her icon, never behind words. */
fun Modifier.oldScreen(field: Color) = drawBehind {
    val ink = Color(0xFF001F38)
    drawRect(field)
    val step = 6.dp.toPx()
    var y = step / 2
    while (y < size.height + step) {
        val r = (0.6f + 1.8f * minOf(1f, y / size.height)).dp.toPx()
        var x = step / 2
        while (x < size.width + step) {
            drawCircle(ink.copy(alpha = 0.22f), r, Offset(x, y))
            x += step
        }
        y += step
    }
    var line = 0f
    while (line < size.height) {
        drawRect(ink.copy(alpha = 0.16f), Offset(0f, line), Size(size.width, 1.dp.toPx()))
        line += 4.dp.toPx()
    }
}
