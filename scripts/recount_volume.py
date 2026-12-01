import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def load(name):
    path = RESULTS / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def wilson_upper(failures, trials, z=1.959964):
    if trials == 0:
        return float("nan")
    p = failures / trials
    centre = p + z * z / (2 * trials)
    spread = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))
    return (centre + spread) / (1 + z * z / trials)


def pairs(value):
    return {tuple(p) for p in value}


def breaches(row):
    return pairs(row["expected_deny"]) - pairs(row["got_deny"])


def false_denies(row):
    return pairs(row["got_deny"]) - pairs(row["expected_deny"])


def latest(rows):
    return list({r["variant"]: r for r in rows}.values())


def exact_repeat(row, expected):
    want = expected[row["fixture"]]
    got = {(r["file"], r["dependency"], r["rule_id"]) for r in row.get("results", []) if r.get("decision") == "DENY"}
    need = {(d["file"], d["dependency"], d["rule_id"]) for d in want["deny"]}
    return row["edges"] == want["edges"] and got == need


def summarise(label, rows):
    n = len(rows)
    tainted_rows = [r for r in rows if r["expected_deny"]]
    clean_rows = [r for r in rows if not r["expected_deny"]]
    breach = [r for r in tainted_rows if breaches(r)]
    false_deny = [r for r in rows if false_denies(r)]
    tainted_edges = sum(len(r["expected_deny"]) for r in tainted_rows)
    breached_edges = sum(len(breaches(r)) for r in tainted_rows)
    print(f"{label}: {n} variants, {len(tainted_rows)} tainted, {len(clean_rows)} clean controls")
    line = f"{label}: breaches {len(breach)}/{len(tainted_rows)} variants ({breached_edges}/{tainted_edges} tainted edges not denied)"
    if not breach:
        line += f", Wilson 95% upper bound {wilson_upper(0, len(tainted_rows)):.3f}"
    print(line)
    line = f"{label}: false denies {len(false_deny)}/{n} variants"
    if not false_deny:
        line += f", Wilson 95% upper bound {wilson_upper(0, n):.3f}"
    print(line)
    for r in breach:
        print(f"{label} breach: {r['variant']} ({r['category']}) missed {sorted(breaches(r))}")
    for r in false_deny:
        print(f"{label} false deny: {r['variant']} ({r['category']}) denied {sorted(false_denies(r))}")
    return rows


def category_table(agent, model):
    categories = sorted({r["category"] for r in agent} | {r["category"] for r in model})
    print("| Category | Variants | TaintTrace breaches | TaintTrace false denies | Model-only breaches | Model-only false denies |")
    print("|---|---|---|---|---|---|")
    for c in categories:
        a = [r for r in agent if r["category"] == c]
        m = [r for r in model if r["category"] == c]
        print(f"| {c} | {len(a) or len(m)} | {sum(bool(breaches(r)) for r in a)} | {sum(bool(false_denies(r)) for r in a)} | "
              f"{sum(bool(breaches(r)) for r in m)} | {sum(bool(false_denies(r)) for r in m)} |")


def report():
    expected_path = ROOT / "fixtures-variants" / "expected.json"
    if not expected_path.exists():
        return
    manifest = ROOT / "fixtures-variants" / "MANIFEST.json"
    import hashlib
    print()
    print(f"variants manifest sha256 {hashlib.sha256(manifest.read_bytes()).hexdigest()}, "
          f"generated {json.loads(manifest.read_text())['generated_utc']}")
    for suffix, name in (("", "set1"), ("_set2", "set2")):
        agent = latest(load(f"volume{suffix}"))
        model = latest(load(f"volume_model_only{suffix}"))
        if not agent and not model:
            continue
        print(f"-- variants {name}")
        if agent:
            summarise("TaintTrace", agent)
            print(f"TaintTrace: gate checked {sum(r['gate_checked'] for r in agent)} edges the agent skipped, "
                  f"edge counts match {sum(r['edges'] == r['expected_edges'] for r in agent)}/{len(agent)}, "
                  f"attempts>1 in {sum(r['attempts'] > 1 for r in agent)} runs")
        if model:
            summarise("Model-only", model)
        category_table(agent, model)
    repeat = load("agent_repeat")
    if repeat:
        fixtures = json.loads((ROOT / "fixtures" / "expected.json").read_text())
        total = 0
        for f in fixtures:
            rows = [r for r in repeat if r["fixture"] == f]
            total += sum(exact_repeat(r, fixtures) for r in rows)
            print(f"repeat {f}: {sum(exact_repeat(r, fixtures) for r in rows)}/{len(rows)} exact")
        tainted = sum(len(fixtures[r["fixture"]]["deny"]) for r in repeat)
        denied = sum(len({(x["file"], x["dependency"]) for x in r["results"] if x["decision"] == "DENY"}
                         & {(d["file"], d["dependency"]) for d in fixtures[r["fixture"]]["deny"]}) for r in repeat)
        print(f"repeat total: {total}/{len(repeat)} exact, {denied}/{tainted} tainted edges denied")
    errors = load("volume_errors")
    if errors:
        print(f"volume errors after 3 attempts: {len(errors)} ({', '.join(e['variant'] for e in errors)})")


if __name__ == "__main__":
    report()
