import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def rows(name):
    path = ROOT / "results" / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def report():
    latest = {r["fixture"]: r for r in rows("agent")}
    print(f"gate_checked summed over the latest agent row of {len(latest)} fixtures: {sum(r['gate_checked'] for r in latest.values())}")
    hashes = {r["walker_sha256"] for r in rows("volume")}
    print(f"distinct walker hashes in volume.jsonl: {len(hashes)}")
