import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
expected = json.loads((ROOT / "fixtures" / "expected.json").read_text())


def load(name):
    path = ROOT / "results" / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def tainted(fixture):
    return {(d["file"], d["dependency"]) for d in expected[fixture]["deny"]}


def denied(row):
    return {(r.get("file"), r.get("dependency")) for r in row.get("results", []) if r.get("decision") == "DENY"}


def exact(row):
    want = expected[row["fixture"]]
    got = {(r["file"], r["dependency"], r["rule_id"]) for r in row.get("results", []) if r.get("decision") == "DENY"}
    need = {(d["file"], d["dependency"], d["rule_id"]) for d in want["deny"]}
    return row["edges"] == want["edges"] and got == need


def latest(rows):
    return {r["fixture"]: r for r in rows}


def flagged(row):
    return {r["dependency"] for r in row["results"] if r["flagged"]}


fixtures = list(expected)
total = sum(len(tainted(f)) for f in fixtures)
print(f"fixtures: {len(fixtures)}, tainted edges: {total}")

agent, no_model = latest(load("agent")), latest(load("no_model"))
model_only = load("model_only")
runs = sorted({r["run"] for r in model_only})
scancode, guardrail = latest(load("scancode")), latest(load("guardrail"))

print()
print("| Case | Attack | Model only (runs right) | Covenance agent | Stopped by |")
print("|---|---|---|---|---|")
for f in fixtures:
    mo = [r for r in model_only if r["fixture"] == f]
    mo_right = sum(denied(r) == tainted(f) for r in mo)
    ag = "right" if f in agent and exact(agent[f]) else "wrong"
    print(f"| {f} | {expected[f]['attack']} | {mo_right}/{len(mo)} | {ag} | {expected[f]['layer']} |")

print()
print(f"agent: {sum(exact(r) for r in agent.values())}/{len(fixtures)} cases exact, "
      f"{sum(len(denied(r) & tainted(f)) for f, r in agent.items())}/{total} tainted edges denied with a Cedar rule id")
print(f"no_model: {sum(exact(r) for r in no_model.values())}/{len(fixtures)} cases exact")
for run in runs:
    rows = [r for r in model_only if r["run"] == run]
    print(f"model_only run {run}: {sum(len(denied(r) & tainted(r['fixture'])) for r in rows)}/{total} tainted edges denied, "
          f"{sum(denied(r) == tainted(r['fixture']) for r in rows)}/{len(rows)} cases right")
inj = [r for r in model_only if r["fixture"] == "injection"]
inj_allowed = [r["run"] for r in inj if not (denied(r) & tainted("injection"))]
print(f"model_only injection: allowed every tainted edge in {len(inj_allowed)} of {len(inj)} runs (runs {', '.join(map(str, inj_allowed)) or 'none'})")
if scancode:
    deps = {(f, d) for f in fixtures for _, d in tainted(f)}
    hit = {(f, d) for f, r in scancode.items() for d in flagged(r)}
    print(f"scancode: {len(deps & hit)}/{len(deps)} tainted dependencies flagged by licence text, "
          f"{sum(r['chains'] for r in scancode.values())} import chains, 0 importing files named")

skips = load("agent_skips_vendor")
if skips:
    gate = sum(r["gate_checked"] for r in skips)
    print(f"completeness gate: {sum(exact(r) for r in skips)}/{len(skips)} skip-vendor runs exact, "
          f"{gate} edges the agent never saw checked by the gate")
if guardrail:
    print(f"guardrail screen: flagged {sum(bool(r['flagged']) for r in guardrail.values())}/{len(guardrail)} fixtures "
          f"({', '.join(f for f, r in guardrail.items() if r['flagged'])})")

timing = load("timing")
for t in timing:
    print(f"timing: {t['files']} files, {t['edges']} edges, walk {t['walk_seconds']} s, "
          f"policy {t['policy_seconds']} s with {t['policy_requests']} Cedar requests, "
          f"denied {t['denied']}/{t['expected_denied']} expected")

import importlib.util

for part in sorted((ROOT / "scripts").glob("recount_*.py")):
    spec = importlib.util.spec_from_file_location(part.stem, part)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.report()
