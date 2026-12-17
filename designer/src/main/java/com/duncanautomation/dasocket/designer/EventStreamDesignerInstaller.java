package com.duncanautomation.dasocket.designer;

import com.inductiveautomation.eventstream.designer.EventStreamDesignerHook;
import com.inductiveautomation.ignition.designer.model.DesignerContext;

/**
 * The only Designer class that touches Event Streams at startup. DesignerHook calls it only when the
 * Event Streams module is installed, so its Event Streams imports never load on a Designer without it.
 */
final class EventStreamDesignerInstaller {

    private EventStreamDesignerInstaller() {
    }

    static void install(DesignerContext context) {
        var hook = EventStreamDesignerHook.get(context);
        if (hook != null) {
            hook.getEventStreamManager().getSourceRegistry().register(new WebSocketSourceDesignDelegate());
        }
    }
}
