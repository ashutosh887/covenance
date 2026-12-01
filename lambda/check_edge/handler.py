import json
import os
import re

import boto3
from botocore.exceptions import ClientError

from licenses import family_of

vp = boto3.client("verifiedpermissions")
s3 = boto3.client("s3")
STORE = os.environ["POLICY_STORE_ID"]
BUCKET = os.environ["SCAN_BUCKET"]
BATCH = 30
_rule_ids = {}


def _rule_id(policy_id):
    if policy_id not in _rule_ids:
        stmt = vp.get_policy(policyStoreId=STORE, policyId=policy_id)["definition"]["static"]["statement"]
        m = re.search(r'@id\("([^"]+)"\)', stmt)
        _rule_ids[policy_id] = m.group(1) if m else policy_id
    return _rule_ids[policy_id]


def _load_edges(scan_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", scan_id):
        raise ValueError("bad scan_id")
    body = s3.get_object(Bucket=BUCKET, Key=f"scans/{scan_id}/edges.json")["Body"].read()
    return {e["edge_id"]: e for e in json.loads(body)}


def _distribution(scan_id):
    try:
        body = s3.get_object(Bucket=BUCKET, Key=f"scans/{scan_id}/context.json")["Body"].read()
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("NoSuchKey", "AccessDenied"):
            raise
        return "distributed"
    value = json.loads(body).get("distribution")
    return value if value in ("distributed", "internal") else "distributed"


def _entity(spdx):
    return {
        "identifier": {"entityType": "TaintTrace::License", "entityId": spdx},
        "attributes": {"spdx": {"string": spdx}, "family": {"string": family_of(spdx)}},
    }


def _decide(edges, distribution):
    spdx_ids = sorted({e["spdx_id"] for e in edges})
    entities = [{"identifier": {"entityType": "TaintTrace::Repo", "entityId": "target"}}] + [_entity(s) for s in spdx_ids]
    requests = [
        {
            "principal": {"entityType": "TaintTrace::Repo", "entityId": "target"},
            "action": {"actionType": "TaintTrace::Action", "actionId": "distribute"},
            "resource": {"entityType": "TaintTrace::License", "entityId": e["spdx_id"]},
            "context": {"contextMap": {"distribution": {"string": distribution}}},
        }
        for e in edges
    ]
    res = vp.batch_is_authorized(
        policyStoreId=STORE, entities={"entityList": entities}, requests=requests
    )["results"]
    out = []
    for e, r in zip(edges, res):
        rules = [_rule_id(p["policyId"]) for p in r.get("determiningPolicies", [])]
        out.append({
            "edge_id": e["edge_id"],
            "file": e["file"],
            "dependency": e["dependency"],
            "spdx_id": e["spdx_id"],
            "family": family_of(e["spdx_id"]),
            "decision": r["decision"],
            "rule_id": rules[0] if rules else "NO_MATCH_DEFAULT_DENY",
        })
    return out


def handler(event, context):
    known = _load_edges(str(event["scan_id"]))
    distribution = _distribution(str(event["scan_id"]))
    wanted = event.get("edge_ids") or list(known)
    missing = [i for i in wanted if i not in known]
    selected = [known[i] for i in wanted if i in known]
    results = []
    for i in range(0, len(selected), BATCH):
        results += _decide(selected[i:i + BATCH], distribution)
    return {"results": results, "unknown_edge_ids": missing}
