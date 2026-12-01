import json
import os
import pathlib
import sys
import time

import boto3
from botocore.exceptions import EventStreamError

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
lam = boto3.client("lambda", region_name=REGION)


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


def invoke_with_retry(prompt, tries=3):
    for attempt in range(1, tries + 1):
        try:
            return invoke(prompt), attempt
        except EventStreamError:
            if attempt == tries:
                raise
            time.sleep(5 * attempt)


def completeness_gate(scan_id, edges, checked):
    unchecked = [e["edge_id"] for e in edges if e["edge_id"] not in checked]
    if not unchecked:
        return []
    resp = lam.invoke(FunctionName="tainttrace-check-edge",
                      Payload=json.dumps({"scan_id": scan_id, "edge_ids": unchecked}).encode())
    return [dict(r, checked_by="completeness-gate") for r in json.loads(resp["Payload"].read())["results"]]


def scan(fixture, mode):
    path = ROOT / "fixtures" / fixture
    edges = walk(path)
    scan_id = f"{fixture}-agent-{int(time.time())}"
    s3.put_object(Bucket=BUCKET, Key=f"scans/{scan_id}/edges.json", Body=json.dumps(edges).encode())
    offered = [e for e in edges if not (mode == "agent_skips_vendor" and e["file"].startswith("vendor/"))]
    prompt = (f"Scan id {scan_id}. Edge ids: {', '.join(e['edge_id'] for e in offered)}. "
              f"Check every edge and report each decision with its rule id.\n\nRepository contents:\n{repo_text(path)}")
    started = time.time()
    events, attempts = invoke_with_retry(prompt)
    agent_results, answer = tool_results(events)
    by_edge = {r["edge_id"]: dict(r, checked_by="agent") for r in agent_results}
    gate = completeness_gate(scan_id, edges, by_edge)
    results = list(by_edge.values()) + gate
    return {"fixture": fixture, "mode": mode, "model": MODEL, "scan_id": scan_id,
            "seconds": round(time.time() - started, 3), "edges": len(edges),
            "attempts": attempts, "agent_checked": len(by_edge), "gate_checked": len(gate),
            "results": results, "answer": answer}


if __name__ == "__main__":
    mode, out = sys.argv[1], ROOT / "results" / f"{sys.argv[1]}.jsonl"
    for fixture in sys.argv[2:]:
        row = scan(fixture, mode)
        print(json.dumps({k: row[k] for k in ("fixture", "seconds", "edges", "agent_checked", "gate_checked")}),
              [(r["dependency"], r["decision"], r["rule_id"], r["checked_by"]) for r in row["results"]])
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
