# Reliable outbound delivery (`com.vantiq.accel.notify.Hub`) 0.3.0

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/notify/Hub/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.3.0 files on 2026-11-23.

## What it does

Formerly Notification Hub. It asks a designated approver for a decision and records who decided, in three ways:
- in the app (`app`, since 0.3.0): the approver decides on an operator screen or in the Vantiq mobile app under their own Vantiq login, and nothing is sent;
- by chat reply on Teams or Slack, through an Azure Bot;
- by email reply.

Chat and email replies are matched by a 6-character code. All approvals sit behind native hooks: the `RequestApproval` and `ApprovalDecided` events, `Event.request`, and the agent `a2a_requestUserInput` bridge.

It also puts one call (`notify`, `broadcast`) over Vantiq's EMAIL, REMOTE (Teams Workflows webhook, Slack Web API), SMS (Twilio), CHATBOT (Azure Bot Service) and PUSH_NOTIF sources, and adds what they lack: a delivery log, transient and permanent error classes, retries with backoff, and an install-time dry run. It calls no model and depends on no other assembly.

It doesn't:
- handle reminders, escalation, quorum, group approvers or delegation (use the native Escalate and EscalateState patterns);
- ship an operator screen: your Client calls `listMyApprovals` and `decideApproval`;
- confirm that a message reached the person: `sent` means the provider accepted it.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.notify.Hub`:
- `notify(channel: String, recipients: String[], subject?: String, message: String, data?: Object): Object`: sends on `email`, `teams`, `slack`, `sms`, `chatbot` or `push` and returns `{notificationId, channel, status, counts, deliveries}`, status `sent`, `retrying`, `partial`, `failed` or `skipped`. Throws `com.vantiq.accel.notify.invalidRequest` and sends nothing for an unknown channel, a blank message, a malformed recipient or more than 100 recipients. Teams takes an empty `recipients`.
- `broadcast(recipientsByChannel: Object, subject?: String, message: String, data?: Object): Object`: the same over several channels, keyed by channel name, under one `notificationId`. Every channel is validated before any is sent.
- `listChannels(): Object[]` and `channelStatus(channel: String): Object`: per channel, the source, recipient format, active, configured, ready and test-mode state, Secret names and anything missing; `channelStatus` adds 24-hour counts and throws `invalidRequest` for an unknown channel.
- `getDeliveries(notificationId?: String, channel?: String, status?: String, limit?: Integer): Object[]`: the log, newest first, `limit` 1 to 500 (default 50).
- `retryDelivery(deliveryId: String): Object`: retries now; a `failed` or `skipped` delivery gets exactly one more attempt, and a `sent` one comes back with a `note`. Throws `com.vantiq.accel.notify.deliveryNotFound`. `retryPending(): Object` runs up to 100 due retries, as a safety net after downtime.
- `setTestMode(enabled: Boolean, channels?: String[]): Object`: native Mock Mode. Where the hub was installed it always throws `com.vantiq.accel.notify.installedSources` (B21); use the `testMode` setting.
- `healthCheck(): Object`: returns `{healthy, hubVersion, testMode, activeChannels, readyChannels, approvalChannels, app, approvals, issues, warnings, channels, ...}`. `approvalChannels` lists `app` first. `app` is `{ready, decisionRule, ruleActive, unappliedDecisions}`. Each channel shows its Secret names, whether they exist, and the chatbot's messaging endpoint. Run it after install and after any configuration change.
- `requestApproval(channel: String, approver: String, question: String, target?: String, options?: String[], context?: Object, timeoutSeconds?: Integer, requestId?: String): Object`: creates the approval and returns the pending summary at once. `channel` is `app`, `email`, `teams` or `slack`.
  - For `app` nothing is sent, and `approver` is the person's Vantiq username, the id `Context.username()` returns for them; sign-in and display names are refused.
  - Chat needs `target`, the conversation the bot posts in.
  - A pending approval with the same `requestId` is returned instead of a second request. Throws `invalidRequest` for bad input. If an email or chat request can't be delivered, the approval ends `undeliverable` at once.
- `decideApproval(approvalId: String, decision: String, comment?: String): Object`: the in-app decision, called from a Client under the approver's own login. It takes no identity: it adds an `AppDecision` record, and the hub's rule reads the decider from that record's server-set `ars_createdBy`.
  - It returns `{decisionId, outcome, approval}` within about 10 seconds. `outcome` is `recorded`, `notApprover`, `duplicate`, `late`, `invalidOption`, `wrongChannel`, `unknownApproval`, or `submitted` when the result wasn't ready in time.
  - `decision` must be exactly one of the options; no synonyms. `comment` is at most 500 characters.
  - Throws `approvalNotFound`, and `invalidRequest` for a blank or multi-word decision.
- `listMyApprovals(status?: String, limit?: Integer): Object[]`: the caller's own `app` approvals, newest first; `status` defaults to `pending` (or `all`), `limit` 1 to 200. Only reads.
- `whoAmI(): Object`: the caller's `{username, preferredUsername}`, so a screen can show people the id an approval needs.
- `awaitApproval(approvalId: String, timeoutSeconds?: Integer): Object`: blocks until a final status or the timeout, capped at `approvalMaxWaitSeconds`, then returns `pending` with `waitTimedOut: true`. Throws `com.vantiq.accel.notify.approvalNotFound`.
- `askApprover(channel: String, approver: String, question: String, target?: String, options?: String[], context?: Object, timeoutSeconds?: Integer): Object`: asks and waits in one call through `Event.request` on `RequestApproval`; rethrows its validation error.
- `answerUserInput(userRequest?: Any, requestContext?: Any): Object`: the body of your agent's `a2a_requestUserInput` bridge. Takes a question, or `{question, channel, approver, target, options, timeoutSeconds, context}`; a missing route comes from the `default...` settings. Returns the `askApprover` result plus `answer`, the decision and comment.
- `getApproval(approvalId: String): Object`: by approvalId or code, the summary plus `history` (each reply or in-app decision with its sender and outcome) and `historyDropped`; throws `approvalNotFound`. `listApprovals(status?: String, approver?: String, limit?: Integer): Object[]` lists them newest first.
- `cancelApproval(approvalId: String, reason?: String): Object`: sets `cancelled`, publishes `ApprovalDecided` and answers waiting callers. A finished approval comes back unchanged. Throws `approvalNotFound`.

The approval summary is `{approvalId, code, status, decision, approver, decidedBy, decidedByName, channel, target, question, options, comment, context, requestId, requestedBy, requestedAt, expiresAt, decidedAt, deliveryId, deliveryStatus}`. Final statuses: `approved`, `rejected`, `decided` (a custom option), `expired`, `cancelled`, `undeliverable`.
- `decidedBy` is, by channel:
  - app: the decider's Vantiq username;
  - chat: the sender's Bot Framework `from.id`;
  - email: the bare address.
- `decidedByName` is a label only: the in-app sign-in name or the chat display name.
- `requestedBy` is a username id, not a name (N27), so put a readable name in `context`.

The history keeps the request and the newest 49 entries.

Events:
- `RequestApproval` (inbound): publish the `requestApproval` arguments as an Object to `com.vantiq.accel.notify.Hub/RequestApproval`, for example from a VEH PublishToService task. A plain publish gets no reply, and one that fails validation is dropped without an `ApprovalDecided`.
- `ApprovalDecided` (outbound, `/services/com.vantiq.accel.notify.Hub/ApprovalDecided`): fires when an approval reaches a final status. Payload: the approval summary. Not reliable: after downtime, reconcile with `listApprovals` and `getApproval`, matching on `requestId` or `context`.

Types, written only by the hub:
- read-only for the `user` profile:
  - `com.vantiq.accel.notify.DeliveryLog`: one row per delivery with recipients, message, `data`, attempts and errors; 30 days.
  - `com.vantiq.accel.notify.Approval`: one row per approval with its history; 90 days.
  - `com.vantiq.accel.notify.MockOutbox`: dry-run captures; 1 day.
- `com.vantiq.accel.notify.AppDecision`: one row per in-app decision attempt; 90 days. The `user` profile may insert rows and read its own, never update or delete them (access level `decisionWriter`).

Other visible resources: the README document, and this file as the document `com/vantiq/accel/notify/Hub/AGENTS.md`.

Hidden names you need:
- the sources `com.vantiq.accel.notify.ChatBotChannel` and `com.vantiq.accel.notify.EmailChannel`, for `Test.sendMockSourceEvent` and the bot's messaging endpoint;
- the rule `com.vantiq.accel.notify.Hub.AppDecisionIn`, which applies in-app decisions.

`com.vantiq.accel.notify.HubMock` (`mockPublish`, `mockQuery`, `mockPush`) is public only because the source manager calls it. `com.vantiq.accel.notify.HubAssembly.generateResourceConfigs` is the install generator. Callers use neither.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23). In-app approvals need no setting.

| Setting | Type | Default | Effect |
|---|---|---|---|
| `emailActive` | Boolean | `false` | Activates the email channel (SMTP) |
| `emailHost` | String | empty | SMTP host. The hub signs in with a password, so Microsoft 365 and Outlook.com mailboxes can't be used |
| `emailPort` | Integer | `587` | SMTP port; 465 with `emailSsl` |
| `emailSsl` | Boolean | `false` | Implicit TLS; leave false for STARTTLS on 587 |
| `emailUsername` | String | empty | Mail account user, for SMTP and IMAP |
| `emailPasswordSecret` | Secret | `com.vantiq.accel.notify.EmailPassword` | Secret with the mail password, also used for IMAP |
| `emailFrom` | String | empty | Sender when a notification doesn't set `data.from` |
| `imapHost` | String | empty | IMAP host (port 993, TLS) for email approval replies; empty means email approvals can't be answered |
| `imapFolder` | String | `INBOX` | Folder replies arrive in. Every unread message there is read and marked seen, so give the hub its own |
| `imapPollingInterval` | Integer | `60` | Seconds between mailbox checks |
| `teamsActive` | Boolean | `false` | Activates the Teams webhook channel, outbound only |
| `teamsWebhookSecret` | Secret | `com.vantiq.accel.notify.TeamsWebhookUrl` | Secret with the whole webhook URL, signature included |
| `slackActive` | Boolean | `false` | Activates the Slack `chat.postMessage` channel, outbound only |
| `slackBotTokenSecret` | Secret | `com.vantiq.accel.notify.SlackBotToken` | Secret with the bot token (`chat:write`) |
| `smsActive` | Boolean | `false` | Activates the Twilio SMS channel; needs an upgraded Twilio account |
| `twilioAccountSid` | String | empty | Twilio Account SID |
| `twilioAuthTokenSecret` | Secret | `com.vantiq.accel.notify.TwilioAuthToken` | Secret with the Twilio auth token |
| `twilioFromPhone` | String | empty | Sending number, E.164 |
| `chatbotActive` | Boolean | `false` | Activates the CHATBOT channel, which carries Teams and Slack approvals |
| `botAppId` | String | empty | The Azure Bot's Microsoft App ID |
| `botAppSecretSecret` | Secret | `com.vantiq.accel.notify.BotAppSecret` | Secret with the bot's App Secret |
| `botDirectLineSecret` | Secret | `com.vantiq.accel.notify.BotDirectLineSecret` | Secret with a Direct Line secret key |
| `pushActive` | Boolean | `false` | Activates the hub's own push source (Vantiq mobile app) |
| `pushSourceName` | String | `com.vantiq.accel.notify.PushChannel` | PUSH_NOTIF source for push; name your own for a custom app |
| `maxAttempts` | Integer | `3` | Attempts per delivery, the first included, on transient errors; 1 to 10 |
| `retryDelaySeconds` | Integer | `30` | First retry delay, doubled for each later one; 1 to 3600 |
| `approvalTimeoutSeconds` | Integer | `3600` | Default approval expiry; 60 to 604800 |
| `approvalMaxWaitSeconds` | Integer | `900` | Cap on blocking waits in `awaitApproval`, `askApprover` and `answerUserInput`; 10 to 3600 |
| `defaultApprovalChannel` | String | empty | Channel `answerUserInput` uses when the agent names none: `app`, `email`, `teams` or `slack`. Empty refuses such a request |
| `defaultApprover` | String | empty | Approver `answerUserInput` uses: a Vantiq username for `app`, an address, or a chat id |
| `defaultApprovalTarget` | String | empty | Teams or Slack conversation `answerUserInput` uses |
| `approvalAcknowledgements` | Boolean | `true` | Answer replies: in chat for every outcome, by email only for a recorded decision |
| `testMode` | Boolean | `false` | Dry run: every send, approval request and acknowledgement goes to `MockOutbox`, active channel or not, and no source is called. In-app approvals behave the same either way |

Secrets the person creates before installing: one per channel used, named after the defaults above or passed in the `...Secret` settings: the mail password, the whole Teams webhook URL, the Slack bot token, the Twilio auth token, the bot's App Secret and a Direct Line key. Install doesn't check that they exist (N13); `healthCheck` does.
Dependencies: None.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- For an operator screen, build a Client that lists `listMyApprovals()` and calls `decideApproval` from a button, under the signed-in person's login. Show the approval's `code` as a reference people can read out. Never pass a user name or id to the hub from the Client: there is no parameter for it, and the hub ignores any field that claims one.
- Subscribe to `ApprovalDecided`, publish `RequestApproval` from a VEH, and carry your own ids in `context` and `requestId`. Give a governed action its key in `context` (the ITSM asset reads `context.ticketKey`).
- A `user`-profile caller can't write `DeliveryLog` or `Approval` (N17). So it can't ask, send or cancel directly; call the hub from your own procedure that runs with a developer profile. Whether such a caller can create approvals through `askApprover` or the `RequestApproval` event, which run in the hub's rule, is unchecked (finding 11).
- `HubAssembly.generateResourceConfigs` builds each source's `config`, writing every Secret-typed setting as `/system.secrets/<name>` or `@secrets(<name>)`, because a Secret name mapped straight onto a source credential is refused (N1). Reuse that pattern in a new sending asset. It deletes and rewrites the hub's own overlays on every install (N25), so hand edits to them don't survive.
- When copying approval code:
  - match chat replies on `from.id` (or `from.aadObjectId`), never `from.name`, and refuse approvers that aren't ids;
  - take an in-app decider from a server-set field such as `ars_createdBy` on an insert, never from a parameter, and give the `user` profile insert but not update on that type, because an update can rewrite `ars_createdBy`.
- If you change a public procedure's parameter descriptions, save the service too, because its `interface` keeps its own copy (N28).

## Known pitfalls

- In-app approval is verified for developer and admin callers only. Probes P2, P3 and P6 for callers with only the `user` profile haven't run. Until they do, it is unknown whether such a caller can add its decision record, whether the rule applies it, and whether `decideApproval` can wait for the outcome. Operators usually have only that profile, so don't promise in-app approval by operators as working.
- Every channel installs inactive. A send there is `skipped` with `com.vantiq.accel.notify.channelInactive`, and an email or chat approval ends `undeliverable`. A change to a `...Active` setting or a Secret's value takes effect only on a reinstall with the whole configuration (N4).
- `testMode: true` at install is the only dry run where the hub is installed: native Mock Mode is refused on installed sources, and a `mockMode` overlay is ignored, so a real send is attempted (B21). Captures show `mocked: true`. Simulate replies with `Test.sendMockSourceEvent`, which works on inactive sources (N21), and failures with `[mock:fail-transient]`, `[mock:fail-once]` or `[mock:fail-permanent]` in the message.
- An in-app approver is a Vantiq username, which is an opaque id on most servers, not the sign-in name: people can change their sign-in name, so it's never matched. Read the id with `whoAmI()` as that person.
- Teams and Slack approvers are ids only: Teams `29:...` or an Azure AD object id, Slack `U...` or `W...`, optionally with `:T...`. A display name gets `invalidRequest`, including in `defaultApprover` and from agents. These formats aren't confirmed against live Teams and Slack; the sender id of every reply is in `getApproval`'s history. An Azure Bot created after 31 July 2025 is single-tenant, and the CHATBOT source has no tenant ID setting, so whether it works is unconfirmed.
- `askApprover` and `answerUserInput` expire the approval when the wait ends, at most `approvalMaxWaitSeconds`, and the caller holds a thread while it waits on `io.vantiq.Callback` (N22). Use `requestApproval` plus `ApprovalDecided` for anything longer.
- Inside an A2A task, `requestUserInput` always returns `input-required` to the caller and the bridge isn't called: have the skill call `askApprover`. Outside a task it needs a context id, and the bridge gets `requestContext` as `null` (N24).
- Email approvals trust the `From` header (security finding 3), so they're only as safe as SPF, DKIM and DMARC at the mail server; prefer in-app approval for high-value decisions.
- Every namespace reader can read every delivery and approval, attachment content included, for 30 and 90 days (finding 8).
- Namespace developers and admins can write the approval store directly, on every channel; in-app approval protects against operators with the `user` profile and anyone outside the namespace, not against them.

## Don't

- Don't give `decideApproval` to an agent as a tool, and don't publish the `com.vantiq.accel.notify.Hub` service, which holds it, through the MCP short-name shim (`com.vantiq.accel.mcp.ServerKit`) or any other MCP server. A call made under a person's login decides for them.
- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead. Uninstalling the hub also deletes its delivery log and approvals, and Alert-to-Action declares it as a dependency.
- Don't send for real without the person's consent. Test with `testMode: true` and `.invalid` addresses; ask before activating a channel, reinstalling with `testMode: false`, or asking a real approver.
- Don't let an agent pick its approver: `answerUserInput` takes `channel`, `approver` and `target` from the agent's request (finding 5). In the bridge, pass only the question text, so the route comes from the `default...` settings.
- Don't call `generateResourceConfigs`, which drops the hub's overlays and leaves the channels on inactive placeholders until a reinstall (finding 10), or the `HubMock` procedures. Don't publish to the internal topics `/com.vantiq.accel.notify.Hub/retry` or `/com.vantiq.accel.notify.Hub/approvalTimeout`; a forged retry runs before it's due (finding 6).
- Don't insert into, update or delete `AppDecision` rows yourself, and don't deactivate or delete the `AppDecisionIn` rule: in-app decisions would stop being applied.

## See also

- README document `com/vantiq/accel/notify/Hub/README.md`, and `NOTES.md` (build log, in-app approval design and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/sources/manifest.txt`, `vantiq://via/services/context/event-types.txt`, `vantiq://via/agents/manifest.txt`, `vantiq://via/clients/manifest.txt`, `vantiq://via/catalogs/instructions/subscribe.txt`.
