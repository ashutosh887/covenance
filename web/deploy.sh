#!/bin/sh
set -e
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
.venv/bin/python scripts/build_site.py
(cd web && pnpm build)
mkdir -p site/.vercel
printf '%s' '{"projectId":"prj_F11gss4wwF9XlZFDxNATBA8JxR9f","orgId":"team_KSH14gG3vYfHkaA2aCYxcFXj","projectName":"tainttrace"}' > site/.vercel/project.json
printf '.vercel\n' > site/.gitignore
cd site
vercel deploy --prod --yes --scope ashutosh-887
