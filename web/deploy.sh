#!/bin/sh
set -e
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
.venv/bin/python scripts/build_site.py
(cd web && pnpm build)
git add site web/src/data.json
git diff --cached --quiet || echo "site rebuilt: commit and push to main, and Vercel deploys site/"
