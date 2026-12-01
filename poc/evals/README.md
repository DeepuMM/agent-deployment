# Eval POC: target eval schema (branch `poc/eval-target-schema` only, never merged)

One golden dataset, one config, five evaluator types and one gate, run against a new test agent so no existing agent
is touched.

| Type | Runs in | Here |
|---|---|---|
| `builtin` | Foundry | relevance, violence |
| `prompt` | Foundry (judge model through the gateway) | answer-correctness, answer-completeness, helpfulness (`evaluators/prompt/*.md`) |
| `rubric` | Foundry (judge model through the gateway) | tone-rubric, generated once from `evaluators/rubric/tone-brief.md` |
| `code` | Foundry's Python sandbox | action-match, link-match, transfer-match (`evaluators/code/*.py`) |
| `custom` | **the pipeline** | reply-format, language-tone (`evaluators/custom/*.py`, deepeval-style `measure()`) |

Flow (`run_poc.py`, workflow `.github/workflows/eval-poc.yml`): register the Foundry evaluators from the repo when they
change → new version of `eval-poc-agent` when its definition changes → one Foundry run: the agent answers each golden
row once, all Foundry evaluators score that answer → the pipeline runs the `custom` evaluators on the same answers →
one gate over all of them (pass rate per evaluator, and no drop beyond `max_regression` against the previous run) →
GitHub summary, per-row results artifact, custom scores stored in Foundry as their own run.

Runs on a push to this branch that changes `poc/evals/**`, or by hand (Actions › eval-poc › Run workflow, branch
`poc/eval-target-schema`). Locally: `python poc/evals/run_poc.py` (az login; Foundry User on `models-demo`).

Findings so far (dev, 2026-11-30 / 12-01):
- Rows sent to Foundry must be flat: a nested object or list anywhere in a row silently stops `{{item.query}}`
  substitution (the agent received the literal placeholder). The repo keeps the nested schema; `run_poc.py` sends nested
  fields as JSON strings and the code evaluators parse them back.
- Code evaluators run through the evals API of `deployment_name`; the gateway's model API does not offer it, so they use
  the project's own deployment (`code_evaluator_deployment`). They call no model.
- For agent runs the answer is in the last assistant entry of `sample.output` (`output_text` is empty).
- A rubric generated from a brief that mentions facts ("no invented rates") penalises correct facts it cannot verify:
  rubrics without the ground truth should judge tone and form only.
- Rubric generation needs a model deployment inside the project; using the agent itself as a source tripped the
  jailbreak filter, a written brief works.
- 10 rows × 9 Foundry evaluators took about 35 minutes; judges share the project's gateway token budget.
