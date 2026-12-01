import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from policy_lib import POLICY_EXPECTED, load_rows, policy_case_exact


def report():
    rows = {r["fixture"]: r for r in load_rows("policy")}
    if rows:
        exact = [c for c in POLICY_EXPECTED if c in rows and policy_case_exact(rows[c])]
        print(f"policy cases: {len(exact)}/{len(POLICY_EXPECTED)} exact "
              f"({', '.join(exact)}), {sum(len(POLICY_EXPECTED[c]['decisions']) for c in exact)} edge decisions with expected rule ids")
    agent = [r for r in load_rows("agent") if r.get("memo")]
    if agent:
        fixtures = {r["fixture"]: r for r in agent}
        print(f"agent memos built server-side: {len(fixtures)} fixtures, "
              f"{sum('Prompt-attack screen:' in r['memo'] for r in fixtures.values())} include the screen line")
    for r in load_rows("policy_edit"):
        print(f"policy edit ({r['policy_file']}, case {r['case']}): memo changed {r['memo_changed']}, "
              f"before {[d[1:] for d in r['before']['decisions']]}, after {[d[1:] for d in r['after']['decisions']]}, "
              f"restored matches before {r['restored_identical']}, "
              f"frozen cases exact after restore {r['frozen_exact_after_restore']}/{r['frozen_total']}")
