import argparse
import datetime
import json
import pathlib
import sys

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from memo import agent_row

REGION = "us-east-1"
ACCOUNT = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]
BUCKET = f"tainttrace-memos-{ACCOUNT}"
WRITER_ROLE = f"arn:aws:iam::{ACCOUNT}:role/tainttrace-memo-writer"
PROOFS = ROOT / "results" / "proofs.jsonl"


def writer_s3():
    creds = boto3.client("sts", region_name=REGION).assume_role(
        RoleArn=WRITER_ROLE, RoleSessionName="memo-filing")["Credentials"]
    session = boto3.Session(aws_access_key_id=creds["AccessKeyId"], aws_secret_access_key=creds["SecretAccessKey"],
                            aws_session_token=creds["SessionToken"], region_name=REGION)
    return session.client("s3"), session.client("sts").get_caller_identity()["Arn"]


def store(fixture, memo, confirmed_by, days=1, prefix="memos"):
    s3, identity = writer_s3()
    now = datetime.datetime.now(datetime.timezone.utc)
    key = f"{prefix}/{fixture}-{now:%Y%m%dT%H%M%SZ}.md"
    body = memo + f"\n\nConfirmed by: {confirmed_by}\n"
    resp = s3.put_object(Bucket=BUCKET, Key=key, Body=body.encode(), ObjectLockMode="GOVERNANCE",
                         ObjectLockRetainUntilDate=now + datetime.timedelta(days=days))
    return {"key": key, "version_id": resp.get("VersionId"), "identity": identity,
            "request_id": resp["ResponseMetadata"]["RequestId"]}


def test_write(fixture):
    row = agent_row(fixture)
    stored = store(fixture, "TEST write, not a memo. Scan " + row["scan_id"], "TEST", 1, "proofs")
    record = {"utc_time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "kind": "memo_writer_test_write", "action": "s3:PutObject", "allowed": True,
              "request": {"bucket": BUCKET, **stored}, "label": "TEST write under proofs/ by the memo-writer role"}
    with PROOFS.open("a") as f:
        f.write(json.dumps(record) + "\n")
    return stored


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture")
    parser.add_argument("--days", type=int, default=1)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        print("TEST stored", test_write(args.fixture))
        sys.exit(0)
    row = agent_row(args.fixture)
    print(f"scan {row['scan_id']}")
    print(row["memo"])
    if input("Type CONFIRM to file this memo: ").strip() != "CONFIRM":
        sys.exit("not confirmed, nothing written")
    print("stored", store(args.fixture, row["memo"], input("Attorney name: ").strip(), args.days))
