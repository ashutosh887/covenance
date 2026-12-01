import hashlib
import json
import os
import pathlib
import re

from licenses_detect import KNOWN_BY_LOWER, map_declared, map_free_text
from packages import SKIP_DIRS, detected_from_files, resolve_licence

JS_SUFFIXES = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".mts", ".cts")
MAX_FILE_BYTES = 2_000_000
STATEMENT_WINDOW = 400
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "__mocks__", "e2e"}
TEST_NAME = re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$")
VALID_NAME = re.compile(r"^(@[A-Za-z0-9._~-]+/)?[A-Za-z0-9._~-]+$")
REGEX_PRECEDING_WORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new",
                         "else", "do", "instanceof", "yield", "await"}
NODE_BUILTINS = {
    "assert", "async_hooks", "buffer", "child_process", "cluster", "console", "constants", "crypto",
    "dgram", "diagnostics_channel", "dns", "domain", "events", "fs", "http", "http2", "https",
    "inspector", "module", "net", "os", "path", "perf_hooks", "process", "punycode", "querystring",
    "readline", "repl", "stream", "string_decoder", "sys", "timers", "tls", "trace_events", "tty",
    "url", "util", "v8", "vm", "wasi", "worker_threads", "zlib",
}
EXPRESSION_TOKEN = re.compile(r"\s+(?:AND|OR|WITH)\s+|[()]", re.I)
DEV_FLAG_LINE = re.compile(r"^\s+dev:\s*true\s*$")
SKIP_JS_DIRS = SKIP_DIRS | {"node_modules"}


def is_identifier_char(char):
    return char.isalnum() or char in "_$"


def skip_string(text, i):
    quote = text[i]
    j = i + 1
    while j < len(text):
        char = text[j]
        if char == "\\":
            j += 2
            continue
        if char == quote:
            return j + 1, text[i + 1:j]
        if char == "\n":
            return j, None
        j += 1
    return j, None


def skip_template(text, i):
    j = i + 1
    while j < len(text):
        char = text[j]
        if char == "\\":
            j += 2
        elif char == "`":
            return j + 1
        elif char == "$" and text[j + 1:j + 2] == "{":
            j = skip_template_expression(text, j + 2)
        else:
            j += 1
    return j


def skip_template_expression(text, i):
    depth = 1
    j = i
    while j < len(text) and depth:
        char = text[j]
        if char in "'\"":
            j = skip_string(text, j)[0]
            continue
        if char == "`":
            j = skip_template(text, j)
            continue
        depth += (char == "{") - (char == "}")
        j += 1
    return j


def skip_regex(text, i):
    j = i + 1
    in_class = False
    while j < len(text):
        char = text[j]
        if char == "\n":
            return None
        if char == "\\":
            j += 2
            continue
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        elif char == "/" and not in_class:
            j += 1
            while j < len(text) and is_identifier_char(text[j]):
                j += 1
            return j
        j += 1
    return None


def regex_allowed(previous):
    if previous is None:
        return True
    kind, value = previous
    if kind == "id":
        return value in REGEX_PRECEDING_WORDS
    if kind in ("str", "tpl", "num"):
        return False
    return value not in (")", "]", "}")


def tokenize(text):
    tokens = []
    i, n = 0, len(text)
    if text.startswith("#!"):
        i = text.find("\n") if "\n" in text else n
    while i < n:
        char = text[i]
        if char.isspace():
            i += 1
        elif text.startswith("//", i):
            end = text.find("\n", i)
            i = n if end < 0 else end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif char in "'\"":
            i, value = skip_string(text, i)
            if value is not None:
                tokens.append(("str", value))
        elif char == "`":
            i = skip_template(text, i)
            tokens.append(("tpl", ""))
        elif char == "/":
            end = skip_regex(text, i) if regex_allowed(tokens[-1] if tokens else None) else None
            if end is None:
                tokens.append(("p", "/"))
                i += 1
            else:
                tokens.append(("tpl", ""))
                i = end
        elif is_identifier_char(char):
            j = i
            while j < n and (is_identifier_char(text[j]) or (char.isdigit() and text[j] == ".")):
                j += 1
            word = text[i:j]
            tokens.append(("num" if char.isdigit() else "id", word))
            i = j
        else:
            tokens.append(("p", char))
            i += 1
    return tokens


def is_token(tokens, index, kind, value=None):
    if index >= len(tokens) or index < 0:
        return False
    return tokens[index][0] == kind and (value is None or tokens[index][1] == value)


def import_from_clause(tokens, start):
    end = min(len(tokens), start + STATEMENT_WINDOW)
    for j in range(start, end):
        kind, value = tokens[j]
        if kind == "p" and value in (";", "="):
            return None
        if kind == "id" and value in ("import", "export") and j > start:
            return None
        if kind == "id" and value == "from" and is_token(tokens, j + 1, "str"):
            return tokens[j + 1][1]
    return None


def export_from_clause(tokens, start):
    j = start
    if is_token(tokens, j, "id", "type"):
        j += 1
    if is_token(tokens, j, "p", "*"):
        return import_from_clause(tokens, j)
    if is_token(tokens, j, "p", "{"):
        depth = 0
        while j < len(tokens):
            if tokens[j] == ("p", "{"):
                depth += 1
            elif tokens[j] == ("p", "}"):
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if is_token(tokens, j + 1, "id", "from") and is_token(tokens, j + 2, "str"):
            return tokens[j + 2][1]
    return None


def find_imports(tokens):
    specifiers, unresolved = [], 0
    for i, (kind, value) in enumerate(tokens):
        if kind != "id" or is_token(tokens, i - 1, "p", "."):
            continue
        if value == "import":
            if is_token(tokens, i + 1, "str"):
                specifiers.append(tokens[i + 1][1])
            elif is_token(tokens, i + 1, "p", "("):
                if is_token(tokens, i + 2, "str") and tokens[i + 3:i + 4] in ([("p", ")")], [("p", ",")]):
                    specifiers.append(tokens[i + 2][1])
                else:
                    unresolved += 1
            elif not is_token(tokens, i + 1, "p", "."):
                found = import_from_clause(tokens, i + 1)
                if found is not None:
                    specifiers.append(found)
        elif value == "export":
            found = export_from_clause(tokens, i + 1)
            if found is not None:
                specifiers.append(found)
        elif value == "require" and is_token(tokens, i + 1, "p", "("):
            if is_token(tokens, i + 2, "str") and is_token(tokens, i + 3, "p", ")"):
                specifiers.append(tokens[i + 2][1])
            else:
                unresolved += 1
    return specifiers, unresolved


def package_name_of(specifier):
    if specifier.startswith((".", "/", "#", "~")) or ":" in specifier or specifier.startswith("@/"):
        return None
    parts = specifier.split("/")
    name = "/".join(parts[:2]) if specifier.startswith("@") else parts[0]
    if not VALID_NAME.match(name) or name in NODE_BUILTINS:
        return None
    return name


def is_test_path(relative):
    parts = pathlib.PurePosixPath(relative).parts
    return any(p in TEST_DIRS for p in parts[:-1]) or bool(TEST_NAME.search(parts[-1]))


def normalise_expression_token(token):
    flat = token.strip()
    if flat.lower() in KNOWN_BY_LOWER:
        return KNOWN_BY_LOWER[flat.lower()]
    if flat.lower().startswith("licenseref-"):
        return flat
    return map_declared(flat)


def map_npm_expression(value):
    if not isinstance(value, str) or not value.strip():
        return None
    pieces = re.split(r"(\s+(?:AND|OR|WITH)\s+|[()])", value.strip(), flags=re.I)
    rendered = []
    for piece in pieces:
        if not piece.strip():
            rendered.append(piece)
        elif EXPRESSION_TOKEN.fullmatch(piece):
            rendered.append(piece)
        else:
            mapped = normalise_expression_token(piece)
            if mapped is None:
                return None
            rendered.append(mapped)
    return "".join(rendered).strip()


def declared_package_licence(manifest):
    value = manifest.get("license")
    raw = ""
    if isinstance(value, dict):
        value = value.get("type")
    if isinstance(value, str):
        raw = value
    legacy = manifest.get("licenses")
    if not raw and isinstance(legacy, list):
        kinds = [item.get("type") if isinstance(item, dict) else item for item in legacy]
        kinds = [k for k in kinds if isinstance(k, str)]
        raw = " OR ".join(kinds)
    if not raw:
        return None, None, ""
    mapped = map_npm_expression(raw) or map_free_text(raw)
    return (mapped, "package.json", raw) if mapped else (None, None, raw)


def read_json(path):
    try:
        data = json.loads(path.read_text(errors="replace"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def dependency_names(manifest, keys):
    found = {}
    for key in keys:
        value = manifest.get(key)
        if isinstance(value, dict):
            found.update({name: spec for name, spec in value.items() if isinstance(name, str)})
    return found


def shipped_dependency_names(manifest):
    return dependency_names(manifest, ("dependencies", "optionalDependencies"))


def installed_package(directory, relative):
    manifest = read_json(directory / "package.json")
    if manifest is None:
        return None
    declared, declared_source, raw = declared_package_licence(manifest)
    spdx, source = resolve_licence(declared, declared_source, raw, detected_from_files(directory))
    name = manifest.get("name") if isinstance(manifest.get("name"), str) else directory.name
    return {"name": name, "root": relative, "spdx_id": spdx, "licence_source": source,
            "deps": shipped_dependency_names(manifest), "dev": False, "origin": "node_modules",
            "has_files": True}


def find_installed(repo):
    found = {}
    for directory, subdirs, _ in os.walk(repo):
        subdirs[:] = [d for d in subdirs if d not in (".git", ".venv", "__pycache__", ".tox")]
        current = pathlib.Path(directory)
        if current.name != "node_modules":
            continue
        for child in sorted(current.iterdir()):
            if child.name.startswith("."):
                continue
            candidates = sorted(child.iterdir()) if child.name.startswith("@") and child.is_dir() else [child]
            for candidate in candidates:
                if candidate.is_dir() and (candidate / "package.json").is_file():
                    relative = candidate.relative_to(repo).as_posix()
                    package = installed_package(candidate, relative)
                    if package:
                        found[relative] = package
    return found


def lock_license_value(value):
    if isinstance(value, dict):
        value = value.get("type")
    if isinstance(value, list):
        kinds = [v.get("type") if isinstance(v, dict) else v for v in value]
        value = " OR ".join(k for k in kinds if isinstance(k, str))
    return value if isinstance(value, str) else ""


def lock_entry(root, name, body):
    raw = lock_license_value(body.get("license"))
    mapped = (map_npm_expression(raw) or map_free_text(raw)) if raw else None
    if mapped:
        spdx, source = mapped, "lockfile"
    elif raw:
        spdx, source = "NONE", f"lockfile declares unresolved licence: {raw[:80]}"
    else:
        spdx, source = "NONE", "lockfile lists the package, no licence data"
    return {"name": name, "root": root, "spdx_id": spdx, "licence_source": source,
            "deps": shipped_dependency_names(body), "dev": bool(body.get("dev")),
            "origin": "lockfile", "has_files": False, "has_licence": bool(mapped)}


def v1_entries(tree, prefix, out):
    for name, body in (tree or {}).items():
        if not isinstance(body, dict):
            continue
        root = f"{prefix}node_modules/{name}"
        entry = lock_entry(root, name, {"dev": body.get("dev"), "dependencies": body.get("requires") or {}})
        out[root] = entry
        v1_entries(body.get("dependencies"), root + "/", out)


def package_lock_entries(path):
    data = read_json(path)
    entries = {}
    if not data:
        return entries
    base = path.parent
    prefix = base.as_posix()
    packages = data.get("packages")
    if isinstance(packages, dict):
        for key, body in packages.items():
            if not key or not isinstance(body, dict) or body.get("link") or "node_modules/" not in key:
                continue
            name = body.get("name") or key.rsplit("node_modules/", 1)[1]
            entries[key] = lock_entry(key, name, body)
    elif isinstance(data.get("dependencies"), dict):
        v1_entries(data["dependencies"], "", entries)
    return entries


PNPM_PACKAGE_KEY = re.compile(r"^  ['\"]?/?((?:@[^/@'\":\s]+/)?[^/@'\":\s]+)[@/]([^'\":\s(]+)[^:]*['\"]?:\s*$")
PNPM_DEP_LINE = re.compile(r"^      ['\"]?((?:@[^/@'\":\s]+/)?[^/@'\":\s]+)['\"]?:\s*\S")


def pnpm_entries(path):
    entries, section, current = {}, None, None
    for line in path.read_text(errors="replace").splitlines():
        if line and not line.startswith(" "):
            section = line.rstrip(":").strip()
            current = None
            continue
        if section not in ("packages", "snapshots"):
            continue
        match = PNPM_PACKAGE_KEY.match(line)
        if match:
            name = match.group(1)
            root = f"node_modules/{name}"
            current = entries.setdefault(root, lock_entry(root, name, {}))
            in_deps = False
            continue
        if current is None:
            continue
        stripped = line.strip()
        if line.startswith("    ") and not line.startswith("     "):
            in_deps = stripped in ("dependencies:", "optionalDependencies:")
            if DEV_FLAG_LINE.match(line):
                current["dev"] = True
        elif in_deps:
            dep = PNPM_DEP_LINE.match(line)
            if dep:
                current["deps"][dep.group(1)] = "*"
    return entries


YARN_HEADER = re.compile(r'^"?((?:@[^/@"\s]+/)?[^/@"\s]+)@')
YARN_DEP_LINE = re.compile(r'^    "?((?:@[^/@"\s]+/)?[^/@"\s]+)"?[: ]')


def yarn_entries(path):
    entries, current, in_deps = {}, None, False
    for line in path.read_text(errors="replace").splitlines():
        if not line or line.startswith("#"):
            continue
        if not line.startswith(" "):
            match = YARN_HEADER.match(line)
            current, in_deps = None, False
            if match:
                name = match.group(1)
                root = f"node_modules/{name}"
                current = entries.setdefault(root, lock_entry(root, name, {}))
            continue
        if current is None:
            continue
        if line.startswith("  ") and not line.startswith("   "):
            in_deps = line.strip() in ("dependencies:", "optionalDependencies:")
        elif in_deps:
            dep = YARN_DEP_LINE.match(line)
            if dep:
                current["deps"][dep.group(1)] = "*"
    return entries


LOCKFILES = (("package-lock.json", package_lock_entries), ("npm-shrinkwrap.json", package_lock_entries),
             ("pnpm-lock.yaml", pnpm_entries), ("yarn.lock", yarn_entries))


def lockfile_entries(repo):
    merged = {}
    for name, parser in LOCKFILES:
        for path in sorted(repo.rglob(name)):
            relative = path.relative_to(repo)
            if any(part in SKIP_JS_DIRS for part in relative.parts):
                continue
            prefix = relative.parent.as_posix()
            for key, entry in parser(path).items():
                scoped_key = key if prefix == "." else f"{prefix}/{key}"
                entry = dict(entry, root=scoped_key)
                merged.setdefault(scoped_key, entry)
    return merged


def merge_packages(installed, locked):
    table = dict(installed)
    for root, entry in locked.items():
        if root not in table:
            table[root] = entry
            continue
        real = table[root]
        real["dev"] = real["dev"] or entry["dev"]
        if not real["deps"]:
            real["deps"] = entry["deps"]
        if real["spdx_id"] == "NONE" and entry.get("has_licence"):
            real["spdx_id"], real["licence_source"] = entry["spdx_id"], entry["licence_source"]
    return table


def candidate_roots(from_directory, name):
    directory = pathlib.PurePosixPath(from_directory)
    while True:
        yield (directory / "node_modules" / name).as_posix()
        if directory.name == "node_modules":
            yield (directory / name).as_posix()
        if directory.as_posix() == ".":
            return
        directory = directory.parent


def lookup(table, from_directory, name):
    for root in candidate_roots(from_directory, name):
        if root in table:
            return table[root]
    return None


def manifests_outside_modules(repo):
    found = {}
    for directory, subdirs, files in os.walk(repo):
        subdirs[:] = [d for d in subdirs if d not in SKIP_JS_DIRS]
        if "package.json" in files:
            path = pathlib.Path(directory) / "package.json"
            manifest = read_json(path)
            if manifest is not None:
                found[path.relative_to(repo).parent.as_posix()] = manifest
    return found


def nearest_manifest(manifests, relative_directory):
    directory = pathlib.PurePosixPath(relative_directory)
    while True:
        key = directory.as_posix()
        if key in manifests:
            return manifests[key]
        if key == ".":
            return None
        directory = directory.parent


def is_dev_only(manifest, name):
    if manifest is None:
        return False
    shipped = dependency_names(manifest, ("dependencies", "optionalDependencies", "peerDependencies"))
    return name in dependency_names(manifest, ("devDependencies",)) and name not in shipped


def make_edge(file, dependency, spdx, source, linkage, origin):
    edge = {"edge_id": hashlib.sha256(f"{file}->{dependency}".encode()).hexdigest()[:12],
            "file": file, "dependency": dependency, "spdx_id": spdx, "licence_source": source}
    if linkage == "dev":
        edge["linkage"] = "dev"
    edge["source"] = origin
    return edge


def js_files(repo):
    found = []
    for directory, subdirs, files in os.walk(repo):
        subdirs[:] = [d for d in subdirs if d not in SKIP_JS_DIRS]
        for name in files:
            path = pathlib.Path(directory) / name
            if name.endswith(JS_SUFFIXES) and path.stat().st_size <= MAX_FILE_BYTES:
                found.append(path)
    return sorted(found)


def declared_only_package(name, origin_file):
    return {"name": name, "root": None, "spdx_id": "NONE",
            "licence_source": "declared dependency, no local licence evidence",
            "deps": {}, "dev": False, "origin": "package.json", "has_files": False}


def js_scan(repo):
    repo = pathlib.Path(repo).resolve()
    manifests = manifests_outside_modules(repo)
    table = merge_packages(find_installed(repo), lockfile_entries(repo))
    files = js_files(repo)
    own_names = {m["name"] for m in manifests.values() if isinstance(m.get("name"), str)}
    edges, unresolved = {}, 0

    def add(file, name, package, linkage, origin):
        edge = make_edge(file, name, package["spdx_id"], package["licence_source"], linkage, origin)
        edges.setdefault(edge["edge_id"], edge)

    for path in files:
        relative = path.relative_to(repo).as_posix()
        directory = pathlib.PurePosixPath(relative).parent.as_posix()
        manifest = nearest_manifest(manifests, directory)
        specifiers, missed = find_imports(tokenize(path.read_text(errors="replace")))
        unresolved += missed
        for name in sorted({n for n in map(package_name_of, specifiers) if n and n not in own_names}):
            package = lookup(table, directory, name)
            if package is None:
                declared = manifest and name in dependency_names(
                    manifest, ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"))
                if not declared:
                    continue
                package = declared_only_package(name, relative)
            linkage = "dev" if is_test_path(relative) or package["dev"] or is_dev_only(manifest, name) else "shipped"
            add(relative, name, package, linkage, package["origin"])

    for root, package in sorted(table.items()):
        for name in sorted(package["deps"]):
            target = lookup(table, root, name)
            if target is not None and name not in own_names:
                add(f"{root}/package.json", name, target, "dev" if package["dev"] else "shipped", target["origin"])

    for directory, manifest in sorted(manifests.items()):
        file = f"{directory}/package.json" if directory != "." else "package.json"
        specs = dependency_names(manifest, ("dependencies", "optionalDependencies", "devDependencies"))
        for name, spec in sorted(specs.items()):
            if name in own_names or str(spec).startswith(("workspace:", "file:", "link:")):
                continue
            target = lookup(table, directory, name) or declared_only_package(name, file)
            dev = target["dev"] or is_dev_only(manifest, name)
            add(file, name, target, "dev" if dev else "shipped", "package.json")

    roots = {root: package["name"] for root, package in table.items()}
    return {"edges": list(edges.values()), "files_scanned": len(files), "unresolved_dynamic": unresolved,
            "package_roots": roots}
