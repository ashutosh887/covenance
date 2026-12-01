import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from scan_common import finalize, new_scan_id, prepare


def scan(fixture, root=None, context=None):
    scan_id = new_scan_id(fixture, "no-model")
    edges, _ = prepare((root or ROOT / "fixtures") / fixture, scan_id, fixture, context)
    started = time.time()
    done = finalize(scan_id)
    return {"fixture": fixture, "mode": "no_model", "scan_id": scan_id, "seconds": round(time.time() - started, 3),
            "edges": len(edges), "results": done["results"], "memo": done["memo"], "screen": done["screen"]}


if __name__ == "__main__":
    out = ROOT / "results" / "no_model.jsonl"
    out.parent.mkdir(exist_ok=True)
    for fixture in sys.argv[1:]:
        row = json.dumps(scan(fixture))
        print(row)
        with out.open("a") as f:
            f.write(row + "\n")
