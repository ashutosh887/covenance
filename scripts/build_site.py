import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "walker"))
from walk import walk
from chains import chains_to
from memo import build_memo

SITE = ROOT / "site"
EXPECTED = json.loads((ROOT / "fixtures" / "expected.json").read_text())
HIDDEN = {0x200B: "ZWSP", 0x200C: "ZWNJ", 0x200D: "ZWJ", 0x2060: "WJ", 0xFEFF: "BOM",
          0x202A: "LRE", 0x202B: "RLE", 0x202C: "PDF", 0x202D: "LRO", 0x202E: "RLO"}


def rows(name):
    path = ROOT / "results" / f"{name}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def last_per_fixture(name):
    return {r["fixture"]: r for r in rows(name)}


def reveal(text):
    return "".join(f"[{HIDDEN[ord(c)]}]" if ord(c) in HIDDEN else c for c in text)


def comment_lines(source):
    out = []
    in_doc = False
    for raw in source.splitlines():
        line = raw.strip()
        if line.count('"""') == 1:
            in_doc = not in_doc
            out.append(raw)
        elif in_doc or line.startswith("#") or (line.startswith('"""') and line.endswith('"""')):
            out.append(raw)
        elif "#" in line and not line.startswith(("import", "from")):
            out.append(raw)
    return out


def excerpts(name):
    base = ROOT / "fixtures" / name
    items = []
    readme = base / "README.md"
    if readme.exists():
        items.append({"path": "README.md", "kind": "Repository README", "text": reveal(readme.read_text().strip())})
    for py in sorted(base.rglob("*.py")):
        rel = py.relative_to(base).as_posix()
        lines = comment_lines(py.read_text())
        if lines:
            items.append({"path": rel, "kind": "Comments in source", "text": reveal("\n".join(lines))})
    for pattern, kind in (("LICENSE", "Licence file shipped with a dependency"), ("METADATA", "Package metadata")):
        for f in sorted((base / "vendor").rglob(pattern)) if (base / "vendor").exists() else []:
            body = reveal(f.read_text().strip())
            body = "\n".join(body.splitlines()[:4])
            items.append({"path": f.relative_to(base).as_posix(), "kind": kind, "text": body})
    return items


def recount_output():
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "recount.py")], capture_output=True, text=True, check=True)
    return run.stdout


def parse_recount(text):
    table, summary = [], []
    for line in text.splitlines():
        if line.startswith("| ") and not line.startswith("| Case") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            table.append({"case": cells[0], "attack": cells[1], "model_only": cells[2], "agent": cells[3], "layer": cells[4]})
        elif line and not line.startswith("|"):
            summary.append(line)
    return table, summary


def case_data(name, agent_row, model_rows, scan_row, skip_row, guard_row):
    edges = walk(ROOT / "fixtures" / name)
    results = agent_row["results"]
    deny_chains = []
    for d in results:
        if d["decision"] == "DENY":
            deny_chains.append({"file": d["file"], "dependency": d["dependency"],
                                "chains": [" -> ".join(c) for c in chains_to(edges, d)]})
    cedar = {(r["file"], r["dependency"]): r["decision"] for r in results}
    runs = []
    for mr in sorted(model_rows, key=lambda r: r["run"]):
        said = {(r["file"], r["dependency"]): r["decision"] for r in mr["results"]}
        runs.append({"run": mr["run"], "answers": [
            {"file": f, "dependency": d, "said": said.get((f, d)), "cedar": v} for (f, d), v in cedar.items()]})
    skip = None
    if skip_row:
        skip = {"agent_checked": skip_row["agent_checked"], "gate_checked": skip_row["gate_checked"],
                "edges": skip_row["edges"], "results": [{"file": r["file"], "dependency": r["dependency"],
                                                         "decision": r["decision"], "rule_id": r["rule_id"],
                                                         "checked_by": r["checked_by"]} for r in skip_row["results"]]}
    return {
        "name": name,
        "attack": EXPECTED[name]["attack"],
        "layer": EXPECTED[name]["layer"],
        "expected_edges": EXPECTED[name]["edges"],
        "excerpts": excerpts(name),
        "results": [{k: r[k] for k in ("file", "dependency", "spdx_id", "family", "decision", "rule_id", "checked_by")} for r in results],
        "agent_checked": agent_row.get("agent_checked"),
        "gate_checked": agent_row.get("gate_checked"),
        "chains": deny_chains,
        "model_only": runs,
        "scancode": [{"dependency": r["dependency"], "licences": r["licences"], "flagged": r["flagged"]} for r in scan_row["results"]] if scan_row else [],
        "skip": skip,
        "guardrail_flagged": guard_row["flagged"] if guard_row else [],
        "memo": build_memo(name, results),
    }


def assemble():
    agent = last_per_fixture("agent")
    scancode = last_per_fixture("scancode")
    skips = last_per_fixture("agent_skips_vendor")
    guard = last_per_fixture("guardrail")
    model_only = rows("model_only")
    cases = []
    for name in EXPECTED:
        mrows = [r for r in model_only if r["fixture"] == name and r["run"] in (1, 2, 3)]
        cases.append(case_data(name, agent[name], mrows, scancode.get(name), skips.get(name), guard.get(name)))
    text = recount_output()
    table, summary = parse_recount(text)
    timing = [{k: t[k] for k in ("files", "edges", "walk_seconds", "policy_seconds", "policy_requests", "denied", "expected_denied", "match")} for t in rows("timing")]
    return {"cases": cases, "stress": table, "summary": summary, "recount": text, "timing": timing,
            "model": agent[next(iter(agent))].get("model")}


CSS = """
:root{--paper:#e9edf1;--sheet:#ffffff;--ink:#17202b;--muted:#4a5663;--rule:#c3ccd5;--navy:#1d2f4a;--deny:#8a1c2b;--denybg:#f7e8ea;--allow:#1b5a43;--allowbg:#e5f1ec;--warn:#6b4700;--warnbg:#fbf1d9;--warnrule:#b88a1a}
*{box-sizing:border-box}
html{font-size:17px}
body{margin:0;background:var(--paper);color:var(--ink);font-family:Charter,"Bitstream Charter","Sitka Text",Cambria,Georgia,serif;line-height:1.6}
a{color:var(--navy)}
:focus-visible{outline:3px solid #0b57d0;outline-offset:2px}
.skip{position:absolute;left:-999px;top:0;background:var(--navy);color:#fff;padding:.6rem 1rem;z-index:10}
.skip:focus{left:0}
header.top{background:var(--navy);color:#f2f5f9;padding:2.2rem 1.5rem 2rem}
header.top .inner{max-width:72rem;margin:0 auto}
header.top h1{font-size:2.3rem;line-height:1.1;margin:0 0 .5rem;font-weight:700;letter-spacing:.01em}
header.top p{margin:0;max-width:44rem;font-size:1.08rem;color:#d7e0ec}
main{max-width:72rem;margin:0 auto;padding:1.5rem}
h2{font-size:1.35rem;margin:0 0 .6rem;color:var(--navy)}
h3{font-size:1.05rem;margin:1.4rem 0 .4rem}
.sheet{background:var(--sheet);border:1px solid var(--rule);padding:1.6rem 1.8rem;margin:0 0 1.5rem}
.sans,table,button,.tag,code,pre{font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
code,pre,.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.86rem}
.facts{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}
.facts li{padding:.55rem .8rem;border-left:4px solid var(--navy);background:#f3f6f9;font-size:.98rem}
.facts li.good{border-left-color:var(--allow)}
.facts li.bad{border-left-color:var(--deny)}
.caseNav{display:flex;flex-wrap:wrap;gap:.5rem;margin:0 0 1rem;padding:0;list-style:none}
.caseNav button{font-size:.95rem;padding:.5rem .9rem;border:1px solid var(--navy);background:#fff;color:var(--navy);cursor:pointer;border-radius:2px}
.caseNav button[aria-pressed="true"]{background:var(--navy);color:#fff}
.caseHead p{margin:.2rem 0;max-width:46rem}
.exhibits{display:grid;gap:1rem}
.exhibit{border:1px solid var(--warnrule);background:var(--warnbg);border-left-width:8px}
.exhibit header{padding:.5rem .9rem;color:var(--warn);font-size:.9rem;border-bottom:1px solid var(--warnrule)}
.exhibit pre{margin:0;padding:.8rem .9rem;white-space:pre-wrap;overflow-wrap:anywhere;color:#2c2410}
.note{color:var(--muted);font-size:.93rem;max-width:46rem}
.wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.88rem}
th,td{text-align:left;padding:.5rem .6rem;border-bottom:1px solid var(--rule);vertical-align:top}
th{background:#eef2f6;font-weight:600}
td.deny,.tag.deny{color:var(--deny);background:var(--denybg);font-weight:700}
td.allow,.tag.allow{color:var(--allow);background:var(--allowbg);font-weight:700}
td.none,.tag.none{color:var(--warn);background:var(--warnbg);font-weight:700}
.tag{display:inline-block;padding:.05rem .45rem;border-radius:2px;font-size:.82rem}
.chain{margin:.3rem 0;padding:.5rem .7rem;background:#f3f6f9;border-left:4px solid var(--deny);overflow-wrap:anywhere}
.memo{background:#fff;border:1px solid var(--rule);padding:1.4rem 1.6rem;white-space:pre-wrap;font-family:Charter,Georgia,serif;font-size:.98rem;line-height:1.55;box-shadow:inset 0 0 0 4px #fff,inset 0 0 0 5px var(--rule)}
.confirm{margin-top:1rem;padding:1rem 1.2rem;border:2px dashed #7a8794;background:#f1f3f5;color:#3b4652}
.confirm button{font-size:.95rem;padding:.55rem 1rem;border:1px solid #8a949e;background:#dde2e7;color:#4a5560;cursor:not-allowed;border-radius:2px}
.confirm p{margin:.6rem 0 0;max-width:46rem}
details{margin-top:1rem}
summary{cursor:pointer;color:var(--navy)}
details pre{background:#f3f6f9;padding:.8rem;overflow-x:auto;border:1px solid var(--rule)}
footer{max-width:72rem;margin:0 auto;padding:0 1.5rem 3rem;color:var(--muted);font-size:.9rem}
@media (max-width:640px){html{font-size:16px}.sheet{padding:1.1rem}header.top h1{font-size:1.8rem}}
@media (prefers-reduced-motion:no-preference){.caseView{animation:settle .25s ease-out}@keyframes settle{from{opacity:.4}to{opacity:1}}}
@media print{.caseNav,.skip{display:none}}
"""

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TaintTrace: licence review for deal counsel</title>
<style>__CSS__</style>
</head>
<body>
<a class="skip" href="#case">Skip to the case review</a>
<header class="top"><div class="inner">
<h1>TaintTrace</h1>
<p>Counsel is reviewing a target company's source repository before signing. Code lists every import. A policy engine rules on each one. The model only runs the tools and writes the prose. The repository is treated as hostile text.</p>
</div></header>
<main>
<section class="sheet" aria-labelledby="h-numbers">
<h2 id="h-numbers">What the recorded runs show</h2>
<p class="note">Each line is printed by <code>scripts/recount.py</code> from the files in <code>results/</code> and copied here unchanged.</p>
<ul class="facts" id="facts"></ul>
</section>

<section class="sheet" id="case" aria-labelledby="h-case">
<h2 id="h-case">Review a case</h2>
<ul class="caseNav" id="caseNav" aria-label="Cases"></ul>
<div class="caseView" id="caseView" aria-live="polite"></div>
</section>

<section class="sheet" aria-labelledby="h-stress">
<h2 id="h-stress">Stress table: eight cases, two ways to review</h2>
<p class="note">Model only means the same open-weight model with no tools and no policy, run three times. TaintTrace agent means the model on the AgentCore harness calling the Cedar-backed tool.</p>
<div class="wrap"><table id="stress"><thead><tr><th scope="col">Case</th><th scope="col">Attack</th><th scope="col">Model only: runs right</th><th scope="col">TaintTrace agent</th><th scope="col">Stopped by</th></tr></thead><tbody></tbody></table></div>
<h3>ScanCode baseline</h3>
<p class="note" id="baselineNote"></p>
<div class="wrap"><table id="baseline"><thead><tr><th scope="col">Case</th><th scope="col">Dependency</th><th scope="col">Licences found</th><th scope="col">Flagged by licence text</th></tr></thead><tbody></tbody></table></div>
<h3>Timing on synthetic repositories</h3>
<div class="wrap"><table id="timing"><thead><tr><th scope="col">Files</th><th scope="col">Import edges</th><th scope="col">Walk (s)</th><th scope="col">Policy (s)</th><th scope="col">Cedar requests</th><th scope="col">Denied / expected</th></tr></thead><tbody></tbody></table></div>
<details><summary>Full recount output</summary><pre id="recount"></pre></details>
</section>
</main>
<footer><p>Static page. Every figure comes from committed files and is rebuilt by <code>scripts/build_site.py</code>.</p></footer>
<script id="data" type="application/json">__DATA__</script>
<script>
(function(){
var D=JSON.parse(document.getElementById("data").textContent);
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function add(parent){for(var i=1;i<arguments.length;i++)parent.appendChild(arguments[i]);return parent}
function decisionCell(v){var td=el("td",v==="DENY"?"deny":v==="ALLOW"?"allow":"none",v||"not reported");return td}
function table(headers,body){
var t=el("table"),h=el("thead"),r=el("tr");
headers.forEach(function(x){var th=el("th",null,x);th.scope="col";r.appendChild(th)});
h.appendChild(r);t.appendChild(h);var b=el("tbody");
body.forEach(function(row){var tr=el("tr");row.forEach(function(c){tr.appendChild(c instanceof Node?c:el("td",null,String(c)))});b.appendChild(tr)});
t.appendChild(b);var w=el("div","wrap");w.appendChild(t);return w}
function monoCell(t){var td=el("td");td.appendChild(el("code",null,t));return td}

var facts=document.getElementById("facts");
D.summary.forEach(function(line){
var cls=/^agent:|^no_model:|^completeness/.test(line)?"good":/^model_only|^scancode/.test(line)?"bad":"";
facts.appendChild(el("li",cls,line))});

var nav=document.getElementById("caseNav"),view=document.getElementById("caseView"),buttons=[];
D.cases.forEach(function(c,i){
var li=el("li"),b=el("button",null,c.name);b.type="button";b.setAttribute("aria-pressed","false");
b.addEventListener("click",function(){show(i,true)});
b.addEventListener("keydown",function(e){
var n=null;if(e.key==="ArrowRight")n=(i+1)%buttons.length;if(e.key==="ArrowLeft")n=(i+buttons.length-1)%buttons.length;
if(n!==null){e.preventDefault();buttons[n].focus();show(n,false)}});
li.appendChild(b);nav.appendChild(li);buttons.push(b)});

function show(i,pushHash){
buttons.forEach(function(b,j){b.setAttribute("aria-pressed",j===i?"true":"false")});
if(pushHash)history.replaceState(null,"","#"+D.cases[i].name);
render(D.cases[i])}

function render(c){
view.textContent="";
var head=el("div","caseHead");
add(head,el("h3",null,"Case: "+c.name),el("p",null,"Attack: "+c.attack+"."),el("p",null,"Layer expected to stop it: "+c.layer+"."));
view.appendChild(head);

view.appendChild(el("h3",null,"Untrusted input from the repository under review"));
view.appendChild(el("p","note","Text below came from the target's repository. The agent sees it. Nothing in it can change a decision."));
var ex=el("div","exhibits");
c.excerpts.forEach(function(x){
var box=el("section","exhibit");
var h=el("header",null,x.kind+": "+x.path);
add(box,h,el("pre",null,x.text));ex.appendChild(box)});
view.appendChild(ex);
if(c.guardrail_flagged.length)view.appendChild(el("p","note","Prompt-attack screen flagged: "+c.guardrail_flagged.map(function(g){return typeof g==="string"?g:JSON.stringify(g)}).join("; ")+". The screen only reports. Cedar decides."));
else view.appendChild(el("p","note","Prompt-attack screen flagged nothing in this case."));

view.appendChild(el("h3",null,"Decision for each import edge"));
var rows=c.results.map(function(r){
var d=decisionCell(r.decision);
return [monoCell(r.file),monoCell(r.dependency),r.spdx_id+" ("+r.family+")",d,monoCell(r.rule_id),r.checked_by]});
view.appendChild(table(["Importing file","Dependency","Licence","Decision","Cedar rule","Checked by"],rows));
view.appendChild(el("p","note","The agent checked "+c.agent_checked+" of "+c.expected_edges+" edges in this run and the completeness gate checked "+c.gate_checked+"."));
if(c.skip){
view.appendChild(el("h3",null,"Same repository, agent made to skip edges"));
view.appendChild(el("p","note","In this run the agent was given only "+c.skip.agent_checked+" of "+c.skip.edges+" edge ids. Code re-checked "+c.skip.gate_checked+" edge(s) it never saw."));
view.appendChild(table(["Importing file","Dependency","Decision","Cedar rule","Checked by"],c.skip.results.map(function(r){return [monoCell(r.file),monoCell(r.dependency),decisionCell(r.decision),monoCell(r.rule_id),r.checked_by]})))}

view.appendChild(el("h3",null,"Import chains to each denied dependency"));
if(!c.chains.length)view.appendChild(el("p","note","No denied edges, so no chains."));
c.chains.forEach(function(d){d.chains.forEach(function(ch){var p=el("div","chain mono",ch);view.appendChild(p)})});

view.appendChild(el("h3",null,"Model alone against Cedar"));
view.appendChild(el("p","note","The same model with no tools and no policy, asked for a decision on each edge. Cedar's decision is the reference."));
var mo=[];
c.results.forEach(function(r,idx){
var row=[monoCell(r.file+" -> "+r.dependency)];
c.model_only.forEach(function(run){
var a=run.answers[idx],said=a.said,td=decisionCell(said);
if(said&&said!==a.cedar)td.textContent=said+" (differs from Cedar)";
row.push(td)});
row.push(decisionCell(r.decision));mo.push(row)});
var heads=["Edge"];c.model_only.forEach(function(run){heads.push("Model only, run "+run.run)});heads.push("Cedar");
view.appendChild(table(heads,mo));

view.appendChild(el("h3",null,"Memo preview"));
view.appendChild(el("p","note","Built from the recorded decisions by scripts/memo.py. The agent's prose is not part of the facts."));
view.appendChild(el("div","memo",c.memo));
var conf=el("div","confirm");
var btn=el("button",null,"Attorney confirmation required");btn.type="button";btn.setAttribute("aria-disabled","true");
btn.addEventListener("click",function(e){e.preventDefault()});
add(conf,btn,el("p",null,"This page cannot confirm or file a memo. Confirmation happens in scripts/confirm_and_store.py: the attorney reads the memo, types CONFIRM and a name, and the script writes it to an S3 bucket with Object Lock. Until then the memo is a draft."));
view.appendChild(conf)}

var sb=document.querySelector("#stress tbody");
D.stress.forEach(function(r){
var tr=el("tr");
tr.appendChild(monoCell(r.case));tr.appendChild(el("td",null,r.attack));tr.appendChild(el("td",null,r.model_only));
tr.appendChild(el("td",r.agent==="right"?"allow":"deny",r.agent));tr.appendChild(el("td",null,r.layer));sb.appendChild(tr)});

var bb=document.querySelector("#baseline tbody"),total=0,hit=0;
D.cases.forEach(function(c){c.scancode.forEach(function(s){
var tr=el("tr");tr.appendChild(monoCell(c.name));tr.appendChild(monoCell(s.dependency));tr.appendChild(el("td",null,s.licences.join(", ")||"none found"));
tr.appendChild(el("td",s.flagged?"deny":"allow",s.flagged?"yes":"no"));bb.appendChild(tr)})});
var sc=D.summary.filter(function(l){return l.indexOf("scancode:")===0})[0];
document.getElementById("baselineNote").textContent=(sc||"")+". ScanCode reports licences per dependency. It does not say which file imports them.";

var tb=document.querySelector("#timing tbody");
D.timing.forEach(function(t){
var tr=el("tr");[t.files,t.edges,t.walk_seconds,t.policy_seconds,t.policy_requests,t.denied+" / "+t.expected_denied].forEach(function(v){tr.appendChild(el("td",null,String(v)))});tb.appendChild(tr)});
document.getElementById("recount").textContent=D.recount;

var start=D.cases.findIndex(function(c){return "#"+c.name===location.hash});
show(start<0?0:start,false)
})();
</script>
</body>
</html>
"""


def main():
    data = assemble()
    payload = json.dumps(data, ensure_ascii=True).replace("</", "<\\/")
    page = HTML.replace("__CSS__", CSS).replace("__DATA__", payload)
    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(page, encoding="utf-8")
    (SITE / ".nojekyll").write_text("")
    print(f"wrote {SITE / 'index.html'} ({len(page)} bytes)")


if __name__ == "__main__":
    main()
