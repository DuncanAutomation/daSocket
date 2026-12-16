plugins { `java-library` }

dependencies {
    // compileOnly = "provided by Ignition at runtime", so it is not bundled in the .modl
    compileOnly(libs.ignition.common)
    compileOnly(libs.ia.gson)
}
