"""
Home Assistant dashboard: the live link to Home Assistant, over daSocket.

How it works:
  - The Gateway timer script "haDashTick" calls tick() four times a second.
  - tick() opens one daSocket connection, reads the messages that arrived, and keeps the newest state of
    every entity in Gateway memory. The screen only reads that memory (see haDash.cards).
  - daSocket sends the login message again after every reconnect. Home Assistant answers "auth_ok", and
    that answer is what makes us subscribe again, so a Home Assistant restart needs no special handling.
"""
import time

from java.util.concurrent.locks import ReentrantLock

LOG = system.util.getLogger("haDash")
RETRY_SEC = 10


def _shared():
    """The link's memory. It is kept in Gateway globals so it survives a project save."""
    return system.util.getGlobals().setdefault("haDash", {
        "status": "starting",   # starting, no_module, no_token, connecting, online, reconnecting, bad_token
        "error": None,
        "token": None,          # a token typed on the screen; Gateway memory only
        "rejected": None,       # the last token Home Assistant refused, so we do not keep trying it
        "nextTry": 0,
        "nextId": 0,
        "lock": ReentrantLock(),
        "pending": {},          # command id: what it was for
        "historyDue": None,     # when to ask for history again after a failure
        "states": {},           # entity id: {"state", "attributes", "changed"}
        "precision": {},        # entity id: number of decimals Home Assistant shows
        "history": {},          # entity id: [[seconds, value or None], ...] oldest first
    })


# ---------- called by the timer script ----------

def tick():
    g = _shared()
    if not hasattr(system, "dasocket"):
        g["status"] = "no_module"
        return
    name = haDash.config.CONNECTION
    if name not in system.dasocket.getConnectionNames():
        _open(g, name)
        return
    if g["status"] not in ("online", "reconnecting", "connecting"):
        # A connection from before the link's memory was cleared. Its login answer is gone, so start over.
        system.dasocket.close(name)
        return
    # Status first, then messages: a login answer that arrives in between is then still seen as newer.
    if system.dasocket.getStatus(name) != "OPEN":
        g["status"] = "reconnecting"
        g["error"] = system.dasocket.getLastError(name)
    for raw in system.dasocket.readMessages(name, 1000):
        try:
            _handle(g, system.util.jsonDecode(raw))
        except Exception, e:
            LOG.warn("Could not handle a Home Assistant message: %s" % e)
    if g["status"] == "online" and g["historyDue"] and time.time() >= g["historyDue"]:
        _askHistory(g)


def _open(g, name):
    if time.time() < g["nextTry"]:
        return
    g["nextTry"] = time.time() + RETRY_SEC
    token = readToken(g)
    if not token:
        g["status"] = "no_token"
        return
    if token == g["rejected"]:
        g["status"] = "bad_token"
        return
    if g["status"] not in ("reconnecting", "connecting"):
        g["status"] = "connecting"
    login = system.util.jsonEncode({"type": "auth", "access_token": token})
    result = system.dasocket.open(name, haDash.config.URL, "", login, 5000)
    g["error"] = None if result == "OPEN" else result
    if result != "OPEN":
        LOG.warn("Could not reach Home Assistant at %s: %s" % (haDash.config.URL, result))


def readToken(g):
    """The token typed on the screen, or else the Gateway secret named in haDash.config."""
    if g["token"]:
        return g["token"]
    try:
        with system.secrets.readSecretValue(haDash.config.SECRET_PROVIDER, haDash.config.SECRET_NAME) as secret:
            return secret.getSecretAsString().strip()
    except:  # no such provider or secret (a Java exception): the screen asks for the token
        return None


def _handle(g, msg):
    kind = msg.get("type")
    if kind == "auth_ok":
        _onLogin(g)
    elif kind == "auth_invalid":
        LOG.warn("Home Assistant refused the access token.")
        g["rejected"] = readToken(g)
        g["token"] = None
        g["status"] = "bad_token"
        system.dasocket.close(haDash.config.CONNECTION)
    elif kind == "event":
        _onEntities(g, msg["event"])
    elif kind == "result":
        purpose = g["pending"].pop(msg["id"], None)
        if msg.get("success"):
            _onResult(g, purpose, msg.get("result"))
        else:
            _onFailure(g, purpose, (msg.get("error") or {}).get("message"))


def _onLogin(g):
    LOG.info("Logged in to Home Assistant.")
    g["pending"].clear()
    g["error"] = None
    g["status"] = "online"
    _send(g, None, {"type": "subscribe_entities", "entity_ids": haDash.config.ENTITIES})
    _send(g, "precision", {"type": "config/entity_registry/list_for_display"})
    _askHistory(g)


def _askHistory(g):
    g["historyDue"] = None
    start = system.date.addHours(system.date.now(), -haDash.config.HISTORY_HOURS)
    _send(g, "history", {
        "type": "history/history_during_period",
        "start_time": start.toInstant().toString(),
        "entity_ids": haDash.config.TREND_ENTITIES,
        "minimal_response": True,
        "no_attributes": True,
        "significant_changes_only": False,
    })


def _onResult(g, purpose, result):
    if purpose == "precision":
        g["precision"] = dict([(e["ei"], e["dp"]) for e in result["entities"] if e.get("dp") is not None])
    elif purpose == "history":
        for entity in haDash.config.TREND_ENTITIES:
            points = [[p["lu"], _number(p["s"])] for p in result.get(entity) or []]
            newest = points[-1][0] if points else 0
            # Keep live points that arrived while Home Assistant was collecting the history.
            points += [p for p in g["history"].get(entity, []) if p[0] > newest]
            g["history"][entity] = points


def _onFailure(g, purpose, message):
    LOG.warn("Home Assistant refused a command (%s): %s" % (purpose, message))
    if purpose == "history":  # normal for a few seconds while Home Assistant is still starting
        g["historyDue"] = time.time() + RETRY_SEC
    elif purpose == "lamp":
        g["error"] = "Home Assistant refused the lamp command: %s" % message


# Home Assistant shortens the names in entity updates:
#   a = added, c = changed, r = removed; s = state, a = attributes, lc = last changed, lu = last updated.
def _onEntities(g, event):
    states = g["states"]
    for entity, new in (event.get("a") or {}).items():
        states[entity] = {"state": new["s"], "attributes": dict(new.get("a") or {}),
                          "changed": new.get("lu", new["lc"])}
        _addPoint(g, entity)
    for entity, change in (event.get("c") or {}).items():
        old = states.get(entity)
        if old is None:
            continue
        plus = change.get("+") or {}
        attributes = dict(old["attributes"])
        attributes.update(plus.get("a") or {})
        for gone in (change.get("-") or {}).get("a") or []:
            attributes.pop(gone, None)
        # One new dictionary, stored in one step, so the screen never sees half an update.
        states[entity] = {"state": plus.get("s", old["state"]), "attributes": attributes,
                          "changed": plus.get("lu", plus.get("lc", old["changed"]))}
        _addPoint(g, entity)
    for entity in event.get("r") or []:
        states.pop(entity, None)


def _addPoint(g, entity):
    if entity not in haDash.config.TREND_ENTITIES:
        return
    state = g["states"][entity]
    points = g["history"].get(entity, [])
    if points and points[-1][0] >= state["changed"]:
        return
    # Drop points older than the graph, but keep one: it is the value the graph starts with.
    oldest = time.time() - haDash.config.HISTORY_HOURS * 3600
    first = 0
    while first + 1 < len(points) and points[first + 1][0] <= oldest:
        first += 1
    g["history"][entity] = points[first:] + [[state["changed"], _number(state["state"])]]


def _number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None  # "unavailable" or "unknown"


def _send(g, purpose, command):
    """Home Assistant wants ids that only go up, so numbering and sending happen under one lock."""
    g["lock"].lock()
    try:
        g["nextId"] += 1
        g["pending"][g["nextId"]] = purpose
        system.dasocket.send(haDash.config.CONNECTION,
                             system.util.jsonEncode(dict(command, id=g["nextId"])))
    finally:
        g["lock"].unlock()


# ---------- called by the screen ----------

def useToken(token):
    """Uses a token typed on the screen until the Gateway restarts."""
    g = _shared()
    g["token"] = (token or "").strip() or None
    g["rejected"] = None
    g["nextTry"] = 0
    g["status"] = "starting"  # tick() closes the old connection, if there is one, and logs in again


def setLamp(on, brightness=None):
    """Turns the lamp on or off. brightness is 1 to 100 percent."""
    g = _shared()
    if g["status"] != "online":
        return
    command = {"type": "call_service", "domain": "light", "service": "turn_on" if on else "turn_off",
               "target": {"entity_id": haDash.config.LAMP}}
    if on and brightness is not None:
        command["service_data"] = {"brightness_pct": max(1, min(100, int(round(brightness))))}
    g["error"] = None
    _send(g, "lamp", command)


def toggleLamp():
    lamp = _shared()["states"].get(haDash.config.LAMP)
    if lamp is not None:
        setLamp(lamp["state"] != "on")


def banner():
    """The message at the bottom of the screen: "" when all is well."""
    g = _shared()
    status, error = g["status"], g["error"]
    if status == "online":
        return error or ""
    return {
        "no_module": "The daSocket module is not installed on this Gateway.",
        "no_token": "No Home Assistant access token yet. Press the key button at the top right.",
        "bad_token": "Home Assistant refused the access token. Press the key button to enter another one.",
        "reconnecting": "Connection lost. Reconnecting...",
    }.get(status, "Connecting to Home Assistant...") + (" (%s)" % error if error else "")
