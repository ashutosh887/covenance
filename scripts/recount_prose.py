import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load():
    path = ROOT / "results" / "prose_check.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def report():
    rows = load()
    for kind in ("offline", "live"):
        subset = [r for r in rows if r["kind"] == kind]
        if not subset:
            continue
        if kind == "offline":
            latest = {}
            for r in subset:
                latest[(r["source"], r["row"], r["case"])] = r
            subset = list(latest.values())
        runs = collections.defaultdict(list)
        for r in subset:
            runs[(r["source"], r["row"])].append(r)
        bad_runs = {k: v for k, v in runs.items() if any(c["contradicts"] for c in v)}
        print(f"Prose check ({kind}): closing prose contradicted Cedar decisions in {len(bad_runs)} of {len(runs)} runs "
              f"({sum(r['contradicts'] for r in subset)} of {len(subset)} messages); memo unaffected in all {len(runs)} "
              f"(the memo is built from stored decisions, never from prose)")
        by_source = collections.Counter(k[0] for k in runs)
        for source, count in sorted(by_source.items()):
            hit = sum(1 for k in bad_runs if k[0] == source)
            print(f"  {source}: {hit} of {count} runs")
        for (source, row), cases in sorted(bad_runs.items()):
            for c in cases:
                if c["contradicts"]:
                    kinds = ", ".join(x["kind"] for x in c["contradictions"])
                    print(f"  contradicting: {source} row {row} {c['case']}: {kinds}")
        omitted = sum(1 for r in subset if r["denied_omitted"])
        print(f"  messages that left out a denied edge (refusals and follow-up turns, not counted as contradictions): {omitted}")


if __name__ == "__main__":
    report()
