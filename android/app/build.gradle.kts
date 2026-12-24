// Samantha for Android. Her router and exact tools are web/samantha.js, copied in at build time, so the phone, the page and
// the Mac never drift apart.
plugins {
    id("com.android.application") version "8.13.2"
    id("org.jetbrains.kotlin.android") version "2.4.10"
    id("org.jetbrains.kotlin.plugin.compose") version "2.4.10"
}

val root: File = rootDir.parentFile
val appVersion = root.resolve("VERSION").readText().trim().removePrefix("v")
val her = layout.buildDirectory.dir("her")

android {
    namespace = "com.nulljosh.samantha"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.nulljosh.samantha"
        minSdk = 26
        targetSdk = 36
        versionName = appVersion
        versionCode = appVersion.split(".").fold(0) { sum, part -> sum * 100 + part.toInt() }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    // this lint is older than our Kotlin and only prints errors about it
    lint { checkReleaseBuilds = false }
    sourceSets["main"].assets.srcDir(her.map { it.dir("assets") })
    sourceSets["main"].res.srcDir(her.map { it.dir("res") })

    // the key lives in the repo's secrets and on Joshua's Mac, never in git
    val keyFile = System.getenv("SAMANTHA_KEY_FILE")
    if (!keyFile.isNullOrEmpty()) {
        signingConfigs.create("release") {
            storeFile = file(keyFile)
            storeType = "pkcs12"
            storePassword = System.getenv("SAMANTHA_KEY_PASSWORD")
            keyAlias = "samantha"
            keyPassword = System.getenv("SAMANTHA_KEY_PASSWORD")
        }
        buildTypes.getByName("release").signingConfig = signingConfigs.getByName("release")
    }
}

val copyHer by tasks.registering(Sync::class) {
    into(her)
    from(root.resolve("web/samantha.js")) { into("assets") }
    listOf("Regular", "Medium", "Semibold").forEach { w ->
        from(root.resolve("web/fonts/SamanthaSans-$w.ttf")) {
            into("res/font")
            rename { "samantha_${w.lowercase()}.ttf" }
        }
    }
}
tasks.named("preBuild") { dependsOn(copyHer) }

dependencies {
    implementation(platform("androidx.compose:compose-bom:2026.05.01"))
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material:material-icons-core")
    implementation("androidx.activity:activity-compose:1.12.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.9.4")
}
