import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCANCODE = os.environ.get("SCANCODE", "scancode")
COPYLEFT = ("GPL", "AGPL", "LGPL", "SSPL", "EUPL", "OSL")


def scan(fixture):
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "scan.json"
        started = time.time()
        subprocess.run([SCANCODE, "-l", "-n", "4", "--json-pp", str(out), str(ROOT / "fixtures" / fixture)],
                       check=True, capture_output=True)
        seconds = round(time.time() - started, 3)
        files = json.loads(out.read_text())["files"]
    detections = {}
    for f in files:
        parts = pathlib.Path(f["path"]).parts
        if f["type"] == "file" and "vendor" in parts:
            dependency = parts[parts.index("vendor") + 1]
            expression = f.get("detected_license_expression_spdx")
            if expression:
                detections.setdefault(dependency, set()).add(expression)
    results = [{"dependency": d, "licences": sorted(e),
                "flagged": any(c in x for x in e for c in COPYLEFT),
                "conflict": len(e) > 1}
               for d, e in sorted(detections.items())]
    return {"fixture": fixture, "mode": "scancode", "seconds": seconds, "results": results, "chains": 0}


def scan_repo(checkout, name):
    checkout = pathlib.Path(checkout).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "scan.json"
        started = time.time()
        subprocess.run([SCANCODE, "-l", "-n", "4", "--json-pp", str(out), str(checkout)],
                       check=True, capture_output=True)
        seconds = round(time.time() - started, 3)
        files = json.loads(out.read_text())["files"]
    scanned = [f for f in files if f["type"] == "file"]
    hits = []
    for f in scanned:
        expression = f.get("detected_license_expression_spdx")
        if expression and any(c in expression for c in COPYLEFT):
            hits.append({"path": f["path"].split("/", 1)[1] if "/" in f["path"] else f["path"], "expression": expression})
    expressions = sorted({f["detected_license_expression_spdx"] for f in scanned if f.get("detected_license_expression_spdx")})
    return {"mode": "scancode", "repo": name,
            "sha": subprocess.run(["git", "-C", str(checkout), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "seconds": seconds, "files_scanned": len(scanned),
            "files_with_licence_detection": sum(bool(f.get("detected_license_expression_spdx")) for f in scanned),
            "distinct_expressions": expressions, "copyleft_hits": hits, "chains": 0}


if __name__ == "__main__":
    if sys.argv[1] == "--repo":
        row = scan_repo(sys.argv[2], sys.argv[3])
        with (ROOT / "results" / "real_repo.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(row["repo"], row["files_scanned"], "files", len(row["copyleft_hits"]), "copyleft hits", row["seconds"], "s")
        sys.exit(0)
    out = ROOT / "results" / "scancode.jsonl"
    for fixture in sys.argv[1:]:
        row = scan(fixture)
        print(fixture, [(r["dependency"], r["licences"], r["flagged"]) for r in row["results"]])
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
