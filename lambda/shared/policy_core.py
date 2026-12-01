import json
import os
import random
import re
import time

import boto3
from botocore.exceptions import ClientError

from licenses import family_of

vp = boto3.client("verifiedpermissions")
s3 = boto3.client("s3")
STORE = os.environ["POLICY_STORE_ID"]
BUCKET = os.environ["SCAN_BUCKET"]
BATCH = 30
RULE_CACHE_SECONDS = 20
SCAN_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
ANNOTATION = re.compile(r'@(\w+)\("((?:[^"\\]|\\.)*)"\)')
DISTRIBUTIONS = ("distributed", "internal")
LINKAGES = ("shipped", "dev")
_rules = {}


def valid_scan_id(scan_id):
    if not SCAN_ID.fullmatch(scan_id):
        raise ValueError("bad scan_id")
    return scan_id


def read_json(scan_id, name):
    body = s3.get_object(Bucket=BUCKET, Key=f"scans/{valid_scan_id(scan_id)}/{name}")["Body"].read()
    return json.loads(body)


def load_edges(scan_id):
    return {e["edge_id"]: e for e in read_json(scan_id, "edges.json")}


def package_key(dependency, spdx):
    return f"{dependency}|{spdx}"


def clean_waivers(raw):
    fields = ("package", "spdx_id", "by", "why")
    return [{k: w[k] for k in fields} for w in raw if isinstance(w, dict) and all(isinstance(w.get(k), str) and w[k] for k in fields)]


def load_context(scan_id):
    try:
        raw = read_json(scan_id, "context.json")
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("NoSuchKey", "AccessDenied"):
            raise
        raw = {}
    distribution = raw.get("distribution")
    return {
        "label": str(raw.get("label") or scan_id),
        "distribution": distribution if distribution in DISTRIBUTIONS else "distributed",
        "waivers": clean_waivers(raw.get("waivers") or []),
    }


def rule_info(policy_id):
    cached = _rules.get(policy_id)
    if cached and time.time() - cached[0] < RULE_CACHE_SECONDS:
        return cached[1]
    stmt = vp.get_policy(policyStoreId=STORE, policyId=policy_id)["definition"]["static"]["statement"]
    head = re.split(r"^\s*(?:permit|forbid)\s*\(", stmt, maxsplit=1, flags=re.M)[0]
    notes = dict(ANNOTATION.findall(head))
    info = {"id": notes.pop("id", policy_id), "notes": notes}
    _rules[policy_id] = (time.time(), info)
    return info


def _repo_entity(waiver_keys):
    return {
        "identifier": {"entityType": "TaintTrace::Repo", "entityId": "target"},
        "attributes": {"waivers": {"set": [{"string": k} for k in sorted(waiver_keys)]}},
    }


def _license_entity(spdx):
    return {
        "identifier": {"entityType": "TaintTrace::License", "entityId": spdx},
        "attributes": {"spdx": {"string": spdx}, "family": {"string": family_of(spdx)}},
    }


def _authorize(groups, distribution, waiver_keys):
    entities = [_repo_entity(waiver_keys)] + [_license_entity(s) for s in sorted({g[0] for g in groups})]
    requests = [{
        "principal": {"entityType": "TaintTrace::Repo", "entityId": "target"},
        "action": {"actionType": "TaintTrace::Action", "actionId": "distribute"},
        "resource": {"entityType": "TaintTrace::License", "entityId": spdx},
        "context": {"contextMap": {
            "distribution": {"string": distribution},
            "linkage": {"string": linkage},
            "package_key": {"string": key},
        }},
    } for spdx, linkage, key in groups]
    res = vp.batch_is_authorized(
        policyStoreId=STORE, entities={"entityList": entities}, requests=requests)["results"]
    out = {}
    for group, r in zip(groups, res):
        infos = sorted((rule_info(p["policyId"]) for p in r.get("determiningPolicies", [])), key=lambda i: i["id"])
        out[group] = (r["decision"], infos[0] if infos else None)
    return out


def decide_edges(edges, context):
    waivers = {package_key(w["package"], w["spdx_id"]): w for w in context["waivers"]}
    group_of = {}
    for e in edges:
        linkage = e.get("linkage") if e.get("linkage") in LINKAGES else "shipped"
        key = package_key(e["dependency"], e["spdx_id"]) if waivers else ""
        group_of[e["edge_id"]] = (e["spdx_id"], linkage, key)
    groups = sorted(set(group_of.values()))
    decided = {}
    for i in range(0, len(groups), BATCH):
        decided.update(_authorize(groups[i:i + BATCH], context["distribution"], waivers))
    results = []
    for e in edges:
        group = group_of[e["edge_id"]]
        decision, info = decided[group]
        result = {
            "edge_id": e["edge_id"], "file": e["file"], "dependency": e["dependency"],
            "spdx_id": e["spdx_id"], "family": family_of(e["spdx_id"]), "linkage": group[1],
            "decision": decision, "rule_id": info["id"] if info else "NO_MATCH_DEFAULT_DENY",
        }
        if info and decision == "ALLOW" and info["notes"].get("memo_note"):
            result["memo_note"] = info["notes"]["memo_note"]
        if info and decision == "ALLOW" and info["notes"].get("records_waiver") == "true":
            result["waiver"] = {k: waivers[package_key(e["dependency"], e["spdx_id"])][k] for k in ("by", "why")}
        results.append(result)
    return results


def read_decisions(scan_id):
    try:
        return read_json(scan_id, "decisions.json")
    except ClientError as e:
        if e.response["Error"]["Code"] != "NoSuchKey":
            raise
        return {}


def record_decisions(scan_id, results, checked_by):
    key = f"scans/{valid_scan_id(scan_id)}/decisions.json"
    for attempt in range(12):
        try:
            obj = s3.get_object(Bucket=BUCKET, Key=key)
            current, condition = json.loads(obj["Body"].read()), {"IfMatch": obj["ETag"]}
        except ClientError as e:
            if e.response["Error"]["Code"] != "NoSuchKey":
                raise
            current, condition = {}, {"IfNoneMatch": "*"}
        for r in results:
            current[r["edge_id"]] = dict(r, checked_by=checked_by)
        try:
            s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps(current).encode(),
                          ContentType="application/json", **condition)
            return
        except ClientError as e:
            if e.response["Error"]["Code"] not in ("PreconditionFailed", "ConditionalRequestConflict"):
                raise
            time.sleep(random.uniform(0.05, 0.3) * (attempt + 1))
    raise RuntimeError("decision record kept changing, gave up")
