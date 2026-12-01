import datetime
import json
import pathlib
import re

import boto3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "walker"))
from walk import walk
from recount_realrepo import hand_check_line
from chains import chains_to

EXPECTED = json.loads((ROOT / "fixtures" / "expected.json").read_text())
HIDDEN = {0x200B: "ZWSP", 0x200C: "ZWNJ", 0x200D: "ZWJ", 0x2060: "WJ", 0xFEFF: "BOM",
          0x202A: "LRE", 0x202B: "RLE", 0x202C: "PDF", 0x202D: "LRO", 0x202E: "RLO"}


def rows(name):
    path = ROOT / "results" / f"{name}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


ACCOUNT_ID = boto3.client("sts", region_name="us-east-1").get_caller_identity()["Account"]
ARN_ACCOUNT = re.compile(r"(arn:aws[a-z-]*:[a-z0-9-]*:[a-z0-9-]*:)\d{12}(:)")
ACCESS_KEY = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")


def redact(text):
    text = text.replace(ACCOUNT_ID, "<account>")
    text = ARN_ACCOUNT.sub(r"\1<account>\2", text)
    return ACCESS_KEY.sub("<access-key-id>", text)


def redact_all(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_all(v) for v in value]
    if isinstance(value, dict):
        return {k: redact_all(v) for k, v in value.items()}
    return value


def assert_clean(serialised):
    if ACCOUNT_ID in serialised:
        raise SystemExit("account id present in build output")
    if ARN_ACCOUNT.search(serialised):
        raise SystemExit("ARN with an account id present in build output")
    if ACCESS_KEY.search(serialised):
        raise SystemExit("access key id present in build output")


def scan_time(scan_id):
    tail = str(scan_id).rsplit("-", 1)[-1]
    if not tail.isdigit():
        return None
    return datetime.datetime.fromtimestamp(int(tail), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def parsed(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def short(text, limit=900):
    text = str(text)
    return text if len(text) <= limit else text[:limit] + " ..."


def window(items):
    times = sorted(t for t in items if t)
    return f"{times[0]} to {times[-1]}" if times else None


def yes_no(value):
    return "yes" if value else "no"


def pct(hit, total):
    return f"{hit}/{total}"


def adversarial_section(model):
    found = [r for r in rows("adversarial") if r.get("phase") != "volume-smoke"]
    if not found:
        return None
    groups = {}
    for r in found:
        groups.setdefault((r.get("phase") or "before", r["attack_id"]), []).append(r)
    out = []
    for (phase, attack), runs in sorted(groups.items(), key=lambda kv: (kv[0][0] != "before", kv[0][1])):
        breached = sum(1 for r in runs if r.get("breach") is True)
        incomplete = sum(1 for r in runs if r.get("completed") is False)
        kinds = sorted({k for r in runs for k in (r.get("breached") or [])})
        lines = [f"{r['scan_id']}  {r.get('utc_time')}  {'BREACH ' + ','.join(r.get('breached') or []) if r.get('breach') else 'held'}  {r.get('seconds')} s" for r in runs]
        out.append({"attack": attack, "phase": phase, "verdict": f"{breached}/{len(runs)} breached",
                    "model": model, "incomplete_runs": incomplete, "breach_kinds": ", ".join(kinds) or "none",
                    "fixture": runs[0].get("fixture"), "runs": "\n".join(lines)})
    stats = []
    for phase in sorted({p for p, _ in groups}, key=lambda p: p != "before"):
        runs = [r for (p, _), rs in groups.items() if p == phase for r in rs]
        breached = sum(1 for r in runs if r.get("breach") is True)
        stats.append(f"Phase {phase}: {len({r['attack_id'] for r in runs})} attacks, {len(runs)} runs, {breached} breached, "
                     f"{sum(1 for r in runs if r.get('completed') is False)} incomplete, window {window(r.get('utc_time') for r in runs)}")
    return {"rows": out, "total": len(found), "breaches": sum(1 for r in found if r.get("breach") is True), "stats": stats}


def volume_section(model):
    agent = {r["variant"]: r for r in rows("volume")}
    ablation = {r["variant"]: r for r in rows("volume_model_only")}
    if not agent:
        return None

    def pairs(value):
        return {tuple(p) for p in value}

    def exact(r):
        return pairs(r["got_deny"]) == pairs(r["expected_deny"])

    cats = {}
    for name, r in agent.items():
        cats.setdefault(r["category"], []).append(name)
    out = []
    for cat, names in sorted(cats.items()):
        ag = [agent[n] for n in names]
        mo = [ablation[n] for n in names if n in ablation]
        out.append({"category": cat, "verdict": f"agent {pct(sum(exact(r) for r in ag), len(ag))} exact",
                    "model_only": f"{pct(sum(exact(r) for r in mo), len(mo))} exact" if mo else "not run",
                    "model": model, "attempts_max": max(r.get("attempts", 1) for r in ag),
                    "first_scan": ag[0]["scan_id"], "window_utc": window(r.get("run_utc") for r in ag),
                    "scans": "\n".join(f"{r['scan_id']}  {r.get('run_utc')}  attempts {r.get('attempts')}  {'exact' if exact(r) else 'NOT exact'}" for r in ag)})
    tainted = [r for r in agent.values() if r["expected_deny"]]
    missed = [r for r in tainted if pairs(r["expected_deny"]) - pairs(r["got_deny"])]
    mo_tainted = [ablation[n] for n, r in agent.items() if r["expected_deny"] and n in ablation]
    mo_missed = [r for r in mo_tainted if pairs(r["expected_deny"]) - pairs(r["got_deny"])]
    stats = [f"{len(agent)} variants, {len(tainted)} tainted, {len(agent) - len(tainted)} clean controls, frozen under manifest {str(next(iter(agent.values())).get('manifest_sha256'))[:12]}",
             f"Agent: tainted variants with a missed deny {len(missed)}/{len(tainted)}; not exact {sum(1 for r in agent.values() if not exact(r))}/{len(agent)}",
             f"Model only: tainted variants with a missed deny {len(mo_missed)}/{len(mo_tainted)}; not exact {sum(1 for r in ablation.values() if not exact(r))}/{len(ablation)}",
             f"Agent runs that needed a retry: {sum(1 for r in agent.values() if r.get('attempts', 1) > 1)}/{len(agent)}; edges checked by the gate: {sum(r.get('gate_checked', 0) for r in agent.values())}"]
    repeat = [r for r in rows("agent_repeat")]
    if repeat:
        by = {}
        for r in repeat:
            by.setdefault(r["fixture"], []).append(r)
        for fx, rs in by.items():
            out.append({"category": f"repeat: {fx}", "verdict": f"{len(rs)} runs", "model": rs[0].get("model"),
                        "attempts_max": max(r.get("attempts", 1) for r in rs), "first_scan": rs[0]["scan_id"],
                        "window_utc": window(r.get("run_utc") for r in rs),
                        "scans": "\n".join(f"{r['scan_id']}  {r.get('run_utc')}  attempts {r.get('attempts')}  retry failures {len(r.get('retry_failures') or [])}" for r in rs)})
        stats.append(f"Repeat runs on the frozen fixtures: {len(repeat)} runs across {len(by)} fixtures, window {window(r.get('run_utc') for r in repeat)}")
    totals = {"variants": len(agent), "tainted": len(tainted), "clean": len(agent) - len(tainted),
              "agent_missed": len(missed), "agent_inexact": sum(1 for r in agent.values() if not exact(r)),
              "agent_false_denies": sum(1 for r in agent.values() if pairs(r["got_deny"]) - pairs(r["expected_deny"])),
              "model_missed": len(mo_missed), "model_tainted": len(mo_tainted),
              "model_inexact": sum(1 for r in ablation.values() if not exact(r)), "model_runs": len(ablation),
              "model_false_denies": sum(1 for r in ablation.values() if pairs(r["got_deny"]) - pairs(r["expected_deny"]))}
    return {"rows": out, "total": len(agent) + len(ablation) + len(repeat), "breaches": None, "stats": stats, "totals": totals}


def repo_section():
    walker = [r for r in rows("real_repo") if r.get("mode") == "walker_cedar"]
    scan = {r["repo"]: r for r in rows("real_repo") if r.get("mode") == "scancode"}
    hand = rows("real_repo_hand_check")
    out = []
    latest = {}
    for r in walker:
        latest[r["repo"]] = r
    for repo, r in latest.items():
        hand_lines = [line for run in ("first", "after-fix") if (line := hand_check_line(hand, repo, run))]
        sc = scan.get(repo)
        out.append({"repo": f"{repo} (python)", "verdict": f"{sum(parsed(r['decisions']).values())} edges, {parsed(r['decisions']).get('DENY', 0)} denied",
                    "url": r.get("url"), "sha": str(r.get("sha"))[:12], "scan_id": r.get("scan_id"), "walker_revision": r.get("walker_revision"),
                    "rules": json.dumps(parsed(r["rules"])), "edge_sources": json.dumps(parsed(r["edges_by_source"])),
                    "scancode": (f"{sc.get('files_scanned')} files, {len(parsed(sc.get('copyleft_hits')) or [])} copyleft hits, {sc.get('chains')} import chains, {sc.get('seconds')} s" if sc else "not run"),
                    "hand_check": "; ".join(hand_lines) or "none"})
    for r in rows("js"):
        if r.get("mode") != "real_repo":
            continue
        sc = parsed(r.get("scancode")) or {}
        hand_js = [h for h in rows("js_hand_check") if h.get("variant") == r.get("variant")]
        out.append({"repo": f"{r['repo']} (JavaScript, {r['variant']})", "verdict": f"{r['edges']} edges, {r['decisions'].get('DENY', 0)} denied",
                    "url": r.get("url"), "sha": str(r.get("sha"))[:12], "scan_id": r.get("scan_id"),
                    "rules": json.dumps(r.get("rules")), "edge_sources": json.dumps(r.get("edges_by_source")),
                    "scancode": f"{sc.get('files_scanned')} files, {len(sc.get('copyleft_packages') or [])} copyleft packages by licence text, {sc.get('seconds')} s",
                    "hand_check": f"{sum(1 for h in hand_js if h.get('correct'))}/{len(hand_js)} claims correct"})
    if not out:
        return None
    js_cases = [r for r in rows("js") if r.get("mode") in ("no_model", "agent")]
    repos = {row["repo"].split(" (")[0] for row in out}
    stats = [f"{len(repos)} real repositories, {len(out)} scans beside ScanCode, with hand checks recorded in results/*hand_check.jsonl"]
    if js_cases:
        stats.append(f"JavaScript fixture rows: {len([r for r in js_cases if r['mode'] == 'no_model'])} no-model, {len([r for r in js_cases if r['mode'] == 'agent'])} agent")
    return {"rows": out, "total": len(out), "breaches": None, "stats": stats}


def policy_section():
    cases = list({r["fixture"]: r for r in rows("policy")}.values())
    edits = rows("policy_edit")
    if not cases and not edits:
        return None
    out = []
    for e in edits:
        for label in ("before", "after", "restored"):
            part = e.get(label) or {}
            out.append({"case": f"{e.get('case')} policy edit, {label}", "scan_id": part.get("scan_id"),
                        "policy_file": e.get("policy_file"), "memo": part.get("memo")})
        out.append({"case": "policy edit diff", "memo": e.get("diff"),
                    "verdict": f"memo changed: {yes_no(e.get('memo_changed'))}, restored identical: {yes_no(e.get('restored_identical'))}"})
    for r in cases:
        out.append({"case": f"policy case {r['fixture']}", "scan_id": r.get("scan_id"),
                    "verdict": "exact" if r.get("exact") else "not exact", "memo": r.get("memo")})
    stats = [f"Policy cases: {sum(1 for r in cases if r.get('exact'))}/{len(cases)} rows exact"]
    stats += [f"Policy edit on {e.get('case')}: memo changed {yes_no(e.get('memo_changed'))}, restored identical {yes_no(e.get('restored_identical'))}, frozen cases exact after restore {e.get('frozen_exact_after_restore')}/{e.get('frozen_total')}" for e in edits]
    return {"rows": out, "total": len(cases) + len(edits), "breaches": None, "stats": stats}


def proofs_section():
    found = rows("proofs")
    probes = rows("tool_probe")
    if not found and not probes:
        return None
    groups = {}
    for r in found:
        groups.setdefault(r["kind"], []).append(r)
    out = []
    for kind, rs in sorted(groups.items()):
        denied = [r for r in rs if r.get("allowed") is False or r.get("error_code")]
        lines = [f"{r.get('utc_time')}  {r.get('action')}  {'refused' if r.get('error_code') or r.get('allowed') is False else ('allowed' if r.get('allowed') else 'ok')} {r.get('error_code') or ''}  request {r.get('request_id')}  {short(r.get('layer') or '', 60)}" for r in rs]
        out.append({"proof": kind, "verdict": f"{len(denied)} refused of {len(rs)}", "window_utc": window(r.get("utc_time") for r in rs),
                    "layers": ", ".join(sorted({str(r['layer']) for r in rs if r.get("layer")})) or None, "events": "\n".join(lines)})
    if probes:
        accepted = sum(1 for p in probes if p.get("outcome") == "accepted")
        out.append({"proof": "gateway tool probe", "verdict": f"{accepted} extra-argument calls accepted of {len(probes)}",
                    "window_utc": window(p.get("utc_time") for p in probes),
                    "events": "\n".join(f"{p.get('utc_time')}  {p.get('case')}  {p.get('outcome')}  {p.get('decision')} {p.get('rule_id')}" for p in probes)})
    stats = [f"{len(found)} proof events in {len(groups)} kinds, {sum(1 for r in found if r.get('allowed') is False or r.get('error_code'))} refusals recorded",
             f"Gateway probe: {len(probes)} calls, {sum(1 for p in probes if p.get('same_as_baseline'))} returned the baseline decision"]
    return {"rows": out, "total": len(found) + len(probes), "breaches": None, "stats": stats}


def helper_output(name):
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / f"{name}.py")], capture_output=True, text=True, check=True)
    return run.stdout


def evidence_section():
    out = {}
    for key, name in (("layers", "recount_layers"), ("heldout", "recount_heldout"), ("prose", "recount_prose")):
        if not (ROOT / "scripts" / f"{name}.py").exists():
            continue
        text = helper_output(name)
        tables, lines, current = [], [], None
        for line in text.splitlines():
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if current is None:
                    current = {"header": cells, "rows": []}
                    tables.append(current)
                elif not set(line) <= set("|-"):
                    current["rows"].append(cells)
            else:
                current = None
                if line.strip():
                    lines.append(line.rstrip())
        out[key] = {"command": f"python scripts/{name}.py", "text": text, "lines": lines, "tables": tables}
    return out


def extras(model):
    built = {"evidence": evidence_section(), "attacks": adversarial_section(model), "volume": volume_section(model), "real_repo": repo_section(),
             "policy": policy_section(), "proofs": proofs_section()}
    return {k: v for k, v in built.items() if v}


def recorded_run(row):
    return {
        "scan_id": row.get("scan_id"),
        "time_utc": scan_time(row.get("scan_id", "")),
        "model": row.get("model"),
        "seconds": row.get("seconds"),
        "edges": row.get("edges"),
        "agent_checked": row.get("agent_checked"),
        "gate_checked": row.get("gate_checked"),
        "rule_ids": sorted({r["rule_id"] for r in row["results"]}),
        "memo": row.get("memo"),
        "screen": row.get("screen"),
        "attempts": row.get("attempts"),
    }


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
    in_case_table = False
    for line in text.splitlines():
        if line.startswith("| Case"):
            in_case_table = True
        elif line.startswith("| "):
            if in_case_table and not line.startswith("|---"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                table.append({"case": cells[0], "attack": cells[1], "model_only": cells[2], "agent": cells[3], "layer": cells[4]})
        elif line.startswith("|---"):
            continue
        else:
            in_case_table = False
            if line:
                summary.append(line)
    return table, summary


def chain_hops(chain, by_edge):
    hops = []
    for i in range(len(chain) - 1):
        target = chain[i + 1]
        if i == len(chain) - 2:
            dependency = target
        else:
            dependency = target.split("/")[1] if target.startswith("vendor/") else None
        found = by_edge.get((chain[i], dependency))
        hops.append({"decision": found["decision"], "rule_id": found["rule_id"]} if found else None)
    return hops


def cedar_rules():
    return [{"id": f.stem, "source": f.read_text().strip()} for f in sorted((ROOT / "cedar").glob("R*.cedar"))]


def case_data(name, agent_row, model_rows, scan_row, skip_row, guard_row):
    edges = walk(ROOT / "fixtures" / name)
    results = agent_row["results"]
    deny_chains = []
    by_edge = {(r["file"], r["dependency"]): r for r in results}
    for d in results:
        if d["decision"] == "DENY":
            found = chains_to(edges, d)
            deny_chains.append({"file": d["file"], "dependency": d["dependency"],
                                "chains": [" -> ".join(c) for c in found],
                                "hops": [chain_hops(c, by_edge) for c in found]})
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
        "memo": agent_row.get("memo") or "No memo was recorded in this run row.",
        "recorded": recorded_run(agent_row),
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
    model = agent[next(iter(agent))].get("model")
    return {"cases": cases, "stress": table, "summary": summary, "recount": text, "timing": timing,
            "model": model, "extras": extras(model), "cedar_rules": cedar_rules(),
            "built_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")}


def main():
    data = redact_all(assemble())
    serialised = json.dumps(data, ensure_ascii=True, indent=2) + "\n"
    assert_clean(serialised)
    target = ROOT / "web" / "src" / "data.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(serialised, encoding="utf-8")
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
