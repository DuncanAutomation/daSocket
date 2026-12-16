// Which sub-projects make up this build, and where Gradle downloads plugins and libraries from.
pluginManagement {
    repositories {
        gradlePluginPortal()
        mavenCentral()
        maven { url = uri("https://nexus.inductiveautomation.com/repository/public/") }
    }
}

dependencyResolutionManagement {
    repositories {
        mavenCentral()
        // Inductive Automation hosts the Ignition SDK jars here.
        maven { url = uri("https://nexus.inductiveautomation.com/repository/public/") }
    }
}

enableFeaturePreview("TYPESAFE_PROJECT_ACCESSORS")

rootProject.name = "daSocket"

include(":common", ":gateway", ":designer")
