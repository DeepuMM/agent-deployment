import { IWidgetHandler, IWidgetOrder } from "@paperbits/common/editing";
import { defaultCatalogUrl, widgetCategory, widgetDisplayName, widgetName } from "./constants";
import { AgentPageModel } from "./agentPageModel";

export class AgentPageHandlers implements IWidgetHandler {
    public async getWidgetOrder(): Promise<IWidgetOrder> {
        return {
            name: widgetName,
            category: widgetCategory,
            requires: [],
            displayName: widgetDisplayName,
            iconClass: "widget-icon widget-icon-component",
            createModel: async () => {
                const model = new AgentPageModel();
                model.catalogUrl = defaultCatalogUrl;
                return model;
            }
        };
    }
}
