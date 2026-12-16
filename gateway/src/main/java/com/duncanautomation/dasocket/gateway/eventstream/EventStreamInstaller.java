package com.duncanautomation.dasocket.gateway.eventstream;

import com.duncanautomation.dasocket.gateway.connection.ConnectionManager;
import com.inductiveautomation.eventstream.gateway.EventStreamManager;
import com.inductiveautomation.ignition.gateway.model.GatewayContext;

/**
 * Kept in its own class so the GatewayHook never touches Event Streams classes directly. If the
 * Event Streams module were missing, loading those classes would fail; this way only this class
 * would, and only when we call it. (Same pattern as Inductive Automation's SDK example.)
 */
public final class EventStreamInstaller {

    private EventStreamInstaller() {
    }

    public static void install(GatewayContext context, ConnectionManager connections) {
        EventStreamManager.get(context).getSourceRegistry().register(WebSocketSource.createFactory(connections));
    }
}
