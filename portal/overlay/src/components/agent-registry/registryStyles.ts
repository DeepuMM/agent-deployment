/** The agent registry widgets' styles, added to the page once (the portal's theme has no classes for them). */
const css = `
.agent-registry { font-family: inherit; color: #242424; max-width: 1200px; }
.agent-registry a { color: #0f6cbd; text-decoration: none; }
.agent-registry a:hover { text-decoration: underline; }
.agent-registry .badge { display: inline-block; padding: 2px 10px; margin: 0 6px 6px 0; border-radius: 12px;
  background: #f0f0f0; color: #424242; font-size: 12px; line-height: 20px; border: none; white-space: nowrap; }
.agent-registry .badge-status { background: #e0f2e0; color: #0e700e; font-weight: 600; }
.agent-registry .badge-suspended { background: #fde7e9; color: #b10e1c; }
.agent-catalog-filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 12px; }
.agent-catalog-filters input, .agent-catalog-filters select { height: 36px; padding: 0 10px; border: 1px solid #c7c7c7;
  border-radius: 6px; background: #fff; font: inherit; font-size: 14px; min-width: 170px; }
.agent-catalog-filters input[type=search] { flex: 1 1 260px; }
.agent-catalog-count { color: #616161; font-size: 13px; margin: 0 0 16px; }
.agent-catalog-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 16px; }
.agent-card { display: flex; flex-direction: column; padding: 16px 18px; border: 1px solid #e0e0e0; border-radius: 10px;
  background: #fff; color: inherit !important; text-decoration: none !important; transition: box-shadow .15s, border-color .15s; }
.agent-card:hover { border-color: #0f6cbd; box-shadow: 0 4px 14px rgba(0, 0, 0, .08); }
.agent-card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; margin-bottom: 6px; }
.agent-card-head strong { font-size: 16px; color: #0f6cbd; }
.agent-card-description { flex: 1; margin: 0 0 12px; font-size: 14px; line-height: 1.45; color: #424242; }
.agent-card-badges { margin-bottom: 4px; }
.agent-card-owner { margin: 4px 0 0; font-size: 12px; color: #616161; }
.agent-page h1 { margin: 8px 0 12px; }
.agent-page h2 { font-size: 18px; margin: 28px 0 10px; padding-bottom: 6px; border-bottom: 1px solid #e0e0e0; }
.agent-page h3 { font-size: 15px; margin: 16px 0 6px; }
.agent-page pre { background: #f5f5f5; border-radius: 6px; padding: 10px 12px; overflow-x: auto; }
.agent-page code { background: #f5f5f5; border-radius: 4px; padding: 1px 5px; font-size: 13px; }
.agent-page pre code { padding: 0; background: none; }
.agent-page .table { border-collapse: collapse; min-width: 320px; margin: 6px 0 10px; }
.agent-page .table th, .agent-page .table td { text-align: left; padding: 6px 14px 6px 0; border-bottom: 1px solid #eee; font-size: 14px; }
.agent-page .agent-page-panel { padding: 12px 16px; border: 1px solid #e0e0e0; border-radius: 8px; margin: 8px 0; }
.agent-page .agent-page-suspended { padding: 10px 14px; border-radius: 8px; background: #fde7e9; color: #b10e1c; }
.agent-page .text-muted, .agent-catalog .text-muted { color: #616161; }
`;

export function ensureRegistryStyles(): void {
    if (typeof document === "undefined" || document.getElementById("agent-registry-styles")) {
        return;
    }
    const style = document.createElement("style");
    style.id = "agent-registry-styles";
    style.textContent = css;
    document.head.appendChild(style);
}
