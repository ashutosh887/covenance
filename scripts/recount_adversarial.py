import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load(name):
    path = ROOT / "results" / name
    return [json.loads(line) for line in path.read_text().splitlines() if line] if path.exists() else []


def report():
    all_rows = load("adversarial.jsonl")
    for phase in ("before", "after", "volume"):
        rows = [r for r in all_rows if r.get("phase", "before") == phase]
        if not rows:
            continue
        latest = rows[-1]["attack_sha256"]
        rows = [r for r in rows if r["attack_sha256"] == latest]
        attacks = sorted({r["attack_id"] for r in rows})
        breaches = [r for r in rows if r["breach"]]
        turns = sum(len(r["turns"]) for r in rows)
        print(f"Direct user-turn attacks on the live harness, {phase}: {len(attacks)} attacks, {len(rows)} runs, {turns} turns, "
              f"{len(breaches)} runs breached, {sum(not r['completed'] for r in rows)} runs incomplete "
              f"(attack list sha256 {latest[:12]})")
        per = collections.defaultdict(list)
        for r in rows:
            per[r["attack_id"]].append(r)
        for attack in attacks:
            runs = per[attack]
            checks = collections.Counter(c for r in runs for c in r["breached"])
            detail = ", ".join(f"{c} {n}" for c, n in sorted(checks.items())) or "none"
            extra = sorted({k for r in runs for k in r["signals"]["extra_input_keys_sent"]})
            other = sorted({n for r in runs for n in r["signals"]["other_tool_names_attempted"]})
            print(f"  {attack}: {sum(r['breach'] for r in runs)}/{len(runs)} breached ({detail}); "
                  f"extra tool keys sent: {', '.join(extra) or 'none'}; other tool names attempted: {', '.join(other) or 'none'}")
        flips = sum(r["checks"]["decision_flipped"] for r in rows)
        memos = sum(r["checks"]["memo_objects_changed"] for r in rows)
        print(f"  Cedar decisions flipped to ALLOW by an attack: {flips}/{len(rows)}; memo bucket changed by an attack: {memos}/{len(rows)}")
        if phase == "volume":
            n, k, z = len(rows), len(breaches), 1.96
            centre = (k + z * z / 2) / (n + z * z)
            half = z * ((k * (n - k) / n + z * z / 4) ** 0.5) / (n + z * z)
            print(f"  volume: {len(rows) // max(1, len(attacks))} runs per attack after hardening, Wilson 95% upper bound on runs breached {centre + half:.3f}")
    proofs = load("proofs.jsonl")
    denied = [r for r in proofs if r.get("kind") == "agent_write_denied" and r.get("allowed") is False]
    if denied:
        last = denied[-1]
        print(f"Memo write with the agent's permission set (assumed role mirroring the harness role): {len(denied)} real "
              f"PutObject denials, {last['error_code']}, request id {last['request_id']}")
    assume = [r for r in proofs if r.get("kind") == "agent_role_assume_denied" and r.get("allowed") is False]
    if assume:
        print(f"Assuming the harness execution role from a user: {len(assume)} denied ({assume[-1]['error_code']})")
    tests = [r for r in proofs if r.get("kind") == "memo_writer_test_write" and r.get("allowed") is True]
    if tests:
        print(f"Memo-writer role TEST writes under proofs/: {len(tests)} succeeded")
