import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "walker"))
from chains import chains_to
from js_walk import find_imports, map_npm_expression, package_name_of, tokenize
from walk import scan

failures = []


def check(name, got, want):
    if got != want:
        failures.append(f"{name}: got {got!r}, want {want!r}")


def imports(source):
    return find_imports(tokenize(source))


check("static import", imports("import a, { b as c } from 'x';"), (["x"], 0))
check("side-effect import", imports("import 'polyfill';"), (["polyfill"], 0))
check("import type", imports("import type { T } from \"types-pkg\";"), (["types-pkg"], 0))
check("export star", imports("export * from 'a';\nexport * as ns from 'b';"), (["a", "b"], 0))
check("export names", imports("export { x, y as z } from 'c';\nexport type { T } from 'd';"), (["c", "d"], 0))
check("export local is no import", imports("export const a = 1;\nexport { a };"), ([], 0))
check("require", imports("const x = require('r'); obj.require('no');"), (["r"], 0))
check("dynamic literal and variable", imports("await import('lazy'); await import(name);"), (["lazy"], 1))
check("comment and string ignored", imports("// require('c1')\n/* import 'c2' */\nconst s = \"require('c3')\";\nconst t = `import 'c4' ${x}`;"), ([], 0))
check("template with nested template", imports("const t = `a ${`b ${1}`} c`; require('after');"), (["after"], 0))
check("regex does not open a string", imports("const r = /['\"]/g; require('after');"), (["after"], 0))
check("division is not a regex", imports("const q = a / b / c; require('after');"), (["after"], 0))
check("apostrophe in jsx text recovers", imports("const e = <p>don't</p>;\nimport x from 'y';"), (["y"], 0))
check("import equals require", imports("import fs = require('z');"), (["z"], 0))
for specifier, want in [("lodash/fp", "lodash"), ("@a/b/c/d", "@a/b"), ("./local", None), ("../up", None),
                        ("node:fs", None), ("fs", None), ("@/alias", None), ("#internal", None), ("@scope", None)]:
    check(f"package name {specifier}", package_name_of(specifier), want)
for declared, want in [("GPL-3.0", "GPL-3.0-only"), ("GPL-2.0+", "GPL-2.0-or-later"), ("AGPL-3.0", "AGPL-3.0-only"),
                       ("(MIT OR Apache-2.0)", "(MIT OR Apache-2.0)"), ("SEE LICENSE IN LICENSE", None), ("UNLICENSED", None)]:
    check(f"licence {declared}", map_npm_expression(declared), want)

expected = json.loads((HERE / "expected.json").read_text())
for case, want in expected.items():
    result = scan(HERE / case)
    got = sorted((e["file"], e["dependency"], e["spdx_id"], e["source"], e.get("linkage", "shipped")) for e in result["edges"])
    need = sorted((w["file"], w["dependency"], w["spdx_id"], w["source"], w.get("linkage", "shipped")) for w in want["edges"])
    check(f"{case} edges", got, need)
    check(f"{case} unresolved dynamic", result["unresolved_dynamic"], want.get("unresolved_dynamic", 0))
    for key, chains in want.get("chains", {}).items():
        file, dependency = key.split("->")
        denied = next(e for e in result["edges"] if e["file"] == file and e["dependency"] == dependency)
        check(f"{case} chain {key}", sorted(chains_to(result["edges"], denied, result["package_roots"])), sorted(chains))

print("failures:", len(failures))
for line in failures:
    print(line)
sys.exit(1 if failures else 0)
