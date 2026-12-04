"""Agent registry files for the developer portal's Agent registry widget (a custom widget of the managed portal,
portal/managed-widget; it reads them through the gateway's agent-registry API).

  agent_registry.py build <project>       .pipeline/registry/projects/<project>.json and docs/<agent>.md
  agent_registry.py combine <folder>      <folder>/agents.json: every project file under <folder>/projects, one list
  agent_registry.py refresh <project|agent>   build + publish, for a project or for the project of one agent
                                          (kill-switch workflow, agent-eval); does nothing without REGISTRY_STORAGE_ACCOUNT
  agent_registry.py publish <project>     uploads the project's file and its agents' docs to the registry container
                                          (REGISTRY_STORAGE_ACCOUNT); the widget combines the projects when it loads

`build` runs in agent-deploy's release job after `register`, so it describes what the gateway serves at that moment.
Per agent it gathers, from places that already exist (nothing is typed by hand):
- agent.yaml and project.yaml: name, display name, description, owner, kind, model, tools, toolboxes, access, limits;
- the gateway: the version served (agent-version-<agent>), the kill switch (ks-agent-<agent>) and the registry entry's
  `invoke` (who may invoke it: agent_pipeline.agent_registry_entry, the same as agent-meta-<agent>);
- Foundry: the latest completed run of the agent's golden-set gate evaluation (pass rate per evaluator, version, date,
  report link) and of its live evaluation;
- the run: commit, run link, time.
docs/<agent>.md is the agent's docs.md (the page body). Nothing secret is written: the files are read by every
signed-in user of the portal. `combine` builds the combined list locally (a preview: the widget combines the
projects' files the same way when it loads).
`publish` puts the files where the gateway's agent-registry API reads them (a private blob container; the pipeline
identity needs Storage Blob Data Contributor on it). A release writes only its own project's file and its agents'
docs: there is no shared file, so releases of different projects never overwrite each other.
Needs the release job's environment (APIM_*, FOUNDRY_ACCOUNT, AGENTS_APP_ID) and Azure sign-in."""
import datetime
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agent_pipeline import (STATE, agent_registry_entry, cred, env, load_project, served_version,  # noqa: E402
                            summary, switch_state)

OUT = os.path.join(STATE, "registry")
SCHEMA = 1


def rates(run):
    """Pass rate per evaluator of a Foundry evaluation run (its per-criteria counts)."""
    out = {}
    for r in run.per_testing_criteria_results or []:
        total = (r.passed or 0) + (r.failed or 0)
        if total:
            out[r.testing_criteria] = round(r.passed / total, 3)
    return out


def latest_run(oai, evals, match):
    """The newest completed run among the evaluations `match` accepts, or None."""
    best = None
    for ev in evals:
        if not match(ev):
            continue
        for r in oai.evals.runs.list(eval_id=ev.id, order="desc", limit=10).data:
            if r.status == "completed" and (r.result_counts is None or (r.result_counts.total or 0) > 0):
                if best is None or r.created_at > best.created_at:
                    best = r
                break
    return best


def run_summary(run):
    if run is None:
        return None
    md = run.metadata or {}
    return {"date": datetime.datetime.fromtimestamp(run.created_at, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "agent_version": md.get("agent_version"), "mode": md.get("mode"), "pass_rates": rates(run),
            "items": (run.result_counts.total if run.result_counts else None),
            "report": getattr(run, "report_url", None)}


def build(name):
    from azure.ai.projects import AIProjectClient
    p = load_project(name)
    oai = AIProjectClient(endpoint=p["foundry_project_endpoint"], credential=cred).get_openai_client()
    evals = list(oai.evals.list(limit=100))
    apim = env("APIM_NAME")
    run_url = (f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/"
               f"{os.environ['GITHUB_RUN_ID']}") if os.environ.get("GITHUB_RUN_ID") else None
    deployed = {"commit": os.environ.get("GITHUB_SHA", "local")[:40], "run": run_url,
                "time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}
    os.makedirs(os.path.join(OUT, "projects"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "docs"), exist_ok=True)
    agents = []
    for a in p["agents"]:
        version = served_version(a["name"])
        meta = agent_registry_entry(p, a, version)
        mine = lambda ev, kind: (ev.metadata or {}).get("agent") == a["name"] and (ev.metadata or {}).get(kind)
        gate = latest_run(oai, evals, lambda ev: mine(ev, "gate_key") and (ev.name or "").endswith("golden-set gate"))
        live = latest_run(oai, evals, lambda ev: mine(ev, "live_key"))
        g = a["gateway"]
        agents.append({
            "name": a["name"], "display_name": a["display_name"], "description": meta["description"],
            "project": {"name": p["folder"], "display_name": p["display_name"], "owner": p.get("owner", "")},
            "owner": a.get("owner", ""), "kind": a["kind"], "model": a.get("model"),
            "tools": [{"tool": x["tool"], "allowed_tools": x.get("allowed_tools") or []} for x in a.get("tools") or []],
            "toolboxes": a.get("toolboxes") or [],
            "endpoint": meta["endpoint"], "access": meta["access"], "invoke": meta["invoke"],
            "api_reference": f"https://{apim}.developer.azure-api.net/api-details#api=project-{p['folder']}"
                             f"&operation={a['name']}-post",
            "limits": {"rate_limit_per_minute": g["rate_limit_per_minute"], "quota_per_day": g["quota_per_day"]},
            "version": version, "status": switch_state(f"ks-agent-{a['name']}") or "unknown",
            "evaluation": {"gate": run_summary(gate), "live": run_summary(live)},
            "docs": f"docs/{a['name']}.md", "deployed": deployed,
        })
        with open(os.path.join(OUT, "docs", f"{a['name']}.md"), "w", encoding="utf-8") as fh:
            fh.write(a.get("docs") or "")
    doc = {"schema": SCHEMA, "environment": os.environ.get("PLATFORM_ENVIRONMENT", "local"), "gateway": apim,
           "project": p["folder"], "generated": deployed["time"], "agents": agents}
    path = os.path.join(OUT, "projects", f"{name}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
    rows = "\n".join(f"| {x['name']} | v{x['version'] or '–'} | {x['status']} | {x['access']} | "
                     + (", ".join(f"{k} {v:.0%}" for k, v in sorted((x['evaluation']['gate'] or {}).get('pass_rates', {}).items())) or "–")
                     + " |" for x in agents)
    summary(f"### Agent registry file: project `{name}`\n\n`{os.path.relpath(path)}` ({len(agents)} agent(s)), uploaded "
            f"as the run artifact agent-registry-{name}.\n\n| Agent | Version | Status | Access | Latest gate run |\n"
            f"|---|---|---|---|---|\n{rows}")
    print(f"wrote {path}")


# ----------------------------------------------------------------------------- the registry container (blob REST)
def _blob(method, name="", params=None, data=None, content_type=None):
    import requests
    account, cont = env("REGISTRY_STORAGE_ACCOUNT"), os.environ.get("REGISTRY_CONTAINER", "registry")
    headers = {"Authorization": f"Bearer {cred.get_token('https://storage.azure.com/.default').token}",
               "x-ms-version": "2023-11-03"}
    if method == "PUT":
        headers.update({"x-ms-blob-type": "BlockBlob", "Content-Type": content_type or "application/octet-stream"})
    r = requests.request(method, f"https://{account}.blob.core.windows.net/{cont}/{name}".rstrip("/"),
                         params=params, data=data, headers=headers, timeout=60)
    if r.status_code >= 300:
        sys.exit(f"registry container: {method} {name or cont} failed: {r.status_code} {r.text[:300]}")
    return r


def publish(name):
    path = os.path.join(OUT, "projects", f"{name}.json")
    if not os.path.exists(path):
        sys.exit(f"{path}: run build first")
    doc = json.load(open(path, encoding="utf-8"))
    for a in doc["agents"]:
        with open(os.path.join(OUT, a["docs"]), "rb") as fh:
            _blob("PUT", a["docs"], data=fh.read(), content_type="text/markdown; charset=utf-8")
    _blob("PUT", f"projects/{name}.json", data=open(path, "rb").read(), content_type="application/json")
    summary(f"Registry published: `projects/{name}.json` and {len(doc['agents'])} agent docs in container "
            f"`{os.environ.get('REGISTRY_CONTAINER', 'registry')}` of `{env('REGISTRY_STORAGE_ACCOUNT')}`")


def combine(folder):
    files = sorted(glob.glob(os.path.join(folder, "projects", "*.json")))
    if not files:
        sys.exit(f"no project files in {folder}/projects")
    docs = [json.load(open(f, encoding="utf-8")) for f in files]
    envs = {d["environment"] for d in docs}
    if len(envs) > 1:
        sys.exit(f"project files from different environments: {sorted(envs)}")
    out = {"schema": SCHEMA, "environment": envs.pop(), "gateway": docs[0]["gateway"],
           "generated": max(d["generated"] for d in docs),
           "projects": sorted(d["project"] for d in docs),
           "agents": sorted((a for d in docs for a in d["agents"]), key=lambda a: (a["project"]["name"], a["name"]))}
    path = os.path.join(folder, "agents.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(f"wrote {path}: {len(out['agents'])} agent(s) from {len(docs)} project(s)")


def project_of(name):
    """The project folder of a project name or of an agent name (projects/<project>/agents/<agent>/)."""
    from agent_pipeline import PROJECTS
    if os.path.isdir(os.path.join(PROJECTS, name)):
        return name
    for path in glob.glob(os.path.join(PROJECTS, "*", "agents", name, "agent.yaml")):
        return path.split(os.sep)[-4]
    sys.exit(f"{name}: no such project or agent in this repository")


def refresh(name):
    if not os.environ.get("REGISTRY_STORAGE_ACCOUNT"):
        print("REGISTRY_STORAGE_ACCOUNT not set: no agent registry in this environment, nothing to refresh")
        return
    project = project_of(name)
    build(project)
    publish(project)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        build(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "combine":
        combine(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "publish":
        publish(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "refresh":
        refresh(sys.argv[2])
    else:
        sys.exit(__doc__)
