import ast
import hashlib
import json
import os
import pathlib
import re
import sys
import warnings

from js_walk import js_scan
from packages import (SKIP_DIRS, declared_dependencies, distribution_records, normalise,
                      vendor_licence)

STDLIB = set(sys.stdlib_module_names)
DEV_DIRS = {"tests", "test", "testing", "docs", "examples"}
IMPORT_LINE = re.compile(r"^[ \t]*import[ \t]+([\w.]+(?:[ \t]+as[ \t]+\w+)?(?:[ \t]*,[ \t]*[\w.]+(?:[ \t]+as[ \t]+\w+)?)*)", re.M)
FROM_LINE = re.compile(r"^[ \t]*from[ \t]+([\w.]+)[ \t]+import\b", re.M)


def is_dev_path(relative):
    parts = pathlib.PurePosixPath(relative).parts
    name = parts[-1]
    return (any(p in DEV_DIRS for p in parts[:-1])
            or name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py")


def imports_by_regex(text):
    names = set()
    for group in IMPORT_LINE.findall(text):
        for item in group.split(","):
            names.add(item.strip().split()[0].split(".")[0])
    names.update(m.split(".")[0] for m in FROM_LINE.findall(text))
    return sorted(names)


def imports_of(path):
    text = path.read_text(errors="replace")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return imports_by_regex(text), True
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module.split(".")[0])
    return sorted(set(names)), False


def python_files(repo):
    found = []
    for directory, subdirs, files in os.walk(repo):
        subdirs[:] = [d for d in subdirs if d not in SKIP_DIRS]
        found += [pathlib.Path(directory) / f for f in files if f.endswith(".py")]
    return sorted(found)


def make_edge(file, dependency, spdx, source, linkage, origin):
    edge = {"edge_id": hashlib.sha256(f"{file}->{dependency}".encode()).hexdigest()[:12],
            "file": file, "dependency": dependency, "spdx_id": spdx, "licence_source": source}
    if linkage == "dev":
        edge["linkage"] = "dev"
    if origin != "vendor":
        edge["source"] = origin
    return edge


def build_package_table(repo):
    table = {}
    vendor = repo / "vendor"
    if vendor.exists():
        for p in sorted(vendor.iterdir()):
            if p.is_dir() and not p.name.endswith((".dist-info", ".egg-info")):
                spdx, source = vendor_licence(p)
                table.setdefault(p.name, []).append({"root": f"vendor/{p.name}", "container": "vendor",
                                                     "spdx_id": spdx, "licence_source": source,
                                                     "origin": "vendor"})
    dists = {}
    for record in distribution_records(repo):
        container = record["container"].relative_to(repo).as_posix()
        dists.setdefault(record["dist"], record)
        for name in record["imports"]:
            candidate = record["container"] / name
            if candidate.is_dir():
                root = candidate.relative_to(repo).as_posix()
            elif candidate.with_suffix(".py").is_file():
                root = candidate.with_suffix(".py").relative_to(repo).as_posix()
            else:
                continue
            entry = {"root": root, "container": container, "spdx_id": record["spdx_id"],
                     "licence_source": record["licence_source"], "origin": "dist-info"}
            existing = [c for c in table.get(name, []) if c["root"] == root]
            if existing and existing[0]["spdx_id"] == "NONE" and entry["spdx_id"] != "NONE":
                existing[0].update(entry)
            elif not existing:
                table.setdefault(name, []).append(entry)
    return table, dists


def owner_of(relative, roots):
    best = None
    for root, key in roots.items():
        if (relative == root or relative.startswith(root + "/")) and (best is None or len(root) > len(best[0])):
            best = (root, key)
    return best


def pick_candidate(candidates, relative):
    for c in candidates:
        if relative.startswith(c["container"] + "/"):
            return c
    return candidates[0]


def declaration_edges(repo, table, dists):
    local = {}
    for name, candidates in table.items():
        for c in candidates:
            local.setdefault(normalise(name), c)
    for dist, record in dists.items():
        local.setdefault(dist, record)
    edges = {}
    for file, origin, name, dev in declared_dependencies(repo):
        dependency = normalise(name)
        found = local.get(dependency)
        spdx, source = (found["spdx_id"], found["licence_source"]) if found else (
            "NONE", "declared dependency, no local licence evidence")
        edge = make_edge(file, dependency, spdx, source, "dev" if dev else "shipped", origin)
        edges.setdefault(edge["edge_id"], edge)
    return list(edges.values())


def scan(repo):
    repo = pathlib.Path(repo).resolve()
    table, dists = build_package_table(repo)
    roots = {c["root"]: name for name, cs in table.items() for c in cs}
    files = python_files(repo)
    edges, regex_fallbacks = [], 0
    for path in files:
        rel = path.relative_to(repo).as_posix()
        owner = owner_of(rel, roots)
        owner_name = owner[1] if owner else None
        names, fell_back = imports_of(path)
        regex_fallbacks += fell_back
        linkage = "dev" if is_dev_path(rel) else "shipped"
        for name in names:
            if name in STDLIB or name == owner_name or name not in table:
                continue
            target = pick_candidate(table[name], rel)
            edges.append(make_edge(rel, name, target["spdx_id"], target["licence_source"], linkage, target["origin"]))
    edges += declaration_edges(repo, table, dists)
    js = js_scan(repo)
    edges += js["edges"]
    roots.update(js["package_roots"])
    unique = list({e["edge_id"]: e for e in edges}.values())
    return {"edges": unique, "files_scanned": len(files) + js["files_scanned"], "regex_fallbacks": regex_fallbacks,
            "package_roots": roots, "unresolved_dynamic": js["unresolved_dynamic"]}


def walk(repo):
    return scan(repo)["edges"]


if __name__ == "__main__":
    print(json.dumps(walk(sys.argv[1]), indent=2))
