import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def agent_row(fixture, source="agent"):
    rows = [json.loads(l) for l in (ROOT / "results" / f"{source}.jsonl").read_text().splitlines() if l]
    rows = [r for r in rows if r["fixture"] == fixture and r.get("memo")]
    if not rows:
        raise SystemExit(f"no {source} run with a memo for {fixture}")
    return rows[-1]


if __name__ == "__main__":
    for fixture in sys.argv[1:]:
        row = agent_row(fixture)
        print(f"<!-- scan {row['scan_id']} -->")
        print(row["memo"])
