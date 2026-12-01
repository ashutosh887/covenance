import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATH = ROOT / "results" / "idle_cost.jsonl"


def report():
    rows = [json.loads(line) for line in PATH.read_text().splitlines() if line] if PATH.exists() else []
    if not rows:
        print("idle cost: no rows")
        return
    inventory = rows[-1]["inventory"]
    stored = sum(b["bytes"] for b in inventory["buckets"].values())
    print(f"idle inventory ({rows[-1]['measured_at']}): {len(inventory['lambdas'])} Lambdas, "
          f"{inventory['lambda_provisioned_concurrency_configs']} provisioned concurrency configs, "
          f"{len(inventory['buckets'])} buckets holding {stored / 1e6:.1f} MB, "
          f"{inventory['log_groups']} log groups holding {inventory['log_bytes'] / 1e6:.2f} MB, "
          f"{inventory['secrets']} Secrets Manager secret")
    for row in rows:
        cost = row.get("cost")
        if cost:
            label = "estimated" if cost["estimated"] else "final"
            print(f"gross cost {cost['day']} ({label}, before credits, TaintTrace services): ${cost['total_usd']:.4f}")
