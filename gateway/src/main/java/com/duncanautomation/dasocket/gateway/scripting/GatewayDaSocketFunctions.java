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
    private static final long SEND_TIMEOUT_SEC = 10;

    private final ConnectionManager connections;
    private final Map<String, LinkedBlockingDeque<String>> inboxes = new ConcurrentHashMap<>();

    public GatewayDaSocketFunctions(ConnectionManager connections) {
        this.connections = connections;
    }

    @Override
    public void open(String connectionName, String url, String headers, String sendOnOpen) {
        String name = requireName(connectionName);
        var config = new WebSocketSourceConfig(name, url, headers, sendOnOpen,
            WebSocketSourceConfig.DEFAULT_RECONNECT_MIN_MS,
            WebSocketSourceConfig.DEFAULT_RECONNECT_MAX_MS,
            WebSocketSourceConfig.DEFAULT_PING_INTERVAL_SEC);
        var inbox = new LinkedBlockingDeque<String>(INBOX_LIMIT);
        // open() throws if the name is taken, so an existing connection's inbox is never replaced.
        connections.open(name, config, (connection, message) -> {
            if (message.isText()) {
                // Full: drop the oldest message to make room.
                while (!inbox.offerLast(message.text())) {
                    inbox.pollFirst();
                }
            }
        });
        inboxes.put(name, inbox);
    }

    @Override
    public void close(String connectionName) {
        connections.close(connectionName);
        inboxes.remove(connectionName);
    }

    @Override
    public void send(String connectionName, String message) {
        await(find(connectionName).sendText(message));
    }

    @Override
    public void sendBinary(String connectionName, byte[] data) {
        await(find(connectionName).sendBinary(data));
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
        var inbox = inboxes.get(connectionName);
        List<String> out = new ArrayList<>();
        if (inbox != null) {
            inbox.drainTo(out, Math.max(0, max));
        }
        return out;
    }

    private WsConnection find(String name) {
        return connections.get(name).orElseThrow(() -> new IllegalArgumentException(
            "No daSocket connection named '" + name + "'. Known connections: " + connections.names()));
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
