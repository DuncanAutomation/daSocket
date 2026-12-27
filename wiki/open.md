# system.dasocket.open

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Video}}$

[![Watch the open() video](https://raw.githubusercontent.com/DuncanAutomation/daSocket/main/videos/thumbnails/open.jpg)](https://github.com/DuncanAutomation/daSocket/raw/main/videos/open.mp4)

[Watch: Lane and Nano explain open()](https://github.com/DuncanAutomation/daSocket/raw/main/videos/open.mp4) (about 1 minute, with sound and captions; the link downloads the video, then open it to play)

***

$\color{Orange}\Large{\textbf{Description}}$

Opens a named WebSocket connection on the Gateway and waits for it to connect. Once open, the connection stays open and reconnects by itself (with a growing delay, 1 s up to 60 s) until you call [close](./close) or the module stops. Messages the server sends are kept for [readMessages](./readMessages).

If the connection does not open in time, it is closed and removed, and the reason is returned. You can then simply call `open()` again with the same name.

Calling `open()` with a name that is already open:

* **Same URL, headers and sendOnOpen:** the existing connection is kept, including its unread messages.
* **Different settings:** the old connection is closed and a new one replaces it.
* **A name used by an Event Streams WebSocket source:** refused with an error. Pick another name.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```system.dasocket.open(connectionName, url)```

```system.dasocket.open(connectionName, url, timeoutMs)```

```system.dasocket.open(connectionName, url, headers, sendOnOpen)```

```system.dasocket.open(connectionName, url, headers, sendOnOpen, timeoutMs)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type      |Parameter       |Description |
| -------- | -------------- | ---------- |
| String   | connectionName | A name you choose. Use it in every other `system.dasocket` call. |
| String   | url            | The server address, starting with `ws://` or `wss://`. |
| String   | headers        | Optional. Extra handshake headers, one `Name: value` per line. Use `""` for none. |
| String   | sendOnOpen     | Optional. Text sent every time the connection opens (including after a reconnect), for example a login or subscribe message. Use `""` for none. |
| Integer  | timeoutMs      | Optional. How long to wait for the connection, in milliseconds. Default 5000, maximum 60000. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**String** - `"OPEN"` if connected, or `"FAILED: "` followed by the reason (for example a bad URL, a refused connection, or `did not connect within 5000 ms`).

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

Connections always live on the Gateway. In the Designer (Script Console, Designer scripts) the call is forwarded to the Gateway over RPC, so both scopes see the same connections. Perspective scripts run on the Gateway, so they can use it too. Vision Clients are not supported.

***

$\color{Orange}\Large{\textbf{Notes}}$

Throws an error (instead of returning `FAILED`) if `connectionName` is empty or is used by an Event Streams WebSocket source.

***

$\color{Orange}\Large{\textbf{Code Examples}}$

```python
# Simple open, waiting up to 10 seconds
result = system.dasocket.open("echo", "wss://ws.postman-echo.com/raw", 10000)
if result == "OPEN":
    system.dasocket.send("echo", "hi")
else:
    print "Could not connect:", result

# With an auth header and a subscribe message sent on every (re)connect
headers = "Authorization: Bearer my-token"
subscribe = '{"type": "subscribe", "channel": "alarms"}'
print system.dasocket.open("feed", "wss://example.com/stream", headers, subscribe, 15000)
```

***

[Back to Home](./Home)
