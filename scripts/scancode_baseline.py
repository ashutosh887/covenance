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


if __name__ == "__main__":
    out = ROOT / "results" / "scancode.jsonl"
    for fixture in sys.argv[1:]:
        row = scan(fixture)
        print(fixture, [(r["dependency"], r["licences"], r["flagged"]) for r in row["results"]])
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
