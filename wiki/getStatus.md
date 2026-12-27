# system.dasocket.getStatus

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the getStatus() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/getStatus.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/getStatus.mp4)

[Watch: Lane and Nano explain getStatus()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/getStatus.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Returns the current state of a connection.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.getStatus(connectionName)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**String** - One of:

|State          |Meaning |
| ------------- | ------ |
| CONNECTING    | The first connection attempt is in progress. |
| OPEN          | Connected and ready to send and receive. |
| RECONNECTING  | The connection dropped and daSocket is waiting to try again. |
| CLOSED        | Closed and not reconnecting. |

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Notes}}$

Throws an error if there is no connection with that name. Use [getConnectionNames](./getConnectionNames) to check first.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
status = system.dasocket.getStatus("feed")
if status != "OPEN":
    print "feed is", status, "-", system.dasocket.getLastError("feed")
```

***

[Back to Home](./Home)
