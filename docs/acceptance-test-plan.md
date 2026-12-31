# daSocket acceptance test plan

**Scope:** the `system.dasocket` script functions that do **not** need Event Streams:
`hello`, `open`, `close`, `send`, `sendBinary`, `readMessages`, `getStatus`, `getLastError`,
`getConnectionNames` and `reconnect`, in both **Designer** and **Gateway** scope.
The Event Streams WebSocket source has its own section, [K](#k-event-streams-source-needs-the-event-streams-module),
which needs the Event Streams module installed.

**Goal:** show that the module installs cleanly, talks to a real server (Home Assistant) and a public echo
server, and recovers by itself when the server goes away.

How to use this file: work through the sections in order. Tick a box when a step or test passes. When
something fails, write what you saw in the **Notes** line of that test and in the [findings log](#7-findings-log)
at the bottom. A failed test is useful: it becomes an issue or a fix.

**Test project:** most of these tests can be run from buttons on one Perspective page. Import
[`test-project/daSocketTests.zip`](../test-project/daSocketTests.zip) into the gateway; see
[test-project/README.md](../test-project/README.md). The manual steps below are still the reference for
what each test checks, and for the Designer-scope tests (B2, C4, G1, G3), which the page can't do.

---

## 1. Test environment

```
 Windows PC                                   Raspberry Pi
 ├─ Designer Launcher + Designer              └─ Home Assistant OS
 ├─ daSocket source + build                      ws://<pi-ip>:8123/api/websocket
 └─ VM (Ignition 8.3 gateway)
      http://<vm-ip>:8088
                 all three on the same home LAN
```

| Item | Value (fill in) |
|------|-----------------|
| PC IP address | |
| VM IP address | |
| Pi / Home Assistant IP address | |
| Ignition version (Gateway > Status > Overview) | 8.3.___ |
| daSocket version (Gateway > Modules) | 3.0.0.__________ |
| Home Assistant version (Settings > About) | |
| VM software (Hyper-V, VirtualBox, VMware) | |

**Recommendation:** give the VM and the Pi fixed addresses with a DHCP reservation on your router, so the
URLs in the tests never change. Use IP addresses in URLs, not `homeassistant.local`: `.local` names often
don't resolve from inside a VM (especially a Linux one), which would look like a daSocket bug when it isn't.

---

## 2. Setup checklist

Do these once, in order. Each ends with a quick check so a setup problem isn't mistaken for a module bug.

### 2.1 VM networking (bridged)

The gateway must be a normal device on your LAN, so it can reach the Pi and the Designer can reach it.
That needs a **bridged** network adapter. The default "NAT" adapter hides the VM behind the PC, and
the Designer can't reach it without extra port forwarding.

- [ ] Set the VM's network adapter to bridged:
  - **Hyper-V:** Virtual Switch Manager > New virtual network switch > **External**, bound to the PC's
    real network adapter. Attach the VM to that switch.
  - **VirtualBox:** VM Settings > Network > Adapter 1 > Attached to: **Bridged Adapter**, pick the PC's
    real adapter.
  - **VMware Workstation/Player:** VM Settings > Network Adapter > **Bridged**.
- [ ] Wired Ethernet on the PC is best. Bridging over Wi-Fi works with most adapters but can be flaky; if
  the VM gets no LAN address on Wi-Fi, that is the likely cause.
- [ ] Inside the VM, confirm it has a LAN address in the same range as the PC (e.g. `192.168.1.x`).
- [ ] From the VM, reach Home Assistant:
  `curl -i http://<pi-ip>:8123/api/` (Windows VM: open the URL in a browser).
  **Pass:** an HTTP **401 Unauthorized** answer. That proves the network path works; 401 only means
  "no token yet".

### 2.2 Install the Ignition 8.3 gateway on the VM

- [ ] VM size: 2 vCPU, 4 GB RAM, 40 GB disk is plenty. Either Windows or Linux (Ubuntu Server LTS uses
  fewer resources) works; daSocket behaves the same on both.
- [ ] Download the Ignition 8.3 installer from inductiveautomation.com and install it as a service.
- [ ] Commission the gateway in a browser at `http://<vm-ip>:8088` (create the admin user, Standard edition).
- [ ] If the VM has a firewall (Windows Defender Firewall, or `ufw` on Ubuntu), allow inbound TCP
  **8088** (and 8060 only if you later add a gateway network). The Ignition installer usually does this on Windows.
- [ ] From the PC, open `http://<vm-ip>:8088`. **Pass:** the gateway home page loads.
- [ ] Note: without a license the gateway runs in a **2-hour trial**. When it runs out, scripts and
  connections stop until you reset the trial from the gateway home page. If a test fails for no reason,
  check the trial timer first.

### 2.3 Install the signed daSocket module

- [ ] On the PC, build from `e:\daSocket`: `gradlew.bat build`. Confirm `build\daSocket.modl` exists (the
  signed one; signing is already set up on this PC).
- [ ] Gateway web page > **Platform > System > Modules** > **Install or Upgrade a Module**, choose
  `daSocket.modl`, accept the license and **trust the certificate** when asked.
- [ ] **Pass:** daSocket shows as **Running**. The gateway log (**Status > Diagnostics > Logs**, filter
  `daSocket`) has the line *"Event Streams is not installed, so the WebSocket Event Streams source is off.
  The system.dasocket scripting functions still work."* and no errors.
- [ ] On the PC, install the **Designer Launcher** from the gateway home page, add the gateway
  `http://<vm-ip>:8088`, open the Designer and create a test project, e.g. `daSocketTest`.

### 2.4 Home Assistant long-lived access token (kept out of git)

- [ ] In Home Assistant: click your user (bottom left) > **Security** tab > **Long-lived access tokens** >
  **Create token**, name it `daSocket test`. Copy it now; Home Assistant shows it only once.
- [ ] Store it **outside the repo**: in your password manager, or in
  `%USERPROFILE%\.dasocket\ha-token.txt` (that folder is not inside `e:\daSocket`, so git can never pick it up).
- [ ] Never paste the token into a Project Library script, a tag, or any file in `e:\daSocket`. In the
  tests below it is typed into the Script Console for that session only, or passed in a message payload.
  daSocket keeps it only in Gateway memory, and it is gone when the connection closes.
- [ ] When testing is finished, delete the token in Home Assistant (same page) and make a new one if needed later.

### 2.5 Test helpers in the Designer project

- [ ] **Project Library script `daSocketTest`:** paste in `jython/daSocketTest.py` from the repo (see the
  wiki's Self-Test page). Save the project.
- [ ] **Project Library script `haTest`:** paste in the helper below. Save the project. It contains no token.

```python
"""Helpers for the Home Assistant acceptance tests. Holds no secrets: pass the token in."""
import time

HA_NAME = "ha"


def authMessage(token):
    return system.util.jsonEncode({"type": "auth", "access_token": token})


def openHa(url, token, timeoutMs=10000, name=HA_NAME):
    """Opens the connection with the auth message as sendOnOpen, so it re-authenticates after every reconnect."""
    return system.dasocket.open(name, url, "", authMessage(token), timeoutMs)


def waitFor(msgType, timeoutSec=5, name=HA_NAME):
    """Reads messages until one has "type" == msgType. Returns (that message as a dict, all messages read)."""
    seen = []
    deadline = time.time() + timeoutSec
    while time.time() < deadline:
        for raw in system.dasocket.readMessages(name, 1000):
            msg = system.util.jsonDecode(raw)
            seen.append(msg)
            if msg.get("type") == msgType:
                return msg, seen
        time.sleep(0.2)
    return None, seen


def waitForStatus(status, timeoutSec, name=HA_NAME):
    """Polls getStatus until it equals status. Returns the seconds it took, or None on timeout."""
    start = time.time()
    while time.time() - start < timeoutSec:
        if system.dasocket.getStatus(name) == status:
            return round(time.time() - start, 1)
        time.sleep(0.5)
    return None
```

- [ ] **Gateway message handler `dasocketCall`** (Project > Gateway Events > Message Handlers, add
  `dasocketCall`). It runs any `system.dasocket` function in **Gateway scope** so it can be compared
  with the Designer:

```python
def handleMessage(payload):
    fn = getattr(system.dasocket, payload["fn"])
    return fn(*payload.get("args", []))
```

Call it from the Script Console like this (use your project name):

```python
def gw(fn, *args):
    return system.util.sendRequest("daSocketTest", "dasocketCall", {"fn": fn, "args": list(args)}, timeoutSec=90)

print gw("hello")                # runs on the Gateway, not in the Designer
```

**Background:** the Script Console runs in Designer scope, where each `system.dasocket` call is forwarded to
the Gateway over RPC. The message handler runs the same functions directly on the Gateway. Testing both
proves both paths work.

---

## 3. Home Assistant WebSocket in one minute

Home Assistant's WebSocket API (`ws://<pi-ip>:8123/api/websocket`) always starts with a short login:

1. You connect. HA sends `{"type": "auth_required", "ha_version": "..."}`.
2. You send `{"type": "auth", "access_token": "<token>"}`.
3. HA answers `{"type": "auth_ok", ...}`, or `{"type": "auth_invalid", "message": "..."}` and then closes the connection.
4. After `auth_ok` every command carries an `id` that **must go up by one or more** each time on that connection, e.g.
   - `{"id": 1, "type": "ping"}` → `{"id": 1, "type": "pong"}`
   - `{"id": 2, "type": "subscribe_events", "event_type": "state_changed"}` → a `result` message, then an
     `event` message every time any entity changes.

How daSocket fits: `open()` with the auth message as **sendOnOpen** sends step 2 automatically, on the first
connect *and* after every reconnect. Your script then reads `auth_required`/`auth_ok` with `readMessages()`.

Things to keep in mind while testing (found by reading the code, to be confirmed by the tests):

- `open()` returns `OPEN` as soon as the **WebSocket** connects. Login happens afterwards, so `OPEN` does
  not mean the token was accepted. Always look for `auth_ok`.
- After a reconnect, HA treats it as a brand-new session: ids start over, and **subscriptions are gone**.
  sendOnOpen logs in again, but a script must notice the new `auth_ok` and subscribe again.
- When the server closes the connection cleanly, `getLastError()` may stay `None`; it is mainly set for
  network errors.

---

## 4. Test cases

Run each test in the **Designer Script Console** unless it says otherwise. Set these at the top of the
console session (re-run them after reopening the Designer):

```python
HA_URL = "ws://<pi-ip>:8123/api/websocket"
TOKEN  = "<paste token here, this session only>"
ECHO   = "wss://ws.postman-echo.com/raw"
import time, haTest
```

Clean up between tests: `for n in system.dasocket.getConnectionNames(): system.dasocket.close(n)`

### A. Install and basics

#### A1. Module loaded in both scopes
- Steps: `print system.dasocket.hello()` and `print gw("hello")`.
- Pass: both print `Hello World`. Autocomplete lists all 10 functions after typing `system.dasocket.`.
- [ ] Pass  [ ] Fail  Notes:

#### A2. No connections at start
- Steps: `print system.dasocket.getConnectionNames()` and `print gw("getConnectionNames")`.
- Pass: both `[]` on a freshly started gateway.
- [ ] Pass  [ ] Fail  Notes:

### B. Echo server (internet)

#### B1. Self-test, Designer scope
- Steps: `daSocketTest.runTest()`
- Pass: `ALL PASSED` (hello, open, send, echo, close).
- [ ] Pass  [ ] Fail  Notes:

#### B2. Self-test, Gateway scope
- Steps: add a second message handler `dasocketSelfTest` with
  `def handleMessage(payload): return daSocketTest.runTest()`, then
  `print system.util.sendRequest("daSocketTest", "dasocketSelfTest", timeoutSec=60)`.
- Pass: prints `True`. The PASS/FAIL lines go to the gateway's wrapper log, not the console.
- [ ] Pass  [ ] Fail  Notes:

#### B3. sendBinary
- Steps: `print system.dasocket.open("echo", ECHO, 10000)`, then
  `system.dasocket.sendBinary("echo", bytearray("abc"))` and `system.dasocket.send("echo", "after-binary")`,
  wait 2 s, `print system.dasocket.readMessages("echo")`.
- Pass: `sendBinary` raises no error; `readMessages` contains `after-binary` and **no** binary message
  (binary messages are not kept, by design). `getStatus("echo")` is still `OPEN`.
- [ ] Pass  [ ] Fail  Notes:

### C. Home Assistant connect and login

#### C1. Connect and log in
- Steps: `print haTest.openHa(HA_URL, TOKEN)`, then `print haTest.waitFor("auth_ok")[0]`.
- Pass: `OPEN`, then a dict with `type: auth_ok`. `getStatus("ha")` is `OPEN`, `getLastError("ha")` is `None`.
- [ ] Pass  [ ] Fail  Notes:

#### C2. Ping / pong
- Steps (after C1): `system.dasocket.send("ha", '{"id": 1, "type": "ping"}')`, then `print haTest.waitFor("pong")[0]`.
- Pass: `{"id": 1, "type": "pong"}` within a second.
- [ ] Pass  [ ] Fail  Notes:

#### C3. Subscribe to events
- Steps: `system.dasocket.send("ha", '{"id": 2, "type": "subscribe_events", "event_type": "state_changed"}')`.
  Toggle any light or switch in HA. `print haTest.waitFor("event", 10)[0]`.
- Pass: a `result` with `success: true`, then an `event` for the entity you toggled.
- [ ] Pass  [ ] Fail  Notes:

#### C4. Same connection seen from the Gateway
- Steps (C3 still open): `print gw("getConnectionNames")`, `print gw("getStatus", "ha")`. Toggle a light,
  then `print gw("readMessages", "ha", 10)`.
- Pass: `ha` is listed, status `OPEN`, and the Gateway call returns the new event messages (the inbox is
  shared; a message read in one scope is not returned again in the other).
- [ ] Pass  [ ] Fail  Notes:

#### C5. Bad token
- Steps: `print haTest.openHa(HA_URL, "not-a-real-token", name="haBad")`, then
  `print haTest.waitFor("auth_invalid", 5, name="haBad")[0]`. Watch `getStatus("haBad")` for about 10 s.
  **Close it straight after:** `system.dasocket.close("haBad")`.
- Pass: `open()` returns `OPEN` (the socket connects; login fails later, as described in section 3); an
  `auth_invalid` message arrives; HA closes the connection and daSocket goes `RECONNECTING` and keeps
  retrying with a growing delay. No Gateway errors other than warnings in the `daSocket.haBad` log.
- Note: each retry is a failed login in HA (it shows a "Login attempt failed" notification). If HA's
  `ip_ban_enabled` is on, enough retries can ban the VM's IP, which is why the connection is closed at once.
- [ ] Pass  [ ] Fail  Notes:

### D. Unreachable server, restarts and reconnect

#### D1. Error messages for bad addresses
For each line, run `print system.dasocket.open("bad", <url>, 5000)`, then `print system.dasocket.getConnectionNames()`.

| URL | Expected `FAILED:` reason | Pass |
|-----|--------------------------|------|
| `http://<pi-ip>:8123/api/websocket` | URL must start with ws:// or wss:// | [ ] |
| `ws://` | not a valid URL, or has no host name | [ ] |
| `ws://<pi-ip>:9999/api/websocket` (wrong port) | Could not connect ... (refused, or nothing is listening there) | [ ] |
| `ws://<pi-ip>:8123/api/wrong` (wrong path) | The server refused the WebSocket handshake (HTTP 404) | [ ] |
| `ws://nosuchhost.invalid/` | Unknown host | [ ] |

- Pass for all: returns within about 5 s, reason is readable, and `bad` is **not** in `getConnectionNames()`
  afterwards (a failed open cleans up after itself).
- Notes:

#### D2. HA not running when opening
- Steps: power the Pi off (or unplug its network cable). Run `print haTest.openHa(HA_URL, TOKEN, 5000)`.
- Pass: `FAILED: ...` with a readable reason within about 5 s; `ha` not listed afterwards.
- [ ] Pass  [ ] Fail  Notes:

#### D3. Home Assistant restart while connected
- Steps: open and log in (C1), subscribe (C3). In HA, **Settings > System > Restart Home Assistant**
  (restarts HA only, not the Pi). Then `print haTest.waitForStatus("RECONNECTING", 30)` and
  `print haTest.waitForStatus("OPEN", 180)`, then `print haTest.waitFor("auth_ok", 10)[0]`.
- Pass: status goes `RECONNECTING`, then back to `OPEN` by itself with no script action, and a **new**
  `auth_ok` arrives (sendOnOpen logged in again). Toggle a light: events do **not** arrive until you
  re-send `subscribe_events` (expected, see section 3). Record how long it took to come back.
- [ ] Pass  [ ] Fail  Time to reconnect after HA was back: ___ s  Notes:

#### D4. Pi reboot while connected
- Steps: as D3, but **Settings > System > (power icon) > Reboot system**. The Pi is gone for 1 to 3 minutes.
- Pass: as D3. Because the retry delay doubles up to 60 s (plus up to 20 % random jitter), daSocket should be
  `OPEN` again no more than about **75 s** after the HA web page loads again.
- [ ] Pass  [ ] Fail  Time to reconnect after HA was back: ___ s  Notes:

#### D5. Pi power pulled while connected (unclean)
- Steps: open and log in. Pull the Pi's power (or network cable) without shutting down. Every 30 s run
  `print system.dasocket.getStatus("ha"), system.dasocket.getLastError("ha")` for up to 15 minutes. Then
  restore power.
- This is an **observation test**: with no clean close, the Gateway only notices when network writes start
  failing, which may take a while. daSocket sends a ping every 30 s, which should help.
- Pass: daSocket eventually reports `RECONNECTING`, and is `OPEN` again by itself (with a new `auth_ok`)
  after the Pi is back. Record how long detection took. Over 5 minutes goes in the findings log as an
  improvement idea (e.g. "no pong received" detection).
- [ ] Pass  [ ] Fail  Time until RECONNECTING: ___  Notes:

#### D6. reconnect()
- Steps: open and log in, drain with `system.dasocket.readMessages("ha", 1000)`. Run
  `system.dasocket.reconnect("ha")`, then `print haTest.waitForStatus("OPEN", 10)` and
  `print haTest.waitFor("auth_ok")[0]`. Also try `print gw("reconnect", "ha")`.
- Pass: returns at once; status is `OPEN` again within a couple of seconds; a new `auth_required`/`auth_ok`
  pair arrives. `reconnect("nosuch")` raises a "No daSocket connection named 'nosuch'" error.
- [ ] Pass  [ ] Fail  Notes:

#### D7. send() while reconnecting, and to unknown names
- Steps: (a) Start D4 (Pi reboot) and, while status is `RECONNECTING`, run
  `system.dasocket.send("ha", '{"id": 99, "type": "ping"}')`. (b) `system.dasocket.send("nosuch", "x")`.
  (c) After `close("ha")`, `system.dasocket.send("ha", "x")`.
- Pass: (a) waits about 10 s, then raises "did not open within 10 s (state RECONNECTING ...)" and the
  Designer stays responsive; (b) and (c) raise "No daSocket connection named ..." at once.
- [ ] Pass  [ ] Fail  Notes:

### E. open() timeout values

Use an address on your LAN that nothing answers on, e.g. an unused IP like `ws://192.168.1.250:8123/`
(check first that nothing has it). Time each call:
`t = time.time(); print system.dasocket.open("to", URL, <timeout>); print round(time.time() - t, 1)`

| # | timeoutMs | Expected | Seconds taken | Pass |
|---|-----------|----------|---------------|------|
| E1 | (left out) | `FAILED` after about 5 s (the default) | | [ ] |
| E2 | `2000` | `FAILED` after about 2 s | | [ ] |
| E3 | `15000` | `FAILED` within about 15 s with a readable reason, such as "Timed out connecting to ..." (one connect attempt gives up at 10 s) or "Could not connect ..." | | [ ] |
| E4 | `120000` | Capped at 60 s: `FAILED` after about 60 s, and the Designer does not report an RPC timeout | | [ ] |
| E5 | `0` or `-5` | Treated as 1 ms: `FAILED: did not connect within 1 ms` almost at once, no exception | | [ ] |
| E6 | `10000` against `HA_URL` | `OPEN` in well under 1 s (timeout is a maximum, not a fixed wait) | | [ ] |
| E7 | `120000` from Gateway scope: `gw("open", "to", URL, "", "", 120000)` | `FAILED` after about 60 s | | [ ] |

- Pass for all: matches the table, and `to` is not left in `getConnectionNames()` after a `FAILED`.
- Notes:

### F. Opening a name that is already open

#### F1. Same settings: connection kept
- Steps: open and log in to HA, drain messages, send a ping (`id` 10) and **don't** read the pong. Run
  `print haTest.openHa(HA_URL, TOKEN)` again, then `print system.dasocket.readMessages("ha")`.
- Pass: second `open()` returns `OPEN` immediately; the pong is still there (unread messages kept); HA's
  logs / the daSocket log show no new connection (no new `auth_required`).
- [ ] Pass  [ ] Fail  Notes:

#### F2. Different settings: connection replaced
- Steps: with `ha` open and an unread pong waiting, open `ha` with a different sendOnOpen, e.g.
  `system.dasocket.open("ha", HA_URL, "", haTest.authMessage(TOKEN) + " ", 10000)`, then read messages.
- Pass: `OPEN`; the old unread pong is gone; a fresh `auth_required` (and `auth_ok`) arrives; only one `ha`
  in `getConnectionNames()`.
- [ ] Pass  [ ] Fail  Notes:

#### F3. Same name from both scopes
- Steps: open `ha` in the Designer, then `print gw("open", "ha", HA_URL, "", haTest.authMessage(TOKEN), 10000)`.
- Pass: Gateway call returns `OPEN` and reuses the same connection (F1 behavior), since both scopes share one Gateway.
- [ ] Pass  [ ] Fail  Notes:

#### F4. close() twice and close() of an unknown name
- Steps: `system.dasocket.close("ha")` twice; `system.dasocket.close("nosuch")`; then
  `system.dasocket.getStatus("ha")`.
- Pass: the closes raise no error; `getStatus("ha")` raises "No daSocket connection named 'ha'"; HA's side
  is disconnected.
- [ ] Pass  [ ] Fail  Notes:

### G. Designer vs Gateway scope

#### G1. Connections outlive the Designer
- Steps: open and log in to HA in the Designer. Close the Designer completely. Toggle a light in HA. Reopen
  the Designer, then `print system.dasocket.getConnectionNames()` and `print system.dasocket.readMessages("ha")`.
- Pass: `ha` is still listed and `OPEN` (connections live on the Gateway, not in the Designer); the auth
  messages and anything received meanwhile are waiting.
- [ ] Pass  [ ] Fail  Notes:

#### G2. Errors come through RPC as readable messages
- Steps: in the Designer, `system.dasocket.getStatus("nosuch")` and `system.dasocket.open("", HA_URL)`.
- Pass: each raises an error whose text says what is wrong ("No daSocket connection named ...",
  "connectionName can't be empty"), not a bare RPC failure.
- [ ] Pass  [ ] Fail  Notes:

#### G3. Gateway timer script (real-world use)
- Steps: add a **Gateway Timer Event** (every 1000 ms) that reads `system.dasocket.readMessages("ha", 500)`
  and logs the count with `system.util.getLogger("haTimer").info(...)` when it is not zero. Open and
  subscribe in the Designer, toggle lights, watch the gateway log. Disable the timer afterwards.
- Pass: the timer logs the events. After `close("ha")` the timer logs "No daSocket connection named 'ha'"
  errors, which is expected (a real script should check `getConnectionNames()` first).
- [ ] Pass  [ ] Fail  Notes:

### H. 1000-message inbox limit

Uses HA ping/pong to fill the inbox, so no extra software is needed.

#### H1. Oldest messages dropped beyond 1000
- Steps:
  ```python
  print haTest.openHa(HA_URL, TOKEN); print haTest.waitFor("auth_ok")[0]
  for i in range(1, 1101):
      system.dasocket.send("ha", '{"id": %d, "type": "ping"}' % i)
  time.sleep(5)
  msgs = system.dasocket.readMessages("ha", 2000)
  print len(msgs), msgs[0], msgs[-1]
  print system.dasocket.readMessages("ha")
  ```
- Pass: exactly **1000** messages; the first is the pong for id **101**; the last is id **1100**; the second
  read is `[]`. The 1100 sends take a while from the Designer (one RPC each), which is fine.
- [ ] Pass  [ ] Fail  Notes:

#### H2. max argument
- Steps: refill with 300 pings (ids 1101 to 1400), wait 3 s. `len(readMessages("ha"))`, then
  `len(readMessages("ha", 50))`, then `readMessages("ha", 0)`, then `len(readMessages("ha", 1000))`.
- Pass: 100, 50, `[]`, 150, in that order, oldest first.
- [ ] Pass  [ ] Fail  Notes:

### I. Gateway restart (Home Assistant only)

Checks that a gateway restart closes every connection and that the module comes back cleanly, without
leftover threads (the thread leak from the forum post). The module stays installed and running the whole
time: don't stop or disable it.

#### I1 / I2. Restart closes everything and the module comes back clean
- Steps: (1) press **I1** on the test page. It logs in to Home Assistant and notes the module's threads.
  (2) Restart the gateway. (3) When the page reconnects, press **I2**.
  Without the test page: open and log in to `ha` (C1), restart the gateway, then run A2 and C1, and check
  **Status > Diagnostics > Threads** (filter `dasocket`).
- Pass: after the restart there are no connections (`open()` connections are not saved, by design);
  `hello()` works; Home Assistant can be opened and logged in to again; exactly one `dasocket-scheduler`
  thread exists after that first connection.
- [ ] Pass  [ ] Fail  Notes:

### J. Optional: overnight soak

- Steps: leave `ha` open and subscribed with the G3 timer running overnight. Next morning check: status
  `OPEN`, events still arriving, thread count unchanged, gateway memory (Status > Overview) not climbing,
  no repeated warnings in the `daSocket` log.
- [ ] Pass  [ ] Fail  Notes:

### K. Event Streams source (needs the Event Streams module)

Run these on the **Event Streams** tab of the test page. The project includes an Event Stream named
`haStream`: its source is the daSocket WebSocket source (connection name `esHa`) and its only handler is a
Script handler that passes every event to `dasocketAT.es.record()`, so the page can check what the stream
delivered. The stream stores no token (its "send on open" is empty): ES2 logs in by sending the auth
message on the stream's own connection with `system.dasocket.send("esHa", ...)`.

Setup: in the Designer, open **Event Streams > haStream**, set the source URL to
`ws://<pi-ip>:8123/api/websocket`, tick **Enabled**, save. Paste the token on the Event Streams tab.

| ID | What it checks | Pass |
|----|----------------|------|
| ES1 | Stream and connection exist | `haStream` is listed by `system.eventstream.listEventStreams`; `esHa` is OPEN |
| ES2 | Login and metadata through the stream | `auth_required` and `auth_ok` arrive as stream events; metadata `connectionName`, `url`, `messageType` (`text`) and `receivedAt` (epoch ms) are right |
| ES3 | Ping / pong | a `pong` with the same id arrives through the stream (run ES2 first) |
| ES4 | subscribe_events | subscribe is accepted and a `state_changed` event arrives when you toggle a light |
| ES5 | Script limits on a stream's connection | `readMessages("esHa")` is empty; `open("esHa", ...)` is refused with a message naming Event Streams; the connection stays |
| ES6 | reconnect() | `esHa` is OPEN again, a new `auth_required` comes through, login works again |
| ES7 | Diagnostics | `system.eventstream.getDiagnostics` answers and the handler has received events |
| ES8 | Disable / enable the stream | press ES8, then untick Enabled on `haStream` and save, then tick it and save: `esHa` goes away, then comes back OPEN |

- [ ] ES1  [ ] ES2  [ ] ES3  [ ] ES4  [ ] ES5  [ ] ES6  [ ] ES7  [ ] ES8  Notes:

### L. Event Monitor (needs the Event Streams module)

Look at the **Event Monitor** tab of the test page. The Event Stream `haMonitor` (connection `esMonitor`) writes
one tag per Home Assistant item, in `[default]daSocket/EventMonitor`. Set it up as described in
[test-project/README.md](../test-project/README.md#event-monitor-tab). There are no buttons to run; do the
action and watch.

| ID | Do this | Pass |
|----|---------|------|
| EM1 | Enable `haMonitor` and log in | the status line is green and all nine tags have the value Home Assistant shows |
| EM2 | Switch the table lamp and change its brightness | both lamp tags follow within a second or two, and the log shows old and new value |
| EM3 | Restart Home Assistant | the status line turns red, then green again, and the tags update again without any help |
| EM4 | Close the page, change the lamp, look at the tag in the Designer's Tag Browser | the tag changed: the stream works without the page |

- [ ] EM1  [ ] EM2  [ ] EM3  [ ] EM4  Notes:

---

## 5. Exit criteria

Acceptance passes when:

- [ ] All of sections A to I pass (D5 and J may be recorded as findings instead).
- [ ] If the gateway has Event Streams: sections K and L pass.
- [ ] No `ERROR` lines from `daSocket*` loggers during the run (warnings during the failure tests are expected).
- [ ] Every finding below has an issue, a fix, or a note that it is accepted as-is.

## 6. Recommendations

- Run sections in order the first time: each one assumes the one before it works.
- Keep the gateway log open in a browser tab (Status > Diagnostics > Logs, filter `daSocket`) while testing.
  The `daSocket.<name>` loggers say exactly when each connection opens, drops and retries.
- Write down times for D3, D4, D5 and E. They show whether the retry delays feel right for real use.
- Reset the 2-hour trial before long sections (D4, D5, H, J) so it doesn't run out mid-test.

## 7. Findings log

| # | Test | What happened | Severity (bug / improvement / doc) | Follow-up |
|---|------|---------------|------------------------------------|-----------|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

Run date: ________  Tester: ________  Result: [ ] Accepted  [ ] Not yet
