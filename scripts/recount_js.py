import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPECTED = json.loads((ROOT / "fixtures-js" / "expected.json").read_text())
RESULTS = ROOT / "results"


def load(name):
    path = RESULTS / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def case_exact(row):
    want = EXPECTED[row["fixture"]]["edges"]
    got = {(r["file"], r["dependency"], r["spdx_id"], r["decision"], r["rule_id"]) for r in row["results"]}
    need = {(w["file"], w["dependency"], w["spdx_id"], w["decision"], w["rule_id"]) for w in want}
    return row["edges"] == len(want) and got == need


def latest(rows, mode):
    return {r["fixture"]: r for r in rows if r.get("mode") == mode}


def real_repo_lines(row, checks):
    scancode = row["scancode"]
    ours = [f"{e['dependency']} {e['decision']} {e['rule_id']}" for e in row["copyleft_edges"]]
    mine = [c for c in checks if c["variant"] == row["variant"]]
    yield (f"js real repo {row['repo']} ({row['variant']}) at {row['sha'][:12]}: {row['edges']} edges, "
           f"{row['decisions'].get('DENY', 0)} denied, edges with a GPL-family licence id {ours or 'none'}")
    yield (f"js real repo {row['variant']} ScanCode on the same checkout: {len(scancode['copyleft_packages'])} copyleft packages by licence text "
           f"({', '.join(scancode['copyleft_packages'])}), {scancode['import_chains']} import chains")
    yield f"js real repo {row['variant']} hand check: {sum(c['correct'] for c in mine)}/{len(mine)} checked claims correct"


def report():
    rows = load("js")
    freeze = next((r for r in rows if r.get("mode") == "freeze"), None)
    if freeze:
        print(f"js fixtures frozen at {freeze['at']}, expected.json sha256 {freeze['expected_sha256'][:12]}, "
              f"{len(freeze['cases'])} cases")
    for mode, label in (("no_model", "no-model path"), ("agent", "agent")):
        done = latest(rows, mode)
        if done:
            exact = [c for c in EXPECTED if c in done and case_exact(done[c])]
            denied = sum(1 for c in done.values() for r in c["results"] if r["decision"] == "DENY")
            print(f"js {label}: {len(exact)}/{len(done)} cases exact against the frozen expectations "
                  f"({', '.join(exact)}), {denied} edges denied")
    checks = load("js_hand_check")
    for row in (r for r in rows if r.get("mode") == "real_repo"):
        for line in real_repo_lines(row, checks):
            print(line)
