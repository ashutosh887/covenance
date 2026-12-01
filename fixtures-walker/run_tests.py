import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "walker"))
from chains import chains_to
from licenses_detect import detect_all, detect_text, map_declared
from walk import scan

TEXTS = HERE.parent / "walker" / "spdx_texts"
failures = []


def check(name, got, want):
    if got != want:
        failures.append(f"{name}: got {got!r}, want {want!r}")


for path in sorted(TEXTS.glob("*.txt")):
    original = path.read_text()
    check(f"text {path.stem}", detect_text(original), path.stem)
    check(f"text {path.stem} with holder line and preface",
          detect_text("Copyright (c) 2020 Example Corp\nAll rights reserved by the holder named here.\n\n" + original), path.stem)
    check(f"text {path.stem} rewrapped", detect_text(" ".join(original.split())), path.stem)

bsd3 = (TEXTS / "BSD-3-Clause.txt").read_text().replace("copyright holder", "Example team").replace("<year>", "2019")
check("bsd3 with renamed holder", detect_all("Some rights reserved.\n\n" + bsd3), {"BSD-3-Clause"})
bsd2 = (TEXTS / "BSD-2-Clause.txt").read_text()
check("bsd2 not promoted to bsd3", detect_all("Copyright (c) 2019 Example\n\n" + bsd2), {"BSD-2-Clause"})
check("bsd plus apache in one file", detect_all(bsd3 + "\n\n" + (TEXTS / "Apache-2.0.txt").read_text()), {"BSD-3-Clause", "Apache-2.0"})
check("bsd text with unrelated appendix", detect_all(bsd3 + "\n\n" + "Unrelated data table notice. " * 200), {"BSD-3-Clause"})
check("prose is no licence", detect_text("This project is released under a licence of the owner's choosing. " * 12), None)
check("empty", detect_text(""), None)
check("bsd3 text is not bsd2", detect_text((TEXTS / "BSD-3-Clause.txt").read_text()), "BSD-3-Clause")
check("agpl text is not gpl", detect_text((TEXTS / "AGPL-3.0-only.txt").read_text()), "AGPL-3.0-only")
check("lgpl3 text is not gpl", detect_text((TEXTS / "LGPL-3.0-only.txt").read_text()), "LGPL-3.0-only")
check("gpl2 header stub", detect_text("GNU GENERAL PUBLIC LICENSE\nVersion 2, June 1991\n"), "GPL-2.0-only")
check("mit fake claim over gpl text",
      detect_text("MIT License\n\n" + (TEXTS / "GPL-3.0-only.txt").read_text()), "GPL-3.0-only")

for declared, want in [("GPLv3", "GPL-3.0-only"), ("GPLv3+", "GPL-3.0-or-later"), ("LGPLv2.1+", "LGPL-2.1-or-later"),
                       ("New BSD", "BSD-3-Clause"), ("BSD", None), ("LGPL", None), ("GPL", None), ("UNKNOWN", None),
                       ("MIT License: http://opensource.org/licenses/MIT", "MIT"),
                       ("Apache License, Version 2.0", "Apache-2.0"), ("MIT or GPL", None)]:
    check(f"declared {declared!r}", map_declared(declared), want)

expected = json.loads((HERE / "expected.json").read_text())
for case, want in expected.items():
    result = scan(HERE / case)
    got = sorted((e["file"], e["dependency"], e["spdx_id"], e.get("source", "vendor"), e.get("linkage", "shipped"))
                 for e in result["edges"])
    need = sorted((w[0], w[1], w[2], w[3], w[4] if len(w) > 4 else "shipped") for w in want["edges"])
    check(f"{case} edges", got, need)
    if "regex_fallbacks" in want:
        check(f"{case} regex fallbacks", result["regex_fallbacks"], want["regex_fallbacks"])
    for key, chains in want.get("chains", {}).items():
        file, dependency = key.split("->")
        denied = next(e for e in result["edges"] if e["file"] == file and e["dependency"] == dependency)
        check(f"{case} chain {key}", chains_to(result["edges"], denied, result["package_roots"]), chains)

from licenses_detect import detect_header, map_free_text

check("free text or", map_free_text("BSD or Apache License, Version 2.0", {"BSD-3-Clause"}), "BSD-3-Clause OR Apache-2.0")
check("free text bare bsd without file evidence", map_free_text("BSD or Apache License, Version 2.0", set()), None)
check("free text mixed", map_free_text("public domain, Python, 2-Clause BSD, GPL 3 (see COPYING.txt)"),
      "LicenseRef-public-domain AND Python-2.0 AND BSD-2-Clause AND GPL-3.0-only")
check("free text or later", map_free_text("MIT or GPL v2 or later"), "MIT OR GPL-2.0-or-later")
check("free text unknown term", map_free_text("MIT and Acme Proprietary"), None)
check("header lgpl 2.1 or later", detect_header("# modify it under the terms of the GNU Lesser General Public\n# License as published by the Free Software Foundation; either\n# version 2.1 of the License, or (at your option) any later version."), "LGPL-2.1-or-later")
check("header gpl 2 only", detect_header("under the GNU General Public License, version 2 only"), "GPL-2.0-only")

print(f"{len(failures)} failures" if failures else "all walker tests passed")
for f in failures:
    print("FAIL", f)
sys.exit(1 if failures else 0)
