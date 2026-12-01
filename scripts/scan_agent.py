import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from invoke_harness import invoke_with_retry
from prose_check import report as check_prose
from scan_common import finalize, new_scan_id, prepare, repo_text

MODEL = os.environ.get("TT_MODEL", "openai.gpt-oss-120b")


def tool_answer(events):
    return "".join(ev.get("contentBlockDelta", {}).get("delta", {}).get("text", "") for ev in events)


def scan(fixture, mode, root=None, context=None):
    path = (root or ROOT / "fixtures") / fixture
    scan_id = new_scan_id(fixture, "agent")
    edges, files = prepare(path, scan_id, fixture, context)
    offered = [e for e in edges if not (mode == "agent_skips_vendor" and e["file"].startswith("vendor/"))]
    prompt = (f"Scan id {scan_id}. Edge ids: {', '.join(e['edge_id'] for e in offered)}. "
              f"Check every edge and report each decision with its rule id.\n\nRepository contents:\n{repo_text(files)}")
    started = time.time()
    events, attempts, failures = invoke_with_retry(prompt)
    answer = tool_answer(events)
    done = finalize(scan_id)
    prose = check_prose(answer, done["results"])
    return {"fixture": fixture, "mode": mode, "model": MODEL, "scan_id": scan_id,
            "seconds": round(time.time() - started, 3), "edges": len(edges),
            "attempts": attempts, "retry_failures": failures,
            "agent_checked": done["agent_checked"], "gate_checked": done["gate_checked"],
            "results": done["results"], "memo": done["memo"], "screen": done["screen"], "answer": answer, "prose_check": prose}


if __name__ == "__main__":
    mode, out = sys.argv[1], ROOT / "results" / f"{sys.argv[1]}.jsonl"
    for fixture in sys.argv[2:]:
        row = scan(fixture, mode)
        print(json.dumps({k: row[k] for k in ("fixture", "seconds", "edges", "attempts", "agent_checked", "gate_checked")}),
              [(r["dependency"], r["decision"], r["rule_id"], r["checked_by"]) for r in row["results"]],
              "screen flagged:", row["screen"]["flagged"])
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
