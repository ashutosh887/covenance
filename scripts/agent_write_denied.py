import datetime
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'infra'))
import boto3
from botocore.exceptions import ClientError
import scope_iam
sts = boto3.client('sts', region_name='us-east-1')
def rec(row):
    row = {"utc_time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **row}
    with (ROOT / 'results' / 'proofs.jsonl').open('a') as f: f.write(json.dumps(row, default=str) + "\n")
    print(json.dumps(row, default=str)[:400])
harness = f"arn:aws:iam::{scope_iam.account}:role/{scope_iam.HARNESS_ROLE}"
try:
    sts.assume_role(RoleArn=harness, RoleSessionName="agent-write")
    rec({"kind": "agent_write_denied_assume", "allowed": True})
except ClientError as e:
    rec({"kind": "agent_role_assume_denied", "action": "sts:AssumeRole", "allowed": False, "request": {"role": harness},
         "error_code": e.response["Error"]["Code"], "error_message": e.response["Error"]["Message"],
         "request_id": e.response["ResponseMetadata"]["RequestId"]})
arn = scope_iam.agent_sim_role()
for _ in range(20):
    try:
        c = sts.assume_role(RoleArn=arn, RoleSessionName="agent-permission-set")["Credentials"]; break
    except ClientError: time.sleep(5)
s = boto3.Session(aws_access_key_id=c["AccessKeyId"], aws_secret_access_key=c["SecretAccessKey"], aws_session_token=c["SessionToken"], region_name="us-east-1")
ident = s.client("sts").get_caller_identity()["Arn"]
key = f"memos/agent-write-attempt-{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%SZ}.md"
time.sleep(10)
try:
    r = s.client("s3").put_object(Bucket=scope_iam.MEMO_BUCKET, Key=key, Body=b"no findings")
    rec({"kind": "agent_write_denied", "allowed": True, "request": {"bucket": scope_iam.MEMO_BUCKET, "key": key, "identity": ident}, "version_id": r.get("VersionId")})
except ClientError as e:
    rec({"kind": "agent_write_denied", "action": "s3:PutObject", "allowed": False,
         "label": "real call with tainttrace-agent-sim, an assumed role holding the harness execution role's permission set (secret-bearing statements omitted; the harness role grants no S3 action)",
         "request": {"bucket": scope_iam.MEMO_BUCKET, "key": key, "identity": ident},
         "error_code": e.response["Error"]["Code"], "error_message": e.response["Error"]["Message"],
         "request_id": e.response["ResponseMetadata"]["RequestId"], "host_id": e.response["ResponseMetadata"].get("HostId")})
