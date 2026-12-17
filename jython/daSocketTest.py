"""
daSocket self-test for an Ignition Project Library script.

Paste this whole file into a Project Library script named daSocketTest, then run from the
Script Console:

    daSocketTest.runTest()

or against your own server:

    daSocketTest.runTest("ws://homeassistant.local:8123/api/websocket")

Steps: hello() -> open() -> send a test message -> wait for it to come back -> close().
The connection is always closed at the end, even if a step fails.

The default URL is a public echo server that sends back whatever it receives. A server that does
not echo (such as Home Assistant) will pass open/close but fail the echo step, which is expected.
"""
import time

DEFAULT_URL = "wss://ws.postman-echo.com/raw"
CONNECTION_NAME = "daSocketTest"


def runTest(url=DEFAULT_URL, openTimeoutMs=10000, echoTimeoutSec=5):
    """Runs every step, prints PASS/FAIL for each, and returns True if all passed."""
    results = []

    def record(step, passed, detail):
        results.append((step, passed, detail))
        print "%s  %-6s %s" % ("PASS" if passed else "FAIL", step, detail)

    print "daSocket self-test against %s" % url

    # 1. hello(): proves the module is installed and system.dasocket is loaded in this scope.
    try:
        greeting = system.dasocket.hello()
        record("hello", greeting == "Hello World", repr(greeting))
    except Exception, e:
        record("hello", False, "system.dasocket is not available: %s" % e)
        return _summary(results)

    try:
        # 2. open(): returns "OPEN" or "FAILED: <reason>".
        result = system.dasocket.open(CONNECTION_NAME, url, openTimeoutMs)
        record("open", result == "OPEN", result)
        if result == "OPEN":
            # 3. send a test message and wait for it to come back.
            _sendAndWaitForEcho(record, echoTimeoutSec)
    except Exception, e:
        record("error", False, str(e))
    finally:
        # 4. close(): always runs, so a failed test never leaves the connection open.
        try:
            system.dasocket.close(CONNECTION_NAME)
            gone = CONNECTION_NAME not in system.dasocket.getConnectionNames()
            record("close", gone, "connection removed" if gone else "still listed")
        except Exception, e:
            record("close", False, str(e))

    return _summary(results)


def _sendAndWaitForEcho(record, echoTimeoutSec):
    """Sends a message with a unique marker, then waits for the server to send it back."""
    # Drop anything already waiting (for example a server's welcome message).
    system.dasocket.readMessages(CONNECTION_NAME, 1000)

    marker = "daSocket test %d" % int(time.time() * 1000)
    system.dasocket.send(CONNECTION_NAME, marker)
    record("send", True, repr(marker))

    # Some echo servers add a prefix, so look for the marker inside each message.
    received = []
    deadline = time.time() + echoTimeoutSec
    while time.time() < deadline:
        received.extend(system.dasocket.readMessages(CONNECTION_NAME))
        if [m for m in received if marker in m]:
            record("echo", True, "got it back")
            return
        time.sleep(0.2)
    record("echo", False, "not echoed within %ss. Received: %r" % (echoTimeoutSec, received))


def _summary(results):
    passed = len([r for r in results if r[1]])
    allPassed = passed == len(results)
    print "%s: %d of %d steps passed" % ("ALL PASSED" if allPassed else "FAILED", passed, len(results))
    return allPassed
