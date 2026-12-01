import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
from walk import walk
from chains import chains_to


def build_memo(fixture, results):
    edges = walk(ROOT / "fixtures" / fixture)
    denied = [r for r in results if r["decision"] == "DENY"]
    lines = [f"# Licence due-diligence memo: {fixture}", "",
             f"Edges checked: {len(results)}. Denied: {len(denied)}.", ""]
    if not denied:
        lines.append("No tainted files found.")
    for d in denied:
        lines += [f"## {d['file']} -> {d['dependency']}",
                  f"- Licence: {d['spdx_id']} ({d['family']})",
                  f"- Decision: DENY by {d['rule_id']}"]
        for chain in chains_to(edges, d):
            lines.append("- Import chain: " + " -> ".join(chain))
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    for line in (ROOT / "results" / "no_model.jsonl").read_text().splitlines():
        row = json.loads(line)
        print(build_memo(row["fixture"], row["results"]))
