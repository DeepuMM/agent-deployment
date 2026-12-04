import { IInjector, IInjectorModule } from "@paperbits/common/injection";
import { AgentCatalogRuntime } from "./agent-catalog/ko/runtime/agent-catalog-runtime";
import { AgentPageRuntime } from "./agent-page/ko/runtime/agent-page-runtime";

/** Run time (the visitor's browser): the widgets read the registry API and render. */
export class AgentRegistryRuntimeModule implements IInjectorModule {
    public register(injector: IInjector): void {
        injector.bind("agentCatalogRuntime", AgentCatalogRuntime);
        injector.bind("agentPageRuntime", AgentPageRuntime);
    }
}
