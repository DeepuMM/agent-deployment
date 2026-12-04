import { IInjector, IInjectorModule } from "@paperbits/common/injection";
import { AgentCatalogModelBinder } from "./agent-catalog";
import { AgentCatalogViewModel, AgentCatalogViewModelBinder } from "./agent-catalog/ko";
import { AgentPageModelBinder } from "./agent-page";
import { AgentPageViewModel, AgentPageViewModelBinder } from "./agent-page/ko";

/** Publish time: the widgets' placeholders are rendered into the static pages. */
export class AgentRegistryPublishModule implements IInjectorModule {
    public register(injector: IInjector): void {
        injector.bind("agentCatalog", AgentCatalogViewModel);
        injector.bindToCollection("modelBinders", AgentCatalogModelBinder);
        injector.bindToCollection("viewModelBinders", AgentCatalogViewModelBinder);
        injector.bind("agentPage", AgentPageViewModel);
        injector.bindToCollection("modelBinders", AgentPageModelBinder);
        injector.bindToCollection("viewModelBinders", AgentPageViewModelBinder);
    }
}
