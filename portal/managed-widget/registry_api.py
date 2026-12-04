"""The agent registry as a read-only API on the gateway, for the managed portal's custom widget (classic tiers).

  registry_api.py create      API agent-registry (path /agent-registry), three GET operations
  registry_api.py remove      deletes it (the revert)

  GET /agent-registry/projects            the registry container's project files (blob listing, XML)
  GET /agent-registry/projects/{file}     one project's file (projects/<project>.json)
  GET /agent-registry/docs/{agent}        one agent's docs (docs/<agent>.md)

Signed-in developer portal users only: the caller sends the portal user's token (the widget gets it from the portal,
askForSecrets), and the policy asks the portal's own identity endpoint whether that token is valid; anything else
gets 401. CORS admits the portal's origin only. The files are read with APIM's managed identity (Storage Blob Data
Reader on the registry container, granted once by an owner); no keys. No subscription key (the portal user's token is
the check). Needs APIM_SUBSCRIPTION_ID, APIM_RESOURCE_GROUP, APIM_NAME, REGISTRY_STORAGE_ACCOUNT and Azure sign-in."""
import os
import sys
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts"))
from agent_pipeline import arm, env, wait_for  # noqa: E402

API = "agent-registry"
OPERATIONS = {   # operation: (URL template, blob path template, parameter, allowed pattern)
    "list-projects": ("/projects", "/?restype=container&comp=list&prefix=projects/", None, None),
    "get-project": ("/projects/{file}", "/projects/{file}", "file", r"^[a-z0-9-]+\.json$"),
    "get-docs": ("/docs/{agent}", "/docs/{agent}.md", "agent", r"^[a-z0-9-]+$"),
}


def api_policy(portal):
    return f"""<policies>
  <inbound>
    <base />
    <cors allow-credentials="false">
      <allowed-origins><origin>{escape(portal)}</origin></allowed-origins>
      <allowed-methods><method>GET</method></allowed-methods>
      <allowed-headers><header>Authorization</header></allowed-headers>
    </cors>
    <!-- Signed-in developer portal users only: the portal's identity endpoint must accept the caller's portal token. -->
    <choose>
      <when condition="@(!context.Request.Headers.GetValueOrDefault(&quot;Authorization&quot;, &quot;&quot;).StartsWith(&quot;SharedAccessSignature &quot;))">
        <return-response><set-status code="401" reason="Sign in to the developer portal" /></return-response>
      </when>
    </choose>
    <send-request mode="new" response-variable-name="portalIdentity" timeout="10" ignore-error="true">
      <set-url>{escape(portal)}/developer/identity?api-version=2022-04-01-preview</set-url>
      <set-method>GET</set-method>
      <set-header name="Authorization" exists-action="override">
        <value>@(context.Request.Headers.GetValueOrDefault("Authorization", ""))</value>
      </set-header>
    </send-request>
    <choose>
      <when condition="@(context.Variables.GetValueOrDefault&lt;IResponse&gt;(&quot;portalIdentity&quot;) == null || context.Variables.GetValueOrDefault&lt;IResponse&gt;(&quot;portalIdentity&quot;).StatusCode != 200)">
        <return-response><set-status code="401" reason="Sign in to the developer portal" /></return-response>
      </when>
    </choose>
    <set-header name="Authorization" exists-action="delete" />
    <authentication-managed-identity resource="https://storage.azure.com/" />
    <set-header name="x-ms-version" exists-action="override"><value>2023-11-03</value></set-header>
  </inbound>
  <backend><base /></backend>
  <outbound>
    <base />
    <set-header name="Cache-Control" exists-action="override"><value>no-store</value></set-header>
    <set-header name="x-ms-request-id" exists-action="delete" />
    <set-header name="x-ms-version" exists-action="delete" />
  </outbound>
  <on-error><base /></on-error>
</policies>"""


def operation_policy(blob, param, pattern):
    check = "" if not param else f"""
    <choose>
      <when condition="@(!System.Text.RegularExpressions.Regex.IsMatch(context.Request.MatchedParameters[&quot;{param}&quot;], @&quot;{escape(pattern)}&quot;))">
        <return-response><set-status code="404" reason="Not found" /></return-response>
      </when>
    </choose>"""
    return f"""<policies>
  <inbound>
    <base />{check}
    <rewrite-uri template="{escape(blob)}" copy-unmatched-params="false" />
  </inbound>
  <backend><base /></backend>
  <outbound><base /></outbound>
  <on-error><base /></on-error>
</policies>"""


def create():
    portal = f"https://{env('APIM_NAME')}.developer.azure-api.net"
    storage = f"https://{env('REGISTRY_STORAGE_ACCOUNT')}.blob.core.windows.net/{os.environ.get('REGISTRY_CONTAINER', 'registry')}"
    arm("PUT", f"apis/{API}", {"properties": {
        "displayName": "Agent registry (developer portal widget)", "path": API, "protocols": ["https"],
        "subscriptionRequired": False, "serviceUrl": storage,
        "description": "Read-only agent registry for the developer portal's Agent registry widget. Signed-in portal users only."}})
    wait_for(f"apis/{API}")
    arm("PUT", f"apis/{API}/policies/policy", {"properties": {"format": "rawxml", "value": api_policy(portal)}})
    for op, (template, blob, param, pattern) in OPERATIONS.items():
        props = {"displayName": op, "method": "GET", "urlTemplate": template}
        if param:
            props["templateParameters"] = [{"name": param, "type": "string", "required": True}]
        arm("PUT", f"apis/{API}/operations/{op}", {"properties": props})
        arm("PUT", f"apis/{API}/operations/{op}/policies/policy",
            {"properties": {"format": "rawxml", "value": operation_policy(blob, param, pattern)}})
    print(f"API {API}: https://{env('APIM_NAME')}.azure-api.net/{API} ({len(OPERATIONS)} operations) -> {storage}")


def remove():
    arm("DELETE", f"apis/{API}", params={"deleteRevisions": "true"}, ok=(200, 204, 404))
    print(f"API {API}: removed")


if __name__ == "__main__":
    if sys.argv[1:] == ["create"]:
        create()
    elif sys.argv[1:] == ["remove"]:
        remove()
    else:
        sys.exit(__doc__)
