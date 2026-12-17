# Sets up module signing for daSocket on this Windows PC (run it once).
#
# What it does:
#   1. Makes a self-signed code-signing certificate in a keystore under %USERPROFILE%\.ignition-signing\
#   2. Exports the certificate (cert.pem) that gets bundled into the signed module
#   3. Adds the ignition.signing.* settings to %USERPROFILE%\.gradle\gradle.properties
#
# Everything is written outside the repo, so the keystore and password never reach git.
# The password is typed into this window only. It is passed to keytool through an environment
# variable, not on the command line.
#
# Run from the repo folder:   powershell -ExecutionPolicy Bypass -File tools\setup-signing.ps1

$ErrorActionPreference = 'Stop'

$signDir   = Join-Path $env:USERPROFILE '.ignition-signing'
$keystore  = Join-Path $signDir 'duncan-automation.p12'
$certFile  = Join-Path $signDir 'duncan-automation-cert.pem'
$alias     = 'duncan-automation'
$gradleDir = Join-Path $env:USERPROFILE '.gradle'
$propsFile = Join-Path $gradleDir 'gradle.properties'

# Stop if signing is already set up (for example by another module project): daSocket will use it as is.
if ((Test-Path $propsFile) -and (Select-String -Path $propsFile -Pattern '^\s*ignition\.signing\.' -Quiet)) {
    Write-Host "Signing settings already exist in $propsFile :" -ForegroundColor Yellow
    Select-String -Path $propsFile -Pattern '^\s*ignition\.signing\.' |
        ForEach-Object { if ($_.Line -match 'Password') { ($_.Line -split '=')[0] + '=********' } else { $_.Line } }
    Write-Host "daSocket will sign with those. Nothing changed. Run 'gradlew.bat build' to get build\daSocket.modl."
    exit 0
}

# Find keytool (it comes with every JDK).
$keytool = $null
if ($env:JAVA_HOME -and (Test-Path (Join-Path $env:JAVA_HOME 'bin\keytool.exe'))) {
    $keytool = Join-Path $env:JAVA_HOME 'bin\keytool.exe'
} elseif (Get-Command keytool -ErrorAction SilentlyContinue) {
    $keytool = (Get-Command keytool).Source
} else {
    throw 'keytool not found. Set JAVA_HOME to your JDK folder or put the JDK bin folder on PATH.'
}

if (Test-Path $keystore) { throw "$keystore already exists. Move it away first if you want a new one." }

# Ask for the password twice, hidden.
$p1 = Read-Host 'Choose a keystore password (at least 6 characters)' -AsSecureString
$p2 = Read-Host 'Type it again' -AsSecureString
$plain1 = [System.Net.NetworkCredential]::new('', $p1).Password
$plain2 = [System.Net.NetworkCredential]::new('', $p2).Password
if ($plain1 -ne $plain2) { throw 'The passwords did not match. Nothing was created.' }
if ($plain1.Length -lt 6) { throw 'keytool needs at least 6 characters. Nothing was created.' }

New-Item -ItemType Directory -Force -Path $signDir | Out-Null
$env:DASOCKET_SIGN_PW = $plain1
try {
    # PKCS12 keystore with one RSA key, valid 10 years. With PKCS12 the key password equals the keystore password.
    & $keytool -genkeypair -alias $alias -keyalg RSA -keysize 2048 -validity 3650 `
        -dname 'CN=Duncan Automation, O=Duncan Automation' `
        -storetype PKCS12 -keystore $keystore -storepass:env DASOCKET_SIGN_PW
    if ($LASTEXITCODE -ne 0) { throw 'keytool could not create the keystore.' }

    & $keytool -exportcert -rfc -alias $alias -keystore $keystore -storepass:env DASOCKET_SIGN_PW -file $certFile
    if ($LASTEXITCODE -ne 0) { throw 'keytool could not export the certificate.' }
} finally {
    Remove-Item Env:\DASOCKET_SIGN_PW -ErrorAction SilentlyContinue
}

# Gradle reads ~/.gradle/gradle.properties for every build on this PC. Forward slashes avoid escaping backslashes.
New-Item -ItemType Directory -Force -Path $gradleDir | Out-Null
$pwProp = $plain1 -replace '\\','\\'   # a backslash is an escape character in .properties files
$lines = @(
    '',
    '# Ignition module signing (written by daSocket tools/setup-signing.ps1)',
    "ignition.signing.keystoreFile=$($keystore -replace '\\','/')",
    "ignition.signing.keystorePassword=$pwProp",
    "ignition.signing.certFile=$($certFile -replace '\\','/')",
    "ignition.signing.certAlias=$alias",
    "ignition.signing.certPassword=$pwProp"
)
Add-Content -Path $propsFile -Value $lines -Encoding ASCII
$plain1 = $null; $plain2 = $null; $pwProp = $null

Write-Host ''
Write-Host "Done. Keystore: $keystore" -ForegroundColor Green
Write-Host "Signing settings added to $propsFile"
Write-Host "Now run 'gradlew.bat build'. The signed module is build\daSocket.modl."
Write-Host 'Back up the .ignition-signing folder: modules signed later must use the same certificate.'
