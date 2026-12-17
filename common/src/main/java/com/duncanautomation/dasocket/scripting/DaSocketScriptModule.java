package com.duncanautomation.dasocket.scripting;

import java.util.List;

import com.inductiveautomation.ignition.common.BundleUtil;
import com.inductiveautomation.ignition.common.script.hints.JythonElement;
import com.inductiveautomation.ignition.common.script.hints.ScriptArg;

/**
 * The functions behind {@code system.dasocket.*}, shared by the Gateway and the Designer. Each one
 * passes the call to a {@link DaSocketFunctions}: the real one on the Gateway, or the RPC stand-in
 * in the Designer. hello() is answered right here, so it works even if nothing else does.
 */
public class DaSocketScriptModule {

    static {
        // Registers DaSocketScriptModule.properties, which holds the autocomplete documentation.
        BundleUtil.get().addBundle(
            DaSocketScriptModule.class.getSimpleName(),
            DaSocketScriptModule.class.getClassLoader(),
            DaSocketScriptModule.class.getName().replace('.', '/'));
    }

    private static final int DEFAULT_READ_MAX = 100;
    private static final int DEFAULT_OPEN_TIMEOUT_MS = 5_000;

    private final DaSocketFunctions functions;

    public DaSocketScriptModule(DaSocketFunctions functions) {
        this.functions = functions;
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String hello() {
        return "Hello World";
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String open(@ScriptArg("connectionName") String connectionName,
                       @ScriptArg("url") String url) {
        return functions.open(connectionName, url, "", "", DEFAULT_OPEN_TIMEOUT_MS);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String open(@ScriptArg("connectionName") String connectionName,
                       @ScriptArg("url") String url,
                       @ScriptArg("timeoutMs") int timeoutMs) {
        return functions.open(connectionName, url, "", "", timeoutMs);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String open(@ScriptArg("connectionName") String connectionName,
                       @ScriptArg("url") String url,
                       @ScriptArg("headers") String headers,
                       @ScriptArg("sendOnOpen") String sendOnOpen) {
        return functions.open(connectionName, url, headers, sendOnOpen, DEFAULT_OPEN_TIMEOUT_MS);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String open(@ScriptArg("connectionName") String connectionName,
                       @ScriptArg("url") String url,
                       @ScriptArg("headers") String headers,
                       @ScriptArg("sendOnOpen") String sendOnOpen,
                       @ScriptArg("timeoutMs") int timeoutMs) {
        return functions.open(connectionName, url, headers, sendOnOpen, timeoutMs);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void close(@ScriptArg("connectionName") String connectionName) {
        functions.close(connectionName);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void send(@ScriptArg("connectionName") String connectionName,
                     @ScriptArg("message") String message) {
        functions.send(connectionName, message);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void sendBinary(@ScriptArg("connectionName") String connectionName,
                           @ScriptArg("data") byte[] data) {
        functions.sendBinary(connectionName, data);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String getStatus(@ScriptArg("connectionName") String connectionName) {
        return functions.getStatus(connectionName);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public String getLastError(@ScriptArg("connectionName") String connectionName) {
        return functions.getLastError(connectionName);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public List<String> getConnectionNames() {
        return functions.getConnectionNames();
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public void reconnect(@ScriptArg("connectionName") String connectionName) {
        functions.reconnect(connectionName);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public List<String> readMessages(@ScriptArg("connectionName") String connectionName) {
        return functions.readMessages(connectionName, DEFAULT_READ_MAX);
    }

    @JythonElement(docBundlePrefix = "DaSocketScriptModule")
    public List<String> readMessages(@ScriptArg("connectionName") String connectionName,
                                     @ScriptArg("max") int max) {
        return functions.readMessages(connectionName, max);
    }
}
