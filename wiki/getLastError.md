# system.dasocket.getLastError

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the getLastError() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/getLastError.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/getLastError.mp4)

[Watch: Lane and Nano explain getLastError()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/getLastError.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Returns the most recent connection error, or `None` if the last attempt succeeded. Useful when [getStatus](./getStatus) shows `RECONNECTING`.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.getLastError(connectionName)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**String** - The error text, or `None`.

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Notes}}$

Throws an error if there is no connection with that name.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
error = system.dasocket.getLastError("feed")
if error:
    system.util.getLogger("daSocket").warn("feed error: " + error)
```

***

[Back to Home](./Home)
