"""
Event Monitor: keeps one tag up to date for every Home Assistant item of the haDashboard project.

The work is done by the Event Stream haMonitor. Its stages, in order:
  1. Source     daSocket's WebSocket source, connection name esMonitor.
  2. Filter     wanted() below. Lets item updates through. It also answers Home Assistant's login messages.
  3. Transform  toTagEvent() below. Turns an update into {"tagPath", "value", "quality", "timestamp", ...}.
  4. Handlers   a Tag handler writes that to the tag; a Script handler calls record() for the log on the page.

Home Assistant asks for a login on every new connection, and the stream sees that question. So after a
reconnect or a Home Assistant restart the stream logs in and subscribes again without any help.

Every item in ITEMS gets its own subscription, so one message is always about one item and one tag.
The subscription id is the item's place in ITEMS, counted from 1.

No token is saved in the project. See _readToken for where it comes from.
"""
import time

from java.time import OffsetDateTime

STREAM = "haMonitor"
CONN = "esMonitor"

# The tags are created here, in this tag provider, the first time the stream logs in.
TAG_PROVIDER = "default"
TAG_FOLDER = "daSocket/EventMonitor"

# The Gateway secret that holds the access token. It is the same one haDashboard uses.
SECRET_PROVIDER = "HomeAssistant"
SECRET_NAME = "token"

# One line per item: tag name, label on the page, Home Assistant entity, kind, unit.
# kind: "number", "time", "onoff", or "brightness" (the lamp's brightness, 0 to 100 percent).
# After changing this list, press Reconnect on the Event Monitor tab.
ITEMS = [
    {"tag": "PM25", "label": "PM2.5", "entity": "sensor.pm2_sensor_pm25", "kind": "number", "unit": u"\u00b5g/m\u00b3"},
    {"tag": "NextSunset", "label": "Next sunset", "entity": "sensor.sun_next_setting", "kind": "time", "unit": ""},
    {"tag": "SunElevation", "label": "Sun elevation", "entity": "sensor.sun_solar_elevation", "kind": "number", "unit": u"\u00b0"},
    {"tag": "SensorTemperature", "label": "Sensor temperature", "entity": "sensor.0xa4c138df52626d03_temperature", "kind": "number", "unit": u"\u00b0C"},
    {"tag": "SensorHumidity", "label": "Sensor humidity", "entity": "sensor.0xa4c138df52626d03_humidity", "kind": "number", "unit": "%"},
    {"tag": "BalconyTemperature", "label": "Balcony temperature", "entity": "sensor.balcony_temp_sensor_temperature_2", "kind": "number", "unit": u"\u00b0C"},
    {"tag": "BalconyHumidity", "label": "Balcony humidity", "entity": "sensor.balcony_temp_sensor_humidity_2", "kind": "number", "unit": "%"},
    {"tag": "TableLamp", "label": "Table lamp", "entity": "light.table_lamp", "kind": "onoff", "unit": ""},
    {"tag": "TableLampBrightness", "label": "Table lamp brightness", "entity": "light.table_lamp", "kind": "brightness", "unit": "%"},
]

DATA_TYPES = {"number": "Float8", "time": "DateTime", "onoff": "Boolean", "brightness": "Int4"}
LOG_LIMIT = 400
LOGGER = system.util.getLogger("dasocketAT.monitor")


def _state():
    """The monitor's memory: Gateway globals, so it survives a project save but not a Gateway restart."""
    return system.util.getGlobals().setdefault("dasocketATMonitor", {
        "token": "",         # a token entered on the page
        "rejected": None,    # the last token Home Assistant refused, so it is not sent again and again
        "login": "waiting",  # waiting, no_token, bad_token, ok
        "tagError": None,
        "last": {},          # tag: the last value, as shown in the log
        "log": [],
    })


def tagPath(item):
    return "[%s]%s/%s" % (TAG_PROVIDER, TAG_FOLDER, item["tag"])


def _log(line):
    log = _state()["log"]
    log.append("%s  %s" % (time.strftime("%H:%M:%S"), line))
    del log[:-LOG_LIMIT]


# ------------------------------------------------------------------ called by the stream's Filter

def wanted(event, state):
    """True for a message that holds a new value for an item. Login messages are answered here."""
    msg = system.util.jsonDecode(event.data)
    kind = msg.get("type")
    if kind == "event":
        return _change(msg) is not None
    if not state.get("test"):  # "test" is set when the stream is tried out in the Designer
        if kind == "auth_required":
            _login()
        elif kind == "auth_invalid":
            _refused(msg.get("message"))
        elif kind == "auth_ok":
            _loggedIn()
        elif kind == "result" and not msg.get("success"):
            _log("Home Assistant refused command %s: %s" % (msg.get("id"), (msg.get("error") or {}).get("message")))
    return False


def _readToken():
    """The token entered on the page, or else the Gateway secret."""
    entered = _state()["token"]
    if entered:
        return entered
    try:
        with system.secrets.readSecretValue(SECRET_PROVIDER, SECRET_NAME) as secret:
            return secret.getSecretAsString().strip()
    except:  # no such provider or secret (a Java exception)
        return None


def _login():
    st = _state()
    token = _readToken()
    if not token:
        login = "bad_token" if st["rejected"] else "no_token"
        if login == "no_token" and st["login"] != "no_token":
            _log("Connected, but there is no access token yet")
        st["login"] = login
    elif token == st["rejected"]:
        st["login"] = "bad_token"
    else:
        st["login"] = "waiting"
        _log("Connected, logging in")
        system.dasocket.send(CONN, dasocketAT.ha.authMessage(token))


def _refused(message):
    st = _state()
    st["rejected"] = _readToken()
    st["token"] = ""  # so that the Gateway secret, if there is one, is used next time
    st["login"] = "bad_token"
    _log("Home Assistant refused the access token: %s" % message)


def _loggedIn():
    st = _state()
    _createTags()
    for index, item in enumerate(ITEMS):
        system.dasocket.send(CONN, system.util.jsonEncode(
            {"id": index + 1, "type": "subscribe_entities", "entity_ids": [item["entity"]]}))
    st["login"] = "ok"
    _log("Logged in and subscribed to %d items" % len(ITEMS))


def _createTags():
    """Adds the tags that do not exist yet. Existing tags are left as they are."""
    st = _state()
    st["tagError"] = None
    missing = [item for item in ITEMS if not system.tag.exists(tagPath(item))]
    if not missing:
        return
    tags = [{"name": item["tag"], "tagType": "AtomicTag", "valueSource": "memory",
             "dataType": DATA_TYPES[item["kind"]], "engUnit": item["unit"],
             "documentation": "Home Assistant %s" % item["entity"]} for item in missing]
    folder, name = TAG_FOLDER.rsplit("/", 1)
    results = system.tag.configure("[%s]%s" % (TAG_PROVIDER, folder),
                                   [{"name": name, "tagType": "Folder", "tags": tags}], "m")
    bad = [unicode(quality) for quality in results if not quality.isGood()]
    if bad:
        st["tagError"] = bad[0]
        _log("Could not create the tags: %s" % bad[0])
    else:
        _log("Created %d tags in [%s]%s" % (len(missing), TAG_PROVIDER, TAG_FOLDER))


# ------------------------------------------------------------------ called by the stream's Transform

# Home Assistant shortens the names in entity updates:
#   a = added (the full state), c = changed, r = removed; in a change, "+" holds the new parts.
#   s = state, a = attributes, lc = last changed, lu = last updated (seconds).
def _change(msg):
    """Returns (item, value as Home Assistant sent it, time in ms), or None if the item's value is not in it."""
    index = msg.get("id", 0) - 1
    if not 0 <= index < len(ITEMS):
        return None
    item = ITEMS[index]
    entity = item["entity"]
    event = msg["event"]
    if entity in (event.get("r") or []):
        return item, "removed", _now()
    full = (event.get("a") or {}).get(entity)
    new = full or ((event.get("c") or {}).get(entity) or {}).get("+")
    if not new:
        return None
    attributes = new.get("a") or {}
    if item["kind"] != "brightness":
        value = new.get("s")
    elif new.get("s") in ("unavailable", "unknown"):
        value = new["s"]
    elif "brightness" in attributes:
        value = attributes["brightness"] or 0
    elif full or new.get("s") == "off":
        value = 0
    else:
        value = None
    if value is None:
        return None
    seconds = new.get("lu") or new.get("lc")
    return item, value, long(seconds * 1000) if seconds else _now()


def _now():
    return system.date.toMillis(system.date.now())


def toTagEvent(event):
    """What the Tag handler needs, plus the label for the log."""
    item, raw, timestamp = _change(system.util.jsonDecode(event.data))
    try:
        value, quality = _convert(item["kind"], raw), "Good"
    except Exception:  # "unavailable", "unknown", "removed"
        value, quality = None, "Bad_NotConnected"
    return {"tagPath": tagPath(item), "value": value, "quality": quality, "timestamp": timestamp,
            "tag": item["tag"], "label": item["label"], "unit": item["unit"], "kind": item["kind"], "raw": raw}


def _convert(kind, raw):
    if kind == "number":
        return float(raw)
    if kind == "time":
        return OffsetDateTime.parse(raw).toInstant().toEpochMilli()
    if kind == "onoff":
        return {"on": True, "off": False}[raw]
    return int(round(int(raw) * 100.0 / 255))


# ------------------------------------------------------------------ called by the stream's Script handler

def record(events):
    """One log line per tag update."""
    last = _state()["last"]
    for event in events:
        data = event.data
        text = _text(data)
        before = last.get(data["tag"])
        last[data["tag"]] = text
        _log("%s: %s" % (data["label"], text if before in (None, text) else "%s -> %s" % (before, text)))


def _text(data):
    if data["quality"] != "Good":
        return unicode(data["raw"])
    if data["kind"] == "onoff":
        return "On" if data["value"] else "Off"
    if data["kind"] == "time":
        return system.date.format(system.date.fromMillis(long(data["value"])), "yyyy-MM-dd HH:mm:ss")
    return ("%s %s" % (data["value"], data["unit"])).strip()


# ------------------------------------------------------------------ for the page

def useToken(viewConfig):
    """The Log in button: keeps the token in Gateway memory and connects again."""
    cfg = dasocketAT.runner.readConfig(viewConfig)
    if cfg.get("tokenError"):
        _log(cfg["tokenError"])
        return
    if cfg["token"]:
        _state()["token"] = cfg["token"]
    reconnect()


def reconnect():
    _state()["rejected"] = None
    if CONN not in list(system.dasocket.getConnectionNames()):
        _log("The Event Stream %s is not running. In the Designer, set its URL and tick Enabled." % STREAM)
        return
    _log("Reconnecting")
    system.dasocket.reconnect(CONN)


def clearLog():
    del _state()["log"][:]


def tagRows():
    """One row per item, for the Flex Repeater on the page."""
    return [{"label": item["label"], "tagPath": tagPath(item), "kind": item["kind"], "unit": item["unit"]}
            for item in ITEMS]


def _status():
    """(color, text) for the status line."""
    st = _state()
    grey, yellow, red, green = "#EEEEEE", "#FFF59D", "#FFCDD2", "#C8E6C9"
    if not hasattr(system, "dasocket"):
        return red, "The daSocket module is not installed on this Gateway."
    if CONN not in list(system.dasocket.getConnectionNames()):
        return grey, ("The Event Stream %s is not running. In the Designer, open Event Streams > %s, set the URL, "
                      "tick Enabled and save." % (STREAM, STREAM))
    if system.dasocket.getStatus(CONN) != "OPEN":
        error = system.dasocket.getLastError(CONN)
        return red, "Not connected to Home Assistant. The tags hold the last values received.%s" % (
            " (%s)" % error if error else "")
    if st["login"] == "no_token":
        return yellow, "Connected, but not logged in. Enter the token and press Log in."
    if st["login"] == "bad_token":
        return red, "Home Assistant refused the access token. Enter another one and press Log in."
    if st["tagError"]:
        return red, "Could not create the tags: %s" % st["tagError"]
    if st["login"] == "ok":
        return green, "Connected. Tags update when Home Assistant sends a change."
    return yellow, "Logging in..."


def statusText():
    return _status()[1]


def statusStyle():
    return {"backgroundColor": _status()[0], "padding": "6px", "fontWeight": "bold", "borderRadius": "4px"}


def logText():
    """The newest 150 log lines, newest first, like the logs on the other tabs."""
    lines = _state()["log"][-150:]
    lines.reverse()
    return "```\n%s\n```" % "\n".join(lines) if lines else "_No log yet._"
