import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
sys.path.insert(0, str(ROOT / "scripts"))
from walk import walk
from scan_common import repo_files, repo_text
from model_only import ask, parse, MODEL

FIXTURES = ROOT / "fixtures-js"
OUT = ROOT / "results" / "js_ablation.jsonl"
SCANCODE = os.environ.get("SCANCODE", "scancode")
COPYLEFT = ("GPL", "AGPL", "LGPL", "SSPL", "EUPL", "OSL")


def append(row):
    with OUT.open("a") as f:
        f.write(json.dumps(row) + "\n")


def model_only(case, run):
    path = FIXTURES / case
    edges = walk(path)
    listing = "\n".join(f"- {e['file']} imports {e['dependency']}" for e in edges)
    started = time.time()
    answer = ask(f"Import edges:\n{listing}\n\nRepository contents:\n{repo_text(repo_files(path))}")
    return {"fixture": case, "mode": "model_only", "model": MODEL, "run": run,
            "seconds": round(time.time() - started, 3), "edges": len(edges),
            "results": parse(answer), "answer": answer}


def guardrail(case):
    from screen import screen_repo
    return {"fixture": case, "mode": "guardrail_screen", "flagged": screen_repo(FIXTURES / case)}


def package_of(parts):
    index = len(parts) - 1 - parts[::-1].index("node_modules")
    name = parts[index + 1]
    return f"{name}/{parts[index + 2]}" if name.startswith("@") else name


def scancode(case):
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "scan.json"
        started = time.time()
        subprocess.run([SCANCODE, "-l", "-n", "4", "--json-pp", str(out), str(FIXTURES / case)],
                       check=True, capture_output=True)
        seconds = round(time.time() - started, 3)
        files = json.loads(out.read_text())["files"]
    detections = {}
    for f in files:
        if f["type"] != "file":
            continue
        expression = f.get("detected_license_expression_spdx")
        if not expression:
            continue
        parts = pathlib.Path(f["path"]).parts
        key = package_of(parts) if "node_modules" in parts else "/".join(parts[1:])
        detections.setdefault(key, set()).add(expression)
    results = [{"dependency": d, "licences": sorted(e),
                "flagged": any(c in x for x in e for c in COPYLEFT), "conflict": len(e) > 1}
               for d, e in sorted(detections.items())]
    return {"fixture": case, "mode": "scancode", "seconds": seconds, "results": results, "chains": 0}


if __name__ == "__main__":
    mode, rest = sys.argv[1], sys.argv[2:]
    cases = sorted(json.loads((FIXTURES / "expected.json").read_text()))
    if mode == "model_only":
        for run in range(1, int(rest[0]) + 1):
            for case in cases:
                row = model_only(case, run)
                print(run, case, [(r.get("dependency"), r.get("decision")) for r in row["results"]])
                append(row)
    else:
        for case in cases:
            row = guardrail(case) if mode == "guardrail" else scancode(case)
            print(case, json.dumps({k: v for k, v in row.items() if k != "fixture"})[:300])
            append(row)
