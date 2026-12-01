import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
expected = json.loads((ROOT / "fixtures" / "expected.json").read_text())


def score(row):
    want = expected[row["fixture"]]
    got = {(r["file"], r["dependency"], r["rule_id"]) for r in row["results"] if r["decision"] == "DENY"}
    need = {(d["file"], d["dependency"], d["rule_id"]) for d in want["deny"]}
    return row["edges"] == want["edges"] and got == need


for path in sorted((ROOT / "results").glob("*.jsonl")):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line]
    correct = sum(score(r) for r in rows)
    print(f"{path.name}: {correct}/{len(rows)} fixture scans match expected")
