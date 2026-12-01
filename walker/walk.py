import ast
import hashlib
import json
import pathlib
import re
import sys

from licenses_detect import detect_text

STDLIB = set(sys.stdlib_module_names)


def read_metadata(package_dir):
    meta = package_dir / "METADATA"
    if not meta.exists():
        return None
    m = re.search(r"^License-Expression:\s*(\S+)", meta.read_text(), re.M)
    return m.group(1) if m else None


def read_licence_file(package_dir):
    path = package_dir / "LICENSE"
    return detect_text(path.read_text()) if path.exists() else None


def package_licence(package_dir):
    declared = read_metadata(package_dir)
    from_text = read_licence_file(package_dir)
    if declared and from_text and declared != from_text:
        return "CONFLICT", f"metadata {declared} vs licence file {from_text}"
    found = declared or from_text
    if found:
        return found, "metadata" if declared else "licence-file"
    return "NONE", "no licence evidence"


def imports_of(path):
    tree = ast.parse(path.read_text())
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module.split(".")[0])
    return sorted(set(names))


def walk(repo):
    repo = pathlib.Path(repo).resolve()
    vendor = repo / "vendor"
    packages = {p.name: p for p in vendor.iterdir() if p.is_dir()} if vendor.exists() else {}
    licences = {name: package_licence(p) for name, p in packages.items()}
    edges = []
    for path in sorted(repo.rglob("*.py")):
        rel = path.relative_to(repo).as_posix()
        owner = path.relative_to(vendor).parts[0] if vendor in path.parents else None
        for name in imports_of(path):
            if name in STDLIB or name == owner or name not in packages:
                continue
            spdx, source = licences[name]
            edge_id = hashlib.sha256(f"{rel}->{name}".encode()).hexdigest()[:12]
            edges.append({"edge_id": edge_id, "file": rel, "dependency": name,
                          "spdx_id": spdx, "licence_source": source})
    return edges


if __name__ == "__main__":
    print(json.dumps(walk(sys.argv[1]), indent=2))
