import pathlib
import re

TEXT_DIR = pathlib.Path(__file__).parent / "spdx_texts"
WORD = re.compile(r"[a-z0-9]+")
SHINGLE = 3
FULL_TEXT_MIN_TOKENS = 60
JACCARD_ACCEPT = 0.8
CONTAINMENT_ACCEPT = 0.95
CONTAINMENT_MARGIN = 0.03

STUB_TITLES = [
    (r"gnu affero general public license.{0,40}version 3", "AGPL-3.0-only"),
    (r"gnu lesser general public license.{0,40}version 3", "LGPL-3.0-only"),
    (r"gnu lesser general public license.{0,40}version 2\.1", "LGPL-2.1-only"),
    (r"gnu general public license.{0,40}version 3", "GPL-3.0-only"),
    (r"gnu general public license.{0,40}version 2", "GPL-2.0-only"),
    (r"apache license.{0,40}version 2\.0", "Apache-2.0"),
    (r"mozilla public license.{0,40}(version )?2\.0", "MPL-2.0"),
    (r"^mit license|permission is hereby granted, free of charge", "MIT"),
    (r"^isc license", "ISC"),
    (r"this is free and unencumbered software released into the public domain", "Unlicense"),
]


def tokens(text):
    return WORD.findall(text.lower())


def shingles(words):
    return {tuple(words[i:i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}


def load_references():
    refs = {}
    for path in sorted(TEXT_DIR.glob("*.txt")):
        refs[path.stem] = shingles(tokens(path.read_text()))
    return refs


REFERENCES = load_references()


def score_against_references(text_shingles):
    scores = []
    for spdx, ref in REFERENCES.items():
        shared = len(text_shingles & ref)
        union = len(text_shingles | ref)
        scores.append((shared / union if union else 0.0, shared / len(ref) if ref else 0.0, spdx))
    return scores


def detect_stub(text):
    flat = " ".join(text.lower().split())
    for pattern, spdx in STUB_TITLES:
        if re.search(pattern, flat):
            return spdx
    return None


def detect_text(text):
    words = tokens(text)
    if len(words) < FULL_TEXT_MIN_TOKENS:
        return detect_stub(text)
    scores = score_against_references(shingles(words))
    best_jaccard = max(scores)
    if best_jaccard[0] >= JACCARD_ACCEPT:
        return best_jaccard[2]
    by_containment = sorted(scores, key=lambda s: s[1], reverse=True)
    top, runner_up = by_containment[0], by_containment[1]
    if top[1] >= CONTAINMENT_ACCEPT and top[1] - runner_up[1] >= CONTAINMENT_MARGIN:
        return top[2]
    return None


JACCARD_EXACT = 0.9
BSD_CONTAINMENT_ACCEPT = 0.85
DOMINANCE = 0.9


def bsd_variant(flat):
    if "redistribution and use in source and binary forms" not in flat:
        return None
    if "advertising materials" in flat:
        return None
    if "neither the name" in flat or "endorse or promote" in flat:
        return "BSD-3-Clause"
    if "redistributions in binary form must reproduce" in flat:
        return "BSD-2-Clause"
    return None


def detect_all(text):
    words = tokens(text)
    if len(words) < FULL_TEXT_MIN_TOKENS:
        stub = detect_stub(text)
        return {stub} if stub else set()
    text_shingles = shingles(words)
    scores = score_against_references(text_shingles)
    best = max(scores)
    if best[0] >= JACCARD_EXACT:
        return {best[2]}
    found = {spdx for jaccard, containment, spdx in scores
             if jaccard >= JACCARD_ACCEPT or containment >= CONTAINMENT_ACCEPT}
    bsd = max((c for _, c, spdx in scores if spdx.startswith("BSD-")), default=0.0)
    if not any(x.startswith("BSD-") for x in found) and bsd >= BSD_CONTAINMENT_ACCEPT:
        variant = bsd_variant(" ".join(text.lower().split()))
        if variant:
            found.add(variant)
    dominated = {x for x in found for y in found
                 if x != y and len(REFERENCES[y]) > len(REFERENCES[x])
                 and len(REFERENCES[x] & REFERENCES[y]) / len(REFERENCES[x]) >= DOMINANCE}
    found -= dominated
    if not found:
        single = detect_text(text)
        return {single} if single else set()
    return found


KNOWN_IDS = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "MPL-2.0", "Unlicense",
    "GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0-only", "GPL-3.0-or-later",
    "LGPL-2.0-only", "LGPL-2.0-or-later", "LGPL-2.1-only", "LGPL-2.1-or-later",
    "LGPL-3.0-only", "LGPL-3.0-or-later", "AGPL-3.0-only", "AGPL-3.0-or-later",
    "Python-2.0", "PSF-2.0", "Zlib", "BSL-1.0", "CC0-1.0", "WTFPL",
}
KNOWN_BY_LOWER = {k.lower(): k for k in KNOWN_IDS}

CLASSIFIER_IDS = {
    "mit license": "MIT",
    "isc license (iscl)": "ISC",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0",
    "the unlicense (unlicense)": "Unlicense",
    "apache software license": None,
    "bsd license": None,
    "gnu general public license v2 (gplv2)": "GPL-2.0-only",
    "gnu general public license v2 or later (gplv2+)": "GPL-2.0-or-later",
    "gnu general public license v3 (gplv3)": "GPL-3.0-only",
    "gnu general public license v3 or later (gplv3+)": "GPL-3.0-or-later",
    "gnu lesser general public license v2 (lgplv2)": "LGPL-2.0-only",
    "gnu library or lesser general public license (lgpl)": None,
    "gnu lesser general public license v2 or later (lgplv2+)": "LGPL-2.0-or-later",
    "gnu lesser general public license v3 (lgplv3)": "LGPL-3.0-only",
    "gnu lesser general public license v3 or later (lgplv3+)": "LGPL-3.0-or-later",
    "gnu affero general public license v3": "AGPL-3.0-only",
    "gnu affero general public license v3 or later (agplv3+)": "AGPL-3.0-or-later",
    "gnu general public license (gpl)": None,
    "python software foundation license": "PSF-2.0",
    "zlib/libpng license": "Zlib",
}

DECLARED_PATTERNS = [
    (r"(the )?mit( license)?(:? ?https?://\S+)?|expat", "MIT"),
    (r"apache(-| )?(software )?(license)?,? ?(version |v)?2(\.0)?|https?://www\.apache\.org/licenses/license-2\.0(\.html|\.txt)?", "Apache-2.0"),
    (r"new bsd( license)?|modified bsd( license)?|(3|three)[- ]clause bsd( license)?|bsd[- ]3[- ]clause( license)?|bsd 3", "BSD-3-Clause"),
    (r"simplified bsd( license)?|(2|two)[- ]clause bsd( license)?|bsd[- ]2[- ]clause( license)?|freebsd", "BSD-2-Clause"),
    (r"isc( license)?( \(iscl\))?", "ISC"),
    (r"mpl[- ]?2(\.0)?|mozilla public license,? ?(version |v)?2(\.0)?", "MPL-2.0"),
    (r"the unlicense|unlicense", "Unlicense"),
    (r"(gnu )?agpl[- ]?v?3(\.0)?\+|gnu affero general public license,? (version |v)?3 or later", "AGPL-3.0-or-later"),
    (r"(gnu )?agpl[- ]?v?3(\.0)?( only)?|gnu affero general public license,? (version |v)?3", "AGPL-3.0-only"),
    (r"(gnu )?lgpl[- ]?v?3(\.0)?\+|(gnu )?lgpl[- ]?v?3(\.0)? or later", "LGPL-3.0-or-later"),
    (r"(gnu )?lgpl[- ]?v?3(\.0)?( only)?|gnu lesser general public license,? (version |v)?3", "LGPL-3.0-only"),
    (r"(gnu )?lgpl[- ]?v?2\.1\+|(gnu )?lgpl[- ]?v?2\.1 or later", "LGPL-2.1-or-later"),
    (r"(gnu )?lgpl[- ]?v?2\.1( only)?|gnu lesser general public license,? (version |v)?2\.1", "LGPL-2.1-only"),
    (r"(gnu )?gpl[- ]?v?3(\.0)?\+|(gnu )?gpl[- ]?v?3(\.0)? or later", "GPL-3.0-or-later"),
    (r"(gnu )?gpl[- ]?v?3(\.0)?( only)?|gnu general public license,? (version |v)?3", "GPL-3.0-only"),
    (r"(gnu )?gpl[- ]?v?2(\.0)?\+|(gnu )?gpl[- ]?v?2(\.0)? or later", "GPL-2.0-or-later"),
    (r"(gnu )?gpl[- ]?v?2(\.0)?( only)?|gnu general public license,? (version |v)?2", "GPL-2.0-only"),
]
EXPRESSION_SPLIT = re.compile(r"\s+(?:AND|OR|WITH)\s+|[()]", re.I)
UNKNOWN_DECLARATIONS = {"", "unknown", "none", "n/a", "see license", "other", "other/proprietary license"}


def map_declared(value):
    flat = " ".join(value.strip().lower().split())
    if flat in UNKNOWN_DECLARATIONS:
        return None
    if flat in KNOWN_BY_LOWER:
        return KNOWN_BY_LOWER[flat]
    for pattern, spdx in DECLARED_PATTERNS:
        if re.fullmatch(pattern, flat):
            return spdx
    return None


FREE_TEXT_ALIASES = {
    "public domain": "LicenseRef-public-domain",
    "python": "Python-2.0",
    "psf": "PSF-2.0",
    "python software foundation": "PSF-2.0",
}
GENERIC_TERMS = {"bsd": "BSD-"}
FREE_TEXT_NOISE = re.compile(r"\([^)]*\)")
FREE_TEXT_AND = re.compile(r"\s*(?:,|;|&|\band\b)\s*")
FREE_TEXT_OR = re.compile(r"\s+or\s+")
OR_LATER = re.compile(r"\s+or later\b")


def free_text_term(term, file_ids):
    flat = " ".join(term.split())
    mapped = map_declared(flat) or FREE_TEXT_ALIASES.get(flat.removesuffix(" license"))
    if mapped:
        return mapped
    prefix = GENERIC_TERMS.get(flat.removesuffix(" license"))
    if prefix:
        variants = sorted(i for i in file_ids if i.startswith(prefix))
        return variants[0] if len(variants) == 1 else None
    return None


def map_free_text(value, file_ids=()):
    flat = " ".join(FREE_TEXT_NOISE.sub(" ", value.lower()).split())
    flat = OR_LATER.sub("+", flat).replace("license,", "license").replace("licence,", "licence")
    groups = []
    for chunk in FREE_TEXT_OR.split(flat):
        terms = [free_text_term(t, file_ids) for t in FREE_TEXT_AND.split(chunk) if t.strip()]
        if not terms or None in terms:
            return None
        groups.append(terms)
    if len(groups) == 1 and len(groups[0]) == 1:
        return None
    rendered = [" AND ".join(g) if len(g) == 1 or len(groups) == 1 else "(" + " AND ".join(g) + ")" for g in groups]
    return " OR ".join(rendered)


def map_expression(value):
    parts = [p.strip() for p in EXPRESSION_SPLIT.split(value) if p.strip()]
    if parts and all(p.lower() in KNOWN_BY_LOWER or p.lower().startswith("licenseref-") for p in parts):
        return value.strip()
    return None


HEADER_VERSION = re.compile(
    r"gnu (lesser|library|affero)? ?general public\s+license.{0,200}?version (\d(?:\.\d)?)(?:.{0,60}?(or \(at your option\) any later|or later))?",
    re.S)
HEADER_FAMILY = {"lesser": "LGPL", "library": "LGPL", "affero": "AGPL", None: "GPL", "": "GPL"}
HEADER_LINES = 60


def detect_header(text):
    flat = " ".join("\n".join(text.splitlines()[:HEADER_LINES]).lower().replace("#", " ").replace("*", " ").split())
    match = HEADER_VERSION.search(flat)
    if not match:
        return None
    family = HEADER_FAMILY[match.group(1)]
    version = match.group(2)
    if family == "LGPL" and version == "2":
        version = "2.0" if match.group(1) == "library" else "2.1"
    if family != "LGPL" and "." not in version:
        version += ".0"
    suffix = "or-later" if match.group(3) else "only"
    return f"{family}-{version}-{suffix}"


def map_classifier(value):
    return CLASSIFIER_IDS.get(" ".join(value.strip().lower().split()))


def licence_ids(expression):
    return {p.strip().removesuffix("+").removesuffix("-only").removesuffix("-or-later")
            for p in EXPRESSION_SPLIT.split(expression) if p.strip()}
