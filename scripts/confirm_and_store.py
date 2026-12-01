import datetime
import json
import pathlib
import sys

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from memo import build_memo

REGION = "us-east-1"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
BUCKET = f"tainttrace-memos-{ACCOUNT}"
s3 = boto3.client("s3", region_name=REGION)


def store(fixture, memo, confirmed_by):
    key = f"memos/{fixture}-{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}.md"
    retain_until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
    body = memo + f"\n\nConfirmed by: {confirmed_by}\n"
    s3.put_object(Bucket=BUCKET, Key=key, Body=body.encode(), ObjectLockMode="GOVERNANCE",
                  ObjectLockRetainUntilDate=retain_until)
    return key


if __name__ == "__main__":
    fixture = sys.argv[1]
    rows = [json.loads(l) for l in (ROOT / "results" / "no_model.jsonl").read_text().splitlines()]
    row = [r for r in rows if r["fixture"] == fixture][-1]
    memo = build_memo(fixture, row["results"])
    print(memo)
    if input("Type CONFIRM to file this memo: ").strip() != "CONFIRM":
        sys.exit("not confirmed, nothing written")
    print("stored", store(fixture, memo, input("Attorney name: ").strip()))
