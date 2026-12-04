"""The portal's two agent registry pages in APIM's portal content (shared by the self-hosted and the managed portal).

  pages.py create        /agents (Agent catalog widget) and /agent (Agent page widget), if missing
  pages.py remove        deletes both pages and their documents (the revert)
  pages.py backup <file> every portal content item, as JSON (take one before create or remove)

Each page copies the layout of the portal's own APIs page (/apis): its section, grid and spacing, with our widget in
place of the API list. The managed portal skips pages whose widgets it doesn't know (404 there), so they appear only
on the self-hosted site. After create or remove, rebuild the self-hosted site (portal workflow); publish the managed
portal once to confirm it is unaffected. Needs APIM_SUBSCRIPTION_ID, APIM_RESOURCE_GROUP, APIM_NAME and Azure sign-in."""
import copy
import json
import os
import random
import string
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
from agent_pipeline import arm  # noqa: E402

PAGES = [("/agents", "Agents: Catalog", "Agents", {"type": "agent-catalog", "agentPageUrl": "/agent"}),
         ("/agent", "Agents: Details", "Agent", {"type": "agent-page", "catalogUrl": "/agents"})]


def items(kind):
    return arm("GET", f"contentTypes/{kind}/contentItems").json().get("value", [])


def pages_by_permalink():
    return {p["properties"]["en_us"]["permalink"]: p for p in items("page")}


def rid():
    return "".join(random.choice(string.ascii_lowercase) for _ in range(10))


def create():
    pages = pages_by_permalink()
    apis = pages.get("/apis") or sys.exit("no /apis page to copy the layout from")
    template = arm("GET", apis["properties"]["en_us"]["documentId"]).json()["properties"]
    for permalink, title, heading, widget in PAGES:
        if permalink in pages:
            print(f"{permalink}: exists ({pages[permalink]['name']})")
            continue
        doc = copy.deepcopy(template)
        section = doc["nodes"][0]; grid = section["nodes"][0]; cell = grid["nodes"][0]
        for node in (section, grid, cell):
            node["styles"]["instance"]["id"] = rid()
        cell["nodes"][0]["nodes"][0]["nodes"][0]["text"] = heading
        if cell["nodes"][1].get("type") != "listOfApis":
            sys.exit("the /apis page's layout changed: no list of APIs in its first cell")
        cell["nodes"][1] = widget
        pid = str(uuid.uuid4())
        arm("PUT", f"contentTypes/document/contentItems/{pid}", {"properties": doc})
        arm("PUT", f"contentTypes/page/contentItems/{pid}", {"properties": {"en_us": {
            "title": title, "description": "", "keywords": "",
            "documentId": f"contentTypes/document/contentItems/{pid}", "permalink": permalink}}})
        print(f"{permalink}: created ({pid})")


def remove():
    pages = pages_by_permalink()
    for permalink, *_ in PAGES:
        page = pages.get(permalink)
        if not page:
            print(f"{permalink}: not there")
            continue
        arm("DELETE", f"contentTypes/page/contentItems/{page['name']}", ok=(200, 204, 404))
        arm("DELETE", page["properties"]["en_us"]["documentId"], ok=(200, 204, 404))
        print(f"{permalink}: removed ({page['name']})")


def backup(path):
    kinds = [t["name"] for t in arm("GET", "contentTypes").json().get("value", [])]
    data = {k: items(k) for k in kinds}
    json.dump(data, open(path, "w"), indent=1)
    print(f"{path}: {sum(len(v) for v in data.values())} items")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["create"]:
        create()
    elif args == ["remove"]:
        remove()
    elif len(args) == 2 and args[0] == "backup":
        backup(args[1])
    else:
        sys.exit(__doc__)
