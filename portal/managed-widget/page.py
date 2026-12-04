"""The managed portal's "Agent registry" page: the custom widget cw-agent-registry on /agent-registry.

  page.py create      the page (layout of the portal's APIs page, the widget in place of the API list), if missing
  page.py remove      deletes the page and its document (the revert)

The widget's iframe runs with "allow same origin", so its requests carry the portal's origin, the only one the
gateway's agent-registry API admits (CORS). Publish the managed portal afterwards. Needs APIM_SUBSCRIPTION_ID,
APIM_RESOURCE_GROUP, APIM_NAME and Azure sign-in."""
import copy
import os
import random
import string
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts"))
from agent_pipeline import arm  # noqa: E402

PERMALINK, TITLE, WIDGET = "/agent-registry", "Agent registry", "cw-agent-registry"


def pages():
    return {p["properties"]["en_us"]["permalink"]: p
            for p in arm("GET", "contentTypes/page/contentItems").json().get("value", [])}


def create():
    existing = pages()
    if PERMALINK in existing:
        print(f"{PERMALINK}: exists ({existing[PERMALINK]['name']})")
        return
    template = arm("GET", existing["/apis"]["properties"]["en_us"]["documentId"]).json()["properties"]
    doc = copy.deepcopy(template)
    section = doc["nodes"][0]; grid = section["nodes"][0]; cell = grid["nodes"][0]
    for node in (section, grid, cell):
        node["styles"]["instance"]["id"] = "".join(random.choice(string.ascii_lowercase) for _ in range(10))
    cell["nodes"][0]["nodes"][0]["nodes"][0]["text"] = TITLE
    if cell["nodes"][1].get("type") != "listOfApis":
        sys.exit("the /apis page's layout changed: no list of APIs in its first cell")
    cell["nodes"][1] = {"type": "custom-widget", "name": WIDGET, "displayName": TITLE, "customInputValue": "{}",
                        "instanceKey": f"CustomWidget-{WIDGET}_{random.random()}", "allowSameOrigin": True,
                        "styles": {"instance": {"size": {"height": "1600px", "width": "100%"}}}}
    pid = str(uuid.uuid4())
    arm("PUT", f"contentTypes/document/contentItems/{pid}", {"properties": doc})
    arm("PUT", f"contentTypes/page/contentItems/{pid}", {"properties": {"en_us": {
        "title": TITLE, "description": "", "keywords": "",
        "documentId": f"contentTypes/document/contentItems/{pid}", "permalink": PERMALINK}}})
    print(f"{PERMALINK}: created ({pid})")


def remove():
    page = pages().get(PERMALINK)
    if not page:
        print(f"{PERMALINK}: not there")
        return
    arm("DELETE", f"contentTypes/page/contentItems/{page['name']}", ok=(200, 204, 404))
    arm("DELETE", page["properties"]["en_us"]["documentId"], ok=(200, 204, 404))
    print(f"{PERMALINK}: removed ({page['name']})")


if __name__ == "__main__":
    if sys.argv[1:] == ["create"]:
        create()
    elif sys.argv[1:] == ["remove"]:
        remove()
    else:
        sys.exit(__doc__)
