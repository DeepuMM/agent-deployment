import * as ko from "knockout";
import template from "./agent-page-runtime.html";
import { HttpClient } from "@paperbits/common/http";
import { Component, OnMounted, Param, RuntimeComponent } from "@paperbits/common/ko/decorators";
import { defaultCatalogUrl, widgetRuntimeSelector } from "../../constants";
import { ensureRegistryStyles } from "../../../registryStyles";
import { Agent, EvaluationRun, percent, RegistryClient } from "../../../registryClient";

interface EvaluationView {
    title: string;
    run: EvaluationRun;
    rows: { name: string; rate: string }[];
}

@RuntimeComponent({
    selector: widgetRuntimeSelector
})
@Component({
    selector: widgetRuntimeSelector,
    template: template
})
export class AgentPageRuntime {
    public readonly working: ko.Observable<boolean>;
    public readonly error: ko.Observable<string>;
    public readonly agent: ko.Observable<Agent>;
    public readonly docs: ko.Observable<string>;
    public readonly evaluations: ko.ObservableArray<EvaluationView>;

    @Param()
    public readonly catalogUrl: ko.Observable<string>;

    constructor(private readonly httpClient: HttpClient) {
        this.working = ko.observable(true);
        this.error = ko.observable();
        this.agent = ko.observable();
        this.docs = ko.observable("");
        this.evaluations = ko.observableArray([]);
        this.catalogUrl = ko.observable(defaultCatalogUrl);
    }

    @OnMounted()
    public async initialize(): Promise<void> {
        ensureRegistryStyles();
        const name = new URLSearchParams(window.location.search).get("name");
        try {
            if (!name) {
                this.error("No agent selected: open this page from the agent catalog.");
                return;
            }
            const client = new RegistryClient(this.httpClient);
            const agent = (await client.registry()).agents.find(a => a.name === name);
            if (!agent) {
                this.error(`No agent named "${name}" in the registry.`);
                return;
            }
            const view = (title: string, run?: EvaluationRun): EvaluationView[] => run ? [{
                title, run, rows: Object.keys(run.pass_rates || {}).sort()
                    .map(k => ({ name: k, rate: percent(run.pass_rates[k]) }))
            }] : [];
            this.evaluations([
                ...view("Latest release or nightly evaluation (golden set)", agent.evaluation?.gate),
                ...view("Latest live evaluation (production answers)", agent.evaluation?.live)
            ]);
            this.agent(agent);
            this.docs(await client.docs(agent));
        }
        catch (error) {
            this.error(`The agent registry could not be loaded: ${error?.message || error}`);
        }
        finally {
            this.working(false);
        }
    }
}
