# Developer portal with an agent registry (POC)

A self-hosted APIM developer portal that adds an **agent registry** to the usual API pages: an **Agent catalog**
(every agent, searchable and filterable) and an **Agent page** (one agent: what it does, how to call it, who may
call it and the role to ask for, its tools, limits, the version served, Active or Suspended, its latest evaluation
results and its docs). Design and options: the doc *Agent registry on the developer portal: feasibility*
(option B: the widgets read a small registry API behind the site's sign-in).

```
agent-deploy (release job)                         portal workflow (when portal/** changes)
  register ─► agent_registry.py build/publish        build.sh: Microsoft's release + overlay ─► dist/website
                 │ projects/<project>.json,                     │
                 │ docs/<agent>.md                               ▼
                 ▼                                   Static Web App (Entra sign-in for the whole site)
   storage container "registry" (private) ◄── reads ── /api/* ─► registry API (Functions, managed identity)
                                                     pages, APIs, try-it ─► APIM (as the managed portal)
```

- **Agent data never needs a portal rebuild, and no shared file.** Every agent-deploy release writes only its own
  project's file (`projects/<project>.json`) and its agents' docs to the registry container
  (`scripts/agent_registry.py publish`). The registry API combines the project files when a page asks for
  `agents.json`, so a new agent needs nothing but its own folder in Git, and releases of different projects never
  overwrite each other.
- **The portal itself** is Microsoft's open-source portal at the release pinned in `upstream.json`, plus this
  folder's overlay, rebuilt only when this folder changes.
- **No secrets in GitHub:** the build signs in to APIM through Azure Resource Manager with the pipeline's OIDC
  sign-in (`overlay/auth/authenticator.js` replaces the upstream client-secret path), and the site's deploy token is
  read at run time. The registry API reads storage with its managed identity; the storage account has key access
  turned off.

## Files

| Path | What it is |
|---|---|
| `upstream.json` | Microsoft's portal release we build (tag and commit, MIT licence) |
| `overlay/src/components/agent-registry/` | our widgets: `agent-catalog/`, `agent-page/`, the registry client, their design/publish/runtime modules |
| `overlay/auth/authenticator.js` | build-time ARM token from the Azure sign-in (no client secret) |
| `apply_overlay.py` | copies the overlay into the checkout and registers the widget modules (fails if upstream moved the anchors) |
| `build.sh` | checkout at the pinned commit, overlay, `npm ci`, publish against one APIM → `.build/upstream/dist/website` |
| `site/staticwebapp.config.json` | whole site behind Entra sign-in (single tenant), `/api/*` for signed-in users only |
| `registry-api/` | the registry API (Python Functions): `GET /api/registry/agents.json` (the project files combined on read), `GET /api/registry/docs/<agent>` |
| `infra/` | Terraform: registry storage, registry API (Flex Consumption), Static Web App (Standard), the link between them |
| `pages.py` | the two registry pages in APIM's portal content: `create`, `remove` (revert), `backup` |
| `setup_access.sh` | role assignments and the site's Entra sign-in (an owner and an Entra admin, once) |
| `../scripts/agent_registry.py` | builds and publishes the registry files (agent-deploy's release job) |
| `../.github/workflows/portal.yml` | builds and deploys the site and the registry API |

## Registry data (`agents.json`)

Per agent, gathered on every release (nothing typed by hand): name, display name, description, project and owners,
kind, model, tools and toolboxes (`agent.yaml`, `project.yaml`); endpoint, access and **who may invoke it**
(`invoke`: the gateway app role and/or Foundry Agent Consumer, as in `agent-meta-<agent>`), the version served and
the kill switch state (the gateway); the latest golden-set gate run and live evaluation run (Foundry: pass rate per
evaluator, date, report link); commit, run link and time. Everything in it is visible to every signed-in user, so it
holds no keys or secrets.

Refreshed by every agent-deploy release. Still to add: the nightly agent-eval run (evaluation scores) and the
kill-switch workflow (status), which today update the managed portal's pages but not the registry file.

## Setting it up (once per environment)

1. **Infrastructure** (Contributor on the resource group): `terraform -chdir=portal/infra init -backend-config=...`
   then `apply -var-file=dev.tfvars` (see `infra/dev.tfvars.example`).
2. **Access** (an owner and an Entra admin; the pipeline can't assign roles or change Entra):
   `portal/setup_access.sh <resource group> <suffix> <pipeline identity>`. It gives the registry API's identity
   Storage Blob Data Owner on the registry storage, the pipeline Storage Blob Data Contributor on the `registry`
   container, and creates the site's sign-in app registration (single tenant) with its ID and secret in the site's
   settings. The secret lives only there; rotate it yearly by re-running the script.
3. **Portal CORS** (APIM, once): add the site's address to APIM's portal CORS allowed origins (Azure portal: APIM >
   Developer portal > Portal settings > CORS, or `portalconfigs/default` `cors.allowedOrigins`), so the API and
   product pages can read APIM's portal backend from the site. Additive; revert by removing the entry.
4. **GitHub variables** on `agent-dev`: `REGISTRY_STORAGE_ACCOUNT`, `PORTAL_REGISTRY_API`, `PORTAL_SITE_NAME`
   (the Terraform outputs).
5. **Deploy:** run the portal workflow; run agent-deploy once (manual run) so every project publishes its file.
6. **Pages** (once; the content lives in APIM and is shared with the managed portal):
   `python portal/pages.py backup <file>` then `python portal/pages.py create` adds `/agents` (Agent catalog) and
   `/agent` (Agent page), copying the layout of the portal's APIs page; then run the portal workflow. The managed
   portal skips pages whose widgets it doesn't know (404 there), so they appear only on the self-hosted site; publish
   it once to confirm. Revert: `python portal/pages.py remove` and publish both portals again. The pages can also be
   placed by hand in the designer (`cd <build dir> && npm start`; category *Agent registry*).

## Open items (POC)

- Prove the build against a v2 gateway (the sandbox's Basic v2 instance) before uat and prd.
- Sign-in to APIM on the new site (try-it, subscriptions): add the site's address to the portal's own Entra app
  registration (the CORS part is step 3).
- Refresh the registry from agent-eval (nightly) and the kill-switch workflow.
- Upstream upgrades: bump `upstream.json`; `apply_overlay.py` fails if the anchors moved.
