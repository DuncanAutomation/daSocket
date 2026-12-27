# system.dasocket.getConnectionNames

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the getConnectionNames() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/getConnectionNames.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/getConnectionNames.mp4)

[Watch: Lane and Nano explain getConnectionNames()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/getConnectionNames.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Lists the names of every daSocket connection on the Gateway: the ones scripts opened with [open](./open) and the ones owned by Event Streams WebSocket sources.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.getConnectionNames()```

***

$\color{Orange}\Large{\textbf{Parameters}}$

None.

***

$\color{Orange}\Large{\textbf{Returns}}$

**List of String** - The connection names.

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
for name in system.dasocket.getConnectionNames():
    print name, system.dasocket.getStatus(name)
```

***

[Back to Home](./Home)
