// Root build: packages the three sub-projects into a single Ignition module (.modl file).
plugins {
    base
    alias(libs.plugins.modl)
}

allprojects {
    version = "0.1.0-SNAPSHOT"
    group = "com.duncanautomation.dasocket"
}

subprojects {
    // Compile for Java 17 (what Ignition 8.3 runs), whichever JDK 17+ is installed (17, 21 and 25 all work).
    // "release" also stops code from using Java APIs newer than 17, so no separate JDK 17 toolchain is needed.
    tasks.withType<JavaCompile>().configureEach {
        options.release.set(17)
        options.encoding = "UTF-8"
    }
}

ignitionModule {
    fileName.set("daSocket")
    name.set("daSocket")
    id.set("com.duncanautomation.dasocket")
    moduleVersion.set("${project.version}")
    moduleDescription.set("WebSocket client for Ignition: an Event Streams source with automatic reconnect, plus system.dasocket scripting functions.")
    requiredIgnitionVersion.set("8.3.0")
    requiredFrameworkVersion.set("8")

    // We plug into the Event Streams module in both the Gateway and the Designer.
    moduleDependencySpecs {
        register("com.inductiveautomation.eventstream") {
            scope = "GD"
            required = true
        }
    }

    // Which code runs where: G = Gateway, D = Designer.
    projectScopes.putAll(
        mapOf(
            ":common" to "GD",
            ":gateway" to "G",
            ":designer" to "D",
        )
    )

    // The classes Ignition starts when the module loads.
    hooks.putAll(
        mapOf(
            "com.duncanautomation.dasocket.gateway.GatewayHook" to "G",
            "com.duncanautomation.dasocket.designer.DesignerHook" to "D",
        )
    )

    // Free module: runs without a license (no 2-hour trial timer).
    freeModule.set(true)

    // Signing: the module is signed only when signing settings are found (see README, "Signing the module").
    // They live outside this repo, normally in ~/.gradle/gradle.properties, so keystores and passwords never
    // reach git. Without them the build still makes daSocket.unsigned.modl, which installs only on a
    // gateway that allows unsigned modules.
    skipModlSigning.set(!providers.gradleProperty("ignition.signing.keystoreFile").isPresent)
}
