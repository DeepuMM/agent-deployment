import * as ko from "knockout";
import template from "./agent-catalog-runtime.html";
import { HttpClient } from "@paperbits/common/http";
import { Component, OnMounted, Param, RuntimeComponent } from "@paperbits/common/ko/decorators";
import { defaultAgentPageUrl, widgetRuntimeSelector } from "../../constants";
import { ensureRegistryStyles } from "../../../registryStyles";
import { Agent, RegistryClient } from "../../../registryClient";

@RuntimeComponent({
    selector: widgetRuntimeSelector
})
@Component({
    selector: widgetRuntimeSelector,
    template: template
})
export class AgentCatalogRuntime {
    public readonly working: ko.Observable<boolean>;
    public readonly error: ko.Observable<string>;
    public readonly agents: ko.ObservableArray<Agent>;
    public readonly environment: ko.Observable<string>;
    public readonly generated: ko.Observable<string>;
    public readonly search: ko.Observable<string>;
    public readonly project: ko.Observable<string>;
    public readonly owner: ko.Observable<string>;
    public readonly model: ko.Observable<string>;
    public readonly status: ko.Observable<string>;
    public readonly projects: ko.Computed<string[]>;
    public readonly owners: ko.Computed<string[]>;
    public readonly models: ko.Computed<string[]>;
    public readonly statuses: ko.Computed<string[]>;
    public readonly shown: ko.Computed<Agent[]>;

    @Param()
    public readonly agentPageUrl: ko.Observable<string>;

    constructor(private readonly httpClient: HttpClient) {
        this.working = ko.observable(true);
        this.error = ko.observable();
        this.agents = ko.observableArray([]);
        this.environment = ko.observable();
        this.generated = ko.observable();
        this.search = ko.observable("");
        this.project = ko.observable();
        this.owner = ko.observable();
        this.model = ko.observable();
        this.status = ko.observable();
        this.agentPageUrl = ko.observable(defaultAgentPageUrl);
        const distinct = (pick: (a: Agent) => string) =>
            ko.computed(() => Array.from(new Set(this.agents().map(pick).filter(x => !!x))).sort());
        this.projects = distinct(a => a.project.display_name);
        this.owners = distinct(a => a.owner);
        this.models = distinct(a => a.model);
        this.statuses = distinct(a => a.status);
        this.shown = ko.computed(() => {
            const text = (this.search() || "").trim().toLowerCase();
            return this.agents().filter(a =>
                (!text || [a.name, a.display_name, a.description, a.owner, a.project.display_name]
                    .some(x => (x || "").toLowerCase().includes(text)))
                && (!this.project() || a.project.display_name === this.project())
                && (!this.owner() || a.owner === this.owner())
                && (!this.model() || a.model === this.model())
                && (!this.status() || a.status === this.status()));
        });
    }

    @OnMounted()
    public async initialize(): Promise<void> {
        ensureRegistryStyles();
        try {
            const registry = await new RegistryClient(this.httpClient).registry();
            this.agents(registry.agents);
            this.environment(registry.environment);
            this.generated(registry.generated);
        }
        catch (error) {
            this.error(`The agent registry could not be loaded: ${error?.message || error}`);
        }
        finally {
            this.working(false);
        }
    }

    public pageUrl(agent: Agent): string {
        const base = ko.unwrap(this.agentPageUrl) || defaultAgentPageUrl;
        return `${base}?name=${encodeURIComponent(agent.name)}`;
    }
}
