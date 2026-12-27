# system.dasocket.reconnect

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the reconnect() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/reconnect.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/reconnect.mp4)

[Watch: Lane and Nano explain reconnect()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/reconnect.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Drops the connection and connects again right away, without waiting for the reconnect delay. `sendOnOpen` (if set) is sent again once it opens.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.reconnect(connectionName)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | The name the connection was opened with. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**None** - Returns right away; it does not wait for the new connection. Use [getStatus](./getStatus) to see when it is `OPEN`.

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
system.dasocket.reconnect("feed")
```

***

[Back to Home](./Home)
