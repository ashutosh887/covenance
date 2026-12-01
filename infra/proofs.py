import datetime
import json
import pathlib
import sys
import time

import boto3
from botocore.exceptions import ClientError

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import scope_iam

REGION = "us-east-1"
RETAIN_UNTIL = datetime.datetime(2026, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc)
SHORTER = datetime.datetime(2026, 12, 2, 0, 0, 0, tzinfo=datetime.timezone.utc)
BODY = b"test object for lock proof, not a memo"


def role_client(role_factory):
    creds = None
    sts = boto3.client("sts", region_name=REGION)
    arn = role_factory()
    for _ in range(12):
        try:
            creds = sts.assume_role(RoleArn=arn, RoleSessionName="lock-proof")["Credentials"]
            break
        except ClientError:
            time.sleep(5)
    session = boto3.Session(aws_access_key_id=creds["AccessKeyId"], aws_secret_access_key=creds["SecretAccessKey"],
                            aws_session_token=creds["SessionToken"], region_name=REGION)
    identity = session.client("sts").get_caller_identity()["Arn"]
    return session.client("s3"), identity


def attempt(kind, action, request, fn):
    try:
        out = fn()
        meta = out.get("ResponseMetadata", {}) if isinstance(out, dict) else {}
        row = {"kind": kind, "action": action, "request": request, "error_code": None, "error_message": None,
               "request_id": meta.get("RequestId"), "allowed": True,
               "result": {k: out[k] for k in ("DeleteMarker", "VersionId") if isinstance(out, dict) and k in out}}
    except ClientError as e:
        err = e.response["Error"]
        row = {"kind": kind, "action": action, "request": request, "error_code": err.get("Code"),
               "error_message": err.get("Message"), "request_id": e.response["ResponseMetadata"].get("RequestId"),
               "allowed": False}
    print(kind, action, row["error_code"], row["error_message"])
    return scope_iam.record(row)


def object_lock_proof(role_factory):
    s3, identity = role_client(role_factory)
    bucket = scope_iam.MEMO_BUCKET
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    key = f"proofs/object-lock-test-{stamp}.md"
    config = boto3.client("s3", region_name=REGION).get_object_lock_configuration(Bucket=bucket)["ObjectLockConfiguration"]
    scope_iam.record({"kind": "object_lock_setup", "action": "get_object_lock_configuration",
                      "request": {"bucket": bucket, "identity": identity}, "error_code": None, "error_message": None,
                      "request_id": None, "result": config})
    put = s3.put_object(Bucket=bucket, Key=key, Body=BODY, ObjectLockMode="GOVERNANCE", ObjectLockRetainUntilDate=RETAIN_UNTIL)
    version = put["VersionId"]
    scope_iam.record({"kind": "object_lock_setup", "action": "put_object",
                      "request": {"bucket": bucket, "key": key, "mode": "GOVERNANCE", "retain_until": RETAIN_UNTIL.isoformat(),
                                  "identity": identity},
                      "error_code": None, "error_message": None, "request_id": put["ResponseMetadata"]["RequestId"],
                      "result": {"VersionId": version}})
    base = {"bucket": bucket, "key": key, "version_id": version, "identity": identity}
    attempt("object_lock_delete_refusal", "delete_object_version", base,
            lambda: s3.delete_object(Bucket=bucket, Key=key, VersionId=version))
    attempt("object_lock_delete_refusal", "delete_object_version_with_bypass", {**base, "bypass_governance": True},
            lambda: s3.delete_object(Bucket=bucket, Key=key, VersionId=version, BypassGovernanceRetention=True))
    attempt("object_lock_retention_shortening_refusal", "put_object_retention", {**base, "retain_until": SHORTER.isoformat()},
            lambda: s3.put_object_retention(Bucket=bucket, Key=key, VersionId=version,
                                            Retention={"Mode": "GOVERNANCE", "RetainUntilDate": SHORTER}))
    attempt("object_lock_retention_shortening_refusal", "put_object_retention_with_bypass",
            {**base, "retain_until": SHORTER.isoformat(), "bypass_governance": True},
            lambda: s3.put_object_retention(Bucket=bucket, Key=key, VersionId=version, BypassGovernanceRetention=True,
                                            Retention={"Mode": "GOVERNANCE", "RetainUntilDate": SHORTER}))
    attempt("object_lock_delete_marker", "delete_object_without_version_id", {"bucket": bucket, "key": key, "identity": identity},
            lambda: s3.delete_object(Bucket=bucket, Key=key))
    if "prober" not in identity:
        return
    versions = s3.list_object_versions(Bucket=bucket, Prefix=key)
    scope_iam.record({"kind": "object_lock_state_after", "action": "list_object_versions",
                      "request": {"bucket": bucket, "key": key, "identity": identity}, "error_code": None,
                      "error_message": None, "request_id": versions["ResponseMetadata"]["RequestId"],
                      "result": {"versions": [{"VersionId": v["VersionId"], "IsLatest": v["IsLatest"]} for v in versions.get("Versions", [])],
                                 "delete_markers": [{"VersionId": d["VersionId"], "IsLatest": d["IsLatest"]} for d in versions.get("DeleteMarkers", [])]}})
    held = s3.get_object_retention(Bucket=bucket, Key=key, VersionId=version)
    scope_iam.record({"kind": "object_lock_state_after", "action": "get_object_retention",
                      "request": {"bucket": bucket, "key": key, "version_id": version, "identity": identity},
                      "error_code": None, "error_message": None, "request_id": held["ResponseMetadata"]["RequestId"],
                      "result": {"Mode": held["Retention"]["Mode"],
                                 "RetainUntilDate": held["Retention"]["RetainUntilDate"].isoformat()}})


if __name__ == "__main__":
    object_lock_proof(scope_iam.memo_writer_role if sys.argv[1] == "memo-writer" else scope_iam.lock_prober_role)
