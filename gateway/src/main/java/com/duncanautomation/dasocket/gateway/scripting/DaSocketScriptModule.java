package com.duncanautomation.dasocket.gateway.scripting;

import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import com.duncanautomation.dasocket.gateway.connection.ConnectionManager;
import com.duncanautomation.dasocket.gateway.connection.WsConnection;
import com.inductiveautomation.ignition.common.BundleUtil;
import com.inductiveautomation.ignition.common.script.hints.JythonElement;
import com.inductiveautomation.ignition.common.script.hints.ScriptArg;
import org.python.core.Py;

/**
 * The functions behind {@code system.dasocket.*}. They run in Gateway scope only: gateway event
 * scripts, tag change scripts, Perspective scripts and Event Stream handler scripts.
 *
 * <p>Scripts never own a socket here. They look up a connection that an Event Stream source opened,
 * so a script restart can't leak a thread or a socket.
 */
public class DaSocketScriptModule {

    static {
        // Registers DaSocketScriptModule.properties, which holds the autocomplete documentation.
        BundleUtil.get().addBundle(
            DaSocketScriptModule.class.getSimpleName(),
            DaSocketScriptModule.class.getClassLoader(),
            DaSocketScriptModule.class.getName().replace('.', '/'));
    }

    private static final long SEND_TIMEOUT_SEC = 10;

    private final ConnectionManager connections;

    public DaSocketScriptModule(ConnectionManager connections) {
        this.connections = connections;
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void send(@ScriptArg("connectionName") String connectionName,
                     @ScriptArg("message") String message) {
        await(find(connectionName).sendText(message));
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void sendBinary(@ScriptArg("connectionName") String connectionName,
                           @ScriptArg("data") byte[] data) {
        await(find(connectionName).sendBinary(data));
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String getStatus(@ScriptArg("connectionName") String connectionName) {
        return find(connectionName).getState().name();
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String getLastError(@ScriptArg("connectionName") String connectionName) {
        return find(connectionName).getLastError();
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public List<String> getConnectionNames() {
        return connections.names();
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void reconnect(@ScriptArg("connectionName") String connectionName) {
        find(connectionName).reconnect();
    }

    private WsConnection find(String name) {
        return connections.get(name).orElseThrow(() -> Py.ValueError(
            "No daSocket connection named '" + name + "'. Known connections: " + connections.names()));
    }

    private static void await(java.util.concurrent.CompletableFuture<Void> future) {
        try {
            future.get(SEND_TIMEOUT_SEC, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw Py.IOError("Interrupted while sending");
        } catch (ExecutionException e) {
            throw Py.IOError(e.getCause().getMessage());
        } catch (TimeoutException e) {
            throw Py.IOError("Timed out after " + SEND_TIMEOUT_SEC + " s waiting to send");
        }
    }
}
