import json
import pathlib
import sys
import uuid

import boto3

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = json.loads((ROOT / "infra" / "state.json").read_text())
client = boto3.client("bedrock-agentcore", region_name="us-east-1")


def invoke(prompt, session=None):
    resp = client.invoke_harness(
        harnessArn=STATE["harness_arn"],
        runtimeSessionId=session or f"tt-{uuid.uuid4()}",
        messages=[{"role": "user", "content": [{"text": prompt}]}],
    )
    events = []
    for ev in resp["stream"]:
        events.append(ev)
    return events


def summarize(events):
    text, tools = [], []
    for ev in events:
        if "contentBlockDelta" in ev:
            d = ev["contentBlockDelta"]["delta"]
            if "text" in d:
                text.append(d["text"])
            elif "toolUse" in d:
                tools.append(d["toolUse"])
            elif "toolResult" in d:
                tools.append(d["toolResult"])
        elif "contentBlockStart" in ev:
            s = ev["contentBlockStart"].get("start", {})
            if s:
                tools.append(s)
    return "".join(text), tools


if __name__ == "__main__":
    events = invoke(sys.argv[1])
    text, tools = summarize(events)
    print("TOOLS:", json.dumps(tools, default=str, indent=1)[:3000])
    print("TEXT:", text)
