package com.duncanautomation.dasocket.gateway.connection;

import java.io.ByteArrayOutputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.WebSocket;
import java.nio.ByteBuffer;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.TimeUnit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * One long-lived WebSocket client connection that reconnects by itself.
 *
 * <p>This is the part the forum script was missing. The connection lives in the Gateway (not in a Jython
 * script), it keeps a reference to the socket, it retries with exponential backoff when the server drops,
 * and {@link #stop()} shuts it down cleanly so no threads are left behind.
 *
 * <p>Uses only the JDK's built-in {@code java.net.http} client, so the module bundles no extra libraries.
 */
public final class WsConnection {

    public enum State { CONNECTING, OPEN, RECONNECTING, CLOSED }

    /** A complete message from the server. Exactly one of {@code text} or {@code binary} is set. */
    public record Message(String text, byte[] binary, long receivedAtMillis) {
        public boolean isText() {
            return text != null;
        }
    }

    /** Receives every complete message. Called on an I/O thread, so keep it quick. */
    @FunctionalInterface
    public interface MessageListener {
        void onMessage(WsConnection connection, Message message);
    }

    private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(10);
    private static final java.util.regex.Pattern HTTP_STATUS =
        java.util.regex.Pattern.compile("Unexpected HTTP response status code (\\d{3})");

    private final Logger logger;
    private final String name;
    private final URI uri;
    private final Map<String, String> headers;
    private final String sendOnOpen;
    private final long reconnectMinMs;
    private final long reconnectMaxMs;
    private final int pingIntervalSec;
    private final HttpClient client;
    private final ScheduledExecutorService scheduler;
    private final MessageListener listener;

    private final Object lock = new Object();
    private volatile State state = State.CLOSED;
    private volatile WebSocket socket;
    private volatile boolean stopped = true;
    private volatile String lastError;
    private long nextDelayMs;
    private ScheduledFuture<?> reconnectTask;
    private ScheduledFuture<?> pingTask;
    // java.net.http.WebSocket allows only one outstanding send at a time, so sends are chained.
    private CompletableFuture<?> sendChain = CompletableFuture.completedFuture(null);

    WsConnection(String name, URI uri, Map<String, String> headers, String sendOnOpen,
                 long reconnectMinMs, long reconnectMaxMs, int pingIntervalSec,
                 HttpClient client, ScheduledExecutorService scheduler, MessageListener listener) {
        this.logger = LoggerFactory.getLogger("daSocket." + name);
        this.name = name;
        this.uri = uri;
        this.headers = Map.copyOf(headers);
        this.sendOnOpen = sendOnOpen;
        this.reconnectMinMs = Math.max(100, reconnectMinMs);
        this.reconnectMaxMs = Math.max(this.reconnectMinMs, reconnectMaxMs);
        this.pingIntervalSec = pingIntervalSec;
        this.client = client;
        this.scheduler = scheduler;
        this.listener = listener;
        this.nextDelayMs = this.reconnectMinMs;
    }

    public String getName() {
        return name;
    }

    public URI getUri() {
        return uri;
    }

    public State getState() {
        return state;
    }

    /** The most recent connection error, or null. Handy for status displays. */
    public String getLastError() {
        return lastError;
    }

    /** Starts connecting. Returns at once; the connection opens in the background. */
    public void start() {
        synchronized (lock) {
            if (!stopped) {
                return;
            }
            stopped = false;
            nextDelayMs = reconnectMinMs;
        }
        connect();
    }

    /** Closes the socket and cancels any pending reconnect or ping. Safe to call more than once. */
    public void stop() {
        WebSocket ws;
        synchronized (lock) {
            stopped = true;
            cancel(reconnectTask);
            cancel(pingTask);
            reconnectTask = null;
            pingTask = null;
            ws = socket;
            socket = null;
            state = State.CLOSED;
            lock.notifyAll();
        }
        if (ws != null) {
            ws.sendClose(WebSocket.NORMAL_CLOSURE, "Gateway shutting down")
                .orTimeout(2, TimeUnit.SECONDS)
                .whenComplete((r, e) -> ws.abort());
        }
        logger.info("Stopped connection to {}", uri);
    }

    /** Drops the current socket (if any) and connects again right away. */
    public void reconnect() {
        WebSocket ws;
        synchronized (lock) {
            if (stopped) {
                return;
            }
            cancel(reconnectTask);
            cancel(pingTask);
            ws = socket;
            socket = null;
            nextDelayMs = reconnectMinMs;
        }
        if (ws != null) {
            ws.abort();
        }
        connect();
    }

    /**
     * Waits until the connection is OPEN, it is stopped, or the time runs out.
     *
     * @return true if the connection is open
     */
    public boolean awaitOpen(long timeoutMs) throws InterruptedException {
        long deadline = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(timeoutMs);
        synchronized (lock) {
            while (state != State.OPEN && !stopped) {
                long remainingMs = TimeUnit.NANOSECONDS.toMillis(deadline - System.nanoTime());
                if (remainingMs <= 0) {
                    break;
                }
                lock.wait(remainingMs);
            }
            return state == State.OPEN;
        }
    }

    /** Queues a text message. The future completes when it has been handed to the network. */
    public CompletableFuture<Void> sendText(String text) {
        return enqueue(ws -> ws.sendText(text, true));
    }

    public CompletableFuture<Void> sendBinary(byte[] data) {
        return enqueue(ws -> ws.sendBinary(ByteBuffer.wrap(data), true));
    }

    private CompletableFuture<Void> enqueue(java.util.function.Function<WebSocket, CompletableFuture<WebSocket>> op) {
        WebSocket ws = socket;
        if (ws == null || state != State.OPEN) {
            return CompletableFuture.failedFuture(
                new IllegalStateException("Connection '" + name + "' is not open (state " + state + ")"));
        }
        synchronized (lock) {
            CompletableFuture<Void> next = sendChain
                .handle((r, e) -> null)               // a failed earlier send must not block later ones
                .thenCompose(ignored -> op.apply(ws))
                .thenApply(r -> null);
            sendChain = next;
            return next;
        }
    }

    private void connect() {
        synchronized (lock) {
            if (stopped) {
                return;
            }
            state = (state == State.CLOSED) ? State.CONNECTING : State.RECONNECTING;
        }
        logger.debug("Connecting to {}", uri);

        WebSocket.Builder builder = client.newWebSocketBuilder().connectTimeout(CONNECT_TIMEOUT);
        headers.forEach(builder::header);

        builder.buildAsync(uri, new Handler()).whenComplete((ws, error) -> {
            if (error != null) {
                lastError = connectErrorMessage(error);
                logger.warn("Could not connect to {}: {}", uri, lastError);
                scheduleReconnect();
                return;
            }
            synchronized (lock) {
                if (stopped) {
                    ws.abort();
                    return;
                }
                socket = ws;
                state = State.OPEN;
                lock.notifyAll();
                lastError = null;
                nextDelayMs = reconnectMinMs;
                sendChain = CompletableFuture.completedFuture(null);
                startPing();
            }
            logger.info("Connected to {}", uri);
            if (sendOnOpen != null && !sendOnOpen.isBlank()) {
                sendText(sendOnOpen).exceptionally(e -> {
                    logger.warn("Could not send the on-open message: {}", rootMessage(e));
                    return null;
                });
            }
        });
    }

    private void onDisconnected(WebSocket ws, String why) {
        synchronized (lock) {
            if (ws != socket) {
                return; // an old socket we already replaced
            }
            socket = null;
            cancel(pingTask);
            pingTask = null;
        }
        if (!stopped) {
            logger.warn("Connection to {} lost ({}). Reconnecting.", uri, why);
            scheduleReconnect();
        }
    }

    private void scheduleReconnect() {
        synchronized (lock) {
            if (stopped) {
                return;
            }
            state = State.RECONNECTING;
            long delay = nextDelayMs;
            nextDelayMs = Math.min(nextDelayMs * 2, reconnectMaxMs);
            // A little random jitter stops many gateways from reconnecting in lockstep.
            long jitter = ThreadLocalRandom.current().nextLong(delay / 5 + 1);
            cancel(reconnectTask);
            reconnectTask = scheduler.schedule(this::connect, delay + jitter, TimeUnit.MILLISECONDS);
            logger.debug("Next connection attempt in {} ms", delay + jitter);
        }
    }

    private void startPing() {
        if (pingIntervalSec <= 0) {
            return;
        }
        cancel(pingTask);
        pingTask = scheduler.scheduleAtFixedRate(
            () -> enqueue(ws -> ws.sendPing(ByteBuffer.allocate(0))).exceptionally(e -> null),
            pingIntervalSec, pingIntervalSec, TimeUnit.SECONDS);
    }

    private static void cancel(ScheduledFuture<?> f) {
        if (f != null) {
            f.cancel(false);
        }
    }

    /** Turns a failed connect into a readable reason. The JDK reports some as bare exception names. */
    private String connectErrorMessage(Throwable error) {
        Throwable root = error;
        while (root.getCause() != null) {
            root = root.getCause();
        }
        String where = uri.getHost() + (uri.getPort() > 0 ? ":" + uri.getPort() : "");
        if (root instanceof java.nio.channels.ClosedChannelException || root instanceof java.net.ConnectException) {
            return "Could not connect to " + where + " (refused, or nothing is listening there)";
        }
        if (root instanceof java.net.UnknownHostException
            || root instanceof java.nio.channels.UnresolvedAddressException) {
            return "Unknown host " + uri.getHost();
        }
        if (root instanceof java.net.http.HttpTimeoutException) {
            return "Timed out connecting to " + where;
        }
        if (root instanceof java.net.http.WebSocketHandshakeException hs) {
            return "The server refused the WebSocket handshake (HTTP " + hs.getResponse().statusCode() + ")";
        }
        // The JDK reports some handshake refusals (such as a 404 for a wrong path) with an internal
        // exception class, so recognise it by its message instead.
        java.util.regex.Matcher status = HTTP_STATUS.matcher(String.valueOf(root.getMessage()));
        if (status.find()) {
            return "The server refused the WebSocket handshake (HTTP " + status.group(1) + ")";
        }
        return rootMessage(error);
    }

    private static String rootMessage(Throwable t) {
        while (t.getCause() != null) {
            t = t.getCause();
        }
        return t.getClass().getSimpleName() + (t.getMessage() != null ? ": " + t.getMessage() : "");
    }

    /**
     * Receives frames from the JDK client. A large message can arrive in several parts ("last" = false),
     * so parts are collected until the message is complete. A new Handler is made for every connection
     * attempt, and the JDK calls it one frame at a time, so the buffers need no locking.
     */
    private final class Handler implements WebSocket.Listener {
        private final StringBuilder text = new StringBuilder();
        private final ByteArrayOutputStream binary = new ByteArrayOutputStream();

        @Override
        public void onOpen(WebSocket ws) {
            ws.request(1);
        }

        @Override
        public CompletionStage<?> onText(WebSocket ws, CharSequence data, boolean last) {
            text.append(data);
            if (last) {
                deliver(new Message(text.toString(), null, System.currentTimeMillis()));
                text.setLength(0);
            }
            ws.request(1);
            return null;
        }

        @Override
        public CompletionStage<?> onBinary(WebSocket ws, ByteBuffer data, boolean last) {
            byte[] chunk = new byte[data.remaining()];
            data.get(chunk);
            binary.writeBytes(chunk);
            if (last) {
                deliver(new Message(null, binary.toByteArray(), System.currentTimeMillis()));
                binary.reset();
            }
            ws.request(1);
            return null;
        }

        @Override
        public CompletionStage<?> onClose(WebSocket ws, int statusCode, String reason) {
            onDisconnected(ws, "server closed: " + statusCode + (reason.isEmpty() ? "" : " " + reason));
            return null;
        }

        @Override
        public void onError(WebSocket ws, Throwable error) {
            lastError = rootMessage(error);
            onDisconnected(ws, lastError);
        }

        private void deliver(Message message) {
            try {
                listener.onMessage(WsConnection.this, message);
            } catch (RuntimeException e) {
                logger.error("Message listener failed", e);
            }
        }
    }
}
