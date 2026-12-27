# system.dasocket.send

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the send() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/send.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/send.mp4)

[Watch: Lane and Nano explain send()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/send.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Sends a text message on a connection. If the connection is still connecting or reconnecting, it waits up to 10 seconds for it to open, then waits until the message has been sent.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.send(connectionName, message)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |
| String   | message        | The text to send. JSON is just text: build it with `system.util.jsonEncode`. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**None** - Throws an error if there is no connection with that name, if it did not open within 10 seconds, or if the send failed.

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Notes}}$

Works on any connection, including one owned by an Event Streams WebSocket source.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
system.dasocket.send("echo", "hello there")

# Send JSON
payload = system.util.jsonEncode({"id": 1, "type": "ping"})
system.dasocket.send("feed", payload)
```

***

[Back to Home](./Home)
