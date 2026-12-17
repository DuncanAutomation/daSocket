package com.duncanautomation.dasocket.gateway.connection;

import java.net.URI;
import java.net.http.HttpClient;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.atomic.AtomicInteger;

import com.duncanautomation.dasocket.WebSocketSourceConfig;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Owns every daSocket connection on the Gateway, by name, plus the threads they run on.
 * Event Stream sources open connections here, and the system.dasocket script functions look them up here.
 */
public final class ConnectionManager {

    private final Logger logger = LoggerFactory.getLogger("daSocket.ConnectionManager");
    private final Map<String, WsConnection> connections = new ConcurrentHashMap<>();
    private final ExecutorService ioExecutor = Executors.newCachedThreadPool(daemonThreads("dasocket-io"));
    private final ScheduledExecutorService scheduler =
        Executors.newSingleThreadScheduledExecutor(daemonThreads("dasocket-scheduler"));
    private final HttpClient client = HttpClient.newBuilder()
        .executor(ioExecutor)
        .connectTimeout(Duration.ofSeconds(10))
        .build();

    /**
     * Creates and starts a named connection.
     *
     * @throws IllegalArgumentException if the URL is not a ws:// or wss:// address
     * @throws IllegalStateException    if a connection with that name already exists
     */
    public WsConnection open(String name, WebSocketSourceConfig config, WsConnection.MessageListener listener) {
        URI uri = parseUri(config.url());
        WsConnection connection = new WsConnection(name, uri, config.headerMap(), config.sendOnOpen(),
            config.reconnectMinMs(), config.reconnectMaxMs(), config.pingIntervalSec(),
            client, scheduler, listener);

        if (connections.putIfAbsent(name, connection) != null) {
            throw new IllegalStateException("A daSocket connection named '" + name + "' already exists. "
                + "Close it first, or use a different connection name.");
        }
        connection.start();
        return connection;
    }

    /** Stops and forgets a connection. Does nothing if the name is unknown. */
    public void close(String name) {
        WsConnection connection = connections.remove(name);
        if (connection != null) {
            connection.stop();
        }
    }

    public Optional<WsConnection> get(String name) {
        return Optional.ofNullable(connections.get(name));
    }

    public List<String> names() {
        return connections.keySet().stream().sorted().toList();
    }

    /** Called when the module shuts down: closes every connection and stops our threads. */
    public void shutdown() {
        connections.keySet().forEach(this::close);
        scheduler.shutdownNow();
        ioExecutor.shutdown();
        logger.info("All daSocket connections closed");
    }

    /** Checks that url is a usable ws:// or wss:// address. */
    public static URI parseUri(String url) {
        URI uri;
        try {
            uri = URI.create(url == null ? "" : url.trim());
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("'" + url + "' is not a valid URL", e);
        }
        String scheme = uri.getScheme();
        if (!"ws".equalsIgnoreCase(scheme) && !"wss".equalsIgnoreCase(scheme)) {
            throw new IllegalArgumentException("The URL must start with ws:// or wss:// (got '" + url + "')");
        }
        if (uri.getHost() == null) {
            throw new IllegalArgumentException("The URL has no host name (got '" + url + "')");
        }
        return uri;
    }

    private static ThreadFactory daemonThreads(String prefix) {
        AtomicInteger count = new AtomicInteger();
        return r -> {
            Thread t = new Thread(r, prefix + "-" + count.incrementAndGet());
            t.setDaemon(true);
            return t;
        };
    }
}
