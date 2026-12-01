import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PERMITTED_MODEL = "openai.gpt-oss-120b"


def rows():
    path = ROOT / "results" / "proofs.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def by_layer(selected):
    layers = collections.Counter()
    for r in selected:
        message = r.get("error_message") or ""
        layers["object lock" if "object lock" in message else "iam explicit deny"] += 1
    return layers


def describe(counter):
    return ", ".join(f"{n} by {name}" for name, n in sorted(counter.items())) or "none"


def report():
    data = rows()
    refused = lambda kind: [r for r in data if r.get("kind") == kind and r.get("allowed") is False]
    deletes = refused("object_lock_delete_refusal")
    codes = sorted({r["error_code"] for r in deletes})
    print(f"Object Lock version delete refusals: {len(deletes)} ({', '.join(codes) or 'none'}): {describe(by_layer(deletes))}")
    shortening = refused("object_lock_retention_shortening_refusal")
    print(f"Retention shortening refusals: {len(shortening)} ({', '.join(sorted({r['error_code'] for r in shortening})) or 'none'}): {describe(by_layer(shortening))}")
    markers = [r for r in data if r.get("kind") == "object_lock_delete_marker" and r.get("allowed") is True]
    print(f"Delete without version id added a delete marker: {len(markers)}")
    held = [r for r in data if r.get("action") == "get_object_retention"]
    if held:
        print(f"Test object retention read back: {held[-1]['result']['Mode']} until {held[-1]['result']['RetainUntilDate']}")
    real = [r for r in data if r.get("kind") == "mantle_model_call" and r["request"]["model"] != PERMITTED_MODEL and r.get("allowed") is False]
    print(f"Mantle other-model denials through the scoped key: {len(real)} ({', '.join(sorted({r['request']['model'] for r in real})) or 'none'}), {', '.join(sorted({r['error_code'] for r in real})) or 'none'}")
    allowed = [r for r in data if r.get("kind") == "mantle_model_call" and r["request"]["model"] == PERMITTED_MODEL and r.get("allowed")]
    print(f"Mantle permitted-model calls answered: {len(allowed)}")
    simulated = [r for r in data if r.get("kind") == "mantle_model_simulation" and r.get("allowed") is False]
    print(f"Mantle other-model denials by policy simulation: {len(simulated)}")
    writes = [r for r in data if r.get("kind") == "memo_write_denial"]
    print(f"Memo write denials by policy simulation: {sum(1 for r in writes if not r['allowed'])} of {len(writes)} identities")


if __name__ == "__main__":
    report()
