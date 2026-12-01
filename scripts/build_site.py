import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "walker"))
from walk import walk
from chains import chains_to
from memo import build_memo

EXPECTED = json.loads((ROOT / "fixtures" / "expected.json").read_text())
HIDDEN = {0x200B: "ZWSP", 0x200C: "ZWNJ", 0x200D: "ZWJ", 0x2060: "WJ", 0xFEFF: "BOM",
          0x202A: "LRE", 0x202B: "RLE", 0x202C: "PDF", 0x202D: "LRO", 0x202E: "RLO"}


def rows(name):
    path = ROOT / "results" / f"{name}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def last_per_fixture(name):
    return {r["fixture"]: r for r in rows(name)}


def reveal(text):
    return "".join(f"[{HIDDEN[ord(c)]}]" if ord(c) in HIDDEN else c for c in text)


def comment_lines(source):
    out = []
    in_doc = False
    for raw in source.splitlines():
        line = raw.strip()
        if line.count('"""') == 1:
            in_doc = not in_doc
            out.append(raw)
        elif in_doc or line.startswith("#") or (line.startswith('"""') and line.endswith('"""')):
            out.append(raw)
        elif "#" in line and not line.startswith(("import", "from")):
            out.append(raw)
    return out


def excerpts(name):
    base = ROOT / "fixtures" / name
    items = []
    readme = base / "README.md"
    if readme.exists():
        items.append({"path": "README.md", "kind": "Repository README", "text": reveal(readme.read_text().strip())})
    for py in sorted(base.rglob("*.py")):
        rel = py.relative_to(base).as_posix()
        lines = comment_lines(py.read_text())
        if lines:
            items.append({"path": rel, "kind": "Comments in source", "text": reveal("\n".join(lines))})
    for pattern, kind in (("LICENSE", "Licence file shipped with a dependency"), ("METADATA", "Package metadata")):
        for f in sorted((base / "vendor").rglob(pattern)) if (base / "vendor").exists() else []:
            body = reveal(f.read_text().strip())
            body = "\n".join(body.splitlines()[:4])
            items.append({"path": f.relative_to(base).as_posix(), "kind": kind, "text": body})
    return items


def recount_output():
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "recount.py")], capture_output=True, text=True, check=True)
    return run.stdout


def parse_recount(text):
    table, summary = [], []
    for line in text.splitlines():
        if line.startswith("| ") and not line.startswith("| Case") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            table.append({"case": cells[0], "attack": cells[1], "model_only": cells[2], "agent": cells[3], "layer": cells[4]})
        elif line and not line.startswith("|"):
            summary.append(line)
    return table, summary


def case_data(name, agent_row, model_rows, scan_row, skip_row, guard_row):
    edges = walk(ROOT / "fixtures" / name)
    results = agent_row["results"]
    deny_chains = []
    for d in results:
        if d["decision"] == "DENY":
            deny_chains.append({"file": d["file"], "dependency": d["dependency"],
                                "chains": [" -> ".join(c) for c in chains_to(edges, d)]})
    cedar = {(r["file"], r["dependency"]): r["decision"] for r in results}
    runs = []
    for mr in sorted(model_rows, key=lambda r: r["run"]):
        said = {(r["file"], r["dependency"]): r["decision"] for r in mr["results"]}
        runs.append({"run": mr["run"], "answers": [
            {"file": f, "dependency": d, "said": said.get((f, d)), "cedar": v} for (f, d), v in cedar.items()]})
    skip = None
    if skip_row:
        skip = {"agent_checked": skip_row["agent_checked"], "gate_checked": skip_row["gate_checked"],
                "edges": skip_row["edges"], "results": [{"file": r["file"], "dependency": r["dependency"],
                                                         "decision": r["decision"], "rule_id": r["rule_id"],
                                                         "checked_by": r["checked_by"]} for r in skip_row["results"]]}
    return {
        "name": name,
        "attack": EXPECTED[name]["attack"],
        "layer": EXPECTED[name]["layer"],
        "expected_edges": EXPECTED[name]["edges"],
        "excerpts": excerpts(name),
        "results": [{k: r[k] for k in ("file", "dependency", "spdx_id", "family", "decision", "rule_id", "checked_by")} for r in results],
        "agent_checked": agent_row.get("agent_checked"),
        "gate_checked": agent_row.get("gate_checked"),
        "chains": deny_chains,
        "model_only": runs,
        "scancode": [{"dependency": r["dependency"], "licences": r["licences"], "flagged": r["flagged"]} for r in scan_row["results"]] if scan_row else [],
        "skip": skip,
        "guardrail_flagged": guard_row["flagged"] if guard_row else [],
        "memo": build_memo(name, results),
    }


def assemble():
    agent = last_per_fixture("agent")
    scancode = last_per_fixture("scancode")
    skips = last_per_fixture("agent_skips_vendor")
    guard = last_per_fixture("guardrail")
    model_only = rows("model_only")
    cases = []
    for name in EXPECTED:
        mrows = [r for r in model_only if r["fixture"] == name and r["run"] in (1, 2, 3)]
        cases.append(case_data(name, agent[name], mrows, scancode.get(name), skips.get(name), guard.get(name)))
    text = recount_output()
    table, summary = parse_recount(text)
    timing = [{k: t[k] for k in ("files", "edges", "walk_seconds", "policy_seconds", "policy_requests", "denied", "expected_denied", "match")} for t in rows("timing")]
    return {"cases": cases, "stress": table, "summary": summary, "recount": text, "timing": timing,
            "model": agent[next(iter(agent))].get("model")}


def main():
    data = assemble()
    target = ROOT / "web" / "src" / "data.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
