plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
}

android {
    namespace = "com.example.secretmemo"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.example.secretmemo"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "1.0"

        // L08: BuildConfig に埋めた文字列は R8 では隠れない
        buildConfigField("String", "ANALYTICS_ENDPOINT", "\"https://analytics.internal.example.com/v2/collect\"")
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    // 比較用に 3 種類のビルドを用意する
    //   unminified: R8 なし（比較の基準）
    //   release   : R8 デフォルト設定のみ（多くのアプリの実態）
    //   hardened  : R8 の範囲でできる対策を追加
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
            signingConfig = signingConfigs.getByName("debug")
        }
        create("unminified") {
            initWith(getByName("release"))
            isMinifyEnabled = false
            isShrinkResources = false
            matchingFallbacks += "release"
        }
        create("hardened") {
            initWith(getByName("release"))
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
                "proguard-hardened.pro",
            )
            matchingFallbacks += "release"
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.compose.material3)
    implementation(libs.retrofit)
    implementation(libs.gson)
    implementation(libs.kotlinx.serialization.json)
    implementation(libs.room.runtime)
    ksp(libs.room.compiler)
}
