package com.duncanautomation.dasocket;

/** Identifiers shared by the Gateway and Designer halves of the module. */
public final class DaSocketModule {
    public static final String MODULE_ID = "com.duncanautomation.dasocket";
    public static final String MODULE_NAME = "daSocket";

    /** The Event Streams module we plug a source into. */
    public static final String EVENT_STREAM_MODULE_ID = "com.inductiveautomation.eventstream";

    /** Type id of our Event Streams source. Gateway and Designer must agree on it. */
    public static final String SOURCE_TYPE_ID = MODULE_ID + ".websocket-source";
    public static final String SOURCE_NAME = "WebSocket";
    public static final String SOURCE_DESCRIPTION =
        "Connects to a WebSocket server as a client and emits every message it receives.";

    private DaSocketModule() {
    }
}
