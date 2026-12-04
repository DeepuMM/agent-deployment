import { ComponentFlow } from "@paperbits/common/components";
import { IInjector, IInjectorModule } from "@paperbits/common/injection";
import { IWidgetService } from "@paperbits/common/widgets";
import { KnockoutComponentBinder } from "@paperbits/core/ko/knockoutComponentBinder";
import { AgentCatalogHandlers, AgentCatalogModel, AgentCatalogModelBinder, widgetName as catalogName } from "./agent-catalog";
import { AgentCatalogEditor, AgentCatalogViewModel, AgentCatalogViewModelBinder } from "./agent-catalog/ko";
import { AgentPageHandlers, AgentPageModel, AgentPageModelBinder, widgetName as pageName } from "./agent-page";
import { AgentPageEditor, AgentPageViewModel, AgentPageViewModelBinder } from "./agent-page/ko";

const category = "Agent registry";

/** Design time (the portal's editor): the two agent registry widgets can be placed on pages. */
export class AgentRegistryDesignModule implements IInjectorModule {
    public register(injector: IInjector): void {
        injector.bind("agentCatalogEditor", AgentCatalogEditor);
        injector.bindSingleton("agentCatalogModelBinder", AgentCatalogModelBinder);
        injector.bindSingleton("agentCatalogViewModelBinder", AgentCatalogViewModelBinder);
        injector.bindSingleton("agentCatalogHandlers", AgentCatalogHandlers);
        injector.bind("agentPageEditor", AgentPageEditor);
        injector.bindSingleton("agentPageModelBinder", AgentPageModelBinder);
        injector.bindSingleton("agentPageViewModelBinder", AgentPageViewModelBinder);
        injector.bindSingleton("agentPageHandlers", AgentPageHandlers);

        const widgetService = injector.resolve<IWidgetService>("widgetService");

        widgetService.registerWidget(catalogName, {
            modelDefinition: AgentCatalogModel,
            componentBinder: KnockoutComponentBinder,
            componentDefinition: AgentCatalogViewModel,
            modelBinder: AgentCatalogModelBinder,
            viewModelBinder: AgentCatalogViewModelBinder,
            componentFlow: ComponentFlow.Block
        });
        widgetService.registerWidgetEditor(catalogName, {
            displayName: "Agent catalog",
            category: category,
            iconClass: "widget-icon widget-icon-component",
            componentBinder: KnockoutComponentBinder,
            componentDefinition: AgentCatalogEditor,
            handlerComponent: AgentCatalogHandlers
        });

        widgetService.registerWidget(pageName, {
            modelDefinition: AgentPageModel,
            componentBinder: KnockoutComponentBinder,
            componentDefinition: AgentPageViewModel,
            modelBinder: AgentPageModelBinder,
            viewModelBinder: AgentPageViewModelBinder,
            componentFlow: ComponentFlow.Block
        });
        widgetService.registerWidgetEditor(pageName, {
            displayName: "Agent page",
            category: category,
            iconClass: "widget-icon widget-icon-component",
            componentBinder: KnockoutComponentBinder,
            componentDefinition: AgentPageEditor,
            handlerComponent: AgentPageHandlers
        });
    }
}
