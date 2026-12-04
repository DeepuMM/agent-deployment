import { IWidgetHandler } from "@paperbits/common/editing";
import { defaultAgentPageUrl } from "./constants";
import { AgentCatalogModel } from "./agentCatalogModel";

/** Creates the widget's model when it is added to a page in the portal's editor. */
export class AgentCatalogHandlers implements IWidgetHandler<AgentCatalogModel> {
    public async getWidgetModel(): Promise<AgentCatalogModel> {
        const model = new AgentCatalogModel();
        model.agentPageUrl = defaultAgentPageUrl;
        return model;
    }
}
