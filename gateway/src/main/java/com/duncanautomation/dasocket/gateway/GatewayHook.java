package com.duncanautomation.dasocket.gateway;

import com.duncanautomation.dasocket.DaSocketModule;
import com.duncanautomation.dasocket.gateway.connection.ConnectionManager;
import com.duncanautomation.dasocket.gateway.eventstream.EventStreamInstaller;
import com.duncanautomation.dasocket.gateway.scripting.GatewayDaSocketFunctions;
import com.duncanautomation.dasocket.scripting.DaSocketScriptModule;
import java.util.Optional;

import com.inductiveautomation.ignition.common.licensing.LicenseState;
import com.inductiveautomation.ignition.common.rpc.proto.ProtoRpcSerializer;
import com.inductiveautomation.ignition.common.script.ScriptManager;
import com.inductiveautomation.ignition.common.script.hints.PropertiesFileDocProvider;
import com.inductiveautomation.ignition.gateway.model.AbstractGatewayModuleHook;
import com.inductiveautomation.ignition.gateway.model.GatewayContext;
import com.inductiveautomation.ignition.gateway.model.ModuleState;
import com.inductiveautomation.ignition.gateway.rpc.GatewayRpcImplementation;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** Ignition calls this class when the module starts and stops on the Gateway. */
public class GatewayHook extends AbstractGatewayModuleHook {

    private final Logger logger = LoggerFactory.getLogger("daSocket");
    private final ConnectionManager connections = new ConnectionManager();
    private final GatewayDaSocketFunctions functions = new GatewayDaSocketFunctions(connections);

    @Override
    public void setup(GatewayContext context) {
        // Event Streams is optional. EventStreamInstaller is the only class here that touches Event
        // Streams, and it is loaded only if the module is present, so nothing breaks without it.
        if (!eventStreamsAvailable(context)) {
            logger.info("Event Streams is not installed, so the WebSocket Event Streams source is off. "
                + "The system.dasocket scripting functions still work.");
            return;
        }
        try {
            EventStreamInstaller.install(context, connections);
            logger.info("Registered the WebSocket source with Event Streams");
        } catch (LinkageError e) {
            // Safety net: Event Streams is listed but its classes could not be loaded.
            logger.warn("Could not register the WebSocket source with Event Streams.", e);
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
        manager.addScriptModule("system.dasocket", new DaSocketScriptModule(functions),
            new PropertiesFileDocProvider());
    }

    /** Lets the Designer's system.dasocket functions call the real ones here, over RPC. */
    @Override
    public Optional<GatewayRpcImplementation> getRpcImplementation() {
        return Optional.of(GatewayRpcImplementation.of(ProtoRpcSerializer.DEFAULT_INSTANCE, functions));
    }

    @Override
    public boolean isFreeModule() {
        return true;
    }

    /** Lets the module install and run on Ignition Maker Edition gateways. */
    @Override
    public boolean isMakerEditionCompatible() {
        return true;
    }

    private static boolean eventStreamsAvailable(GatewayContext context) {
        var module = context.getModuleManager().getModule(DaSocketModule.EVENT_STREAM_MODULE_ID);
        return module != null
            && (module.getState() == ModuleState.PENDING || module.getState() == ModuleState.ACTIVE);
    }
}
