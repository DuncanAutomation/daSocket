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

    /** Longest wait open() accepts. The Designer's RPC timeout is set above this. */
    int MAX_OPEN_TIMEOUT_MS = 60_000;

    /**
     * Opens a named connection, or reuses one a script already opened with the same settings, and
     * waits up to timeoutMs for it to connect. Returns "OPEN", or "FAILED: reason" after closing and
     * removing the connection, so a later open() with that name starts clean.
     * headers is "Name: value" lines; sendOnOpen is sent after each connect.
     */
    String open(String connectionName, String url, String headers, String sendOnOpen, int timeoutMs);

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
