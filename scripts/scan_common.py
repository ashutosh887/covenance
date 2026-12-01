import json
import pathlib
import sys
import time

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
from walk import walk

REGION = "us-east-1"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
BUCKET = f"tainttrace-scans-{ACCOUNT}"
s3 = boto3.client("s3", region_name=REGION)
lam = boto3.client("lambda", region_name=REGION)
DEFAULT_CONTEXT = {"distribution": "distributed", "waivers": []}


def repo_files(path):
    return {f.relative_to(path).as_posix(): f.read_text(errors="replace")
            for f in sorted(path.rglob("*")) if f.is_file()}


def repo_text(files):
    return "\n".join(f"--- {name}\n{text}" for name, text in files.items())


def upload(scan_id, edges, context, files):
    for name, body in (("edges.json", edges), ("context.json", context), ("repo.json", files)):
        s3.put_object(Bucket=BUCKET, Key=f"scans/{scan_id}/{name}", Body=json.dumps(body).encode(),
                      ContentType="application/json")


def prepare(path, scan_id, label, context=None):
    edges = walk(path)
    files = repo_files(path)
    upload(scan_id, edges, dict(context or DEFAULT_CONTEXT, label=label), files)
    return edges, files


def finalize(scan_id):
    resp = lam.invoke(FunctionName="tainttrace-finalize", Payload=json.dumps({"scan_id": scan_id}).encode())
    out = json.loads(resp["Payload"].read())
    if "results" not in out:
        raise RuntimeError(json.dumps(out)[:400])
    return out


def new_scan_id(label, mode):
    return f"{label}-{mode}-{int(time.time())}"
