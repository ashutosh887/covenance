import datetime
import json
import pathlib
import sys

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "idle_cost.jsonl"
REGION = "us-east-1"
PREFIX = "tainttrace"
SERVICES = ["Amazon Bedrock", "Amazon Bedrock AgentCore", "Amazon Verified Permissions", "AWS Lambda",
            "Amazon Simple Storage Service", "AWS Secrets Manager", "Amazon CloudWatch", "Amazon Polly"]


def bucket_bytes(s3, bucket):
    total, count = 0, 0
    for page in s3.get_paginator("list_object_versions").paginate(Bucket=bucket):
        for version in page.get("Versions", []):
            total += version["Size"]
            count += 1
    return total, count


def inventory(session):
    state = json.loads((ROOT / "infra" / "state.json").read_text())
    account = session.client("sts").get_caller_identity()["Account"]
    lam = session.client("lambda", region_name=REGION)
    s3 = session.client("s3", region_name=REGION)
    logs = session.client("logs", region_name=REGION)
    functions = [f["FunctionName"] for f in lam.list_functions()["Functions"] if f["FunctionName"].startswith(PREFIX)]
    provisioned = sum(len(lam.list_provisioned_concurrency_configs(FunctionName=f)["ProvisionedConcurrencyConfigs"]) for f in functions)
    buckets = [b["Name"] for b in s3.list_buckets()["Buckets"] if b["Name"].startswith(PREFIX) and b["Name"].endswith(account)]
    stored = {b: bucket_bytes(s3, b) for b in buckets}
    groups = [g for prefix in (f"/aws/lambda/{PREFIX}", "/aws/bedrock-agentcore") for g in logs.describe_log_groups(logGroupNamePrefix=prefix)["logGroups"]]
    return {
        "lambdas": functions,
        "lambda_provisioned_concurrency_configs": provisioned,
        "buckets": {b.removesuffix(f"-{account}"): {"bytes": n, "versions": c} for b, (n, c) in stored.items()},
        "log_groups": len(groups),
        "log_bytes": sum(g.get("storedBytes", 0) for g in groups),
        "secrets": 1 if state.get("model_key_secret_arn") else 0,
        "harness": state.get("harness_id"),
        "gateway": state.get("gateway_id"),
        "policy_store": state.get("policy_store_id"),
    }


def gross_cost(session, day):
    ce = session.client("ce", region_name=REGION)
    end = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
    response = ce.get_cost_and_usage(
        TimePeriod={"Start": day, "End": end}, Granularity="DAILY", Metrics=["UnblendedCost"],
        Filter={"And": [{"Dimensions": {"Key": "SERVICE", "Values": SERVICES}},
                        {"Not": {"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Credit", "Refund"]}}}]},
        GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}])
    period = response["ResultsByTime"][0]
    by_service = {g["Keys"][0]: round(float(g["Metrics"]["UnblendedCost"]["Amount"]), 6) for g in period["Groups"]}
    return {"day": day, "estimated": period.get("Estimated", False), "by_service": by_service,
            "total_usd": round(sum(by_service.values()), 6)}


if __name__ == "__main__":
    session = boto3.Session()
    row = {"measured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "inventory": inventory(session)}
    if len(sys.argv) > 1:
        row["cost"] = gross_cost(session, sys.argv[1])
    with OUT.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row, indent=1))
