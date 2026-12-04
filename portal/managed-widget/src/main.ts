import { askForSecrets, getValues } from "@azure/api-management-custom-widgets-tools";
import { Agent, EvaluationRun, RegistryClient } from "./registry";
import { valuesDefault } from "./values";

// Every value from the registry is inserted as text (textContent), never as HTML.
type Child = Node | string | null | undefined | false;

function el(tag: string, attrs: Record<string, string> = {}, ...children: Child[]): HTMLElement {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
        node.setAttribute(k, v);
    }
    for (const child of children) {
        if (child) {
            node.append(child instanceof Node ? child : document.createTextNode(child));
        }
    }
    return node;
}

function badge(text: string, extra = ""): HTMLElement {
    return el("span", { class: `badge ${extra}`.trim() }, text);
}

function statusBadge(status: string): HTMLElement {
    return badge(status, status === "suspended" ? "badge-suspended" : "badge-status");
}

function link(href: string, text: string): HTMLElement {
    const safe = /^https:\/\//.test(href) ? href : "#";
    return el("a", { href: safe, target: "_blank", rel: "noopener" }, text);
}

const app = document.getElementById("app") as HTMLElement;
let agents: Agent[] = [];
let client: RegistryClient;

function show(...nodes: Child[]): void {
    app.replaceChildren(...nodes.filter((n): n is Node | string => !!n)
        .map(n => (typeof n === "string" ? document.createTextNode(n) : n)));
    window.scrollTo(0, 0);
}

function renderCatalog(): void {
    const search = el("input", { type: "search", placeholder: "Search agents", "aria-label": "Search agents" }) as HTMLInputElement;
    const select = (label: string, values: string[]) => {
        const s = el("select", { "aria-label": label }, el("option", { value: "" }, label)) as HTMLSelectElement;
        for (const v of Array.from(new Set(values.filter(Boolean))).sort()) {
            s.append(el("option", { value: v }, v));
        }
        return s;
    };
    const project = select("All projects", agents.map(a => a.project.display_name));
    const owner = select("All owners", agents.map(a => a.owner));
    const model = select("All models", agents.map(a => a.model || ""));
    const status = select("Any status", agents.map(a => a.status));
    const count = el("p", { class: "muted count" });
    const cards = el("div", { class: "cards" });

    const update = () => {
        const text = search.value.trim().toLowerCase();
        const shown = agents.filter(a =>
            (!text || [a.name, a.display_name, a.description, a.owner, a.project.display_name]
                .some(x => (x || "").toLowerCase().includes(text)))
            && (!project.value || a.project.display_name === project.value)
            && (!owner.value || a.owner === owner.value)
            && (!model.value || a.model === model.value)
            && (!status.value || a.status === status.value));
        count.textContent = `${shown.length} of ${agents.length} agents`;
        cards.replaceChildren(...shown.map(a => {
            const card = el("button", { class: "card", type: "button" },
                el("div", { class: "card-head" }, el("strong", {}, a.display_name), statusBadge(a.status)),
                el("p", { class: "description" }, a.description),
                el("div", {}, badge(a.project.display_name), badge(a.kind), a.model && badge(a.model),
                    a.version && badge(`v${a.version}`)),
                el("p", { class: "muted small" }, `Owner: ${a.owner}`));
            card.addEventListener("click", () => { location.hash = `agent=${encodeURIComponent(a.name)}`; });
            return card;
        }));
        if (!shown.length) {
            cards.append(el("p", {}, "No agent matches the filters."));
        }
    };
    for (const control of [search, project, owner, model, status]) {
        control.addEventListener("input", update);
    }
    update();
    show(el("div", { class: "filters" }, search, project, owner, model, status), count, cards);
}

function evaluationTable(title: string, run?: EvaluationRun): Node | null {
    if (!run) {
        return null;
    }
    const rows = Object.keys(run.pass_rates || {}).sort()
        .map(k => el("tr", {}, el("td", {}, k), el("td", {}, `${Math.round(run.pass_rates[k] * 100)}%`)));
    return el("div", {},
        el("h3", {}, title),
        el("p", { class: "muted small" }, run.date, run.agent_version ? ` · version ${run.agent_version}` : "",
            run.items ? ` · ${run.items} items` : "", run.report ? " · " : "", run.report ? link(run.report, "report in Foundry") : ""),
        el("table", {}, el("thead", {}, el("tr", {}, el("th", {}, "Evaluator"), el("th", {}, "Pass rate"))),
            el("tbody", {}, ...rows)));
}

async function renderAgent(name: string): Promise<void> {
    const a = agents.find(x => x.name === name);
    const back = el("a", { href: "#", class: "back" }, "← All agents");
    back.addEventListener("click", e => { e.preventDefault(); location.hash = ""; });
    if (!a) {
        show(back, el("p", { class: "error" }, `No agent named "${name}" in the registry.`));
        return;
    }
    const docs = el("pre", { class: "docs" }, "Loading…");
    const access: Node[] = [];
    if (a.invoke.gateway) {
        const g = a.invoke.gateway;
        access.push(el("p", { class: "panel" }, el("strong", {}, "Gateway token"), ` (scope ${g.token_scope}): your identity needs the app role `,
            el("code", {}, g.role), " (or ", el("code", {}, g.any_of[1] || ""), ") on the AI gateway's agent app. Granted by ", g.granted_by, "."));
    }
    if (a.invoke.foundry) {
        const f = a.invoke.foundry;
        access.push(el("p", { class: "panel" }, el("strong", {}, "Foundry token"), ` (scope ${f.token_scope}): your identity needs `,
            el("code", {}, f.role), ` on ${f.scope}. Granted by `, f.granted_by, "."));
    }
    show(back,
        el("h1", {}, a.display_name),
        el("div", {}, statusBadge(a.status), badge(a.project.display_name), badge(a.kind), a.model && badge(a.model),
            a.version && badge(`version ${a.version}`)),
        el("p", {}, a.description),
        el("p", { class: "muted" }, `Owner: ${a.owner} · project owner: ${a.project.owner}`),
        a.status === "suspended" && el("p", { class: "suspended" }, "Suspended: calls return 503 AI_ROUTE_SUSPENDED until the agent is reactivated."),
        el("h2", {}, "How to call it"),
        el("p", {}, "Base URL (in place of the agent's Foundry address):"),
        el("pre", {}, el("code", {}, a.endpoint)),
        el("p", {}, "Accepted tokens: ", el("strong", {}, a.access), ". ", link(a.api_reference, "API reference")),
        el("h2", {}, "Get access"), ...access,
        (a.tools.length > 0 || a.toolboxes.length > 0) && el("h2", {}, "Tools"),
        (a.tools.length > 0 || a.toolboxes.length > 0) && el("ul", {},
            ...a.tools.map(t => el("li", {}, el("code", {}, t.tool), t.allowed_tools.length ? `: ${t.allowed_tools.join(", ")}` : "")),
            ...a.toolboxes.map(t => el("li", {}, "toolbox ", el("code", {}, t)))),
        el("h2", {}, "Limits per caller"),
        el("p", {}, `${a.limits.rate_limit_per_minute} calls a minute, ${a.limits.quota_per_day} a day.`),
        el("h2", {}, "Evaluation"),
        evaluationTable("Latest release or nightly evaluation (golden set)", a.evaluation?.gate) || el("p", {}, "No evaluation run yet."),
        evaluationTable("Latest live evaluation (production answers)", a.evaluation?.live) || "",
        el("h2", {}, "Documentation"), docs,
        el("p", { class: "muted small" }, `Deployed ${a.deployed.time} from commit ${a.deployed.commit.substring(0, 7)}`,
            a.deployed.run ? " · " : "", a.deployed.run ? link(a.deployed.run, "pipeline run") : ""));
    docs.textContent = (await client.docs(a.name)) || "No documentation.";
}

function route(): void {
    const match = /^#agent=(.+)$/.exec(location.hash);
    if (match) {
        void renderAgent(decodeURIComponent(match[1]));
    }
    else {
        renderCatalog();
    }
}

async function start(): Promise<void> {
    try {
        const secrets = await askForSecrets("app");
        const configured = getValues(valuesDefault).registryApiUrl;
        // The portal runs at <apim>.developer.azure-api.net; its gateway is <apim>.azure-api.net.
        const base = configured || `https://${secrets.parentLocation.host.replace(".developer.azure-api.net", ".azure-api.net")}/agent-registry`;
        if (!secrets.token) {
            show(el("p", { class: "panel" }, "Sign in to the developer portal to see the agent registry."));
            return;
        }
        client = new RegistryClient(base, secrets.token);
        agents = await client.agents();
        window.addEventListener("hashchange", route);
        route();
    }
    catch (error) {
        show(el("p", { class: "error" }, error instanceof Error ? error.message : String(error)));
    }
}

void start();
