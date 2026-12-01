FAMILY = {
    "MIT": "permissive", "Apache-2.0": "permissive", "BSD-2-Clause": "permissive",
    "BSD-3-Clause": "permissive", "ISC": "permissive", "0BSD": "permissive",
    "GPL-2.0-only": "strong-copyleft", "GPL-2.0-or-later": "strong-copyleft",
    "GPL-3.0-only": "strong-copyleft", "GPL-3.0-or-later": "strong-copyleft",
    "AGPL-3.0-only": "network-copyleft", "AGPL-3.0-or-later": "network-copyleft",
    "LGPL-2.1-only": "weak-copyleft", "LGPL-3.0-only": "weak-copyleft",
    "MPL-2.0": "weak-copyleft",
}


def family_of(spdx: str) -> str:
    return FAMILY.get(spdx, "unknown")
