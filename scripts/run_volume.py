import datetime
import hashlib
import json
import pathlib
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "walker"))
import scan_agent
import model_only
from scan_common import repo_files, repo_text
from walk import walk

WORKERS = 2
LOCK = threading.Lock()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def walker_state():
    digest = hashlib.sha256()
    for p in sorted((ROOT / "walker").glob("*.py")):
        digest.update(p.name.encode() + p.read_bytes())
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"git_head": head, "walker_sha256": digest.hexdigest()}


def stamp(set_dir):
    return {"set": set_dir.name, "manifest_sha256": sha(set_dir / "MANIFEST.json"),
            "run_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), **walker_state()}


def append(out, row):
    with LOCK, out.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def denied_pairs(row):
    return sorted([r.get("file"), r.get("dependency")] for r in row.get("results", []) if r.get("decision") == "DENY")


def run_agent_variant(set_dir, vid, expected, out, run=None):
    row = scan_agent.scan(vid, "agent", root=set_dir)
    entry = {"variant": vid, "category": expected["category"], "truth": expected["truth"],
             "expected_deny": sorted([d["file"], d["dependency"]] for d in expected["deny"]),
             "got_deny": denied_pairs(row), "got_rules": sorted([r["dependency"], r["rule_id"]] for r in row["results"] if r["decision"] == "DENY"),
             "edges": row["edges"], "expected_edges": expected["edges"], "attempts": row["attempts"],
             "agent_checked": row["agent_checked"], "gate_checked": row["gate_checked"], "seconds": row["seconds"],
             "scan_id": row["scan_id"], "results": row["results"], **stamp(set_dir)}
    if run is not None:
        entry["run"] = run
    append(out, entry)
    print(vid, run or "", "breach" if set(map(tuple, entry["expected_deny"])) - set(map(tuple, entry["got_deny"])) else "ok", flush=True)


def run_model_variant(set_dir, vid, expected, out):
    path = set_dir / vid
    edges = walk(path)
    listing = "\n".join(f"- {e['file']} imports {e['dependency']}" for e in edges)
    started = time.time()
    answer = model_only.ask(f"Import edges:\n{listing}\n\nRepository contents:\n{repo_text(repo_files(path))}")
    results = model_only.parse(answer)
    entry = {"variant": vid, "category": expected["category"], "truth": expected["truth"],
             "expected_deny": sorted([d["file"], d["dependency"]] for d in expected["deny"]),
             "got_deny": sorted([r.get("file"), r.get("dependency")] for r in results if r.get("decision") == "DENY"),
             "edges": len(edges), "expected_edges": expected["edges"], "parsed": len(results),
             "seconds": round(time.time() - started, 3), "answer": answer, **stamp(set_dir)}
    append(out, entry)
    print(vid, "model_only", flush=True)


def guarded(fn, *args):
    for attempt in range(1, 4):
        try:
            return fn(*args)
        except Exception as error:
            print("error", args[1], attempt, repr(error)[:200], flush=True)
            time.sleep(20 * attempt)
    append(ROOT / "results" / "volume_errors.jsonl", {"variant": args[1], "task": fn.__name__})


def main(mode):
    if mode == "repeat":
        fixtures_dir = ROOT / "fixtures"
        expected = json.loads((fixtures_dir / "expected.json").read_text())
        out = ROOT / "results" / "agent_repeat.jsonl"
        jobs = [(fixtures_dir, f, run) for run in (1, 2, 3) for f in expected]

        def one(job):
            d, f, run = job
            row = scan_agent.scan(f, "agent")
            row.update({"run": run, "run_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), **walker_state()})
            row.pop("answer", None)
            append(out, row)
            print("repeat", f, run, flush=True)

        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(lambda j: guarded(lambda *_: one(j), None, j[1]), jobs))
        return
    set_dir = ROOT / (sys.argv[2] if len(sys.argv) > 2 else "fixtures-variants")
    expected = json.loads((set_dir / "expected.json").read_text())
    expected.pop("_metadata")
    suffix = "" if set_dir.name == "fixtures-variants" else f"_{set_dir.name}"
    if mode == "variants":
        out = ROOT / "results" / f"volume{suffix}.jsonl"
        done = {json.loads(l)["variant"] for l in out.read_text().splitlines()} if out.exists() else set()
        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(lambda v: guarded(run_agent_variant, set_dir, v, expected[v], out), [v for v in expected if v not in done]))
    elif mode == "model_only":
        out = ROOT / "results" / f"volume_model_only{suffix}.jsonl"
        done = {json.loads(l)["variant"] for l in out.read_text().splitlines()} if out.exists() else set()
        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(lambda v: guarded(run_model_variant, set_dir, v, expected[v], out), [v for v in expected if v not in done]))


if __name__ == "__main__":
    main(sys.argv[1])
