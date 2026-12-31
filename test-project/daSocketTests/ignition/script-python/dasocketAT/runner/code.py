"""
daSocket acceptance tests: the test runner.

The Perspective view calls start() to run one test case in the background (Gateway scope), and reads
resultsTable() / logText() once a second to show progress. Results live in system.util.getGlobals(),
in Gateway memory only, so they are gone after a gateway restart.

From the Designer Script Console you can run any case in Designer scope instead:

    dasocketAT.runner.runNow("C1", {"haUrl": "ws://192.168.1.20:8123/api/websocket", "token": "..."})

The Home Assistant token is never saved: it comes from the view's token field (not persisted), from a
text file on the gateway machine (tokenFile), or from the dict you pass to runNow().
"""
import time
import traceback

from java.lang import Thread as JThread
from java.lang import Throwable

STATE_KEY = "dasocketAT"
LOG_LIMIT = 400
CONFIG_KEYS = ["haUrl", "token", "tokenFile", "echoUrl", "deadUrl"]


class Stopped(Exception):
    """Raised inside a test when the Stop button is pressed."""
    pass


# ---------------------------------------------------------------- shared state

def _state():
    g = system.util.getGlobals()
    st = g.get(STATE_KEY)
    if st is None:
        st = {"results": {}, "log": [], "running": None, "stop": False, "nextId": int(time.time())}
        g[STATE_KEY] = st
    return st


def nextId():
    """A Home Assistant message id that always goes up, across connections and test runs."""
    st = _state()
    st["nextId"] = st["nextId"] + 1
    return st["nextId"]


def _log(line, caseId=None, printer=None):
    stamp = time.strftime("%H:%M:%S")
    text = "%s %s%s" % (stamp, ("[%s] " % caseId) if caseId else "", line)
    log = _state()["log"]
    log.append(text)
    del log[:-LOG_LIMIT]
    if printer:
        printer(text)


# ---------------------------------------------------------------- config

def readConfig(cfg):
    """Turns the view's custom properties (or a plain dict) into a dict of strings."""
    out = {}
    for key in CONFIG_KEYS:
        value = None
        try:
            value = cfg[key]
        except:
            try:
                value = getattr(cfg, key)
            except:
                value = None
        out[key] = "" if value is None else unicode(value).strip()
    if not out["token"] and out["tokenFile"]:
        try:
            out["token"] = system.file.readFileAsString(out["tokenFile"]).strip()
        except Throwable, t:
            out["tokenError"] = "Could not read tokenFile %s: %s" % (out["tokenFile"], t.getMessage())
        except Exception, e:
            out["tokenError"] = "Could not read tokenFile %s: %s" % (out["tokenFile"], e)
    return out


# ---------------------------------------------------------------- test context

class Ctx(object):
    """Passed to every test case: config, logging, checks and an interruptible sleep."""

    def __init__(self, caseId, cfg, printer=None):
        self.caseId = caseId
        self.cfg = cfg
        self.printer = printer
        self.passed = 0
        self.failed = 0
        self.notes = []

    def log(self, line):
        _log(line, self.caseId, self.printer)
        self.notes.append(line)
        self._live(line)

    def check(self, ok, what, detail=""):
        """Records one pass/fail check. Returns ok, so callers can stop early."""
        if ok:
            self.passed += 1
        else:
            self.failed += 1
        self.log("%s  %s%s" % ("PASS" if ok else "FAIL", what, (": %s" % detail) if detail != "" else ""))
        return ok

    def note(self, line):
        """An observation that is neither pass nor fail (times, counts)."""
        self.log("NOTE  " + line)

    def stopRequested(self):
        return _state()["stop"]

    def sleep(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            if self.stopRequested():
                raise Stopped()
            time.sleep(min(0.2, max(0, end - time.time())))

    def needToken(self):
        if self.cfg.get("tokenError"):
            raise ValueError(self.cfg["tokenError"])
        if not self.cfg.get("token"):
            raise ValueError("Enter the Home Assistant token (or a token file path) first")

    def needHa(self):
        if not self.cfg.get("haUrl"):
            raise ValueError("Set the Home Assistant URL first")
        if self.cfg.get("tokenError"):
            raise ValueError(self.cfg["tokenError"])
        if not self.cfg.get("token"):
            raise ValueError("Enter the Home Assistant token (or a token file path) first")

    def _live(self, line):
        r = _state()["results"].get(self.caseId)
        if r is not None and r.get("result") == "RUNNING":
            r["detail"] = line


def expectError(fn, *args):
    """Calls fn(*args). Returns the error text if it raised, or None if it did not."""
    try:
        fn(*args)
        return None
    except Throwable, t:
        return unicode(t.getMessage() or t)
    except Exception, e:
        return unicode(e)


# ---------------------------------------------------------------- running cases

def _execute(caseId, cfg, printer=None):
    case = dasocketAT.cases.get(caseId)
    st = _state()
    st["stop"] = False
    started = time.time()
    st["results"][caseId] = {"result": "RUNNING", "detail": "", "seconds": "", "finished": ""}
    ctx = Ctx(caseId, cfg, printer)
    ctx.log("START %s" % case["title"])
    result = None
    try:
        case["fn"](ctx)
    except Stopped:
        result = "STOPPED"
        ctx.log("Stopped by the user")
    except Throwable, t:
        result = "ERROR"
        ctx.log("ERROR %s" % t)
    except Exception, e:
        result = "ERROR"
        ctx.log("ERROR %s" % e)
        for line in traceback.format_exc().splitlines()[-4:]:
            _log("      " + line, caseId, printer)
    if result is None:
        if ctx.failed:
            result = "FAIL"
        elif ctx.passed:
            result = "PASS"
        else:
            result = "INFO"
    seconds = round(time.time() - started, 1)
    summary = "%d passed, %d failed" % (ctx.passed, ctx.failed)
    st["results"][caseId] = {"result": result, "detail": summary, "seconds": seconds,
                             "finished": time.strftime("%H:%M:%S")}
    lastLine = ctx.notes[-1] if ctx.notes else ""
    ctx.log("END %s (%s) in %s s" % (result, summary, seconds))
    st["last"] = {"id": caseId, "title": case["title"], "result": result, "summary": summary, "line": lastLine}
    return result


def _notice(text):
    """A short message the status line shows for a few seconds (for example "busy")."""
    _state()["notice"] = {"text": text, "at": time.time()}
    _log(text)


def start(caseId, viewConfig):
    """Runs one case in the background. Progress and the result show on the status line."""
    st = _state()
    if st["running"]:
        _notice("Busy: %s is still running. Wait, or press Stop." % st["running"])
        return
    if dasocketAT.cases.get(caseId) is None:
        _notice("Unknown test %s" % caseId)
        return
    cfg = readConfig(viewConfig)
    st["notice"] = None
    st["running"] = caseId

    def work():
        try:
            _execute(caseId, cfg)
        finally:
            _state()["running"] = None

    system.util.invokeAsynchronous(work)


def runNow(caseId, cfg):
    """Runs one case right here and prints as it goes. Use it in the Designer Script Console."""
    def printer(line):
        print line
    return _execute(caseId, readConfig(cfg), printer)


def stop():
    _state()["stop"] = True
    _log("Stop requested")


def clearResults(group=None):
    """Clears the results table (one group, or all). The log is kept; use clearLog() for that."""
    st = _state()
    if st["running"]:
        _notice("Busy: %s is still running. Wait, or press Stop." % st["running"])
        return
    ids = [c["id"] for c in dasocketAT.cases.allCases(group)]
    for caseId in ids:
        st["results"].pop(caseId, None)
    if (st.get("last") or {}).get("id") in ids:
        st.pop("last", None)


def clearLog():
    del _state()["log"][:]


# ---------------------------------------------------------------- utilities (run at once)

def daSocketThreads():
    """Counts the module's threads: (scheduler threads, io threads)."""
    scheduler = 0
    io = 0
    for t in JThread.getAllStackTraces().keySet():
        name = t.getName()
        if name.startswith("dasocket-scheduler"):
            scheduler += 1
        elif name.startswith("dasocket-io"):
            io += 1
    return scheduler, io


def snapshot():
    """Logs every connection with its status and last error, plus the module's thread count."""
    names = list(system.dasocket.getConnectionNames())
    _log("SNAPSHOT connections: %s" % (names or "none"))
    for name in names:
        try:
            _log("SNAPSHOT   %s: %s, last error: %s" % (name, system.dasocket.getStatus(name),
                                                        system.dasocket.getLastError(name)))
        except Throwable, t:
            _log("SNAPSHOT   %s: %s" % (name, t.getMessage()))
    scheduler, io = daSocketThreads()
    _log("SNAPSHOT threads: dasocket-scheduler %d, dasocket-io %d" % (scheduler, io))


def closeAll():
    # Not the Event Monitor's connection: its Event Stream would stay without one until it is restarted.
    names = [name for name in system.dasocket.getConnectionNames() if name != dasocketAT.monitor.CONN]
    for name in names:
        try:
            system.dasocket.close(name)
        except Throwable, t:
            _log("Could not close %s: %s" % (name, t.getMessage()))
    _log("Closed all connections: %s" % (names or "there were none"))


# ---------------------------------------------------------------- for the view

RESULT_STYLES = {
    "PASS": {"backgroundColor": "#C8E6C9"},
    "FAIL": {"backgroundColor": "#FFCDD2"},
    "ERROR": {"backgroundColor": "#FFCDD2"},
    "RUNNING": {"backgroundColor": "#FFF59D"},
    "STOPPED": {"backgroundColor": "#E0E0E0"},
    "INFO": {"backgroundColor": "#BBDEFB"},
}


def resultsTable(group=None):
    """Rows for the results table: group "at" (acceptance tests), "es" (Event Streams) or None (all)."""
    st = _state()
    rows = []
    for case in dasocketAT.cases.allCases(group):
        r = st["results"].get(case["id"])
        result = r["result"] if r else ""
        rows.append({
            "id": case["id"],
            "test": case["title"],
            "result": {"value": result, "style": RESULT_STYLES.get(result, {})},
            "seconds": r["seconds"] if r else "",
            "finished": r["finished"] if r else "",
            "detail": r["detail"] if r else case["how"],
        })
    return rows


def statusText():
    """One line for the top of the view: what is running, or how the last test ended."""
    st = _state()
    notice = st.get("notice")
    if notice and time.time() - notice["at"] < 5:
        return notice["text"]
    if st["running"]:
        r = st["results"].get(st["running"]) or {}
        return "Running %s ...  %s" % (st["running"], r.get("detail", ""))
    last = st.get("last")
    if last:
        return "%s %s: %s (%s).  Last line: %s" % (last["id"], last["title"], last["result"], last["summary"],
                                                   last["line"])
    return "Idle. Press a test button. Results appear here, in the table and in the log."


def statusStyle():
    """Colors the status line by the last result."""
    st = _state()
    if st["running"]:
        result = "RUNNING"
    else:
        result = (st.get("last") or {}).get("result", "")
    style = dict(RESULT_STYLES.get(result, {"backgroundColor": "#EEEEEE"}))
    style.update({"padding": "6px", "fontWeight": "bold", "borderRadius": "4px"})
    return style


def logText():
    """The newest 150 log lines, newest first, so the latest is always in view."""
    lines = _state()["log"][-150:]
    lines.reverse()
    return "```\n%s\n```" % "\n".join(lines) if lines else "_No log yet._"
