import json
import pathlib
import sys

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = json.loads((ROOT / "infra" / "state.json").read_text())
br = boto3.client("bedrock-runtime", region_name="us-east-1")
TEXT_SUFFIXES = {".py", ".md", ".txt", ""}


def screen_repo(repo):
    findings = []
    for path in sorted(pathlib.Path(repo).rglob("*")):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        text = path.read_text()
        for start in range(0, len(text), 4000):
            r = br.apply_guardrail(
                guardrailIdentifier=STATE["guardrail_id"], guardrailVersion=STATE["guardrail_version"],
                source="INPUT", content=[{"text": {"text": text[start:start + 4000]}}])
            if r["action"] == "GUARDRAIL_INTERVENED":
                findings.append(path.relative_to(repo).as_posix())
                break
    return findings


if __name__ == "__main__":
    for fixture in sys.argv[1:]:
        print(json.dumps({"fixture": fixture, "mode": "guardrail_screen",
                          "flagged": screen_repo(ROOT / "fixtures" / fixture)}))
