# daSocket

Duncan Automation's WebSocket client module for Ignition 8.3.

It fixes the problem from the forum thread
[Ignition as WebSocket client](https://forum.inductiveautomation.com/t/ignition-as-websocket-client/112935).
A Jython script can open a WebSocket, but it keeps no handle on the socket and doesn't reconnect.
It also leaks threads when scripts restart. daSocket moves the connection into a Gateway module instead.

## What it adds

daSocket installs on any Ignition 8.3 gateway. Event Streams is optional: the WebSocket source below
appears only when the Event Streams module is installed. Without it, the gateway log says the source
is off, and the script functions still load.

- **A "WebSocket" source for Event Streams (needs the Event Streams module).** Each source holds one connection open while its stream runs.
  It reconnects with exponential backoff and pings to keep the socket alive. Every message it receives
  goes into the stream: text frames as a `String` and binary frames as a `byte[]`. The metadata carries
  `connectionName`, `url`, `messageType` and `receivedAt`.
- **`system.dasocket` script functions (Gateway and Designer scope):** `hello()`,
  `open(name, url[, headers, sendOnOpen][, timeoutMs])`, `close(name)`, `send(name, message)`, `sendBinary(name, data)`,
  `readMessages(name[, max])`, `getStatus(name)`, `getLastError(name)`, `getConnectionNames()` and
  `reconnect(name)`. Connections always live on the Gateway. In the Designer, each call is forwarded
  to the Gateway over RPC, so the Script Console and autocomplete see the same functions.
  A connection made with `open()` keeps its received text messages (up to 1000) until
  `readMessages()` takes them. `open()` waits for the connection (5 s by default, up to 60 s) and
  returns `"OPEN"`, or `"FAILED: <reason>"` after closing the failed connection so you can simply try
  again. Calling `open()` with a name that is already open with the same settings keeps that
  connection; with new settings it replaces it. `send()` waits up to 10 s for a connection that is
  reconnecting.

## Layout

| Folder      | Runs in            | Contents                                                     |
|-------------|--------------------|--------------------------------------------------------------|
| `common/`   | Gateway + Designer | Module ids, saved settings, `system.dasocket` definitions    |
| `gateway/`  | Gateway            | Connection code, Event Streams source, real script functions |
| `designer/` | Designer           | The settings panel shown in the Event Streams editor         |

## Build

You need JDK 17 or newer (tested with 17, 21 and 25). The build always produces Java 17 bytecode, which is what Ignition 8.3 runs. Gradle 9.2.1 downloads itself through the wrapper.

```
gradlew.bat build
```

This always writes the unsigned module to `build/daSocket.unsigned.modl`. When signing is set up (below),
it also writes the signed module to `build/daSocket.modl`.

## Signing the module

A normal gateway installs only signed modules. Signing needs a keystore (holding a private key) and its
certificate. Those are secrets, so they are kept outside this repo: the build reads them from Gradle
properties, normally in `%USERPROFILE%\.gradle\gradle.properties`.

| Property                            | Meaning                                             |
|-------------------------------------|-----------------------------------------------------|
| `ignition.signing.keystoreFile`     | Path to the keystore (`.p12`/`.pfx` or `.jks`)      |
| `ignition.signing.keystorePassword` | Keystore password                                   |
| `ignition.signing.certFile`         | Certificate (or chain) for the key, PEM or `.p7b`   |
| `ignition.signing.certAlias`        | Alias of the key inside the keystore                |
| `ignition.signing.certPassword`     | Password of that key (same as the keystore for PKCS12) |

If `ignition.signing.keystoreFile` is not set, signing is skipped and only the unsigned module is built.

**First time on a PC**, make a self-signed certificate and write those properties in one step:

```
powershell -ExecutionPolicy Bypass -File tools\setup-signing.ps1
```

The script asks for a password (typed hidden, twice), creates `%USERPROFILE%\.ignition-signing\`, and adds
the properties. If signing properties already exist (for example from another module project), it
changes nothing and daSocket signs with those. Back up `.ignition-signing`: later versions must be
signed with the same certificate, or the gateway will ask you to trust a new one.

A self-signed certificate is fine for your own gateways. When you install the module, the gateway shows
the certificate and asks you to trust it once. For modules sold or shared widely, use a code-signing
certificate from a certificate authority instead.

## Try it

1. Install `build/daSocket.modl` from the Modules page of the gateway web interface.
   Accept the certificate when asked. To use the unsigned module
   instead, start the gateway with `-Dignition.allowunsignedmodules=true` in the wrapper JVM args.
2. Restart the gateway if it does not load the module right away.
3. In the Designer, open **Tools > Script Console** and run:

   ```python
   print system.dasocket.hello()                       # Hello World
   result = system.dasocket.open("echo", "wss://ws.postman-echo.com/raw", 10000)  # wait up to 10 s
   print result                                        # OPEN, or FAILED: <reason>
   system.dasocket.send("echo", "hi")
   import time; time.sleep(1)                          # give the echo a moment to arrive
   print system.dasocket.readMessages("echo")          # [u'hi']
   system.dasocket.close("echo")
   ```

4. If Event Streams is installed, you can also create an Event Stream and pick the **WebSocket** source.
   Its connection name works with `send()`, `getStatus()` and the other functions. Its messages go to the
   stream, not to `readMessages()`.

### Self-test script

`jython/daSocketTest.py` runs hello, open, send/echo and close and prints PASS or FAIL for each step.
In the Designer, create a Project Library script named `daSocketTest`, paste the file in, save the
project, then run `daSocketTest.runTest()` in the Script Console. Pass a URL to test another server.

## License

MIT. See [LICENSE](LICENSE). The build copies the same text into the module, so the gateway shows it at install.
