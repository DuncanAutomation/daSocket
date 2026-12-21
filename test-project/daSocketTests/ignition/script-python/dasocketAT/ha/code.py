"""
daSocket acceptance tests: Home Assistant helpers.

Home Assistant's WebSocket API starts every connection with a login:
  1. HA sends {"type": "auth_required"}
  2. we send  {"type": "auth", "access_token": "<token>"}   (daSocket sends it as sendOnOpen)
  3. HA sends {"type": "auth_ok"}, or {"type": "auth_invalid"} and closes the connection.
After that, every command has an "id" that must go up each time on that connection.
"""
import time

HA = "ha"


def authMessage(token):
    return system.util.jsonEncode({"type": "auth", "access_token": token})


def openHa(ctx, name=HA, token=None, timeoutMs=10000):
    """Opens the connection with the login message as sendOnOpen, so it logs in again after every reconnect."""
    return system.dasocket.open(name, ctx.cfg["haUrl"], "", authMessage(token or ctx.cfg["token"]), timeoutMs)


def decode(raw):
    try:
        return system.util.jsonDecode(raw)
    except:
        return {"type": "(not JSON)", "raw": raw}


def waitFor(ctx, name, test, timeoutSec):
    """Reads messages until test(msg) is true. Returns (the message or None, every message read)."""
    seen = []
    deadline = time.time() + timeoutSec
    while True:
        for raw in system.dasocket.readMessages(name, 1000):
            msg = decode(raw)
            seen.append(msg)
            if test(msg):
                return msg, seen
        if time.time() >= deadline:
            return None, seen
        ctx.sleep(0.2)


def waitType(ctx, name, msgType, timeoutSec, msgId=None):
    return waitFor(ctx, name, lambda m: m.get("type") == msgType and (msgId is None or m.get("id") == msgId),
                   timeoutSec)


def waitStatus(ctx, name, status, timeoutSec):
    """Polls getStatus until it equals status. Returns the seconds it took, or None."""
    start = time.time()
    while time.time() - start < timeoutSec:
        if system.dasocket.getStatus(name) == status:
            return round(time.time() - start, 1)
        ctx.sleep(0.25)
    return None


def login(ctx, name=HA):
    """Opens a fresh connection and waits for auth_ok. Returns True if logged in."""
    ctx.needHa()
    system.dasocket.close(name)
    result = openHa(ctx, name)
    if not ctx.check(result == "OPEN", "open %s" % name, result):
        return False
    msg, seen = waitType(ctx, name, "auth_ok", 10)
    return ctx.check(msg is not None, "auth_ok received", _types(seen))


def ensureLogin(ctx, name=HA):
    """Reuses an open, logged-in connection (opened with the normal settings), or logs in."""
    ctx.needHa()
    if name in system.dasocket.getConnectionNames() and system.dasocket.getStatus(name) == "OPEN":
        if openHa(ctx, name) == "OPEN":  # same settings: keeps it; different: replaces it
            return True
    return login(ctx, name)


def ping(ctx, name=HA, timeoutSec=5):
    msgId = dasocketAT.runner.nextId()
    system.dasocket.send(name, system.util.jsonEncode({"id": msgId, "type": "ping"}))
    msg, seen = waitType(ctx, name, "pong", timeoutSec, msgId)
    return msg is not None


def subscribe(ctx, name=HA, eventType="state_changed"):
    msgId = dasocketAT.runner.nextId()
    system.dasocket.send(name, system.util.jsonEncode({"id": msgId, "type": "subscribe_events", "event_type": eventType}))
    msg, seen = waitType(ctx, name, "result", 5, msgId)
    return ctx.check(msg is not None and msg.get("success") == True, "subscribe_events accepted",
                     msg if msg is not None else _types(seen))


def _types(messages):
    return ", ".join([unicode(m.get("type")) for m in messages]) or "nothing received"
