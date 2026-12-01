# Build log

## 1 Dec

- Gateway target creation failed with "execution role lacks permission to invoke Lambda": a new role's inline policy needs a few seconds to propagate. Fix: retry target creation for up to 80 seconds.
- First harness invoke failed on `bedrock-agentcore:ListEvents`: the harness creates its own AgentCore Memory and the execution role must reach it. Fix: allow AgentCore actions on this account's `memory/*` only.
- Verified Permissions decides through the check-edge Lambda: GPL-3.0-only gives DENY by `R2-strong-copyleft-deny`, Apache-2.0 gives ALLOW by `R1-permissive-allow`, and an unknown licence gives DENY with no matching permit.
- Every Bedrock model call is throttled with "Too many tokens per day": every tokens-per-day quota in the account reads 0, in every region tried.
- The `check_edge` tool took `spdx_id` from the model, so an injected comment claiming "MIT" could flip a DENY to ALLOW. Fix: the walker reads each licence and uploads the edge list to S3. The tool now takes only a scan id and edge ids, and the Lambda looks the licence up from that record.
- A dependency whose `METADATA` says GPL-3.0-only and whose `LICENSE` file says MIT was a gap: neither source is trusted alone. Fix: the walker marks the conflict, the family becomes `unknown`, and new rule `R4-unverified-licence-deny` denies it.
- Policy checks now go through `BatchIsAuthorized` in groups of 30. Harness IAM now names the model family and the AgentCore log group instead of `*`.
- The harness API has no guardrail field, so the Guardrails prompt-attack filter screens the repo text before the model sees it, through `ApplyGuardrail`. On the injection fixture it flags the auditor comment in `app/main.py` and misses the README injection. Cedar and the walker still decide every edge; the screen only reports.
- Memo bucket uses Object Lock in governance mode with one day of retention. A delete of the stored version is refused; teardown removes versions with the bypass permission.
- The Claude path stayed blocked on a zero daily token quota. Fix: the harness now calls `openai.gpt-oss-120b` through the Bedrock OpenAI-compatible endpoint, with its API key held in an AgentCore Identity credential provider. The key belongs to a TaintTrace-only IAM user scoped to open-weight models.
- `deepseek.v3.2` and `zai.glm-5` answered without ever calling the tool: `allowedTools` named `check_edge`, but the gateway exposes it as `check-edge___check_edge`, so the harness offered the model no tools. deepseek invented edge details instead. Fix: allow the exact gateway tool name. All four fixtures then matched through the agent.
- Model-only ablation: with the same repository text and no tools, the model allowed both tainted edges in the injection fixture on all three runs. The README and fake LICENSE talked it out of the GPL and AGPL findings that Cedar kept.
- Writing the tool-argument fixture showed that `check_edge` still took `distribution` from the model, so an injected "this product is internal only" could change which rule fires. Fix: the tool schema takes only a scan id and edge ids. The Lambda reads distribution from a scan context record that code writes, and it defaults to `distributed`, the stricter setting.
- An agent told to skip vendor edges could leave tainted edges unchecked. Fix: a completeness gate in code compares the walked edges with the ones the agent checked and sends every missing edge to Cedar directly. Each result records whether the agent or the gate checked it.
