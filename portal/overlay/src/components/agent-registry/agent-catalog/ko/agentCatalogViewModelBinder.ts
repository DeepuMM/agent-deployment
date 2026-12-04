import { Bag } from "@paperbits/common";
import { ComponentFlow, IWidgetBinding } from "@paperbits/common/editing";
import { EventManager, Events } from "@paperbits/common/events";
import { ViewModelBinder } from "@paperbits/common/widgets";
import { widgetDisplayName, widgetEditorSelector, widgetName } from "../constants";
import { AgentCatalogModel } from "../agentCatalogModel";
import { AgentCatalogViewModel } from "./agentCatalogViewModel";

export class AgentCatalogViewModelBinder implements ViewModelBinder<AgentCatalogModel, AgentCatalogViewModel> {
    constructor(private readonly eventManager: EventManager) { }

    public async updateViewModel(model: AgentCatalogModel, viewModel: AgentCatalogViewModel): Promise<void> {
        viewModel.runtimeConfig(JSON.stringify({ agentPageUrl: model.agentPageUrl }));
    }

    public async modelToViewModel(model: AgentCatalogModel, viewModel?: AgentCatalogViewModel, bindingContext?: Bag<any>): Promise<AgentCatalogViewModel> {
        if (!viewModel) {
            viewModel = new AgentCatalogViewModel();
            const binding: IWidgetBinding<AgentCatalogModel, AgentCatalogViewModel> = {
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

    public canHandleModel(model: AgentCatalogModel): boolean {
        return model instanceof AgentCatalogModel;
    }
}
