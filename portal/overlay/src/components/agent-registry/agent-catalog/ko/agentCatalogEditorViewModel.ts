import * as ko from "knockout";
import template from "./agentCatalogEditorView.html";
import { Component, Event, OnMounted, Param } from "@paperbits/common/ko/decorators";
import { WidgetEditor } from "@paperbits/common/widgets";
import { widgetEditorSelector } from "../constants";
import { AgentCatalogModel } from "../agentCatalogModel";

@Component({
    selector: widgetEditorSelector,
    template: template
})
export class AgentCatalogEditor implements WidgetEditor<AgentCatalogModel> {
    public readonly agentPageUrl: ko.Observable<string>;

    constructor() {
        this.agentPageUrl = ko.observable();
        this.applyChanges = this.applyChanges.bind(this);
    }

    @Param()
    public model: AgentCatalogModel;

    @Event()
    public onChange: (model: AgentCatalogModel) => void;

    @OnMounted()
    public async initialize(): Promise<void> {
        this.agentPageUrl(this.model.agentPageUrl);
        this.agentPageUrl.subscribe(this.applyChanges);
    }

    private applyChanges(): void {
        this.model.agentPageUrl = this.agentPageUrl();
        this.onChange(this.model);
    }
}
