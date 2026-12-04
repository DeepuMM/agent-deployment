import { Bag } from "@paperbits/common";
import { ComponentFlow, IWidgetBinding } from "@paperbits/common/editing";
import { EventManager, Events } from "@paperbits/common/events";
import { ViewModelBinder } from "@paperbits/common/widgets";
import { widgetDisplayName, widgetEditorSelector, widgetName } from "../constants";
import { AgentPageModel } from "../agentPageModel";
import { AgentPageViewModel } from "./agentPageViewModel";

export class AgentPageViewModelBinder implements ViewModelBinder<AgentPageModel, AgentPageViewModel> {
    constructor(private readonly eventManager: EventManager) { }

    public async updateViewModel(model: AgentPageModel, viewModel: AgentPageViewModel): Promise<void> {
        viewModel.runtimeConfig(JSON.stringify({ catalogUrl: model.catalogUrl }));
    }

    public async modelToViewModel(model: AgentPageModel, viewModel?: AgentPageViewModel, bindingContext?: Bag<any>): Promise<AgentPageViewModel> {
        if (!viewModel) {
            viewModel = new AgentPageViewModel();
            const binding: IWidgetBinding<AgentPageModel, AgentPageViewModel> = {
                name: widgetName,
                displayName: widgetDisplayName,
                layer: bindingContext?.layer,
                model: model,
                flow: ComponentFlow.Block,
                editor: widgetEditorSelector,
                draggable: true,
                applyChanges: async () => {
                    await this.updateViewModel(model, viewModel);
                    this.eventManager.dispatchEvent(Events.ContentUpdate);
                }
            };
            viewModel["widgetBinding"] = binding;
        }
        await this.updateViewModel(model, viewModel);
        return viewModel;
    }

    public canHandleModel(model: AgentPageModel): boolean {
        return model instanceof AgentPageModel;
    }
}
