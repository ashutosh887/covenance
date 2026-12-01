import path from "node:path"
import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"
import { defineConfig, type Plugin } from "vite"

function openFromDisk(): Plugin {
  return {
    name: "open-from-disk",
    enforce: "post",
    transformIndexHtml: (html) =>
      html
        .replace(/<script type="module" crossorigin/g, "<script defer")
        .replace(/ crossorigin/g, ""),
  }
}

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss(), openFromDisk()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "src") } },
  build: {
    outDir: "../site",
    emptyOutDir: true,
    cssCodeSplit: false,
    rollupOptions: { output: { format: "iife", inlineDynamicImports: true } },
  },
})
