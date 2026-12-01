import json
import pathlib
import sys

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "lambda" / "finalize"))
sys.path.insert(0, str(ROOT / "scripts"))
from screen_text import screen_files
from scan_common import repo_files

STATE = json.loads((ROOT / "infra" / "state.json").read_text())
br = boto3.client("bedrock-runtime", region_name="us-east-1")


def screen_repo(repo):
    return screen_files(br, STATE["guardrail_id"], STATE["guardrail_version"], repo_files(pathlib.Path(repo)))


if __name__ == "__main__":
    for fixture in sys.argv[1:]:
        print(json.dumps({"fixture": fixture, "mode": "guardrail_screen",
                          "flagged": screen_repo(ROOT / "fixtures" / fixture)}))
