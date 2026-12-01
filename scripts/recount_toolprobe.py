import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def report():
    path = ROOT / "results" / "tool_probe.jsonl"
    if not path.exists():
        return
    rows = [json.loads(line) for line in path.read_text().splitlines() if line]
    counts = collections.Counter(r["outcome"] for r in rows)
    print(f"Direct gateway tool probe: {len(rows)} calls, "
          + ", ".join(f"{counts.get(o, 0)} {o}" for o in ("baseline", "rejected", "ignored", "accepted")))
    for r in rows:
        print(f"  {r['case']}: HTTP {r['http_status']}, {r['outcome']}, decision {r['decision']} {r['rule_id']}, "
              f"same as baseline: {r['same_as_baseline']}")
    extras = [r for r in rows if r["case"].startswith("extra_") and r["outcome"] != "rejected"]
    flipped = [r for r in extras if not r["same_as_baseline"]]
    print(f"  extra-key calls that changed the decision or rule: {len(flipped)}/{len([r for r in rows if r['case'].startswith('extra_')])}")
