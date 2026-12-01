import collections
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
sys.path.insert(0, str(ROOT / "scripts"))
from chains import chains_to
from real_repo import invoke_policy
from walk import scan

RESULTS = ROOT / "results" / "js.jsonl"
SCANCODE = os.environ.get("SCANCODE", "scancode")
COPYLEFT = ("GPL", "AGPL", "LGPL", "SSPL", "EUPL", "OSL")
MAX_CHAINS_PER_EDGE = 5


def git_sha(checkout):
    return subprocess.run(["git", "-C", str(checkout), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()


def package_of(path):
    parts = pathlib.PurePosixPath(path).parts
    if "node_modules" not in parts:
        return path
    index = len(parts) - 1 - parts[::-1].index("node_modules")
    name = parts[index + 1]
    return f"{name}/{parts[index + 2]}" if name.startswith("@") else name


def scancode_result(checkout):
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "scan.json"
        started = time.time()
        subprocess.run([SCANCODE, "-l", "-n", "4", "--json-pp", str(out), str(checkout)], check=True, capture_output=True)
        seconds = round(time.time() - started, 3)
        files = [f for f in json.loads(out.read_text())["files"] if f["type"] == "file"]
    packages = {}
    for f in files:
        expression = f.get("detected_license_expression_spdx")
        if expression and any(c in expression for c in COPYLEFT):
            relative = f["path"].split("/", 1)[1] if "/" in f["path"] else f["path"]
            packages.setdefault(package_of(relative), set()).add(expression)
    return {"seconds": seconds, "files_scanned": len(files),
            "copyleft_packages": sorted(packages),
            "copyleft_expressions": {k: sorted(v) for k, v in sorted(packages.items())},
            "import_chains": 0}


def run(checkout, name, url, variant):
    checkout = pathlib.Path(checkout).resolve()
    started = time.time()
    result = scan(checkout)
    walk_seconds = round(time.time() - started, 3)
    edges = result["edges"]
    scan_id = f"real-js-{name}-{variant}-{int(time.time())}"
    policy, policy_seconds, attempts = invoke_policy(scan_id, edges)
    by_id = {e["edge_id"]: e for e in edges}
    decided = policy["results"]
    copyleft = []
    for r in decided:
        if "GPL" not in r["spdx_id"]:
            continue
        edge = by_id[r["edge_id"]]
        chains = chains_to(edges, edge, result["package_roots"])[:MAX_CHAINS_PER_EDGE]
        copyleft.append({"file": r["file"], "dependency": r["dependency"], "spdx_id": r["spdx_id"],
                         "decision": r["decision"], "rule_id": r["rule_id"],
                         "linkage": edge.get("linkage", "shipped"), "source": edge.get("source"), "chains": chains})
    return {"mode": "real_repo", "repo": name, "url": url, "variant": variant, "sha": git_sha(checkout),
            "scan_id": scan_id, "files_scanned": result["files_scanned"],
            "unresolved_dynamic": result["unresolved_dynamic"], "edges": len(edges),
            "edges_by_source": dict(collections.Counter(e.get("source") for e in edges)),
            "spdx_counts": dict(collections.Counter(e["spdx_id"] for e in edges)),
            "decisions": dict(collections.Counter(r["decision"] for r in decided)),
            "rules": dict(collections.Counter(r["rule_id"] for r in decided)),
            "walk_seconds": walk_seconds, "policy_seconds": policy_seconds, "lambda_attempts": attempts,
            "copyleft_edges": copyleft, "scancode": scancode_result(checkout)}


if __name__ == "__main__":
    row = run(*sys.argv[1:5])
    with RESULTS.open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps({k: v for k, v in row.items() if k != "copyleft_edges"}))
    for edge in row["copyleft_edges"]:
        print(edge["file"], edge["dependency"], edge["spdx_id"], edge["decision"], edge["rule_id"], edge["linkage"], edge["chains"][:2])
