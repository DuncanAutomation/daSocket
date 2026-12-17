package com.duncanautomation.dasocket.scripting;

import java.util.List;

import com.inductiveautomation.ignition.common.rpc.RpcInterface;

/**
 * Everything system.dasocket can do. The Gateway implements this for real. The Designer gets a
 * stand-in ("proxy") from Ignition that forwards each call to the Gateway over RPC, because sockets
 * live only on the Gateway.
 */
@RpcInterface(packageId = "dasocket")
public interface DaSocketFunctions {

    /**
     * Opens a named connection, or keeps the existing one if a script already opened it with the same
     * settings. Waits up to 5 s for it to connect and returns its state (OPEN, CONNECTING, ...).
     * headers is "Name: value" lines; sendOnOpen is sent after each connect.
     */
    String open(String connectionName, String url, String headers, String sendOnOpen);

    void close(String connectionName);

    void send(String connectionName, String message);

    void sendBinary(String connectionName, byte[] data);

    String getStatus(String connectionName);

    String getLastError(String connectionName);

    List<String> getConnectionNames();

    void reconnect(String connectionName);

    /** Removes and returns up to max received text messages, oldest first. */
    List<String> readMessages(String connectionName, int max);
}
