# daSocket

Duncan Automation's WebSocket client module for Ignition 8.3.

It fixes the problem from the forum thread
[Ignition as WebSocket client](https://forum.inductiveautomation.com/t/ignition-as-websocket-client/112935).
A Jython script can open a WebSocket, but it keeps no handle on the socket and doesn't reconnect.
It also leaks threads when scripts restart. daSocket moves the connection into a Gateway module instead.

## What it adds

- **A "WebSocket" source for Event Streams.** Each source holds one connection open while its stream runs.
  It reconnects with exponential backoff and pings to keep the socket alive. Every message it receives
  goes into the stream: text frames as a `String` and binary frames as a `byte[]`. The metadata carries
  `connectionName`, `url`, `messageType` and `receivedAt`.
- **`system.dasocket` script functions (Gateway scope):** `send(name, message)`, `sendBinary(name, data)`,
  `getStatus(name)`, `getLastError(name)`, `getConnectionNames()` and `reconnect(name)`.

## Layout

| Folder      | Runs in            | Contents                                                     |
|-------------|--------------------|--------------------------------------------------------------|
| `common/`   | Gateway + Designer | Module ids and `WebSocketSourceConfig` (the saved settings)  |
| `gateway/`  | Gateway            | Connection code, Event Streams source, script functions      |
| `designer/` | Designer           | The settings panel shown in the Event Streams editor         |

## Build

You need JDK 17 or newer (tested with 17, 21 and 25). The build always produces Java 17 bytecode, which is what Ignition 8.3 runs. Gradle 9.2.1 downloads itself through the wrapper.

```
gradlew.bat build
```

The unsigned module is written to `build/daSocket.unsigned.modl`.

## Try it

1. Start a test gateway in developer mode so it accepts unsigned modules. Add
   `-Dia.developer.moduleupload=true` and `-Dignition.allowunsignedmodules=true` to the wrapper JVM args.
2. Install the `.modl` and restart the gateway. Ignition 8.3 needs a restart after installing a module.
3. In the Designer, create an Event Stream and pick the **WebSocket** source. Set a connection name and
   a URL, for example `wss://ws.postman-echo.com/raw`, and add a Logger handler.
4. From a gateway script, call `system.dasocket.send("myConnection", "hello")`.

The script functions are gateway-scoped, so the Designer's Script Console can't see them yet.
Supporting it would take an RPC call from the Designer to the Gateway.
