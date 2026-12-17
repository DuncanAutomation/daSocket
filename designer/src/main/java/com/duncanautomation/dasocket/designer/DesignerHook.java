package com.duncanautomation.dasocket.designer;

import com.duncanautomation.dasocket.DaSocketModule;
import com.inductiveautomation.ignition.common.licensing.LicenseState;
import com.inductiveautomation.ignition.designer.model.AbstractDesignerModuleHook;
import com.inductiveautomation.ignition.designer.model.DesignerContext;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Ignition calls this class when the Designer opens. If the Event Streams module is installed, it adds
 * our source editor to the Event Streams workspace. This class must not mention any Event Streams class
 * itself: those only exist when Event Streams is installed, so all of that code lives in
 * {@link EventStreamDesignerInstaller}, which is loaded only after the check below passes.
 */
public class DesignerHook extends AbstractDesignerModuleHook {

    private final Logger logger = LoggerFactory.getLogger("daSocket");

    @Override
    public void startup(DesignerContext context, LicenseState activationState) throws Exception {
        super.startup(context, activationState);
        if (context.getModule(DaSocketModule.EVENT_STREAM_MODULE_ID) == null) {
            logger.info("Event Streams is not installed, so the WebSocket source editor is not added.");
            return;
        }
        try {
            EventStreamDesignerInstaller.install(context);
        } catch (LinkageError e) {
            // Safety net: Event Streams is listed but its classes could not be loaded.
            logger.warn("Could not add the WebSocket source editor to Event Streams.", e);
        }
    }
}
