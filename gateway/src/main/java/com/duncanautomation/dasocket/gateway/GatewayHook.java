package com.duncanautomation.dasocket.gateway;

import com.duncanautomation.dasocket.DaSocketModule;
import com.duncanautomation.dasocket.gateway.connection.ConnectionManager;
import com.duncanautomation.dasocket.gateway.eventstream.EventStreamInstaller;
import com.duncanautomation.dasocket.gateway.scripting.DaSocketScriptModule;
import com.inductiveautomation.ignition.common.licensing.LicenseState;
import com.inductiveautomation.ignition.common.script.ScriptManager;
import com.inductiveautomation.ignition.common.script.hints.PropertiesFileDocProvider;
import com.inductiveautomation.ignition.gateway.model.AbstractGatewayModuleHook;
import com.inductiveautomation.ignition.gateway.model.GatewayContext;
import com.inductiveautomation.ignition.gateway.model.ModuleState;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** Ignition calls this class when the module starts and stops on the Gateway. */
public class GatewayHook extends AbstractGatewayModuleHook {

    private final Logger logger = LoggerFactory.getLogger("daSocket");
    private final ConnectionManager connections = new ConnectionManager();

    @Override
    public void setup(GatewayContext context) {
        if (eventStreamsAvailable(context)) {
            EventStreamInstaller.install(context, connections);
            logger.info("Registered the WebSocket source with Event Streams");
        } else {
            logger.warn("The Event Streams module is not installed or not running, "
                + "so the WebSocket source is not available.");
        }
    }

    @Override
    public void startup(LicenseState activationState) {
    }

    @Override
    public void shutdown() {
        connections.shutdown();
    }

    @Override
    public void initializeScriptManager(ScriptManager manager) {
        super.initializeScriptManager(manager);
        manager.addScriptModule("system.dasocket", new DaSocketScriptModule(connections),
            new PropertiesFileDocProvider());
    }

    @Override
    public boolean isFreeModule() {
        return true;
    }

    private static boolean eventStreamsAvailable(GatewayContext context) {
        var module = context.getModuleManager().getModule(DaSocketModule.EVENT_STREAM_MODULE_ID);
        return module != null
            && (module.getState() == ModuleState.PENDING || module.getState() == ModuleState.ACTIVE);
    }
}
