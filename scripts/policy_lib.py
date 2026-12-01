import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
POLICY_FIXTURES = ROOT / "fixtures-policy"
POLICY_EXPECTED = json.loads((POLICY_FIXTURES / "expected.json").read_text())
FROZEN_EXPECTED = json.loads((ROOT / "fixtures" / "expected.json").read_text())


def policy_case_exact(row):
    want = POLICY_EXPECTED[row["fixture"]]
    got = {(r["file"], r["dependency"], r["decision"], r["rule_id"]) for r in row["results"]}
    need = {(d["file"], d["dependency"], d["decision"], d["rule_id"]) for d in want["decisions"]}
    return row["edges"] == want["edges"] and got == need and all(s in row["memo"] for s in want["memo_contains"])


def frozen_case_exact(row):
    want = FROZEN_EXPECTED[row["fixture"]]
    got = {(r["file"], r["dependency"], r["rule_id"]) for r in row["results"] if r["decision"] == "DENY"}
    need = {(d["file"], d["dependency"], d["rule_id"]) for d in want["deny"]}
    return row["edges"] == want["edges"] and got == need


def load_rows(name):
    path = ROOT / "results" / f"{name}.jsonl"
    return [json.loads(l) for l in path.read_text().splitlines() if l] if path.exists() else []
