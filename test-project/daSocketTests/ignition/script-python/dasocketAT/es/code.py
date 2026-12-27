"""
daSocket acceptance tests: Event Streams (needs the Event Streams module).

The project includes an Event Stream named haStream. Its source is daSocket's WebSocket source with the
connection name esHa, and its only handler is a Script handler that calls record() below, so the test
page can see every event the stream delivers.

The stream logs in to nothing by itself: its sendOnOpen is empty, so no token is ever saved in the
project. The tests log in from the page instead, by sending the auth message on the stream's own
connection with system.dasocket.send("esHa", ...).

Before the first run: in the Designer, open Event Streams > haStream, set the source URL to your
Home Assistant (ws://<pi-ip>:8123/api/websocket), tick Enabled, and save.
"""
import time

STREAM = "haStream"
CONN = "esHa"
KEEP = 500

ha = dasocketAT.ha
expectError = dasocketAT.runner.expectError


# ------------------------------------------------------------------ called by the stream's Script handler

def _meta(event, key):
    md = event.metadata
    for get in (lambda: md[key], lambda: md.get(key), lambda: getattr(md, key)):
        try:
            value = get()
            if value is not None:
                return value
        except:
            pass
    return None


def record(events):
    """Keeps the newest events (data + metadata) in Gateway memory for the tests to read."""
    st = dasocketAT.runner._state()
    buf = st.setdefault("esEvents", [])
    for event in events:
        data = event.data
        if not isinstance(data, basestring):
            try:
                data = data.tostring()  # byte[] from a binary frame
            except:
                data = unicode(data)
        buf.append({"data": unicode(data),
                    "connectionName": _meta(event, "connectionName"),
                    "url": _meta(event, "url"),
                    "messageType": _meta(event, "messageType"),
                    "receivedAt": _meta(event, "receivedAt"),
                    "at": time.time()})
    st["esCount"] = st.get("esCount", 0) + len(events)
    del buf[:-KEEP]


# ------------------------------------------------------------------ helpers

def _events():
    return dasocketAT.runner._state().setdefault("esEvents", [])


def _mark():
    """The number of events seen so far; pass it to _waitEvent to look only at newer ones."""
    return dasocketAT.runner._state().get("esCount", 0)


def _waitEvent(ctx, mark, test, timeoutSec):
    """Waits for an event newer than mark whose decoded data passes test(msg). Returns (msg, event) or (None, seen types)."""
    deadline = time.time() + timeoutSec
    seenTypes = []
    while True:
        st = dasocketAT.runner._state()
        newCount = st.get("esCount", 0) - mark
        if newCount > 0:
            for event in _events()[-min(newCount, KEEP):]:
                msg = ha.decode(event["data"])
                if test(msg):
                    return msg, event
                if msg.get("type") not in seenTypes:
                    seenTypes.append(msg.get("type"))
        if time.time() >= deadline:
            return None, seenTypes
        ctx.sleep(0.2)


def _project():
    return system.util.getProjectName()


def _streamReady(ctx):
    """Checks the stream's connection exists and is open. Returns True if the tests can go on."""
    if CONN not in list(system.dasocket.getConnectionNames()):
        ctx.check(False, "connection '%s' exists" % CONN,
                  "not found. In the Designer, open Event Streams > %s, set the URL, tick Enabled, save" % STREAM)
        return False
    seconds = ha.waitStatus(ctx, CONN, "OPEN", 15)
    return ctx.check(seconds is not None, "connection '%s' is OPEN" % CONN,
                     "status %s, last error %s" % (system.dasocket.getStatus(CONN), system.dasocket.getLastError(CONN)))


def _login(ctx):
    """Sends the auth message on the stream's connection and waits for auth_ok to come through the stream."""
    ctx.needToken()
    mark = _mark()
    system.dasocket.send(CONN, ha.authMessage(ctx.cfg["token"]))
    msg, event = _waitEvent(ctx, mark, lambda m: m.get("type") in ("auth_ok", "auth_invalid"), 10)
    if msg is not None and msg.get("type") == "auth_invalid":
        ctx.check(False, "auth_ok through the stream", "auth_invalid: %s (already logged in, or a bad token)" % msg.get("message"))
        return False
    return ctx.check(msg is not None, "auth_ok arrived through the stream", event if msg is None else "")


# ------------------------------------------------------------------ cases

def es1_setup(ctx):
    streams = system.eventstream.listEventStreams(_project())
    ctx.check(STREAM in unicode(streams), "Event Stream '%s' is in the project" % STREAM, streams)
    _streamReady(ctx)


def es2_login(ctx):
    if not _streamReady(ctx):
        return
    # A fresh connection gets auth_required first; reconnect so the whole login goes through the stream.
    mark = _mark()
    system.dasocket.reconnect(CONN)
    ha.waitStatus(ctx, CONN, "OPEN", 10)
    msg, event = _waitEvent(ctx, mark, lambda m: m.get("type") == "auth_required", 10)
    ctx.check(msg is not None, "auth_required arrived through the stream", event if msg is None else "")
    if msg is not None:
        ctx.check(event["connectionName"] == CONN, "metadata connectionName", event["connectionName"])
        ctx.check(event["messageType"] == "text", "metadata messageType", event["messageType"])
        ctx.check(bool(event["url"]) and "ws" in unicode(event["url"]), "metadata url", event["url"])
        received = event["receivedAt"]
        ctx.check(received is not None and abs(float(received) / 1000.0 - time.time()) < 60,
                  "metadata receivedAt (epoch ms, recent)", received)
    _login(ctx)


def es3_ping(ctx):
    if not _streamReady(ctx):
        return
    msgId = dasocketAT.runner.nextId()
    mark = _mark()
    system.dasocket.send(CONN, system.util.jsonEncode({"id": msgId, "type": "ping"}))
    msg, event = _waitEvent(ctx, mark, lambda m: m.get("type") == "pong" and m.get("id") == msgId, 5)
    ctx.check(msg is not None, "pong arrived through the stream", "" if msg is not None else "%s (run ES2 first to log in)" % event)


def es4_subscribe(ctx):
    if not _streamReady(ctx):
        return
    msgId = dasocketAT.runner.nextId()
    mark = _mark()
    system.dasocket.send(CONN, system.util.jsonEncode({"id": msgId, "type": "subscribe_events", "event_type": "state_changed"}))
    msg, event = _waitEvent(ctx, mark, lambda m: m.get("type") == "result" and m.get("id") == msgId, 5)
    if not ctx.check(msg is not None and msg.get("success") == True, "subscribe_events accepted",
                     msg if msg is not None else "%s (run ES2 first to log in)" % event):
        return
    ctx.log("Now toggle any light or switch in Home Assistant (waiting up to 60 s)")
    msg, event = _waitEvent(ctx, mark, lambda m: m.get("type") == "event", 60)
    entity = msg["event"]["data"].get("entity_id") if msg is not None else None
    ctx.check(msg is not None, "state_changed event arrived through the stream", entity or "none within 60 s")


def es5_scriptLimits(ctx):
    if not _streamReady(ctx):
        return
    ctx.check(list(system.dasocket.readMessages(CONN)) == [], "readMessages() is empty (messages go to the stream)")
    error = expectError(system.dasocket.open, CONN, ctx.cfg.get("haUrl") or "ws://example.invalid/", 2000)
    ctx.check(error is not None and "Event Streams" in error, "open() on the stream's name is refused", error)
    ctx.check(CONN in list(system.dasocket.getConnectionNames()), "the stream's connection is still there")


def es6_reconnect(ctx):
    if not _streamReady(ctx):
        return
    mark = _mark()
    system.dasocket.reconnect(CONN)
    seconds = ha.waitStatus(ctx, CONN, "OPEN", 10)
    ctx.check(seconds is not None, "OPEN again after reconnect()", "%s s" % seconds)
    msg, event = _waitEvent(ctx, mark, lambda m: m.get("type") == "auth_required", 10)
    ctx.check(msg is not None, "new auth_required came through the stream", event if msg is None else "")
    ctx.note("The stream has no sendOnOpen, so after any reconnect it must log in again; logging in now")
    _login(ctx)


def es7_diagnostics(ctx):
    diag = system.eventstream.getDiagnostics(_project(), STREAM)
    ctx.check(diag is not None, "system.eventstream.getDiagnostics() answers")
    ctx.note("diagnostics: %s" % unicode(diag)[:600])
    ctx.check(dasocketAT.runner._state().get("esCount", 0) > 0, "the Script handler has received events",
              dasocketAT.runner._state().get("esCount", 0))


def es8_stopStart(ctx):
    if not _streamReady(ctx):
        return
    ctx.log("READY. In the Designer, untick Enabled on Event Streams > %s and save. Then tick it again and save. "
            "Watching for up to 5 minutes." % STREAM)
    start = time.time()
    goneAt = None
    backAt = None
    while time.time() - start < 300:
        present = CONN in list(system.dasocket.getConnectionNames())
        if goneAt is None and not present:
            goneAt = time.time()
            ctx.note("%.1f s: '%s' removed (stream stopped)" % (goneAt - start, CONN))
        if goneAt is not None and present and system.dasocket.getStatus(CONN) == "OPEN":
            backAt = time.time()
            ctx.note("%.1f s: '%s' is back and OPEN (stream started)" % (backAt - start, CONN))
            break
        ctx.sleep(0.5)
    ctx.check(goneAt is not None, "stopping the stream closed its connection")
    ctx.check(backAt is not None, "starting the stream opened it again")


CASES = [
    dasocketAT.cases._case("ES1", "Stream and connection exist", es1_setup, "Set the URL and enable haStream first"),
    dasocketAT.cases._case("ES2", "Login + metadata through the stream", es2_login, "Needs the token"),
    dasocketAT.cases._case("ES3", "Ping / pong through the stream", es3_ping, "Run ES2 first"),
    dasocketAT.cases._case("ES4", "subscribe_events through the stream", es4_subscribe, "Toggle a light while it waits"),
    dasocketAT.cases._case("ES5", "Script limits on a stream's connection", es5_scriptLimits, "readMessages empty, open refused"),
    dasocketAT.cases._case("ES6", "reconnect() on the stream's connection", es6_reconnect, "Needs the token"),
    dasocketAT.cases._case("ES7", "Event Streams diagnostics", es7_diagnostics, "system.eventstream.getDiagnostics"),
    dasocketAT.cases._case("ES8", "Disable / enable the stream", es8_stopStart, "Press, then disable and enable in the Designer"),
]
