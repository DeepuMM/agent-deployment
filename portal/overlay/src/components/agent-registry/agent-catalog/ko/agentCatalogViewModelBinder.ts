import { ViewModelBinder, WidgetState } from "@paperbits/common/widgets";
import { AgentCatalogModel } from "../agentCatalogModel";
import { AgentCatalogViewModel } from "./agentCatalogViewModel";

/** Passes the widget's settings to its runtime component (as a JSON params attribute). */
export class AgentCatalogViewModelBinder implements ViewModelBinder<AgentCatalogModel, AgentCatalogViewModel> {
    public stateToInstance(state: WidgetState, componentInstance: AgentCatalogViewModel): void {
        componentInstance.runtimeConfig(state.runtimeConfig);
    }

    public async modelToState(model: AgentCatalogModel, state: WidgetState): Promise<void> {
        state.runtimeConfig = JSON.stringify({ agentPageUrl: model.agentPageUrl });
    }
}
