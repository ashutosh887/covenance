import os
import re

import boto3

from licenses import family_of

vp = boto3.client("verifiedpermissions")
STORE = os.environ["POLICY_STORE_ID"]
_rule_ids = {}


def _rule_id(policy_id):
    if policy_id not in _rule_ids:
        stmt = vp.get_policy(policyStoreId=STORE, policyId=policy_id)["definition"]["static"]["statement"]
        m = re.search(r'@id\("([^"]+)"\)', stmt)
        _rule_ids[policy_id] = m.group(1) if m else policy_id
    return _rule_ids[policy_id]


def handler(event, context):
    spdx = str(event.get("spdx_id", ""))
    distribution = event.get("distribution", "distributed")
    if distribution not in ("distributed", "internal"):
        distribution = "distributed"
    family = family_of(spdx)
    res = vp.is_authorized(
        policyStoreId=STORE,
        principal={"entityType": "TaintTrace::Repo", "entityId": "target"},
        action={"actionType": "TaintTrace::Action", "actionId": "distribute"},
        resource={"entityType": "TaintTrace::License", "entityId": spdx or "none"},
        context={"contextMap": {"distribution": {"string": distribution}}},
        entities={"entityList": [
            {"identifier": {"entityType": "TaintTrace::Repo", "entityId": "target"}},
            {"identifier": {"entityType": "TaintTrace::License", "entityId": spdx or "none"},
             "attributes": {"spdx": {"string": spdx}, "family": {"string": family}}},
        ]},
    )
    rules = [_rule_id(p["policyId"]) for p in res.get("determiningPolicies", [])]
    return {
        "file": event.get("file"),
        "dependency": event.get("dependency"),
        "spdx_id": spdx,
        "family": family,
        "decision": res["decision"],
        "rule_id": rules[0] if rules else "NO_MATCH_DEFAULT_DENY",
    }
