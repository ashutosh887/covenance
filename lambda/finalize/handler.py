import os

import boto3

from memo_builder import build_memo
from policy_core import BUCKET, decide_edges, load_context, load_edges, read_decisions, read_json, record_decisions, s3, valid_scan_id
from screen_text import screen_files

bedrock = boto3.client("bedrock-runtime")
GUARDRAIL_ID = os.environ["GUARDRAIL_ID"]
GUARDRAIL_VERSION = os.environ["GUARDRAIL_VERSION"]


def screen(scan_id):
    try:
        files = read_json(scan_id, "repo.json")
        return {"flagged": screen_files(bedrock, GUARDRAIL_ID, GUARDRAIL_VERSION, files), "files": len(files)}
    except Exception as e:
        return {"flagged": [], "error": type(e).__name__}


def handler(event, context):
    scan_id = valid_scan_id(str(event["scan_id"]))
    known = load_edges(scan_id)
    scan_context = load_context(scan_id)
    decisions = read_decisions(scan_id)
    missing = [e for i, e in known.items() if i not in decisions]
    if missing:
        record_decisions(scan_id, decide_edges(missing, scan_context), "completeness-gate")
        decisions = read_decisions(scan_id)
    edges = list(known.values())
    results = [decisions[e["edge_id"]] for e in edges]
    screened = screen(scan_id)
    memo = build_memo(scan_context["label"], edges, results, scan_context, screened)
    s3.put_object(Bucket=BUCKET, Key=f"scans/{scan_id}/memo.md", Body=memo.encode(), ContentType="text/markdown")
    return {
        "results": results, "memo": memo, "screen": screened,
        "agent_checked": sum(r["checked_by"] == "agent" for r in results),
        "gate_checked": sum(r["checked_by"] == "completeness-gate" for r in results),
    }
