import { ComponentFlow } from "@paperbits/common/components";
import { IInjector, IInjectorModule } from "@paperbits/common/injection";
import { IWidgetService } from "@paperbits/common/widgets";
import { KnockoutComponentBinder } from "@paperbits/core/ko/knockoutComponentBinder";
import { AgentCatalogModel, AgentCatalogModelBinder, widgetName as catalogName } from "./agent-catalog";
import { AgentCatalogViewModel, AgentCatalogViewModelBinder } from "./agent-catalog/ko";
import { AgentPageModel, AgentPageModelBinder, widgetName as pageName } from "./agent-page";
import { AgentPageViewModel, AgentPageViewModelBinder } from "./agent-page/ko";

/** Publish time: the widgets' placeholders are rendered into the static pages. */
export class AgentRegistryPublishModule implements IInjectorModule {
    public register(injector: IInjector): void {
        injector.bindSingleton("agentCatalogModelBinder", AgentCatalogModelBinder);
        injector.bindSingleton("agentCatalogViewModelBinder", AgentCatalogViewModelBinder);
        injector.bindSingleton("agentPageModelBinder", AgentPageModelBinder);
        injector.bindSingleton("agentPageViewModelBinder", AgentPageViewModelBinder);

        const widgetService = injector.resolve<IWidgetService>("widgetService");

        widgetService.registerWidget(catalogName, {
            modelDefinition: AgentCatalogModel,
            componentBinder: KnockoutComponentBinder,
            componentDefinition: AgentCatalogViewModel,
            modelBinder: AgentCatalogModelBinder,
            viewModelBinder: AgentCatalogViewModelBinder,
            componentFlow: ComponentFlow.Block
        });
        widgetService.registerWidget(pageName, {
            modelDefinition: AgentPageModel,
            componentBinder: KnockoutComponentBinder,
            componentDefinition: AgentPageViewModel,
            modelBinder: AgentPageModelBinder,
            viewModelBinder: AgentPageViewModelBinder,
            componentFlow: ComponentFlow.Block
        });
    }
}
