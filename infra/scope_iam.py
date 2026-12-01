import datetime
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results" / "proofs.jsonl"
REGION = "us-east-1"
USER = "tainttrace-bedrock"
POLICY = "tainttrace-open-weight-bedrock"
MODEL = os.environ.get("TT_MODEL", "openai.gpt-oss-120b")
OTHER_MODELS = ["openai.gpt-oss-20b", "deepseek.v3.2", "zai.glm-5"]
MANTLE = f"https://bedrock-mantle.{REGION}.api.aws/v1"

iam = boto3.client("iam", region_name=REGION)
account = boto3.client("sts", region_name=REGION).get_caller_identity()["Account"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record(row):
    row = {"utc_time": now(), **row}
    with RESULTS.open("a") as f:
        f.write(json.dumps(row, default=str) + "\n")
    return row


def env_value(key):
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip().strip('"')
    return os.environ[key]


def scoped_policy(model=MODEL):
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "InferenceWithOneModelOnly",
                "Effect": "Allow",
                "Action": "bedrock-mantle:CreateInference",
                "Resource": f"arn:aws:bedrock-mantle:{REGION}:{account}:project/default",
                "Condition": {"StringEquals": {"bedrock-mantle:Model": model}},
            },
            {"Sid": "BearerToken", "Effect": "Allow", "Action": ["bedrock:CallWithBearerToken", "bedrock-mantle:CallWithBearerToken"], "Resource": "*"},
            {
                "Sid": "RuntimeOneModelOnly",
                "Effect": "Allow",
                "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                "Resource": f"arn:aws:bedrock:*::foundation-model/{model}",
            },
        ],
    }


def current_policy():
    return iam.get_user_policy(UserName=USER, PolicyName=POLICY)["PolicyDocument"]


def apply(model=MODEL):
    old = current_policy()
    record({"kind": "mantle_policy_change", "action": "snapshot_before", "request": {"user": USER, "policy_name": POLICY},
            "policy_document": old})
    new = scoped_policy(model)
    iam.put_user_policy(UserName=USER, PolicyName=POLICY, PolicyDocument=json.dumps(new))
    record({"kind": "mantle_policy_change", "action": "put_user_policy", "request": {"user": USER, "policy_name": POLICY},
            "policy_document": new})


def restore():
    snapshots = [json.loads(l) for l in RESULTS.read_text().splitlines()]
    snapshots = [r for r in snapshots if r.get("action") == "snapshot_before"]
    old = snapshots[0]["policy_document"]
    iam.put_user_policy(UserName=USER, PolicyName=POLICY, PolicyDocument=json.dumps(old))
    record({"kind": "mantle_policy_change", "action": "restore_original", "request": {"user": USER, "policy_name": POLICY},
            "policy_document": old})


def call_mantle(model):
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": "Reply with the word ok."}],
                       "max_tokens": 16}).encode()
    req = urllib.request.Request(
        f"{MANTLE}/chat/completions", data=body, method="POST",
        headers={"Authorization": f"Bearer {env_value('TT_BEDROCK_API_KEY')}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read()), dict(r.headers)
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = {"raw": raw}
        return e.code, parsed, dict(e.headers)


def error_fields(status, payload, headers):
    err = payload.get("error", payload) if isinstance(payload, dict) else {}
    if not isinstance(err, dict):
        err = {"message": str(err)}
    return {
        "http_status": status,
        "error_code": err.get("code") or err.get("type") or headers.get("x-amzn-errortype"),
        "error_message": err.get("message") or str(payload)[:400],
        "request_id": headers.get("x-amzn-requestid") or headers.get("x-request-id") or headers.get("X-Amzn-Requestid"),
    }


def probe(models):
    for m in models:
        status, payload, headers = call_mantle(m)
        row = {"kind": "mantle_model_call", "action": "chat.completions", "request": {"model": m}, **error_fields(status, payload, headers)}
        row["allowed"] = status == 200
        if row["allowed"]:
            row["error_message"] = None
        print(m, status, row["error_code"], str(row["error_message"])[:160])
        record(row)


def simulate(models):
    arn = f"arn:aws:iam::{account}:user/{USER}"
    project = f"arn:aws:bedrock-mantle:{REGION}:{account}:project/default"
    for m in models:
        r = iam.simulate_principal_policy(
            PolicySourceArn=arn, ActionNames=["bedrock-mantle:CreateInference"], ResourceArns=[project],
            ContextEntries=[{"ContextKeyName": "bedrock-mantle:Model", "ContextKeyValues": [m], "ContextKeyType": "string"}])
        res = r["EvaluationResults"][0]
        decision = res["EvalDecision"]
        print("simulation", m, decision)
        record({"kind": "mantle_model_simulation", "action": "bedrock-mantle:CreateInference", "request": {"model": m},
                "error_code": None if decision == "allowed" else decision, "error_message": "iam simulate-principal-policy",
                "request_id": r["ResponseMetadata"]["RequestId"], "allowed": decision == "allowed", "simulation": True})


MEMO_BUCKET = f"tainttrace-memos-{account}"
MEMO_ROLE = "tainttrace-memo-writer"
HARNESS_ROLE = "tainttrace-harness-role"


LOCK_PROBER_ROLE = "tainttrace-lock-prober"


def lock_prober_role():
    caller = boto3.client("sts", region_name=REGION).get_caller_identity()["Arn"]
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"AWS": caller}, "Action": "sts:AssumeRole"}]}
    try:
        iam.create_role(RoleName=LOCK_PROBER_ROLE, AssumeRolePolicyDocument=json.dumps(trust),
                        Description="TaintTrace lock proof: may delete and change retention, never bypass governance")
    except iam.exceptions.EntityAlreadyExistsException:
        iam.update_assume_role_policy(RoleName=LOCK_PROBER_ROLE, PolicyDocument=json.dumps(trust))
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {"Effect": "Allow",
             "Action": ["s3:PutObject", "s3:PutObjectRetention", "s3:GetObjectRetention", "s3:GetObject", "s3:GetObjectVersion", "s3:DeleteObject",
                        "s3:DeleteObjectVersion"],
             "Resource": f"arn:aws:s3:::{MEMO_BUCKET}/proofs/*"},
            {"Effect": "Allow", "Action": ["s3:ListBucket", "s3:ListBucketVersions", "s3:GetBucketObjectLockConfiguration"],
             "Resource": f"arn:aws:s3:::{MEMO_BUCKET}"},
            {"Effect": "Deny", "Action": "s3:BypassGovernanceRetention", "Resource": "*"},
        ],
    }
    iam.put_role_policy(RoleName=LOCK_PROBER_ROLE, PolicyName="inline", PolicyDocument=json.dumps(policy))
    arn = iam.get_role(RoleName=LOCK_PROBER_ROLE)["Role"]["Arn"]
    record({"kind": "memo_identity", "action": "create_role", "request": {"role": arn}, "policy_document": policy})
    return arn


def memo_writer_role():
    caller = boto3.client("sts", region_name=REGION).get_caller_identity()["Arn"]
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"AWS": caller}, "Action": "sts:AssumeRole"}]}
    try:
        iam.create_role(RoleName=MEMO_ROLE, AssumeRolePolicyDocument=json.dumps(trust),
                        Description="TaintTrace memo filing: write locked memos, no delete, no governance bypass")
    except iam.exceptions.EntityAlreadyExistsException:
        iam.update_assume_role_policy(RoleName=MEMO_ROLE, PolicyDocument=json.dumps(trust))
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {"Effect": "Allow", "Action": ["s3:PutObject", "s3:PutObjectRetention", "s3:GetObject", "s3:GetObjectVersion"],
             "Resource": [f"arn:aws:s3:::{MEMO_BUCKET}/memos/*", f"arn:aws:s3:::{MEMO_BUCKET}/proofs/*"]},
            {"Effect": "Allow", "Action": ["s3:ListBucket", "s3:ListBucketVersions", "s3:GetBucketObjectLockConfiguration"],
             "Resource": f"arn:aws:s3:::{MEMO_BUCKET}"},
            {"Effect": "Deny", "Action": ["s3:BypassGovernanceRetention", "s3:DeleteObjectVersion", "s3:PutBucketObjectLockConfiguration"],
             "Resource": "*"},
        ],
    }
    iam.put_role_policy(RoleName=MEMO_ROLE, PolicyName="inline", PolicyDocument=json.dumps(policy))
    arn = iam.get_role(RoleName=MEMO_ROLE)["Role"]["Arn"]
    record({"kind": "memo_identity", "action": "create_role", "request": {"role": arn}, "policy_document": policy})
    return arn


AGENT_SIM_ROLE = "tainttrace-agent-sim"
SECRET_BEARING_ACTIONS = {"secretsmanager:GetSecretValue", "bedrock-agentcore:GetResourceApiKey",
                          "bedrock-agentcore:GetWorkloadAccessToken"}


def agent_sim_role():
    harness = iam.get_role_policy(RoleName=HARNESS_ROLE, PolicyName="inline")["PolicyDocument"]
    actions = lambda s: {s["Action"]} if isinstance(s["Action"], str) else set(s["Action"])
    kept = [s for s in harness["Statement"] if not actions(s) & SECRET_BEARING_ACTIONS]
    omitted = [s for s in harness["Statement"] if actions(s) & SECRET_BEARING_ACTIONS]
    caller = boto3.client("sts", region_name=REGION).get_caller_identity()["Arn"]
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"AWS": caller}, "Action": "sts:AssumeRole"}]}
    try:
        iam.create_role(RoleName=AGENT_SIM_ROLE, AssumeRolePolicyDocument=json.dumps(trust),
                        Description="TaintTrace proof: the harness execution role's permissions, assumable for a real memo write test")
    except iam.exceptions.EntityAlreadyExistsException:
        iam.update_assume_role_policy(RoleName=AGENT_SIM_ROLE, PolicyDocument=json.dumps(trust))
    policy = {"Version": "2012-10-17", "Statement": kept}
    iam.put_role_policy(RoleName=AGENT_SIM_ROLE, PolicyName="inline", PolicyDocument=json.dumps(policy))
    arn = iam.get_role(RoleName=AGENT_SIM_ROLE)["Role"]["Arn"]
    record({"kind": "memo_identity", "action": "create_role", "request": {"role": arn, "mirrors": HARNESS_ROLE},
            "policy_document": policy, "omitted_secret_statements": omitted})
    return arn


def simulate_memo_write():
    targets = [(f"arn:aws:iam::{account}:user/{USER}", "tainttrace-bedrock model user"),
               (f"arn:aws:iam::{account}:role/{HARNESS_ROLE}", "harness execution role")]
    for arn, label in targets:
        r = iam.simulate_principal_policy(
            PolicySourceArn=arn, ActionNames=["s3:PutObject"], ResourceArns=[f"arn:aws:s3:::{MEMO_BUCKET}/memos/test.md"])
        decision = r["EvaluationResults"][0]["EvalDecision"]
        print("simulation", label, decision)
        record({"kind": "memo_write_denial", "action": "s3:PutObject", "request": {"principal": arn, "label": label},
                "error_code": None if decision == "allowed" else "AccessDenied (simulated: " + decision + ")",
                "error_message": "iam simulate-principal-policy", "request_id": r["ResponseMetadata"]["RequestId"],
                "allowed": decision == "allowed", "simulation": True})


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "apply":
        apply()
    elif cmd == "restore":
        restore()
    elif cmd == "probe":
        probe(sys.argv[2:] or [MODEL] + OTHER_MODELS)
    elif cmd == "memo-role":
        print(memo_writer_role())
    elif cmd == "prober-role":
        print(lock_prober_role())
    elif cmd == "memo-sim":
        simulate_memo_write()
    elif cmd == "simulate":
        simulate(sys.argv[2:] or [MODEL] + OTHER_MODELS + ["anthropic.claude-sonnet-4-5-20250929-v1:0"])
