import * as ko from "knockout";
import template from "./agentPageEditorView.html";
import { Component, Event, OnMounted, Param } from "@paperbits/common/ko/decorators";
import { WidgetEditor } from "@paperbits/common/widgets";
import { widgetEditorSelector } from "../constants";
import { AgentPageModel } from "../agentPageModel";

@Component({
    selector: widgetEditorSelector,
    template: template
})
export class AgentPageEditor implements WidgetEditor<AgentPageModel> {
    public readonly catalogUrl: ko.Observable<string>;

    constructor() {
        this.catalogUrl = ko.observable();
        this.applyChanges = this.applyChanges.bind(this);
    }

    @Param()
    public model: AgentPageModel;

    @Event()
    public onChange: (model: AgentPageModel) => void;

    @OnMounted()
    public async initialize(): Promise<void> {
        this.catalogUrl(this.model.catalogUrl);
        this.catalogUrl.subscribe(this.applyChanges);
    }

    private applyChanges(): void {
        this.model.catalogUrl = this.catalogUrl();
        this.onChange(this.model);
    }
}
