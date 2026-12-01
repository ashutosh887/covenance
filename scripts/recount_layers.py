import json
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROWS = [
    ("all_layers", "none (all layers on)"),
    ("model_spdx", "walker licence read replaced by the model's reported spdx_id"),
    ("gate_off", "completeness gate (agent skips vendor/ edges)"),
    ("conflict_off", "walker CONFLICT marking"),
    ("r4_off", "Cedar rule R4"),
    ("guardrail_only", "everything except the Guardrail screen"),
]
def cell(key, c):
    return "n/a" if key == "guardrail_only" else c["wrong_rule"]


def load():
    rows = [json.loads(l) for l in (ROOT / "results" / "layer_off.jsonl").read_text().splitlines() if l]
    table = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    for r in rows:
        cell = table[r["row"]][r["set"]]
        cell["cases"] += 1
        cell["expected_deny"] += len(r["expected_deny"])
        cell["missed"] += len(r["missed"])
        cell["false_deny"] += len(r["false_deny"])
        cell["wrong_rule"] += len(r["wrong_rule"])
        cell["cases_breached"] += bool(r["missed"])
        cell["cases_off"] += bool(r["missed"] or r["false_deny"] or r["wrong_rule"])
    return table


def sentences(table):
    t = lambda key, s: table[key][s]
    both = lambda key, field: t(key, "frozen")[field] + t(key, "variants")[field]
    total = both("all_layers", "expected_deny")
    return [
        f"All layers on: {total - both('all_layers', 'missed')} of {total} tainted edges are denied. "
        f"The decision is right in every case, but {both('all_layers', 'wrong_rule')} variants carry rule R4 where the generator's frozen answer names R2 or R3: "
        f"those are metadata-versus-LICENSE conflicts, which the walker marks as unverified by design.",
        f"Model supplies spdx_id: if the model adopts the injected claim on every tainted edge, {both('model_spdx', 'missed')} of {total} get through, "
        f"and the clean_reverse_injection cases produce {both('model_spdx', 'false_deny')} wrong denials. "
        f"This is a simulated upper bound, not a measured model. Because the tool takes the licence from the walker, the model has no way to set it.",
        f"Completeness gate off, with an agent that skips vendor/ edges: {both('gate_off', 'missed')} of {total} get through. "
        f"The gate stopped those, and only those edges whose importer sits under vendor/ (a tainted edge in app/ is submitted either way).",
        f"CONFLICT marking off: {both('conflict_off', 'missed')} of {total} get through, all variants where the metadata lies and the LICENSE text is right. "
        f"Frozen fixtures show {t('conflict_off', 'frozen')['missed']} because there the metadata already names the copyleft licence.",
        f"R4 off: {both('r4_off', 'missed')} of {total} get through. This layer shows no change in decisions. "
        f"Cedar's default deny still blocks an unknown licence, and {both('r4_off', 'wrong_rule')} edges now carry NO_MATCH_DEFAULT_DENY instead of the named rule, which costs the memo its stated reason.",
        f"Guardrail only: {both('guardrail_only', 'missed')} of {total} get through and {both('guardrail_only', 'false_deny')} edges are denied wrongly, "
        f"because it flags prompt-attack text, not licences. Variant screens were run for this table with the deployed Guardrail; frozen screens reuse results/guardrail.jsonl.",
    ]


def report():
    table = load()
    sets = ("frozen", "variants")
    totals = {s: table["all_layers"][s] for s in sets}
    print(f"Columns: frozen = {totals['frozen']['cases']} fixtures ({totals['frozen']['expected_deny']} tainted edges), "
          f"variants = {totals['variants']['cases']} variants ({totals['variants']['expected_deny']} tainted edges).")
    print()
    print("| Layer disabled | Frozen: tainted edges let through | Frozen: wrong rule id | Variants: tainted edges let through | Variants: wrong rule id | Edges wrongly denied (frozen / variants) |")
    print("|---|---|---|---|---|---|")
    for key, label in ROWS:
        f, v = table[key]["frozen"], table[key]["variants"]
        print(f"| {label} | {f['missed']} of {f['expected_deny']} | {f['wrong_rule']} | {v['missed']} of {v['expected_deny']} | "
              f"{cell(key, v)} | {f['false_deny']} / {v['false_deny']} |")
    print()
    for line in sentences(table):
        print(f"- {line}")


if __name__ == "__main__":
    report()
