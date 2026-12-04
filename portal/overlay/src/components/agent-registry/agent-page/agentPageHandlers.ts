import { IWidgetHandler } from "@paperbits/common/editing";
import { defaultCatalogUrl } from "./constants";
import { AgentPageModel } from "./agentPageModel";

/** Creates the widget's model when it is added to a page in the portal's editor. */
export class AgentPageHandlers implements IWidgetHandler<AgentPageModel> {
    public async getWidgetModel(): Promise<AgentPageModel> {
        const model = new AgentPageModel();
        model.catalogUrl = defaultCatalogUrl;
        return model;
    }
}
