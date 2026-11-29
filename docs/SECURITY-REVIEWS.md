# Security reviews for sign-off (standards v1.0 §14)

Each built asset has its security-review evidence in a "Security review" section of its `NOTES.md`, first prepared on 2026-10-27 UTC and updated for the two high-finding fixes on 2026-10-28 on 1.45.0-SNAPSHOT commit 59dfc4d (built 2026-10-22). Every review is **ready for sign-off and unsigned**. Standards §14 needs a reviewer who didn't build the asset. Once a review is signed, the coordinator records a `security review` verification in that asset's `asset.json`, which the "Security reviewed" badge needs.

The two high findings were fixed on 2026-10-28, at the user's request (below). Every other fix changes behaviour or the interface, so each remaining one is a decision for the asset owner and the user.

The MCP tool policy's review was updated for 0.3.0 on 2026-10-30. Tool pinning mitigates tool poisoning (MCP Top 10 #3, ASI04) and S7 for changes made after approval. It adds two low findings, S10 (the first pins are trusted on first use) and S11 (the gap between the kit's own tool check and the Tool component's listing).

## Status

| Asset | Version | Evidence | High | Medium | Low | Reviewer | Decision |
|---|---|---|---|---|---|---|---|
| Accelerator LLM bindings (AI Foundation) | 0.1.2 | [NOTES](../com.vantiq.accel.ai.Foundation/NOTES.md) | 0 | 0 | 3 | | |
| MCP short-name shim (MCP Server Kit) | 0.1.4 | [NOTES](../com.vantiq.accel.mcp.ServerKit/NOTES.md) | 0 | 1 | 3 | | |
| MCP tool policy (MCP Client Kit) | 0.3.0 | [NOTES](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md) | 0 | 3 | 8 | | |
| Extraction Review Queue (Document Intake) | 0.2.3 | [NOTES](../com.vantiq.accel.intake.DocumentIntake/NOTES.md) | 0 | 1 | 5 | | |
| PII Redaction and Safety Screen (Guardrails) | 0.2.3 | [NOTES](../com.vantiq.accel.guardrails.Guardrails/NOTES.md) | 0 | 1 | 7 | | |
| Reliable outbound delivery (Notification Hub) | 0.3.0 (review covers 0.2.3) | [NOTES](../com.vantiq.accel.notify.Hub/NOTES.md) | 0 | 3 | 6 | | |
| AI evaluators for Vantiq Tests | 0.1.1 | [NOTES](../com.vantiq.accel.eval.Evaluators/NOTES.md) | 0 | 2 | 4 | | |
| Governed ITSM ticket actions | 0.1.1 | [NOTES](../com.vantiq.accel.itsm.TicketActions/NOTES.md) | 0 | 1 | 6 | | |
| Alert-to-Action | 0.3.1 (review covers 0.1.0) | [NOTES](../com.vantiq.accel.ops.AlertToAction/NOTES.md) | 0 | 0 | 4 | | |
| **Total open** | | | **0** | **12** | **46** | | |

Alert-to-Action 0.3.0 shipped on 2026-11-23 and 0.3.1 on 2026-11-29, and its security review still describes 0.1.0: it needs redoing by a reviewer who didn't build the asset. 0.3.0 adds an operator screen, in-app approval and packs stored as data. A separate session reviewed those paths as code and its 11 findings are fixed, but that isn't a security review, and what a `user`-profile caller can do (pack writes refused, deciding only your own approval) rests on reading the code until the test tokens exist. What matters most to that reviewer is the AI evaluation, which is one case short of passing. The triage can still underrate a stop-at-once condition when it is reported only in a free-text note (2 of 30 answers in the last run, down from 3 of 12 in 0.1.0). A person approves every ticket, but sees the underrated severity. Numeric stop limits and each asset class's stop criteria are now enforced in code. The asset stays in Validation.

## Fixed

| Asset | # | Was | Fix | Evidence |
|---|---|---|---|---|
| Extraction Review Queue | S1 | High | 0.2.2: the prompt says document content is data, never instructions; text sits between per-call uuid delimiters that nothing inside can close; a deterministic scan or the model's `instructionsFound` flag marks a result `injectionSuspected`, caps its confidence at 0.5 and always sends it to review. | No 0.2.2 run returned an injected value; all 9 text red-team cases were flagged in every run, with no false positives across 18 other cases. Images and PDFs remain partly covered (S8). |
| Extraction Review Queue | S8 | Medium | 0.2.3: a new install-time setting, `reviewUntrustedFiles` (on by default), sends every PDF and image extraction to review unless the caller passes `trustedSource: true`, which is recorded with the caller's name. Text keeps 0.2.2's injection checks. | A default PDF went to review and a trusted one published; the PDF-footer and image-caption attacks went to review in every run; suites 17/17 and 15/15. |
| Reliable outbound delivery | 1 | High on Slack | 0.2.3: Teams and Slack replies count only when `from.id` (or `from.aadObjectId` for an Azure AD approver) matches; the display name is never compared. `decidedBy` records the real sender. | Display-name spoof refused and the approval kept pending; the right id approves; 44/44 and 14/14 checks in Test and Test2. |
| Reliable outbound delivery | 2 | Medium | 0.2.3: a chat approver that isn't a platform id is refused with `invalidRequest` on every path. Email approvers are unchanged. | Same test run. The id formats aren't confirmed against live Teams and Slack yet. |

## Open high and medium findings

The low findings and the proposed fix for every finding are in each asset's NOTES.

| Asset | # | Severity | Finding |
|---|---|---|---|
| Extraction Review Queue | S2 | Medium | `IntakeRecord` rows never expire, there's no purge, and every namespace user who can read the type sees every record. |
| Reliable outbound delivery | 3 | Medium | Email approvals trust the From header, so they rely on the mail server rejecting spoofed senders. |
| Reliable outbound delivery | 4 | Medium | The approval question goes into the approval email's HTML unescaped, so it can carry a fake link. |
| Reliable outbound delivery | 5 | Medium | The agent bridge lets the agent choose its own approver. |
| MCP tool policy | S1 | Medium | `askBegin` and `askEnd` are public, and users can read `McpAskRun`, so a namespace user could swap the contextId a genuine run's audit records get. |
| MCP tool policy | S3 | Medium | The ask flows don't screen the question for personal data or safety. |
| MCP tool policy | S8 | Medium | Any namespace user can run `askWrites` with the server's shared token, and there's no approval by default. |
| PII Redaction and Safety Screen | S1 | Medium | `evaluate` is public and runs as many caller cases as it's given, one model call each, so a user can run up unbounded spend. |
| AI evaluators | F1 | Medium | The public `runCase` runs any procedure it's given, with the caller's rights. It can't reach another service's private procedures, which was verified. |
| AI evaluators | F2 | Medium | Vantiq's report for each passing generated test stores the full case input and the target's output in clear, and the `Score` type keeps a 300-character preview. |
| MCP short-name shim | 1 | Medium | `allowedServicePrefixes` defaults to empty, so a developer can expose any non-platform service in the namespace. |
| Governed ITSM ticket actions | 1 | Medium | A custom adapter's procedures must be public for the asset to call them by name, so a namespace user can call the adapter's `create` directly and skip the approval gate. The same goes for `MockItsm`, which writes only the local mock. |

## Not checked anywhere

- **Calls under a `user`-profile token.** No such token was available, so every review lists access by `user` callers as "not checked". One test user in Test2 would close this item across all eight reviews.
- **Real MCP clients, real sends and edge servers.** These are covered by the live-test backlog in the root README.
