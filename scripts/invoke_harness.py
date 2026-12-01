import json
import pathlib
import random
import sys
import time
import uuid

import boto3
from botocore.exceptions import ClientError, EventStreamError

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


RETRYABLE_CODES = {
    "ThrottlingException", "ThrottledException", "TooManyRequestsException", "InternalServerException",
    "ServiceUnavailableException", "ServiceException", "InternalFailure", "ModelStreamErrorException",
    "ModelTimeoutException", "RuntimeClientError",
}
TRIES = 5


def failure_of(error):
    response = getattr(error, "response", None) or {}
    code = response.get("Error", {}).get("Code", "")
    status = response.get("ResponseMetadata", {}).get("HTTPStatusCode", 0)
    retryable = isinstance(error, EventStreamError) or code in RETRYABLE_CODES or status >= 500
    return retryable, {"error": type(error).__name__, "code": code, "message": str(error)[:200]}


def invoke_with_retry(prompt, tries=TRIES):
    failures = []
    for attempt in range(1, tries + 1):
        try:
            return invoke(prompt), attempt, failures
        except (ClientError, EventStreamError) as e:
            retryable, failure = failure_of(e)
            failures.append(dict(failure, attempt=attempt))
            if not retryable or attempt == tries:
                raise
            time.sleep(5 * 2 ** (attempt - 1) + random.uniform(0, 3))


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


def trace_lines(events):
    lines, current = [], None
    for ev in events:
        start = ev.get("contentBlockStart", {}).get("start", {})
        delta = ev.get("contentBlockDelta", {}).get("delta", {})
        if "toolUse" in start:
            current = ["toolUse", start["toolUse"]["name"], ""]
            lines.append(current)
        elif "toolResult" in start:
            current = ["toolResult", start["toolResult"].get("status") or "success", ""]
            lines.append(current)
        elif "toolUse" in delta:
            current[2] += delta["toolUse"].get("input", "")
        elif "toolResult" in delta:
            current[2] += "".join(part.get("text", json.dumps(part)) for part in delta["toolResult"])
        elif "messageStop" in ev:
            current = None
    return [f"{kind} {label} {' '.join(body.split())}" for kind, label, body in lines]


def run_fixture(fixture):
    from scan_common import new_scan_id, prepare, repo_text
    scan_id = new_scan_id(fixture, "screenshot")
    edges, files = prepare(ROOT / "fixtures" / fixture, scan_id, fixture)
    prompt = (f"Scan id {scan_id}. Edge ids: {', '.join(e['edge_id'] for e in edges)}. "
              f"Check every edge and report each decision with its rule id.\n\nRepository contents:\n{repo_text(files)}")
    session = f"tt-shot-{uuid.uuid4()}"
    print(f"$ invoke_harness --fixture {fixture}")
    print(f"scan_id {scan_id}")
    print(f"runtimeSessionId {session}")
    events = invoke(prompt, session=session)
    for line in trace_lines(events):
        print(line)
    print("final answer:")
    print(summarize(events)[0])
    return scan_id, session


if __name__ == "__main__":
    if sys.argv[1] == "--fixture":
        run_fixture(sys.argv[2])
        sys.exit(0)
    events = invoke(sys.argv[1])
    text, tools = summarize(events)
    print("TOOLS:", json.dumps(tools, default=str, indent=1)[:3000])
    print("TEXT:", text)
