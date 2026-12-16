package com.duncanautomation.dasocket.designer;

import com.duncanautomation.dasocket.DaSocketModule;
import com.inductiveautomation.eventstream.designer.api.EventStreamContext;
import com.inductiveautomation.eventstream.designer.api.source.EventStreamSourceDesignDelegate;
import com.inductiveautomation.eventstream.designer.api.source.SourceEditor;

/** Tells the Designer which editor panel to show for our source type. */
public class WebSocketSourceDesignDelegate implements EventStreamSourceDesignDelegate {

    @Override
    public SourceEditor getEditor(EventStreamContext context) {
        return new WebSocketSourceEditor();
    }

    @Override
    public String getType() {
        return DaSocketModule.SOURCE_TYPE_ID;
    }
}
