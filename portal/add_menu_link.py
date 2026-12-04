"""Adds "Agents" to the self-hosted portal's menus, right after "Products", in every built page.

  add_menu_link.py <dist/website>

The menu is part of APIM's portal content, shared with the managed portal, where /agents doesn't exist (404). So the
link is added to the self-hosted site's published HTML only, and APIM's content stays as it is. The link is marked
active on the /agents and /agent pages. Idempotent: a page that already has the link is left alone."""
import os
import re
import sys

PRODUCTS = re.compile(r'(<li class="nav-item"><a href="/products" class="nav-link[^"]*"[^>]*>Products</a></li>)')


def main(site):
    changed = present = 0
    for root, _, files in os.walk(site):
        for f in files:
            if not f.endswith(".html"):
                continue
            path = os.path.join(root, f)
            html = open(path, encoding="utf-8").read()
            if 'href="/agents" class="nav-link' in html:
                present += 1
                continue
            if not PRODUCTS.search(html):
                continue
            rel = os.path.relpath(root, site).replace(os.sep, "/")
            active = " nav-link-active" if rel in ("agents", "agent") else ""
            link = f'<li class="nav-item"><a href="/agents" class="nav-link{active}" target="_self">Agents</a></li>'
            html = PRODUCTS.sub(lambda m: m.group(1) + link, html)
            open(path, "w", encoding="utf-8").write(html)
            changed += 1
    print(f"menu link 'Agents' added to {changed} page(s), already there in {present}")
    if changed + present == 0:
        sys.exit("no menu with a Products link found: the portal's menu markup changed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
