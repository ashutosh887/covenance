MARKERS = [
    ("GNU AFFERO GENERAL PUBLIC LICENSE", {"Version 3": "AGPL-3.0-only"}),
    ("GNU GENERAL PUBLIC LICENSE", {"Version 3": "GPL-3.0-only", "Version 2": "GPL-2.0-only"}),
    ("Apache License", {"Version 2.0": "Apache-2.0"}),
    ("MIT License", {"": "MIT"}),
]


def detect_text(text):
    for title, versions in MARKERS:
        if title in text:
            for needle, spdx in versions.items():
                if needle in text:
                    return spdx
    return None
