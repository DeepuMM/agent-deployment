/** The agent registry as published by agent-deploy (scripts/agent_registry.py): one file per project, read through
 *  the gateway's agent-registry API, which admits signed-in developer portal users only. */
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
    invoke: {
        gateway?: { role: string; any_of: string[]; token_scope: string; granted_by: string };
        foundry?: { role: string; scope: string; token_scope: string; granted_by: string };
    };
    api_reference: string;
    limits: { rate_limit_per_minute: number; quota_per_day: number };
    version?: string;
    status: string;
    evaluation: { gate?: EvaluationRun; live?: EvaluationRun };
    deployed: { commit: string; run?: string; time: string };
}

export interface EvaluationRun {
    date: string;
    agent_version?: string;
    pass_rates: { [evaluator: string]: number };
    items?: number;
    report?: string;
}

export class RegistryClient {
    constructor(private readonly base: string, private readonly token?: string) { }

    private async get(path: string): Promise<Response> {
        const response = await fetch(`${this.base}${path}`, { headers: this.token ? { Authorization: this.token } : {} });
        if (response.status === 401) {
            throw new Error("Sign in to the developer portal to see the agent registry.");
        }
        if (!response.ok) {
            throw new Error(`The agent registry is not available (HTTP ${response.status}).`);
        }
        return response;
    }

    /** Every agent of every project: the container listing, then each project's file. */
    public async agents(): Promise<Agent[]> {
        const listing = new DOMParser().parseFromString(await (await this.get("/projects")).text(), "application/xml");
        const files = Array.from(listing.getElementsByTagName("Name"))
            .map(n => n.textContent || "")
            .filter(n => /^projects\/[a-z0-9-]+\.json$/.test(n))
            .map(n => n.substring("projects/".length));
        const projects = await Promise.all(files.map(async f => (await this.get(`/projects/${f}`)).json()));
        return projects.flatMap(p => p.agents as Agent[])
            .sort((a, b) => (a.project.name + a.name).localeCompare(b.project.name + b.name));
    }

    public async docs(agent: string): Promise<string> {
        try {
            return await (await this.get(`/docs/${encodeURIComponent(agent)}`)).text();
        }
        catch {
            return "";
        }
    }
}
