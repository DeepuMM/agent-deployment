import { Contract } from "@paperbits/common";
import { IModelBinder } from "@paperbits/common/editing";
import { defaultCatalogUrl, widgetName } from "./constants";
import { AgentPageContract } from "./agentPageContract";
import { AgentPageModel } from "./agentPageModel";

export class AgentPageModelBinder implements IModelBinder<AgentPageModel> {
    public canHandleContract(contract: Contract): boolean {
        return contract.type === widgetName;
    }

    public canHandleModel(model: unknown): boolean {
        return model instanceof AgentPageModel;
    }

    public async contractToModel(contract: AgentPageContract): Promise<AgentPageModel> {
        const model = new AgentPageModel();
        model.catalogUrl = contract.catalogUrl || defaultCatalogUrl;
        return model;
    }

    public modelToContract(model: AgentPageModel): Contract {
        const contract: AgentPageContract = { type: widgetName, catalogUrl: model.catalogUrl };
        return contract;
    }
}
