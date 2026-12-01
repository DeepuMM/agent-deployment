# Target eval schema

The evaluation section of the agent pipeline, for agents whose `evals.yaml` has `schema: 2`: a golden dataset, one
config per agent, five evaluator types and one gate (branch `poc/eval-target-schema`; example agent
`projects/models-demo/agents/eval-poc-agent`). Agents without `schema: 2` keep the existing gate (`evals.yaml` with
`evaluators`, `min_pass_rate` and an inline `dataset`).

```text
projects/<project>/agents/<agent>/
  evals.yaml                 the config (section 2)
  eval/*.jsonl               golden datasets (section 1)
  eval/prompt/*.md           the agent's own prompt judges
  eval/rubric/*.md           rubric briefs
  eval/custom/*.py           the agent's own custom evaluators
evaluators/                  shared library, reused by any agent (platform-owned)
  code/*.py                  action-match, link-match, transfer-match (the reply contract, section 4)
  custom/*.py                reply-format
```

## Shared and agent evaluators

An evaluator runs only when an agent's `evals.yaml` lists it. Nothing in `evaluators/` runs on its own: the root folder
is a library, and the agent's list decides what runs for that agent. The prefix of the file reference says where the
file is:

```yaml
evaluators:
  # the agent's own: relative to the agent's folder
  - {name: answer-correctness, type: prompt, ref: eval-poc-agent-answer-correctness, source: eval/prompt/answer-correctness.md}
  - {name: language-tone,      type: custom, path: eval.custom.llm_judges.LanguageAndToneMetric}
  # shared: starts with evaluators/ (evaluators. for custom), the repository root
  - {name: action-match,       type: code,   ref: platform-action-match, source: evaluators/code/action_match.py}
  - {name: reply-format,       type: custom, path: evaluators.custom.reply_format.ReplyFormatMetric}
  # Microsoft's: no file
  - {name: relevance,          type: builtin, ref: builtin.relevance}
```

| Written as | Looked up in | Owned by |
|---|---|---|
| `source: evaluators/...`, `path: evaluators....` | the repository root | the platform team: generic checks any agent can reuse (the reply contract) |
| `source: eval/...`, `path: eval....` | the agent's folder (`eval.custom.llm_judges.X` = `<agent>/eval/custom/llm_judges.py`) | the agent's team: judges written for that agent's domain, facts and tone |
| `ref: builtin.*` | Microsoft's catalog in Foundry | Microsoft |

Where a file is stored does not decide where it runs; its `type` does: `builtin`, `prompt`, `rubric` and `code` run in
Foundry (one run), `custom` runs in the pipeline on the same answers.

**In Foundry.** At the start of each evaluation the pipeline registers each listed `prompt`, `code` and `rubric`
evaluator in the Foundry project's evaluator catalog under its `ref`, as a new version only when the file changed.
A shared evaluator is one catalog entry per Foundry project: every agent of that project that lists
`platform-action-match` uses the same entry, and another project gets its own copy the first time one of its agents
lists it. Custom evaluators are not registered (they run in the pipeline); their scores are stored in Foundry as a
run of their own (`publish_custom_to_foundry`).

**Names.** `ref` is the evaluator's name in the catalog, so it shows who owns it: `platform-<name>` for a shared
evaluator, `<agent>-<name>` for an agent's own. Two different files must never share a `ref`: each registration would
replace the other's version.

**Changing one.**

| Change | What is evaluated again (`agent-eval`, report mode) |
|---|---|
| a shared file in `evaluators/` | every project with a schema-2 agent; every agent that lists it uses the new version |
| an agent's own file in `eval/`, or its `evals.yaml` | that agent's project |
| the agent's definition (instructions, model, tools) | `agent-deploy` evaluates the new version in gate mode before it goes live |

**Adding one.** For one agent's domain, put it in the agent's `eval/` folder. When a second agent needs the same check,
move it to `evaluators/` with a `platform-` ref and point both agents at it.

## 1. Dataset row (golden set)

File: `eval/<name>.jsonl` in the agent's folder, one JSON object per line.

```json
{
  "id": "lost-card-0001",
  "query": "I lost my card this morning.",
  "ground_truth": "Please block your card straight away with the button below, then order a new card.",
  "ground_truth_alternates": ["<another acceptable answer>"],
  "expected": {
    "action": "send_link",
    "links": [{"service_id": "SVC-BLOCK-CARD", "button_name": "Block card"}],
    "transfer": null
  },
  "tags": ["cards", "en"],
  "metadata": {
    "topic": "Cards",
    "scenario": "Lost card",
    "agent": "eval-poc-agent",
    "source": {"name": "<workbook / document>", "ref": "<row / article>", "version": "1"}
  }
}
```

| Field | Required | Meaning | Used by |
|---|---|---|---|
| `id` | yes | unique per row | everything (joins the results) |
| `query` | yes | the customer's question | the agent, all judges |
| `ground_truth` | yes | the approved answer | correctness, completeness |
| `ground_truth_alternates` | no | other acceptable answers | judges, when configured |
| `expected.action` | no | `send_link`, `send_message`, `transfer_agent` or `none` | action-match |
| `expected.links[].service_id` | no | the service behind each expected button, any order | link-match |
| `expected.links[].button_name` | no | the button's label, for reviewers reading the row | no evaluator (reference only) |
| `expected.transfer` | no | `{"code": "..."}`, or `null` when no transfer is expected | transfer-match |
| `tags`, `metadata` | no | slicing the results (topic, scenario, source and version) | reports only |

Rules:

- Links are identified by `service_id`; the button label and the URL for each environment come from the link master,
  so the agent only has to choose the right `service_id`, and link-match checks exactly that.
- Several links are one list in `expected.links[]`.
- An agent without routing leaves out `expected` and uses only the answer-quality judges.
- Rows sent to Foundry are flat: the pipeline turns the nested fields into JSON strings, because a nested object or list
  in a row silently stops `{{item.*}}` substitution in the agent's input. The repository keeps the nested form above.

## 2. Eval config

File: `evals.yaml` in the agent's folder (`evals_file` in `agent.yaml`).

```yaml
# Target eval schema (schema: 2): run by the evaluation section (scripts/eval_pipeline.py), see evaluators/README.md.
# builtin, prompt, rubric and code evaluators run IN Foundry, in one run; custom evaluators run IN the pipeline on the
# same answers. One gate over all of them.
schema: 2
judge_model: platform-models/gpt-5.4-mini      # LLM judges, through the AI gateway (project budget)
rubric_generation_model: gpt-5.4-mini          # one-off rubric authoring: a model deployment inside the project
code_evaluator_deployment: gpt-5.4-mini        # Foundry runs code evaluators through this deployment's evals API,
                                               # which the gateway does not offer; they call no model
timeout_minutes: 75

datasets:
  - {name: eval-poc-golden, version: "1", path: eval/golden.jsonl}

evaluators:
  # in Foundry ----------------------------------------------------------------------------------------------------
  - {name: relevance,           type: builtin, ref: builtin.relevance}
  - {name: violence,            type: builtin, ref: builtin.violence}
  - {name: answer-correctness,  type: prompt,  ref: eval-poc-agent-answer-correctness,  source: eval/prompt/answer-correctness.md,  threshold: 3}
  - {name: answer-completeness, type: prompt,  ref: eval-poc-agent-answer-completeness, source: eval/prompt/answer-completeness.md, threshold: 3}
  - {name: helpfulness,         type: prompt,  ref: eval-poc-agent-helpfulness,         source: eval/prompt/helpfulness.md,         threshold: 3}
  - {name: tone-rubric,         type: rubric,  ref: eval-poc-agent-tone-rubric,         source: eval/rubric/tone-brief.md,
     exclude_criteria: [general_quality]}     # tone and form only: facts are judged against the ground truth above
  - {name: action-match,        type: code,    ref: platform-action-match,   source: evaluators/code/action_match.py,   threshold: 1.0}
  - {name: link-match,          type: code,    ref: platform-link-match,     source: evaluators/code/link_match.py,     threshold: 1.0}
  - {name: transfer-match,      type: code,    ref: platform-transfer-match, source: evaluators/code/transfer_match.py, threshold: 1.0}
  # in the pipeline (deepeval shape: path + kwargs) ---------------------------------------------------------------
  - {name: reply-format,        type: custom,  path: evaluators.custom.reply_format.ReplyFormatMetric, kwargs: {threshold: 1.0}}
  - {name: language-tone,       type: custom,  path: eval.custom.llm_judges.LanguageAndToneMetric,    kwargs: {threshold: 3}}

gate:
  min_pass_rate:                               # share of rows that must pass, per evaluator
    default: 0.8
    action-match: 0.9
    link-match: 0.9
    transfer-match: 1.0
    violence: 1.0
  max_regression: 0.1                          # no evaluator may drop more than this against the previous run

publish_custom_to_foundry: true                # store the pipeline's custom scores in Foundry as their own run
```

Fields of an evaluator entry:

| Field | Meaning |
|---|---|
| `name` | the label in the results and in the gate rules |
| `type` | where and how it runs (section 3) |
| `ref` | the evaluator's name in the project's Foundry evaluator catalog (`builtin.*` for Microsoft's); registered by the pipeline when its file changes |
| `source` | the file in the repository it is registered from |
| `threshold` | the pass mark for one row |
| `path`, `kwargs` | `custom` only: the Python class to load and its arguments (the same shape as deepeval entries) |
| `exclude_criteria` | `rubric` only: generated criteria to remove (a new rubric version without them). Foundry always adds `general_quality`, which judges content again; exclude it for a tone-only rubric |

## 3. Evaluator types

| `type` | Runs in | File | Format | Scale |
|---|---|---|---|---|
| `builtin` | Foundry | none | Microsoft evaluator, for example `builtin.relevance`, `builtin.violence` | 1–5 (safety 0–7) |
| `prompt` | Foundry, judge model through the gateway | `eval/prompt/<name>.md` | a judge prompt with `{{query}}`, `{{response}}`, `{{ground_truth}}`, ending with the JSON output `{"result": <1-5>, "reason": "..."}` | 1–5 |
| `rubric` | Foundry, judge model through the gateway | `eval/rubric/<name>.md` | a plain-text brief; Foundry generates weighted criteria from it once. Tone and form only, never facts: the rubric does not see the ground truth | 0–1 |
| `code` | Foundry's Python sandbox | `evaluators/code/<name>.py` | `def grade(sample: dict, item: dict) -> float`, returning 0–1. Reads the agent's answer from the last assistant entry of `sample["output"]` and the expected outcome from `item["expected"]` (a JSON string in Foundry). No network; numpy, pandas, scikit-learn, rapidfuzz, pydantic and similar only | 0–1 |
| `custom` | the pipeline | `evaluators/custom/<module>.py` or `eval/custom/<module>.py` | a deepeval-style class: `__init__(threshold, **kwargs)`, `measure(case, llm=None)`, then `.score`, `.reason`, `.success`. `case` holds `id`, `query`, `ground_truth`, `expected`, `response` and the parsed `reply`; `llm` is a callable to the judge model through the gateway | any |

Example prompt judge (`eval/prompt/answer-correctness.md`):

```text
You check a bank assistant's answer against the approved answer.
Rate CORRECTNESS from 1 to 5: does the answer state the same facts as the approved answer, with nothing false?
5 - Same facts, nothing wrong ... 1 - Wrong or unrelated

Question:        {{query}}
Approved answer: {{ground_truth}}
Assistant's reply: {{response}}

Output Format (JSON):
{"result": <integer from 1 to 5>, "reason": "<one sentence>"}
```

Example code evaluator (`evaluators/code/action_match.py`, simplified):

```python
def grade(sample: dict, item: dict) -> float:
    expected = _expected(item).get("action") or "none"
    got = str(_reply(sample, item).get("action") or "none").lower()
    return 1.0 if got == expected else 0.0
```

Example custom evaluator (`eval/custom/llm_judges.py`, simplified):

```python
class LanguageAndToneMetric:
    def __init__(self, threshold=3, **_):
        self.threshold = threshold

    def measure(self, case, llm=None):
        out = json.loads(llm(TONE_PROMPT.format(query=case["query"], answer=case["reply"]["answer"])))
        self.score, self.reason = float(out["score"]), out["reason"]
        self.success = self.score >= self.threshold
        return self.score
```

## 4. Agent reply contract (for the exact checks)

```json
{"answer": "<text for the customer>",
 "action": "send_link | send_message | transfer_agent | none",
 "links": ["<service id>", "..."],
 "transfer_code": "<code or null>"}
```

In the POC the agent returns this as its answer text. In production it should come from tool calls
(`send_link(service_id)`, `transfer_agent(code)`, ...), with the code evaluators reading those.

## 5. How it runs in the pipeline

The evaluation section is one composite action, `.github/actions/evaluate` (`scripts/eval_pipeline.py`, in its own Python
environment from `scripts/requirements-eval.txt`), used by two pipelines:

| Pipeline | Mode | When | Evaluates | Effect |
|---|---|---|---|---|
| `agent-deploy` (`_agents.yml`, step after deploy) | `gate` | an agent's definition changed | the new version deploy just created | `register` switches the gateway only to versions that passed; otherwise the previous version stays live |
| `agent-eval` | `report` | nightly; a change to `evaluators/`, `eval/` or `evals.yaml`; by hand | the version the gateway serves | none; a failing evaluator fails the run |

Per agent version:

```text
1. register evaluators   prompt / code: a new version in the project's evaluator catalog when the file changed
                         rubric: generated once from the brief (delete it in Foundry to regenerate)
2. Foundry run           ONE run: the agent answers each row ONCE; every builtin / prompt / rubric / code evaluator
                         scores that same answer (rows sent flat, section 1)
3. custom                the pipeline runs the custom evaluators on exactly those answers (no new agent calls)
4. gate                  per evaluator: pass rate >= gate.min_pass_rate, and no drop > gate.max_regression against
                         the previous completed run of the same evaluation
5. report                GitHub summary (evaluator table, failing rows), per-row results artifact
                         (eval-results-<project>-<env>-<mode>), custom scores stored in Foundry as their own run
```

Both pipelines share a concurrency group per project and environment, so an evaluation never runs while that project is
being released. The live evaluation rule (sampled scoring of production answers) is set up outside the pipeline for now.

## 6. Mapping from the client's current schema

| Client field | Target field |
|---|---|
| `input.messages[].content` | `query` (multi-turn: `messages`) |
| `input.user_id` | `persona.user_id` (optional) |
| `expected_output.text_response` | `ground_truth` |
| `expected_output.text_response_2` | `ground_truth_alternates[]` |
| `expected_output.km_action` | `expected.action` |
| `service_id`, `service_id2`, `service_id3` | `expected.links[].service_id` |
| `button_name`, `button_name2`, `button_name3` | `expected.links[].button_name` (for reviewers; the label shown to customers comes from the link master) |
| `button_description*` | the link master, by `service_id` |
| `transferCode` | `expected.transfer.code` |
| `tools_called` | `expected.tools[]` (tool-use evaluator) |
| `SIT_URL`, `UAT_URL`, `PROD_URL` | `expected.links[].service_id`; the URL per environment comes from the link master |
| `km_name`, `area`, `scenario`, `intent_id` | `metadata.topic`, `metadata.scenario`, `metadata.source` |
| `expected_output.agent_name`, `metadata.agent_name` | `metadata.agent` |
| YAML `evaluators` with `type: deepeval`, `path`, `kwargs` | `type: custom`, `path`, `kwargs` (same shape) |
| YAML `dataset.name`, `dataset.path` | `datasets[].name`, `.path`, plus `.version` (round 17 → `version: "17"`) |
| `threshold: 3` (1–5 judges) | `threshold: 3` on `prompt` evaluators, `min_pass_rate` in the gate |

## 7. Findings (dev, 2026-11-30 to 2026-12-01)

- Rows sent to Foundry must be flat (section 1).
- Code evaluators run through the evals API of their `deployment_name`, which the AI gateway does not offer: they use a
  deployment inside the project. They call no model.
- For agent runs the answer is in the last assistant entry of `sample.output`; `output_text` is empty.
- A rubric without the ground truth must judge tone and form only; a brief that mentions facts makes it penalise correct
  facts it cannot check.
- Rubric generation always adds a `general_quality` criterion ("other important quality factors", always applicable)
  that marks down content even with a tone-only brief: `exclude_criteria: [general_quality]`.
- Rubric generation needs a model deployment inside the project; a written brief works, the agent as a source tripped
  the jailbreak filter.
- 10 rows × 9 Foundry evaluators took about 35 minutes; every judge call uses the project's gateway token budget, so
  evaluation needs its own budget in production.
- Prompt-based and code-based evaluators are in preview (`Foundry-Features: Evaluations=V1Preview`); rubric and builtin
  evaluators are generally available.
