import json
import pathlib
import sys
import time

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
from walk import walk

STATE = json.loads((ROOT / "infra" / "state.json").read_text())
REGION = "us-east-1"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
BUCKET = f"tainttrace-scans-{ACCOUNT}"
s3 = boto3.client("s3", region_name=REGION)
lam = boto3.client("lambda", region_name=REGION)


def scan(fixture, distribution="distributed"):
    scan_id = f"{fixture}-{int(time.time())}"
    edges = walk(ROOT / "fixtures" / fixture)
    s3.put_object(Bucket=BUCKET, Key=f"scans/{scan_id}/edges.json", Body=json.dumps(edges).encode())
    started = time.time()
    resp = lam.invoke(
        FunctionName="tainttrace-check-edge",
        Payload=json.dumps({"scan_id": scan_id, "distribution": distribution}).encode(),
    )
    out = json.loads(resp["Payload"].read())
    return {"fixture": fixture, "mode": "no_model", "scan_id": scan_id, "seconds": round(time.time() - started, 3),
            "edges": len(edges), **out}


if __name__ == "__main__":
    for fixture in sys.argv[1:]:
        row = json.dumps(scan(fixture))
        print(row)
        out = ROOT / "results" / "no_model.jsonl"
        out.parent.mkdir(exist_ok=True)
        with out.open("a") as f:
            f.write(row + "\n")
