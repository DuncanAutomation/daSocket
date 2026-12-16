package com.duncanautomation.dasocket.designer;

import com.duncanautomation.dasocket.DaSocketModule;
import com.inductiveautomation.eventstream.designer.EventStreamDesignerHook;
import com.inductiveautomation.ignition.common.licensing.LicenseState;
import com.inductiveautomation.ignition.designer.model.AbstractDesignerModuleHook;
import com.inductiveautomation.ignition.designer.model.DesignerContext;

/** Ignition calls this class when the Designer opens. It adds our editor to the Event Streams workspace. */
public class DesignerHook extends AbstractDesignerModuleHook {

    @Override
    public void startup(DesignerContext context, LicenseState activationState) throws Exception {
        super.startup(context, activationState);
        if (context.getModule(DaSocketModule.EVENT_STREAM_MODULE_ID) != null) {
            var hook = EventStreamDesignerHook.get(context);
            if (hook != null) {
                hook.getEventStreamManager().getSourceRegistry().register(new WebSocketSourceDesignDelegate());
            }
        }
    }
}
