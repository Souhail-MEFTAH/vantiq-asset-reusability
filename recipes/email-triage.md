# Email triage

Read a mailbox, classify each message, and route it. Invoices and purchase requests go to the Extraction Review Queue. Support requests alert the team and acknowledge the sender through the Notification Hub. Everything else is logged for a person.

Vantiq 1.45 supplies every moving part: the EMAIL source polls IMAP, and the Categorize component classifies. The recipe is the wiring: one rule, one GenAI procedure and about 150 lines of VAIL.

## Replaces

The planned **Email Triage Agent**, a deferred solution accelerator that was never built. The 2026-10-24 out-of-the-box audit found it to be native parts wired together, with no product-level gap:

- **Mailbox reading:** the EMAIL source's `imap` block (new in 1.45). It polls a folder and can authenticate with OAuth 2.0. Each message raises a source event with its attachments, and delivery is at-least-once, keyed on `messageId`.
- **Classification:** the GenAI flow component `Categorize`. Categorize then route is a documented composition (Categorize → Branch).
- **Extraction and review:** the Extraction Review Queue (`com.vantiq.accel.intake.DocumentIntake` 0.2.0, formerly Document Intake). Its `extract` and `submit` were designed as the Email Triage contract. From 0.2.3, PDF and image attachments always go to review unless you pass `trustedSource: true`, which you should do only for senders you trust; text bodies go through its prompt-injection checks (0.2.2) either way.
- **Replies and alerts:** the Notification Hub (`com.vantiq.accel.notify.Hub` 0.2.1, or 0.2.0 with the bare-address step in gotcha 4), or a plain `PUBLISH` to an EMAIL source.

## What you need

| Item | Who sets it up | Notes |
|---|---|---|
| Vantiq 1.45 | | Checked on test.vantiq.com 1.45.0-SNAPSHOT. |
| **A mailbox account** for triage, ideally with its own folder | The customer's mail administrator | IMAP must be enabled. Use a folder set aside for the source: every poll works through all unread messages in it. |
| **Mailbox credentials** | The mail administrator, then you in the IDE | Either a password in a Vantiq Secret (for example `TriageMailPassword`, value set in the IDE), or OAuth 2.0: an app registration with the provider (Microsoft 365, Gmail), a REMOTE "token" source, and the client secret and refresh token in Secrets. Never put a credential in code or files. |
| **The organization's `documentExpansion` quota**, if you want attachments | A **system administrator** (Organization view in the IDE, custom quotas JSON, `limits.documentExpansion` in bytes) | Without it, every inbound attachment arrives with `contentRef: null`, at any size. Set it above your largest attachment, for example 26214400 (25 MB). Bodies need no quota. |
| AI Foundation (`com.vantiq.accel.ai.Foundation`), installed and healthy | You | `com.vantiq.accel.ai.Generative` classifies and extracts. Any generative LLM works for Categorize. |
| Extraction Review Queue (`com.vantiq.accel.intake.DocumentIntake` 0.2.0) | You | The review queue, validation and `Extracted` events. |
| Notification Hub (`com.vantiq.accel.notify.Hub` 0.2.1, or 0.2.0) with its **email channel active** and SMTP configured | You, at Hub install | With the channel inactive, notifications are recorded as `skipped` and nothing is sent. |
| Developer profile in the namespace | | To create the type, source, service, GenAI procedure, procedures and rule. |

The examples use the package `com.example.triage`; replace it with your own. Save resources in the IDE or with `upsert`, in the order of the steps.

## Steps

### 1. A log of handled mail

One row per message, keyed on `messageId`. It is how a second delivery of the same message is recognized, and where you look up what happened to a mail.

```json
{
  "name": "com.example.triage.TriagedMail",
  "role": "standard",
  "properties": {
    "messageId": {"type": "String", "required": true},
    "sender": {"type": "String"},
    "subject": {"type": "String"},
    "status": {"type": "String"},
    "category": {"type": "String"},
    "score": {"type": "Real"},
    "categoryScores": {"type": "Object"},
    "route": {"type": "String"},
    "recordIds": {"type": "String", "multi": true},
    "notificationIds": {"type": "String", "multi": true},
    "unreadableAttachments": {"type": "Object", "multi": true},
    "error": {"type": "Object"},
    "receivedAt": {"type": "DateTime"},
    "handledAt": {"type": "DateTime"}
  },
  "naturalKey": ["messageId"],
  "indexes": [{"keys": ["messageId"], "options": {"unique": true}}]
}
```

### 2. The mailbox source

A receive-only EMAIL source, polling once a minute and marking messages read after their event. Start it inactive with `pollingInterval: 0`, and activate it in step 8.

```json
{
  "name": "com.example.triage.Mailbox",
  "type": "EMAIL",
  "active": false,
  "config": {
    "imap": {
      "host": "outlook.office365.com",
      "port": 993,
      "username": "triage@yourcompany.com",
      "password": "/system.secrets/TriageMailPassword",
      "passwordType": "secret",
      "folder": "INBOX",
      "pollingInterval": 0,
      "postProcess": "move:Processed",
      "maxMessagesPerPoll": 20,
      "includeAttachments": true,
      "maxAttachmentSize": 10485760
    }
  }
}
```

- For OAuth, replace `password` and `passwordType` with `"oauthSourceName": "<your token source>"`. VIA's EMAIL docs (example 6) show the REMOTE token source. The EMAIL source fetches and refreshes the token itself; nothing goes in VAIL.
- `postProcess` can be `markSeen` (the default), `delete`, or `move:<folder>`. A `move:` folder must already exist on the server.
- To send replies through this same account instead of the Hub, add the SMTP half (`host`, `port`, `username`, `password`) at the top level of `config`.

### 3. The service and the classifier

Create the service shell first, because a GenAI procedure can't be saved before its service:

```json
{"name": "com.example.triage.Triage", "description": "Email triage: classify, route, review queue, notify.", "active": true}
```

Then the GenAI procedure `classify`: one Categorize task. Its input is `{prompt: <text>}` and it returns `{category: [...], categoryScores: {...}}`.

```json
{
  "name": "classify",
  "serviceName": "com.example.triage.Triage",
  "isPrivate": true,
  "returnType": null,
  "disableTracing": true,
  "assembly": {
    "Input": {"component": "io.vantiq.ai.components.InitialInput", "configuration": {}, "children": ["Categorize"]},
    "Categorize": {
      "component": "io.vantiq.ai.components.Categorize",
      "configuration": {
        "categorizerLLM": "com.vantiq.accel.ai.Generative",
        "categories": [
          {"type": "String", "value": "Invoice"},
          {"type": "String", "value": "Purchase request"},
          {"type": "String", "value": "Support request"},
          {"type": "String", "value": "Other"}
        ]
      },
      "children": []
    }
  }
}
```

Keep categories distinct, and include a catch-all such as `Other`. The routing in step 5 compares the exact category strings.

### 4. Helpers

Four small private procedures on the service.

```js
// Returns the bare address of a message's first sender: "Jane Doe <jane@example.com>" becomes
// jane@example.com. Returns null when the message has no sender.
package com.example.triage

PRIVATE STATELESS PROCEDURE Triage.senderAddress(from Any): String

var address = null
if (from != null) {
    if (typeOf(from) == "List") {
        if (from.size() > 0) {
            address = "" + from[0]
        }
    } else {
        address = "" + from
    }
}
if (address != null) {
    var lt = address.indexOf("<")
    var gt = address.lastIndexOf(">")
    if (lt >= 0 && gt > lt) {
        address = address.substring(lt + 1, gt)
    }
    address = address.trim()
}
return address
```

Hub 0.2.1 accepts the `from` entry as written, so the bracket handling here matters only on Hub 0.2.0. The helper still picks the first sender from a list, and gives the team notification a clean address.

```js
// Returns a message's body as plain text: the text part, or the HTML part with its tags removed.
package com.example.triage

PRIVATE STATELESS PROCEDURE Triage.bodyText(message Object): String

var text = ""
if (message.text != null) {
    text = message.text
} else if (message.html != null) {
    text = message.html.replace("<[^>]+>", " ").replace("&nbsp;", " ")
}
return text.trim()
```

```js
// Saves an email body as a text document so the Extraction Review Queue can keep a reference to it.
// Returns the document reference for DocumentIntake.submit.
package com.example.triage

PRIVATE STATELESS PROCEDURE Triage.saveBody(body String): String

var docName = "emailtriage/" + uuid() + ".txt"
UPSERT system.documents(name: docName, fileType: "text/plain", content: body)
var ref = "system.documents/" + docName
return ref
```

```js
// Returns an attachment's file name made safe for a document name: letters, digits, dot, dash and
// underscore only, "attachment" when there is none.
package com.example.triage

PRIVATE STATELESS PROCEDURE Triage.safeName(name String): String

var safe = "attachment"
if (name != null) {
    if (name.trim().length() > 0) {
        safe = name.trim().replace("[^A-Za-z0-9._-]", "_")
    }
}
return safe
```

### 5. Classify and route

`route` makes one Categorize call, then acts on the category:

| Category | Action |
|---|---|
| Invoice, Purchase request | Each stored PDF or image attachment is copied to a document and submitted to the review queue with that category's schema. A mail with no attachments has its body submitted. Attachments that couldn't be stored are reported to accounts payable. |
| Support request | The support team gets the message, and the sender gets an acknowledgement, through the Hub. |
| Other, a tie, no category, or a top score below `minScore` | Nothing; the row in `TriagedMail` says `route: "manual"`. |

```js
// Classifies one email with Categorize and acts on the category: invoices and purchase requests go to
// the Extraction Review Queue (stored attachments as documents, otherwise the body); support requests
// notify the support team and acknowledge the sender through the Notification Hub; anything else is
// left for a person. Returns {category, score, categoryScores, route, recordIds, notificationIds,
// unreadableAttachments}.
package com.example.triage

PRIVATE STATELESS PROCEDURE Triage.route(message Object, msgId String, subject String, sender String, body String): Object

// Routing settings: replace with your own addresses, schemas and threshold.
var cfg = {
    minScore: 60,
    supportTeam: "support-team@example.com",
    apTeam: "accounts-payable@example.com",
    invoiceSchema: "com.vantiq.accel.intake.Invoice",
    purchaseSchema: {type: "object", title: "PurchaseRequest", properties: {item: {type: "string"}, quantity: {type: "integer"}, vendor: {type: "string"}, budgetCode: {type: "string", pattern: "^CC-[0-9]{4}$"}, neededBy: {type: "string", format: "date"}}, required: ["item", "quantity"]}
}

var excerpt = body
if (excerpt.length() > 4000) {
    excerpt = excerpt.substring(0, 4000)
}
var attachmentNames = []
if (message.attachments != null) {
    for (a in message.attachments) {
        if (a.name != null) {
            attachmentNames.push(a.name)
        }
    }
}
var classifyText = "Subject: " + subject + "\nFrom: " + sender + "\nAttachments: " + attachmentNames.join(", ") + "\n\n" + excerpt
var cls = Triage.classify(input: {prompt: classifyText})
var category = "Other"
var score = 0
if (cls.category != null) {
    if (cls.category.size() == 1) {
        category = cls.category[0]
        score = cls.categoryScores[category]
    }
}
if (score < cfg.minScore) {
    category = "Other"
}

var metadata = {source: "email", messageId: msgId, from: sender, subject: subject}
var recordIds = []
var notificationIds = []
var route = "manual"
var unreadable = []

if (category == "Invoice" || category == "Purchase request") {
    var schema = cfg.invoiceSchema
    if (category == "Purchase request") {
        schema = cfg.purchaseSchema
    }
    // Attachments arrive as Temp Blobs that expire in about two minutes, so copy each one to a
    // document before handing it to the queue; the record then keeps a reference a reviewer can open.
    var docs = []
    if (message.attachments != null) {
        for (a in message.attachments) {
            if (a.disposition != "inline") {
                if (a.contentRef == null) {
                    unreadable.push({name: a.name, error: a.error})
                } else {
                    var fileType = ""
                    if (a.fileType != null) {
                        fileType = a.fileType
                    }
                    if (fileType == "application/pdf" || fileType.startsWith("image/")) {
                        var docName = "emailtriage/" + uuid() + "-" + Triage.safeName(a.name)
                        try {
                            UPSERT system.documents(name: docName, fromTemp: a.contentRef, fileType: fileType)
                            docs.push("system.documents/" + docName)
                        } catch (copyFailed) {
                            // The Temp Blob expired (after about two minutes) or never existed.
                            unreadable.push({name: a.name, error: {code: copyFailed.code, message: copyFailed.message}})
                        }
                    }
                }
            }
        }
    }
    if (docs.size() == 0 && unreadable.size() == 0) {
        // No attachment: the request or invoice is in the body itself.
        var bodyDoc = Triage.saveBody(body)
        docs.push(bodyDoc)
    }
    for (d in docs) {
        var rec = com.vantiq.accel.intake.DocumentIntake.submit(documentRef: d, schema: schema, metadata: metadata)
        recordIds.push(rec.recordId)
    }
    route = "reviewQueue"
    if (unreadable.size() > 0) {
        var warn = com.vantiq.accel.notify.Hub.notify("email", [cfg.apTeam], "Attachment could not be read: " + subject,
            "An email from " + sender + " (" + msgId + ") was classified as " + category + ", but " + unreadable.size() + " attachment(s) could not be stored. If every attachment fails, the organization's documentExpansion quota is unset.", {})
        notificationIds.push(warn.notificationId)
        if (docs.size() == 0) {
            route = "attachmentUnreadable"
        }
    }
} else if (category == "Support request") {
    var team = com.vantiq.accel.notify.Hub.notify("email", [cfg.supportTeam], "Support request: " + subject,
        "From: " + sender + "\n\n" + excerpt, {})
    notificationIds.push(team.notificationId)
    // Acknowledge only a sender with a usable address; the Hub refuses anything else.
    var canReply = false
    if (sender != null) {
        canReply = sender.matches("[^@\\s]+@[^@\\s]+\\.[^@\\s]+")
    }
    if (canReply) {
        var ack = com.vantiq.accel.notify.Hub.notify("email", [sender], "Re: " + subject,
            "Thanks for your message. Our support team has it and will reply within one business day.", {})
        notificationIds.push(ack.notificationId)
    }
    route = "support"
}

var outcome = {category: category, score: score, categoryScores: cls.categoryScores, route: route, recordIds: recordIds, notificationIds: notificationIds, unreadableAttachments: unreadable}
return outcome
```

- **The review queue does the rest.** A confident, valid extraction is published at once as the queue's `Extracted` event. Anything else waits in `listPending()` for a reviewer, announced by `ReviewRequired`. The record's `metadata` carries the `messageId`, sender and subject, so downstream steps can tie a record back to its mail. See the Extraction Review Queue README for `approve`, `reject` and the event payloads.
- **For data without a review step,** call `com.vantiq.accel.intake.DocumentIntake.extract(documentRef, schema)` on an attachment document, or `extractText(body, schema)` on the body. Both return the validated data and store nothing.
- **Replies without the Hub:** with the SMTP half configured on the mailbox source, `PUBLISH {text: "..."} TO SOURCE "com.example.triage.Mailbox" USING {from: "triage@yourcompany.com", to: sender, subject: "Re: " + subject}`. The Hub adds a delivery log, retries and a test mode.

### 6. The entry point

`handleMail` claims the `messageId` before doing anything. A second delivery of the same message then fails the insert and is skipped. The outcome, or the failure, goes into `TriagedMail`.

```js
// Triages one inbound email from the mailbox source. Claims its messageId first, so a second delivery
// of the same message is skipped (delivery is at-least-once), then has Triage.route classify and act on
// it, and records the outcome, or the failure, in TriagedMail. Returns what it did.
package com.example.triage

STATELESS PROCEDURE Triage.handleMail(message Object REQUIRED): Object

var msgId = message.messageId
if (msgId == null) {
    msgId = "no-message-id-" + uuid()
}
var subject = ""
if (message.subject != null) {
    subject = message.subject
}
var sender = Triage.senderAddress(message.from)
var body = Triage.bodyText(message)

// Claim the message first. The natural key makes a second delivery of the same messageId fail here.
var claimed = true
try {
    INSERT com.example.triage.TriagedMail(messageId: msgId, sender: sender, subject: subject, status: "processing", receivedAt: now())
} catch (alreadyClaimed) {
    claimed = false
}

var result = {messageId: msgId, duplicate: !claimed}
if (claimed) {
    var outcome = null
    var failure = null
    try {
        outcome = Triage.route(message, msgId, subject, sender, body)
    } catch (routeError) {
        failure = {code: routeError.code, message: routeError.message}
    }
    if (failure == null) {
        UPDATE com.example.triage.TriagedMail(category: outcome.category, score: outcome.score, categoryScores: outcome.categoryScores, route: outcome.route, recordIds: outcome.recordIds, notificationIds: outcome.notificationIds, unreadableAttachments: outcome.unreadableAttachments, status: "done", handledAt: now()) WHERE messageId == msgId
        result.outcome = outcome
    } else {
        // Keep the claim, so a redelivery doesn't run it twice, and leave the failure for a person.
        UPDATE com.example.triage.TriagedMail(status: "failed", error: failure, handledAt: now()) WHERE messageId == msgId
        result.error = failure
    }
}
return result
```

### 7. The rule, and the service interface

```js
// Hands each message the mailbox source delivers to Triage.handleMail.
package com.example.triage.Triage

RULE OnMail
WHEN EVENT OCCURS ON "/sources/com.example.triage.Mailbox" AS mail

com.example.triage.Triage.handleMail(mail.value)
```

Register the rule as an internal event handler, and list `handleMail` in the interface. A service with an explicit interface fails to compile while any public procedure is missing from it.

```json
{
  "name": "com.example.triage.Triage",
  "internalEventHandlers": ["system.rules/com.example.triage.Triage.OnMail"],
  "interface": [{"name": "handleMail", "parameters": [{"name": "message", "type": "Object", "required": true}], "returnType": {"type": "Object"}}]
}
```

### 8. Test, then go live

1. Run the mock messages in [Verify](#verify) while the source is still inactive. `Test.sendMockSourceEvent` delivers to the rule even then.
2. Set `pollingInterval` (for example `60`) and `active: true` on the source.
3. Send a real test mail to the mailbox and read its `TriagedMail` row.

**Optional: route inside the flow.** The documented Categorize → Branch composition can replace the `if` chain in step 5. Add a `Branch` after `Categorize` with one branch per category, for example `input.category.includes("Invoice")`, plus an empty-code default. Each branch's sub-flow calls a VAIL procedure through a `Procedure` task. VAIL routing is easier to debug and to wrap in the failure handling of step 6, so this recipe uses it. The Branch variant wasn't run.

## Gotchas

| # | Gotcha | What to do |
|---|---|---|
| 1 | **Attachments need the `documentExpansion` quota.** With it unset, every attachment arrives with `contentRef: null` and an `error`, at any size. The message itself still arrives. | Ask a system administrator to set it. `route` reports unreadable attachments to accounts payable and marks the mail `attachmentUnreadable`. |
| 2 | **Temp Blobs expire after about two minutes.** A late copy fails with `io.vantiq.resources.documents.fromTemp.not.found`, and nothing is written. | Copy attachments to documents in the rule run itself, as `route` does, and submit the documents. A reviewer can then open them later. |
| 3 | **Delivery is at-least-once.** The same message can arrive twice. | Claim the `messageId` with an `INSERT` on a natural key before acting (step 6). A failure after the claim is recorded as `status: "failed"` and isn't retried automatically, so check for failed rows. |
| 4 | **`from` entries are as written,** for example `"Jane Doe <jane@example.com>"`. Hub 0.2.0 refused anything that isn't a bare address (`com.vantiq.accel.notify.invalidRequest`). Hub 0.2.1 accepts display names, quoted ones too, and sends to the bare address, but still refuses an entry with no address, such as `Help Desk Robot`. | Keep the `canReply` check either way, so a sender with no address is skipped instead of failing the message. On Hub 0.2.0, also extract the address (`senderAddress`). |
| 5 | **HTML-only mail** has `text: null`. | Use the HTML with its tags stripped (`bodyText`). |
| 6 | **Categorize returns an array.** It is empty when nothing fits and holds several entries on a tie. Scores run from 0 to 100; in testing, clear mails scored 100 for one category and 0 for the rest. | Route on exactly one category above `minScore`, and send everything else to `Other`. |
| 7 | **The review queue has no `submitText`.** `submit` takes a document reference. | Save the body as a text document first (`saveBody`). `UPSERT system.documents(name, fileType: "text/plain", content: body)` works from VAIL. |
| 8 | **The rule path.** Write `"/sources/<source name>"`; the subscription it creates is `/sources/<source name>/receive`. | `Test.sendMockSourceEvent(sourceName, message)` reaches it even while the source is inactive (Notification Hub N21). |
| 9 | **A caught exception still leaves an error record.** When the Hub refused a reply, `ArsRuleSnapshot` got an entry for `Hub.notify` even though `handleMail` caught the error. | Expected; don't treat those records as unhandled failures. |
| 10 | **Explicit interfaces.** A public procedure missing from the service interface makes the whole service fail with `io.vantiq.rulemgr.vail.compilation.error` until it's added. | Keep helpers `PRIVATE`, and add every public procedure to the interface. |

## Verify

To verify your copy before connecting the real mailbox, send mock messages in the documented inbound shape:

```js
Test.sendMockSourceEvent("com.example.triage.Mailbox", {
    messageId: "<triage-test-1@example.com>",
    from: ["Facilities Lead <facilities.lead@example.com>"], to: ["triage@yourcompany.com"], cc: [], replyTo: [],
    subject: "PO request: nitrile gloves", folder: "INBOX", html: null, attachments: [],
    text: "Please raise a purchase order for 12 boxes of nitrile gloves (size M) from Northwind Office Supply. Budget code CC-4410. We need them by 3 November 2026."
})
```

1. `SELECT * FROM com.example.triage.TriagedMail WHERE messageId == "<triage-test-1@example.com>"` shows `status: "done"`, `category: "Purchase request"` and one `recordIds` entry.
2. `com.vantiq.accel.intake.DocumentIntake.getRecord(recordId: ...)` has the extracted data and `metadata.messageId`.
3. Sending the same message again leaves one row and no second record.
4. A support request creates two Hub deliveries (`com.vantiq.accel.notify.Hub.getDeliveries(notificationId: ...)`): `sent` with the email channel active, `skipped` without it.
5. After going live, send a real mail with a PDF invoice attached and check that it reaches the queue as a document.

### What was run (2026-10-25, AssetReusability_Test2, real OpenAI key)

The code above ran under the scratch package `com.vantiq.accel.recipe.emailtriage`, with the EMAIL source inactive and messages injected with `Test.sendMockSourceEvent`. The Extraction Review Queue 0.2.0 and the Notification Hub 0.2.0 were installed, and the Hub's email channel was inactive. The Hub 0.2.1 address handling in gotcha 4 was checked by the Hub's own release tests on 2026-10-26 (its `NOTES.md`), not by rerunning this recipe.

| # | Mock message | Result |
|---|---|---|
| 1 | Purchase request in the body, sender `Facilities Lead <facilities.lead@example.com>` | `Purchase request`, score 100. The body was saved as `emailtriage/<uuid>.txt` and submitted, giving a queue record `extracted` at confidence 1.0: nitrile gloves (size M), 12, Northwind Office Supply, CC-4410, 2026-11-03. The record's metadata carried the `messageId`, and the sender was parsed to `facilities.lead@example.com`. |
| 2 | Invoice in the body (the queue's sample invoice text) | `Invoice`, 100. The record was `extracted`: INV-1042, Northwind Office Supply, 1284.19, 3 line items. |
| 3 | Invoice whose PDF attachment couldn't be stored (the documented quota-unset shape: `contentRef: null` plus `error`) | `Invoice`, 100, `route: "attachmentUnreadable"`. No record. One accounts-payable notification, `skipped` because the channel is inactive. |
| 4 | HTML-only support request from `Pat Example <pat@contoso.example>` | `Support request`, 100. Team notification plus acknowledgement to `pat@contoso.example`, both `skipped`. |
| 5 | Newsletter | `Other`, 100, `route: "manual"`, no action. |
| 6 | Repeat of message 1 (same `messageId`) | Skipped: still one row and one record, and no Categorize call. |
| 7 | Invoice whose attachment `contentRef` points at a Temp Blob that doesn't exist (an expired one) | `fromTemp` failed with `io.vantiq.resources.documents.fromTemp.not.found` and was caught. `attachmentUnreadable`, and accounts payable notified. |
| 8 | Support request from `Help Desk Robot` (no address), before the `canReply` check existed | The Hub refused the acknowledgement (`invalidRequest`) after the team notification had gone. `handleMail` recorded `status: "failed"` with the error. A first run of this case stayed `processing`, because the type then lacked `error` and the failure couldn't be recorded. |
| 9 | Same as 8, with the `canReply` check | `done`, `support`, one team notification, no acknowledgement. |
| 10 | Support request from `Sam Jones <sam.jones@contoso.example>` | `done`, both notifications. The address check accepts a real address. |

**Also checked:**
- `fromTemp` with a missing blob, called directly, failed the same way for both `/system.tempblobs/<id>` and `system.tempblobs/<id>`.
- An EMAIL source with only an `imap` block and no password saved fine while inactive.

**Not verified** (needs what Test2 doesn't have):
- polling a real mailbox, and `postProcess`;
- OAuth;
- real attachments stored as Temp Blobs, which needs the quota;
- copying a live Temp Blob to a document and submitting a real PDF from mail;
- real sends through an active Hub email channel;
- the Branch variant.

**Spend:** 10 Categorize calls and 2 extractions on gpt-4.1-mini, about US$0.006.

**Cleanup:** afterwards I deleted the scratch service, GenAI procedure, procedures, rule, type and source. I also deleted the two body documents, the two review-queue records, the nine Hub delivery-log rows and the four error records the tests created, and confirmed nothing was left.

## Migrating

There is nothing installed to migrate: the Email Triage Agent was never built. If you planned around it, this is where each planned part lives now:

| Planned for the Email Triage Agent | In this recipe |
|---|---|
| Read a mailbox | The EMAIL source's `imap` block (step 2) |
| Classify mail | `classify`, a GenAI procedure with Categorize (step 3) |
| Route by category | `route` (step 5), or Categorize → Branch in the flow |
| "Call `extract` on attachments" (the Extraction Review Queue's Email Triage contract) | `submit` on each attachment copied to a document, or `extract` for data without review (step 5) |
| Extract from mail bodies | `extractText`, or `submit` on the body saved with `saveBody` |
| Subscribe to `Extracted` | Unchanged: a rule on `/services/com.vantiq.accel.intake.DocumentIntake/Extracted`, filtering on `metadata.source == "email"` |
| Alert people and reply | `com.vantiq.accel.notify.Hub.notify` (step 5), or `PUBLISH` to the mailbox source |
| Reply drafting with approval | Not covered. Use the Hub's approval support or the Human Approval block when it exists. |

## Limits on 1.45

- **Attachments depend on an organization quota** that only a system administrator can set. Until then, triage works on subjects and bodies only.
- **Temp Blobs live for about two minutes**, so attachment handling must happen in the rule run. Anything slower must copy to a document first.
- **Categorize scores are coarse** in practice (100 or 0 for clear mails). Treat `minScore` as a guard against ties and unclear mail, not a calibrated probability.
- **Categories are fixed in the flow.** Changing them means saving the GenAI procedure again.
- **No cross-message deduplication.** A forwarded copy has a new `messageId` and is triaged again.
- **Costs per mail:** one Categorize call (about $0.0003), plus one extraction per submitted attachment or body (about $0.0015 for a one-page invoice).
- **Stored data:** body documents, attachment documents and queue records persist until you delete them. They can hold personal data, so add retention.
- **Hub sends need an active channel.** With the channel inactive, notifications are logged as `skipped` and nothing is delivered.

## Sources

- **Vantiq docs**, read through the Vantiq MCP server:
  - `vantiq://via/sources/context/EMAIL.txt`: the `imap` block, OAuth 2.0, the receive-only and Gmail examples.
  - `vantiq://via/sources/context/EMAIL-usage.txt`: receiving mail, event properties, inbound attachments, delivery semantics, PUBLISH.
  - `vantiq://via/genaiflows/context/components/ai-patterns/categorize.md` and `.../primitives/branch.md`.
  - `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/test.md`: `Test.sendMockSourceEvent`.
  - `vantiq://via/llms/context/content.md` and `vantiq://via/common/context/quotas.md`: Temp Blobs in prompts, and the `documentExpansion` quota.
- **Audit:** `research_notes/OOTB audit/operations_industrial.md`, section 3 (Email Triage Agent).
- **Assets:**
  - `com.vantiq.accel.intake.DocumentIntake/README.md`, and its NOTES section "The contract for Email Triage";
  - `com.vantiq.accel.notify.Hub/README.md`, and NOTES finding N21.
- **Live checks:** the "What was run" table above.
