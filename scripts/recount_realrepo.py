import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
REVISION = "spdx-expressions"
FIRST_RUN_WITH_FIXES_EPOCH = 1796117300


def rows(name):
    path = ROOT / "results" / name
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def last_by(all_rows, key):
    found = {}
    for row in all_rows:
        found[key(row)] = row
    return found


def walker_rows(scans, repo):
    walkers = [r for r in scans if r["mode"] == "walker_cedar" and r["repo"] == repo]
    fixed = lambda r: r.get("walker_revision") == REVISION or int(r["scan_id"].rsplit("-", 1)[1]) >= FIRST_RUN_WITH_FIXES_EPOCH
    after = [r for r in walkers if fixed(r)]
    before = [r for r in walkers if not fixed(r)]
    return (before[-1] if before else None), (after[-1] if after else (walkers[-1] if walkers else None))


def tainted_summary(w):
    tainted = w["tainted"]
    named = [t for t in tainted if t["rule_id"] != "NO_MATCH_DEFAULT_DENY"]
    multi = [t for t in tainted if t["multi_hop"]]
    return (f"{w['decisions'].get('ALLOW', 0)} ALLOW, {w['decisions'].get('DENY', 0)} DENY, rules {w['rules']}; "
            f"tainted edges {len(tainted)} across {len({t['dependency'] for t in tainted})} dependencies, "
            f"{len(named)} with a named rule, {len(multi)} with an import chain of two or more hops")


def hand_check_line(checks, repo, run):
    mine = list(last_by([c for c in checks if c["repo"] == repo and c.get("run", "first") == run],
                        lambda c: c["dependency"]).values())
    if not mine:
        return None
    counts = collections.Counter(c["verdict"] for c in mine)
    read = sum(c["how"] == "read" for c in mine)
    verdicts = ", ".join(f"{n} {v.replace('_', ' ')}" for v, n in sorted(counts.items()))
    return f"hand check ({run}): {len(mine)} dependencies, {read} read individually, {len(mine) - read} by grep sweep; {verdicts}"


def report():
    scans = rows("real_repo.jsonl")
    checks = rows("real_repo_hand_check.jsonl")
    scancodes = last_by([r for r in scans if r["mode"] == "scancode"], lambda r: r["repo"])
    for repo in sorted({r["repo"] for r in scans if r["mode"] == "walker_cedar"}):
        before, after = walker_rows(scans, repo)
        print()
        print(f"real repo {repo} at {after['sha']} ({after['url']})")
        print(f"walker: {after['files_scanned']} python files, {after['regex_fallbacks']} read by regex after a parse error, "
              f"{after['edges']} edges {after['edges_by_source']}")
        if before:
            print(f"before expression and header fixes: {tainted_summary(before)}")
        print(f"{'after' if before else 'result'}: {tainted_summary(after)}")
        shown = {}
        for t in after["tainted"]:
            shown.setdefault(t["dependency"], []).append(t)
        for dep, items in sorted(shown.items())[:12]:
            longest = max((c for t in items for c in t["chains"]), key=len, default=[])
            print(f"  {dep}: {len(items)} edges, {items[0]['spdx_id']}, {items[0]['rule_id']}, chain {' -> '.join(longest)}")
        if len(shown) > 12:
            print(f"  ... and {len(shown) - 12} more dependencies")
        sc = scancodes.get(repo)
        if sc:
            places = sorted({h["path"].split("/")[1] if h["path"].startswith("lib/") else h["path"] for h in sc["copyleft_hits"]})
            print(f"scancode: {sc['files_scanned']} files, {sc['files_with_licence_detection']} with a licence detection, "
                  f"{len(sc['copyleft_hits'])} copyleft hits in {len(places)} locations ({', '.join(places[:6])}), "
                  f"{sc['chains']} import chains named, {sc['seconds']} s")
        for run in ("first", "after-fix"):
            line = hand_check_line(checks, repo, run)
            if line:
                print(line)


if __name__ == "__main__":
    report()
