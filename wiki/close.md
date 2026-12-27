# system.dasocket.close

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the close() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/close.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/close.mp4)

[Watch: Lane and Nano explain close()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/close.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Closes a connection and forgets it, including any unread messages. Does nothing if no connection has that name. A closed connection does not reconnect.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.close(connectionName)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**None**

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Notes}}$

If the name belongs to an Event Streams WebSocket source, the source's connection is closed too. It opens again the next time the Event Stream starts.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
system.dasocket.close("echo")
print "echo" in system.dasocket.getConnectionNames()    # False
```

***

[Back to Home](./Home)
