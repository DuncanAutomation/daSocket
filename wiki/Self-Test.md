# Self-Test Script (daSocketTest.py)

$\color{Green}\textbf{Event Streams module: NOT required}$

***

$\color{Orange}\Large{\textbf{Description}}$

[`jython/daSocketTest.py`](https://github.com/DuncanAutomation/daSocket/blob/main/jython/daSocketTest.py) checks that daSocket works end to end. It runs [hello](./hello), [open](./open), [send](./send) and waits for the echo with [readMessages](./readMessages), then [close](./close), and prints PASS or FAIL for each step. The connection is always closed at the end, even if a step fails.

***

$\color{Orange}\Large{\textbf{Setup}}$

1. In the Designer, create a **Project Library** script named `daSocketTest`.
2. Paste the whole contents of `jython/daSocketTest.py` into it.
3. Save the project.

***

$\color{Orange}\Large{\textbf{Syntax}}$

```daSocketTest.runTest()```

```daSocketTest.runTest(url, openTimeoutMs, echoTimeoutSec)```

***

$\color{Orange}\Large{\textbf{Parameters}}$

|Type     |Parameter      |Description |
| ------- | ------------- | ---------- |
| String  | url           | Optional. Server to test against. Default `wss://ws.postman-echo.com/raw`, a public echo server. |
| Integer | openTimeoutMs | Optional. How long `open()` waits, in milliseconds. Default 10000. |
| Integer | echoTimeoutSec| Optional. How long to wait for the message to come back, in seconds. Default 5. |

***

$\color{Orange}\Large{\textbf{Returns}}$

**Boolean** - `True` if every step passed.

***

$\color{Orange}\Large{\textbf{Scope}}$

Gateway, Designer

***

$\color{Orange}\Large{\textbf{Code Examples}}$
```python
# Script Console
daSocketTest.runTest()

# Example output
# daSocket self-test against wss://ws.postman-echo.com/raw
# PASS  hello  'Hello World'
# PASS  open   OPEN
# PASS  send   'daSocket test 1766300000000'
# PASS  echo   got it back
# PASS  close  connection removed
# ALL PASSED: 5 of 5 steps passed

# Against your own server. A server that does not echo (such as Home Assistant)
# passes open and close but fails the echo step, which is expected.
daSocketTest.runTest("ws://homeassistant.local:8123/api/websocket")
```

***

[Back to Home](./Home)
