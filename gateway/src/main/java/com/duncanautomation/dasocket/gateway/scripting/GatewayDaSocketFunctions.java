package com.duncanautomation.dasocket.gateway.scripting;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.LinkedBlockingDeque;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import com.duncanautomation.dasocket.WebSocketSourceConfig;
import com.duncanautomation.dasocket.gateway.connection.ConnectionManager;
import com.duncanautomation.dasocket.gateway.connection.WsConnection;
import com.duncanautomation.dasocket.scripting.DaSocketFunctions;

/**
 * The real system.dasocket functions, running on the Gateway. Gateway scripts call this directly;
 * Designer scripts reach it over RPC. Errors are plain Java exceptions so they travel over RPC too.
 *
 * <p>Connections opened here keep their received text messages in an inbox (up to
 * {@value #INBOX_LIMIT}, oldest dropped first) until a script reads them with readMessages().
 */
public final class GatewayDaSocketFunctions implements DaSocketFunctions {

    static final int INBOX_LIMIT = 1000;
    /** How long send() waits for a connecting socket to open, and then for the send to finish. */
    private static final long SEND_TIMEOUT_SEC = 10;

    /** A connection a script opened: the settings it was opened with, and its inbox. */
    private record ScriptConnection(String url, String headers, String sendOnOpen, LinkedBlockingDeque<String> inbox) {
        boolean sameSettings(String url, String headers, String sendOnOpen) {
            return this.url.equals(url) && this.headers.equals(headers) && this.sendOnOpen.equals(sendOnOpen);
        }
    }

    private final ConnectionManager connections;
    private final Map<String, ScriptConnection> opened = new ConcurrentHashMap<>();

    public GatewayDaSocketFunctions(ConnectionManager connections) {
        this.connections = connections;
    }

    /**
     * Opens a connection, or reuses one a script already opened with that name:
     * same settings: keeps it as is (unread messages stay); different settings: closes it and
     * opens a new one. A name used by an Event Streams source is refused. Then waits up to
     * timeoutMs: returns "OPEN", or closes the connection and returns "FAILED: reason".
     */
    @Override
    public String open(String connectionName, String url, String headers, String sendOnOpen, int timeoutMs) {
        int waitMs = Math.min(Math.max(timeoutMs, 1), MAX_OPEN_TIMEOUT_MS);
        String name = requireName(connectionName);
        String cleanUrl = url == null ? "" : url.trim();
        String cleanHeaders = headers == null ? "" : headers;
        String cleanSendOnOpen = sendOnOpen == null ? "" : sendOnOpen;

        WsConnection connection;
        synchronized (this) {
            ScriptConnection existing = opened.get(name);
            boolean exists = connections.get(name).isPresent();
            if (exists && existing == null) {
                throw new IllegalStateException("The name '" + name + "' is used by an Event Streams "
                    + "WebSocket source, so a script can't open it. Pick another name.");
            }
            if (exists && existing.sameSettings(cleanUrl, cleanHeaders, cleanSendOnOpen)) {
                connection = connections.get(name).orElseThrow();
            } else {
                if (exists) {
                    close(name); // same name, new settings: replace it
                }
                var config = new WebSocketSourceConfig(name, cleanUrl, cleanHeaders, cleanSendOnOpen,
                    WebSocketSourceConfig.DEFAULT_RECONNECT_MIN_MS,
                    WebSocketSourceConfig.DEFAULT_RECONNECT_MAX_MS,
                    WebSocketSourceConfig.DEFAULT_PING_INTERVAL_SEC);
                var inbox = new LinkedBlockingDeque<String>(INBOX_LIMIT);
                try {
                    ConnectionManager.parseUri(cleanUrl);
                } catch (IllegalArgumentException e) {
                    return "FAILED: " + e.getMessage();
                }
                connection = connections.open(name, config, (c, message) -> {
                    if (message.isText()) {
                        // Full: drop the oldest message to make room.
                        while (!inbox.offerLast(message.text())) {
                            inbox.pollFirst();
                        }
                    }
                });
                opened.put(name, new ScriptConnection(cleanUrl, cleanHeaders, cleanSendOnOpen, inbox));
            }
        }
        if (awaitOpen(connection, waitMs)) {
            return "OPEN";
        }
        String error = connection.getLastError();
        synchronized (this) {
            // Only remove it if a newer open() hasn't replaced it meanwhile.
            if (connections.get(name).orElse(null) == connection) {
                close(name);
            }
        }
        return "FAILED: " + (error != null ? error : "did not connect within " + waitMs + " ms");
    }

    @Override
    public synchronized void close(String connectionName) {
        connections.close(connectionName);
        opened.remove(connectionName);
    }

    @Override
    public void send(String connectionName, String message) {
        await(findOpen(connectionName).sendText(message));
    }

    @Override
    public void sendBinary(String connectionName, byte[] data) {
        await(findOpen(connectionName).sendBinary(data));
    }

    @Override
    public String getStatus(String connectionName) {
        return find(connectionName).getState().name();
    }

    @Override
    public String getLastError(String connectionName) {
        return find(connectionName).getLastError();
    }

    @Override
    public List<String> getConnectionNames() {
        return connections.names();
    }

    @Override
    public void reconnect(String connectionName) {
        find(connectionName).reconnect();
    }

    @Override
    public List<String> readMessages(String connectionName, int max) {
        find(connectionName);
        var script = opened.get(connectionName);
        List<String> out = new ArrayList<>();
        if (script != null) {
            script.inbox().drainTo(out, Math.max(0, max));
        }
        return out;
    }

    private WsConnection find(String name) {
        return connections.get(name).orElseThrow(() -> new IllegalArgumentException(
            "No daSocket connection named '" + name + "'. Known connections: " + connections.names()));
    }

    /** Finds a connection and, if it is still connecting, waits for it to open. */
    private WsConnection findOpen(String name) {
        WsConnection connection = find(name);
        if (!awaitOpen(connection, SEND_TIMEOUT_SEC * 1000)) {
            String error = connection.getLastError();
            throw new IllegalStateException("Connection '" + name + "' did not open within "
                + SEND_TIMEOUT_SEC + " s (state " + connection.getState()
                + (error == null ? "" : ", last error: " + error) + ")");
        }
        return connection;
    }

    private static boolean awaitOpen(WsConnection connection, long timeoutMs) {
        try {
            return connection.awaitOpen(timeoutMs);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
    }

    private static String requireName(String name) {
        if (name == null || name.isBlank()) {
            throw new IllegalArgumentException("connectionName can't be empty");
        }
        return name.trim();
    }

    private static void await(CompletableFuture<Void> future) {
        try {
            future.get(SEND_TIMEOUT_SEC, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrupted while sending");
        } catch (ExecutionException e) {
            throw new IllegalStateException("Send failed: " + e.getCause().getMessage());
        } catch (TimeoutException e) {
            throw new IllegalStateException("Timed out after " + SEND_TIMEOUT_SEC + " s waiting to send");
        }
    }
}
