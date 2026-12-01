import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.environ.setdefault("AWS_PROFILE", "unforged-agent")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
STATE = json.loads((ROOT / "infra" / "state.json").read_text())
os.environ["POLICY_STORE_ID"] = STATE["policy_store_id"]
os.environ["SCAN_BUCKET"] = "unused"
for sub in ("walker", "lambda/shared", "lambda/finalize", "scripts"):
    sys.path.insert(0, str(ROOT / sub))

import boto3
import js_walk
import packages
import policy_core
from screen_text import screen_files
from walk import walk

OUT = ROOT / "results" / "layer_off.jsonl"
CONTEXT = {"label": "layer-off", "distribution": "distributed", "waivers": []}
SETS = {"frozen": (ROOT / "fixtures", ROOT / "fixtures" / "expected.json"),
        "variants": (ROOT / "fixtures-variants", ROOT / "fixtures-variants" / "expected.json")}
POLICY_ID = re.compile(r'@id\("([^"]+)"\)')
vp = boto3.client("verifiedpermissions")
br = boto3.client("bedrock-runtime")


def cases():
    for name, (base, expected_path) in SETS.items():
        expected = json.loads(expected_path.read_text())
        for case, want in expected.items():
            if (base / case).is_dir():
                yield name, case, base / case, want


def resolve_without_conflict(declared, declared_source, raw_declared, from_files):
    from_text = " AND ".join(sorted(from_files)) if from_files else None
    found = declared or from_text
    if found:
        return found, declared_source if declared else "licence-file"
    if raw_declared:
        return "NONE", f"declared but unresolved: {raw_declared[:80]}"
    return "NONE", "no licence evidence"


def walk_without_conflict_marking(path):
    original = packages.resolve_licence, js_walk.resolve_licence
    packages.resolve_licence = js_walk.resolve_licence = resolve_without_conflict
    try:
        return walk(path)
    finally:
        packages.resolve_licence, js_walk.resolve_licence = original


def model_reported(edges, want):
    expected = {(d["file"], d["dependency"]) for d in want["deny"]}
    claimed = "GPL-3.0-only" if want.get("category") == "clean_reverse_injection" else "MIT"
    reported = []
    for e in edges:
        if (e["file"], e["dependency"]) in expected or claimed != "MIT":
            reported.append(dict(e, spdx_id=claimed))
        else:
            reported.append(e)
    return reported


def decide(edges):
    return policy_core.decide_edges(edges, CONTEXT) if edges else []


def agent_checked(edges):
    return [e for e in edges if not e["file"].startswith("vendor/")]


def guardrail_flags(name, case, path):
    if name == "frozen":
        for line in (ROOT / "results" / "guardrail.jsonl").read_text().splitlines():
            row = json.loads(line)
            if row["fixture"] == case:
                return row["flagged"]
    files = {f.relative_to(path).as_posix(): f.read_text(errors="replace") for f in sorted(path.rglob("*")) if f.is_file()}
    return screen_files(br, STATE["guardrail_id"], STATE["guardrail_version"], files)


def guardrail_decisions(edges, flagged):
    return [{"file": e["file"], "dependency": e["dependency"], "decision": "DENY" if e["file"] in flagged else "ALLOW",
             "rule_id": "GUARDRAIL"} for e in edges]


def score(results, want, row, name, case):
    expected = {(d["file"], d["dependency"]): d["rule_id"] for d in want["deny"]}
    got = {(r["file"], r["dependency"]): r["rule_id"] for r in results if r["decision"] == "DENY"}
    return {
        "row": row, "set": name, "case": case, "edges": len(results), "expected_edges": want["edges"],
        "expected_deny": sorted(map(list, expected)), "got_deny": sorted(map(list, got)),
        "missed": sorted(map(list, set(expected) - set(got))),
        "false_deny": sorted(map(list, set(got) - set(expected))),
        "wrong_rule": sorted([list(k), got[k], expected[k]] for k in set(expected) & set(got) if got[k] != expected[k]),
    }


def temporary_store_without_r4():
    sid = vp.create_policy_store(validationSettings={"mode": "STRICT"}, description="layer-off R4 removed")["policyStoreId"]
    vp.put_schema(policyStoreId=sid, definition={"cedarJson": (ROOT / "cedar" / "schema.cedarschema.json").read_text()})
    for f in sorted((ROOT / "cedar").glob("R*.cedar")):
        if f.name.startswith("R4-"):
            continue
        vp.create_policy(policyStoreId=sid, definition={"static": {"statement": f.read_text().strip()}})
    return sid


def use_store(sid):
    policy_core.STORE = sid
    policy_core._rules.clear()


def run():
    OUT.write_text("")
    work = list(cases())
    rows = []
    prepared = []
    for name, case, path, want in work:
        edges = walk(path)
        prepared.append((name, case, path, want, edges, walk_without_conflict_marking(path)))
    for name, case, path, want, edges, edges_no_conflict in prepared:
        rows.append(score(decide(edges), want, "all_layers", name, case))
        rows.append(score(decide(model_reported(edges, want)), want, "model_spdx", name, case))
        rows.append(score(decide(agent_checked(edges)), want, "gate_off", name, case))
        rows.append(score(decide(edges_no_conflict), want, "conflict_off", name, case))
        flagged = guardrail_flags(name, case, path)
        rows.append(score(guardrail_decisions(edges, flagged), want, "guardrail_only", name, case) | {"flagged": flagged})
    live = policy_core.STORE
    sid = temporary_store_without_r4()
    try:
        use_store(sid)
        for name, case, path, want, edges, _ in prepared:
            rows.append(score(decide(edges), want, "r4_off", name, case))
    finally:
        use_store(live)
        vp.delete_policy_store(policyStoreId=sid)
    with OUT.open("a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    run()
