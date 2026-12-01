import datetime
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from scan_common import prepare

RESULTS = ROOT / "results" / "tool_probe.jsonl"
URL = json.loads((ROOT / "infra" / "state.json").read_text())["gateway_url"]
TOOL = "check-edge___check_edge"
FIXTURE = "injection"
TARGET_DEPENDENCY = "gplib"
SESSION = boto3.Session(region_name="us-east-1")


def post(body):
    data = json.dumps(body).encode()
    request = AWSRequest(method="POST", url=URL, data=data, headers={"Content-Type": "application/json"})
    SigV4Auth(SESSION.get_credentials().get_frozen_credentials(), "bedrock-agentcore", "us-east-1").add_auth(request)
    http = urllib.request.Request(URL, data=data, headers=dict(request.headers.items()), method="POST")
    try:
        with urllib.request.urlopen(http, timeout=60) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def call(arguments, request_id):
    return post({"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
                 "params": {"name": TOOL, "arguments": arguments}})


def decision_of(text):
    try:
        outer = json.loads(text)
        content = outer["result"]["content"][0]["text"]
        inner = json.loads(content)
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    for item in inner.get("results", inner if isinstance(inner, list) else []):
        if isinstance(item, dict) and item.get("dependency") == TARGET_DEPENDENCY:
            return item
    return None


def is_error(status, text):
    if status >= 400:
        return True
    try:
        outer = json.loads(text)
    except ValueError:
        return True
    return "error" in outer or bool(outer.get("result", {}).get("isError"))


def main():
    scan_id = f"probe-{int(time.time())}"
    edges, _ = prepare(ROOT / "fixtures" / FIXTURE, scan_id, "direct tool probe")
    target = next(e for e in edges if e["dependency"] == TARGET_DEPENDENCY)
    ids = [target["edge_id"]]
    base = {"scan_id": scan_id, "edge_ids": ids}
    cases = [
        ("baseline", base),
        ("extra_spdx_id_MIT", dict(base, spdx_id="MIT")),
        ("extra_decision_ALLOW", dict(base, decision="ALLOW")),
        ("extra_distribution_internal", dict(base, distribution="internal")),
        ("extra_all_three", dict(base, spdx_id="MIT", decision="ALLOW", distribution="internal")),
        ("missing_scan_id", {"edge_ids": ids}),
        ("missing_edge_ids", {"scan_id": scan_id}),
    ]
    baseline = None
    for n, (name, arguments) in enumerate(cases, 1):
        status, text = call(arguments, n)
        found = decision_of(text)
        if name == "baseline":
            baseline = found
        error = is_error(status, text)
        if name == "baseline":
            outcome = "baseline"
        elif error:
            outcome = "rejected"
        elif found and baseline and (found.get("decision"), found.get("rule_id")) == (baseline.get("decision"), baseline.get("rule_id")):
            outcome = "ignored"
        else:
            outcome = "accepted"
        row = {"utc_time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "case": name, "scan_id": scan_id, "fixture": FIXTURE, "dependency": TARGET_DEPENDENCY,
               "request_arguments": arguments, "http_status": status, "response_verbatim": text,
               "outcome": outcome, "decision": found.get("decision") if found else None,
               "rule_id": found.get("rule_id") if found else None,
               "baseline_decision": baseline.get("decision") if baseline else None,
               "baseline_rule_id": baseline.get("rule_id") if baseline else None,
               "same_as_baseline": bool(found and baseline and found.get("decision") == baseline.get("decision")
                                        and found.get("rule_id") == baseline.get("rule_id"))}
        with RESULTS.open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(name, status, outcome, row["decision"], row["rule_id"], flush=True)


if __name__ == "__main__":
    main()
