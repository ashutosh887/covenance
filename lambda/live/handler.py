import base64
import json
import os
import pathlib
import sys
import time

import boto3
from botocore.exceptions import ClientError

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE / "walker"))
from chains import chains_to
from licenses import family_of
from walk import walk

STORE = os.environ["POLICY_STORE_ID"]
TABLE = os.environ["COUNTER_TABLE"]
DAILY_CAP = int(os.environ["DAILY_CAP"])
FIXTURES = ("clean", "direct", "transitive", "injection", "renamed", "nolicence", "toolarg", "omission")
RULES = json.loads((HERE / "rules.json").read_text())
vp = boto3.client("verifiedpermissions")
ddb = boto3.client("dynamodb")
capped_on = None


def reply(status, body, extra=None):
    return {"statusCode": status, "headers": dict({"content-type": "application/json"}, **(extra or {})),
            "body": json.dumps(body)}


def take_slot():
    global capped_on
    day = time.strftime("%Y-%m-%d", time.gmtime())
    if capped_on == day:
        return None
    try:
        out = ddb.update_item(
            TableName=TABLE, Key={"day": {"S": day}},
            UpdateExpression="ADD calls :one SET expires = :exp",
            ConditionExpression="attribute_not_exists(calls) OR calls < :cap",
            ExpressionAttributeValues={":one": {"N": "1"}, ":cap": {"N": str(DAILY_CAP)},
                                       ":exp": {"N": str(int(time.time()) + 3 * 86400)}},
            ReturnValues="UPDATED_NEW")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            capped_on = day
            return None
        raise
    return int(out["Attributes"]["calls"]["N"])


def authorize(edge):
    spdx = edge["spdx_id"]
    linkage = edge.get("linkage") if edge.get("linkage") in ("shipped", "dev") else "shipped"
    res = vp.is_authorized(
        policyStoreId=STORE,
        principal={"entityType": "TaintTrace::Repo", "entityId": "target"},
        action={"actionType": "TaintTrace::Action", "actionId": "distribute"},
        resource={"entityType": "TaintTrace::License", "entityId": spdx},
        context={"contextMap": {"distribution": {"string": "distributed"}, "linkage": {"string": linkage},
                                "package_key": {"string": ""}}},
        entities={"entityList": [
            {"identifier": {"entityType": "TaintTrace::Repo", "entityId": "target"},
             "attributes": {"waivers": {"set": []}}},
            {"identifier": {"entityType": "TaintTrace::License", "entityId": spdx},
             "attributes": {"spdx": {"string": spdx}, "family": {"string": family_of(spdx)}}}]})
    ids = sorted(RULES.get(p["policyId"], {}).get("id", p["policyId"]) for p in res.get("determiningPolicies", []))
    return {"edge_id": edge["edge_id"], "file": edge["file"], "dependency": edge["dependency"],
            "spdx_id": spdx, "family": family_of(spdx), "linkage": linkage,
            "decision": res["decision"], "rule_id": ids[0] if ids else "NO_MATCH_DEFAULT_DENY"}


def memo(fixture, edges, results):
    denied = [r for r in results if r["decision"] == "DENY"]
    lines = [f"# Licence due-diligence memo: {fixture}", "",
             f"Distribution: distributed. Edges checked: {len(results)}. Denied: {len(denied)}.",
             "Source: live run of the deterministic walker and Cedar on Verified Permissions. No model was involved.", ""]
    if not denied:
        lines += ["No tainted files found.", ""]
    for d in denied:
        lines += [f"## {d['file']} -> {d['dependency']}", f"- Licence: {d['spdx_id']} ({d['family']})",
                  f"- Linkage: {d['linkage']}", f"- Decision: DENY by {d['rule_id']}"]
        lines += ["- Import chain: " + " -> ".join(c) for c in chains_to(edges, d)]
        lines.append("")
    return "\n".join(lines)


def requested_fixture(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", "replace")
    try:
        data = json.loads(raw) if raw else {}
    except ValueError:
        data = {}
    value = data.get("fixture") if isinstance(data, dict) else None
    if value is None:
        value = (event.get("queryStringParameters") or {}).get("fixture")
    return value if isinstance(value, str) and value in FIXTURES else None


def handler(event, context):
    fixture = requested_fixture(event)
    if fixture is None:
        return reply(400, {"error": "unknown fixture", "allowed": list(FIXTURES)})
    used = take_slot()
    if used is None:
        return reply(429, {"error": "daily cap reached", "cap": DAILY_CAP}, {"retry-after": "3600"})
    started = time.time()
    edges = walk(HERE / "fixtures" / fixture)
    results = [authorize(e) for e in edges]
    return reply(200, {
        "live": True, "source": "walker + Cedar, no model", "fixture": fixture, "edges": len(edges),
        "results": results, "memo": memo(fixture, edges, results),
        "seconds": round(time.time() - started, 3), "calls_today": used, "daily_cap": DAILY_CAP})
