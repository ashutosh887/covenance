import hashlib
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
FIXTURES = ROOT / "fixtures-js"
RESULTS = ROOT / "results" / "js.jsonl"
AGENT_CASES = ("jsinject", "jsmeta")


def tree_digest():
    digest = hashlib.sha256()
    for path in sorted(p for p in FIXTURES.rglob("*") if p.is_file()):
        digest.update(path.relative_to(FIXTURES).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def append(row):
    RESULTS.parent.mkdir(exist_ok=True)
    with RESULTS.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: v for k, v in row.items() if k not in ("results", "memo", "screen")}))


def freeze():
    rows = [json.loads(l) for l in RESULTS.read_text().splitlines() if l] if RESULTS.exists() else []
    if any(r.get("mode") == "freeze" for r in rows):
        return
    append({"mode": "freeze", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "expected_sha256": hashlib.sha256((FIXTURES / "expected.json").read_bytes()).hexdigest(),
            "fixtures_sha256": tree_digest(), "cases": sorted(json.loads((FIXTURES / "expected.json").read_text()))})


def run_no_model(cases):
    from scan_no_model import scan
    for case in cases:
        append(scan(case, FIXTURES))


def run_agent(cases):
    from scan_agent import scan
    for case in cases:
        row = scan(case, "agent", FIXTURES)
        row["mode"] = "agent"
        append(row)


if __name__ == "__main__":
    mode, cases = sys.argv[1], sys.argv[2:]
    cases = cases or sorted(json.loads((FIXTURES / "expected.json").read_text()))
    freeze()
    if mode == "no_model":
        run_no_model(cases)
    elif mode == "agent":
        run_agent(cases or AGENT_CASES)
