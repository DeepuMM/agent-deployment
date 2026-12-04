# Agent registry in the developer portal

An **Agent registry** in the managed APIM developer portal (classic tiers): a page **Agent registry** in the main menu,
next to APIs and Products, with a catalog of every agent (searchable and filterable) and, per agent, what it does,
how to call it, **who may call it and the role to ask for**, its tools, limits, the version served, Active or
Suspended, its latest evaluation results and its docs. It is a **custom widget** of the managed portal: no
self-hosted portal, no extra site.

```
agent-deploy (release job)                       developer portal (managed, classic tier)
  register ─► agent_registry.py build/publish       page /agent-registry ─ custom widget cw-agent-registry (iframe)
                │ projects/<project>.json                │  the signed-in user's portal token
                │ docs/<agent>.md                        ▼
                ▼                                   gateway API /agent-registry (read-only)
  storage container "registry" (private) ◄─ reads ─   signed-in portal users only, CORS: the portal only,
                                                      APIM's managed identity (Storage Blob Data Reader)
```

- **A new agent needs nothing but its own folder in Git.** Every agent-deploy release writes only its own project's
  file and its agents' docs (`scripts/agent_registry.py publish`); the widget lists the project files and combines
  them when it loads. No shared file, no portal change, no widget redeploy.
- **Signed-in portal users only.** The widget gets the user's portal token from the portal and sends it to the
  gateway's `agent-registry` API, which asks the portal's own identity endpoint whether the token is valid; anonymous
  or invalid calls get 401 before storage is read. CORS admits the portal's origin only.
- **No keys.** The storage account has shared keys turned off; the pipeline writes and APIM reads with managed
  identities. The widget inserts every registry value as text, never as HTML.
- **Classic tiers only:** the managed portal accepts custom widgets on Developer, Basic, Standard and Premium (classic).
  On v2 tiers it doesn't; there a self-hosted portal would be needed (the registry data and API stay the same).

## When things are published

| What | When | By |
|---|---|---|
| a project's registry file (`projects/<project>.json`) and its agents' docs | every release of the project; every agent-eval run (scores); every suspend or activate of one of its agents (status) | agent-deploy (release job), agent-eval, kill-switch: `scripts/agent_registry.py publish` / `refresh` |
| the widget `cw-agent-registry` (to the portal's own storage) | when `portal/**` changes (merge to `main`: dev; release tag `v*`: dev, uat, prd); manual run: dev | agent-registry pipeline (`_registry.yml`) |
| the gateway API `agent-registry`, the page `/agent-registry`, the menu item, a portal publish | the same runs (each step is idempotent: create or update) | agent-registry pipeline |
| the registry storage | the same runs (Terraform, state `agent-registry-<env>.tfstate`) | agent-registry pipeline |

Agent changes never redeploy the widget or publish the portal: the widget reads the registry files when the page
opens.

## Files

| Path | What it is |
|---|---|
| `managed-widget/` | the custom widget (TypeScript, Vite, Microsoft's custom widget tools): `src/main.ts` (catalog and agent view), `src/registry.ts` (reads the gateway API), `deploy.js` (uploads it to the portal's storage with the Azure sign-in) |
| `managed-widget/registry_api.py` | the gateway API `agent-registry`: `create` / `remove` |
| `managed-widget/page.py` | the portal page `/agent-registry` and its menu item: `create` / `remove`; `publish` publishes the portal |
| `infra/` | Terraform: the registry storage (no shared keys) and its `registry` container |
| `setup_access.sh` | the two role assignments on the container (an owner, once per environment) |
| `../scripts/agent_registry.py` | `build`, `publish`, `refresh` (agent-deploy, agent-eval, kill-switch) |
| `../.github/workflows/agent-registry.yml`, `_registry.yml` | the agent-registry pipeline |

## Setting it up in an environment (once)

1. **Storage name:** GitHub variable `REGISTRY_STORAGE_ACCOUNT` on `agent-<env>` (`scripts/set_github_environment.sh
   <env> ... REGISTRY_STORAGE_ACCOUNT=<name>`): a new, globally unique name; the pipeline creates the account.
2. **Run the agent-registry pipeline** (manual run, or a release tag for uat and prd). The first run creates the
   storage, then stops at the access check with the command for step 3.
3. **Access** (an owner): `portal/setup_access.sh <resource group> <REGISTRY_STORAGE_ACCOUNT> <pipeline identity> <APIM name>`: the pipeline
   writes the container, APIM's identity reads it. Then run the pipeline again: API, widget, page, menu, publish.
4. **Data:** run agent-deploy once (manual run) so every project publishes its file; from then on releases keep it
   current.

Revert in an environment: `page.py remove` (menu item and page), `registry_api.py remove`, publish the portal; the
widget files under `custom-widgets/cw-agent-registry` in the portal's storage can stay unused or be deleted.

## Open items

- Confirm uat's tier: a v2 uat can't show the widget (custom widgets are classic tiers only).
- Before merging: remove the temporary `agent-registry-portal` branch trigger in `agent-registry.yml`.
