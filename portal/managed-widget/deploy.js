// Uploads dist/ to the managed developer portal's own storage as the custom widget "cw-agent-registry"
// (Microsoft's deployNodeJS). Signs in with ARM_ACCESS_TOKEN (az account get-access-token, or the pipeline's OIDC
// sign-in), not interactively. Needs APIM_SUBSCRIPTION_ID, APIM_RESOURCE_GROUP, APIM_NAME.
const { deployNodeJS } = require("@azure/api-management-custom-widgets-tools");

for (const v of ["APIM_SUBSCRIPTION_ID", "APIM_RESOURCE_GROUP", "APIM_NAME", "ARM_ACCESS_TOKEN"]) {
    if (!process.env[v]) {
        console.error(`${v} is not set`);
        process.exit(1);
    }
}
const serviceInformation = {
    resourceId: `subscriptions/${process.env.APIM_SUBSCRIPTION_ID}/resourceGroups/${process.env.APIM_RESOURCE_GROUP}/providers/Microsoft.ApiManagement/service/${process.env.APIM_NAME}`,
    managementApiEndpoint: "https://management.azure.com",
    tokenOverride: `Bearer ${process.env.ARM_ACCESS_TOKEN}`
};
deployNodeJS(serviceInformation, "cw-agent-registry", "./static/config.msapim.json")
    .then(() => console.log("custom widget cw-agent-registry deployed"))
    .catch(e => { console.error(e); process.exit(1); });
