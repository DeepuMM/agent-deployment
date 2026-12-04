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

## Files

| Path | What it is |
|---|---|
| `managed-widget/` | the custom widget (TypeScript, Vite, Microsoft's custom widget tools): `src/main.ts` (catalog and agent view), `src/registry.ts` (reads the gateway API), `deploy.js` (uploads it to the portal's storage with the Azure sign-in) |
| `managed-widget/registry_api.py` | the gateway API `agent-registry`: `create` / `remove` |
| `managed-widget/page.py` | the portal page `/agent-registry` with the widget: `create` / `remove` |
| `infra/` | Terraform: the registry storage (no shared keys) and its `registry` container |
| `setup_access.sh` | the two role assignments on the container (an owner, once) |
| `../scripts/agent_registry.py` | builds and publishes each project's registry file (agent-deploy's release job) |

## Setting it up (once per environment)

1. **Storage** (Contributor on the resource group): `terraform -chdir=portal/infra init -backend-config=...` then
   `apply -var-file=<env>.tfvars` (see `infra/dev.tfvars.example`).
2. **Access** (an owner): `portal/setup_access.sh <resource group> <suffix> <pipeline identity> <APIM name>`: the
   pipeline writes the container, APIM's identity reads it.
3. **GitHub variable** `REGISTRY_STORAGE_ACCOUNT` on `agent-<env>`; run agent-deploy once (manual run) so every project
   publishes its file.
4. **Gateway API:** `python portal/managed-widget/registry_api.py create` (APIM_* and REGISTRY_STORAGE_ACCOUNT set).
5. **Widget:** in `portal/managed-widget`, `npm install`, then `ARM_ACCESS_TOKEN=$(az account get-access-token
   --resource https://management.azure.com/ --query accessToken -o tsv) npm run deploy`.
6. **Page and menu:** `python portal/managed-widget/page.py create`; add "Agent registry" to the main menu after
   Products (the portal's editor, or the `navigation` document's `main` items); publish the portal.

Revert: remove the menu item, `page.py remove`, `registry_api.py remove`, delete `custom-widgets/cw-agent-registry`
in the portal's storage (or leave it unused), publish the portal.

## Open items

- Run steps 4–6 from a pipeline (today they are scripts) for uat and prd.
- Refresh the registry from agent-eval (nightly scores) and the kill-switch workflow (status), as releases do.
- Confirm uat's tier: a v2 uat can't show the widget.
