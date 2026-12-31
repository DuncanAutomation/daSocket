# daSocket acceptance test project

An Ignition 8.3 project that runs the tests from [docs/acceptance-test-plan.md](../docs/acceptance-test-plan.md)
from one Perspective page. Test IDs (A1, C3, H1, ...) are the same as in the plan.

- `daSocketTests.zip`: import this into the gateway.
- `daSocketTests/`: the same project as plain files, so changes can be reviewed in git. After changing
  anything there, rebuild the zip with `gradlew testProjectZip`.

## Import it

1. Gateway web page > **Platform > System > Projects > Import Project**.
2. Choose `test-project\daSocketTests.zip`, name the project `daSocketTests`, click **Import**.
   (Tick **Allow Overwrite** when importing a newer copy over an older one.)
3. Open `http://<vm-ip>:8088/data/perspective/client/daSocketTests` in a browser.

The project needs the daSocket module and Perspective (included in a standard install). It has no
database connections or gateway settings, so importing it changes nothing else on the gateway. It also holds
two Event Streams, `haStream` and `haMonitor`. Both ship **disabled** and only matter if the Event Streams
module is installed. Once `haMonitor` is enabled and logged in, it creates nine tags in
`[default]daSocket/EventMonitor`.

Importing with **Allow Overwrite** also replaces both Event Streams, so set their URL and tick **Enabled** again.

The page has three tabs: **Acceptance tests** (sections A to I of the plan), **Event Streams** (section K) and
**Event Monitor** (section L).

## Use it

1. Fill in the settings at the top:
   - **Home Assistant URL**: `ws://<pi-ip>:8123/api/websocket`
   - **HA token**: paste the long-lived access token. The field is not saved with the view, so the token
     never ends up in the project or in git. Alternatively put the token in a text file on the VM and enter
     its path in **token file** (read on the gateway each time a test starts).
   - **Echo server URL**: a public echo server (default `wss://ws.postman-echo.com/raw`).
   - **Unused address**: a `ws://` URL on your LAN where nothing answers, used by the timeout tests (E).
2. The page has three columns: **Tests** on the left (20 %), **Results** in the middle and the **Log**
   on the right (40 % each, newest line at the top). Press a test button. Tests run one at a time on the
   Gateway. The colored status line at the top shows what is running and how the last test ended
   (green pass, red fail, yellow running). Press **Stop running test** to end a long one early.
3. Some tests need you to do something while they watch:
   - **D2**: power the Pi off first, then press.
   - **D3 / D4 / D5**: press first. When the log says `READY`, restart Home Assistant (D3), reboot the
     Pi (D4) or pull its power (D5). The test reports how long daSocket took to notice and to reconnect.
   - **C3**: toggle any light or switch in Home Assistant while it waits.
   - **I1, then I2**: press I1, restart the gateway (leave the module installed and running), and
     press I2 once the page reconnects. Uses only Home Assistant.
4. **Check now (snapshot)** logs every open connection, its status and last error, and the module's
   thread count. **Close all connections** cleans up between tests. **Clear results** empties the results
   table of the tab you are on; the log stays until you press **Clear log**.

## Event Streams tab

Needs the Event Streams module. The project's Event Stream `haStream` uses the daSocket WebSocket source
(connection name `esHa`) and one Script handler that hands every event to `dasocketAT.es.record()`, so the
tests can see what the stream delivered.

1. In the Designer, open **Event Streams > haStream**. In the Source, set the URL to
   `ws://<pi-ip>:8123/api/websocket`, tick **Enabled**, and save.
2. On the **Event Streams** tab, paste the token (or a token file path). The stream itself never stores
   the token: ES2 sends the login on the stream's own connection with `system.dasocket.send("esHa", ...)`.
   Because of that, Home Assistant asks for a login again after every reconnect; press ES2 again then.
3. Run ES1 to ES7 in order. ES4 waits for you to toggle a light. For ES8, press it, then untick Enabled on
   `haStream` and save, then tick it again and save.

## Event Monitor tab

Needs the Event Streams module. Shows one tag for every Home Assistant item on the
[haDashboard](../ha-dashboard/README.md) screen, plus a log of every change. The tags are written by the
Event Stream `haMonitor`, not by the page, so they keep updating when nobody has the page open.

1. In the Designer, open **Event Streams > haMonitor**. In the Source, set the URL to
   `ws://<pi-ip>:8123/api/websocket`, tick **Enabled**, and save.
2. If the Gateway secret `HomeAssistant` / `token` exists (see the haDashboard README), the stream logs in by
   itself. If not, paste the token on the tab and press **Log in**. It is then kept in Gateway memory only, so
   enter it again after a Gateway restart.

How one change travels through the stream:

| Stage | What it does |
|-------|--------------|
| Source | daSocket's WebSocket source, connection `esMonitor` |
| Filter | `dasocketAT.monitor.wanted()` lets item updates through, and answers Home Assistant's login messages |
| Transform | `dasocketAT.monitor.toTagEvent()` turns the message into a tag path, value, quality and time |
| Tag handler | Writes the tag, using `{event.data.tagPath}`, `{event.data.value}` and so on |
| Script handler | `dasocketAT.monitor.record()` adds the line to the log |

To add an item, add a line to `ITEMS` in `dasocketAT.monitor`, save, and press **Reconnect**. The tag is created
and the page shows it. An item that Home Assistant reports as unavailable gets a bad quality and shows
"no value". While the connection is down the tags keep their last value and the status line turns red.

The older tests leave this connection alone: A2, I2 and **Close all connections** ignore `esMonitor`.

---

Results and the log are kept in Gateway memory only. They are lost when the gateway restarts, so copy
anything you want to keep into the plan's tick boxes and findings log.

## Designer scope

The buttons run everything in Gateway scope. To run a test in Designer scope (where calls go to the
Gateway over RPC), use the Script Console:

```python
cfg = {"haUrl": "ws://192.168.1.20:8123/api/websocket", "token": "<paste>",
       "echoUrl": "wss://ws.postman-echo.com/raw", "deadUrl": "ws://192.168.1.250:8123/"}
dasocketAT.runner.runNow("C1", cfg)
```

It prints the same PASS/FAIL lines as the view's log. The `daSocketTest` library script (the original
self-test) is included too: `daSocketTest.runTest()`.

## Where the code is

| Script | What it holds |
|--------|---------------|
| `dasocketAT.cases` | One function per test case, and the list the view shows |
| `dasocketAT.ha` | Home Assistant login, ping, subscribe helpers |
| `dasocketAT.es` | Event Streams test cases, and `record()` used by the `haStream` handler |
| `dasocketAT.monitor` | Event Monitor: the item list, and what the `haMonitor` stream calls |
| `dasocketAT.runner` | Runs a case in the background, keeps results and the log |
| `daSocketTest` | The original quick self-test (`jython/daSocketTest.py`) |

The page shows the view `Main`, a tab container holding the views `daSocketTests`, `EventStreamTests` and
`EventMonitor` (one `EventMonitorItem` per tag). Those only have buttons and bindings: each button calls `dasocketAT.runner.start("<id>", self.view.custom)`.

## Tried before release

The project was imported into a fresh Ignition 8.3.11 gateway (Docker) with this module installed and run
against a stand-in Home Assistant (same login, ping and subscribe messages) and a local echo server. Every
case passed. The first run found two unclear error messages in D1 (a 404 handshake and an unknown host),
which the module now reports as "The server refused the WebSocket handshake (HTTP 404)" and
"Unknown host ...". D5 (power pulled) could not be simulated there; it needs the real Pi.
The Event Streams tab was tried the same way (Event Streams 1.3.11 on that gateway, stream pointed at the
stand-in Home Assistant): ES1 to ES8 passed.
The Event Monitor tab was tried on the same kind of gateway against a real Home Assistant (Docker) with the
same entity names: value changes, an unavailable and a removed item, a Home Assistant restart, a wrong token,
and logging in from the page and from the Gateway secret.
