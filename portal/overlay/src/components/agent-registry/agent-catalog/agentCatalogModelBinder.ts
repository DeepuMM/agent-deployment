import { Contract } from "@paperbits/common";
import { IModelBinder } from "@paperbits/common/editing";
import { defaultAgentPageUrl, widgetName } from "./constants";
import { AgentCatalogContract } from "./agentCatalogContract";
import { AgentCatalogModel } from "./agentCatalogModel";

export class AgentCatalogModelBinder implements IModelBinder<AgentCatalogModel> {
    public canHandleContract(contract: Contract): boolean {
        return contract.type === widgetName;
    }

    public canHandleModel(model: unknown): boolean {
        return model instanceof AgentCatalogModel;
    }

    public async contractToModel(contract: AgentCatalogContract): Promise<AgentCatalogModel> {
        const model = new AgentCatalogModel();
        model.agentPageUrl = contract.agentPageUrl || defaultAgentPageUrl;
        return model;
    }

    public modelToContract(model: AgentCatalogModel): Contract {
        const contract: AgentCatalogContract = { type: widgetName, agentPageUrl: model.agentPageUrl };
        return contract;
    }
}
