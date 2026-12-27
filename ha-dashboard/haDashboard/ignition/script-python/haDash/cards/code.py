"""
Home Assistant dashboard: turns the live states (haDash.link) into what each card shows.

The views call these functions a few times a second with runScript(). Colors, rounding and the graph
drawing follow Home Assistant's own dark theme and frontend code, so the cards look the same.
"""
import colorsys
import math
import time

from java.text import DecimalFormat, DecimalFormatSymbols, SimpleDateFormat
from java.util import Date, Locale, TimeZone

ACTIVE = "#44739e"
LIGHT_ON = "#ffc107"
OFF = "#9e9e9e"
# Gauge colors by the names used in the dashboard file.
GAUGE_COLORS = {"green": "#43a047", "yellow": "#ffa600", "red": "#db4437", "normal": "#039be5"}

# Icon shapes from Material Design Icons (pictogrammers.com, Apache 2.0), the set Home Assistant uses.
ICONS = {
    "molecule": "M7.27,10L9,7H14.42L15.58,5L15.5,4.5A1.5,1.5 0 0,1 17,3A1.5,1.5 0 0,1 18.5,4.5C18.5,5.21 18,5.81 17.33,5.96L16.37,7.63L17.73,10L18.59,8.5L18.5,8A1.5,1.5 0 0,1 20,6.5A1.5,1.5 0 0,1 21.5,8C21.5,8.71 21,9.3 20.35,9.46L18.89,12L20.62,15C21.39,15.07 22,15.71 22,16.5A1.5,1.5 0 0,1 20.5,18A1.5,1.5 0 0,1 19,16.5V16.24L17.73,14L16.37,16.37L17.33,18.04C18,18.19 18.5,18.79 18.5,19.5A1.5,1.5 0 0,1 17,21A1.5,1.5 0 0,1 15.5,19.5L15.58,19L14.42,17H10.58L9.42,19L9.5,19.5A1.5,1.5 0 0,1 8,21A1.5,1.5 0 0,1 6.5,19.5C6.5,18.79 7,18.19 7.67,18.04L8.63,16.37L4.38,9C3.61,8.93 3,8.29 3,7.5A1.5,1.5 0 0,1 4.5,6A1.5,1.5 0 0,1 6,7.5C6,7.59 6,7.68 6,7.76L7.27,10M10.15,9L8.42,12L10.15,15H14.85L16.58,12L14.85,9H10.15Z",
    "sunClock": "M18.1 9.3L19.6 6L15.5 5.6C16.1 6.1 16.6 6.7 17 7.5C17.3 8.1 17.5 8.6 17.7 9.2C17.2 9.1 16.6 9 16 9H15.6C14.8 7.2 13.1 6 11 6C8.2 6 6 8.2 6 11C6 13.1 7.2 14.8 9 15.6V16C9 19.9 12.1 23 16 23S23 19.9 23 16C23 12.9 20.9 10.2 18.1 9.3M16 21C13.2 21 11 18.8 11 16S13.2 11 16 11 21 13.2 21 16 18.8 21 16 21M16.5 16.2L19.4 17.9L18.6 19.1L15 17V12H16.5V16.2M11 4C10.2 4 9.4 4.2 8.6 4.4L11 1L13.4 4.4C12.6 4.2 11.8 4 11 4M4.9 14.5C5.3 15.2 5.9 15.9 6.5 16.4L2.4 16L4.2 12.2C4.3 13 4.5 13.8 4.9 14.5M4.1 9.8L2.3 6L6.5 5.7C5.9 6.2 5.4 6.8 4.9 7.5C4.5 8.2 4.2 9 4.1 9.8Z",
    "themeLightDark": "M7.5,2C5.71,3.15 4.5,5.18 4.5,7.5C4.5,9.82 5.71,11.85 7.53,13C4.46,13 2,10.54 2,7.5A5.5,5.5 0 0,1 7.5,2M19.07,3.5L20.5,4.93L4.93,20.5L3.5,19.07L19.07,3.5M12.89,5.93L11.41,5L9.97,6L10.39,4.3L9,3.24L10.75,3.12L11.33,1.47L12,3.1L13.73,3.13L12.38,4.26L12.89,5.93M9.59,9.54L8.43,8.81L7.31,9.59L7.65,8.27L6.56,7.44L7.92,7.35L8.37,6.06L8.88,7.33L10.24,7.36L9.19,8.23L9.59,9.54M19,13.5A5.5,5.5 0 0,1 13.5,19C12.28,19 11.15,18.6 10.24,17.93L17.93,10.24C18.6,11.15 19,12.28 19,13.5M14.6,20.08L17.37,18.93L17.13,22.28L14.6,20.08M18.93,17.38L20.08,14.61L22.28,17.15L18.93,17.38M20.08,12.42L18.94,9.64L22.28,9.88L20.08,12.42M9.63,18.93L12.4,20.08L9.87,22.27L9.63,18.93Z",
    "thermometer": "M15 13V5A3 3 0 0 0 9 5V13A5 5 0 1 0 15 13M12 4A1 1 0 0 1 13 5V8H11V5A1 1 0 0 1 12 4Z",
    "waterPercent": "M12,3.25C12,3.25 6,10 6,14C6,17.32 8.69,20 12,20A6,6 0 0,0 18,14C18,10 12,3.25 12,3.25M14.47,9.97L15.53,11.03L9.53,17.03L8.47,15.97M9.75,10A1.25,1.25 0 0,1 11,11.25A1.25,1.25 0 0,1 9.75,12.5A1.25,1.25 0 0,1 8.5,11.25A1.25,1.25 0 0,1 9.75,10M14.25,14.5A1.25,1.25 0 0,1 15.5,15.75A1.25,1.25 0 0,1 14.25,17A1.25,1.25 0 0,1 13,15.75A1.25,1.25 0 0,1 14.25,14.5Z",
    "lightbulb": "M12,2A7,7 0 0,0 5,9C5,11.38 6.19,13.47 8,14.74V17A1,1 0 0,0 9,18H15A1,1 0 0,0 16,17V14.74C17.81,13.47 19,11.38 19,9A7,7 0 0,0 12,2M9,21A1,1 0 0,0 10,22H14A1,1 0 0,0 15,21V20H9V21Z",
    "lightbulbOff": "M12,2C9.76,2 7.78,3.05 6.5,4.68L16.31,14.5C17.94,13.21 19,11.24 19,9A7,7 0 0,0 12,2M3.28,4L2,5.27L5.04,8.3C5,8.53 5,8.76 5,9C5,11.38 6.19,13.47 8,14.74V17A1,1 0 0,0 9,18H14.73L18.73,22L20,20.72L3.28,4M9,20V21A1,1 0 0,0 10,22H14A1,1 0 0,0 15,21V20H9Z",
    "lightbulbOn": "M12,6A6,6 0 0,1 18,12C18,14.22 16.79,16.16 15,17.2V19A1,1 0 0,1 14,20H10A1,1 0 0,1 9,19V17.2C7.21,16.16 6,14.22 6,12A6,6 0 0,1 12,6M14,21V22A1,1 0 0,1 13,23H11A1,1 0 0,1 10,22V21H14M20,11H23V13H20V11M1,11H4V13H1V11M13,1V4H11V1H13M4.92,3.5L7.05,5.64L5.63,7.05L3.5,4.93L4.92,3.5M16.95,5.63L19.07,3.5L20.5,4.93L18.37,7.05L16.95,5.63Z",
    "brightness7": "M12,8A4,4 0 0,0 8,12A4,4 0 0,0 12,16A4,4 0 0,0 16,12A4,4 0 0,0 12,8M12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6A6,6 0 0,1 18,12A6,6 0 0,1 12,18M20,8.69V4H15.31L12,0.69L8.69,4H4V8.69L0.69,12L4,15.31V20H8.69L12,23.31L15.31,20H20V15.31L23.31,12L20,8.69Z",
    "fridge": "M7,2H17A2,2 0 0,1 19,4V9H5V4A2,2 0 0,1 7,2M19,19A2,2 0 0,1 17,21V22H15V21H9V22H7V21A2,2 0 0,1 5,19V10H19V19M8,5V7H10V5H8M8,12V15H10V12H8Z",
    "clockOutline": "M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z",
    "key": "M22,18V22H18V19H15V16H12L9.74,13.74C9.19,13.91 8.61,14 8,14A6,6 0 0,1 2,8A6,6 0 0,1 8,2A6,6 0 0,1 14,8C14,8.61 13.91,9.19 13.74,9.74L22,18M7,5A2,2 0 0,0 5,7A2,2 0 0,0 7,9A2,2 0 0,0 9,7A2,2 0 0,0 7,5Z",
}


def _state(entity):
    return haDash.link._shared()["states"].get(entity)


def tile(entity, icon, content):
    """
    Text, icon and color of a tile card.
    icon: a name from ICONS, or "light" for a bulb that follows the state. content: "state" or "brightness".
    """
    state = _state(entity)
    isLight = entity.startswith("light.")
    on = state is not None and state["state"] == "on"
    percent = _brightness(state) if on else 0
    if isLight:
        color = _lightColor(state) if on else OFF
    else:
        color = OFF if _missing(state) else ACTIVE
    if icon == "light":
        icon = "lightbulbOff" if not on else "lightbulb"
    text = _text(entity, state)
    if content == "brightness" and percent:
        text = "%d%%" % percent
    return {"text": text, "icon": ICONS[icon], "color": color, "badge": isLight, "on": on,
            "switchIcon": ICONS["lightbulbOn" if on else "lightbulbOff"], "percent": percent,
            "usable": not _missing(state) and haDash.link._shared()["status"] == "online"}


def _missing(state):
    return state is None or state["state"] in ("unavailable", "unknown")


def _text(entity, state):
    """The state as Home Assistant words it: "27.3 C", "64.27%", "In 32 minutes", "On"."""
    if state is None:
        return "-"
    value, attributes = state["state"], state["attributes"]
    if _missing(state) or entity.startswith("light."):
        return value.capitalize()
    if attributes.get("device_class") == "timestamp":
        return _relative(value)
    return _withUnit(_format(entity, value), attributes.get("unit_of_measurement"))


def _withUnit(number, unit):
    if not unit:
        return number
    return number + (unit if unit in (u"%", u"\u00b0") else u"\u00a0" + unit)


def _format(entity, value):
    """Uses the number of decimals set in Home Assistant, or else as many as the value came with."""
    try:
        number = float(value)
    except ValueError:
        return value
    decimals = haDash.link._shared()["precision"].get(entity)
    if decimals is None:
        decimals = len(value.split(".")[1]) if "." in value and "e" not in value.lower() else 0
    pattern = "#,##0" + ("." + "0" * decimals if decimals else "")
    return DecimalFormat(pattern, DecimalFormatSymbols(Locale.US)).format(number)


def _relative(isoTime):
    """ "In 32 minutes", "In 9 hours", "5 minutes ago" """
    from java.time import OffsetDateTime
    seconds = OffsetDateTime.parse(isoTime).toEpochSecond() - time.time()
    size = abs(seconds)
    if size < 45:
        count, unit = size, "second"
    elif size < 45 * 60:
        count, unit = size / 60, "minute"
    elif size < 24 * 3600:
        count, unit = size / 3600, "hour"
    else:
        count, unit = size / 86400, "day"
    count = int(round(count))
    if count == 0:
        return "Now"
    words = "%d %s%s" % (count, unit, "" if count == 1 else "s")
    return "In " + words if seconds > 0 else words + " ago"


def _brightness(state):
    raw = state["attributes"].get("brightness")
    return max(1, int(round(raw * 100.0 / 255))) if raw else 0


def _lightColor(state):
    """The lamp's own color. Very pale colors are made stronger, as Home Assistant does."""
    rgb = state["attributes"].get("rgb_color")
    if not rgb:
        return LIGHT_ON
    hue, saturation, value = colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    if saturation < 0.1:
        value = 225 / 255.0
    elif saturation < 0.4:
        saturation = 0.4
    return "#%02x%02x%02x" % tuple([int(round(c * 255)) for c in colorsys.hsv_to_rgb(hue, saturation, value)])


# ---------- gauge ----------

ARC_LENGTH = math.pi * 40


def gauge(entity, green, yellow, red):
    """A half-circle gauge from 0 to 100. green, yellow and red are the values where each color starts."""
    state = _state(entity)
    value = None if state is None else haDash.link._number(state["state"])
    text = _text(entity, state)
    color = "normal"
    for name, start in sorted([("green", green), ("yellow", yellow), ("red", red)], key=lambda level: level[1]):
        if value is not None and value >= start:
            color = name
    share = 0 if value is None else max(0.0, min(1.0, value / 100.0))
    # The value text is made as wide as half the gauge, unless that makes it too tall.
    scale = min(50.0 / _textWidth(text), 23.4 / 19)
    return {"text": text, "color": GAUGE_COLORS[color], "dash": "%.3f" % ARC_LENGTH,
            "offset": "%.3f" % (ARC_LENGTH * (1 - share)),
            "textStyle": {"fontSize": "%.2fpx" % (16 * scale)}, "textY": round(2.65 - 4.0 * scale, 2)}


def _textWidth(text):
    """Width of a text in Roboto at 16 px. Digits are 9 wide; the others differ enough to matter."""
    widths = {".": 4.2, ",": 3.2, "-": 4.4, " ": 4.0, u"\u00a0": 4.0, u"\u00b0": 6.0, "C": 10.4, "%": 11.7}
    return sum([widths.get(c, 9.0) for c in text])


# ---------- trend graph ----------

def graph(entity, hours, width, height):
    """The line and the filled area under it, as SVG paths for a drawing of width x height."""
    now = time.time()
    start = now - hours * 3600.0
    points = [list(p) for p in haDash.link._shared()["history"].get(entity, []) if p[1] is not None]
    # Keep one point from before the graph starts, moved to its left edge.
    first = 0
    while first + 1 < len(points) and points[first + 1][0] <= start:
        first += 1
    points = points[first:]
    if not points:
        return {"line": "", "fill": ""}
    points[0][0] = max(points[0][0], start)
    points = _thinOut(points, max(10, width / 5.0, hours), start, now)

    low, high = min([p[1] for p in points]), max([p[1] for p in points])
    margin = ((high - low) or 0.1 * abs(low)) * 0.1
    low, high = low - margin, high + margin
    zeroLine = height
    if high < 0:
        high, zeroLine = min(0, high), 0
    elif low < 0:
        zeroLine = high / (high - low) * height
    spread = (high - low) or 1
    xy = [((t - start) / (now - start) * width, height - (v - low) / spread * height) for t, v in points]
    xy.append((width, xy[-1][1]))

    # A smooth line: each point bends the curve, which passes through the middle of every two points.
    line = ["M %.1f,%.1f" % xy[0]]
    last = xy[0]
    for p in xy:
        line.append("%.1f,%.1f Q%.1f,%.1f" % ((last[0] + p[0]) / 2, (last[1] + p[1]) / 2, p[0], p[1]))
        last = p
    line.append("%.1f,%.1f" % last)
    line = " ".join(line)
    return {"line": line, "fill": "%s L %.1f,%.1f L %.1f,%.1f Z" % (line, width, zeroLine, xy[0][0], zeroLine)}


STEPS = ([1, 2, 3, 5, 10, 15, 20, 30] + [60 * m for m in (1, 2, 3, 5, 10, 15, 20, 30)]
         + [3600 * h for h in (1, 2, 3, 4, 6, 8, 12, 24)])


def _thinOut(points, limit, start, end):
    """Splits the time into equal steps and keeps the lowest and highest point of each, so peaks stay visible."""
    if len(points) <= limit:
        return points
    ideal = math.ceil((end - start) / math.floor(limit))
    step = max([s for s in STEPS if s <= ideal] or [1])
    groups, order = {}, []
    for p in points:
        key = int(p[0] // step)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(p)
    kept = []
    for key in order:
        group = groups[key]
        ends = sorted([min(group, key=lambda p: p[1]), max(group, key=lambda p: p[1])])
        kept += ends[:1] if ends[0] is ends[1] else ends
        # Before a gap, also keep the last value, or the line would leave the gap at the wrong height.
        if key + 1 not in groups and group[-1][1] != kept[-1][1]:
            kept.append(group[-1])
    return kept


# ---------- clock ----------

def clock(timeZone):
    """The time in the browser's time zone."""
    def part(pattern):
        f = SimpleDateFormat(pattern, Locale.US)
        if timeZone:
            f.setTimeZone(TimeZone.getTimeZone(timeZone))
        return f.format(now)
    now = Date()
    twelve = haDash.config.CLOCK_12_HOUR
    return {"time": part("h:mm" if twelve else "HH:mm"), "second": part("ss"), "ampm": part("a") if twelve else ""}
