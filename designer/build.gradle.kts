plugins { `java-library` }

dependencies {
    api(projects.common)
    compileOnly(libs.ignition.common)
    compileOnly(libs.ignition.designer.api)
    compileOnly(libs.ia.gson)
    compileOnly(libs.eventstream.common)
    compileOnly(libs.eventstream.designer)
}
