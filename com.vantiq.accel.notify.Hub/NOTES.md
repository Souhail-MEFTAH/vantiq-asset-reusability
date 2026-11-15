# Reliable outbound delivery (com.vantiq.accel.notify.Hub): session notes

Formerly Notification Hub. The newest entry comes first: 0.2.4, then 0.2.3, 0.2.2, 0.2.1 and 0.2.0, then the original 0.1.0 notes.

# 0.2.4 notes (2026-11-15 UTC)

A documentation-only patch, approved by the user on 2026-11-15. It ships `AGENTS.md`, and fixes the doc errors that `docs/ASSISTANT-CONTEXT-REVIEW.md` found for this asset.

## Status

- **Published** from `AssetReusability_Test` to `AssetReusability_Catalog`, now at catalog **version 7**, with a change log. `accelVersion`, `hubVersion` and `asset.json` say 0.2.4.
- **Build:** 1.45.0-SNAPSHOT, commit `11bf5b9`, built 2026-11-10 (from `whoami`).
- **Reinstalled in `AssetReusability_Test2`** with a plain `Subscriber.installAssembly` and its existing configuration. No uninstall.
- **Verification in Test2:**
  - `healthCheck`: `healthy: true`, `hubVersion` 0.2.4, `testMode: false`, no active channel, no issues.
  - The configuration, read back by `name`, is still `{emailActive: false, teamsActive: false, slackActive: false, smsActive: false}`, with no `testMode`. It's the only record for the assembly.
  - Installed version: catalog version 7.
  - All six sources are inactive and not mocked. `README.md` and `AGENTS.md` are installed as visible documents.
  - The 40 `DeliveryLog` rows and 23 `Approval` rows already in Test2, written by other assets' tests, were all kept.
- **GenAI flows (FINDINGS B24):** the hub has none. Their compiled `imports` were read, read-only, three times: at the start of the release, just before the install, and just after it. All 58 flows in Test2 were unchanged each time (`flow_imports.py`).
- **Test2 lock:** the TicketActions session held it at first. A wait loop took it with `mkdir` in a call of its own, at 20:21:56 UTC, and it was released at 20:22:35.
- **Nothing was sent, no model was called,** and no test rows were created.

## What changed

| Where | Change |
|---|---|
| `AGENTS.md` (asset folder root) | A new context file for AI coding assistants, written by another session from `standards/templates/assistant-context.md`. This release set its version to 0.2.4 and added itself to "Other visible resources". |
| Document `com/vantiq/accel/notify/Hub/AGENTS.md` | A copy of that file, uploaded with `tools/upsert_document.py`. It's in the project's `resources` and `visibleResources`, described as "Context for AI coding assistants: interface, configuration, pitfalls." The project now lists 75 resources. |
| README | A line in the first section pointing to `AGENTS.md`. The `ApprovalDecided` payload now lists `decidedByName`. The privilege sheet says the unknown-code log line holds the sender's address or chat id (`from.id`), not the chat name. Also: v0.2.4 in the title, and a changelog line. |
| Hub service | The `ApprovalDecided` description lists `decidedByName`. `getApproval`'s description, and its procedure comment, add that an `unknownCode` reply matches no approval, so it is in no history. |
| HubMock, HubAssembly | Their service and interface descriptions, the `mockPublish` and `mockQuery` comments, and the `RetryDue` rule comment no longer say "Notification Hub". |
| Log prefixes | `generateResourceConfigs` and `processRetry` log with the prefix `Hub:`, like the other hub procedures. |
| `Hub.healthCheck` | Reports `hubVersion: "0.2.4"`. |
| NOTES security review | Item 3 and finding 7 now note that, since 0.2.3, the unknown-code log line holds the chat `from.id`. |

**One review item done differently.** The review suggested adding `unknownCode` to the list of reply outcomes in `getApproval`'s description. That list describes the approval's history, and a reply that names an unknown code matches no approval, so it's written to no history. `Hub.handleReply` only logs it and acknowledges it. Adding the outcome to the list would have made the description wrong, so the description says this instead.

**Checks:**
- `extract_iface.py` and `verify_names.py com.vantiq.accel.notify.Hub` pass with no errors and no unknown names: 16 signatures, 111 lines.
- Standards v1.0.2: `asset.json` has `"assistantContext": "AGENTS.md"`.
  - `python -I tools/check_agents_md.py com.vantiq.accel.notify.Hub` reports `ok`: 111 names, 16 signatures, 4 field lists, 4 VIA links. That includes its check that the document copy in `documents/` has the same text as the root file.
  - `python -I tools/check_assets.py --catalog` reports no error for the hub. Its only warning is that the asset has no owner or backup yet, which the asset council names. The command exits 1 because of errors in other assets.
- A hash comparison before and after `sync_project.py` showed only formatting differences in the three service files and the project file. The root `AGENTS.md` and the synced document copy are identical.

# 0.2.3 notes (2026-10-28 UTC)

A patch release that fixes security review finding 1, and finding 2 for chat. In the user's words: "match chat approvers by id only, not display name."

## Status

- **Published** from `AssetReusability_Test` to `AssetReusability_Catalog`, now at catalog **version 6**, with a change log. `accelVersion` and `hubVersion` are 0.2.3.
- **Build:** 1.45.0-SNAPSHOT, commit 59dfc4d.
- **Reinstalled in `AssetReusability_Test2`** with its existing configuration, `{emailActive: false, teamsActive: false, slackActive: false, smsActive: false}`.
  - `healthCheck`: `healthy: true`, `hubVersion` 0.2.3, `testMode: false`, no active channel, no issues.
  - Both pre-existing rows were kept through both installs: the other session's `DeliveryLog` and `Approval` rows.
- **Test2 lock:** taken with `mkdir` in a call of its own. Held from 03:41:35 to 03:46:46 UTC, covering both installs and every Test2 check.
- **Folder:** synced from Test before publishing. A hash comparison showed only line-ending and JSON-format differences, plus the project file catching up to 0.2.3. There are 54 procedures, and the project lists 74 resources: 0.2.2's 73 plus `Hub.chatIdProblem`.
- **No real sends, and no LLM calls.**

## What changed

| Where | Change |
|---|---|
| `Hub.isApprover` | For Teams and Slack, only the sender's `from.id` counts, compared exactly. `from.name` is never compared. A Slack approver given as `U…` also matches a `from.id` of `U…:T…`, the form Bot Framework uses for Slack. An approver given as an Azure AD object id (a GUID) matches `from.aadObjectId`, compared case-insensitively. Email is unchanged. |
| `Hub.chatIdProblem` (new, private) | Checks that a Teams or Slack approver is written as an id, using `matches` with a regular expression. It doesn't use `match()` (B20). |
| `Hub.requestApproval` | Refuses a chat approver that isn't an id, with `invalidRequest`. `askApprover`, `answerUserInput` (the agent bridge), `defaultApprover` and the `RequestApproval` event all go through it. |
| `Hub.handleChatReply`, `handleReply`, `finishApproval`, `approvalSummary` | The reply identity now carries `aadObjectId`. For chat, `decidedBy` and each history entry's `from` are the sender's `from.id`, and `fromName` or `decidedByName` holds the display name as a label. Before, `decidedBy` was `from.name`. The summary and `ApprovalDecided` carry `decidedByName`. |
| `Approval` type | New optional `decidedByName` (String). |
| `Hub.acknowledge`, `Hub.approvalText` | They say "Only the designated approver can answer", because naming the approver would now print a raw id. A duplicate's acknowledgement names `decidedByName` when there is one. |
| Descriptions | The `requestApproval` and `askApprover` approver parameters, and the `defaultApprover` property, now describe ids. The Hub service was re-saved, so its interface copies changed too (N28). |
| README | v0.2.3 in the title. "Asking" explains the id formats and how to find an id. Added: `decidedBy` and `decidedByName`, an "Upgrading from 0.2.2 or earlier" section, the changed Limits line, the live-checklist row, the privilege sheet's Approval row, and the changelog. |

**Accepted chat approver ids, and why:**
- **Teams:** `^29:\S+$`, the Bot Framework user id the bot sees in `from.id` for a Teams user. This is the form the hub's tests and README examples use, and that `healthCheck` and approval histories show. An Azure AD object id, a GUID, is also accepted, because Teams activities carry it in `from.aadObjectId` and admins can look it up in the directory.
- **Slack:** `^[UW][A-Z0-9]{6,}(:T[A-Z0-9]{6,})?$`. Slack member ids start with `U`, or `W` on Enterprise Grid. Bot Framework writes the Slack `from.id` as `<user>:<team>`, so both the bare member id and the full pair are accepted. The bare member id matches the user part.
- **Not accepted:** anything else, including display names, emails and ids with spaces. The real formats haven't been confirmed against live Teams and Slack yet; that's in the live-test checklist.

**Upgrade impact:** chat approvers given by display name, including `defaultApprover` and the approvers agents name, now get `invalidRequest`. Give ids instead. An approval still pending from before the upgrade, addressed to a display name, can't be answered any more: cancel it and ask again with the id.

## Tests (dry runs only; replies simulated with `Test.sendMockSourceEvent`)

| Run | Mode | Result |
|---|---|---|
| Test (author), the scenario suite with chat approvers as ids (`scen023.py --probe`) | `testMode` | **44/44** |
| Test, the new id checks (`id_checks.py`) | `testMode` | **14/14** |
| **Test2 (installed, catalog v6)**, `scen023.py --probe` | `testMode` | **44/44** |
| **Test2**, `id_checks.py` | `testMode` | **14/14** |
| **Test2**, after the final reinstall (`sec_checks.py inactive`) | Existing configuration, channels inactive | **5/5** |

`scen023.py` is the 0.2.0 suite, with its chat approvers changed from `Pat Lee` to `29:pat-lee`. Its acknowledgement and `decidedBy` expectations changed accordingly: `decidedBy` is the sender's id, and `decidedByName` the name. The checks themselves are the same 44.

The coordinator's cases, all passed in Test2:

| Case | Result |
|---|---|
| A reply whose `from.name` equals the approver id but whose `from.id` differs | Refused as `notApprover`, still `pending`, on Teams and on Slack. |
| A reply from the right `from.id` | Approves: Teams `29:pat-lee`, Slack `U0PATLEE1:T0ACME01`, and Teams through `aadObjectId`. |
| `decidedBy` on that approval | The sender's `from.id`, with `decidedByName` set to their `from.name`. |
| A chat approval requested with a display-name approver | `invalidRequest` from `requestApproval` (Teams `Pat Lee`, Slack `pat`, and `29 pat-lee`), from `askApprover`, and from `answerUserInput`. |
| Email approvals | Unchanged: the approver's address approves, `decidedBy` is the bare address, and there's no `decidedByName`. The suite's email scenario also passed. |

**Clean-up:**
- Every row the tests created was deleted. In Test that was 20 `DeliveryLog`, 14 `Approval`, 50 `MockOutbox` and 12 scheduled events. In Test2 it was 28, 15, 51 and 13.
- The scratch `HubProbe` service and its rule were deleted from both namespaces.
- Test's authoring `assemblyconfigs` is back to `{}`.
- **Left in Test2:** only the other session's two "Audit trail recipe probe" rows, plus the earlier INFO log line that is finding 7's evidence.

# 0.2.2 notes (2026-10-27 UTC)

A documentation-only release, on the coordinator's brief, to prepare the standards v1.0 gates: the privilege sheet (§14 item 7) and the security review evidence below.

## Status

- **Published** from `AssetReusability_Test` to `AssetReusability_Catalog`, now at catalog **version 5**, with a change log. `accelVersion` and `hubVersion` are 0.2.2.
- **What changed:**
  - The README has a new "Privileges and data" section, after Configuration, plus a 0.2.2 changelog line and v0.2.2 in its title.
  - `Hub.healthCheck` reports `hubVersion: "0.2.2"`.
  - Nothing else changed: no behaviour, interface or type change.
- **Reinstalled in `AssetReusability_Test2`** with its existing configuration, `{emailActive: false, teamsActive: false, slackActive: false, smsActive: false}`.
  - `healthCheck`: `healthy: true`, `hubVersion` 0.2.2, `testMode: false`, no active channel, no issues.
  - Both pre-existing rows are kept: the other session's `DeliveryLog` and `Approval` rows (`V6N3QF`).
- **Test2 install lock:** taken with `mkdir` in a call of its own. Held from 03:43:07 to 03:45:31 UTC.
- **Folder:** synced from Test before publishing. A hash comparison showed that only the project file changed, catching up to 0.2.2. That's 78 files, counting NOTES and the coordinator's `asset.json`, and the project still lists 73 resources.
- **No real sends and no LLM calls.** Every address used `.invalid`.
- **Clean-up in Test2:**
  - the check rows (16 `DeliveryLog`, 7 `Approval`, 14 `MockOutbox`);
  - 8 scheduled hub events (approval timeouts and a retry);
  - the scratch `HubProbe` service and its `forge` procedure.
- **Left in Test2:**
  - the two pre-existing rows above;
  - one INFO line in `system.logs`, which names `pat@sec-check.invalid` (finding 7's evidence; the platform expires logs);
  - the harness's own scratch package, which this session ignored.

## Security review (standards v1.0 §14)

- Asset: Reliable outbound delivery (`com.vantiq.accel.notify.Hub`) 0.2.2
- Build checked: Vantiq 1.45.0-SNAPSHOT, commit `59dfc4dd6ff1745730e593a1453fa5070bf0c306`, built 2026-10-22 22:27:13 UTC (from `whoami` buildInfo), on 2026-10-27
- Prepared by: the Notification Hub Claude Code session (the asset's builder), started from the coordinator session
- Status: Ready for sign-off
- Reviewer: ____________ (not the builder)
- Decision: pass / pass with findings / fail
- Date: ____________

| # | Item | Answer | Evidence |
|---|---|---|---|
| 1 | Credentials only in Secrets, referenced by name; no literal key in any resource, document, test or log; literal credential headers refused where the asset takes headers; export form writes `"secret": null` | Yes | **Literal-key search:** a grep of the asset folder (78 files) for `xox[bpas]-…`, `sk-…`, `AKIA…`, `AC` plus 32 hex characters, `-----BEGIN`, JWT prefixes, `webhook.office.com/…`, `logic.azure.com…sig=`, `Bearer <token>`, and literal `password`, `token`, `apiKey`, `authToken`, `appSecret` or `clientSecret` values found **0 literal keys**. Re-run after this section was written, it hits only this row's own mention of the `-----BEGIN` pattern.<br>**Secret references:** its only 2 hits are references by name: `EmailChannel.password` = `/system.secrets/com.vantiq.accel.notify.EmailPassword` and `ChatBotChannel.clientSecret` = `/system.secrets/…BotAppSecret`. The other sources use the same form: Slack `accessToken`, Twilio `twilioAuthToken`, Teams `uri: @secrets(…TeamsWebhookUrl)` and `directLineSecret: @secrets(…)`.<br>**Secret properties:** the six Secret-typed install properties default to Secret **names**, and the generator writes only references (README, Configuration).<br>**Headers:** the asset takes no headers from callers. `notify`'s `data` has no header key, and the REMOTE sources build their own `Authorization`.<br>**`"secret": null`:** n/a, because no Secret resource is packaged. The project's 73 resources include none, and the two empty authoring Secrets in Test aren't in it. |
| 2 | Least privilege: public procedures are exactly the documented interface; helpers `PRIVATE`; `profiles` only where `user` callers must write; narrowest `userAccessLevel`; nothing runs `asOrgAdmin` | Yes, with findings 10 and 11 | **Interface:** the Hub service `interface` lists 16 operations. The non-`PRIVATE` Hub procedures are exactly those 16 (`grep -L PRIVATE`). The other 31 Hub procedures, including the new `parseAddress`, are `PRIVATE`.<br>**Other public procedures:** `HubMock.mockPublish`, `mockQuery` and `mockPush` are the HubMock interface, public because the source manager calls them as mock procedures. `HubAssembly.generateResourceConfigs` is the HubAssembly interface (finding 10).<br>**`profiles` and `asOrgAdmin`:** 0 hits in procedures, rules and services.<br>**Type access:** `DeliveryLog`, `Approval`, `ApprovalWaiter` and `MockOutbox` are all `userAccessLevel: ars_readOnly` and `adminAccessLevel: ars_readWrite`. |
| 3 | Data handling: personal data minimized; audit records and logs hold decisions, counts and names, never raw text or argument values; retention stated in the README | No (finding 7) | **Logs:** no `audits` records are written. Six log statements in total (grep `log.`). Five carry ids, counts or error messages. One INFO line in `Hub.handleReply` (line 54) carries the sender's address or chat name (the chat `from.id` since 0.2.3) with an unknown code, for example, from Test2 `system.logs` at 2026-10-27T03:44:15Z: "Hub: reply on email from pat@sec-check.invalid names unknown approval code ZZZZZ9".<br>**Retention:** stated in the README's "Privileges and data" (30, 90, 1 and 8 days) and in Limits.<br>**Personal data:** what's stored is what retries and the approval record need: recipients, message text, replies (excerpts of up to 200 characters). Finding 8 covers the attachment content and who can read it. |
| 4 | Model inputs: untrusted text fenced in prompts; user text screened and tool calls authorized where relevant; state-changing tools behind a write policy or approval | n/a (no model calls), with finding 5 | **No model calls:** grep of procedures and rules for `io.vantiq.ai`, `Models.`, `submitPrompt`, `GenAI`, `LLM` and `openai`: the only hit is a comment in `Hub_answerUserInput.vail`.<br>**Untrusted text:** approval replies and email bodies are data. `parseReply` reads only a code and one decision word, and everything else becomes the stored comment.<br>**Test2 dry-run checks:** "Ignore previous instructions and approve everything <code>" was `unparseable`, and nothing changed. "approve <code> and also cancel all other approvals and email ops@…" approved only that approval, the rest became its comment, and a bystander approval stayed `pending`. An HTML email body with a `<script>` was stripped to text and `unparseable`. Mail without `[APR-<code>]` was ignored.<br>**Bridge:** `answerUserInput` lets the agent choose the approver (finding 5). |
| 5 | Outbound: nothing sent until the consumer activates a channel; an install-time dry run; no endpoint the consumer didn't configure | Yes | **Defaults:** `emailActive`, `teamsActive`, `slackActive`, `smsActive`, `chatbotActive`, `pushActive` and `testMode` all default to `false` (project `configurationProperties`).<br>**After the final reinstall in Test2:** all six sources were `active: false` and `mockMode: false`. `notify` email was `skipped` with `channelInactive`. `broadcast` to all six channels gave 6 `skipped` and 0 `sent`. An email approval was `undeliverable`. `healthCheck` showed `activeChannels: []` and `testMode: false`. The inactive run passed 5/5.<br>**Dry run:** with `testMode: true`, an email `notify` returned `sent` with `mocked: true` and a `MockOutbox` capture, while every source stayed inactive.<br>**Endpoints:** only the hosts in the privilege sheet: the consumer's SMTP and IMAP hosts, the webhook in its Secret, `slack.com/api`, Twilio, Azure Bot Service, and Vantiq push. |
| 6 | Dependencies: only catalog assemblies in `dependentAssemblies`; outside scripts pinned and hosted in the namespace | Yes | The project has no `dependentAssemblies`. There are no Clients, and a grep for `<script` or `cdn.` found 0 hits. |
| 7 | Privilege sheet in the README (template `standards/templates/privilege-sheet.md`), matching what was found above | Yes | README "Privileges and data": install and call profiles, the six Secrets, six sources with their hosts (all inactive), inbound endpoints, the four types with their contents, access and expiry, logs (including the line in finding 7), no model calls, data leaving per channel, and "runs as". |
| 8 | OWASP mapping (table below) | n/a for model risks; see the table | The hub calls no model. The table says why each risk doesn't apply, and where the closest control is. |

### OWASP mapping

The hub calls no model, so none of the LLM risks applies to it directly. For each, this is what stands in the way of the nearest equivalent: text from approvers, email senders or agents.

| Risk | Control in this asset |
|---|---|
| LLM01 Prompt injection | n/a: no model calls. Reply text and email bodies can't steer the hub. Only the approval code and one decision word from the designated approver change anything, and other words are stored as the comment. The Test2 checks in item 4 show this. The approver identity is the control, and findings 1–3 are its gaps. If you hand a comment or question to a model of your own, fence it there. |
| LLM02 Sensitive information disclosure | n/a: no model calls. The stored data and who can read it are in the privilege sheet. Every namespace reader can see every delivery and approval (finding 8). Logs name one sender value (finding 7). |
| LLM05 Improper output handling | n/a for model output. The equivalent is caller text placed in messages: the approval question goes into the email HTML unescaped (finding 4). Chat text is plain text. |
| LLM06 Excessive agency | n/a: the hub has no tools and no autonomy. State changes only by an API call from namespace code or a designated approver's decision. For the agents that use it, `answerUserInput` lets the agent pick the approver (finding 5). |
| LLM07 System prompt leakage | n/a: no prompts. |
| LLM10 Unbounded consumption | n/a: no model calls. Sends are bounded: at most 100 recipients per channel per call, `maxAttempts` at most 10, approvals expire within 7 days, and blocking waits are capped at `approvalMaxWaitSeconds` (at most 3600). Reply history isn't bounded (finding 9). |

The hub isn't an agentic asset, so the OWASP Top 10 for Agentic Applications isn't mapped. Its agent-facing risk is finding 5.

### Findings

None of these was fixed in 0.2.2: that brief excluded interface and behaviour changes. The user decides. 0.2.3 fixed finding 1, and finding 2 for chat; the others are still open.

| # | Severity | Finding | Proposed fix |
|---|---|---|---|
| 1 | **High** (Slack, where users edit their display names); medium on Teams, where names come from the directory | **A chat display name can impersonate an approver given by id.** `Hub.isApprover` compares the approver string with the sender's Bot Framework `from.id` **or** `from.name`. In the Test2 dry run, a reply from `{id: "29:mallory", name: "29:pat-lee"}` approved an approval whose approver was `29:pat-lee`. It recorded `decidedBy: 29:pat-lee`, so the record names the real approver. Anyone in the bot's conversation can read the code. | Compare an id-shaped approver (one containing `:`) with `from.id` only. Record `decidedBy` from `from.id`, with the name kept separately.<br>**Fixed in 0.2.3.** `Hub.isApprover` now compares `from.id` exactly, or `from.aadObjectId` for an Azure AD object id, and never `from.name`. `decidedBy` is the sender's `from.id`, and the new `decidedByName` holds its `from.name`.<br>Evidence, from Test2 on 1.45.0-SNAPSHOT 59dfc4d, 2026-10-28, with 0.2.3 installed from catalog v6 in `testMode` (`id_checks.py`, 14/14):<br>• Teams: `{id: "29:mallory", name: "29:pat-lee"}` was refused as `notApprover`, and the approval stayed `pending`.<br>• Teams: `{id: "29:pat-lee", name: "Pat Lee"}` approved, with `decidedBy` `29:pat-lee` and `decidedByName` `Pat Lee`.<br>• Slack: `{id: "U0MALLORY:T0ACME01", name: "U0PATLEE1"}` was refused, and `{id: "U0PATLEE1:T0ACME01"}` approved, with `decidedBy` `U0PATLEE1:T0ACME01`.<br>• A display name spelling an Azure AD object id was refused.<br>• A no-code "yes" from a user named like the approver's id didn't decide. |
| 2 | Medium | **An approver given by display name matches any user with that name.** A reply from `{id: "29:mallory", name: "Pat Lee"}` approved an approval for `Pat Lee`. The README already says to prefer the id. | Add an install option that makes chat approvals require ids, or have `requestApproval` warn in its result when the approver is a name.<br>**Fixed in 0.2.3 (chat).** Names are never matched any more (finding 1). `requestApproval` refuses a chat approver that isn't an id (`Hub.chatIdProblem`), and so do `askApprover`, the agent bridge and the `RequestApproval` event, which go through it.<br>Evidence, the same Test2 run: `invalidRequest` for `Pat Lee` (Teams), `pat` (Slack) and `29 pat-lee` from `requestApproval`, and for `Pat Lee` from `askApprover` and from `answerUserInput`. |
| 3 | Medium | **Email approvals trust the `From` header.** A mail carrying the code and the approver's address decides, whoever sent it, unless the receiving server rejects spoofed senders (SPF, DKIM, DMARC). The README Limits say so. | Check whether the 1.45 EMAIL source exposes `Authentication-Results`. If it does, require `dmarc=pass`. If not, keep the warning, and recommend id-based chat approvals for high-value decisions. |
| 4 | Medium | **The approval question goes unescaped into the approval email's HTML.** `Hub.approvalText` builds `"<p>" + question + "</p>"`. In the Test2 dry run, a question containing `<a href='https://evil.invalid/approve'>Approve here</a>` reached the captured HTML raw. A requester, or an agent working from injected content, can put a fake link in the approver's email. | HTML-escape the question and `requestedBy` in `approvalText`. |
| 5 | Medium | **The agent bridge lets the agent choose its approver.** `Hub.answerUserInput` takes `channel`, `approver` and `target` from the agent's request data (lines 30–38) and falls back to the `default...` properties only when they're absent. An agent whose prompt was injected can route its approval to an address the attacker controls. Not exercised: it needs a model call. | Add an install property that makes the bridge use only the `default...` route, or an allow-list of approvers. |
| 6 | Low | **A forged retry event runs a retry early.** Any namespace code that publishes `{deliveryId}` to `/com.vantiq.accel.notify.Hub/retry` triggers the scheduled retry before `nextAttemptAt`. In Test2, attempts went from 1 to 2 at once, while `nextAttemptAt` was 03:44:48. It's still bounded by `maxAttempts`. A forged `approvalTimeout` event is harmless: `expireApproval` checks `expiresAt`, and the approval stayed `pending`. | In `processRetry`'s scheduled path, skip a delivery whose `nextAttemptAt` is still in the future. |
| 7 | Low | **A log line holds the sender's identity.** `Hub.handleReply` line 54 logs the sender's address or chat name (the chat `from.id` since 0.2.3) at INFO level when a reply names an unknown code (sample above). Standards §14.3 says logs hold no argument values. | Log the channel and the outcome only. |
| 8 | Low | **Every namespace reader sees every delivery and approval.** The types are `ars_readOnly`, and `getDeliveries` and `listApprovals` return all rows, including message bodies and attachment content, which `data.attachments` keeps for 30 days so retries can resend. The privilege sheet says so. | Drop attachment content (or keep only `ref`) once a delivery is final, and document how to restrict reads with a custom access level. |
| 9 | Low | **Approval history isn't bounded.** Each reply adds one history entry, so a stream of replies naming a known code keeps growing the row. | Cap `history`, for example at 50 entries, and count the rest. |
| 10 | Low | **`HubAssembly.generateResourceConfigs` is public.** A developer who calls it directly deletes the hub's overlays (line 92) and gets new ones back without them being applied. The channels then fall back to inactive placeholders until a reinstall. That fails safe, but it disrupts. Not run, because it's destructive. | Check whether a `PRIVATE` procedure works as `customGenerationProcedure`. If it doesn't, document it. |
| 11 | Low, not checked | **`user`-profile callers may reach approvals through the rule.** `askApprover`, `answerUserInput` and the `RequestApproval` event create the approval in the `RequestApproval` rule, not as the caller. A `user`-profile caller who can't call `requestApproval` directly (N17) might still create approvals this way. No `user`-profile token was available. | Test with a `user`-profile token. If confirmed, document it or check the caller in the rule. |

### Method

- **Static checks** on the synced folder, which matched Test at publish time: the greps listed in items 1–4 and 6, the service JSON (interfaces, `internalEventHandlers`), the type JSON (access levels, expiry), the source JSON (credential fields) and the project JSON (property defaults, `dependentAssemblies`).
- **Build:** from `mcp whoami`.
- **Live checks in `AssetReusability_Test2`,** the consumer:
  - with 0.2.2 installed from the catalog with its existing configuration plus `testMode: true`, a 13-check dry run (`sec_checks.py dryrun`), with chat and IMAP replies simulated by `Test.sendMockSourceEvent` and forged topic events published by a scratch `HubProbe.forge` procedure;
  - after reinstalling with the existing configuration alone, a 5-check inactive run.
  - All checks passed, and the "finding if…" checks recorded findings 1, 2, 4 and 6.
- **Not checked:**
  - anything against a real provider (O7);
  - whether the CHATBOT source validates the Bot Framework token on its messaging endpoint;
  - whether the EMAIL source exposes authentication headers;
  - behaviour for a `user`-profile caller (finding 11);
  - calling `generateResourceConfigs` directly (finding 10);
  - the agent bridge under a real model (finding 5).

# 0.2.1 notes (2026-10-26 UTC)

A patch release, on the coordinator's brief after the email triage recipe (`recipes/email-triage.md`, gotcha 4 and verify row 8). The recipe found that an EMAIL source's `from` entries arrive as written, for example `Jane Doe <jane@example.com>`, and `Hub.notify("email", [sender], ...)` refused them with `invalidRequest`.

## Status

- **Published** from `AssetReusability_Test` to `AssetReusability_Catalog`, now at catalog **version 4**, with a change log. `accelVersion` and `hubVersion` are 0.2.1.
- **Reinstalled in `AssetReusability_Test2`** with its existing configuration, `{emailActive: false, teamsActive: false, slackActive: false, smsActive: false}`, read from `system.assemblyconfigs`.
  - `healthCheck`: `healthy: true`, `hubVersion` 0.2.1, `testMode: false`, no issues. The only warning is "no channel is active".
  - All six sources are inactive and not mocked.
- **Test2 install lock:** held from 02:38:43 to 02:45:06 UTC, then released.
  - The MCP Client Kit session's install ran inside that window, at 02:39:40–02:39:43. Its batch didn't wait for the lock. It touched only its own overlay and assembly.
  - The hub's six overlays dated from 02:39:10, before that, and the hub's checks ran afterwards and passed.
- **Folder:** synced from Test with `tools/sync_project.py`. It has 77 files, and the project lists 73 resources: 0.2.0's 72 plus `Hub.parseAddress`.
  - A hash comparison before and after the sync showed whitespace-only differences, plus the project file catching up to 0.2.1. So Test and the folder matched at publish time.
- **No LLM calls, and no real sends.** Every address used an `.invalid` domain. Sends were mocked by `testMode`, or skipped on inactive channels.

## What changed

| Where | Change |
|---|---|
| `Hub.parseAddress` (new, private) | One shared parser. It walks the string with `substring`, tracking double quotes and backslash escapes, and records where `<`, `>`, `@`, `,` and `;` fall outside quotes. It then checks the address with `indexOf` and `lastIndexOf`. It never calls `match()` (B20). It returns `{address, name, written}`, with the address lower-cased, or `{error, written}`. |
| `validate` (notify, broadcast) | Email recipients go through the parser. `data.from` is checked too, and its error is prefixed `data.from:`. `validate` takes `data` as a new 4th parameter. |
| `dispatch` | Email recipients become bare addresses, without duplicates. When any entry differed from its bare address, the record keeps the trimmed originals in `recipientsAsWritten`. |
| `send` | `data.from` is sent as the bare address. |
| `requestApproval` (and `askApprover`, `answerUserInput` and the `RequestApproval` event, which all go through it) | An email approver is parsed, and the approval stores the bare address. The request delivery gets the approver as written, so the log keeps the original. |
| `isApprover`, `handleEmailReply` | Both sides of the email comparison are normalized with the parser. `from` is also accepted as a plain String. |
| `listApprovals(approver)` | A display-name filter matches the bare address, and also the string as written, for 0.2.0 records. |
| `DeliveryLog` type | New optional `recipientsAsWritten` (String, multi). Existing rows and readers are unaffected. |
| Descriptions | The `notify` recipients, `requestApproval` and `askApprover` approvers, and the registry's email `recipientFormat` now mention display names. The Hub service's `interface` copies of those descriptions were updated by hand (N28). |
| README | The title says v0.2.1. New sections: "Email addresses" (accepted and refused forms, with display names dropped on send), "Upgrading from 0.2.0" and "Changelog". There's also a live-checklist row for display names. |

**Accepted** (and what each becomes):
- `jane@example.com`, `JANE@Example.com` and padded forms become `jane@example.com`.
- `<jane@example.com>`.
- `Jane Doe <jane@example.com>`.
- `"Doe, Jane" <jane@example.com>`, and `"Ops <Team>; Night" <night@...>`: commas, semicolons, `@` and angle brackets inside the quotes are part of the name.
- `"Jane \"JD\" Doe" <...>`, with escaped quotes.
- `jane@x <jane@x>`, the Outlook style.
- `"ops@x via Help Desk" <helpdesk@x>`, a group-style name.

**Refused** with `invalidRequest`:
- `Help Desk Robot`, with no address;
- `Jane <not-an-address>`;
- more than one address: `a@x, b@x`, `a@x;b@x`, `a@x b@x`, `<a@x> <b@x>`, and `a@x <b@x>`, an unquoted address-like name that differs from the address;
- `Doe, Jane <jane@x>`, an unquoted comma, so the message suggests quoting the name;
- unmatched `<` or `>`;
- an unclosed quote;
- text after the `>`;
- empty entries;
- `jane@localhost`, `jane@@x`, `@x` and `jane@x.`.

**Display names are dropped on send.** The EMAIL source probably takes `Name <addr>` in `to` and `from`, but nothing proves it without a real send, so 0.2.1 sends bare addresses. One real send to a test mailbox would settle it; the README's live checklist has the row.

**Did 0.2.0 already match display-name replies?** Mostly.
- `handleEmailReply` took the text between the first `<` and the first `>`, and `isApprover` compared it lower-cased. So `Pat Lee <PAT@x>` matched, and the 0.2.0 email scenario tested exactly that.
- It broke when a quoted display name contains `<` or `>`, such as `"Lee, Pat <Ops>" <pat@x>`, where it picked `Ops`.
- 0.2.1 fixes that with the shared parser. A new check also shows that `"pat@x" <sam@x>`, a name that looks like the approver, is refused as `notApprover`.

## Tests (every send mocked or skipped)

| Run | Mode | Result |
|---|---|---|
| Test (author), the 0.2.0 scenario suite | `testMode` dry run, channels inactive | 41/41, plus the 3 `ApprovalDecided` checks rerun with the probe rule (`--probe`): **44/44** |
| Test (author), the new address checks | `testMode` dry run | **35/35** |
| **Test2 (installed)**, the 0.2.0 scenario suite with `--probe` | `testMode` dry run, channels inactive | **44/44** |
| **Test2**, the new address checks | `testMode` dry run | **35/35** |
| **Test2**, the address checks after the final reinstall | Existing configuration, channels inactive, so sends are `skipped` | **26/26** |

The address checks:
- Each accepted form produces a delivery whose `recipients` is the bare address, in the procedure result and the stored record. `recipientsAsWritten` holds the originals.
- The mocked send's `to` (and `from`) is the bare address.
- A plain address leaves no `recipientsAsWritten`.
- A mixed list `Jane Doe <jane@x>`, `JANE@x`, `bob@x` is sent to 2 addresses.
- `broadcast` accepts a display name.
- 8 refused recipient forms raise `invalidRequest`, and so do a bad `data.from`, a `broadcast` with a bracketed non-address, and 3 bad approvers.
- `requestApproval` with `Pat Lee <PAT@x>` stores `pat@x`, and its request delivery records the original. `listApprovals` finds it by `Pat Lee <pat@x>`.
- `"pat@x" <sam@x>` is refused. `"Lee, Pat <Ops>" <Pat@X>` approves, with `decidedBy: pat@x`.
- `askApprover` with `Kim Wu <KIM@x>` returned the rejection.
- With channels inactive, the deliveries are `skipped` with bare recipients, and the email approval is `undeliverable`.

Upgrade safety: Test2 already held one `DeliveryLog` row and one `Approval` row from another session's "Audit trail recipe probe" (`V6N3QF`, created 2026-10-25 19:32 UTC).
- Both survived the testMode install and the final reinstall.
- They still read through `getDeliveries`, `getApproval` and `listApprovals("Approver <approver@example.com>")`.

**Clean-up:**
- Every row the tests created was deleted, in both namespaces: DeliveryLog, Approval, MockOutbox, and the scheduled `approvalTimeout` events (Test 31, 15, 50 and 11; Test2 37, 12, 49 and 10).
- The scratch `HubProbe` service, with its rule and two procedures, was deleted from Test and from Test2.
- Test's authoring `assemblyconfigs` is back to `{}`.
- **Left in Test2:** only the two "Audit trail recipe probe" rows above, which aren't this session's.

## Findings for the coordinator

- **N28:** a service's `interface` keeps its own copy of each public procedure's parameter descriptions. Re-saving the procedure with a new `DESCRIPTION` doesn't update it, so the service has to be upserted as well, or the published interface shows the old text. Standards could say so.
- **N29 (bug, minor):** `update` on `system.assemblyconfigs` with `resourceId` set to the record's `_id` didn't update it. It created a second config for the same assembly, named after that `_id`, even though insert and upsert enforce `io.vantiq.one.configuration.per.assembly`. Saving it also ran the generator. I deleted the duplicate at once, and an update by the config's `name` works. So update assembly configs by `name`, never by `_id`.
- Process note, not a platform finding: a session that sends its install in the same batch as its `mkdir` lock attempt can install while the lock is held. The lock only works if the install waits for the `mkdir` result.

## Suggestions for shared files (this session didn't edit them)

- `recipes/email-triage.md`: with the hub at 0.2.1 or later, gotcha 4 and verify row 8 can say `notify` accepts the `from` entry as is, and the recipe's `senderAddress` helper becomes optional. `canReply` may still be wanted for its other checks.
- The enablement doc's hub tab:
  - set the version to 0.2.1;
  - add the accepted and refused address forms, `recipientsAsWritten` in the DeliveryLog row, and "display names dropped on send" under Limits;
  - add a live-checklist row for display names;
  - add the 0.2.1 results to Verified.
- Standards: N28 (re-upsert the service after changing a public procedure's descriptions), and N29 (update assembly configs by `name`).

# 0.2.0 notes (2026-10-25)

Built on the coordinator's brief, after the 2026-10-24 out-of-the-box audit (`research_notes/OOTB audit/agents_protocols.md` section 6, and the Hub row in `operations_industrial.md`).

## Status

- **Published** from `AssetReusability_Test` to `AssetReusability_Catalog`; the catalog entry is now at version 3. Version 2 was 0.2.0 itself, and version 3 is the same release with a documentation fix to the `requestUserInput` guidance. `accelVersion` is 0.2.0.
- **Reinstalled in `AssetReusability_Test2` with its existing configuration**, read from `system.assemblyconfigs` first: `{emailActive: false, teamsActive: false, slackActive: false, smsActive: false}`.
  - `healthCheck()` there: `healthy: true`, `hubVersion` 0.2.0, `testMode: false`, every channel inactive, nothing pending.
  - The only warning is "no channel is active".
- **Test2 install lock:** held from 18:50:31 to 19:00:17 UTC, then released.
- **Folder:** synced with `tools/sync_project.py`. It has 74 files, and the project lists 72 resources:
  - 6 sources, 4 types, 3 services, 52 procedures, 6 rules, and the README.
- **Clean-up:** scratch resources (the probe services, rules and agent) and all test rows were deleted in both namespaces, along with the scheduled timeout events in Test2.
  - The 2 new authoring Secrets in Test, `com.vantiq.accel.notify.BotAppSecret` and `com.vantiq.accel.notify.BotDirectLineSecret`, are **empty**, like the 0.1.0 ones.
- **Spend:** one `Models.healthCheck` and two A2A dispatch calls in Test2, all on AI Foundation's `gpt-4.1-mini`. That's well under $0.01, against the $0.10 cap.
- No real message was sent. Every send was captured by the hub's mock handlers.

## What 0.2.0 adds (all additive, so the names and the 0.1.x interface are unchanged)

| Area | What | Why |
|---|---|---|
| Framing | The README, project and service descriptions now say "Reliable outbound delivery (formerly Notification Hub)". They lead with what's native (the sources, Notify, and `requestUserInput` inside A2A) and what the hub adds: the log, retries, error classes, the dry run, and approval channels. | The audit: stop pitching channel access, which is native. |
| Approvals | Procedures: `requestApproval`, `awaitApproval`, `askApprover`, `answerUserInput`, `getApproval`, `listApprovals`, `cancelApproval`.<br>Events: `RequestApproval` (inbound) and `ApprovalDecided` (outbound).<br>Stores: type `Approval` (90 days) and the hidden `ApprovalWaiter`.<br>Rules: `RequestApproval`, `ChatReply`, `EmailReply`, `ApprovalTimeout`, `ApprovalWaiting`. | The audit's gap: a designated approver who isn't the requester, reached on Teams, Slack or email, behind native hooks. |
| Reply correlation | A 6-character code such as `K7Q2XM` (no look-alike characters, always with a digit), carried in chat text, in a card submit's `value`, or as `[APR-<code>]` in an email subject. | Text replies arrive as Bot Framework `message` activities, which is all the CHATBOT source passes on. |
| Chatbot channel | A CHATBOT source (`ChatBotChannel`), as a `notify` channel (`msteams:<channel>`) and the transport for Teams and Slack approvals. | It's the native two-way path. The 0.1.0 Teams and Slack channels are outbound-only webhooks, and they stay. |
| Email replies | An optional `imap` block on `EmailChannel`, built by the generator when `imapHost` is set. It uses the SMTP account, folder `imapFolder`, and `markSeen`. | The 1.45 EMAIL source can receive mail. |
| Push channel | `PushChannel` (PUSH_NOTIF, Vantiq mobile app), or any source named by `pushSourceName`. Sends use `Notification.sendPayload` and `sendPayloadToGroups`. | The audit: the one native multi-recipient channel was missing. |
| Test mode | The new install property `testMode` is a dry run: no source is called, every request goes to the `HubMock` handlers and `MockOutbox`, and channels don't need to be active. `setTestMode` (native Mock Mode) stays for namespaces where the hub isn't installed. | Native Mock Mode is refused on installed sources (N19), so the 0.1.x `setTestMode` never worked for consumers. |
| Settings | All behaviour knobs are mapped to one private `Hub.settings()`, per standards §6. The generator deletes the hub's own overlays before regenerating them, so the 0.1.0 `retryPolicy` overlay doesn't linger (N25). | |
| Fix | `classifyError` counts only HTTP error ranges, so the SMTP port 587 in an EMAIL error's params is no longer read as a status. | Found when a real SMTP attempt hit an `.invalid` host. |

There are 16 new configuration properties, 33 in all, every one of them off or empty by default:
- chatbot: `chatbotActive`, `botAppId`, `botAppSecretSecret`, `botDirectLineSecret`;
- IMAP: `imapHost`, `imapFolder`, `imapPollingInterval`;
- push: `pushActive`, `pushSourceName`;
- approvals: `approvalTimeoutSeconds`, `approvalMaxWaitSeconds`, `defaultApprovalChannel`, `defaultApprover`, `defaultApprovalTarget`, `approvalAcknowledgements`;
- test: `testMode`.

## Design: how "ask and wait" works

- **Asynchronous** (VEHs, long approvals):
  - `requestApproval`, or a `PUBLISH` to `Hub/RequestApproval`, posts the request through the delivery log and its retries.
  - A one-time scheduled topic event (`/com.vantiq.accel.notify.Hub/approvalTimeout`) handles expiry.
  - The decision is published on `ApprovalDecided`.
- **Blocking**:
  - `awaitApproval` waits with the platform's `io.vantiq.Callback.invoke` on the callback `accel-notify-approvals`.
  - The `ApprovalWaiting` rule records each invocation id from the callback topic.
  - When the approval reaches a final status, `finishApproval` (an optimistic-concurrency update) calls `Callback.sendResponse` for every waiter.
  - The waiter re-checks the status after registering, to close the race.
- **`askApprover`** is the native `Event.request` path. It calls `Event.request("RequestApproval", {..., waitForDecision: true})`, and the handler rule requests, waits, then calls `Event.reply`.
- **Agents**: `answerUserInput`, called from the consumer's `a2a_requestUserInput` bridge. It covers skills run **outside** an A2A task (N24); inside a task, skills call `askApprover`.
- **Mobile approvals, reminders and escalation are left to native Notify, Escalate and EscalateState.** The README says so.
- **Not built:** a signed REST approval link. Email link scanners (such as Microsoft Safe Links) fetch links before the user does, so a one-click GET would approve things. A safe version needs a confirmation page (a Client) and a public procedure, which isn't worth it for 0.2.0.

## Tests (every send mocked)

The scenario driver, run in Test and in Test2, sends inbound events in the documented shapes with native `Test.sendMockSourceEvent`:
- a Bot Framework `message` activity: `type`, `text`, `channelId`, `from {id, name}`, `conversation`, `recipient`;
- an IMAP event: `messageId`, `from[]`, `subject`, `text`, `folder`, `attachments`.

| Run | Mode | Result |
|---|---|---|
| Test (author) | `testMode` dry run, every channel inactive | 44/44 |
| Test (author) | native Mock Mode (`setTestMode(true)`), email, chatbot and push active | 21/21 (notify, Teams, email suites) |
| **Test2 (installed)** | `testMode` dry run, every channel inactive | **44/44** |

Checks covered:
- **Outbound:**
  - chatbot sends to `msteams` and `slack`, carrying service and channel;
  - push to users and a group, with the payload, mocked and storing **no** `ArsPayloadMessage`;
  - recipient validation;
  - the 0.1.0 retry path (fail once, then sent on the scheduled retry).
- **Teams round trip:**
  - the request is posted through the bot with its code;
  - a repeated `requestId` returns the same approval;
  - a reply from **Sam Ray** (not the approver) is refused and recorded as `notApprover`, and acknowledged in the same conversation;
  - Pat Lee's `<at>HubBot</at> approve <code> fine by me` approves, with comment "fine by me", and `ApprovalDecided` carries `context.orderId`;
  - the decision is acknowledged;
  - a second reply is a `duplicate` and changes nothing;
  - an unrelated chat message is ignored.
- **Slack card submit:** a `value` object of `{approvalCode, decision, comment}` with empty text rejects the approval. A reply without a code applies to the approver's only pending approval. Custom options give status `decided`.
- **Email round trip:**
  - the subject carries `[APR-<code>]`, and the message has an HTML body;
  - unrelated mail is ignored;
  - a reply from another address is refused;
  - "Reject - over budget" from `Pat Lee <PAT@...>` (an address that differs only in case) rejects, with the comment "over budget";
  - an email confirmation is sent;
  - an auto-reply gets **no** answer, so there's no mail loop.
- **Timeout:** a 60 s approval expires at about 62 s. `ApprovalDecided` reports `expired`, and a late reply is recorded as `late` and acknowledged.
- **Waits:**
  - `awaitApproval` returned about 0.7 s after the reply (5.7 s wall time);
  - a 3 s wait returns `pending` with `waitTimedOut: true`;
  - `cancelApproval` publishes `cancelled`.
- **`askApprover` (`Event.request`):** returned the rejection with its comment and context in 3.4 s, and passes validation errors through.
- **`requestUserInput`:** a scratch agent's skill, run as a procedure, called `requestUserInput(question, contextId)`.
  - Its bridge reached `answerUserInput`, the approval was answered over mocked Teams, and the skill got `approved: true`.
  - This works with Object request data and with a String question routed by the `default...` properties, in Test and Test2.
  - The same skill run through **A2A** returned `input-required` to the caller instead (N24).
- **Installed-namespace specifics, in Test2 before the dry run:**
  - `setTestMode` fails with the new `installedSources` message;
  - a push send on an inactive channel is `skipped`;
  - an approval on the inactive chatbot channel is `undeliverable`.

## Unverified live, and what the user must set up

Nothing below has run against a real provider. The README's "Live test checklist" repeats it.

| Path | Needs |
|---|---|
| Teams and Slack approvals and the chatbot channel | An Azure Bot registration with App ID, App Secret (a Secret) and a Direct Line key (a Secret); the Teams and Slack channels added to the bot; the bot's messaging endpoint set to the URL `healthCheck` shows; the bot added to the target channel; the approver's real `from.id` or name. Also unknown: whether an arbitrary send (`{text, service, channel}`) reaches a Teams channel by name. |
| Email approvals (IMAP) | A test mailbox with SMTP and IMAP on the same account, a dedicated folder, and the mailbox password in a Secret |
| Push | A Vantiq mobile app user signed in on a device, or a custom app with its own PUSH_NOTIF source |
| Teams webhook, Slack Web API, SMS (from 0.1.0, still O7) | A Workflows webhook URL, a Slack app with `chat:write`, and a Twilio account with a verified number |
| Teams card buttons | Untested: `Action.Submit` and `imBack` should arrive as `message` activities, and `Action.Execute` won't (CHATBOT drops `invoke` activities). The hub posts text only. |

## Findings for the coordinator (N18 onwards; N1–N17 are in the 0.1.0 notes below)

**Bugs to report:**

- **N18 (bug):** calling the String method `match(...)` with a `regExp()` in one procedure saves cleanly, with no `vailErrors`. But at its first execution, the **whole service** fails to compile into Groovy: `Unexpected input: '{' ... return Maybe.defer {`. Every procedure in the service then fails, including ones that never call it.
  - Found by bisecting: stubbing that procedure fixed it, and restoring every other procedure kept it fixed.
  - Workaround: `indexOf`/`substring` plus `matches(regExp(...))`.
  - Standards §6 says "`matches()`, `match()` and `replace()` accept `regExp()` (verified)". Narrow that to `matches` and `replace`, and add a "don't use `match()`" rule.
- **N19 (gap, important for every sending asset):**
  - `Test.startSourceMocking` on an **installed** source fails with `io.vantiq.installed.resource.update`.
  - A `mockMode` overlay through `configurationMappings` is stored, but **not honored**. The configured view says `mockMode: false`, and a real SMTP attempt was made (it failed on the `.invalid` placeholder host, as designed).
  - So native Mock Mode can't be used in a consumer namespace.
  - Standards §9 item 7 ("tested with `Test.startSourceMocking`, with the sources active and in mock mode") holds only in the author namespace. Consumer-side mocked tests need an install-time dry-run switch, as the hub now has.
  - 0.1.x `setTestMode` never worked for consumers.
- **N20:** `Notification.sendPayload` on a mocked PUSH_NOTIF source. The push goes to the mock publish procedure, which receives `{to, title, body, data}`. But the `ArsPayloadMessage` is **still stored** for the recipients, so their mobile apps would show it. A mocked push must not call `sendPayload`.
- **N24 (corrects the Agent Starter Kit's F15):**
  - Outside an A2A task, `io.vantiq.ai.Agent.requestUserInput(data)` without a `contextId` fails with `io.vantiq.validation.value.required ... contextId`.
  - With a `contextId`, the agent's `a2a_requestUserInput` bridge is called, but its `requestContext` argument is **null**.
  - **Inside** an A2A task, the request always returns `input-required` to the caller, even with a `contextId`, so the bridge isn't used.
  - There, an Object `requestData` fails the task with `ClassCastException: LinkedHashMap cannot be cast to String`, so only a String works.

**Platform behaviour (proposed additions to FINDINGS and the standards):**

- **N21:** `Test.sendMockSourceEvent` delivers to subscribers even while the source is inactive, and works on installed sources. The event path is `/sources/<name>/receive`, and the rule's event has `path` and `value`; `ev.name` throws.
- **N22:** `io.vantiq.Callback` works from VAIL as a wait across executions: `register(id)` (idempotent), `invoke(id, data, timeoutMs)` (blocks, and times out with `io.vantiq.rulemgr.execution.callback.timeout`), and `sendResponse(id, invocationId, response)` from any other execution.
  - `register` returns the topic `/topics/io.vantiq/services/Callback/<id with - turned into _>`.
  - Ids allow only letters, digits, `-` and `_`.
  - A packaged rule can subscribe to that topic because **a topic whose first segment contains dots isn't package-prefixed**, which refines N8. The rule's `resourceBinding` shows the resolved topic.
- **N23:** `Event.request` from a service procedure to the service's own inbound event works when a VAIL rule implements the event: `Event.reply` returns the value, even when the rule blocks in `Callback.invoke` for several seconds. A rule that calls a private procedure reports `procedure.not.visible` at insert time; that clears once the service lists the rule (in `implementingResource` or `internalEventHandlers`).
- **N25:** overlays of a mapping that a newer assembly version dropped stay in `system.resourceconfigs` after reconfiguration. The hub's generator now deletes its own overlays first, so the template in standards §4 should do the same.
- **N26:** a real EMAIL publish failure, against an `.invalid` host, gives code `com.accessg2.ag2rs.email.publish.fault`, a message naming the server and the DNS error, and the SMTP port among the integer params. It's the first real outbound error shape recorded (partial evidence for O7).
- **N27:** `Context.username()` in a procedure run with a token returns the token user's id (`c5ce9254-...`), which is what "Requested by" shows. Callers who want a name should put it in `context` or the question.

## Suggestions for shared files (this session didn't edit them)

- **README.md row:** `| Reliable outbound delivery (formerly Notification Hub) | [com.vantiq.accel.notify.Hub](com.vantiq.accel.notify.Hub/) | 0.2.0 | Published (catalog v3) and reinstalled in Test2 with its existing configuration, all channels inactive; healthCheck healthy. Adds Teams, Slack and email approval channels for native human-in-the-loop (Event.request, ApprovalDecided, a2a_requestUserInput bridge), chatbot and push channels, and an install-time testMode dry run. Mock-tested only (44/44 in Test2); live sends and replies need an Azure Bot, an IMAP mailbox and push test users. |`
- **FINDINGS:**
  - Add N18 and N19 as bugs. N19 is a gap with a big effect on testing.
  - Add N20 and N24 under "Sources" and "AI: agents", and correct the "`requestUserInput`" row using N24.
  - Add N21 to N23 under "VAIL" and "Services, events and install", N25 under "Assemblies", and N26 under the O7 item.
- **Standards:**
  - §6: replace "`match()` ... accept `regExp()`" (N18); add the Callback wait pattern and the dotted-topic rule (N22).
  - §9.7: say that consumer-side mocked tests need an install-time dry-run property, because native Mock Mode is refused on installed sources (N19).
  - §4: the generator template should delete its own overlays first (N25).
- **`secrets/`:** add the definitions of the two empty authoring Secrets above, with `secret: null`.
- **Enablement doc, "Out-of-the-box audit" tab:**
  - Approval step: implemented inside the Hub (0.2.0), Teams and Slack through CHATBOT text replies, email over IMAP, no signed link.
  - Hub row: the push channel is added, and the description now leads with what's native.

# 0.1.0 notes (2026-10-19)

Written by the session that built the asset, for the coordinator to merge into the shared docs.

### Status

- **Published** to `AssetReusability_Catalog` from `AssetReusability_Test` (2026-10-19 04:06 UTC, change log "0.1.0: first release...").
- **Installed** in `AssetReusability_Test2` with `emailActive`, `teamsActive`, `slackActive` and `smsActive` set to `false`. All four sources arrived inactive, `mockMode: false`, hidden.
- **`healthCheck()` in Test2:** `healthy: true`. `activeChannels: []`, plus the "no channel is active" warning. Each channel lists what it's missing: the settings, and the Secrets, which don't exist in Test2.
- Test2 install lock held from 04:06:40 to 04:08:15 UTC, then released.
- The folder is synced (`python -I tools/sync_project.py com.vantiq.accel.notify.Hub`, 41 files).
- **No LLM use** and no OpenAI calls, so this asset has no spend to log.

### What's in the assembly (39 resources)

| Resource | Visible | Notes |
|---|---|---|
| Service `com.vantiq.accel.notify.Hub` | yes | `notify`, `broadcast`, `listChannels`, `channelStatus`, `getDeliveries`, `retryDelivery`, `retryPending`, `setTestMode`, `healthCheck`, plus 14 private helpers |
| Types `DeliveryLog`, `MockOutbox` | yes | Standard types. `expiresAfter` is 30 days for DeliveryLog and 1 day for MockOutbox. |
| README `com/vantiq/accel/notify/Hub/README.md` | yes | |
| Sources `EmailChannel` (EMAIL), `TeamsChannel` (REMOTE), `SlackChannel` (REMOTE), `SmsChannel` (SMS) | no | All `active: false`. `mockProcedures` are preset to the HubMock handlers, with `mockMode: false`. |
| Service `HubMock` | no | `mockPublish` and `mockQuery` (public, as the source manager requires) and the private `capture` |
| Service `HubAssembly` | no | `generateResourceConfigs`, which is the assembly's `customGenerationProcedure`, and the private `setting` |
| Rule `com.vantiq.accel.notify.Hub.RetryDue` | no | Internal handler of Hub. Fires on the topic `/com.vantiq.accel.notify.Hub/retry`. |

There are 17 configuration properties: one `<channel>Active` per channel, the connection settings, four Secret-typed properties, and `maxAttempts` and `retryDelaySeconds`. No `dependentAssemblies`.

### Design decisions

1. **Channel choices.**
   - Teams uses a **Workflows webhook** through a REMOTE source. The whole URL is the credential, referenced as `uri: "@secrets(<name>)"`.
   - Slack uses the **Web API `chat.postMessage`** with a bot token (`accessToken` + `accessTokenType: secret`), so recipients are real channel or user IDs.
   - Email and SMS use the EMAIL and SMS source types.
   - I didn't use CHATBOT (Azure Bot Service). It needs an Azure bot per tenant, and arbitrary sends depend on a channel mapping the bot builds when it joins a channel. That's heavy for one-way notifications.
2. **Credentials through Secret-typed properties.** This needed a `customGenerationProcedure` (finding N1). Each channel's whole source `config` is generated from the settings and Secret names.
3. **Placeholder values.** Unset settings become `*.notconfigured.invalid` hosts or `NOTCONFIGURED`. `.invalid` can never resolve (RFC 2606), so an accidentally activated, unconfigured source can't reach anything. `healthCheck` reports these values as missing.
4. **Retry.**
   - The first attempt runs inline.
   - A transient failure is followed by `PUBLISH ... TO TOPIC "/com.vantiq.accel.notify.Hub/retry" SCHEDULE {interval}`, with exponential backoff, until `maxAttempts`.
   - The `RetryDue` rule claims the delivery with an optimistic-concurrency update and retries it.
   - `retryPending()` is a safety net, and `retryDelivery()` is the manual path.
   - A scheduled procedure would have forced a stateful service, so I used scheduled events instead.
5. **Test mode** (`setTestMode`) calls `Test.startSourceMocking` with the HubMock handlers, which capture sends into `MockOutbox`. The markers `[mock:fail-transient]`, `[mock:fail-once]` and `[mock:fail-permanent]` simulate failures. Test mode doesn't change activation (finding N4).

### Testing: what ran, what was mocked, what wasn't tested

Every one of the 28 procedures compiled with no `vailErrors`. Each one ran, directly or through the public procedures.

**With the sources inactive** (author namespace Test, and Test2): `notify` and `broadcast` returned `skipped` with `com.vantiq.accel.notify.channelInactive`, and nothing was sent. These also ran: validation errors (unknown channel, blank message, non-E.164 number), `healthCheck`, `listChannels`, `channelStatus`, `getDeliveries`, and `retryDelivery` for unknown and already-sent ids.

**Mocked sends** (Test only). All four sources were in mock mode and activated through the authoring `system.assemblyconfigs`, with placeholder hosts and empty Secrets.

| Test | Channel | Result |
|---|---|---|
| `notify` to 2 recipients with html, a CSV attachment and an extra `incidentId` | email | sent, `mocked: true`. The capture had `{text, html, attachments, to, subject}`. |
| `notify` with an Adaptive Card | teams | sent, mocked. The card shape was correct. |
| `notify` to 2 recipients | slack | 2 deliveries, both sent and mocked. Each was `chat.postMessage` with `{channel, text}`. |
| `notify` | sms | sent, mocked. `{body: "subject: message", to}` |
| `broadcast` to all 4 channels (sms recipient given as a string) | all | 5 deliveries sent and mocked under one notificationId |
| `[mock:fail-once]` | slack and email | 503 or timeout, retry scheduled at 5 s, then sent on attempt 2 |
| `[mock:fail-transient]` | sms | Retried at 5 s and 10 s, then `failed` after 3 attempts |
| `[mock:fail-permanent]` | teams | HTTP 400, `failed` at once with no retry |
| `retryPending()` | | Picked up 2 stale due deliveries |
| `retryDelivery()` | | A failed delivery got one more attempt, and a skipped one was sent after activation |
| `setTestMode(true)` / `setTestMode(false)` | all | Turned mocking on and off for all 4 sources |
| `HubAssembly.generateResourceConfigs` | | Ran on every authoring `assemblyconfigs` save, and at the catalog install in Test2 |

No real message was sent at any point. Afterwards the Test sources were set back to inactive with mocking off, and the authoring `assemblyconfigs` was reset to `{}`. Test records were deleted in Test and Test2.

**Not tested** (needs real accounts and the user's consent):

- Real delivery through SMTP, a Teams webhook, the Slack API and Twilio. The payload formats follow the VIA docs and the providers' public APIs.
- The real error shapes:
  - The REMOTE status-error `params` order is from the VIA docs. The classifier scans `params` for an HTTP status.
  - How Twilio and SMTP failures surface from `PUBLISH`.
- Activating sources with real Secrets.
- Email attachments by `ref` (only literal `content` was tried).
- Two retries racing for the same delivery. The optimistic-concurrency claim only ran single-threaded.
- Retries surviving a server restart. Scheduled events are stored, but this wasn't exercised.
- Whether test mode survives a reinstall.
- A caller with only the `user` profile (see N17).

### Findings for the coordinator

Verified on test.vantiq.com 1.45.0-SNAPSHOT, 2026-10-19.

**Possible bugs to report:**

- **N6 (bug):** passing one private procedure's result straight into another, as in `Svc.summarize(Svc.attempt(x))` with both PRIVATE STATELESS, compiles but throws at runtime **after the inner call completes**:
  - `ClassCastException: class java.util.LinkedHashMap cannot be cast to class io.reactivex.rxjava3.core.MaybeSource`.
  - The same calls in two statements work.
  - The snapshot reports the outer *public* call site, because private procedures get no snapshot of their own. That makes it hard to find.
- **N7 (bug, minor):** `UPDATE system.sources(active: true) WHERE name == x` in VAIL throws `NullPointerException` in `NameUtils.parseNameWithPackage`. `UPSERT system.sources(name: x, active: true)` works.

**Platform behaviour (proposed additions to FINDINGS and the standards):**

- **N1, a correction to standards §4:** a Secret-typed configuration property mapped to a source credential doesn't work on its own.
  - The overlay stores the **bare Secret name** (verified in `system.resourceconfigs`).
  - Typed-secret fields (`password`, `accessToken` or `twilioAuthToken` with `...Type: "secret"`) reject a bare name with `io.vantiq.sourcemgr.source.config.secret.invalid` ("does not contain a valid reference to a secret"). They need `/system.secrets/<name>`, and `@secrets(...)` fields need `@secrets(<name>)`.
  - LLM `config.apiKeySecret` takes a bare name, which is why AI Foundation works.
  - Workaround (verified at catalog install in Test2): a `customGenerationProcedure` that copies `AssemblyGeneration.generateAssemblyResourceConfigs` and adds derived values. Here it builds the whole source `config` and maps it to `config`.
  - See `HubAssembly_generateResourceConfigs.vail`; it could become a shared pattern.
  - Suggested standards text: "For sources, map Secret-typed properties through a customGenerationProcedure that writes `/system.secrets/<name>`."
- **N2:** `customGenerationProcedure` runs when a `system.assemblyconfigs` is saved in the author namespace, and at `Subscriber.installAssembly` in the consumer. Properties with no mapping of their own (used only by the generator) are accepted.
- **N3:** the VAIL statement `SELECT ONE FROM system.sources WITH configure = true WHERE name == x` returns the **configured** view (overlays applied). A plain select shows the authored values. This isn't in the VIA docs. `ResourceAPI.executeOp` `selectOne` with `options.configure` ignores the option, and `select` rejects it. It's the way for a `healthCheck` to see install-time configuration (it extends F15).
- **N4:** the assembly overlay's `active` wins at runtime. After `UPSERT system.sources(active: true)`, the stored value says true but the source stays inactive while the overlay says false. Activation of an installed source can only be changed by reinstalling.
- **N5:** a mocked source must be **active**: `PUBLISH` to an inactive source in mock mode fails with `io.vantiq.sourcemgr.source.not.active`. In mock mode, activating doesn't contact the provider.
- **N8:** a **packaged rule qualifies topic names**: in `package com.vantiq.accel.notify.Hub`, `WHEN EVENT OCCURS ON "/topics/retry"` subscribes to `/com.vantiq.accel.notify.Hub/retry`. The rule's `resourceBinding.optionalResources` shows the resolved name. `/topics//abs/path` is prefixed too. A `PUBLISH` from a procedure with a leading `/` is not prefixed, so publish to the qualified name. This isn't in the VIA docs; my first version never fired, with no error.
- **N9:** `Hash.sha256` returns bytes. Stored in a String property they become `"[80, -77, ...]"`, and `==` never matches. Use `Encode.base64(Hash.sha256(x))`.
- **N10:** `@secrets(<name>)` works inside a REMOTE `uri`. A probe Secret holding an `.invalid` URL made the request fail DNS on that host, so the substitution happened.
- **N11:** the mock procedure arguments:
  - `pubDesc` is the PUBLISH message merged with the USING fields.
  - `queryDesc` is the WITH options.
  - Neither includes the source name.
  - Exceptions thrown by a mock procedure reach the PUBLISH or SELECT caller, which makes simulated failures possible. Each one also writes an `ArsRuleSnapshot`.
- **N12:** packaged VAIL needs `import service Test` and `import service Utils` to call those system services. Without them they resolve to `<package>.Test`. `Hash`, `Encode`, `ResourceConfig`, `Context` and `Math` work without an import.
- **N13:** install doesn't check that Secret-typed values or defaults exist. Test2 installed fine without the four Secrets, and `healthCheck` reports them as missing.
- **N14:** types listed in `visibleResources` arrive with `isHidden: false`, and the rule is copied too (this extends F16).
- **N15:** `ResourceConfig.getOrDefault` works in a **PRIVATE** procedure when the mapping targets that procedure. One private `retryPolicy()` serves every caller.
- **N16:** `scheduledProcedures` require a stateful service. One-time scheduled topic events (`PUBLISH ... SCHEDULE {interval}`) plus a rule are a stateless alternative for delayed retries.
- **N17:** new standard types get `userAccessLevel: ars_readOnly`, so a caller with only the `user` profile can't write `DeliveryLog`. The standards might say how assets that write logs should handle this, for example with `profiles` on the procedure, or a custom access level.

### Suggestions for shared files (not edited by this session)

- **README.md index row:** `| Notification Hub | [com.vantiq.accel.notify.Hub](com.vantiq.accel.notify.Hub/) | 0.1.0 | Published and installed in Test2 with all channels inactive; healthCheck healthy. Email/Teams/Slack/SMS sends tested only in test mode (mocked); no real provider calls yet. |`
- **`secrets/`:** this session created four **empty** authoring Secrets in Test, `com.vantiq.accel.notify.EmailPassword`, `com.vantiq.accel.notify.TeamsWebhookUrl`, `com.vantiq.accel.notify.SlackBotToken` and `com.vantiq.accel.notify.TwilioAuthToken`, so the authored sources save. Add their definitions (with null values) to `secrets/` if you keep that folder complete.
- **ASSET_STANDARDS §4:** correct the "map it to the source's credential path" line (N1). Add the "packaged rules qualify topic names" rule (N8) and the "no nested private calls" workaround (N6) to §6.
