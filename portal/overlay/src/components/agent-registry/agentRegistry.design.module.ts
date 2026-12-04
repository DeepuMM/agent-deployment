import { IInjector, IInjectorModule } from "@paperbits/common/injection";
import { AgentCatalogHandlers, AgentCatalogModelBinder } from "./agent-catalog";
import { AgentCatalogEditor, AgentCatalogViewModel, AgentCatalogViewModelBinder } from "./agent-catalog/ko";
import { AgentPageHandlers, AgentPageModelBinder } from "./agent-page";
import { AgentPageEditor, AgentPageViewModel, AgentPageViewModelBinder } from "./agent-page/ko";

/** Design time (the portal's editor): the two agent registry widgets can be placed on pages. */
export class AgentRegistryDesignModule implements IInjectorModule {
    public register(injector: IInjector): void {
        injector.bind("agentCatalog", AgentCatalogViewModel);
        injector.bind("agentCatalogEditor", AgentCatalogEditor);
        injector.bindToCollection("modelBinders", AgentCatalogModelBinder);
        injector.bindToCollection("viewModelBinders", AgentCatalogViewModelBinder);
        injector.bindToCollection("widgetHandlers", AgentCatalogHandlers);
        injector.bind("agentPage", AgentPageViewModel);
        injector.bind("agentPageEditor", AgentPageEditor);
        injector.bindToCollection("modelBinders", AgentPageModelBinder);
        injector.bindToCollection("viewModelBinders", AgentPageViewModelBinder);
        injector.bindToCollection("widgetHandlers", AgentPageHandlers);
    }
}
