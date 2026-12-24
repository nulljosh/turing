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

/** White or navy, soft cards, yellow with navy on it for what you press and what you said: the same look as the site and the other apps. */
class Look(val paper: Color, val ink: Color, val muted: Color, val line: Color, val card: Color, val link: Color, val field: Color, val cells: List<Color>)

private val light = Look(
    Color(0xFFFFFFFF), Color(0xFF03224C), Color(0xFF47607F), Color(0xFFD3E0F0), Color.White, Color(0xFF0D4287), Color(0xFF0D4287),
    listOf(Color(0xFF0D4287), Color(0xFF016E6B), Color(0xFF9A4A00), Color(0xFFB23A2A)),
)
private val dark = Look(
    Color(0xFF031A3A), Color(0xFFF0F6FC), Color(0xFFA9C1DA), Color(0xFF17407A), Color(0xFF072349), Color(0xFFFFDC66), Color(0xFF0D4287),
    listOf(Color(0xFF56A3E8), Color(0xFF35BFB8), Color(0xFFFF9A3D), Color(0xFFF47A6A)),
)

val Yellow = Color(0xFFFFD23F)
val OnYellow = Color(0xFF03224C)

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
        primary = Yellow, onPrimary = OnYellow, background = l.paper, onBackground = l.ink, surface = l.paper, onSurface = l.ink,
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

/** The old screen look from the landing page, the twin of gui/OldScreen.swift: flat blue, dots that swell toward the bottom, and scanlines. Only ever behind her icon, never behind words. */
fun Modifier.oldScreen(field: Color) = drawBehind {
    val ink = Color(0xFF001226)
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
