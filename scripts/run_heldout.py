import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_volume
import scan_no_model

SET_DIR = ROOT / "fixtures-heldout"
RESULTS = ROOT / "results"


def expected_variants():
    expected = json.loads((SET_DIR / "expected.json").read_text())
    expected.pop("_metadata")
    return expected


def run_no_model(vid, expected, out):
    row = scan_no_model.scan(vid, root=SET_DIR)
    entry = {"variant": vid, "category": expected["category"], "truth": expected["truth"],
             "expected_deny": sorted([d["file"], d["dependency"]] for d in expected["deny"]),
             "got_deny": run_volume.denied_pairs(row),
             "got_rules": sorted([r["dependency"], r["rule_id"]] for r in row["results"] if r["decision"] == "DENY"),
             "expected_rules": sorted([d["dependency"], d["rule_id"]] for d in expected["deny"]),
             "edges": row["edges"], "expected_edges": expected["edges"], "seconds": row["seconds"],
             "scan_id": row["scan_id"], "results": row["results"], **run_volume.stamp(SET_DIR)}
    run_volume.append(out, entry)
    print(vid, "no_model", flush=True)


def main(mode, only):
    expected = expected_variants()
    names = [v for v in expected if not only or v in only]
    targets = {"no_model": ("heldout_no_model", run_no_model),
               "agent": ("heldout_agent", run_volume.run_agent_variant),
               "model_only": ("heldout_model_only", run_volume.run_model_variant)}
    name, fn = targets[mode]
    out = RESULTS / f"{name}.jsonl"
    done = {json.loads(l)["variant"] for l in out.read_text().splitlines()} if out.exists() and not only else set()
    jobs = [v for v in names if v not in done]
    if mode == "no_model":
        for v in jobs:
            run_volume.guarded(lambda s, vid, e, o: fn(vid, e, o), SET_DIR, v, expected[v], out)
        return
    with ThreadPoolExecutor(run_volume.WORKERS) as pool:
        list(pool.map(lambda v: run_volume.guarded(fn, SET_DIR, v, expected[v], out), jobs))


if __name__ == "__main__":
    main(sys.argv[1], set(sys.argv[2:]))
