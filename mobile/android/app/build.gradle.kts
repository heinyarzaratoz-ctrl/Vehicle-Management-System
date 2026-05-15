plugins {
    id("com.android.application")
    id("kotlin-android")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

val requestedTasks = gradle.startParameter.taskNames.map { it.lowercase() }
val isReleaseBuild = requestedTasks.any { it.contains("release") }
val isDebugBuild = requestedTasks.any { it.contains("debug") }
val defaultGoogleServicesConfig = file("google-services.json")
val hasGoogleServicesConfig =
    defaultGoogleServicesConfig.exists() ||
        when {
            isReleaseBuild -> file("src/release/google-services.json").exists()
            isDebugBuild -> file("src/debug/google-services.json").exists()
            else ->
                file("src/release/google-services.json").exists() ||
                    file("src/debug/google-services.json").exists()
        }

if (hasGoogleServicesConfig) {
    apply(plugin = "com.google.gms.google-services")
} else {
    logger.warn("google-services.json not found. Firebase push notifications are disabled for this Android build.")
}

android {
    namespace = "com.example.vms_driver_mobile"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
        isCoreLibraryDesugaringEnabled = true
    }

    kotlinOptions {
        jvmTarget = JavaVersion.VERSION_17.toString()
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "com.example.vms_driver_mobile"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    buildTypes {
        release {
            // TODO: Add your own signing config for the release build.
            // Signing with the debug keys for now, so `flutter run --release` works.
            signingConfig = signingConfigs.getByName("debug")
        }
    }
}
dependencies {
    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")
}

flutter {
    source = "../.."
}
