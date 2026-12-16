package com.duncanautomation.dasocket;

import java.util.LinkedHashMap;
import java.util.Map;

import com.inductiveautomation.ignition.common.gson.JsonObject;

/**
 * Settings for one WebSocket source, as saved in the Event Stream resource.
 * The Designer editor writes this as JSON and the Gateway reads it back.
 *
 * @param connectionName   name that scripts use with system.dasocket.send(name, ...)
 * @param url              ws:// or wss:// address of the server
 * @param headers          extra HTTP headers for the opening handshake, one "Name: value" per line
 * @param sendOnOpen       optional text sent every time the connection opens (subscribe messages, etc.)
 * @param reconnectMinMs   first retry delay after a drop
 * @param reconnectMaxMs   retry delay doubles after each failure, up to this cap
 * @param pingIntervalSec  how often to ping the server to keep the socket alive (0 = never)
 */
public record WebSocketSourceConfig(
    String connectionName,
    String url,
    String headers,
    String sendOnOpen,
    long reconnectMinMs,
    long reconnectMaxMs,
    int pingIntervalSec
) {
    public static final long DEFAULT_RECONNECT_MIN_MS = 1_000;
    public static final long DEFAULT_RECONNECT_MAX_MS = 60_000;
    public static final int DEFAULT_PING_INTERVAL_SEC = 30;

    public static WebSocketSourceConfig defaultConfig() {
        return new WebSocketSourceConfig("", "ws://", "", "",
            DEFAULT_RECONNECT_MIN_MS, DEFAULT_RECONNECT_MAX_MS, DEFAULT_PING_INTERVAL_SEC);
    }

    public JsonObject toJson() {
        var json = new JsonObject();
        json.addProperty("connectionName", connectionName);
        json.addProperty("url", url);
        json.addProperty("headers", headers);
        json.addProperty("sendOnOpen", sendOnOpen);
        json.addProperty("reconnectMinMs", reconnectMinMs);
        json.addProperty("reconnectMaxMs", reconnectMaxMs);
        json.addProperty("pingIntervalSec", pingIntervalSec);
        return json;
    }

    public static WebSocketSourceConfig fromJson(JsonObject json) {
        var d = defaultConfig();
        if (json == null || json.isEmpty()) {
            return d;
        }
        return new WebSocketSourceConfig(
            string(json, "connectionName", d.connectionName()),
            string(json, "url", d.url()),
            string(json, "headers", d.headers()),
            string(json, "sendOnOpen", d.sendOnOpen()),
            json.has("reconnectMinMs") ? json.get("reconnectMinMs").getAsLong() : d.reconnectMinMs(),
            json.has("reconnectMaxMs") ? json.get("reconnectMaxMs").getAsLong() : d.reconnectMaxMs(),
            json.has("pingIntervalSec") ? json.get("pingIntervalSec").getAsInt() : d.pingIntervalSec()
        );
    }

    /** Parses the "Name: value" header lines into a map. Blank lines and lines without ':' are ignored. */
    public Map<String, String> headerMap() {
        Map<String, String> map = new LinkedHashMap<>();
        if (headers == null) {
            return map;
        }
        for (String line : headers.split("\\R")) {
            int colon = line.indexOf(':');
            if (colon > 0) {
                map.put(line.substring(0, colon).trim(), line.substring(colon + 1).trim());
            }
        }
        return map;
    }

    private static String string(JsonObject json, String key, String fallback) {
        return json.has(key) && !json.get(key).isJsonNull() ? json.get(key).getAsString() : fallback;
    }
}
