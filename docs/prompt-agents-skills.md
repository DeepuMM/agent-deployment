# Prompt agents and skills (toolboxes)

Whether a **prompt agent** can use project skills, served by a Foundry toolbox or attached directly, with a model
deployed in the Foundry account (native) or with the **admin connected model** through the AI gateway
(`<connection>/<model>`, for example `proj-default-models/gpt-5.4-mini`). Tested on 2026-12-09 in `proj-default`
(dev, Foundry account `az-aif-tst-model-npr-01`).

## Summary

| Route | Native model | Admin connected model |
|---|---|---|
| Toolbox attached as a tool | ❌ not resolved at run time | ❌ refused: not supported with BYO models |
| Toolbox endpoint attached as an MCP tool | ❌ no tools to call (skills are MCP resources) | ❌ same |
| Skills attached directly (`skills`), no harness | ❌ stored, not used by the model | ❌ same |
| Copilot harness (`harness: microsoft_copilot_preview`) + skills | ❌ not enabled for this subscription | ❌ not enabled for this subscription |
| **Hosted agent loading the toolbox itself** | ✅ | ✅ (`expense-claim-agent`) |

**A prompt agent can't use toolbox skills in this subscription**, with or without scripts in the skill: a skill
that is only a `SKILL.md` behaves the same. With the admin connected model, Foundry refuses the toolbox by name:

> The following tools are not supported with BYO model: toolbox. Please remove these tools or use a standard model
> deployment.

"BYO model" is Foundry's term for a model reached through a connection (our admin connected models). Use a hosted
agent for skills, or put the skill's text in the prompt agent's instructions (see [Options](#options)).

## What a toolbox serves

A toolbox's MCP endpoint (`<project endpoint>/toolboxes/<toolbox>/mcp?api-version=v1`) serves skills as MCP
**resources**, not tools:

| MCP request | Result (toolbox with one markdown-only skill) |
|---|---|
| `initialize` | server "Foundry Toolbox MCP", capabilities `tools`, `resources`, extension `io.modelcontextprotocol/skills` |
| `tools/list` | `[]`: no tools (a toolbox also serves tools only when it has tools, e.g. `code_interpreter`) |
| `resources/list` | `skill://<skill>/SKILL.md` (entry document), `skill://index.json` (skill index), and `skill://<skill>.zip` for multi-file skills |
| `prompts/list` | method not found |

A prompt agent's MCP tool gives the model the server's **tools** only, so a toolbox attached that way offers the
model nothing to read a skill with. Hosted agents read the resources in their own code (Agent Framework
`FoundryToolbox`, or the download in `expense-claim-agent/src/main.py`), which is why they work with any model.

## Tests (2026-12-09)

Temporary toolbox `skilltest-md` with `dispute-triage` version 2 (a single `SKILL.md`: classify a card dispute;
for fraud, ask only for confirmation that the card is still in the customer's possession) and temporary prompt
agents; all deleted afterwards. Each pair differed only in the model: `gpt-5.4-mini` (native deployment) or
`proj-default-models/gpt-5.4-mini` (admin connected model, through the gateway). Question: "There is a charge on my
card that I did not make. Classify my dispute and tell me what evidence you need from me." An answer that used the
skill asks only about the card's possession; the answers below asked for long generic lists.

| Agent definition (`tools` / `skills`) | Native model | Admin connected model |
|---|---|---|
| `{"type": "toolbox", "name": "skilltest-md"}` (also `toolbox_name`, `toolbox: {name}`, `toolbox_reference`, with `version`) | created (stored as given, not validated); run: `400 Invalid value: 'toolbox'. Supported values are: 'code_interpreter', ..., 'mcp', ...` | created; run: `400 The following tools are not supported with BYO model: toolbox` |
| `{"type": "mcp", "server_url": "<toolbox MCP endpoint>", "require_approval": "never"}` | run: `400 A user error occurred while executing a tool call` | same |
| `skills: [{"name": "dispute-triage", "version": "2"}]`, no harness | created; the model didn't get the skill (generic answer, 2 of 2 tries) | same (2 of 2) |
| `skills: [{"name": "expense-claim-check", ...}]`, no harness | the model didn't get the limits table | same |
| `harness: {"type": "microsoft_copilot_preview"}` + skills | `403 Agent creation with kind 'prompt' and harness type 'microsoft_copilot_preview' is not enabled for this subscription` | same |

Notes:

- Creating a harness agent first needs the preview header `Foundry-Features: MicrosoftCopilot=V1Preview` (without
  it: `preview_feature_required`); with it, the subscription check above refuses. `scripts/agent_pipeline.py`
  doesn't send this header yet.
- Without the harness, some answers claimed "I used the dispute-triage skill" although the skill's content never
  reached the model: don't judge skill use by what the agent says, check the answer against the skill's content.
- The MCP-tool error is the toolbox call failing (no authenticated connection for the toolbox); with
  authentication it would still find no tools (`tools/list` is empty).

## Options

| Need | Do this |
|---|---|
| A prompt agent that follows a markdown-only skill | put the skill's text in the agent's instructions (`instructions_file`). Works with any model, including connected ones; the text is released with the agent, not by skills-release |
| Skills released and versioned on their own (skills-release), any model | a **hosted agent** that loads the toolbox: option 1 (load at startup, scripts run) or option 2 (`FoundryToolbox`, read on each request, no scripts). See the README, "Agents on toolboxes" |
| Prompt agents with toolbox skills | Microsoft must enable the Copilot harness for the subscription; even then, Foundry's message says toolboxes aren't supported with BYO models, so plan on a native model deployment for such agents. Ask Microsoft (support request or account team) about both |

What `validate` checks today: a prompt agent with `toolboxes` must set `harness: microsoft_copilot_preview`; deploy
then fails while the harness isn't enabled. It doesn't yet stop a prompt agent with `toolboxes` on a connected
model.

## Reproduce

Toolbox MCP endpoint, as anyone with Foundry User on the project:

```bash
T=$(az account get-access-token --resource https://ai.azure.com --query accessToken -o tsv)
URL="https://az-aif-tst-model-npr-01.services.ai.azure.com/api/projects/proj-default/toolboxes/<toolbox>/mcp?api-version=v1"
for m in initialize tools/list resources/list; do
  curl -s -X POST "$URL" -H "Authorization: Bearer $T" -H "Foundry-Features: Toolboxes=V1Preview,Skills=V1Preview" \
    -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$m\",\"params\":{\"protocolVersion\":\"2025-06-18\",\"capabilities\":{},\"clientInfo\":{\"name\":\"probe\",\"version\":\"1\"}}}"; echo
done
```

Prompt agent with a toolbox on the connected model (Python, `azure-ai-projects`):

```python
from azure.identity import AzureCliCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition

ep = "https://az-aif-tst-model-npr-01.services.ai.azure.com/api/projects/proj-default"
feat = {"Foundry-Features": "Toolboxes=V1Preview,Skills=V1Preview"}
project = AIProjectClient(endpoint=ep, credential=AzureCliCredential())
v = project.agents.create_version(agent_name="tbtest", headers=feat, definition=PromptAgentDefinition({
    "kind": "prompt", "model": "proj-default-models/gpt-5.4-mini", "instructions": "Use your skills.",
    "tools": [{"type": "toolbox", "name": "<toolbox>"}]}))
project.get_openai_client().responses.create(input="...", extra_headers=feat,
    extra_body={"agent_reference": {"name": "tbtest", "version": str(v.version), "type": "agent_reference"}})
# -> 400 The following tools are not supported with BYO model: toolbox
project.agents.delete(agent_name="tbtest")
```
