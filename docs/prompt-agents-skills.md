# Prompt agents and skills (toolboxes)

How a **prompt agent** uses project skills from a Foundry toolbox, with a native model deployment or with the
**admin connected model** through the AI gateway (`<connection>/<model>`, for example
`proj-default-models/gpt-5.4-mini`). Tested on 2026-12-09 in dev (Foundry account `az-aif-tst-model-npr-01`).

## Summary

A prompt agent uses toolbox skills when the toolbox has a **shell tool that lists the skills** (`shell: true` in the
toolbox definition). The agent attaches the toolbox's MCP endpoint as an ordinary MCP tool. No Copilot harness, no
connection, no role, no gateway workaround; native and connected models alike; the skills' scripts run in the shell
tool's sandbox; a skill release reaches the agent on its next request, without a new agent version.

| Toolbox | Prompt agent, native model | Prompt agent, admin connected model | Hosted agents |
|---|---|---|---|
| skills only (`shell: false`, the default) | ❌ `400 A user error occurred while executing a tool call` | ❌ same | ✅ |
| skills + skills shell tool (`shell: true`) | ✅ | ✅ | ✅ unchanged |

## The toolbox

What skills-release creates for a toolbox with `shell: true` (released version):

```json
{
  "tools": [{
    "type": "shell", "name": "skills",
    "environment": {
      "type": "container_auto",
      "skills": [{"type": "skill_reference", "skill_id": "skill_..."}],
      "network_policy": {"type": "disabled"}
    }
  }],
  "skills": [{"type": "skill_reference", "name": "expense-claim-check"}]
}
```

- The toolbox lists the skills in the shell tool's description ("Available skills: ..."). The model calls the tool
  with `{"action": "prepare", "name": "<skill>", "relative_path": "SKILL.md"}` ("Skill instructions loaded"), follows
  the skill, and runs its scripts with `{"action": "execute", "name": "<skill>", "command": "python scripts/..."}`.
- **The shell environment decides which skill version is served**, not the toolbox's `skills` list: a skill ID alone
  follows the skill's default version; with `version` it is pinned. skills-release pins both to the candidate
  versions in a candidate toolbox version and leaves both unpinned in the released version.
- The environment must be complete (`container_auto` and the skill IDs). A shell tool with an empty environment, or
  a toolbox with skills and no shell tool (or only `code_interpreter`), fails with the 400 above.
- Hosted agents read the skills as before (`skills/list`, `resources/read`, the skill's archive) and are not
  affected by the tool. A hosted agent could also call it (`tools/call skills`), which runs the scripts in Foundry's
  sandbox; not used today.

This is the shape the Foundry portal creates when a skill is added to an agent's toolbox (agent
`magenta-agent-1jpd6pnd1v` in `models-demo`).

## The prompt agent

```yaml
# projects/<project>/agents/<agent>/agent.yaml
toolboxes: [expense-policy]          # toolboxes of this project with shell: true
```

agent-deploy adds one MCP tool per toolbox:

```json
{"type": "mcp", "server_label": "toolbox_expense_policy",
 "server_url": "<project endpoint>/toolboxes/expense-policy/mcp?api-version=v1", "require_approval": "never"}
```

The consumer endpoint serves the toolbox's default version, so the agent gets each skill's default version. Foundry
calls it without a connection; the agent's identity needs no role. `validate` refuses a prompt agent on a toolbox
without `shell: true`; deploy stops if the toolbox's default version in Foundry has no shell tool yet.

## Skill updates

1. A skill change is merged; skills-release publishes a new skill version and a candidate toolbox version pinned to
   it, and tests it.
2. On approval the skill's default version moves.
3. The released toolbox version references the skill without a version, so its next request serves the new default:
   prompt agents get it on their next request, **without an agent deployment**. A conversation in progress keeps the
   skill text it already loaded. Rollback is moving the default back.

Checked with a test skill whose v1 and v2 answered differently: the same toolbox and agent answered with v1, then
with v2 after only the skill's default moved.

## Tests (2026-12-09)

All with temporary toolboxes and agents, deleted afterwards.

| Test | Result |
|---|---|
| Portal agent (`model-router`), its toolbox (shell + skill `tone`) | ✅ `prepare tone` → answered in the skill's tone |
| Same toolbox, prompt agents on native `gpt-5.4-mini` and connected `platform-models/gpt-5.4-mini` | ✅ both |
| Toolbox created by API, shell tool with empty environment (stored as `type: unknown`) | ❌ 400 |
| Toolbox: shell (full environment) + `dispute-triage` (markdown only), native and connected | ✅ 2/2 each: `prepare dispute-triage`, answer as the skill says |
| The pipeline's own code (`create_toolbox_version`, `toolbox_tools`), `expense-claim-check`, native and connected | ✅ `prepare`, then `execute python scripts/check_claim.py ...` → "1,500 THB over in total" |
| Toolbox: skill + `code_interpreter` (no shell), direct | ❌ 400; tools-only toolbox (`card-servicing`) ✅ |
| Shell toolbox read as a hosted agent does (`skills/list`, archive, `resources/read`) | ✅ unchanged; `tools/call skills` also works |
| Skill version: shell `skill_id` only, default moved v1 → v2 | ✅ followed the default |

Earlier routes that do not work here (for reference):

- `{"type": "toolbox", ...}` as an agent tool: native model `400 Invalid value: 'toolbox'`; connected model
  `400 The following tools are not supported with BYO model: toolbox`.
- `skills` on the agent without a harness: stored, not used by the model.
- Copilot harness (`microsoft_copilot_preview`, also type `foundry`): `403 ... not enabled for this subscription`.

## Testing tip

Foundry's MCP client caches a server's tool list for about 5 minutes per URL (`ttlMs: 300000`). After changing what a
toolbox (or any MCP server) serves, test with a new toolbox name or a different URL, or wait.
