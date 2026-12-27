# system.dasocket.hello

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the hello() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/hello.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/hello.mp4)

[Watch: Lane and Nano explain hello()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/hello.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Returns the text "Hello World". Use it as a quick check that daSocket is installed and that `system.dasocket` is loaded in the scope you are running in. It is answered locally and does not touch any connection.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.hello()```

***

$\color{Orange}\Large{\textbf{Parameters}}$

None.

***

$\color{Orange}\Large{\textbf{Returns}}$

**String** - Always `"Hello World"`.

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
print system.dasocket.hello()    # Hello World
```

***

[Back to Home](./Home)
