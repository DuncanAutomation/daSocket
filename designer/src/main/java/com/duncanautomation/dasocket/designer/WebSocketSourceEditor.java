package com.duncanautomation.dasocket.designer;

import javax.swing.JLabel;
import javax.swing.JScrollPane;
import javax.swing.JTextArea;
import javax.swing.JTextField;

import com.duncanautomation.dasocket.WebSocketSourceConfig;
import com.inductiveautomation.eventstream.designer.api.EventStreamContext;
import com.inductiveautomation.eventstream.designer.api.source.SourceEditor;
import com.inductiveautomation.ignition.common.gson.JsonObject;
import net.miginfocom.swing.MigLayout;

/** The settings panel shown in the Designer when the WebSocket source is selected. Both methods run on the Swing thread. */
public class WebSocketSourceEditor extends SourceEditor {

    private final JTextField connectionName = new JTextField();
    private final JTextField url = new JTextField();
    private final JTextArea headers = new JTextArea(3, 40);
    private final JTextArea sendOnOpen = new JTextArea(3, 40);
    private final JTextField reconnectMinMs = new JTextField();
    private final JTextField reconnectMaxMs = new JTextField();
    private final JTextField pingIntervalSec = new JTextField();

    public WebSocketSourceEditor() {
        setLayout(new MigLayout("ins 0, fillx, gapy 4, wrap 1", "[fill, grow]", ""));
        add(new JLabel("Connection Name (used by system.dasocket.send)"));
        add(connectionName, "width 20:400:400, wrap 12");
        add(new JLabel("URL (ws:// or wss://)"));
        add(url, "width 20:400:400, wrap 12");
        add(new JLabel("Headers (one 'Name: value' per line, e.g. Authorization: Bearer ...)"));
        add(new JScrollPane(headers), "width 20:400:400, wrap 12");
        add(new JLabel("Message to Send on Connect (optional)"));
        add(new JScrollPane(sendOnOpen), "width 20:400:400, wrap 12");
        add(new JLabel("Reconnect Delay Min (ms)"));
        add(reconnectMinMs, "width 20:150:150, wrap 12");
        add(new JLabel("Reconnect Delay Max (ms)"));
        add(reconnectMaxMs, "width 20:150:150, wrap 12");
        add(new JLabel("Ping Interval (seconds, 0 = off)"));
        add(pingIntervalSec, "width 20:150:150, wrap 12");
    }

    @Override
    public void initialize(EventStreamContext context, JsonObject json) {
        WebSocketSourceConfig config = WebSocketSourceConfig.fromJson(json);
        connectionName.setText(config.connectionName());
        url.setText(config.url());
        headers.setText(config.headers());
        sendOnOpen.setText(config.sendOnOpen());
        reconnectMinMs.setText(Long.toString(config.reconnectMinMs()));
        reconnectMaxMs.setText(Long.toString(config.reconnectMaxMs()));
        pingIntervalSec.setText(Integer.toString(config.pingIntervalSec()));
    }

    @Override
    public JsonObject getConfig() {
        return new WebSocketSourceConfig(
            connectionName.getText().trim(),
            url.getText().trim(),
            headers.getText(),
            sendOnOpen.getText(),
            parseLong(reconnectMinMs.getText(), WebSocketSourceConfig.DEFAULT_RECONNECT_MIN_MS),
            parseLong(reconnectMaxMs.getText(), WebSocketSourceConfig.DEFAULT_RECONNECT_MAX_MS),
            (int) parseLong(pingIntervalSec.getText(), WebSocketSourceConfig.DEFAULT_PING_INTERVAL_SEC)
        ).toJson();
    }

    private static long parseLong(String text, long fallback) {
        try {
            return Long.parseLong(text.trim());
        } catch (NumberFormatException e) {
            return fallback;
        }
    }
}
