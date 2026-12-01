import io
import json
import os
import pathlib
import re
import sys
import zipfile

import boto3
from botocore.exceptions import ClientError

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from deploy import PREFIX, REGION, ROOT, acct, lam, log, role, save, state, vp

NAME = f"{PREFIX}-live"
TABLE = f"{PREFIX}-live-counter"
DAILY_CAP = int(os.environ.get("LIVE_CAP", "200"))
RESERVED_CONCURRENCY = 3
FIXTURES = ("clean", "direct", "transitive", "injection", "renamed", "nolicence", "toolarg", "omission")
ORIGINS = ["https://trycovenance.vercel.app", "http://localhost:5173", "http://localhost:4173"]
ddb = boto3.client("dynamodb", region_name=REGION)


def rules_json():
    out = {}
    for p in vp.list_policies(policyStoreId=state["policy_store_id"])["policies"]:
        stmt = vp.get_policy(policyStoreId=state["policy_store_id"], policyId=p["policyId"])["definition"]["static"]["statement"]
        head = stmt.split("permit", 1)[0].split("forbid", 1)[0]
        notes = dict(re.findall(r'@(\w+)\("((?:[^"\\]|\\.)*)"\)', head))
        out[p["policyId"]] = {"id": notes.get("id", p["policyId"])}
    return out


def package():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "lambda" / "live" / "handler.py", "handler.py")
        z.write(ROOT / "lambda" / "shared" / "licenses.py", "licenses.py")
        z.writestr("rules.json", json.dumps(rules_json()))
        for f in sorted((ROOT / "walker").rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, "walker/" + f.relative_to(ROOT / "walker").as_posix())
        for fixture in FIXTURES:
            base = ROOT / "fixtures" / fixture
            for f in sorted(base.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts:
                    z.write(f, f"fixtures/{fixture}/" + f.relative_to(base).as_posix())
    return buf.getvalue()


def counter_table():
    try:
        ddb.create_table(
            TableName=TABLE, BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "day", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "day", "KeyType": "HASH"}])
        log(f"created table {TABLE}")
    except ClientError as e:
        if e.response["Error"]["Code"] != "ResourceInUseException":
            raise
    ddb.get_waiter("table_exists").wait(TableName=TABLE)
    if ddb.describe_time_to_live(TableName=TABLE)["TimeToLiveDescription"]["TimeToLiveStatus"] == "DISABLED":
        ddb.update_time_to_live(TableName=TABLE, TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires"})


def live_policy():
    return {
        "Version": "2012-10-17",
        "Statement": [
            {"Effect": "Allow", "Action": "verifiedpermissions:IsAuthorized", "Resource": state["policy_store_arn"]},
            {"Effect": "Allow", "Action": "dynamodb:UpdateItem",
             "Resource": f"arn:aws:dynamodb:{REGION}:{acct}:table/{TABLE}"},
        ],
    }


def function(role_arn):
    code = package()
    env = {"Variables": {"POLICY_STORE_ID": state["policy_store_id"], "COUNTER_TABLE": TABLE,
                         "DAILY_CAP": str(DAILY_CAP)}}
    try:
        lam.get_function(FunctionName=NAME)
        lam.update_function_code(FunctionName=NAME, ZipFile=code)
        lam.get_waiter("function_updated").wait(FunctionName=NAME)
        lam.update_function_configuration(FunctionName=NAME, Environment=env, Timeout=15, MemorySize=256)
    except lam.exceptions.ResourceNotFoundException:
        lam.create_function(FunctionName=NAME, Runtime="python3.12", Role=role_arn, Handler="handler.handler",
                            Code={"ZipFile": code}, Timeout=15, MemorySize=256, Environment=env)
        log(f"created lambda {NAME}")
    lam.get_waiter("function_active_v2").wait(FunctionName=NAME)
    lam.get_waiter("function_updated").wait(FunctionName=NAME)
    lam.put_function_concurrency(FunctionName=NAME, ReservedConcurrentExecutions=RESERVED_CONCURRENCY)


def public_url():
    cors = {"AllowOrigins": ORIGINS, "AllowMethods": ["POST", "GET"], "AllowHeaders": ["content-type"], "MaxAge": 3600}
    try:
        url = lam.create_function_url_config(FunctionName=NAME, AuthType="NONE", Cors=cors)["FunctionUrl"]
    except lam.exceptions.ResourceConflictException:
        url = lam.update_function_url_config(FunctionName=NAME, AuthType="NONE", Cors=cors)["FunctionUrl"]
    grants = (
        ("public-url", {"Action": "lambda:InvokeFunctionUrl", "FunctionUrlAuthType": "NONE"}),
        ("public-invoke", {"Action": "lambda:InvokeFunction", "InvokedViaFunctionUrl": True}),
    )
    for sid, extra in grants:
        try:
            lam.add_permission(FunctionName=NAME, StatementId=sid, Principal="*", **extra)
        except lam.exceptions.ResourceConflictException:
            pass
    return url


if __name__ == "__main__":
    counter_table()
    arn = role(f"{PREFIX}-live-role", "lambda.amazonaws.com", live_policy(),
               ["arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"])
    function(arn)
    state["live_url"] = public_url()
    save()
    log("live function ready")
    print(json.dumps({"function": NAME, "table": TABLE, "role": f"{PREFIX}-live-role"}))
