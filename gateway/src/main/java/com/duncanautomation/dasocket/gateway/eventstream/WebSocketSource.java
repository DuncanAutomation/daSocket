package com.duncanautomation.dasocket.gateway.eventstream;

import com.duncanautomation.dasocket.DaSocketModule;
import com.duncanautomation.dasocket.WebSocketSourceConfig;
import com.duncanautomation.dasocket.gateway.connection.ConnectionManager;
import com.duncanautomation.dasocket.gateway.connection.WsConnection;
import com.inductiveautomation.eventstream.EventPayload;
import com.inductiveautomation.eventstream.SourceDescriptor;
import com.inductiveautomation.eventstream.gateway.api.EventStreamContext;
import com.inductiveautomation.eventstream.gateway.api.EventStreamSource;
import com.inductiveautomation.ignition.common.gson.JsonObject;

/**
 * The "WebSocket" source in an Event Stream. While the stream runs, it holds one connection open and
 * submits each message it receives to the stream. Text frames become String data and binary frames
 * become byte[] data. The URL, connection name, message type and receive time go along as metadata,
 * so handlers can use them, for example {@code {event.metadata.connectionName}}.
 */
public class WebSocketSource implements EventStreamSource {

    public static Factory createFactory(ConnectionManager connections) {
        return new Factory() {
            @Override
            public SourceDescriptor getDescriptor() {
                return new SourceDescriptor(
                    DaSocketModule.SOURCE_TYPE_ID,
                    DaSocketModule.SOURCE_NAME,
                    DaSocketModule.SOURCE_DESCRIPTION);
            }

            @Override
            public EventStreamSource create(EventStreamContext context, JsonObject config) {
                return new WebSocketSource(context, connections, WebSocketSourceConfig.fromJson(config));
            }
        };
    }

    private final EventStreamContext context;
    private final ConnectionManager connections;
    private final WebSocketSourceConfig config;
    private final String connectionName;

    WebSocketSource(EventStreamContext context, ConnectionManager connections, WebSocketSourceConfig config) {
        this.context = context;
        this.connections = connections;
        this.config = config;
        // If no name was given, fall back to the URL so scripts can still find it.
        this.connectionName = config.connectionName() == null || config.connectionName().isBlank()
            ? config.url()
            : config.connectionName().trim();
    }

    @Override
    public void onStartup(Subscriber subscriber) {
        context.logger().infof("Starting WebSocket source '%s' -> %s", connectionName, config.url());
        connections.open(connectionName, config, (connection, message) ->
            subscriber.submitEvent(toPayload(connection, message)));
    }

    @Override
    public void onShutdown() {
        context.logger().infof("Stopping WebSocket source '%s'", connectionName);
        connections.close(connectionName);
    }

    private static EventPayload toPayload(WsConnection connection, WsConnection.Message message) {
        Object data = message.isText() ? message.text() : message.binary();
        return EventPayload.builder(data)
            .withMetadata(md -> md
                .add("connectionName", connection.getName())
                .add("url", connection.getUri().toString())
                .add("messageType", message.isText() ? "text" : "binary")
                .add("receivedAt", message.receivedAtMillis()))
            .build();
    }
}
