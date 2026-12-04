// Build-time ARM token for the portal's designer and publisher (replaces Microsoft's auth/authenticator.js).
// Our pipelines sign in to Azure with GitHub OIDC and hold no client secret, so the token comes from that sign-in:
// ARM_ACCESS_TOKEN (set by portal/build.sh from `az account get-access-token`), else the Azure CLI session.
const { AzureCliCredential } = require("@azure/identity");

async function getArmToken() {
    if (process.env.ARM_ACCESS_TOKEN) {
        return `Bearer ${process.env.ARM_ACCESS_TOKEN}`;
    }
    const response = await new AzureCliCredential().getToken("https://management.azure.com/.default");
    if (!response || !response.token) {
        throw new Error("No ARM token: sign in with `az login` or set ARM_ACCESS_TOKEN.");
    }
    return `Bearer ${response.token}`;
}

module.exports = getArmToken;
