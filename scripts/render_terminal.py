import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH = 1400
ACCOUNT = re.compile(r"\b\d{12}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ACCESS_KEY = re.compile(r"\b(AKIA|ASIA)[A-Z0-9]{16}\b")
STYLES = {"toolUse": "#7dcfff", "toolResult": "#9ece6a", "error": "#f7768e", "$": "#e0af68", "final answer:": "#bb9af7"}


def redact(text):
    return ACCESS_KEY.sub("<key>", EMAIL.sub("<email>", ACCOUNT.sub("<account>", text)))


def colour(line):
    for prefix, value in STYLES.items():
        if line.startswith(prefix) or (prefix == "error" and " error " in line[:40]):
            return value
    return "#c0caf5"


def page(title, lines):
    body = "".join(f'<div style="color:{colour(l)}">{html.escape(l) or "&nbsp;"}</div>' for l in lines)
    return (f"<html><body style='margin:0;background:#1a1b26'>"
            f"<div style='background:#24283b;color:#a9b1d6;font:14px Menlo,monospace;padding:8px 16px'>"
            f"<span style='color:#f7768e'>&#9679;</span> <span style='color:#e0af68'>&#9679;</span> "
            f"<span style='color:#9ece6a'>&#9679;</span>&nbsp;&nbsp;{html.escape(title)}</div>"
            f"<div style='font:15px/1.5 Menlo,monospace;padding:16px;white-space:pre-wrap;word-break:break-all'>{body}</div>"
            f"</body></html>")


def rows_needed(lines, cols=150):
    return sum(max(1, -(-len(l) // cols)) for l in lines)


def render(title, text, out):
    lines = redact(text).splitlines()
    height = 80 + int(rows_needed(lines) * 22.5)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(page(title, lines))
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={WIDTH},{height}",
                    f"--screenshot={out}", f"file://{f.name}"], check=True, capture_output=True)
    return lines


if __name__ == "__main__":
    title, source, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
    print(json.dumps({"out": out, "lines": len(render(title, source.read_text(), out))}))
