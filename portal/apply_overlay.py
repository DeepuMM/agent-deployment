"""Applies this folder's overlay to a checkout of Microsoft's developer portal (portal/upstream.json).

  apply_overlay.py <checkout>

1. Copies overlay/ over the checkout: our widgets (src/components/agent-registry) and our build-time authenticator
   (auth/authenticator.js: the ARM token from the pipeline's Azure sign-in, no client secret).
2. Registers the widgets' modules in src/apim.design.module.ts, apim.publish.module.ts and apim.runtime.module.ts:
   one import and one bindModule line each, at anchors that must exist exactly once (an upstream release that moves
   them fails here, not at run time)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ANCHOR = "    public register(injector: IInjector): void {\n"
MODULES = {
    "src/apim.design.module.ts": "AgentRegistryDesignModule",
    "src/apim.publish.module.ts": "AgentRegistryPublishModule",
    "src/apim.runtime.module.ts": "AgentRegistryRuntimeModule",
}
FILES = {"AgentRegistryDesignModule": "agentRegistry.design.module", "AgentRegistryPublishModule": "agentRegistry.publish.module",
         "AgentRegistryRuntimeModule": "agentRegistry.runtime.module"}


def main(checkout):
    src = os.path.join(HERE, "overlay")
    for root, _, files in os.walk(src):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), src)
            dst = os.path.join(checkout, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(root, f), dst)
            print(f"overlay: {rel}")
    for rel, module in MODULES.items():
        path = os.path.join(checkout, rel)
        text = open(path, encoding="utf-8").read()
        if module in text:
            print(f"{rel}: {module} already registered")
            continue
        if text.count(ANCHOR) != 1:
            sys.exit(f"{rel}: expected one '{ANCHOR.strip()}', found {text.count(ANCHOR)} (upstream changed?)")
        line = f"        injector.bindModule(new {module}());\n"
        text = (f'import {{ {module} }} from "./components/agent-registry/{FILES[module]}";\n'
                + text.replace(ANCHOR, ANCHOR + line))
        open(path, "w", encoding="utf-8").write(text)
        print(f"{rel}: {module} registered")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
