import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

fun buildTimestamp(): String {
    val formatter = DateTimeFormatter.ofPattern("yyyyMMddHH")
    return LocalDateTime.now().format(formatter)
}

// Root build: packages the three sub-projects into a single Ignition module (.modl file).
plugins {
    base
    alias(libs.plugins.modl)
}
//Get a timestamp value for the module build
val timeStamp = buildTimestamp()
allprojects {
    version = "3.0.0.$timeStamp"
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
    name.set("Web Socket Module")
    id.set("com.duncanautomation.dasocket")
    moduleVersion.set("${project.version}")
    moduleDescription.set("WebSocket client for Ignition: system.dasocket scripting functions with automatic reconnect, plus an Event Streams source when Event Streams is installed.")
    requiredIgnitionVersion.set("8.3.0")
    requiredFrameworkVersion.set("8")

    // Event Streams is optional. When it is installed, daSocket loads after it and adds a "WebSocket"
    // source to it (Gateway and Designer). When it is missing, daSocket still installs and the
    // system.dasocket scripting functions work; only the Event Streams source is skipped.
    moduleDependencySpecs {
        register("com.inductiveautomation.eventstream") {
            scope = "GD"
            required = false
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

    // The MIT license text the gateway shows when someone installs the module. It is made from the
    // LICENSE file at the repo root by the licenseHtml task below, so there is only one copy to edit.
    license.set("build/license/license.html")

    // Signing: the module is signed only when signing settings are found (see README, "Signing the module").
    // They live outside this repo, normally in ~/.gradle/gradle.properties, so keystores and passwords never
    // reach git. Without them the build still makes daSocket.unsigned.modl, which installs only on a
    // gateway that allows unsigned modules.
    skipModlSigning.set(!providers.gradleProperty("ignition.signing.keystoreFile").isPresent)
}

// Turns the plain-text LICENSE into license.html, the format the gateway's install screen shows.
val licenseHtml by tasks.registering {
    val source = layout.projectDirectory.file("LICENSE")
    val target = layout.projectDirectory.file("build/license/license.html")
    inputs.file(source)
    outputs.file(target)
    doLast {
        val text = source.asFile.readText()
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        target.asFile.parentFile.mkdirs()
        target.asFile.writeText("<html><body><pre>\n$text</pre></body></html>\n")
    }
}

// The module packaging tasks read license.html, so make sure it exists first.
tasks.withType<io.ia.sdk.gradle.modl.task.WriteModuleXml>().configureEach { dependsOn(licenseHtml) }
tasks.withType<io.ia.sdk.gradle.modl.task.AssembleModuleStructure>().configureEach {
    dependsOn(licenseHtml)
    // The version has a timestamp, so each build names its jars differently. Clear out the last build's
    // jars first, or packaging fails with "Library ... exists in multiple versions".
    val contentDir = moduleContentDir
    doFirst { delete(contentDir) }
}

// Packs the acceptance test project (test-project/daSocketTests) into a zip that a gateway can import:
// Platform > System > Projects > Import Project. Run: gradlew testProjectZip
tasks.register<Zip>("testProjectZip") {
    from("test-project/daSocketTests")
    archiveFileName.set("daSocketTests.zip")
    destinationDirectory.set(layout.projectDirectory.dir("test-project"))
    isPreserveFileTimestamps = false
    isReproducibleFileOrder = true
}

// Packs the Home Assistant dashboard project (ha-dashboard/haDashboard) the same way. Run: gradlew haDashboardZip
tasks.register<Zip>("haDashboardZip") {
    from("ha-dashboard/haDashboard")
    archiveFileName.set("haDashboard.zip")
    destinationDirectory.set(layout.projectDirectory.dir("ha-dashboard"))
    isPreserveFileTimestamps = false
    isReproducibleFileOrder = true
}
