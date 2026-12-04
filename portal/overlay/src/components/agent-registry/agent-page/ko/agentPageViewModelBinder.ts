import { ViewModelBinder, WidgetState } from "@paperbits/common/widgets";
import { AgentPageModel } from "../agentPageModel";
import { AgentPageViewModel } from "./agentPageViewModel";

/** Passes the widget's settings to its runtime component (as a JSON params attribute). */
export class AgentPageViewModelBinder implements ViewModelBinder<AgentPageModel, AgentPageViewModel> {
    public stateToInstance(state: WidgetState, componentInstance: AgentPageViewModel): void {
        componentInstance.runtimeConfig(state.runtimeConfig);
    }

    public async modelToState(model: AgentPageModel, state: WidgetState): Promise<void> {
        state.runtimeConfig = JSON.stringify({ catalogUrl: model.catalogUrl });
    }
}
