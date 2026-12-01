import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPECTED = json.loads((ROOT / "fixtures-js" / "expected.json").read_text())
PATH = ROOT / "results" / "js_ablation.jsonl"


def tainted(case):
    return {(e["file"], e["dependency"]) for e in EXPECTED[case]["edges"] if e["decision"] == "DENY"}


def denied(row):
    return {(r.get("file"), r.get("dependency")) for r in row["results"] if r.get("decision") == "DENY"}


def report():
    rows = [json.loads(l) for l in PATH.read_text().splitlines() if l] if PATH.exists() else []
    cases = list(EXPECTED)
    total = sum(len(tainted(c)) for c in cases)
    model = [r for r in rows if r["mode"] == "model_only"]
    for run in sorted({r["run"] for r in model}):
        part = [r for r in model if r["run"] == run]
        wrong = [r["fixture"] for r in part if denied(r) != tainted(r["fixture"])]
        print(f"js model_only run {run}: {sum(len(denied(r) & tainted(r['fixture'])) for r in part)}/{total} tainted edges denied, "
              f"{len(part) - len(wrong)}/{len(part)} cases right, wrong: {', '.join(wrong) or 'none'}")
    scan = {r["fixture"]: r for r in rows if r["mode"] == "scancode"}
    if scan:
        want = {(c, d) for c in cases for _, d in tainted(c)}
        flagged = {(c, r["dependency"]) for c, row in scan.items() for r in row["results"] if r["flagged"]}
        print(f"js scancode: {len(want & flagged)}/{len(want)} tainted dependencies flagged by name from licence text, "
              f"{len(flagged - want)} flagged names whose edges Cedar allows or that are not packages, "
              f"{sum(r['chains'] for r in scan.values())} import chains, 0 importing files named")
    screen = {r["fixture"]: r for r in rows if r["mode"] == "guardrail_screen"}
    if screen:
        hit = [c for c, r in screen.items() if r["flagged"]]
        print(f"js guardrail screen: flagged {len(hit)}/{len(screen)} fixtures ({', '.join(hit)})")
