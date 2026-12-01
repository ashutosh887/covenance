import pathlib
import re
import tomllib

from licenses_detect import (detect_all, detect_header, licence_ids, map_classifier, map_declared,
                             map_expression, map_free_text)

DEV_GROUPS = {"dev", "develop", "development", "test", "tests", "testing", "doc", "docs",
              "lint", "linting", "ci", "typing", "style", "coverage", "bench", "benchmark"}
LICENCE_FILE = re.compile(r"^(licen[sc]e|copying|copyright|unlicense)([-_.].*)?$", re.I)
NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
COPYLEFT_WORDS = re.compile(r"gpl|general public|copyleft", re.I)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".tox", ".venv"}


def normalise(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def metadata_fields(text):
    header = text.split("\n\n", 1)[0]
    fields = {}
    for line in header.splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields.setdefault(key.strip(), []).append(value.strip())
    return fields


def declared_licence(fields, file_ids=()):
    expression = next(iter(fields.get("License-Expression", [])), "")
    if expression:
        mapped = map_expression(expression)
        if mapped:
            return mapped, "metadata", expression
    free_text = next(iter(fields.get("License", [])), "")
    mapped = map_declared(free_text) or map_free_text(free_text, file_ids)
    if mapped:
        return mapped, "metadata", free_text
    classified = sorted({m for c in fields.get("Classifier", []) if c.startswith("License ::")
                         for m in [map_classifier(c.rsplit("::", 1)[-1])] if m})
    if classified:
        if COPYLEFT_WORDS.search(free_text) and not any(COPYLEFT_WORDS.search(c) for c in classified):
            return None, None, free_text
        return " AND ".join(classified), "classifier", ""
    return None, None, expression or free_text


def listed_licence_files(directory, names):
    return [path for name in names for sub in ("", "licenses", "license_files")
            for path in [directory / sub / name] if path.is_file()]


def licence_files(directory, listed=()):
    found = []
    if not directory.is_dir():
        return found
    found += listed_licence_files(directory, listed)
    for child in sorted(directory.iterdir()):
        if child.is_file() and LICENCE_FILE.match(child.name) and child not in found:
            found.append(child)
        elif child.is_dir() and child.name in ("licenses", "license_files", "LICENSES"):
            found += [p for p in sorted(child.rglob("*")) if p.is_file() and p not in found]
    return found


def read_text(path):
    return path.read_text(errors="replace")


def detected_from_files(directory, listed=()):
    ids = set()
    for path in licence_files(directory, listed):
        ids |= detect_all(read_text(path))
    return ids


def resolve_licence(declared, declared_source, raw_declared, from_files):
    from_text = " AND ".join(sorted(from_files)) if from_files else None
    if declared and from_text and licence_ids(declared).isdisjoint(licence_ids(from_text)):
        return "CONFLICT", f"metadata {declared} vs licence file {from_text}"
    found = declared or from_text
    if found:
        return found, declared_source if declared else "licence-file"
    if raw_declared:
        return "NONE", f"declared but unresolved: {raw_declared[:80]}"
    return "NONE", "no licence evidence"


def vendor_licence(package_dir):
    meta = package_dir / "METADATA"
    fields = metadata_fields(read_text(meta)) if meta.exists() else {}
    declared, declared_source, raw = declared_licence(fields)
    return resolve_licence(declared, declared_source, raw, detected_from_files(package_dir))


def import_names(info_dir, container):
    top_level = info_dir / "top_level.txt"
    if top_level.exists():
        names = [n.strip() for n in read_text(top_level).splitlines() if n.strip()]
        return [n for n in names if n.isidentifier()]
    record = info_dir / "RECORD"
    names = set()
    if record.exists():
        for line in read_text(record).splitlines():
            first = line.split(",", 1)[0].replace("\\", "/")
            parts = first.split("/")
            if parts[0].startswith("..") or parts[0].endswith((".dist-info", ".egg-info", ".data")):
                continue
            head = parts[0][:-3] if len(parts) == 1 and parts[0].endswith(".py") else parts[0]
            if head.isidentifier() and head != "__pycache__":
                names.add(head)
    return sorted(names)


def is_project_own_info(info_dir):
    parent = info_dir.parent
    return any((parent / marker).exists() for marker in ("setup.py", "pyproject.toml", "setup.cfg"))


HEADER_FILE_LIMIT = 400


def detected_from_headers(container, imports):
    counts = {}
    for name in imports:
        package = container / name
        sources = sorted(package.rglob("*.py"))[:HEADER_FILE_LIMIT] if package.is_dir() else [container / f"{name}.py"]
        for path in sources:
            if path.is_file():
                found = detect_header(read_text(path))
                if found:
                    counts[found] = counts.get(found, 0) + 1
    return set(counts)


def distribution_records(repo):
    records = []
    for info_dir in sorted(p for pattern in ("*.dist-info", "*.egg-info") for p in repo.rglob(pattern)
                           if p.is_dir() and not any(part in SKIP_DIRS for part in p.relative_to(repo).parts)):
        meta = info_dir / ("METADATA" if info_dir.name.endswith(".dist-info") else "PKG-INFO")
        if not meta.exists() or info_dir.parent == repo or is_project_own_info(info_dir):
            continue
        fields = metadata_fields(read_text(meta))
        file_ids = detected_from_files(info_dir, fields.get("License-File", []))
        declared, declared_source, raw = declared_licence(fields, file_ids)
        imports = import_names(info_dir, info_dir.parent)
        if not declared and not file_ids:
            file_ids = detected_from_headers(info_dir.parent, imports)
        spdx, source = resolve_licence(declared, declared_source, raw, file_ids)
        dist_name = (fields.get("Name") or [info_dir.name.split("-")[0]])[0]
        records.append({"info_dir": info_dir, "container": info_dir.parent, "dist": normalise(dist_name),
                        "spdx_id": spdx, "licence_source": source,
                        "imports": imports})
    return records


def requirement_name(spec):
    match = NAME.match(spec)
    return match.group(1) if match else None


def parse_requirements(path, dev):
    declared = []
    for line in read_text(path).splitlines():
        line = line.split(" #", 1)[0].strip()
        if not line or line.startswith(("#", "-", ".", "/", "git+", "http")):
            continue
        name = requirement_name(line)
        if name:
            declared.append((name, dev))
    return declared


def is_dev_group(name):
    return normalise(name) in DEV_GROUPS


def poetry_dependencies(table):
    return [k for k in table if k.lower() != "python"]


def parse_pyproject(path):
    data = tomllib.loads(read_text(path))
    declared = []
    project = data.get("project", {})
    for spec in project.get("dependencies", []):
        declared.append((requirement_name(spec), False))
    for extra, specs in project.get("optional-dependencies", {}).items():
        declared += [(requirement_name(s), is_dev_group(extra)) for s in specs]
    for specs in data.get("dependency-groups", {}).values():
        declared += [(requirement_name(s), True) for s in specs if isinstance(s, str)]
    poetry = data.get("tool", {}).get("poetry", {})
    declared += [(n, False) for n in poetry_dependencies(poetry.get("dependencies", {}))]
    declared += [(n, True) for n in poetry_dependencies(poetry.get("dev-dependencies", {}))]
    for group, body in poetry.get("group", {}).items():
        declared += [(n, is_dev_group(group)) for n in poetry_dependencies(body.get("dependencies", {}))]
    return [(n, dev) for n, dev in declared if n]


def declared_dependencies(repo):
    found = []
    for path in sorted(repo.rglob("requirements*.txt")):
        relative = path.relative_to(repo)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        dev = bool(re.search(r"dev|test|doc|lint", path.stem, re.I)) or relative.parts[0] in ("tests", "docs")
        found += [(relative.as_posix(), "requirements", n, d) for n, d in parse_requirements(path, dev)]
    for path in sorted(repo.rglob("pyproject.toml")):
        relative = path.relative_to(repo)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        try:
            parsed = parse_pyproject(path)
        except tomllib.TOMLDecodeError:
            continue
        found += [(relative.as_posix(), "pyproject", n, d) for n, d in parsed]
    return found
