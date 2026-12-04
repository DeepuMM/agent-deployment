import { IWidgetHandler, IWidgetOrder } from "@paperbits/common/editing";
import { defaultAgentPageUrl, widgetCategory, widgetDisplayName, widgetName } from "./constants";
import { AgentCatalogModel } from "./agentCatalogModel";

export class AgentCatalogHandlers implements IWidgetHandler {
    public async getWidgetOrder(): Promise<IWidgetOrder> {
        return {
            name: widgetName,
            category: widgetCategory,
            requires: [],
            displayName: widgetDisplayName,
            iconClass: "widget-icon widget-icon-component",
            createModel: async () => {
                const model = new AgentCatalogModel();
                model.agentPageUrl = defaultAgentPageUrl;
                return model;
            }
        };
    }
}
