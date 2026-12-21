# daSocket: The Duncan Automation WebSocket Module Wiki

daSocket lets Ignition 8.3 act as a WebSocket client. Connections live on the Gateway, stay open, and reconnect by themselves, so scripts no longer have to hold a socket open or clean up threads. It came out of the forum thread [Ignition as WebSocket client](https://forum.inductiveautomation.com/t/ignition-as-websocket-client/112935).

***

## Do I need the Event Streams module?

Event Streams is an optional, separately licensed Inductive Automation module. daSocket installs and works without it.

| Feature | Event Streams module |
| ------- | -------------------- |
| All `system.dasocket` script functions | $\color{Green}\textbf{NOT required}$ |
| WebSocket source for Event Streams | $\color{Red}\textbf{REQUIRED}$ |

Without Event Streams, the gateway log notes that the WebSocket source is off, and everything else loads as normal.

***
## [Getting Started](./Getting-Started)

* [Build, sign and install the module](./Getting-Started)
* [Self-test script (daSocketTest.py)](./Self-Test)
***
## [Connection Tools](./Connection-Tools) - Event Streams NOT required

* [system.dasocket.open](./open)
* [system.dasocket.close](./close)
* [system.dasocket.reconnect](./reconnect)
* [system.dasocket.getConnectionNames](./getConnectionNames)
***
## [Message Tools](./Message-Tools) - Event Streams NOT required

* [system.dasocket.send](./send)
* [system.dasocket.sendBinary](./sendBinary)
* [system.dasocket.readMessages](./readMessages)
***
## [Status Tools](./Status-Tools) - Event Streams NOT required

* [system.dasocket.hello](./hello)
* [system.dasocket.getStatus](./getStatus)
* [system.dasocket.getLastError](./getLastError)
***
## [Event Streams WebSocket Source](./Event-Streams-WebSocket-Source) - Event Streams REQUIRED

* [Set up a WebSocket source in an Event Stream](./Event-Streams-WebSocket-Source)
***
## License

MIT. Copyright 2026 Duncan Automation. See [LICENSE](https://github.com/DuncanAutomation/daSocket/blob/main/LICENSE).
