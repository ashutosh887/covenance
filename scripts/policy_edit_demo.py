import difflib
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from policy_lib import FROZEN_EXPECTED, POLICY_EXPECTED, POLICY_FIXTURES, frozen_case_exact
from push_policy import push
from scan_no_model import scan

POLICY_FILE = ROOT / "cedar" / "R2-strong-copyleft-deny.cedar"
CASE = "internal"
OLD = '  context.distribution == "distributed" &&\n'
NEW = ""


def run_case():
    return scan(CASE, root=POLICY_FIXTURES, context=POLICY_EXPECTED[CASE]["context"])


def summary(row):
    return {"scan_id": row["scan_id"], "memo": row["memo"],
            "decisions": [[r["file"], r["dependency"], r["decision"], r["rule_id"]] for r in row["results"]]}


def settle(previous_memo):
    for attempt in range(1, 6):
        time.sleep(3)
        row = run_case()
        if row["memo"] != previous_memo:
            return row, attempt
    return row, attempt


if __name__ == "__main__":
    original = POLICY_FILE.read_text()
    assert OLD in original
    edited = original.replace(OLD, NEW)
    diff = "".join(difflib.unified_diff(original.splitlines(True), edited.splitlines(True),
                                        f"cedar/{POLICY_FILE.name} (before)", f"cedar/{POLICY_FILE.name} (after)"))
    push()
    before = run_case()
    try:
        POLICY_FILE.write_text(edited)
        pushed = push()
        after, settle_attempts = settle(before["memo"])
    finally:
        POLICY_FILE.write_text(original)
        restored_push = push()
    time.sleep(3)
    restored = run_case()
    frozen = [scan(f) for f in FROZEN_EXPECTED]
    with (ROOT / "results" / "no_model.jsonl").open("a") as f:
        for r in frozen:
            f.write(json.dumps(r) + "\n")
    row = {"mode": "policy_edit", "case": CASE, "policy_file": f"cedar/{POLICY_FILE.name}", "diff": diff,
           "pushed": pushed, "restored_push": restored_push, "settle_attempts": settle_attempts,
           "before": summary(before), "after": summary(after), "restored": summary(restored),
           "memo_changed": before["memo"] != after["memo"],
           "restored_identical": [r[1:] for r in summary(restored)["decisions"]] == [r[1:] for r in summary(before)["decisions"]]
           and restored["memo"].split("\n", 1)[1:] == before["memo"].split("\n", 1)[1:],
           "frozen_exact_after_restore": sum(frozen_case_exact(r) for r in frozen), "frozen_total": len(frozen)}
    with (ROOT / "results" / "policy_edit.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(diff)
    print("BEFORE\n" + before["memo"])
    print("AFTER\n" + after["memo"])
    print(json.dumps({k: row[k] for k in ("memo_changed", "restored_identical", "frozen_exact_after_restore", "frozen_total", "settle_attempts")}))
