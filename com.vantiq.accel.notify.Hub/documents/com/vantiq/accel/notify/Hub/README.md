# Reliable outbound delivery (com.vantiq.accel.notify.Hub) v0.3.0, formerly Notification Hub

Vantiq already sends email, SMS, Teams and Slack messages and mobile push through its own sources. This assembly adds what those sources don't have, and an approval a person can tap:

- **In-app approval** (since 0.3.0, the recommended path). A designated approver decides on an operator screen or in the Vantiq mobile app, under their own Vantiq login. Your Client lists their approvals with `listMyApprovals` and records a button press with `decideApproval`. Nothing is sent outside Vantiq, and the decision is recorded under the approver's id as the server knows it, never under a name someone typed. See [In-app approval](#in-app-approval).
- **Reliable outbound delivery.** One call (`notify`, `broadcast`) over the EMAIL, SMS, REMOTE (Teams and Slack webhooks), CHATBOT and push sources. Every attempt goes into a delivery log, and failures are classified as transient or permanent. Transient failures are retried with backoff, and a dry-run test mode captures sends instead of delivering them.
- **Approvals over Teams, Slack and email**, when the approver isn't in a Vantiq screen. The reply is correlated to the pending approval by its code.

Every approval, whatever its channel, goes through Vantiq's native human-in-the-loop hooks:
- the `RequestApproval` and `ApprovalDecided` service events, for VEHs;
- `Event.request`, through `askApprover`, for procedures and for agent skills inside an A2A task;
- the agent `a2a_requestUserInput` bridge, so skills run outside A2A keep calling `requestUserInput`.

Every channel ships **inactive**. Nothing is sent until you activate a channel and give it its settings and Secrets. In-app approval needs no channel.

For AI coding assistants, the document `com/vantiq/accel/notify/Hub/AGENTS.md` sums up the interface, the configuration and the pitfalls.

## When to use native Vantiq instead

| You want | Use |
|---|---|
| A single send, without retries or a log | `PUBLISH` to your own source |
| Reminders and escalation | The Escalate and EscalateState activity patterns. |
| A mobile notification with a form, whose answer only your own flow uses | The Notify activity pattern. For an approval that another asset must verify, such as a governed ticket, use the hub's `app` channel: Notify runs only in the mobile app, and the records of its responses can be changed by any namespace user. |
| An agent asking its own initiator | `io.vantiq.ai.Agent.requestUserInput` inside an A2A task. It returns `input-required` to the caller, and there it always goes to the caller, never to a separate approver. |
| A two-way chat bot | The CHATBOT source on its own |

## What you get

| Resource | Kind | Purpose |
|---|---|---|
| `com.vantiq.accel.notify.Hub` | Service | Delivery: `notify`, `broadcast`, `listChannels`, `channelStatus`, `getDeliveries`, `retryDelivery`, `retryPending`, `setTestMode`, `healthCheck`.<br>Approvals: `requestApproval`, `awaitApproval`, `askApprover`, `answerUserInput`, `getApproval`, `listApprovals`, `cancelApproval`.<br>In-app approvals: `decideApproval`, `listMyApprovals`, `whoAmI`.<br>Events: `RequestApproval` (inbound), `ApprovalDecided` (outbound). |
| `com.vantiq.accel.notify.DeliveryLog` | Type | One record per delivery: recipients, message, status, attempts, errors and attempt history. Records expire after 30 days. |
| `com.vantiq.accel.notify.Approval` | Type | One record per approval: the question, the designated approver, the channel, the decision, who decided and when, and every reply received with its outcome. Records expire after 90 days. |
| `com.vantiq.accel.notify.AppDecision` | Type | One record per in-app decision attempt: the approval, the decision, the decider's id (`ars_createdBy`, set by the server) and sign-in name, and the outcome. Operators may add records and read their own, never change them. Records expire after 90 days. |
| `com.vantiq.accel.notify.MockOutbox` | Type | Sends captured in test mode. Records expire after 1 day. |
| `com/vantiq/accel/notify/Hub/README.md` | Document | This guide |

Hidden implementation:
- One source per channel: `EmailChannel`, `TeamsChannel`, `SlackChannel`, `SmsChannel`, `ChatBotChannel` and `PushChannel`, all in `com.vantiq.accel.notify`.
- The test-mode handlers (`HubMock`).
- Seven rules: retries, the `RequestApproval` handler, chat replies, email replies, in-app decisions (`AppDecisionIn`), approval timeouts, and waiting callers.
- The waiter type `ApprovalWaiter`.
- The install-time configuration generator (`HubAssembly`).

| Channel | Source type | Provider | Recipients | Messages sent | Approval replies |
|---|---|---|---|---|---|
| `email` | EMAIL | Any SMTP server, plus IMAP for replies | Email addresses, with or without a display name (see [Email addresses](#email-addresses)) | One message to all recipients | Yes, when `imapHost` is set |
| `teams` | REMOTE | Teams Workflows webhook | None: the webhook posts to the channel or chat it was created for | One Adaptive Card | No (use `chatbot`) |
| `slack` | REMOTE | Slack Web API `chat.postMessage` | Channel IDs (`C0123456789`), channel names (`#alerts`) or user IDs | One per recipient | No (use `chatbot`) |
| `sms` | SMS | Twilio | E.164 phone numbers (`+14155550123`) | One per recipient | No |
| `chatbot` | CHATBOT | Azure Bot Service, in Teams, Slack and the bot's other channels | `service:channel` pairs: `msteams:Approvals`, `slack:#ops-approvals` | One per recipient | Yes: approvals with `channel: "teams"` or `"slack"` go here |
| `push` | PUSH_NOTIF | Vantiq mobile app, through `Notification.sendPayload` | Vantiq user names, or `group:<name>` | One push to all users, one to all groups | No (use in-app approval) |

In-app approvals (`channel: "app"`) use none of these channels and no source.

## Before you install

- Vantiq 1.45 or later.
- For each channel you want, store its credentials in **Secrets** in the namespace you install into. Create each Secret in the IDE (**Administer > Secrets**) and paste the value there. Never put a value in a configuration property, a procedure or source control.

| Channel | What you need | Secrets hold |
|---|---|---|
| Email | SMTP host, port, user name and sender address. For approvals, IMAP on the same account and a mailbox or folder set aside for the hub. The hub signs in with a password, so the mailbox must accept one from a server: Gmail with an app password does; Microsoft 365 and Outlook.com don't, for IMAP or (from the end of December 2026) SMTP. | The mail password |
| Teams (webhook) | On the Teams channel, choose More options (...) > Workflows > **Send webhook alerts to a channel**, set who can trigger the flow to **Anyone**, and copy the webhook URL. The hub signs nothing, so a flow limited to your tenant refuses it; that's why the URL is kept in a Secret. The older Office 365 connector webhooks were retired in May 2026. | The **whole webhook URL**, which includes its signature |
| Slack (Web API) | A Slack app with the `chat:write` scope, installed to your workspace. Add `chat:write.public` to post in channels the bot hasn't joined. | The bot token (`xoxb-...`) |
| SMS | An upgraded (paid) Twilio account, its Account SID and a Twilio number of your own. A trial account can't send the hub's messages: it sends only Twilio's preset templates, from shared numbers, to at most five verified US numbers. For US recipients you also need a verified toll-free number or an A2P 10DLC registration, which takes days. | The Twilio auth token |
| Chatbot (Teams and Slack approvals) | An **Azure Bot** with its App ID and App Secret, a **Direct Line** channel, and the Teams and Slack channels added to the bot. After installing, set the bot's **Messaging endpoint** to `https://<your server>/private/chatbot/<namespace>/com.vantiq.accel.notify.ChatBotChannel`; `healthCheck` shows the exact URL. Add the bot to the channels where it posts requests. Azure has created only single-tenant bots since 31 July 2025, and the CHATBOT source has no tenant ID setting, so whether a new bot works with it is unconfirmed (see [Limits](#limits)). | The App Secret, and a Direct Line Secret Key |
| Push | Recipients who use the Vantiq mobile app. For your own iOS or Android app, create your own PUSH_NOTIF source and set `pushSourceName`. | None for the Vantiq app |

Name the Secrets after the defaults below so you don't have to set the `...Secret` properties, or use any names and set the properties. Install doesn't check that the Secrets exist; `healthCheck` does.

## Configuration

Every property is optional. A channel needs its `...Active` property set to `true`, plus the settings in its group. The hub's own generator writes the Secret references into the sources.

| Property | Type | Default | Description |
|---|---|---|---|
| `emailActive` | Boolean | `false` | Activates the email channel. |
| `emailHost` | String | none | SMTP server host name, for example `smtp.gmail.com`. |
| `emailPort` | Integer | `587` | SMTP port: `587` for STARTTLS, or `465` with `emailSsl`. |
| `emailSsl` | Boolean | `false` | Use implicit TLS (SMTPS), normally with port 465. |
| `emailUsername` | String | none | Mail account user name, for SMTP and IMAP. |
| `emailPasswordSecret` | Secret | `com.vantiq.accel.notify.EmailPassword` | The Secret holding the mail password. |
| `emailFrom` | String | none | Sender address, used when a notification doesn't set `data.from`. |
| `imapHost` | String | none | IMAP host for email approval replies, for example `imap.gmail.com`. Leave empty to send email only. Uses port 993 with TLS. |
| `imapFolder` | String | `INBOX` | Folder that approval replies arrive in. Every unread message there is read and marked seen, so give the hub its own mailbox or folder. |
| `imapPollingInterval` | Integer | `60` | Seconds between mailbox checks. |
| `teamsActive` | Boolean | `false` | Activates the Teams webhook channel. |
| `teamsWebhookSecret` | Secret | `com.vantiq.accel.notify.TeamsWebhookUrl` | The Secret holding the full Workflows webhook URL. |
| `slackActive` | Boolean | `false` | Activates the Slack Web API channel. |
| `slackBotTokenSecret` | Secret | `com.vantiq.accel.notify.SlackBotToken` | The Secret holding the bot token. |
| `smsActive` | Boolean | `false` | Activates the SMS channel. |
| `twilioAccountSid` | String | none | Twilio Account SID. |
| `twilioAuthTokenSecret` | Secret | `com.vantiq.accel.notify.TwilioAuthToken` | The Secret holding the Twilio auth token. |
| `twilioFromPhone` | String | none | The Twilio number to send from, in E.164 format. |
| `chatbotActive` | Boolean | `false` | Activates the chatbot channel, which carries Teams and Slack approvals. |
| `botAppId` | String | none | The Azure Bot's Microsoft App ID. |
| `botAppSecretSecret` | Secret | `com.vantiq.accel.notify.BotAppSecret` | The Secret holding the bot's App Secret. |
| `botDirectLineSecret` | Secret | `com.vantiq.accel.notify.BotDirectLineSecret` | The Secret holding a Direct Line Secret Key. |
| `pushActive` | Boolean | `false` | Activates the hub's own push source (Vantiq mobile app). Not needed when `pushSourceName` names your own source. |
| `pushSourceName` | String | `com.vantiq.accel.notify.PushChannel` | The PUSH_NOTIF source that push sends through. |
| `maxAttempts` | Integer | `3` | Total attempts per delivery, including the first, for transient failures. 1 to 10. |
| `retryDelaySeconds` | Integer | `30` | Wait before the first retry; each later retry waits twice as long. 1 to 3600. |
| `approvalTimeoutSeconds` | Integer | `3600` | Default time until an approval expires. 60 to 604800 (7 days). |
| `approvalMaxWaitSeconds` | Integer | `900` | Longest blocking wait in `awaitApproval`, `askApprover` and `answerUserInput`. 10 to 3600. A blocked caller holds a thread. |
| `defaultApprovalChannel` | String | none | `app`, `email`, `teams` or `slack`: used by `answerUserInput` when an agent doesn't name a channel. Empty by default, so such a request is refused. |
| `defaultApprover` | String | none | Approver used by `answerUserInput` when an agent doesn't name one: for `app`, a Vantiq username; an email address; or for Teams and Slack the approver's chat id (see [Asking](#asking)). |
| `defaultApprovalTarget` | String | none | Teams or Slack channel used by `answerUserInput` when an agent doesn't name one. |
| `approvalAcknowledgements` | Boolean | `true` | Answer approval replies: in chat for every outcome, by email only for a recorded decision. |
| `testMode` | Boolean | `false` | Dry run. Every send goes to `MockOutbox` and no source is called, even on inactive channels. |

In-app approvals need no configuration. Example install configuration for email with approval replies, from a Gmail account with an app password (which needs 2-Step Verification), and Teams approvals through the bot:

```
Subscriber.installAssembly("com.vantiq.accel.notify.Hub", "<catalog>", {
    emailActive: true, emailHost: "smtp.gmail.com", emailPort: 587, emailUsername: "approvals.yourteam@gmail.com",
    emailFrom: "approvals.yourteam@gmail.com", emailPasswordSecret: "ApprovalsMailbox",
    imapHost: "imap.gmail.com",
    chatbotActive: true, botAppId: "<your bot's App ID>", botAppSecretSecret: "HubBotAppSecret", botDirectLineSecret: "HubBotDirectLine"
})
```

The hub can't use a Microsoft 365 or Outlook.com mailbox: it signs in with a password, which Exchange Online refuses for IMAP and, from the end of December 2026, for SMTP. The 1.45 EMAIL source itself supports OAuth 2.0 sign-in, but the hub doesn't configure it yet.

To change the configuration, reinstall with the new values. A source reads its Secrets when it activates, so after changing a Secret's value, reinstall to pick it up.

## Privileges and data

What this asset needs, what it stores and where data goes. Checked on Vantiq 1.45.0-SNAPSHOT (commit 59dfc4d, built 2026-10-22), 26 October 2026. The in-app approval entries were added for 0.3.0 and checked in a scratch copy on build `3aff8d0` (built 2026-11-13), 16 November 2026.

| Area | This asset |
|---|---|
| To install | A namespace developer or admin runs `Subscriber.installAssembly("com.vantiq.accel.notify.Hub", <catalog>, <configuration>)`. There are no dependent assemblies. You create the Secrets yourself, in the IDE; install only records their names. |
| To call | The 19 procedures of `com.vantiq.accel.notify.Hub` are the only interface. Eight only read: `listChannels`, `channelStatus`, `getDeliveries`, `getApproval`, `listApprovals`, `listMyApprovals`, `whoAmI` and `healthCheck`. `decideApproval` writes one `AppDecision` record, which the `user` profile may add; it's how an operator with only that profile decides. The rest write `DeliveryLog` or `Approval`. Those types are read-only for the `user` profile, so a `user`-profile caller can't send, ask, retry or cancel directly; call the hub from your own procedure that runs with a developer profile. `askApprover` and `answerUserInput` hand the request to the hub's `RequestApproval` rule through `Event.request` (see "Runs as"). `HubMock.mockPublish`, `mockQuery` and `mockPush` are public only because the source manager calls them in test mode. `HubAssembly.generateResourceConfigs` is public as the assembly's generation procedure. |
| Secrets it reads | Six, each named by an install property. The hub holds and logs only the names, and can't read the values. |
| | `emailPasswordSecret` (default `com.vantiq.accel.notify.EmailPassword`): the SMTP password, also used for IMAP. |
| | `teamsWebhookSecret` (`com.vantiq.accel.notify.TeamsWebhookUrl`): the whole Teams Workflows webhook URL, including its signature. |
| | `slackBotTokenSecret` (`com.vantiq.accel.notify.SlackBotToken`): the Slack bot token. |
| | `twilioAuthTokenSecret` (`com.vantiq.accel.notify.TwilioAuthToken`): the Twilio auth token. |
| | `botAppSecretSecret` (`com.vantiq.accel.notify.BotAppSecret`): the Azure Bot's App Secret. |
| | `botDirectLineSecret` (`com.vantiq.accel.notify.BotDirectLineSecret`): a Direct Line secret key. |
| Sources and outbound hosts | Six sources, every one installed **inactive**. A source becomes active only when you set its `...Active` property at install. The hub reaches no host other than these. |
| | `EmailChannel` (EMAIL): your SMTP server at `emailHost:emailPort`, and, when `imapHost` is set, that IMAP server on port 993 with TLS. |
| | `TeamsChannel` (REMOTE): the webhook URL stored in its Secret. |
| | `SlackChannel` (REMOTE): `https://slack.com/api/` (`chat.postMessage`). |
| | `SmsChannel` (SMS): Twilio. |
| | `ChatBotChannel` (CHATBOT): Azure Bot Service, through the Bot Framework and Direct Line. |
| | `PushChannel` (PUSH_NOTIF): Vantiq's push service for the Vantiq mobile app, or your own PUSH_NOTIF source, named by `pushSourceName`. |
| Inbound endpoints | With `chatbotActive`: the CHATBOT source's messaging endpoint, `https://<server>/private/chatbot/<namespace>/com.vantiq.accel.notify.ChatBotChannel`, which you enter in the Azure Bot. `healthCheck` shows it. |
| | With `imapHost`: none listens. The hub polls that mailbox folder every `imapPollingInterval` seconds and marks what it reads as seen. |
| | Always: the inbound service event `com.vantiq.accel.notify.Hub/RequestApproval`, which accepts approval requests from anything in the namespace that can publish to it. |
| | Always: inserts into `AppDecision` from any namespace member. Each is applied only when its server-set author is the approval's approver. |
| | There are no REST paths, Clients or MCP servers. |
| Types it writes | Each type except `AppDecision` has `userAccessLevel: ars_readOnly`, so everyone in the namespace can read every row, whoever created it. `AppDecision` has its own level, `decisionWriter`: the `user` profile may add records and read its own, and can't change or delete any. |
| | `DeliveryLog`: one row per delivery, holding recipients (and `recipientsAsWritten`), subject, message text, `data` (email HTML and attachment content included), status, attempts, errors and provider responses. Rows expire after 30 days. |
| | `Approval`: question, approver, channel, options, your `context`, the decision, who made it (`decidedBy`: the sender's address, chat `from.id` or, for `app`, Vantiq username; plus `decidedByName`, the chat display name or the in-app sign-in name), and each reply or in-app decision with its sender, outcome and up to 200 characters of its text. The history keeps the request and the newest 49 entries, and `historyDropped` counts the rest. Rows expire after 90 days. |
| | `AppDecision`: one row per in-app decision attempt, with the approval id, the decision word, the comment, the decider's Vantiq username (`ars_createdBy`) and sign-in name, and the outcome. Rows expire after 90 days. |
| | `MockOutbox`: the full request each test-mode send would have made. Rows expire after 1 day. |
| | `ApprovalWaiter`: the callback invocation ids of blocked callers. Rows expire after 8 days. |
| Audit records and logs | No `audits` records. |
| | `system.logs` gets an info line when a reply names an unknown approval code, with the channel only (since 0.3.0; before, it also held the code and the sender). |
| | An error line when an in-app decision can't be applied, with the error message. |
| | It also gets a warning when an acknowledgement fails, with the error message, and debug lines with ids and counts. |
| | Simulated failures (`[mock:...]`) and real send failures leave records in the namespace's error log. |
| Model calls | None. `answerUserInput` answers an agent's `requestUserInput`, but it calls no model. |
| Data leaving the namespace | Only on the channels you activate. Each channel's acknowledgements of approval replies go out on that same channel. |
| | Email: subject, text, HTML, attachments and recipients, to your SMTP server. |
| | Teams webhook: the card or text, to the webhook. |
| | Slack: text, blocks and the channel, to Slack. |
| | SMS: text and phone numbers, to Twilio. |
| | Chatbot: text and the target conversation, to Azure Bot Service, including approval requests with their code and question. |
| | Push: title, body, payload, and user and group names, to Vantiq's push service. |
| | In-app approvals: nothing. They stay in the namespace. |
| | With `testMode: true`, nothing leaves: each request goes to `MockOutbox` instead. |
| Runs as | Retries, approval timeouts, chat and email replies, in-app decisions, `RequestApproval` requests and waiting callers are handled by the hub's seven rules, which run as the user who installed the hub rather than with the caller's profile. `decideApproval`, `listMyApprovals` and `whoAmI` run as the caller, with no extra profile. Nothing uses `asOrgAdmin` or the identity of an outside service. |

## Sending

```
var result = com.vantiq.accel.notify.Hub.notify("email", ["ops@yourcompany.com"],
    "Pump 7 pressure high", "Pressure on pump 7 reached 9.1 bar.",
    {html: "<p>Pressure on <b>pump 7</b> reached 9.1 bar.</p>", incidentId: "INC-1042"})

com.vantiq.accel.notify.Hub.broadcast(
    {email: ["ops@yourcompany.com"], chatbot: ["msteams:Operations"], push: ["group:maintenance"], sms: ["+14155550123"]},
    "Line 3 stopped", "Line 3 stopped at 14:02. Maintenance is on the way.")
```

- What `subject` becomes on each channel:
  - email: the subject line;
  - Slack and Teams: a bold title;
  - chatbot: the first line;
  - push: the title;
  - SMS: a prefix.
- `data` is optional. The hub reads these keys, and every other key is kept in the delivery log:
  - email: `html`, `attachments` (as in the EMAIL source: `{content | ref, name, contentType, disposition, contentId}`) and `from`;
  - Slack: `blocks` and `threadTs`;
  - Teams: `card`, a complete Adaptive Card;
  - push: `payload`, extra fields for the mobile app.
- The result has the `notificationId`, an overall `status` (`sent`, `retrying`, `partial`, `failed` or `skipped`), counts by status, and one summary per delivery. A delivery captured in test mode says `mocked: true`.
- Bad input throws `com.vantiq.accel.notify.invalidRequest` and sends nothing. Bad input is an unknown channel, a blank message, a badly formatted recipient, or more than 100 recipients. `broadcast` checks every channel before sending any.
- A send on an inactive channel is `skipped` with `com.vantiq.accel.notify.channelInactive`.

### Email addresses

Email recipients, `data.from` and email approvers can be written the way mail clients and the EMAIL source write them, for example a sender's `from` passed straight back to `notify`:

| Accepted | Becomes |
|---|---|
| `jane@example.com`, `JANE@Example.com`, `  jane@example.com  ` | `jane@example.com` |
| `<jane@example.com>` | `jane@example.com` |
| `Jane Doe <jane@example.com>` | `jane@example.com` |
| `"Doe, Jane" <jane@example.com>` (commas, semicolons, `@` and angle brackets inside the quotes are part of the name) | `jane@example.com` |
| `jane@example.com <jane@example.com>` | `jane@example.com` |

- The hub uses the **bare address, in lower case**, to send, to match replies, and in the delivery log. Duplicates that differ only in name or case are sent once.
- When any entry was written differently, the delivery record keeps the original entries in `recipientsAsWritten`.
- The **display name is dropped** from the To and From headers. Whether the EMAIL source handles a display name cleanly hasn't been confirmed with a real send yet, so the hub sends bare addresses until it has.
- These still throw `invalidRequest`:
  - no address at all, such as `Help Desk Robot`;
  - angle brackets around something that isn't an address, such as `Jane <not-an-address>`;
  - more than one address in one entry, such as `a@example.com, b@example.com`, `<a@example.com> <b@example.com>`, or an unquoted name with a comma, such as `Doe, Jane <jane@example.com>`. Put such a name in double quotes, or pass each address as its own entry;
  - unmatched brackets or quotes, and text after the closing `>`.

## Approvals

### In-app approval

Verified for developer and admin callers only; for callers with only the `user` profile it is unverified (see [Limits](#limits)).

Ask with `channel: "app"` and the approver's Vantiq username:

```
var approval = com.vantiq.accel.notify.Hub.requestApproval(channel: "app", approver: "<the approver's username>",
    question: "Open a maintenance ticket for pump P-101?", context: {ticketKey: key}, requestId: incidentId)
```

- **Nothing is sent.** The approval waits in the hub until the approver decides, it expires, or you cancel it.
- **The approver** is the person's Vantiq username: the id that `Context.username()` returns for them, a UUID on most servers. Sign-in names and display names are refused, because people can change their own sign-in name. A person can read their own id with `whoAmI()`, for example on a settings panel of your Client, and pass it to whoever configures approvals.
- **The operator screen** is your own Client. It lists the signed-in person's pending approvals with `listMyApprovals(status?, limit?)`, and its buttons call `decideApproval(approvalId, decision, comment?)` under that person's login, for example `client.execute({approvalId: id, decision: "approve"}, "com.vantiq.accel.notify.Hub.decideApproval", onDone)`.
- **`decideApproval` takes no identity.** It records the attempt as an `AppDecision`, and the hub's `AppDecisionIn` rule reads the decider from that record's `ars_createdBy`, which the server sets whatever the caller sends. The decision counts only when:
  - the decider is the approval's approver;
  - the approval is still pending and not past its expiry;
  - the decision is exactly one of its options.

  `decideApproval` returns `{decisionId, outcome, approval}` within about 10 seconds. `outcome` is `recorded`, `notApprover`, `duplicate`, `late`, `invalidOption`, `wrongChannel` or `unknownApproval`, or `submitted` if the outcome wasn't ready in time; then watch `ApprovalDecided` or call `getApproval`.
- **In the mobile app,** open the same Client from the app's Start view, or alert the approver with a Notify task that opens it. The decision still comes from `decideApproval`, never from Notify's response.
- **The record:** `decidedBy` is the decider's username, `decidedByName` their sign-in name as a label, and `channel` is `app`. Every attempt, refused ones included, is in the approval's history and in `AppDecision`.
- **Governed actions** verify it like any other approval. For example, the ITSM ticket asset checks status, `context.ticketKey`, `decidedAt` and `expiresAt` through `getApproval`, and uses each approval once.
- **Never give `decideApproval` to an agent as a tool, and never publish the Hub service through an MCP server.** A call made under a person's login decides for them, and a procedure can't tell a click from a call.
- **Who can bypass it:** namespace developers and admins can write the approval store directly, on every channel. Give operators only the User profile. A personal access token acts as its owner, and a non-personal one as its creator, so don't make a person whose tokens are shared or used by services an approver.

### Asking

| Call | Use it for |
|---|---|
| `requestApproval(channel, approver, question, target?, options?, context?, timeoutSeconds?, requestId?)` | Returns at once with the pending approval. A repeated `requestId` returns the pending one instead of asking again. |
| `awaitApproval(approvalId, timeoutSeconds?)` | Blocks until the decision, the expiry or the timeout, which is capped at `approvalMaxWaitSeconds`. It returns `waitTimedOut: true` if the approval is still pending. |
| `askApprover(channel, approver, question, target?, options?, context?, timeoutSeconds?)` | Asks and waits in one call. It uses Vantiq's native `Event.request` on the hub's `RequestApproval` event. |
| `getApproval(approvalId or code)`, `listApprovals(status?, approver?, limit?)`, `cancelApproval(approvalId, reason?)` | Inspecting and withdrawing approvals |

- `channel` is `app`, `email`, `teams` or `slack`. The `teams` and `slack` channels use the chatbot source, and `target` is the channel or conversation the bot posts in. `target` is ignored for `app` and `email`.
- `approver` is who must answer:
  - app: their Vantiq username (see [In-app approval](#in-app-approval));
  - email: their address, with or without a display name. The approval stores the bare address, and a reply matches when its From carries the same address, whatever its display name or case;
  - Teams and Slack: their chat **id**. Replies are matched on the Bot Framework `from.id` only, never on the display name. `requestApproval` refuses anything else with `invalidRequest`:
    - Teams: the Bot Framework user id, `29:` followed by the rest of the id, or the approver's Azure AD object id, a GUID, matched with `from.aadObjectId`;
    - Slack: the member id, `U` or `W` followed by letters and digits, for example `U0123ABCD`. Bot Framework writes Slack's `from.id` as `U0123ABCD:T0456EFGH`, and both forms are accepted.

    To find an id, ask the approver to send the bot any message, or answer any approval. Every reply's `from` id is recorded in the approval's history (`getApproval`).
- `decidedBy` is who actually answered: the address, the sender's `from.id`, or for `app` the decider's Vantiq username. `decidedByName` holds the chat display name or the in-app sign-in name, as a label only.
- `options` defaults to `approve` and `reject`. Custom options are single words, for example `["ship", "hold"]`, and a reply with one of them ends with status `decided`.
- `context` is your own data, such as `{orderId: 1042}`. It comes back in every result and event.

### How approvers answer

- **Teams and Slack:** reply in the conversation with `approve K7Q2XM` or `reject K7Q2XM too expensive`. The code comes from the request message.
  - A reply without a code counts when the approver has exactly one pending approval on that channel.
  - `yes`, `ok` and `no` are accepted for approve and reject.
- **Cards:** the CHATBOT source delivers only Bot Framework `message` activities. A card button that sends a message works:
  - Teams `Action.Submit`, or an `imBack` button;
  - its data is `{approvalCode, decision, comment}`.
  
  Teams `Action.Execute` (Universal Actions) sends an `invoke` activity, which **never reaches Vantiq**. The hub itself posts text requests.
- **Email:** reply with `APPROVE` or `REJECT` as the first word, optionally followed by a comment, and keep `[APR-K7Q2XM]` in the subject. Quoted text is ignored.
- **In the app:** the operator screen calls `decideApproval`. Synonyms such as `yes` don't count there: the decision must be one of the options.
- Only the designated approver can decide. Every other reply or in-app decision is recorded in the approval's history and changes nothing. Its outcome is one of:
  - `notApprover`: someone else answered;
  - `wrongChannel`: for example an email reply naming an `app` approval's code;
  - `duplicate`: the approval is already decided;
  - `late`: it expired or was cancelled;
  - `unparseable`, or `invalidOption` in the app;
  - `unknownCode`.
- The history keeps the request and the newest 49 entries; `historyDropped` in `getApproval` counts the rest.
- With `approvalAcknowledgements` on, the bot answers in the conversation for each outcome. Email gets a confirmation only for a recorded decision, so auto-replies never start a mail loop.
- Approvals expire after `timeoutSeconds`, with status `expired`. Mail that has no `[APR-...]` code, and chat messages that have no code and no decision word, are ignored.

### Native hooks

- **VEHs:**
  - publish to the inbound event `com.vantiq.accel.notify.Hub/RequestApproval` (a PublishToService task) with `{channel, approver, question, target, options, context, timeoutSeconds, requestId}`;
  - listen on `/services/com.vantiq.accel.notify.Hub/ApprovalDecided`, which carries the approval summary `{approvalId, code, status, decision, approver, decidedBy, decidedByName, channel, comment, context, requestId, requestedAt, decidedAt, ...}`;
  - match the event to your request by `requestId` or `context`.
- **Procedures:** `askApprover`, or `requestApproval` plus `awaitApproval`. To answer your own `Event.request`, give your service event a VEH of Event → Procedure (`com.vantiq.accel.notify.Hub.askApprover`) → Reply.
- **Agents, in an A2A task:** `requestUserInput` always returns `input-required` to the A2A caller, even with a context id, and there it takes String request data only.
  - To reach a designated approver instead, the skill calls `com.vantiq.accel.notify.Hub.askApprover(...)` directly and reads `decision`.
- **Agents, outside an A2A task:** the skill is called as a procedure, for example by a VEH or through the service interface. There, add this bridge to your agent service so skills keep calling `requestUserInput`:

  ```
  PRIVATE STATELESS PROCEDURE MyAgent.a2a_requestUserInput(userRequest Any, requestContext Any): Any
  var answer = com.vantiq.accel.notify.Hub.answerUserInput(userRequest, requestContext)
  return answer
  ```

  - The skill calls `io.vantiq.ai.Agent.requestUserInput(<question or {question, channel, approver, target}>, "<any context id>")`. The context id is required there.
  - The route falls back to the `default...` properties.
  - On 1.45 the bridge receives `requestContext` as `null`, so put everything the approver needs in the request data.
  - The skill gets the approval summary back. `decision` is the decision, and `answer` is the decision followed by the approver's comment, for example `approve: ok for this customer`.

Reminders and escalation stay native: use Escalate and EscalateState in a VEH. The hub doesn't send reminders or escalate.

## Test mode

- **`testMode: true` at install** is the dry run.
  - Every send, approval request and chat acknowledgement goes to `MockOutbox`, and no source is called, even on inactive channels.
  - Deliveries and approvals behave as usual, with `mocked: true`. Use it right after installing.
  - To simulate replies, send inbound events with Vantiq's native `Test.sendMockSourceEvent`, which works on inactive sources too:

    ```
    Test.sendMockSourceEvent("com.vantiq.accel.notify.ChatBotChannel",
        {type: "message", channelId: "msteams", text: "approve K7Q2XM", from: {id: "29:...", name: "Pat Lee"},
         conversation: {id: "19:...", name: "Approvals"}})
    Test.sendMockSourceEvent("com.vantiq.accel.notify.EmailChannel",
        {messageId: "<1@example.com>", from: ["Pat Lee <pat@yourcompany.com>"],
         subject: "Re: Approval needed [APR-K7Q2XM]", text: "Approve"})
    ```
- **`setTestMode`** turns on Vantiq's native source Mock Mode (`Test.startSourceMocking`) with the hub's capture handlers.
  - Vantiq doesn't allow Mock Mode on **installed** sources, so in a namespace that installed the hub it fails with `com.vantiq.accel.notify.installedSources`. Use `testMode` there.
  - It works where the hub's files were imported rather than installed, for example the author namespace.
- In either mode, a message containing `[mock:fail-transient]`, `[mock:fail-once]` or `[mock:fail-permanent]` simulates a failure, so you can see the retries. Each simulated failure also leaves an error record in the namespace's error log.
- A mocked push never calls `Notification.sendPayload`. That procedure stores the message for its recipients' mobile apps even when the push itself is mocked.
- In-app approvals work the same with `testMode` on or off, because they send nothing. A demo can ask the presenter and have them tap Approve.

## Delivery log and retries

- Delivery statuses are `pending`, `sending`, `sent`, `retrying`, `failed` and `skipped`.
- Transient failures are retried after `retryDelaySeconds`, then after twice as long, until `maxAttempts` is reached. Transient means:
  - HTTP 408, 425, 429 and 5xx;
  - timeouts;
  - refused or reset connections;
  - rate limits;
  - Slack's temporary errors.

  Everything else fails at once, including an unknown host.
- `getDeliveries(notificationId?, channel?, status?, limit?)` reads the log, newest first.
- `retryDelivery(deliveryId)` gives a failed or skipped delivery one more attempt.
- `retryPending()` retries every delivery whose retry is due.
- `sent` means the provider accepted the message. It doesn't confirm that the message reached the person.

## Verify

1. Run `com.vantiq.accel.notify.Hub.healthCheck()`.
   - `healthy: true` means no active channel has a problem.
   - `activeChannels`, `readyChannels`, `testModeChannels` and `approvalChannels` list the channels in each state. `approvalChannels` is the set that can carry approvals, with `app` always first.
   - `app` shows whether in-app decisions are being applied: the `AppDecisionIn` rule is active, and no decision has waited more than a minute.
   - `approvals` counts pending and overdue approvals.
   - Each entry in `channels` shows the non-secret settings, the Secrets and whether they exist, and anything `missing`. The chatbot entry also shows the bot's messaging endpoint.
2. Reinstall with `testMode: true`.
   - Send a notification, and check `mocked: true` and the `MockOutbox` record.
   - Run `requestApproval`, then answer with `Test.sendMockSourceEvent` as shown above.
   - Check `getApproval`.
3. Reinstall with `testMode: false`. Then send one real message, and ask one real approval of yourself.

## Upgrading from 0.2.4 or earlier

- Reinstall with your existing configuration, as for any update. Everything in 0.3.0 is added: email, Teams and Slack approvals, and every call you make today, behave as before.
- New: the `app` channel, `decideApproval`, `listMyApprovals` and `whoAmI`, the `AppDecision` type and the `AppDecisionIn` rule. `Approval` gains the optional `historyDropped`.
- On every channel, an approval's history now keeps the request and the newest 49 entries. An older approval with a longer history is trimmed the next time an entry is added.
- The approval email's HTML now escapes the question and the requester, so a question can't add links or markup. The plain-text part is unchanged.
- The log line for a reply naming an unknown code no longer holds the code or the sender.
- The IMAP connection is set to port 993 with TLS explicitly. That was already the EMAIL source's default, so nothing changes on the wire.
- `defaultApprovalChannel` keeps its empty default. Pass `app` yourself.

## Upgrading from 0.2.2 or earlier

- **Teams and Slack approvers must be ids from 0.2.3 on.** A display name such as `Pat Lee` is refused with `invalidRequest`, and that includes `defaultApprover` and the approvers your agents name. Give ids as described under [Asking](#asking).
- An approval still pending from before the upgrade whose approver is a display name can't be answered any more. Cancel it and ask again with the id.
- Acknowledgements now say "Only the designated approver can answer", without naming the approver.
- Otherwise reinstall with your existing configuration, as for any update. `Approval` gains only the optional `decidedByName`.

## Upgrading from 0.2.0

Reinstall with your existing configuration. Nothing else changes: existing delivery and approval records keep working, and `DeliveryLog` gains only the optional `recipientsAsWritten` field.

## Upgrading from 0.1.x

- Names are unchanged, and the 0.1.x interface still works. Version 0.2.0 only adds:
  - the procedures and events listed above;
  - the `chatbot` and `push` channels;
  - the `Approval`, `ApprovalWaiter` types;
  - 16 configuration properties, all of them off or empty by default.
- Reinstall with your **existing configuration**. Read it from `system.assemblyconfigs`, where `assembly` is `com.vantiq.accel.notify.Hub`, and pass the same values to `Subscriber.installAssembly`.
- The retry settings now map to `Hub.settings`. The generator rewrites the overlays on every install, so nothing lingers.
- In installed namespaces, 0.1.x `setTestMode` always failed (`io.vantiq.installed.resource.update`). Use the new `testMode` property instead.
- The SMTP port in an error message is no longer mistaken for an HTTP status.

## Live test checklist (not verified live yet)

Every path above was tested with mocks only. A live test needs these:

| Path | What you set up |
|---|---|
| Teams and Slack approvals (chatbot) | An Azure Bot with App ID, App Secret and Direct Line key; the Teams and Slack channels on the bot; the messaging endpoint from `healthCheck`; the bot added to the target channel; the approver's real `from.id` (check one inbound message in `getApproval`'s history), to confirm that the id formats above match what Teams and Slack really send |
| Email approvals | A test mailbox with SMTP and IMAP on the same account, and a dedicated folder |
| In-app approvals | A second Vantiq account with only the User profile, deciding from a browser Client and from the Vantiq mobile app |
| Push | A Vantiq mobile app user signed in on a phone, or your own app and PUSH_NOTIF source |
| Teams webhook, Slack Web API, SMS | A Workflows webhook that anyone can trigger, a Slack app with `chat:write`, and an upgraded Twilio account with a number of its own |
| Display names in To and From | One real send, through the EMAIL source, to `Jane Doe <test mailbox>`. Checking the received headers decides whether the hub can keep display names. |

## Limits

- `configured` means the settings are filled in and the Secrets exist. The hub can't read Secret values.
- Email approvals are only as trustworthy as the mailbox's protection against spoofed senders (SPF, DKIM and DMARC at your mail server).
- A chat reply counts only when its Bot Framework `from.id` (or, for an Azure AD object id, `from.aadObjectId`) is the approver's. Display names are never matched, because anyone can set one, and approvers given by display name are refused (0.2.3).
- Approval requests are text. Card buttons work only when they send a `message` activity (see above).
- No quorum, delegation or reminders. One approver decides, named by one Vantiq username for in-app approvals; there are no group approvers yet.
- **In-app approval is verified for developer and admin callers only.** Probes P2, P3 and P6, which test it for a caller with only the `user` profile, haven't run:
  - P2: whether such a caller may add its `AppDecision` record;
  - P3: whether the hub's rule then applies the decision;
  - P6: whether `decideApproval` can wait for the outcome.

  Operators usually have only the `user` profile, so in-app approval by operators is unverified until those probes pass. It hasn't been run from a browser Client or from the mobile app either.
- Chat approvals with an Azure Bot created after 31 July 2025 are unconfirmed: such bots are single-tenant, and the CHATBOT source has no tenant ID setting. Use in-app approval until product confirms it.
- Blocking waits hold a thread, so they're capped at `approvalMaxWaitSeconds`. Use the `ApprovalDecided` event for long approvals.
- The hub has no CC or BCC for email. Attachments count against the organization's `documentExpansion` quota (5 MB by default).
- Apart from `decideApproval` and the read-only calls, callers need write access to `DeliveryLog` and `Approval`. Namespace developers and admins have it. For other users, call the hub from your own procedure that runs with the right profile.
- The log and the approvals store message text, recipients and replies, for 30 and 90 days respectively.

## Changelog

- **0.3.0:**
  - In-app approval, the recommended path: `requestApproval(channel: "app", approver: <Vantiq username>)` sends nothing, and the approver decides on an operator screen or in the mobile app with `decideApproval`, under their own login. New `listMyApprovals` and `whoAmI`, the `AppDecision` type and the `AppDecisionIn` rule. The decider is read from the server-set author of their decision record, never from a parameter.
  - Approval history keeps the request and the newest 49 entries, with `historyDropped` counting the rest (security finding 9).
  - The approval email's HTML escapes the question and the requester (finding 4), and the unknown-code log line holds only the channel (finding 7).
  - IMAP port 993 with TLS is set explicitly.
  - README: Gmail replaces the Microsoft 365 email example, which couldn't work with a password; the current Teams Workflows template name; Twilio's trial limits; and a warning about single-tenant Azure bots.
- **0.2.4 (documentation):** Ships `com/vantiq/accel/notify/Hub/AGENTS.md`, context for AI coding assistants, as a visible document. Also fixes these descriptions: the `ApprovalDecided` payload now lists `decidedByName`; the unknown-code log line holds the chat id, not the name; `getApproval` notes that `unknownCode` replies are in no history; and HubMock, HubAssembly and the log prefixes no longer say "Notification Hub". No behaviour changes; `healthCheck` reports the new version.
- **0.2.3 (security fix):**
  - Teams and Slack approval replies match the approver by Bot Framework `from.id` only, never by display name. Before, a user who set their display name to the approver's id could approve, and the record then named the real approver.
  - Approvers for `teams` and `slack` must be chat ids, and display names are refused with `invalidRequest`.
  - `decidedBy` records the actual sender's `from.id`, with their display name in the new `decidedByName`.
  - Acknowledgements and chat requests no longer name the approver.
  - Email approvals are unchanged.
- **0.2.2 (documentation):** A new "Privileges and data" section. The security review evidence is in the asset's NOTES. No behaviour changes; `healthCheck` reports the new version.
- **0.2.1:**
  - Email recipients, `data.from` and email approvers accept display names, as listed under [Email addresses](#email-addresses), and are reduced to the bare address. The display name is dropped on send.
  - `DeliveryLog` has a new optional `recipientsAsWritten` field.
  - An email approval reply whose From has a quoted display name containing `<` or `>` now matches its approver.
  - `listApprovals(approver)` accepts the same forms.
- **0.2.0:** Approvals over Teams, Slack and email, behind native hooks (`RequestApproval`, `ApprovalDecided`, `Event.request` and the `a2a_requestUserInput` bridge). Also the chatbot and push channels, and the `testMode` dry run.
- **0.1.0:** Email, Teams, Slack and SMS channels, with a delivery log, retries, `healthCheck` and mocked tests.
