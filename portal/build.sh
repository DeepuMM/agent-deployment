#!/usr/bin/env bash
# Builds the self-hosted developer portal into portal/.build/upstream/dist/website (or $PORTAL_BUILD_DIR/dist/website):
# Microsoft's release pinned in portal/upstream.json, plus this folder's overlay (apply_overlay.py), published against
# one APIM instance (its pages, APIs and products are read through Azure Resource Manager with an ARM token).
#
#   APIM_SUBSCRIPTION_ID=... APIM_RESOURCE_GROUP=... APIM_NAME=... AZURE_TENANT_ID=... portal/build.sh
#
# Needs: git, Node.js 20+, Python 3, and an Azure sign-in (az login, or the pipeline's OIDC sign-in) that can read the
# APIM instance. The site's sign-in settings (staticwebapp.config.json) get the tenant ID.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${APIM_SUBSCRIPTION_ID:?}" "${APIM_RESOURCE_GROUP:?}" "${APIM_NAME:?}" "${AZURE_TENANT_ID:?}"
REPO=$(python3 -c "import json;print(json.load(open('$HERE/upstream.json'))['repository'])")
COMMIT=$(python3 -c "import json;print(json.load(open('$HERE/upstream.json'))['commit'])")
WORK="${PORTAL_BUILD_DIR:-$HERE/.build/upstream}"   # PORTAL_BUILD_DIR: e.g. a Linux path when the repo is on a slow mount

if [ ! -d "$WORK/.git" ]; then
  mkdir -p "$WORK" && git -C "$WORK" init -q && git -C "$WORK" remote add origin "$REPO"
fi
git -C "$WORK" fetch -q --depth 1 origin "$COMMIT"
git -C "$WORK" checkout -q --force FETCH_HEAD && git -C "$WORK" clean -qfdx -e node_modules
[ "$(git -C "$WORK" rev-parse HEAD)" = "$COMMIT" ] || { echo "upstream is not at $COMMIT" >&2; exit 1; }

python3 "$HERE/apply_overlay.py" "$WORK"
cat > "$WORK/src/config.publish.json" <<JSON
{ "environment": "publishing", "subscriptionId": "$APIM_SUBSCRIPTION_ID", "resourceGroupName": "$APIM_RESOURCE_GROUP", "serviceName": "$APIM_NAME" }
JSON
cp "$WORK/src/config.publish.json" "$WORK/src/config.design.json"
sed -i 's/"publishing"/"development"/' "$WORK/src/config.design.json"
cat > "$WORK/src/config.runtime.json" <<JSON
{ "environment": "runtime", "backendUrl": "https://$APIM_NAME.developer.azure-api.net" }
JSON

cd "$WORK"
npm ci --no-audit --no-fund
export ARM_ACCESS_TOKEN="${ARM_ACCESS_TOKEN:-$(az account get-access-token --resource https://management.azure.com/ --query accessToken -o tsv)}"
npx webpack --config webpack.publisher.js
node dist/publisher/index.js
python3 "$HERE/add_menu_link.py" dist/website
sed "s/__TENANT_ID__/$AZURE_TENANT_ID/" "$HERE/site/staticwebapp.config.json" > dist/website/staticwebapp.config.json
echo "built: $WORK/dist/website"
