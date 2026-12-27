# system.dasocket.readMessages

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the readMessages() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/readMessages.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/readMessages.mp4)

[Watch: Lane and Nano explain readMessages()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/readMessages.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Removes and returns the text messages received on a connection opened with [open](./open), oldest first. Each message is returned once. Up to 1000 unread messages are kept per connection; when that fills up, the oldest are dropped.

Call it on a timer (for example a Gateway Timer Event) or in a loop to process what the server sends.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.readMessages(connectionName)```

```system.dasocket.readMessages(connectionName, max)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |
| Integer  | max            | Optional. The most messages to return. Default 100. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**List of String** - The messages, oldest first. Empty if nothing new arrived.

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Notes}}$

Binary messages are not kept. A connection owned by an Event Streams WebSocket source sends its messages to the Event Stream instead, so `readMessages()` returns an empty list for it. Throws an error if there is no connection with that name.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
# Gateway Timer Event script, every 1 second
for message in system.dasocket.readMessages("feed", 500):
    data = system.util.jsonDecode(message)
    system.tag.writeBlocking(["[default]Feed/LastValue"], [data["value"]])
```

***

[Back to Home](./Home)
