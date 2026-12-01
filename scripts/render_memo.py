import html
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from memo import agent_row

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH = 1600
CONFIRM_LINE = "Confirmed by: Attorney of record"
SENSITIVE = re.compile(r"\b\d{12}\b|[\w.+-]+@[\w-]+\.[\w.]+|\b(AKIA|ASIA)[A-Z0-9]{16}\b")


def parse(memo):
    header, *sections = re.split(r"\n(?=## )", memo)
    findings = []
    for section in sections:
        title, *fields = section.splitlines()
        findings.append({"edge": title[3:], **{k.strip(): v.strip() for k, v in (f[2:].split(":", 1) for f in fields if f.startswith("- "))}})
    return header.splitlines(), findings


def chain(value):
    steps = [html.escape(s.strip()) for s in value.split("->")]
    return ' <span class="arrow">&rarr;</span> '.join(f'<span class="step">{s}</span>' for s in steps)


def card(finding):
    decision, _, rule = finding["Decision"].partition(" by ")
    return f"""<div class="card"><div class="file">{html.escape(finding['edge'].split(' -> ')[0])}
<span class="dep">imports {html.escape(finding['edge'].split(' -> ')[1])}</span><span class="badge">{html.escape(decision)}</span></div>
<table><tr><td>Import chain</td><td>{chain(finding['Import chain'])}</td></tr>
<tr><td>Licence</td><td>{html.escape(finding['Licence'])}</td></tr>
<tr><td>Linkage</td><td>{html.escape(finding['Linkage'])}</td></tr>
<tr><td>Cedar rule</td><td><span class="rule">{html.escape(rule)}</span></td></tr></table></div>"""


def page(row):
    header, findings = parse(row["memo"])
    title = header[0].lstrip("# ")
    stats = [html.escape(l) for l in header[1:] if l.strip()]
    return f"""<!DOCTYPE html><html><head><style>
body{{margin:0;background:#f4f1ea;font:22px/1.45 -apple-system,Helvetica,Arial,sans-serif;color:#1c1c1c}}
.sheet{{margin:40px;padding:48px 56px;background:#fff;border:1px solid #d8d2c4}}
h1{{margin:0 0 6px;font:600 38px Georgia,serif}}
.meta{{color:#555;font-size:20px;margin:2px 0}}
.card{{margin-top:26px;border:1px solid #c9c2b2;border-left:8px solid #b3261e}}
.file{{padding:14px 22px;background:#faf6ee;font:600 26px Menlo,monospace}}
.dep{{font-weight:400;color:#555;margin-left:18px}}
.badge{{float:right;background:#b3261e;color:#fff;padding:2px 16px;font:700 22px Menlo,monospace}}
table{{border-collapse:collapse;width:100%}}
td{{padding:10px 22px;border-top:1px solid #e6e0d2;vertical-align:top}}
td:first-child{{width:200px;color:#555;font-size:19px;text-transform:uppercase;letter-spacing:.06em}}
.step{{font:22px Menlo,monospace;background:#eef0f4;padding:2px 8px}}
.arrow{{color:#b3261e;font-weight:700}}
.rule{{font:600 22px Menlo,monospace;background:#fde9e7;color:#8c1a13;padding:2px 10px}}
.confirm{{margin-top:34px;padding-top:18px;border-top:2px solid #1c1c1c;font:600 24px Menlo,monospace}}
.src{{margin-top:8px;color:#777;font:17px Menlo,monospace}}
</style></head><body><div class="sheet"><h1>{html.escape(title)}</h1>
{''.join(f'<div class="meta">{s}</div>' for s in stats)}
{''.join(card(f) for f in findings if f['Decision'].startswith('DENY'))}
<div class="confirm">{html.escape(CONFIRM_LINE)}</div>
<div class="src">Source: scan {html.escape(row['scan_id'])}, filed to S3 with Object Lock after confirmation</div>
</div></body></html>"""


def render(fixture, out, height):
    row = agent_row(fixture)
    text = page(row)
    if SENSITIVE.search(text):
        raise SystemExit("sensitive value in memo page")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(text)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={WIDTH},{height}",
                    f"--screenshot={out}", f"file://{f.name}"], check=True, capture_output=True)
    return row["scan_id"]


if __name__ == "__main__":
    print(render(sys.argv[1], sys.argv[2], int(sys.argv[3])))
