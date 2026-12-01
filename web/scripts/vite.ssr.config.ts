import path from "node:path"
import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"
import { defineConfig } from "vite"

const webRoot = path.resolve(import.meta.dirname, "..")

export default defineConfig({
  root: webRoot,
  base: "/",
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(webRoot, "src") } },
  build: {
    ssr: path.resolve(webRoot, "src/entry-server.tsx"),
    outDir: path.resolve(webRoot, "dist-ssr"),
    emptyOutDir: true,
    rollupOptions: { output: { format: "esm", entryFileNames: "entry-server.js" } },
  },
})
