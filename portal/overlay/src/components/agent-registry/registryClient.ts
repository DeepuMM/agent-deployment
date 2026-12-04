import { HttpClient, HttpRequest } from "@paperbits/common/http";

/** Base path of the registry API on the portal's own site (the Static Web App's linked backend, behind its sign-in). */
export const registryApi = "/api/registry";

export interface Invoke {
    gateway?: { role: string; any_of: string[]; app_id: string; token_scope: string; granted_by: string };
    foundry?: { role: string; scope: string; token_scope: string; granted_by: string };
}

export interface EvaluationRun {
    date: string;
    agent_version?: string;
    mode?: string;
    pass_rates: { [evaluator: string]: number };
    items?: number;
    report?: string;
}

export interface Agent {
    name: string;
    display_name: string;
    description: string;
    project: { name: string; display_name: string; owner: string };
    owner: string;
    kind: string;
    model?: string;
    tools: { tool: string; allowed_tools: string[] }[];
    toolboxes: string[];
    endpoint: string;
    access: string;
    invoke: Invoke;
    api_reference: string;
    limits: { rate_limit_per_minute: number; quota_per_day: number };
    version?: string;
    status: string;
    evaluation: { gate?: EvaluationRun; live?: EvaluationRun };
    docs: string;
    deployed: { commit: string; run?: string; time: string };
}

export interface Registry {
    schema: number;
    environment: string;
    gateway: string;
    generated: string;
    projects: string[];
    agents: Agent[];
}

/** Reads the registry the agent pipeline publishes (agents.json and each agent's docs). */
export class RegistryClient {
    constructor(private readonly httpClient: HttpClient) { }

    public async registry(): Promise<Registry> {
        const request: HttpRequest = { url: `${registryApi}/agents.json`, method: "GET" };
        const response = await this.httpClient.send<Registry>(request);
        if (response.statusCode !== 200) {
            throw new Error(`Registry not available (HTTP ${response.statusCode})`);
        }
        return response.toObject();
    }

    public async docs(agent: Agent): Promise<string> {
        const request: HttpRequest = { url: `${registryApi}/docs/${encodeURIComponent(agent.name)}`, method: "GET" };
        const response = await this.httpClient.send<string>(request);
        return response.statusCode === 200 ? response.toText() : "";
    }
}

export function percent(rate: number): string {
    return `${Math.round(rate * 100)}%`;
}
