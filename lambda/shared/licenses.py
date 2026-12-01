import re

FAMILY = {
    "MIT": "permissive", "Apache-2.0": "permissive", "BSD-2-Clause": "permissive",
    "BSD-3-Clause": "permissive", "ISC": "permissive", "0BSD": "permissive",
    "Unlicense": "permissive", "PSF-2.0": "permissive", "Python-2.0": "permissive",
    "Zlib": "permissive", "BSL-1.0": "permissive", "CC0-1.0": "permissive",
    "WTFPL": "permissive", "LicenseRef-public-domain": "permissive",
    "GPL-2.0-only": "strong-copyleft", "GPL-2.0-or-later": "strong-copyleft",
    "GPL-3.0-only": "strong-copyleft", "GPL-3.0-or-later": "strong-copyleft",
    "AGPL-3.0-only": "network-copyleft", "AGPL-3.0-or-later": "network-copyleft",
    "LGPL-2.0-only": "weak-copyleft", "LGPL-2.0-or-later": "weak-copyleft",
    "LGPL-2.1-only": "weak-copyleft", "LGPL-2.1-or-later": "weak-copyleft",
    "LGPL-3.0-only": "weak-copyleft", "LGPL-3.0-or-later": "weak-copyleft",
    "MPL-2.0": "weak-copyleft",
}
LINKING_EXCEPTIONS = {"classpath-exception-2.0", "gcc-exception-3.1", "lgpl-3.0-linking-exception"}
RESTRICTIVENESS = ["permissive", "weak-copyleft", "unknown", "strong-copyleft", "network-copyleft"]
TOKEN = re.compile(r"\(|\)|[^\s()]+")


def single_family(spdx):
    if spdx.endswith("+"):
        spdx = spdx[:-1] + "-or-later"
    return FAMILY.get(spdx, "unknown")


def worst(families):
    return max(families, key=RESTRICTIVENESS.index)


def least_restrictive(families):
    known = [f for f in families if f != "unknown"]
    return min(known or families, key=RESTRICTIVENESS.index)


class Parser:
    def __init__(self, expression):
        self.tokens = TOKEN.findall(expression)
        self.position = 0

    def peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self):
        token = self.peek()
        self.position += 1
        return token

    def keyword(self, word):
        token = self.peek()
        return token is not None and token.upper() == word

    def or_expression(self):
        parts = [self.and_expression()]
        while self.keyword("OR"):
            self.take()
            parts.append(self.and_expression())
        return least_restrictive(parts) if len(parts) > 1 else parts[0]

    def and_expression(self):
        parts = [self.with_expression()]
        while self.keyword("AND"):
            self.take()
            parts.append(self.with_expression())
        return worst(parts) if len(parts) > 1 else parts[0]

    def with_expression(self):
        family = self.primary()
        while self.keyword("WITH"):
            self.take()
            exception = self.take()
            if exception is None:
                raise ValueError("missing exception")
            if exception.lower() in LINKING_EXCEPTIONS and family in ("strong-copyleft", "network-copyleft"):
                family = "weak-copyleft"
        return family

    def primary(self):
        token = self.take()
        if token is None or token.upper() in ("AND", "OR", "WITH", ")"):
            raise ValueError("unexpected token")
        if token == "(":
            family = self.or_expression()
            if self.take() != ")":
                raise ValueError("unclosed parenthesis")
            return family
        return single_family(token)


def family_of(spdx: str) -> str:
    parser = Parser(spdx)
    try:
        family = parser.or_expression()
    except ValueError:
        return "unknown"
    return family if parser.peek() is None else "unknown"
