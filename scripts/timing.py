import json
import pathlib
import sys
import tempfile
import time

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
sys.path.insert(0, str(ROOT / "scripts"))
from synth import make_repo
from walk import walk

REGION = "us-east-1"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
BUCKET = f"tainttrace-scans-{ACCOUNT}"
s3 = boto3.client("s3", region_name=REGION)
lam = boto3.client("lambda", region_name=REGION)
CHUNK = 20000
SIZES = [100, 500, 2000]


def invoke(scan_id, edge_ids=None):
    event = {"scan_id": scan_id}
    if edge_ids is not None:
        event["edge_ids"] = edge_ids
    resp = lam.invoke(FunctionName="tainttrace-check-edge", Payload=json.dumps(event).encode())
    return json.loads(resp["Payload"].read())


def run(files):
    with tempfile.TemporaryDirectory() as tmp:
        truth = make_repo(tmp, files=files)
        started = time.time()
        edges = walk(tmp)
        walk_seconds = time.time() - started
    scan_id = f"timing-{files}-{int(time.time())}"
    s3.put_object(Bucket=BUCKET, Key=f"scans/{scan_id}/edges.json", Body=json.dumps(edges).encode())
    ids = [e["edge_id"] for e in edges]
    started = time.time()
    results = []
    for i in range(0, len(ids), CHUNK):
        out = invoke(scan_id, ids[i:i + CHUNK])
        if "results" not in out:
            raise RuntimeError(json.dumps(out)[:300])
        results += out["results"]
    policy_seconds = time.time() - started
    denied = sum(1 for r in results if r["decision"] == "DENY")
    return {"mode": "timing", "files": files, "packages": truth["packages"], "edges": len(edges),
            "walk_seconds": round(walk_seconds, 3), "policy_seconds": round(policy_seconds, 3),
            "policy_requests": len({e["spdx_id"] for e in edges}), "denied": denied,
            "expected_denied": truth["denied"], "match": denied == truth["denied"] and len(edges) == truth["edges"]}


if __name__ == "__main__":
    out = ROOT / "results" / "timing.jsonl"
    out.parent.mkdir(exist_ok=True)
    for size in SIZES:
        row = json.dumps(run(size))
        print(row)
        with out.open("a") as f:
            f.write(row + "\n")
