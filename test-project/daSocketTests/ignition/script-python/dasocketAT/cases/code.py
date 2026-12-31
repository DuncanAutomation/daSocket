"""
daSocket acceptance tests: the test cases. IDs match docs/acceptance-test-plan.md.

Each case is a function that takes a ctx (see dasocketAT.runner.Ctx) and calls ctx.check() for each
pass/fail point. Cases that need you to do something (restart Home Assistant, reboot the Pi, restart
the gateway) say so in the log and wait for it.
"""
import time

import jarray
from java.net import URI

ha = dasocketAT.ha
expectError = dasocketAT.runner.expectError


def _names():
    """Open connections, without the Event Monitor's: that one is always there while its stream is enabled."""
    return [name for name in system.dasocket.getConnectionNames() if name != dasocketAT.monitor.CONN]


def _timedOpen(name, url, timeoutMs=None):
    start = time.time()
    if timeoutMs is None:
        result = system.dasocket.open(name, url)
    else:
        result = system.dasocket.open(name, url, timeoutMs)
    return result, round(time.time() - start, 1)


def _waitText(ctx, name, test, timeoutSec):
    """Reads raw text messages until test(text) is true. Returns (matched text or None, all read)."""
    seen = []
    deadline = time.time() + timeoutSec
    while True:
        for text in system.dasocket.readMessages(name, 1000):
            seen.append(text)
            if test(text):
                return text, seen
        if time.time() >= deadline:
            return None, seen
        ctx.sleep(0.2)


def _haParts(ctx):
    uri = URI(ctx.cfg["haUrl"])
    return uri.getHost(), (uri.getPort() if uri.getPort() > 0 else 8123)


# ------------------------------------------------------------------ A. basics

def a1_hello(ctx):
    value = system.dasocket.hello()
    ctx.check(value == "Hello World", "hello() returns 'Hello World'", repr(value))


def a2_noConnections(ctx):
    names = _names()
    ctx.check(names == [], "no connections open", names)


# ------------------------------------------------------------------ B. echo server

def b1_echo(ctx):
    name = "echo"
    result = system.dasocket.open(name, ctx.cfg["echoUrl"], 10000)
    if not ctx.check(result == "OPEN", "open echo server", result):
        return
    try:
        system.dasocket.readMessages(name, 1000)
        marker = "daSocket test %d" % int(time.time() * 1000)
        system.dasocket.send(name, marker)
        found, seen = _waitText(ctx, name, lambda t: marker in t, 5)
        ctx.check(found is not None, "message echoed back", seen if found is None else "")
    finally:
        system.dasocket.close(name)
    ctx.check(name not in _names(), "close() removed the connection")


def b3_sendBinary(ctx):
    name = "echo"
    result = system.dasocket.open(name, ctx.cfg["echoUrl"], 10000)
    if not ctx.check(result == "OPEN", "open echo server", result):
        return
    try:
        system.dasocket.readMessages(name, 1000)
        error = expectError(system.dasocket.sendBinary, name, jarray.array([97, 98, 99], "b"))
        ctx.check(error is None, "sendBinary() raised no error", error or "")
        system.dasocket.send(name, "after-binary")
        found, seen = _waitText(ctx, name, lambda t: t == "after-binary", 5)
        ctx.check(found is not None, "text after the binary message arrives", seen)
        ctx.check("abc" not in seen, "the binary echo is not in readMessages() (by design)", seen)
        ctx.check(system.dasocket.getStatus(name) == "OPEN", "connection still OPEN")
    finally:
        system.dasocket.close(name)


# ------------------------------------------------------------------ C. Home Assistant login

def c1_login(ctx):
    if not ha.login(ctx):
        return
    ctx.check(system.dasocket.getStatus(ha.HA) == "OPEN", "getStatus is OPEN")
    ctx.check(system.dasocket.getLastError(ha.HA) is None, "getLastError is None",
              system.dasocket.getLastError(ha.HA))


def c2_ping(ctx):
    if not ha.ensureLogin(ctx):
        return
    start = time.time()
    ok = ha.ping(ctx)
    ctx.check(ok, "pong received", "%.2f s" % (time.time() - start))


def c3_subscribe(ctx):
    if not ha.ensureLogin(ctx):
        return
    if not ha.subscribe(ctx):
        return
    ctx.log("Now toggle any light or switch in Home Assistant (waiting up to 60 s)")
    msg, seen = ha.waitType(ctx, ha.HA, "event", 60)
    entity = msg["event"]["data"].get("entity_id") if msg is not None else None
    ctx.check(msg is not None, "state_changed event received", entity or "none within 60 s")


def c5_badToken(ctx):
    ctx.needHa()
    name = "haBad"
    system.dasocket.close(name)
    try:
        result = ha.openHa(ctx, name, token="not-a-real-token", timeoutMs=10000)
        ctx.check(result == "OPEN", "open() returns OPEN (the socket connects; login is checked later)", result)
        msg, seen = ha.waitType(ctx, name, "auth_invalid", 5)
        ctx.check(msg is not None, "auth_invalid received", msg.get("message") if msg is not None else seen)
        statuses = set()
        end = time.time() + 10
        while time.time() < end:
            statuses.add(system.dasocket.getStatus(name))
            ctx.sleep(0.1)
        ctx.check("RECONNECTING" in statuses, "HA closed it and daSocket is retrying", sorted(statuses))
        ctx.note("last error: %s" % system.dasocket.getLastError(name))
    finally:
        system.dasocket.close(name)
    ctx.check(name not in _names(), "closed straight away (avoids repeated failed logins in HA)")


# ------------------------------------------------------------------ D. unreachable, restarts, reconnect

def d1_badUrls(ctx):
    host, port = _haParts(ctx)
    cases = [
        ("http://%s:%d/api/websocket" % (host, port), ["ws:// or wss://"]),
        ("ws://", ["not a valid URL", "no host name"]),
        ("ws://%s:9999/api/websocket" % host, ["Could not connect"]),
        ("ws://%s:%d/api/wrong" % (host, port), ["HTTP 404"]),
        ("ws://nosuchhost.invalid/", ["Unknown host"]),
    ]
    for url, phrases in cases:
        result, seconds = _timedOpen("bad", url, 5000)
        ok = result.startswith("FAILED") and len([p for p in phrases if p in result]) > 0 and seconds <= 7
        ctx.check(ok, url, "%s (%.1f s)" % (result, seconds))
        ctx.check("bad" not in _names(), "  ...and the failed connection was removed")


def d2_haDown(ctx):
    ctx.needHa()
    ctx.log("This test expects Home Assistant to be OFF (Pi powered off or unplugged)")
    system.dasocket.close(ha.HA)
    result, seconds = _timedOpen(ha.HA, ctx.cfg["haUrl"], 5000)
    ctx.check(result.startswith("FAILED"), "open() returns FAILED", result)
    ctx.check(seconds <= 7, "returned within about 5 s", "%.1f s" % seconds)
    ctx.check(ha.HA not in _names(), "the failed connection was removed")


def _watchReconnect(ctx, minutes, action, trySend=False):
    if not ha.ensureLogin(ctx):
        return
    if not ha.subscribe(ctx):
        return
    ctx.log("READY. Now %s. Watching for up to %d minutes (press Stop to end early)." % (action, minutes))
    start = time.time()
    downAt = None
    upAt = None
    statuses = []
    while time.time() - start < minutes * 60:
        status = system.dasocket.getStatus(ha.HA)
        if not statuses or statuses[-1] != status:
            statuses.append(status)
            ctx.note("%.1f s: status %s, last error: %s" % (time.time() - start, status,
                                                           system.dasocket.getLastError(ha.HA)))
        if downAt is None and status != "OPEN":
            downAt = time.time()
            if trySend:
                sendStart = time.time()
                error = expectError(system.dasocket.send, ha.HA, '{"id": 1, "type": "ping"}')
                waited = time.time() - sendStart
                if system.dasocket.getStatus(ha.HA) != "OPEN":
                    ctx.check(error is not None and 8 <= waited <= 13,
                              "send() while down waits about 10 s, then raises", "%.1f s: %s" % (waited, error))
        if downAt is not None and status == "OPEN":
            upAt = time.time()
            break
        ctx.sleep(0.5)
    if not ctx.check(downAt is not None, "connection loss detected",
                     "after %.1f s" % (downAt - start) if downAt else "never went down"):
        return
    if not ctx.check(upAt is not None, "reconnected by itself",
                     "%.1f s after the loss" % (upAt - downAt) if upAt else "still %s" % statuses[-1]):
        return
    msg, seen = ha.waitType(ctx, ha.HA, "auth_ok", 10)
    ctx.check(msg is not None, "logged in again automatically (sendOnOpen)", ha._types(seen[-5:]))
    ctx.note("HA subscriptions do not survive a reconnect; subscribing again now")
    ha.subscribe(ctx)


def d3_haRestart(ctx):
    _watchReconnect(ctx, 5, "restart Home Assistant (Settings > System > Restart Home Assistant)")


def d4_piReboot(ctx):
    _watchReconnect(ctx, 10, "reboot the Pi (Settings > System > power icon > Reboot system)", trySend=True)


def d5_powerPull(ctx):
    _watchReconnect(ctx, 20, "pull the Pi's power or network cable, and plug it back in after a few minutes")


def d6_reconnect(ctx):
    if not ha.ensureLogin(ctx):
        return
    system.dasocket.readMessages(ha.HA, 1000)
    start = time.time()
    system.dasocket.reconnect(ha.HA)
    ctx.check(time.time() - start < 1, "reconnect() returns at once", "%.2f s" % (time.time() - start))
    seconds = ha.waitStatus(ctx, ha.HA, "OPEN", 10)
    ctx.check(seconds is not None, "OPEN again", "%s s" % seconds)
    msg, seen = ha.waitType(ctx, ha.HA, "auth_ok", 10)
    ctx.check(msg is not None, "new auth_ok after reconnect", ha._types(seen))
    error = expectError(system.dasocket.reconnect, "nosuch")
    ctx.check(error is not None and "No daSocket connection named" in error, "reconnect('nosuch') raises", error)


def d7_sendErrors(ctx):
    error = expectError(system.dasocket.send, "nosuch", "x")
    ctx.check(error is not None and "No daSocket connection named" in error, "send to unknown name raises", error)
    result = system.dasocket.open("echo", ctx.cfg["echoUrl"], 10000)
    ctx.check(result == "OPEN", "open echo", result)
    system.dasocket.close("echo")
    start = time.time()
    error = expectError(system.dasocket.send, "echo", "x")
    ctx.check(error is not None and "No daSocket connection named" in error and time.time() - start < 2,
              "send after close raises at once", error)
    ctx.note("send() while reconnecting is checked by D4")


# ------------------------------------------------------------------ E. open() timeouts

def _timeoutCase(ctx, timeoutMs, low, high, url=None, expect="FAILED"):
    url = url or ctx.cfg["deadUrl"]
    if not url:
        raise ValueError("Set the 'unused address' URL first")
    system.dasocket.close("to")
    result, seconds = _timedOpen("to", url, timeoutMs)
    ctx.check(result.startswith(expect), "returns %s" % expect, result)
    ctx.check(low <= seconds <= high, "took %s to %s s" % (low, high), "%.1f s" % seconds)
    if expect == "FAILED":
        ctx.check("to" not in _names(), "failed connection removed")
    system.dasocket.close("to")


def e1_default(ctx):
    _timeoutCase(ctx, None, 4, 7)


def e2_2s(ctx):
    _timeoutCase(ctx, 2000, 1.5, 4)


def e3_15s(ctx):
    _timeoutCase(ctx, 15000, 13, 17.5)


def e4_capped(ctx):
    _timeoutCase(ctx, 120000, 55, 65)


def e5_zero(ctx):
    _timeoutCase(ctx, 0, 0, 2)
    _timeoutCase(ctx, -5, 0, 2)


def e6_fast(ctx):
    ctx.needHa()
    _timeoutCase(ctx, 10000, 0, 2, url=ctx.cfg["haUrl"], expect="OPEN")


# ------------------------------------------------------------------ F. open() on a name already open

def f1_sameSettings(ctx):
    if not ha.ensureLogin(ctx):
        return
    system.dasocket.readMessages(ha.HA, 1000)
    msgId = dasocketAT.runner.nextId()
    system.dasocket.send(ha.HA, system.util.jsonEncode({"id": msgId, "type": "ping"}))
    ctx.sleep(1)
    start = time.time()
    result = ha.openHa(ctx)
    ctx.check(result == "OPEN" and time.time() - start < 0.5, "second open() returns OPEN at once",
              "%s in %.2f s" % (result, time.time() - start))
    msgs = [ha.decode(m) for m in system.dasocket.readMessages(ha.HA, 1000)]
    ctx.check(len([m for m in msgs if m.get("type") == "pong" and m.get("id") == msgId]) == 1,
              "unread pong kept", ha._types(msgs))
    ctx.check(len([m for m in msgs if m.get("type") == "auth_required"]) == 0, "no new login (same connection)")


def f2_newSettings(ctx):
    if not ha.ensureLogin(ctx):
        return
    system.dasocket.readMessages(ha.HA, 1000)
    msgId = dasocketAT.runner.nextId()
    system.dasocket.send(ha.HA, system.util.jsonEncode({"id": msgId, "type": "ping"}))
    ctx.sleep(1)
    result = system.dasocket.open(ha.HA, ctx.cfg["haUrl"], "", ha.authMessage(ctx.cfg["token"]) + " ", 10000)
    ctx.check(result == "OPEN", "open() with a different sendOnOpen returns OPEN", result)
    msg, seen = ha.waitType(ctx, ha.HA, "auth_ok", 10)
    ctx.check(msg is not None, "a fresh login happened (new connection)", ha._types(seen))
    ctx.check(len([m for m in seen if m.get("type") == "pong" and m.get("id") == msgId]) == 0, "old unread pong gone")
    ctx.check(_names().count(ha.HA) == 1, "only one 'ha' connection")
    system.dasocket.close(ha.HA)


def f4_closeTwice(ctx):
    if not ha.ensureLogin(ctx):
        return
    errors = [expectError(system.dasocket.close, ha.HA), expectError(system.dasocket.close, ha.HA),
              expectError(system.dasocket.close, "nosuch")]
    ctx.check(errors == [None, None, None], "close twice and close('nosuch') raise nothing", errors)
    error = expectError(system.dasocket.getStatus, ha.HA)
    ctx.check(error is not None and "No daSocket connection named" in error, "getStatus after close raises", error)


# ------------------------------------------------------------------ G. errors are readable

def g2_errors(ctx):
    error = expectError(system.dasocket.getStatus, "nosuch")
    ctx.check(error is not None and "No daSocket connection named 'nosuch'" in error, "getStatus('nosuch')", error)
    error = expectError(system.dasocket.open, "", "ws://example.invalid/")
    ctx.check(error is not None and "connectionName can't be empty" in error, "open('') ", error)
    error = expectError(system.dasocket.readMessages, "nosuch")
    ctx.check(error is not None and "No daSocket connection named" in error, "readMessages('nosuch')", error)


# ------------------------------------------------------------------ H. 1000-message inbox

QUEUE = "haQueue"


def h1_inboxLimit(ctx):
    ctx.needHa()
    if not ha.login(ctx, QUEUE):
        return
    system.dasocket.readMessages(QUEUE, 1000)
    first = dasocketAT.runner.nextId() + 1
    for i in range(1100):
        system.dasocket.send(QUEUE, '{"id": %d, "type": "ping"}' % dasocketAT.runner.nextId())
        if i % 100 == 99 and ctx.stopRequested():
            raise dasocketAT.runner.Stopped()
    ctx.log("Sent 1100 pings, waiting 5 s for the pongs")
    ctx.sleep(5)
    msgs = [ha.decode(m) for m in system.dasocket.readMessages(QUEUE, 2000)]
    ctx.check(len(msgs) == 1000, "exactly 1000 kept", len(msgs))
    if msgs:
        ctx.check(msgs[0].get("id") == first + 100, "oldest 100 dropped (first is ping #101)",
                  "first id %s, expected %s" % (msgs[0].get("id"), first + 100))
        ctx.check(msgs[-1].get("id") == first + 1099, "newest kept (last is ping #1100)", msgs[-1].get("id"))
    ctx.check(list(system.dasocket.readMessages(QUEUE)) == [], "next read is empty")
    system.dasocket.close(QUEUE)


def h2_maxArgument(ctx):
    ctx.needHa()
    if not ha.login(ctx, QUEUE):
        return
    system.dasocket.readMessages(QUEUE, 1000)
    for i in range(300):
        system.dasocket.send(QUEUE, '{"id": %d, "type": "ping"}' % dasocketAT.runner.nextId())
    ctx.sleep(3)
    counts = [len(system.dasocket.readMessages(QUEUE)), len(system.dasocket.readMessages(QUEUE, 50)),
              len(system.dasocket.readMessages(QUEUE, 0)), len(system.dasocket.readMessages(QUEUE, 1000))]
    ctx.check(counts == [100, 50, 0, 150], "reads of default, 50, 0, rest return 100, 50, 0, 150", counts)
    system.dasocket.close(QUEUE)


# ------------------------------------------------------------------ I. gateway restart (Home Assistant only)

def i1_beforeRestart(ctx):
    """Step 1 of 3. The module stays installed and running; nothing needs to be stopped first."""
    if not ha.login(ctx):
        return
    scheduler, io = dasocketAT.runner.daSocketThreads()
    ctx.note("before the restart: connections %s, threads scheduler %d, io %d" % (_names(), scheduler, io))
    ctx.log("READY. Step 2: restart the gateway now (do not stop or disable the module first). "
            "When the page reconnects, press 'I2 Step 3: after restart'.")


def i2_afterRestart(ctx):
    """Step 3 of 3: the restart closed every connection and the module came back cleanly."""
    ctx.check(system.dasocket.hello() == "Hello World", "module is running again (hello)")
    ctx.check(_names() == [], "the restart closed every connection", _names())
    if not ha.login(ctx):
        return
    # The module's threads start with its first connection, so count them now.
    scheduler, io = dasocketAT.runner.daSocketThreads()
    ctx.check(scheduler == 1, "exactly one dasocket-scheduler thread (more means old threads leaked)", scheduler)
    ctx.note("dasocket-io threads: %d" % io)
    system.dasocket.close(ha.HA)


# ------------------------------------------------------------------ the list the view shows

def _case(caseId, title, fn, how):
    return {"id": caseId, "title": title, "fn": fn, "how": how}


CASES = [
    _case("A1", "hello()", a1_hello, "Module loaded"),
    _case("A2", "No connections at start", a2_noConnections, "Press Close all first, or run on a fresh gateway"),
    _case("B1", "Echo: open, send, echo, close", b1_echo, "Uses the echo URL"),
    _case("B3", "sendBinary", b3_sendBinary, "Uses the echo URL"),
    _case("C1", "HA connect and login", c1_login, "Needs HA URL + token"),
    _case("C2", "HA ping / pong", c2_ping, "Needs HA URL + token"),
    _case("C3", "HA subscribe_events", c3_subscribe, "Toggle a light in HA while it waits"),
    _case("C5", "HA bad token", c5_badToken, "Uses a fake token, closes at once"),
    _case("D1", "Bad URLs give readable errors", d1_badUrls, "Needs HA URL (for the host)"),
    _case("D2", "HA unreachable on open", d2_haDown, "Power the Pi off first"),
    _case("D3", "HA restart: reconnects by itself", d3_haRestart, "Press, then restart HA"),
    _case("D4", "Pi reboot: reconnects by itself", d4_piReboot, "Press, then reboot the Pi"),
    _case("D5", "Pi power pulled: detect + recover", d5_powerPull, "Press, then pull power; observation"),
    _case("D6", "reconnect()", d6_reconnect, "Needs HA URL + token"),
    _case("D7", "send() errors", d7_sendErrors, "Uses the echo URL"),
    _case("E1", "open() default timeout (5 s)", e1_default, "Needs the unused address"),
    _case("E2", "open() timeout 2000", e2_2s, "Needs the unused address"),
    _case("E3", "open() timeout 15000", e3_15s, "Needs the unused address"),
    _case("E4", "open() timeout 120000 capped at 60 s", e4_capped, "Needs the unused address; takes 60 s"),
    _case("E5", "open() timeout 0 and -5", e5_zero, "Needs the unused address"),
    _case("E6", "open() returns early when it connects", e6_fast, "Needs HA URL + token"),
    _case("F1", "open() same settings keeps connection", f1_sameSettings, "Needs HA URL + token"),
    _case("F2", "open() new settings replaces it", f2_newSettings, "Needs HA URL + token"),
    _case("F4", "close() twice / unknown name", f4_closeTwice, "Needs HA URL + token"),
    _case("G2", "Errors are readable", g2_errors, "No setup needed"),
    _case("H1", "Inbox keeps the newest 1000", h1_inboxLimit, "Needs HA URL + token"),
    _case("H2", "readMessages max argument", h2_maxArgument, "Needs HA URL + token"),
    _case("I1", "Step 1: before restart", i1_beforeRestart, "Press, then restart the gateway (module stays running)"),
    _case("I2", "Step 3: after restart", i2_afterRestart, "Press after the gateway restart"),
]

def allCases(group=None):
    """group "at" = the acceptance tests above, "es" = the Event Streams tests (dasocketAT.es), None = both."""
    if group == "at":
        return CASES
    if group == "es":
        return dasocketAT.es.CASES
    return CASES + dasocketAT.es.CASES


def get(caseId):
    for case in allCases():
        if case["id"] == caseId:
            return case
    return None
