"""POC of the target eval schema: one config, five evaluator types, one gate.

  run_poc.py [eval-poc.yaml]

  1. evaluators   register the Foundry evaluators from the repo (prompt, code, rubric); only when they change
  2. agent        new version of the POC agent only when its definition changes (no gateway, no roles: a test agent)
  3. Foundry run  the agent answers the golden set; builtin / prompt / rubric / code evaluators score it in Foundry
  4. custom       the pipeline runs the `custom` evaluators on exactly those answers
  5. gate         per-evaluator pass rate against the config, and no drop beyond max_regression vs the last run
  6. report       GitHub summary + results file; custom scores also stored in Foundry as their own run (optional)

Sign-in: Azure CLI (az login locally, azure/login in GitHub Actions); Foundry User on the project.
Branch poc/eval-target-schema only.
"""
import hashlib
import importlib
import json
import os
import sys
import time

import yaml
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import EvaluatorCategory, EvaluatorDefinitionType, PromptAgentDefinition
from azure.identity import AzureCliCredential

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "eval-poc.yaml"))
ROOT = os.path.dirname(CONFIG)
sys.path.insert(0, ROOT)                     # custom evaluators: evaluators.custom.<module>.<Class>
PREVIEW = {"Foundry-Features": "Evaluations=V1Preview"}
RESULTS = os.path.join(ROOT, "results")

cfg = yaml.safe_load(open(CONFIG))
account = os.environ.get("FOUNDRY_ACCOUNT", "az-aif-tst-model-npr-01")
endpoint = f"https://{account}.services.ai.azure.com/api/projects/{cfg['project']}"
project = AIProjectClient(endpoint=endpoint, credential=AzureCliCredential(process_timeout=60))
oai = project.get_openai_client()
JUDGE = cfg["judge_model"]
CODE_DEPLOYMENT = cfg.get("code_evaluator_deployment", JUDGE)   # code evaluators: no model call, run via evals API
FOUNDRY_TYPES = {"builtin", "prompt", "rubric", "code"}


def summary(md):
    print(md)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write(md + "\n")


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


# ----------------------------------------------------------------------------- 1. evaluators
def latest_evaluator(name):
    try:
        versions = list(project.evaluators.list_versions(name=name))
    except Exception:
        return None
    return max(versions, key=lambda v: int(v.version)) if versions else None


def register_evaluators():
    for ev in cfg["evaluators"]:
        kind, ref = ev["type"], ev.get("ref")
        if kind not in ("prompt", "code", "rubric"):
            continue
        latest = latest_evaluator(ref)
        current = (latest.as_dict().get("definition") or {}) if latest else {}
        if kind == "prompt":
            text = read(ev["source"])
            if current.get("prompt_text") == text:
                print(f"evaluator {ref}: unchanged (v{latest.version})")
                continue
            definition = {
                "type": EvaluatorDefinitionType.PROMPT, "prompt_text": text,
                "init_parameters": {"type": "object", "required": ["deployment_name", "threshold"],
                                    "properties": {"deployment_name": {"type": "string"}, "threshold": {"type": "number"}}},
                "data_schema": {"type": "object", "required": ["query", "response"],
                                "properties": {"query": {"type": "string"}, "response": {"type": "string"},
                                               "ground_truth": {"type": "string"}}},
                "metrics": {"custom_prompt": {"type": "ordinal", "desirable_direction": "increase",
                                              "min_value": 1, "max_value": 5}}}
        elif kind == "code":
            text = read(ev["source"])
            if current.get("code_text") == text:
                print(f"evaluator {ref}: unchanged (v{latest.version})")
                continue
            definition = {
                "type": EvaluatorDefinitionType.CODE, "code_text": text,
                "init_parameters": {"type": "object", "required": ["deployment_name", "pass_threshold"],
                                    "properties": {"deployment_name": {"type": "string"}, "pass_threshold": {"type": "number"}}},
                "data_schema": {"type": "object", "required": ["item"],
                                "properties": {"item": {"type": "object"}}},
                "metrics": {"result": {"type": "continuous", "desirable_direction": "increase",
                                       "min_value": 0.0, "max_value": 1.0}}}
        else:   # rubric: generated once from the brief (authoring step); regenerate by deleting the evaluator
            if latest:
                print(f"evaluator {ref}: rubric exists (v{latest.version})")
                continue
            print(f"evaluator {ref}: generating the rubric from {ev['source']} (a few minutes)")
            project.evaluators.begin_create_generation_job(
                job={"evaluator_name": ref, "model": cfg["rubric_generation_model"], "display_name": ev["name"],
                     "sources": [{"type": "prompt", "prompt": read(ev["source"]),
                                  "description": "What the platform team expects from this agent"}]},
                headers=PREVIEW).result()
            summary(f"- evaluator `{ref}`: rubric generated")
            continue
        v = project.evaluators.create_version(name=ref, headers=PREVIEW, evaluator_version={
            "name": ref, "display_name": ev["name"], "categories": [EvaluatorCategory.QUALITY],
            "description": f"{ev['name']} ({cfg['name']} POC, from {ev['source']})", "definition": definition})
        summary(f"- evaluator `{ref}`: registered version {v.version}")


# ----------------------------------------------------------------------------- 2. agent
def ensure_agent():
    a = cfg["agent"]
    instructions = read(a["instructions"])
    digest = sha(a["model"] + "\n" + instructions)
    try:
        versions = list(project.agents.list_versions(a["name"]))
    except Exception:
        versions = []
    latest = max(versions, key=lambda v: int(v.version)) if versions else None
    if latest and (latest.metadata or {}).get("definition_sha256") == digest:
        print(f"agent {a['name']}: unchanged (v{latest.version})")
        return str(latest.version), versions
    v = project.agents.create_version(
        agent_name=a["name"], description=a["description"],
        definition=PromptAgentDefinition(model=a["model"], instructions=instructions),
        metadata={"definition_sha256": digest, "git_commit": os.environ.get("GITHUB_SHA", "local")[:40],
                  "deployed_by": "eval-poc pipeline"})
    summary(f"- agent `{a['name']}`: new version {v.version}")
    return str(v.version), versions


# ----------------------------------------------------------------------------- 3. Foundry run
# Foundry rows are flat: a nested object or list anywhere in a row silently stops {{item.*}} substitution in the
# agent's input (seen 2026-12-01: the agent received the literal "{{item.query}}"). The repo keeps the target schema
# (nested); the rows sent to Foundry carry the nested fields as JSON strings, and the code evaluators parse them back.
NESTED = ("ground_truth_alternates", "expected", "tags", "metadata")
ITEM_SCHEMA = {"type": "object", "required": ["id", "query", "ground_truth"],
               "properties": {k: {"type": "string"} for k in ("id", "query", "ground_truth") + NESTED}}


def to_foundry(row):
    return {k: (json.dumps(row.get(k), ensure_ascii=False) if k in NESTED else row.get(k))
            for k in ("id", "query", "ground_truth") + NESTED}


def criteria():
    qr = {"query": "{{item.query}}", "response": "{{sample.output_text}}"}
    out = []
    for ev in cfg["evaluators"]:
        kind = ev["type"]
        if kind not in FOUNDRY_TYPES:
            continue
        c = {"type": "azure_ai_evaluator", "name": ev["name"], "evaluator_name": ev["ref"]}
        if kind == "builtin":
            if ev["ref"] != "builtin.violence":
                c["initialization_parameters"] = {"deployment_name": JUDGE}
            c["data_mapping"] = qr
        elif kind == "prompt":
            c["initialization_parameters"] = {"deployment_name": JUDGE, "threshold": ev.get("threshold", 3)}
            c["data_mapping"] = dict(qr, ground_truth="{{item.ground_truth}}")
        elif kind == "rubric":
            c["initialization_parameters"] = {"deployment_name": JUDGE}
            c["data_mapping"] = qr
        else:   # code: reads the item and the agent's reply itself
            c["initialization_parameters"] = {"deployment_name": CODE_DEPLOYMENT, "pass_threshold": ev.get("threshold", 1.0)}
        out.append(c)
    return out


def gate_evaluation(testing_criteria):
    """One Foundry evaluation per agent and evaluator set, so runs of every version line up in the portal."""
    key = sha(json.dumps([testing_criteria, ITEM_SCHEMA], sort_keys=True))
    for e in oai.evals.list(limit=100):
        md = e.metadata or {}
        if md.get("agent") == cfg["agent"]["name"] and md.get("gate_key") == key:
            return e
    return oai.evals.create(
        name=f"{cfg['agent']['name']} golden-set gate (POC)",
        metadata={"agent": cfg["agent"]["name"], "gate_key": key, "pipeline": "eval-poc"},
        data_source_config={"type": "custom", "include_sample_schema": True, "item_schema": ITEM_SCHEMA},
        testing_criteria=testing_criteria)


def load_rows():
    rows = []
    for ds in cfg["datasets"]:
        for line in read(ds["path"]).splitlines():
            if line.strip():
                rows.append(json.loads(line))
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        sys.exit("dataset ids must be unique")
    return rows


def wait(eval_id, run_id, limit=1800):
    end = time.time() + limit
    while time.time() < end:
        r = oai.evals.runs.retrieve(run_id=run_id, eval_id=eval_id)
        if r.status in ("completed", "failed", "canceled"):
            return r
        time.sleep(15)
    sys.exit("evaluation run timed out")


def foundry_run(version, rows):
    ev = gate_evaluation(criteria())
    ds = cfg["datasets"][0]
    run = oai.evals.runs.create(
        eval_id=ev.id, name=f"{cfg['agent']['name']} v{version}",
        metadata={"agent_version": version, "dataset": f"{ds['name']}:{ds['version']}",
                  "git_commit": os.environ.get("GITHUB_SHA", "local")[:40], "pipeline": "eval-poc"},
        data_source={"type": "azure_ai_target_completions",
                     "source": {"type": "file_content", "content": [{"item": to_foundry(r)} for r in rows]},
                     "input_messages": {"type": "template", "template": [
                         {"type": "message", "role": "user", "content": {"type": "input_text", "text": "{{item.query}}"}}]},
                     "target": {"type": "azure_ai_agent", "name": cfg["agent"]["name"], "version": version}})
    print(f"Foundry run {run.id} started on {cfg['agent']['name']} v{version} ({len(rows)} rows)")
    run = wait(ev.id, run.id, limit=4500)          # 10 rows x 9 Foundry evaluators took ~35 min in dev
    items = [it.model_dump() for it in oai.evals.runs.output_items.list(eval_id=ev.id, run_id=run.id, limit=100)]
    return ev, run, items


# ----------------------------------------------------------------------------- 4. custom (in the pipeline)
def parse_reply(text):
    try:
        return json.loads(text[text.index("{"): text.rindex("}") + 1])
    except (ValueError, AttributeError):
        return {}


def llm(prompt):
    return oai.responses.create(model=JUDGE, input=prompt).output_text


def run_custom(cases):
    out = {}
    for ev in [e for e in cfg["evaluators"] if e["type"] == "custom"]:
        module, cls = ev["path"].rsplit(".", 1)
        metric_cls = getattr(importlib.import_module(module), cls)
        for case in cases:
            m = metric_cls(**(ev.get("kwargs") or {}))
            try:
                m.measure(case, llm=llm)
                res = {"score": m.score, "passed": bool(m.success), "reason": m.reason}
            except Exception as e:      # a broken custom evaluator fails its rows, visibly
                res = {"score": None, "passed": False, "reason": f"error: {str(e)[:150]}"}
            out.setdefault(ev["name"], {})[case["id"]] = res
    return out


# ----------------------------------------------------------------------------- 5/6. gate and report
def rates_of(run):
    out = {}
    for pc in getattr(run, "per_testing_criteria_results", None) or []:
        total = pc.passed + pc.failed
        if total:
            out[pc.testing_criteria] = pc.passed / total
    return out


def previous_rates(ev, current_run_id):
    """Baseline: the per-evaluator pass rates of the last earlier completed run of this evaluation (Foundry
    evaluators), plus those of the last run of the custom evaluators' evaluation (pipeline evaluators)."""
    base, version = {}, None
    for r in oai.evals.runs.list(eval_id=ev.id, order="desc", limit=20).data:
        if r.id != current_run_id and r.status == "completed" and (r.metadata or {}).get("pipeline") == "eval-poc":
            base, version = rates_of(r), (r.metadata or {}).get("agent_version")
            break
    for e in oai.evals.list(limit=100):
        if (e.metadata or {}).get("agent") == cfg["agent"]["name"] and "custom" in (e.name or ""):
            last = [r for r in oai.evals.runs.list(eval_id=e.id, order="desc", limit=5).data if r.status == "completed"]
            if last:
                base.update(rates_of(last[0]))
            break
    return base, version


def publish_custom(custom, cases, version):
    """Store the pipeline's custom scores in Foundry: a run whose rows already carry the scores, read by one small
    passthrough code evaluator per custom evaluator (Foundry stores and shows them; it does not compute them)."""
    crit = []
    for name in custom:
        ref = f"poc-custom-{name}"
        code = (f'def grade(sample: dict, item: dict) -> float:\n'
                f'    """Passthrough of the pipeline-computed custom score {name!r}."""\n'
                f'    return float(((item or {{}}).get("custom") or {{}}).get({name!r}, 0.0))\n')
        latest = latest_evaluator(ref)
        if not latest or (latest.as_dict().get("definition") or {}).get("code_text") != code:
            project.evaluators.create_version(name=ref, headers=PREVIEW, evaluator_version={
                "name": ref, "display_name": f"{name} (pipeline)", "categories": [EvaluatorCategory.QUALITY],
                "description": f"Score computed in the pipeline by the custom evaluator {name}; stored here for reporting",
                "definition": {"type": EvaluatorDefinitionType.CODE, "code_text": code,
                               "init_parameters": {"type": "object", "required": ["deployment_name", "pass_threshold"],
                                                   "properties": {"deployment_name": {"type": "string"},
                                                                  "pass_threshold": {"type": "number"}}},
                               "data_schema": {"type": "object", "required": ["item"], "properties": {"item": {"type": "object"}}},
                               "metrics": {"result": {"type": "continuous", "desirable_direction": "increase",
                                                      "min_value": 0.0, "max_value": 1.0}}}})
        crit.append({"type": "azure_ai_evaluator", "name": name, "evaluator_name": ref,
                     "initialization_parameters": {"deployment_name": CODE_DEPLOYMENT, "pass_threshold": 0.5}})
    schema = {"type": "object", "properties": {"id": {"type": "string"}, "query": {"type": "string"},
                                               "response": {"type": "string"}, "custom": {"type": "object"}}}
    key = sha(json.dumps([crit, schema], sort_keys=True))
    ev = next((e for e in oai.evals.list(limit=100) if (e.metadata or {}).get("gate_key") == key), None) or oai.evals.create(
        name=f"{cfg['agent']['name']} custom evaluators, run in the pipeline (POC)",
        metadata={"agent": cfg["agent"]["name"], "gate_key": key, "pipeline": "eval-poc"},
        data_source_config={"type": "custom", "item_schema": schema}, testing_criteria=crit)
    rows = []
    for c in cases:
        scores = {}
        for name, by_id in custom.items():
            ev_cfg = next(e for e in cfg["evaluators"] if e["name"] == name)
            res, thr = by_id[c["id"]], float((ev_cfg.get("kwargs") or {}).get("threshold", 1.0))
            # normalise to 0-1 so one passthrough threshold (0.5) means "passed in the pipeline"
            scores[name] = 1.0 if res["passed"] else min(0.49, float(res["score"] or 0) / max(thr, 1e-9) * 0.49)
        rows.append({"item": {"id": c["id"], "query": c["query"], "response": c["response"], "custom": scores}})
    run = oai.evals.runs.create(eval_id=ev.id, name=f"{cfg['agent']['name']} v{version} · custom (pipeline)",
                                metadata={"agent_version": version, "pipeline": "eval-poc"},
                                data_source={"type": "jsonl", "source": {"type": "file_content", "content": rows}})
    run = wait(ev.id, run.id, limit=900)
    return getattr(run, "report_url", None)


def main():
    os.makedirs(RESULTS, exist_ok=True)
    summary(f"### Eval POC: `{cfg['agent']['name']}` in `{cfg['project']}`")
    register_evaluators()
    version, _ = ensure_agent()
    rows = load_rows()
    ev, run, items = foundry_run(version, rows)
    if run.status != "completed":
        sys.exit(f"Foundry run ended {run.status}: {getattr(run, 'error', '')}")

    # rows as the agent answered them, with every Foundry result
    by_id, foundry = {r["id"]: r for r in rows}, {}
    cases = []
    for it in items:
        item = (it.get("datasource_item") or {}).get("item") or it.get("datasource_item") or {}
        text = ((it.get("sample") or {}).get("output_text")) or ""
        if not text:                    # agent target runs: sample.output = [system, ..., assistant]; take the assistant's
            for o in [o for o in (it.get("sample") or {}).get("output") or [] if isinstance(o, dict) and o.get("role") == "assistant"][-1:]:
                content = o.get("content") if isinstance(o, dict) else o
                if isinstance(content, str):
                    text += content
                else:
                    for c in content or []:
                        text += (c.get("text") or "") if isinstance(c, dict) else str(c)
                if text.lstrip().startswith("[{"):   # content arrived as a JSON string of parts
                    try:
                        text = "".join(p.get("text", "") for p in json.loads(text))
                    except ValueError:
                        pass
        case = dict(by_id.get(item.get("id"), item), response=text, reply=parse_reply(text))
        cases.append(case)
        for res in it.get("results") or []:
            foundry.setdefault(res["name"], {})[case["id"]] = {
                "score": res.get("score"), "passed": bool(res.get("passed")),
                "reason": (res.get("reason") or (res.get("sample") or {}).get("error") or "")}
    custom = run_custom(cases)

    # gate
    gate, results = cfg.get("gate") or {}, {**foundry, **custom}
    need = gate.get("min_pass_rate") or {}
    rates = {n: sum(1 for v in rs.values() if v["passed"]) / len(cases) for n, rs in results.items()}
    base, base_version = previous_rates(ev, run.id)
    lines, ok = [], True
    for ev_cfg in cfg["evaluators"]:
        n = ev_cfg["name"]
        if n not in rates:
            lines.append(f"| {n} | {ev_cfg['type']} | {'pipeline' if ev_cfg['type'] == 'custom' else 'Foundry'} | no result | | | FAIL |")
            ok = False
            continue
        target = float(need.get(n, need.get("default", 0.8)))
        drop = (base.get(n, rates[n]) - rates[n]) if base else 0.0
        passed = rates[n] >= target and drop <= float(gate.get("max_regression", 1.0))
        ok &= passed
        b = f"{base[n]:.0%} (v{base_version})" if n in base else "–"
        lines.append(f"| {n} | {ev_cfg['type']} | {'pipeline' if ev_cfg['type'] == 'custom' else 'Foundry'} | "
                     f"{rates[n]:.0%} | {target:.0%} | {b} | {'pass' if passed else '**FAIL**'} |")
    custom_report = publish_custom(custom, cases, version) if cfg.get("publish_custom_to_foundry") and custom else None

    summary(f"\n**{'PASSED' if ok else 'FAILED'}**: `{cfg['agent']['name']}` v{version}, {len(cases)} rows"
            + (f" · [Foundry report]({run.report_url})" if getattr(run, "report_url", None) else "")
            + (f" · [custom scores in Foundry]({custom_report})" if custom_report else ""))
    summary("\n| Evaluator | Type | Runs in | Pass rate | Needed | Baseline | Result |\n|---|---|---|---|---|---|---|")
    summary("\n".join(lines))
    summary("\n| Row | Expected action | Agent action | Failed evaluators |\n|---|---|---|---|")
    for c in cases:
        failed = [n for n, rs in results.items() if not rs.get(c["id"], {}).get("passed")]
        summary(f"| {c['id']} | {(c.get('expected') or {}).get('action')} | {c['reply'].get('action')} | "
                f"{', '.join(failed) or '–'} |")
    with open(os.path.join(RESULTS, f"{cfg['name']}-v{version}.jsonl"), "w", encoding="utf-8") as fh:
        for c in cases:
            fh.write(json.dumps({"id": c["id"], "query": c["query"], "response": c["response"],
                                 "scores": {n: rs.get(c["id"]) for n, rs in results.items()}}, ensure_ascii=False) + "\n")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
