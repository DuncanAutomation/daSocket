plugins { `java-library` }

dependencies {
    api(projects.common)
    compileOnly(libs.ignition.common)
    compileOnly(libs.ignition.gateway.api)
    compileOnly(libs.ia.gson)
    compileOnly(libs.eventstream.common)
    compileOnly(libs.eventstream.gateway) {
        exclude(group = "com.inductiveautomation.eventstream", module = "web-ui")
    }
}
