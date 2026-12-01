import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "infra"))
import deploy


def push():
    return deploy.sync_policies(deploy.state["policy_store_id"])


if __name__ == "__main__":
    print(json.dumps(push()))
