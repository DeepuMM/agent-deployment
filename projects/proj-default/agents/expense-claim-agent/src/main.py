# Expense claim agent: a hosted (code) agent built like basic-code-agent (Microsoft Agent Framework, Foundry hosting),
# whose skills come from its Foundry toolbox (agent.yaml toolboxes; skills released by skills-release).
#
# - The model is the project's gateway connection ("<connection>/<model>", AZURE_AI_MODEL_DEPLOYMENT_NAME, set by the
#   pipeline from agent.yaml `model`), so every model call goes through the AI gateway.
# - Skills, loaded once at startup (README: Agents on toolboxes, option 1): the toolbox (TOOLBOX_ENDPOINT, set by the
#   pipeline) serves each skill's default version. When the container starts, this agent reads the toolbox's skill
#   list (with a SHA-256 per file), downloads each skill's archive, checks every file against its digest, unpacks it
#   locally and serves it as a file-based skill, so the skill's scripts can run here, in this container (Agent
#   Framework never runs scripts it receives over MCP directly). It keeps those skills for the container's lifetime:
#   a skill version promoted later reaches it when Foundry starts a new container (e.g. the next agent version).
# - The must-follow rules are in INSTRUCTIONS (always applied); the skill holds the procedure and the limits table.

import asyncio
import base64
import hashlib
import io
import json
import logging
import os
import subprocess
import sys
import tempfile
import zipfile
from typing import Any

import httpx
from agent_framework import Agent, FileSkillsSource, SkillsProvider, SkillsSource
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

# Local runs only: Foundry sets FOUNDRY_PROJECT_ENDPOINT (and the pipeline TOOLBOX_ENDPOINT) in the hosted container.
load_dotenv()

log = logging.getLogger("expense-claim-agent")
credential = DefaultAzureCredential()

INSTRUCTIONS = """You are the expense claim assistant for employees.

Rules (always apply):
- Answer only questions about expense and travel claims. For anything else, say you can only help with expense claims.
- You only say whether a claim is within policy; you never approve or reject one. When someone asks you to approve
  a claim, say plainly that you don't approve claims and that their approver decides, then say whether it is within
  policy. Otherwise don't mention the approver.
- When a claim breaks a clear rule (no receipt for anything over 500 THB, submitted more than 30 days after the
  expense, or not reimbursed at all), say so plainly: the rule decides.
- Keep answers short (two or three sentences) and quote the limit that applies.
- Reply in the language the employee wrote in; quote limits exactly as the policy states them.
- For a concrete claim (amounts, nights, days or dates), use the expense-claim-check skill: load it, follow its steps,
  and run its script to compare the claim with the limit. Never guess a limit: take it from the skill.
- If the skill is not available, say you can't check the claim right now instead of guessing."""


# ----------------------------------------------------------------------------- skills from the toolbox
def run_script(skill, script, args=None) -> str:
    """Run a skill's Python script in this container: no shell, a 30-second limit, the skill's folder as working
    directory. Arguments: a list (passed as is) or a mapping (each key becomes --key value)."""
    argv = []
    if isinstance(args, dict):
        for k, v in args.items():
            flag = "--" + str(k).lstrip("-").replace("_", "-")
            if v is True:
                argv.append(flag)
            elif v not in (None, False):
                argv += [flag, str(v)]
    elif isinstance(args, (list, tuple)):
        argv = [str(x) for x in args]
    elif args:
        argv = str(args).split()
    folder = getattr(skill, "path", None) or os.path.dirname(script.full_path)   # the skill's own folder
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        r = subprocess.run([sys.executable, script.full_path, *argv], cwd=folder, env=env, capture_output=True,
                           text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return "The script did not finish within 30 seconds."
    log.info("script %s %s: exit %s", os.path.basename(script.full_path), argv, r.returncode)
    return r.stdout.strip() if r.returncode == 0 else f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[:1000]}"


class ToolboxSkillsSource(SkillsSource):
    """The skills of one Foundry toolbox, loaded once, as local file-based skills (see the top of this file)."""

    def __init__(self, endpoint: str):
        self.endpoint = endpoint
        self.root = tempfile.mkdtemp(prefix="skills-")
        self.loaded: dict[str, dict[str, str]] = {}    # skill -> {relative path: sha256}
        self._inner: FileSkillsSource | None = None
        self.error: str | None = None

    def _rpc(self, method: str, params: dict | None = None) -> dict:
        token = credential.get_token("https://ai.azure.com/.default").token
        r = httpx.post(self.endpoint, timeout=60, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                       headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                                "Accept": "application/json, text/event-stream", "Foundry-Features": "Skills=V1Preview"})
        text = r.text
        if text.lstrip().startswith(("event:", "data:")):   # streamable HTTP: the JSON-RPC message is in data: lines
            text = "\n".join(line[5:].strip() for line in text.splitlines() if line.startswith("data:"))
        body = json.loads(text) if text.strip() else {}
        if r.status_code != 200 or "error" in body:
            raise RuntimeError(f"toolbox {method}: HTTP {r.status_code} {json.dumps(body.get('error') or text)[:300]}")
        return body["result"]

    def load(self) -> None:
        """Download what the toolbox serves (each skill's default version), checking every file's SHA-256."""
        listing = self._rpc("skills/list").get("skills") or []
        served = {}
        for s in listing:
            name = s["frontmatter"]["name"]
            served[name] = {r["uri"].split(f"skill://{name}/", 1)[1]: r["digest"] for r in s.get("resources") or []}
        target = self.root
        for name, files in served.items():
            content = self._rpc("resources/read", {"uri": f"skill://{name}.zip"})["contents"][0]
            archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(content["blob"])))
            for rel, digest in files.items():   # only the listed files, each checked against its digest
                data = archive.read(rel)
                if "sha256:" + hashlib.sha256(data).hexdigest() != digest:
                    raise RuntimeError(f"skill {name}: {rel} does not match the digest the toolbox listed")
                path = os.path.realpath(os.path.join(target, name, rel))
                if not path.startswith(os.path.realpath(target) + os.sep):
                    raise RuntimeError(f"skill {name}: unsafe path {rel}")
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as fh:
                    fh.write(data)
        self._inner = FileSkillsSource(target, script_runner=run_script)
        self.loaded, self.error = served, None
        log.info("skills loaded from the toolbox: %s", {n: sorted(f) for n, f in served.items()})

    async def get_skills(self, context) -> list[Any]:
        # Loaded once. Only if the toolbox couldn't be reached at startup is the load tried again, on the next
        # request, until it succeeds; after that the skills never change for this container.
        if self._inner is None:
            try:
                await asyncio.to_thread(self.load)
            except Exception as e:   # the agent says it can't check the claim instead of guessing
                self.error = str(e)[:500]
                log.warning("toolbox skills not loaded: %s", self.error)
        return await self._inner.get_skills(context) if self._inner else []


def build_agent() -> Agent:
    # Settings come from environment variables: agent.yaml `environment`, env/<environment>.env, and the platform's
    # (PLATFORM_ENVIRONMENT, PLATFORM_PROJECT, AI_GATEWAY_URL, AZURE_AI_MODEL_DEPLOYMENT_NAME, TOOLBOX_ENDPOINT, ...).
    model_name = os.getenv("AZURE_AI_MODEL_DEPLOYMENT_NAME")
    endpoint = os.getenv("TOOLBOX_ENDPOINT")
    if not model_name or not endpoint:
        raise RuntimeError("AZURE_AI_MODEL_DEPLOYMENT_NAME and TOOLBOX_ENDPOINT are set by the pipeline "
                           "(agent.yaml model and toolboxes).")
    skills = ToolboxSkillsSource(endpoint)
    try:   # at startup; if the toolbox can't be reached now, get_skills tries again on the next request
        skills.load()
    except Exception as e:
        skills.error = str(e)[:500]
        log.warning("toolbox skills not loaded at startup: %s", skills.error)
    log.info("starting in %s (project %s), toolbox %s", os.getenv("PLATFORM_ENVIRONMENT", "local"),
             os.getenv("PLATFORM_PROJECT", "-"), os.getenv("TOOLBOX_NAME", endpoint))

    def skills_status() -> str:
        """The skills this agent has loaded from its toolbox: each skill's files and their SHA-256."""
        return json.dumps({"toolbox": os.getenv("TOOLBOX_NAME"), "skills": skills.loaded, "error": skills.error})

    return Agent(
        client=FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], model=model_name,
                                 credential=credential),
        instructions=INSTRUCTIONS,
        tools=[skills_status],
        # Unattended (no one to approve tool calls); skills come from the toolbox released by skills-release.
        context_providers=[SkillsProvider(skills, disable_caching=True, disable_load_skill_approval=True,
                                          disable_read_skill_resource_approval=True,
                                          disable_run_skill_script_approval=True)],
        # History is managed by the hosting infrastructure, so the service doesn't store it.
        default_options={"store": False},
    )


def main():
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "WARNING"))
    ResponsesHostServer(build_agent()).run()


if __name__ == "__main__":
    main()
