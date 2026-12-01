import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from policy_lib import POLICY_EXPECTED, POLICY_FIXTURES, policy_case_exact
from scan_no_model import scan


def run_case(case):
    row = scan(case, root=POLICY_FIXTURES, context=POLICY_EXPECTED[case]["context"])
    row["mode"] = "policy"
    row["exact"] = policy_case_exact(row)
    return row


if __name__ == "__main__":
    out = ROOT / "results" / "policy.jsonl"
    for case in sys.argv[1:] or POLICY_EXPECTED:
        row = run_case(case)
        print(case, "exact" if row["exact"] else "WRONG",
              [(r["file"], r["dependency"], r["decision"], r["rule_id"]) for r in row["results"]])
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
