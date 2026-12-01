import base64
import pathlib
import re
import shutil
import subprocess
import tempfile
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = pathlib.Path("/tmp/fonts")
OUT_SVG = ROOT / "web" / "public" / "diagrams"
OUT_PNG = ROOT / "docs" / "images"
OUT_SUBMISSION = ROOT / "submission" / "images"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

PAPER, SURFACE, INK, MUTED, RULE = "#F6F8FB", "#FFFFFF", "#172033", "#556074", "#D6DCE6"
DENY, DENY_TINT, ALLOW, ALLOW_TINT, BLUE = "#B42318", "#FDECEA", "#1D6B4F", "#E7F4EE", "#2446A6"
MODEL_TINT = "#EAEEF5"
BLUE_TINT = "#E8EDF9"

FONT_FILES = {
    "Public Sans": ("fontsource-variable-public-sans-5.3.0", "public-sans-latin-wght-normal.woff2", "100 900"),
    "IBM Plex Mono": ("fontsource-ibm-plex-mono-5.3.0", "ibm-plex-mono-latin-400-normal.woff2", "400"),
    "IBM Plex Mono 500": ("fontsource-ibm-plex-mono-5.3.0", "ibm-plex-mono-latin-500-normal.woff2", "500"),
}


def font_css():
    rules = []
    for family, (package, name, weight) in FONT_FILES.items():
        data = base64.b64encode((FONT_DIR / package / "package" / "files" / name).read_bytes()).decode()
        css_family = family.replace(" 500", "")
        rules.append(f"@font-face{{font-family:'{css_family}';font-weight:{weight};font-style:normal;"
                     f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")
    return "".join(rules)


STYLE = (
    f"text{{font-family:'Public Sans',sans-serif;fill:{INK};font-size:14px}}"
    f".t{{font-size:16px;font-weight:600}}"
    f".s{{font-size:13px;fill:{MUTED}}}"
    f".h{{font-size:24px;font-weight:700}}"
    f".sub{{font-size:14px;fill:{MUTED}}}"
    f".m{{font-family:'IBM Plex Mono',monospace;font-size:12.5px}}"
    f".mb{{font-family:'IBM Plex Mono',monospace;font-size:12.5px;font-weight:500}}"
    f".deny{{fill:{DENY}}}.allow{{fill:{ALLOW}}}.blue{{fill:{BLUE}}}.muted{{fill:{MUTED}}}"
    f".badge{{font-size:12px;font-weight:700;fill:{SURFACE}}}"
)


def runs(text, base_class=""):
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if not part:
            continue
        if part.startswith("`"):
            out.append(f'<tspan class="m">{escape(part[1:-1])}</tspan>')
        else:
            out.append(f"<tspan>{escape(part)}</tspan>")
    return "".join(out)


def plain_width(text, size=14):
    width = 0.0
    for part in re.split(r"(`[^`]+`)", text):
        if part.startswith("`"):
            width += (len(part) - 2) * 7.5
        else:
            width += len(part) * size * 0.52
    return width


class Svg:
    def __init__(self, width, height, title, desc):
        self.width, self.height = width, height
        self.title, self.desc = title, desc
        self.body = []

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, cls="", anchor="start", fill=None):
        extra = f' fill="{fill}"' if fill else ""
        self.add(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}"{extra}>{runs(s)}</text>')

    def rect(self, x, y, w, h, fill=SURFACE, stroke=INK, sw=1.5, dash=None, rx=6):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def box(self, x, y, w, h, title, lines=(), fill=SURFACE, stroke=INK, dash=None, sw=1.5, title_cls="t"):
        self.rect(x, y, w, h, fill, stroke, sw, dash)
        self.text(x + 14, y + 26, title, title_cls)
        for i, line in enumerate(lines):
            self.text(x + 14, y + 49 + i * 20, line, "s")

    def line(self, x1, y1, x2, y2, stroke=INK, sw=1.5, dash=None, arrow=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{arrow})"' if arrow else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')

    def path(self, d, stroke=INK, sw=1.5, dash=None, arrow=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{arrow})"' if arrow else ""
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"{da}{m}/>')

    def label(self, x, y, s, cls="s", anchor="start", pad=4, size=13):
        w = plain_width(s, size) + pad * 2
        left = x - w / 2 if anchor == "middle" else x
        self.add(f'<rect x="{left - pad:.1f}" y="{y - 14}" width="{w:.1f}" height="19" fill="{PAPER}"/>')
        self.text(x, y, s, cls, anchor)

    def render(self):
        markers = "".join(
            f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
            for name, color in (("ak", INK), ("ar", DENY), ("ab", BLUE), ("am", MUTED)))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
                f'viewBox="0 0 {self.width} {self.height}" role="img" aria-labelledby="t d">'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
                f'<style>{font_css()}{STYLE}</style><defs>{markers}</defs>'
                f'<rect width="{self.width}" height="{self.height}" fill="{PAPER}"/>'
                + "".join(self.body) + "</svg>")


def architecture():
    s = Svg(1200, 900, "Covenance architecture",
            "An untrusted repository is read by a deterministic walker that writes a scan record to S3. "
            "The model, running in an AgentCore harness, can reach only one tool through the AgentCore Gateway: "
            "the check_edge Lambda, which asks Amazon Verified Permissions to evaluate Cedar rules R1 to R7. "
            "The finalize Lambda, outside the model's reach, runs the completeness gate, a Guardrails screen and the memo builder. "
            "The attorney confirms the memo, and the memo-writer role stores it in an S3 Object Lock bucket.")
    s.text(24, 38, "How a scan flows, and where the model stops", "h")
    s.text(24, 62, "Code and policy decide every edge. The model passes identifiers to one tool.", "sub")

    s.rect(24, 90, 236, 156, DENY_TINT, DENY, 1.5, "6 4")
    s.text(40, 118, "Target repository", "t", fill=DENY)
    for i, line in enumerate(["source files", "README and LICENSE files", "package metadata", "code comments"]):
        s.text(40, 146 + i * 21, line, "s")
    s.text(40, 238, "untrusted input", "s", fill=DENY)

    s.line(272, 80, 272, 246, DENY, 2, "8 5")
    s.text(284, 82, "Trust boundary", "s", fill=DENY)

    s.box(300, 100, 250, 100, "Walker and runner", ["`walker/walk.py`, parses with `ast`", "plain code, no model"])
    s.line(260, 150, 298, 150, INK, 1.5, arrow="ak")

    s.box(640, 100, 340, 100, "S3 scan bucket", ["`scans/<id>/edges.json`  `context.json`", "`decisions.json`  `memo.md` (draft)"])
    s.line(550, 150, 638, 150, INK, 1.5, arrow="ak")
    s.label(594, 140, "write", "s", "middle")

    s.rect(300, 262, 880, 190, MODEL_TINT, MUTED, 1.5, "7 5")
    s.text(520, 288, "What the model can reach", "t")
    s.text(520, 306, "its prompt, and one tool", "s")

    s.path("M425,200 L425,330", DENY, 1.5, "6 4", "ar")
    s.label(437, 226, "scan id, edge ids,", "s")
    s.label(437, 244, "repository text", "s")

    s.box(320, 330, 170, 98, "AgentCore harness", ["`openai.gpt-oss-120b`", "key held by Identity"], SURFACE, MUTED, "6 4", 2)
    s.box(540, 330, 180, 98, "AgentCore Gateway", ["one tool:", "`check_edge`"])
    s.box(770, 330, 160, 98, "Lambda", ["`check_edge`", "reads licence from S3"])
    s.box(982, 330, 190, 98, "Verified Permissions", ["Cedar rules `R1` to `R7`", "decides ALLOW or DENY"])
    s.line(490, 379, 538, 379, INK, 1.5, arrow="ak")
    s.line(720, 379, 768, 379, INK, 1.5, arrow="ak")
    s.line(930, 379, 980, 379, INK, 1.5, arrow="ak")
    s.path("M850,330 L850,230 L800,230 L800,202", MUTED, 1.5, None, "am")
    s.label(862, 226, "get edges, put `decisions.json`", "s")

    s.rect(24, 300, 236, 120, SURFACE, INK, 1.5)
    s.text(40, 326, "The model can", "t", fill=ALLOW)
    for i, line in enumerate(["call `check_edge` by id", "read repository text", "repeat what comes back"]):
        s.text(40, 352 + i * 21, line, "s")

    s.rect(300, 482, 880, 380, SURFACE, INK, 1.5, None)
    s.text(316, 508, "Outside the model's reach", "t")
    s.text(316, 526, "a person or a script starts each step", "s")

    s.box(330, 546, 380, 140, "Lambda `finalize`", [
        "completeness gate: Cedar for every skipped edge",
        "Guardrails screen over repository text",
        "memo builder: decisions only, no model text"])
    s.box(780, 546, 190, 84, "Bedrock Guardrails", ["prompt-attack filter", "report only"])
    s.line(710, 590, 778, 590, INK, 1.5, arrow="ak")
    s.label(744, 580, "screen", "s", "middle")
    s.path("M710,668 L1077,668 L1077,430", INK, 1.5, None, "ak")
    s.label(894, 658, "gate: one Cedar request per skipped edge", "s", "middle")

    s.path("M520,686 L520,740", INK, 1.5, None, "ak")
    s.box(330, 740, 190, 100, "Draft memo", ["`scans/<id>/memo.md`", "chain and rule per file"])
    s.line(520, 790, 568, 790, INK, 1.5, arrow="ak")
    s.box(570, 740, 190, 100, "Attorney confirms", ["reads the memo,", "types CONFIRM"], BLUE_TINT, BLUE, None, 2)
    s.line(760, 790, 808, 790, BLUE, 1.5, arrow="ab")
    s.box(810, 740, 170, 100, "memo-writer role", ["the only identity", "that writes memos"])
    s.line(980, 790, 1008, 790, INK, 1.5, arrow="ak")
    s.box(1010, 740, 160, 100, "S3 Object Lock", ["governance mode", "confirmed memos"])

    s.rect(24, 482, 236, 180, SURFACE, INK, 1.5)
    s.text(40, 508, "The model cannot", "t", fill=DENY)
    for i, line in enumerate(["call `finalize`", "write either bucket", "send Cedar a licence", "assume `memo-writer`", "edit the memo"]):
        s.text(40, 536 + i * 24, line, "s")

    s.text(24, 738, "IAM scoping", "t")
    for i, line in enumerate([
            "`check_edge` role: S3 read on `scans/*`,",
            "write on `decisions.json` only",
            "`finalize` role: adds `memo.md` and",
            "`ApplyGuardrail` on one guardrail",
            "gateway role: invoke one Lambda"]):
        s.text(24, 764 + i * 20, line, "s")

    s.text(24, 884, "Plain box: code or policy decides. Grey dashed box: the model. Red: untrusted text. Blue: the attorney.", "s")
    return s


def sequence():
    cols = [
        ("Walker and", "runner"), ("S3 scan", "bucket"), ("AgentCore", "harness, model"), ("AgentCore", "Gateway"),
        ("Lambda", "`check_edge`"), ("Verified", "Permissions"), ("Lambda", "`finalize`"), ("Attorney", ""),
        ("S3 Object", "Lock bucket"),
    ]
    x0, step = 92, 127
    xs = [x0 + i * step for i in range(len(cols))]
    row0, rowh = 190, 50
    messages = [
        (0, 1, "walker writes `edges.json` and `context.json`", INK, None),
        (0, 2, "scan id, edge ids, repository text (untrusted)", DENY, "6 4"),
        (2, 3, "tool call `check_edge`", INK, None),
        (3, 4, "invoke the Lambda", INK, None),
        (4, 1, "read the licence of each edge from the record", INK, None),
        (4, 5, "one Cedar request per licence group", INK, None),
        (5, 4, "ALLOW or DENY with rule id", INK, "6 4"),
        (4, 1, "write `decisions.json`, `checked_by=agent`", INK, None),
        (4, 2, "decisions return to the model, which repeats them", INK, "6 4"),
        (0, 6, "invoke `finalize` after the stream ends", INK, None),
        (6, 5, "gate: Cedar for each edge the model skipped", INK, None),
        (6, 6, "Guardrails screen over repository text, report only", INK, None),
        (6, 1, "write `decisions.json` and draft `memo.md`", INK, None),
        (7, 1, "attorney reads the draft memo", INK, None),
        (7, 8, "CONFIRM, then `memo-writer` puts the memo", BLUE, None),
    ]
    stop_after = 9
    height = row0 + rowh * (len(messages) + 1) + 20
    s = Svg(1200, height, "Covenance scan sequence",
            "Fifteen numbered steps from the walker to the stored memo. Steps 1 to 9 involve the model only as a caller of one tool. "
            "After step 9 the model's output stops: finalize, the gate, the Guardrails screen and the memo builder never read it. "
            "The attorney confirms and the memo-writer role stores the memo in the Object Lock bucket.")
    s.text(24, 38, "One scan, step by step", "h")
    s.text(24, 62, "The model's output stops after step 9. Every later step reads stored decisions.", "sub")

    for i, (a, b) in enumerate(cols):
        x = xs[i]
        model = i == 2
        s.rect(x - 56, 88, 112, 62, MODEL_TINT if model else SURFACE, MUTED if model else INK, 1.5, "6 4" if model else None)
        if b:
            s.text(x, 112, a, "t", "middle")
            s.add(f'<text x="{x}" y="132" class="s" text-anchor="middle">{runs(b)}</text>')
        else:
            s.text(x, 124, a, "t", "middle")
        s.line(x, 150, x, height - 40, RULE, 1.5, "3 4")

    for n, (a, b, label, color, dash) in enumerate(messages, start=1):
        y = row0 + (n - 1) * rowh + (rowh if n > stop_after else 0)
        arrow = {INK: "ak", DENY: "ar", BLUE: "ab"}[color]
        label_x = min(xs[a], xs[b]) + 14 if a != b else xs[a] + 14
        if a == b:
            s.path(f"M{xs[a]},{y} L{xs[a] + 44},{y} L{xs[a] + 44},{y + 18} L{xs[a] + 2},{y + 18}", color, 1.7, dash, arrow)
            label_x = xs[a] - 14
            label_w = plain_width(label) + 40
            s.add(f'<rect x="{label_x - label_w - 4:.1f}" y="{y - 14}" width="{label_w + 8:.1f}" height="22" fill="{PAPER}"/>')
            s.add(f'<circle cx="{label_x - label_w + 10:.1f}" cy="{y - 3}" r="10" fill="{color}"/>')
            s.text(f"{label_x - label_w + 10:.1f}", y + 1.5, str(n), "badge", "middle")
            s.text(f"{label_x - label_w + 28:.1f}", y + 2, label, "")
            continue
        s.line(xs[a], y, xs[b], y, color, 1.7, dash, arrow)
        label_w = plain_width(label) + 40
        left = label_x - 6
        if left + label_w > 1190:
            left = 1190 - label_w
        s.add(f'<rect x="{left:.1f}" y="{y - 31}" width="{label_w + 6:.1f}" height="24" fill="{PAPER}"/>')
        s.add(f'<circle cx="{left + 12:.1f}" cy="{y - 19}" r="10" fill="{color}"/>')
        s.text(f"{left + 12:.1f}", y - 14.5, str(n), "badge", "middle")
        s.text(f"{left + 30:.1f}", y - 14, label, "")

    ys = row0 + (stop_after - 1) * rowh + 40
    s.line(24, ys, 1176, ys, DENY, 2, "10 6")
    s.add(f'<rect x="40" y="{ys - 12:.0f}" width="410" height="24" fill="{PAPER}"/>')
    s.text(48, ys + 5, "Model output stops here. No later step reads it.", "t", fill=DENY)
    s.text(24, height - 14, "Solid line: call. Dashed line: reply or untrusted payload. Red: untrusted text. Blue: the attorney.", "s")
    return s


def export_png(svg_path, png_path, width, height):
    html = (f"<!doctype html><meta charset=utf-8><style>html,body{{margin:0;background:{PAPER}}}"
            f"img{{display:block;width:{width}px;height:{height}px}}</style><img src='{svg_path.as_uri()}'>")
    with tempfile.TemporaryDirectory() as tmp:
        page = pathlib.Path(tmp) / "page.html"
        page.write_text(html)
        command = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                   f"--window-size={width},{height}", f"--screenshot={png_path}", "--virtual-time-budget=4000", page.as_uri()]
        subprocess.run(command, check=True, capture_output=True, timeout=90)


def main():
    OUT_SVG.mkdir(parents=True, exist_ok=True)
    OUT_PNG.mkdir(parents=True, exist_ok=True)
    OUT_SUBMISSION.mkdir(parents=True, exist_ok=True)
    for name, diagram in (("architecture", architecture()), ("scan-sequence", sequence())):
        svg_path = OUT_SVG / f"{name}.svg"
        svg_path.write_text(diagram.render())
        png_path = OUT_PNG / f"{name}.png"
        export_png(svg_path, png_path, diagram.width, diagram.height)
        shutil.copy(png_path, OUT_SUBMISSION / f"{name}.png")
        print(svg_path, png_path)


if __name__ == "__main__":
    main()
