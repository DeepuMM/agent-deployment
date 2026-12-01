# Target eval schema

The schema proved in the eval POC (branch `poc/eval-target-schema`, folder `poc/evals/`): a golden dataset, one eval
config per agent, five evaluator types and one gate, run from the pipeline against a Foundry agent.

## 1. Dataset row (golden set)

File: `datasets/<name>.jsonl`, one JSON object per line.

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

File: `eval-<agent>.yaml`, one per agent.

```yaml
name: eval-poc
project: models-demo
agent:
  name: eval-poc-agent
  model: platform-models/gpt-5.4-mini
  instructions: agent/instructions.md
judge_model: platform-models/gpt-5.4-mini      # LLM judges, through the AI gateway
rubric_generation_model: gpt-5.4-mini          # one-off rubric authoring: a deployment inside the project
code_evaluator_deployment: gpt-5.4-mini        # runs the code evaluators; they call no model

datasets:
  - {name: eval-poc-golden, version: "1", path: datasets/golden.jsonl}

evaluators:
  - {name: relevance,           type: builtin, ref: builtin.relevance}
  - {name: violence,            type: builtin, ref: builtin.violence}
  - {name: answer-correctness,  type: prompt,  ref: poc-answer-correctness,  source: evaluators/prompt/answer-correctness.md,  threshold: 3}
  - {name: answer-completeness, type: prompt,  ref: poc-answer-completeness, source: evaluators/prompt/answer-completeness.md, threshold: 3}
  - {name: helpfulness,         type: prompt,  ref: poc-helpfulness,         source: evaluators/prompt/helpfulness.md,         threshold: 3}
  - {name: tone-rubric,         type: rubric,  ref: poc-tone-rubric,         source: evaluators/rubric/tone-brief.md}
  - {name: action-match,        type: code,    ref: poc-action-match,        source: evaluators/code/action_match.py,   threshold: 1.0}
  - {name: link-match,          type: code,    ref: poc-link-match,          source: evaluators/code/link_match.py,     threshold: 1.0}
  - {name: transfer-match,      type: code,    ref: poc-transfer-match,      source: evaluators/code/transfer_match.py, threshold: 1.0}
  - {name: reply-format,        type: custom,  path: evaluators.custom.reply_format.ReplyFormatMetric,     kwargs: {threshold: 1.0}}
  - {name: language-tone,       type: custom,  path: evaluators.custom.llm_judges.LanguageAndToneMetric, kwargs: {threshold: 3}}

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
| `ref` | the evaluator's name in the Foundry evaluator catalog (`builtin.*` for Microsoft's) |
| `source` | the file in the repository it is registered from |
| `threshold` | the pass mark for one row |
| `path`, `kwargs` | `custom` only: the Python class to load and its arguments (the same shape as deepeval entries) |

## 3. Evaluator types

| `type` | Runs in | File | Format | Scale |
|---|---|---|---|---|
| `builtin` | Foundry | none | Microsoft evaluator, for example `builtin.relevance`, `builtin.violence` | 1–5 (safety 0–7) |
| `prompt` | Foundry, judge model through the gateway | `evaluators/prompt/<name>.md` | a judge prompt with `{{query}}`, `{{response}}`, `{{ground_truth}}`, ending with the JSON output `{"result": <1-5>, "reason": "..."}` | 1–5 |
| `rubric` | Foundry, judge model through the gateway | `evaluators/rubric/<name>.md` | a plain-text brief; Foundry generates weighted criteria from it once. Tone and form only, never facts: the rubric does not see the ground truth | 0–1 |
| `code` | Foundry's Python sandbox | `evaluators/code/<name>.py` | `def grade(sample: dict, item: dict) -> float`, returning 0–1. Reads the agent's answer from the last assistant entry of `sample["output"]` and the expected outcome from `item["expected"]` (a JSON string in Foundry). No network; numpy, pandas, scikit-learn, rapidfuzz, pydantic and similar only | 0–1 |
| `custom` | the pipeline | `evaluators/custom/<module>.py` | a deepeval-style class: `__init__(threshold, **kwargs)`, `measure(case, llm=None)`, then `.score`, `.reason`, `.success`. `case` holds `id`, `query`, `ground_truth`, `expected`, `response` and the parsed `reply`; `llm` is a callable to the judge model through the gateway | any |

Example prompt judge (`evaluators/prompt/answer-correctness.md`):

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

Example custom evaluator (`evaluators/custom/llm_judges.py`, simplified):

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

## 5. How a run works

```text
1. register evaluators   repo files → Foundry evaluator catalog (prompt, code, rubric), only when they change
2. agent                 a new agent version only when its definition changes
3. Foundry run           ONE run: the agent answers each row ONCE; every builtin / prompt / rubric / code evaluator
                         scores that same answer (one result row per question, all scores in it)
4. custom                the pipeline runs the custom evaluators on exactly those answers (no new agent calls)
5. gate                  per evaluator: pass rate >= min_pass_rate, and no drop > max_regression vs the previous run
6. report                GitHub summary (evaluator table + per-row table), per-row results JSONL artifact,
                         custom scores stored in Foundry as their own run, link to the Foundry report
```

Triggers: release of a new agent version (gate), a change to the dataset or evaluators (report), a schedule
(regression), and an evaluation rule for live answers (reference-free evaluators only, on a sample).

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

## 7. Findings from the POC (dev, 2026-11-30 to 2026-12-01)

- Rows sent to Foundry must be flat (section 1).
- Code evaluators run through the evals API of their `deployment_name`, which the AI gateway does not offer: they use a
  deployment inside the project. They call no model.
- For agent runs the answer is in the last assistant entry of `sample.output`; `output_text` is empty.
- A rubric without the ground truth must judge tone and form only; a brief that mentions facts makes it penalise correct
  facts it cannot check.
- Rubric generation needs a model deployment inside the project; a written brief works, the agent as a source tripped
  the jailbreak filter.
- 10 rows × 9 Foundry evaluators took about 35 minutes; every judge call uses the project's gateway token budget, so
  evaluation needs its own budget in production.
- Prompt-based and code-based evaluators are in preview (`Foundry-Features: Evaluations=V1Preview`); rubric and builtin
  evaluators are generally available.
