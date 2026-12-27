# system.dasocket.sendBinary

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the sendBinary() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/sendBinary.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/sendBinary.mp4)

[Watch: Lane and Nano explain sendBinary()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/sendBinary.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Sends a binary message on a connection. Waits for the connection to open in the same way as [send](./send).

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.sendBinary(connectionName, data)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |
| byte[]   | data           | The bytes to send. |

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
from java.lang import String
data = String("raw bytes").getBytes("UTF-8")
system.dasocket.sendBinary("device", data)
```

***

[Back to Home](./Home)
