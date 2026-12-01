import json
import os
import pathlib
import time

import boto3
from botocore.exceptions import ClientError

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGION = os.environ.get("AWS_REGION", "us-east-1")
PREFIX = "tainttrace"
STATE = ROOT / "infra" / "state.json"

vp = boto3.client("verifiedpermissions", region_name=REGION)
iam = boto3.client("iam", region_name=REGION)
lam = boto3.client("lambda", region_name=REGION)
ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)
logs = boto3.client("logs", region_name=REGION)
ddb = boto3.client("dynamodb", region_name=REGION)


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def quiet(fn, **kw):
    try:
        fn(**kw)
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] in ("ResourceNotFoundException", "NoSuchEntity", "NoSuchEntityException"):
            return False
        raise


def harnesses():
    for h in ctl.list_harnesses()["harnesses"]:
        if h["harnessName"].startswith(PREFIX):
            ctl.delete_harness(harnessId=h["harnessId"])
            log(f"deleted harness {h['harnessName']}")


def memories():
    for m in ctl.list_memories().get("memories", []):
        if m["id"].startswith(PREFIX):
            quiet(ctl.delete_memory, memoryId=m["id"])
            log(f"deleted memory {m['id']}")


def gateways():
    for g in ctl.list_gateways()["items"]:
        if not g["name"].startswith(PREFIX):
            continue
        gid = g["gatewayId"]
        for t in ctl.list_gateway_targets(gatewayIdentifier=gid)["items"]:
            ctl.delete_gateway_target(gatewayIdentifier=gid, targetId=t["targetId"])
            log(f"deleted gateway target {t['name']}")
        for _ in range(30):
            if not ctl.list_gateway_targets(gatewayIdentifier=gid)["items"]:
                break
            time.sleep(4)
        ctl.delete_gateway(gatewayIdentifier=gid)
        log(f"deleted gateway {g['name']}")


def functions():
    for page in lam.get_paginator("list_functions").paginate():
        for f in page["Functions"]:
            if f["FunctionName"].startswith(PREFIX):
                lam.delete_function(FunctionName=f["FunctionName"])
                quiet(logs.delete_log_group, logGroupName=f"/aws/lambda/{f['FunctionName']}")
                log(f"deleted lambda {f['FunctionName']}")


def roles():
    for page in iam.get_paginator("list_roles").paginate():
        for r in page["Roles"]:
            name = r["RoleName"]
            if not name.startswith(PREFIX):
                continue
            for p in iam.list_attached_role_policies(RoleName=name)["AttachedPolicies"]:
                iam.detach_role_policy(RoleName=name, PolicyArn=p["PolicyArn"])
            for p in iam.list_role_policies(RoleName=name)["PolicyNames"]:
                iam.delete_role_policy(RoleName=name, PolicyName=p)
            iam.delete_role(RoleName=name)
            log(f"deleted role {name}")


def buckets():
    s3 = boto3.resource("s3", region_name=REGION)
    for b in s3.buckets.all():
        if b.name.startswith(f"{PREFIX}-scans-") or b.name.startswith(f"{PREFIX}-memos-"):
            for v in b.object_versions.all():
                v.delete(BypassGovernanceRetention=True)
            b.delete()
            log(f"deleted bucket {b.name}")


def tables():
    for page in ddb.get_paginator("list_tables").paginate():
        for name in page["TableNames"]:
            if name.startswith(PREFIX):
                ddb.delete_table(TableName=name)
                log(f"deleted table {name}")


def guardrails():
    br = boto3.client("bedrock", region_name=REGION)
    for g in br.list_guardrails()["guardrails"]:
        if g["name"].startswith(PREFIX):
            br.delete_guardrail(guardrailIdentifier=g["id"])
            log(f"deleted guardrail {g['name']}")


def policy_stores():
    for s in vp.list_policy_stores()["policyStores"]:
        if (s.get("description") or "").startswith(PREFIX):
            vp.delete_policy_store(policyStoreId=s["policyStoreId"])
            log(f"deleted policy store {s['policyStoreId']}")


def model_key():
    if quiet(ctl.delete_api_key_credential_provider, name=f"{PREFIX}-mantle-key"):
        log("deleted model key provider")


def model_user():
    name = f"{PREFIX}-bedrock"
    try:
        creds = iam.list_service_specific_credentials(UserName=name)["ServiceSpecificCredentials"]
    except iam.exceptions.NoSuchEntityException:
        return
    for c in creds:
        iam.delete_service_specific_credential(UserName=name, ServiceSpecificCredentialId=c["ServiceSpecificCredentialId"])
    for policy in iam.list_user_policies(UserName=name)["PolicyNames"]:
        iam.delete_user_policy(UserName=name, PolicyName=policy)
    for g in iam.list_groups_for_user(UserName=name)["Groups"]:
        iam.remove_user_from_group(UserName=name, GroupName=g["GroupName"])
    iam.delete_user(UserName=name)
    log(f"deleted user {name}")


def leftovers():
    found = []
    found += [h["harnessName"] for h in ctl.list_harnesses()["harnesses"] if h["harnessName"].startswith(PREFIX)]
    found += [g["name"] for g in ctl.list_gateways()["items"] if g["name"].startswith(PREFIX)]
    found += [f["FunctionName"] for f in lam.list_functions()["Functions"] if f["FunctionName"].startswith(PREFIX)]
    found += [r["RoleName"] for r in iam.list_roles()["Roles"] if r["RoleName"].startswith(PREFIX)]
    found += [t for t in ddb.list_tables()["TableNames"] if t.startswith(PREFIX)]
    found += [u["UserName"] for u in iam.list_users()["Users"] if u["UserName"].startswith(PREFIX)]
    found += [s["policyStoreId"] for s in vp.list_policy_stores()["policyStores"]
              if (s.get("description") or "").startswith(PREFIX)]
    return found


if __name__ == "__main__":
    harnesses()
    memories()
    gateways()
    functions()
    roles()
    buckets()
    tables()
    guardrails()
    policy_stores()
    model_key()
    model_user()
    left = leftovers()
    print(json.dumps({"left": left}))
    if not left and STATE.exists():
        STATE.unlink()
