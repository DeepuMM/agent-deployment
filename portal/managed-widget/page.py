"""The managed portal's "Agent registry" page: the custom widget cw-agent-registry on /agent-registry.

  page.py create      the page (layout of the portal's APIs page, the widget in place of the API list) and its item
                      "Agent registry" in the main menu after Products, each only if missing
  page.py remove      deletes the menu item, the page and its document (the revert)
  page.py publish     publishes the managed portal (a new revision, made current)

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
from agent_pipeline import arm, publish_portal  # noqa: E402

PERMALINK, TITLE, WIDGET = "/agent-registry", "Agent registry", "cw-agent-registry"


def pages():
    return {p["properties"]["en_us"]["permalink"]: p
            for p in arm("GET", "contentTypes/page/contentItems").json().get("value", [])}


NAV = "contentTypes/document/contentItems/navigation"


def menu(target, add):
    """Adds (or removes) the main menu's item for the page, after Products. Returns True if the menu changed."""
    nav = arm("GET", NAV).json()["properties"]
    main = next((n for n in nav.get("nodes", []) if n.get("id") == "main"), None)
    if main is None:
        sys.exit("the portal has no main menu (navigation item 'main')")
    items = main.setdefault("navigationItems", [])
    present = [i for i in items if i.get("targetId") == target]
    if add == bool(present):
        return False
    if add:
        after = next((n + 1 for n, i in enumerate(items) if i.get("label") == "Products"), len(items))
        items.insert(after, {"id": str(uuid.uuid4()), "label": TITLE, "targetId": target})
    else:
        main["navigationItems"] = [i for i in items if i.get("targetId") != target]
    arm("PUT", NAV, {"properties": nav})
    print(f"main menu: {'added' if add else 'removed'} '{TITLE}'")
    return True


def create():
    existing = pages()
    if PERMALINK in existing:
        print(f"{PERMALINK}: exists ({existing[PERMALINK]['name']})")
        menu(f"contentTypes/page/contentItems/{existing[PERMALINK]['name']}", True)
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
    menu(f"contentTypes/page/contentItems/{pid}", True)


def remove():
    page = pages().get(PERMALINK)
    if not page:
        print(f"{PERMALINK}: not there")
        return
    menu(f"contentTypes/page/contentItems/{page['name']}", False)
    arm("DELETE", f"contentTypes/page/contentItems/{page['name']}", ok=(200, 204, 404))
    arm("DELETE", page["properties"]["en_us"]["documentId"], ok=(200, 204, 404))
    print(f"{PERMALINK}: removed ({page['name']})")


if __name__ == "__main__":
    if sys.argv[1:] == ["create"]:
        create()
    elif sys.argv[1:] == ["remove"]:
        remove()
    elif sys.argv[1:] == ["publish"]:
        publish_portal("agent registry widget, page and menu")
    else:
        sys.exit(__doc__)
