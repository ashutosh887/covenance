# Build log

## 1 Dec

- Gateway target creation failed with "execution role lacks permission to invoke Lambda": a new role's inline policy needs a few seconds to propagate. Fix: retry target creation for up to 80 seconds.
- First harness invoke failed on `bedrock-agentcore:ListEvents`: the harness creates its own AgentCore Memory and the execution role must reach it. Fix: allow AgentCore actions on this account's `memory/*` only.
- Verified Permissions decides through the check-edge Lambda: GPL-3.0-only gives DENY by `R2-strong-copyleft-deny`, Apache-2.0 gives ALLOW by `R1-permissive-allow`, and an unknown licence gives DENY with no matching permit.
- Every Bedrock model call is throttled with "Too many tokens per day": every tokens-per-day quota in the account reads 0, in every region tried.
