# TaintTrace

TaintTrace scans a company's code repository for GPL contamination during due diligence. Code walks every import edge, Amazon Verified Permissions (Cedar) decides ALLOW or DENY for each edge with a rule id, and the agent only orchestrates the tools and writes the memo.

## What works today

- Three Cedar rules in a Verified Permissions policy store: [cedar/](cedar/).
- A Lambda that maps an SPDX id to a licence family in code and asks `IsAuthorized` for the decision: [lambda/check_edge/](lambda/check_edge/).
- An Amazon Bedrock AgentCore Gateway that exposes the Lambda as the `check_edge` tool, and an AgentCore managed harness wired to it: [infra/deploy.py](infra/deploy.py).

## Deploy and remove

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
AWS_REGION=us-east-1 .venv/bin/python infra/deploy.py
AWS_REGION=us-east-1 .venv/bin/python infra/teardown.py
```

## Licence

[MIT](LICENSE)
