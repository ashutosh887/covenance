import pathlib
import random

CYCLE = ["MIT", "Apache-2.0", "BSD-3-Clause", "GPL-3.0-only", "AGPL-3.0-only", "LGPL-3.0-only"]
DENIED = {"GPL-3.0-only", "AGPL-3.0-only", "LGPL-3.0-only", None}
UNLICENSED_EVERY = 9


def package_licence(index):
    if index % UNLICENSED_EVERY == UNLICENSED_EVERY - 1:
        return None
    return CYCLE[index % len(CYCLE)]


def make_repo(path, files=500, packages=40):
    rng = random.Random(7)
    root = pathlib.Path(path)
    names = [f"pkg_{i:03d}" for i in range(packages)]
    licences = {name: package_licence(i) for i, name in enumerate(names)}
    edges = set()
    for i, name in enumerate(names):
        package_dir = root / "vendor" / name
        package_dir.mkdir(parents=True, exist_ok=True)
        if licences[name]:
            (package_dir / "METADATA").write_text(f"Name: {name}\nLicense-Expression: {licences[name]}\n")
        inner = [n for n in names[:i] if rng.random() < 0.15][:2]
        lines = [f"import {n}" for n in inner] + ["VALUE = 1"]
        (package_dir / "__init__.py").write_text("\n".join(lines) + "\n")
        edges.update((f"vendor/{name}/__init__.py", n) for n in inner)
    app = root / "app"
    app.mkdir(parents=True, exist_ok=True)
    for i in range(files):
        chosen = rng.sample(names, rng.randint(1, min(4, packages)))
        lines = [f"import {n}" for n in chosen] + [f"ID = {i}"]
        rel = f"app/mod_{i:03d}.py"
        (root / rel).write_text("\n".join(lines) + "\n")
        edges.update((rel, n) for n in chosen)
    denied = sum(1 for _, dep in edges if licences[dep] in DENIED)
    return {"edges": len(edges), "denied": denied, "packages": packages}
