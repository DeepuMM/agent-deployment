"""Registry API: the agent registry files for the developer portal's Agent catalog and Agent page widgets.

  GET /api/registry/agents.json        every agent: the project files (projects/<project>.json) combined on read
  GET /api/registry/docs/<agent>       the agent's docs.md

agent-deploy writes only its own project's file and its agents' docs (scripts/agent_registry.py publish): there is no
shared file to update, so releases of different projects never overwrite each other. The combined list is cached for
30 seconds.

Linked to the portal's Static Web App as its backend ("bring your own functions"): the site forwards /api/* only for
signed-in users (staticwebapp.config.json) and the link restricts the function app to calls from the site. As a
second check, each request must carry the site's x-ms-client-principal header with the role "authenticated".
The files are read from a private blob container with the function app's managed identity (Storage Blob Data
Reader): no keys, no public blob access. App settings: REGISTRY_STORAGE_ACCOUNT, REGISTRY_CONTAINER (default registry)."""
import base64
import json
import logging
import os
import re
import time

import azure.functions as func
from azure.core.exceptions import ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import ContainerClient

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
AGENT = re.compile(r"^[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?$")
_container = None


def container() -> ContainerClient:
    global _container
    if _container is None:
        account = os.environ["REGISTRY_STORAGE_ACCOUNT"]
        _container = ContainerClient(f"https://{account}.blob.core.windows.net",
                                     os.environ.get("REGISTRY_CONTAINER", "registry"), credential=DefaultAzureCredential())
    return _container


def signed_in(req: func.HttpRequest) -> bool:
    header = req.headers.get("x-ms-client-principal")
    if not header:
        return False
    try:
        principal = json.loads(base64.b64decode(header))
    except ValueError:
        return False
    return "authenticated" in (principal.get("userRoles") or [])


def blob(name: str, content_type: str, req: func.HttpRequest) -> func.HttpResponse:
    if not signed_in(req):
        return func.HttpResponse("Sign in first.", status_code=401)
    try:
        data = container().download_blob(name).readall()
    except ResourceNotFoundError:
        return func.HttpResponse("Not found.", status_code=404)
    except Exception:   # storage or identity problem: logged, not shown to the caller
        logging.exception("registry read failed: %s", name)
        return func.HttpResponse("The registry is not available.", status_code=503)
    return func.HttpResponse(data, mimetype=content_type, charset="utf-8",
                             headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


_combined = {"at": 0.0, "body": None}


def combined() -> bytes:
    """Every project file in the container, as one list (the shape the widgets read)."""
    if _combined["body"] is not None and time.time() - _combined["at"] < 30:
        return _combined["body"]
    docs = []
    for item in container().list_blobs(name_starts_with="projects/"):
        if item.name.endswith(".json"):
            docs.append(json.loads(container().download_blob(item.name).readall()))
    agents_ = sorted((a for d in docs for a in d.get("agents", [])), key=lambda a: (a["project"]["name"], a["name"]))
    body = json.dumps({"schema": 1, "environment": ", ".join(sorted({d.get("environment", "") for d in docs})),
                       "gateway": docs[0].get("gateway") if docs else None,
                       "generated": max((d.get("generated", "") for d in docs), default=None),
                       "projects": sorted(d.get("project") for d in docs), "agents": agents_}).encode()
    _combined.update(at=time.time(), body=body)
    return body


@app.route(route="registry/agents.json", methods=["GET"])
def agents(req: func.HttpRequest) -> func.HttpResponse:
    if not signed_in(req):
        return func.HttpResponse("Sign in first.", status_code=401)
    try:
        body = combined()
    except Exception:   # storage or identity problem: logged, not shown to the caller
        logging.exception("registry read failed: projects")
        return func.HttpResponse("The registry is not available.", status_code=503)
    return func.HttpResponse(body, mimetype="application/json", charset="utf-8",
                             headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@app.route(route="registry/docs/{agent}", methods=["GET"])
def docs(req: func.HttpRequest) -> func.HttpResponse:
    agent = req.route_params.get("agent", "")
    if not AGENT.match(agent):
        return func.HttpResponse("Not found.", status_code=404)
    return blob(f"docs/{agent}.md", "text/markdown", req)
