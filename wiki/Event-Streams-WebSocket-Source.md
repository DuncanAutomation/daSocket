# Event Streams WebSocket Source

$\color{Red}\textbf{Event Streams module: REQUIRED}$

This page only applies if the Inductive Automation **Event Streams** module is installed on the gateway. Without it, the WebSocket source does not appear, and the gateway log says the source is off. The [system.dasocket script functions](./Home) work either way.

***

$\color{Orange}\Large{\textbf{Description}}$

daSocket adds a **WebSocket** source type to Event Streams. Each source holds one connection open while its Event Stream runs, and every message it receives becomes an event in the stream, so you can filter, transform and hand it off with the normal Event Streams stages and handlers. The connection reconnects by itself if it drops. It opens when the stream starts and closes when the stream stops.

***

$\color{Orange}\Large{\textbf{Setup}}$

1. In the Designer, create an Event Stream.
2. Pick **WebSocket** as the source.
3. Fill in the settings below and save the project.

***

$\color{Orange}\Large{\textbf{Settings}}$

|Setting                     |Default |Description |
| -------------------------- | ------ | ---------- |
| Connection Name            | (blank) | The name scripts use with `system.dasocket` functions, for example [send](./send). If blank, the URL is used as the name. Must not match a name a script opened with [open](./open). |
| URL                        | `ws://` | The server address, starting with `ws://` or `wss://`. |
| Headers                    | (blank) | Extra handshake headers, one `Name: value` per line, for example `Authorization: Bearer ...`. |
| Message to Send on Connect | (blank) | Optional text sent every time the connection opens, such as a login or subscribe message. |
| Reconnect Delay Min (ms)   | 1000    | First wait after the connection drops. |
| Reconnect Delay Max (ms)   | 60000   | The wait doubles after each failed attempt, up to this limit. |
| Ping Interval (seconds)    | 30      | How often to ping the server to keep the connection alive. 0 turns it off. |

***

$\color{Orange}\Large{\textbf{Event Data}}$

Text messages arrive as a **String** and binary messages as a **byte[]**. Each event carries this metadata:

|Metadata         |Description |
| --------------- | ---------- |
| connectionName  | The source's connection name. |
| url             | The server address. |
| messageType     | `text` or `binary`. |
| receivedAt      | When the message arrived, in milliseconds since 1970 (epoch). |

Use them in stages and handlers, for example `{event.metadata.connectionName}`.

***

$\color{Orange}\Large{\textbf{Scripts and the Source}}$

A source's connection is listed by [getConnectionNames](./getConnectionNames) and works with [send](./send), [sendBinary](./sendBinary), [getStatus](./getStatus), [getLastError](./getLastError) and [reconnect](./reconnect). Its received messages go to the Event Stream, not to [readMessages](./readMessages). A script can't [open](./open) a connection with the same name as a source.

***

$\color{Orange}\Large{\textbf{Code Examples}}$
```python
# Send a request on the connection an Event Stream source holds open
system.dasocket.send("haFeed", system.util.jsonEncode({"id": 2, "type": "get_states"}))

# Check on it
print system.dasocket.getStatus("haFeed"), system.dasocket.getLastError("haFeed")
```

***

[Back to Home](./Home)
