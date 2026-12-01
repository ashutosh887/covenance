#!/bin/sh
set -e
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
.venv/bin/python scripts/build_site.py
cd web
pnpm build
pnpm exec vite build --config scripts/vite.ssr.config.ts
node scripts/prerender.mjs
cd "$root"
git add site web/src/data.json
git diff --cached --quiet || echo "site rebuilt: commit and push to main, and Vercel deploys site/"
