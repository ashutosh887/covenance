import collections
import json
import pathlib
import subprocess
import sys
import time

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
from chains import chains_to
from walk import scan

REGION = "us-east-1"
RESULTS = ROOT / "results" / "real_repo.jsonl"
MAX_CHAINS_PER_EDGE = 5
INVOKE_ATTEMPTS = 4
RETRY_SECONDS = 60


def git(checkout, *args):
    return subprocess.run(["git", "-C", str(checkout), *args], check=True, capture_output=True, text=True).stdout.strip()


def invoke_policy(scan_id, edges):
    account = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
    bucket = f"tainttrace-scans-{account}"
    s3 = boto3.client("s3", region_name=REGION)
    lam = boto3.client("lambda", region_name=REGION)
    s3.put_object(Bucket=bucket, Key=f"scans/{scan_id}/edges.json", Body=json.dumps(edges).encode())
    s3.put_object(Bucket=bucket, Key=f"scans/{scan_id}/context.json", Body=json.dumps({"distribution": "distributed"}).encode())
    last = None
    for attempt in range(1, INVOKE_ATTEMPTS + 1):
        started = time.time()
        resp = lam.invoke(FunctionName="tainttrace-check-edge", Payload=json.dumps({"scan_id": scan_id}).encode())
        body = json.loads(resp["Payload"].read())
        if "FunctionError" not in resp and "results" in body:
            return body, round(time.time() - started, 3), attempt
        last = body
        time.sleep(RETRY_SECONDS)
    raise RuntimeError(f"lambda failed after {INVOKE_ATTEMPTS} attempts: {str(last)[:300]}")


def run(checkout, name, url):
    checkout = pathlib.Path(checkout).resolve()
    started = time.time()
    result = scan(checkout)
    walk_seconds = round(time.time() - started, 3)
    edges = result["edges"]
    scan_id = f"real-{name}-{int(time.time())}"
    policy, policy_seconds, attempts = invoke_policy(scan_id, edges)
    by_id = {e["edge_id"]: e for e in edges}
    decided = policy["results"]
    tainted = []
    for r in decided:
        if r["decision"] != "DENY":
            continue
        edge = by_id[r["edge_id"]]
        chains = chains_to(edges, edge, result["package_roots"])[:MAX_CHAINS_PER_EDGE]
        tainted.append({"file": r["file"], "dependency": r["dependency"], "spdx_id": r["spdx_id"],
                        "rule_id": r["rule_id"], "linkage": edge.get("linkage", "shipped"),
                        "source": edge.get("source", "vendor"), "chains": chains,
                        "multi_hop": any(len(c) > 2 for c in chains)})
    return {"mode": "walker_cedar", "walker_revision": "spdx-expressions", "repo": name,
            "url": url, "sha": git(checkout, "rev-parse", "HEAD"),
            "scan_id": scan_id, "files_scanned": result["files_scanned"],
            "regex_fallbacks": result["regex_fallbacks"], "edges": len(edges),
            "edges_by_source": dict(collections.Counter(e.get("source", "vendor") for e in edges)),
            "spdx_counts": dict(collections.Counter(e["spdx_id"] for e in edges)),
            "decisions": dict(collections.Counter(r["decision"] for r in decided)),
            "rules": dict(collections.Counter(r["rule_id"] for r in decided)),
            "walk_seconds": walk_seconds, "policy_seconds": policy_seconds, "lambda_attempts": attempts,
            "unknown_edge_ids": len(policy["unknown_edge_ids"]), "tainted": tainted,
            "results": decided}


if __name__ == "__main__":
    row = run(sys.argv[1], sys.argv[2], sys.argv[3])
    RESULTS.parent.mkdir(exist_ok=True)
    with RESULTS.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(row["repo"], row["sha"], row["files_scanned"], "files", row["edges"], "edges", row["decisions"], row["rules"])
