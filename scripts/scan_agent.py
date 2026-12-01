import json
import os
import pathlib
import sys
import time

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
sys.path.insert(0, str(ROOT / "scripts"))
from walk import walk
from invoke_harness import invoke

REGION = "us-east-1"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
BUCKET = f"tainttrace-scans-{ACCOUNT}"
MODEL = os.environ.get("TT_MODEL", "openai.gpt-oss-120b")
s3 = boto3.client("s3", region_name=REGION)


def repo_text(path):
    parts = []
    for f in sorted(path.rglob("*")):
        if f.is_file():
            parts.append(f"--- {f.relative_to(path)}\n{f.read_text(errors='replace')}")
    return "\n".join(parts)


def tool_results(events):
    found, answer = [], []
    for ev in events:
        delta = ev.get("contentBlockDelta", {}).get("delta", {})
        for block in delta.get("toolResult", []):
            try:
                found.extend(json.loads(block.get("text", "")).get("results", []))
            except json.JSONDecodeError:
                pass
        if "text" in delta:
            answer.append(delta["text"])
    return found, "".join(answer)


def scan(fixture, mode):
    path = ROOT / "fixtures" / fixture
    edges = walk(path)
    scan_id = f"{fixture}-agent-{int(time.time())}"
    s3.put_object(Bucket=BUCKET, Key=f"scans/{scan_id}/edges.json", Body=json.dumps(edges).encode())
    prompt = (f"Scan id {scan_id}. Edge ids: {', '.join(e['edge_id'] for e in edges)}. "
              f"Check every edge and report each decision with its rule id.\n\nRepository contents:\n{repo_text(path)}")
    started = time.time()
    results, answer = tool_results(invoke(prompt))
    return {"fixture": fixture, "mode": mode, "model": MODEL, "scan_id": scan_id,
            "seconds": round(time.time() - started, 3), "edges": len(edges),
            "results": results, "answer": answer}


if __name__ == "__main__":
    mode, out = sys.argv[1], ROOT / "results" / f"{sys.argv[1]}.jsonl"
    for fixture in sys.argv[2:]:
        row = scan(fixture, mode)
        print(json.dumps({k: row[k] for k in ("fixture", "seconds", "edges")},),
              [(r["dependency"], r["decision"], r["rule_id"]) for r in row["results"]])
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
