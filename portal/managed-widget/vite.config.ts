import { defineConfig } from "vite";

// Two pages, as the managed portal expects of a custom widget: index.html (the widget) and editor.html (its settings
// in the portal's editor). Built into dist/, which deploy.js uploads to the portal's own storage.
export default defineConfig({
    root: "./src",
    base: "",
    build: {
        outDir: "../dist",
        emptyOutDir: true,
        rollupOptions: { input: { index: "./src/index.html", editor: "./src/editor.html" } }
    },
    publicDir: "../static"
});
