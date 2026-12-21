# Getting Started

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Requirements}}$

* Ignition 8.3 gateway.
* To build: JDK 17 or newer (tested with 17, 21 and 25). The build always produces Java 17 bytecode, which is what Ignition 8.3 runs. Gradle 9.2.1 downloads itself through the wrapper.
* Optional: the Event Streams module, only for the [Event Streams WebSocket Source](./Event-Streams-WebSocket-Source).

***

$\color{Orange}\Large{\textbf{Build}}$

From the repository folder:

```
gradlew.bat build
```

This always writes the unsigned module to `build/daSocket.unsigned.modl`. When signing is set up (below), it also writes the signed module to `build/daSocket.modl`.

***

$\color{Orange}\Large{\textbf{Signing}}$

A normal gateway installs only signed modules. Signing needs a keystore (holding a private key) and its certificate. Those are secrets, so they are kept outside the repository: the build reads them from Gradle properties, normally in `%USERPROFILE%\.gradle\gradle.properties`.

|Property                             |Meaning |
| ----------------------------------- | ------ |
| `ignition.signing.keystoreFile`     | Path to the keystore (`.p12`/`.pfx` or `.jks`) |
| `ignition.signing.keystorePassword` | Keystore password |
| `ignition.signing.certFile`         | Certificate (or chain) for the key, PEM or `.p7b` |
| `ignition.signing.certAlias`        | Alias of the key inside the keystore |
| `ignition.signing.certPassword`     | Password of that key (same as the keystore for PKCS12) |

If `ignition.signing.keystoreFile` is not set, signing is skipped and only the unsigned module is built.

**First time on a PC**, make a self-signed certificate and write those properties in one step:

```
powershell -ExecutionPolicy Bypass -File tools\setup-signing.ps1
```

The script asks for a password (typed hidden, twice), creates `%USERPROFILE%\.ignition-signing\`, and adds the properties. If signing properties already exist (for example from another module project), it changes nothing and daSocket signs with those.

Back up `%USERPROFILE%\.ignition-signing`. Later versions must be signed with the same certificate, or the gateway will ask you to trust a new one. A self-signed certificate is fine for your own gateways; for modules shared widely, use a code-signing certificate from a certificate authority.

***

$\color{Orange}\Large{\textbf{Install}}$

1. In the gateway web interface, open the **Modules** page and install `build/daSocket.modl`. Accept the certificate and the MIT license when asked. (To use the unsigned module instead, start the gateway with `-Dignition.allowunsignedmodules=true` in the wrapper JVM arguments.)
2. Restart the gateway if it does not load the module right away, and reopen the Designer so it picks up `system.dasocket`.
3. In the Designer, open **Tools > Script Console** and check that it loaded:

```python
print system.dasocket.hello()    # Hello World
```

***

$\color{Orange}\Large{\textbf{First Connection}}$

```python
result = system.dasocket.open("echo", "wss://ws.postman-echo.com/raw", 10000)   # wait up to 10 s
print result                                       # OPEN, or FAILED: <reason>
system.dasocket.send("echo", "hi")
import time; time.sleep(1)                         # give the echo a moment to arrive
print system.dasocket.readMessages("echo")         # [u'hi']
system.dasocket.close("echo")
```

To run a full check, use the [Self-Test](./Self-Test) script.

***

[Back to Home](./Home)
