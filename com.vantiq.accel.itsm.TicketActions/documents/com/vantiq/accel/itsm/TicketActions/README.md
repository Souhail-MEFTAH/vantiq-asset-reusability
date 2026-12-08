# Governed ITSM ticket actions (com.vantiq.accel.itsm.TicketActions) v0.1.2

Opens and tracks tickets in ServiceNow, Jira Service Management, a mock or your own ITSM adapter from Vantiq alerts. The write path is plain VAIL with no LLM in it, and it writes only after a human approval that the server has verified and that is bound to that exact ticket. A repeated or re-delivered alert never opens a second ticket. The ticket id and URL come back to the caller, and status changes come back as events, so the alert can close with its ticket.

Building with an AI coding assistant? Point it at the document `com/vantiq/accel/itsm/TicketActions/AGENTS.md`: the interface, settings and pitfalls in short form.

## When to use native Vantiq instead

Vantiq 1.45 already reaches ITSM systems. Checked against the release notes, VIA's documentation and the 2026-10-24 out-of-the-box audit (`research_notes/OOTB audit/operations_industrial.md`, section 2):

| You want | Use |
|---|---|
| One REST call to ServiceNow or Jira from VAIL | A REMOTE source, with `@secrets(...)` and on-demand OAuth tokens |
| An LLM that calls ITSM tools | The GenAI Tool component with MCP tools and an `authorizer`, governed by the MCP tool policy (`com.vantiq.accel.mcpclient.ClientKit`); ServiceNow also ships its own Action Fabric MCP server |
| Camel routes | The Camel connector, which runs `camel-servicenow` |
| Maximo or SAP work orders | The CMMS work orders recipe (`recipes/cmms-work-orders.md`), or a custom adapter for this asset (see [Custom adapters](#custom-adapters)) |

The audit found five things missing, and this asset adds only those:

1. A write that happens only with a server-verified, single-use approval bound to that ticket.
2. Idempotency: a re-delivered or repeated alert never opens a second ticket, including two concurrent calls with the same key.
3. The ticket id and URL flow back to the caller, and status changes flow back as events.
4. A swappable target: ServiceNow, Jira, a mock or a customer adapter.
5. A test mode for demos.

## What you get

| Resource | Kind | Purpose |
|---|---|---|
| `com.vantiq.accel.itsm.Tickets` | Service | `ticketKey`, `raise`, `tryRaise`, `addNote`, `getTicket`, `listTickets`, `syncNow`, `healthCheck`. Outbound events `TicketRaised` and `TicketChanged`. |
| `com.vantiq.accel.itsm.MockItsm` | Service | The mock target. It is also the reference implementation of the adapter contract (`create`, `findByKey`, `get`, `addNote`), has `setStatus` for demos, and `emulate`, the testMode emulator for ServiceNow and Jira. |
| `com.vantiq.accel.itsm.Ticket` | Type | One row per ticket raised: key, target, ids, URL, status, the caller's context, the approval, and the status history. Rows expire after 365 days. |
| `com.vantiq.accel.itsm.MockTicket` | Type | Tickets of the mock target and of the testMode emulator. Rows expire after 30 days. |
| `com.vantiq.accel.itsm.MockRequest` | Type | Every request the testMode emulator answered. Rows expire after 1 day. |
| `com/vantiq/accel/itsm/TicketActions/README.md` | Document | This guide |
| `com/vantiq/accel/itsm/TicketActions/AGENTS.md` | Document | Context for AI coding assistants: interface, configuration, pitfalls |

Hidden implementation:
- the REMOTE sources `ServiceNow`, `ServiceNowOAuth` and `Jira`, all installed **inactive**;
- the type `ApprovalUse`, which makes each approval usable once;
- the type `SyncRun`, whose one row holds when the scheduled sync last ran;
- the global state type `TicketsState`, which nothing reads: it is there because a scheduled procedure must belong to a stateful service;
- the install-time configuration generator `TicketsAssembly`.

## How a raise works

1. **Key.** Every ticket carries a key. `ticketKey(source, assetId, condition)` derives it: the same alert always gives the same key, whatever its case or spacing. The key is `VQ` followed by 18 letters and digits (20 characters), which fits a ServiceNow `correlation_id`, a Jira label and SAP's 20-character external reference. Or pass your own key, of up to 32 letters, digits, `.`, `:`, `-` or `_`. Keys are compared without case, as ServiceNow compares `correlation_id`, so a given key is stored and returned in upper case.
2. **Repeat.** If a ticket already holds the key, it is returned with `created: false`. Nothing is written, so no approval is needed. A ticket holds its key while it is creating, open or resolved, and frees it when it closes. The next alert after that opens a new ticket. A ticket raised under another configuration (another target, testMode on or off, another instance, site or adapter service, another table or project) never stands in for the configured system's ticket: the raise frees its key first (see [Limits](#limits)). A target that can't be reached at all, such as a misspelt one, is refused before anything else, so it never frees a valid ticket's key.
3. **Approval.** Otherwise the approval must be:
   - approved, and not past its own `expiresAt`;
   - decided within `approvalMaxAgeSeconds` (one hour by default), and not in the future;
   - bound to this key through `context.ticketKey`;
   - unused. Use is recorded under the `approvalId` the approval source returns, so another spelling of the same approval (its code, `APR-` and the code, any case) counts as the same one, and under a fingerprint of the key and the decision time, so a source that hands back a different id for the same approval can't reuse it either.

   It is read on the server through the `approvalProcedure` setting (see [Approvals](#approvals)).
4. **Claim.** The raise claims the key with a row in a type that has a unique index on it. Of concurrent raises for one key, exactly one wins. The others return the winner's ticket with `created: false` and `status: "creating"`, and its ids follow on `TicketRaised`. A claim older than `claimTimeoutSeconds` belongs to a raise that stopped half-way, and the next raise takes it over.
5. **Use.** The approval's use is recorded under a second unique index, so presenting it again, under another spelling or from two raises at once can't open a second ticket.
6. **Lookup, then create.** The target is asked for an open ticket carrying the key, and a ticket is created only when there is none. A ticket the target already had (opened by an earlier attempt whose response was lost, or by hand) is recorded instead, and the approval counts as used, because that ticket may be the one it authorized. Before creating, the raise checks the claim is still its own, so a raise that ran past `claimTimeoutSeconds` doesn't create a second ticket.
7. **Record.** The ticket is stored and `TicketRaised` is published. If a step fails before a ticket is recorded, the claim and this raise's approval are released, so the same call can simply be retried. A create that fails in a way that may still have reached the target (HTTP 5xx, a timeout) keeps the approval reserved for this key instead: the retry finds that ticket, or creates it, and no other ticket can use the approval.

## Before you install

- Vantiq 1.45 or later.
- **For approvals,** one of these (see [Approvals](#approvals)):
  - Reliable outbound delivery (`com.vantiq.accel.notify.Hub` 0.2.3 or later), which collects approvals over Teams, Slack or email. It isn't a declared dependency, so install it yourself.
  - Your own approval lookup.
  - `requireApproval: false`, where something else governs the calls.
- **For ServiceNow:** an instance, and an integration user allowed to read and write the incident table, or the table you set, through the Table API. With basic authentication, store the user's password in a Secret. With OAuth client credentials, register an OAuth client in the instance's Application Registry and store its secret in a Secret. ServiceNow accepts the `client_credentials` grant only where the instance has it enabled. A free Personal Developer Instance (developer.servicenow.com) is enough for a first test.
- **For Jira Service Management Cloud:** a site, a project, and an Atlassian account allowed to create issues and add comments there. Store the account's API token (id.atlassian.com, Security, API tokens) in a Secret.
- Create each Secret in the IDE (**Administer > Secrets**) and paste the value there. Never put a value in a configuration property, a procedure or source control. Name the Secrets after the defaults below, or use any names and set the `...Secret` properties. Install doesn't check that they exist; `healthCheck` does.

## Configuration

Every property is optional. With no configuration the asset runs against the mock target, with approvals through Reliable outbound delivery.

| Property | Type | Default | Description |
|---|---|---|---|
| `target` | String | `mock` | Where tickets go: `mock`, `servicenow`, `jira`, or `custom` (the service in `customAdapterService`). |
| `testMode` | Boolean | `false` | Dry run for `servicenow` and `jira`: requests go to the built-in emulator and are logged in `MockRequest`, the sources stay inactive, and nothing is sent. |
| `requireApproval` | Boolean | `true` | `raise` needs a verified approval bound to the key before it writes. |
| `approvalProcedure` | String | `com.vantiq.accel.notify.Hub.getApproval` | The procedure that returns an approval by `approvalId`. |
| `approvalMaxAgeSeconds` | Integer | `3600` | How long after its decision an approval can still open a ticket. 60 to 604800. |
| `claimTimeoutSeconds` | Integer | `300` | How long a raise may take, target lookup and create together, before another raise may take its key over. 60 to 3600. Set it above your custom adapter's slowest create. |
| `syncIntervalSeconds` | Integer | `300` | How often open and resolved tickets are read back from the target. 60 to 86400, or `0` to turn the scheduled sync off. |
| `allowedFields` | String | none | Comma-separated target field names a request may set in `fields`, for example `u_site,cmdb_ci` (ServiceNow) or `components` (Jira). Empty allows none. |
| `auditRecords` | String | `tagged` | Native audit records for `raise` and `addNote`: `tagged` writes one when the request's context carries a `contextId`, `all` writes every decision, `off` writes none. |
| `customAdapterService` | String | none | For `custom`: the service that implements the adapter contract. |
| `serviceNowInstanceUrl` | String | none | For `servicenow`: the instance URL, for example `https://dev12345.service-now.com/`. |
| `serviceNowTable` | String | `incident` | For `servicenow`: the table tickets are created in. |
| `serviceNowAuth` | String | `basic` | For `servicenow`: `basic` (user and password) or `oauth` (client credentials). |
| `serviceNowUser` | String | none | For `servicenow` with `basic`: the integration user's name. |
| `serviceNowPasswordSecret` | Secret | `com.vantiq.accel.itsm.ServiceNowPassword` | For `servicenow` with `basic`: the Secret holding the password. |
| `serviceNowClientId` | String | none | For `servicenow` with `oauth`: the OAuth client id. |
| `serviceNowClientSecretSecret` | Secret | `com.vantiq.accel.itsm.ServiceNowClientSecret` | For `servicenow` with `oauth`: the Secret holding the client secret. |
| `serviceNowResolvedStates` | String | `6` | For `servicenow`: comma-separated state values that mean resolved. `6` is Resolved on the incident table. |
| `jiraSiteUrl` | String | none | For `jira`: the site URL, for example `https://yourcompany.atlassian.net/`. |
| `jiraUser` | String | none | For `jira`: the email address of the account the API token belongs to. |
| `jiraApiTokenSecret` | Secret | `com.vantiq.accel.itsm.JiraApiToken` | For `jira`: the Secret holding the API token. |
| `jiraProjectKey` | String | none | For `jira`: the project tickets are created in, for example `OPS`. |
| `jiraIssueType` | String | `Task` | For `jira`: the issue type name. Use your Jira Service Management project's incident type if it has one. |
| `jiraPriorityNames` | String | `Highest,High,Medium,Low,Lowest` | For `jira`: five priority names for severity 1 to 5. Empty leaves the priority to Jira. |

Example install configuration for ServiceNow with basic authentication, after you created the Secret `ServiceNowIntegration`:

```
Subscriber.installAssembly("com.vantiq.accel.itsm.TicketActions", "<catalog>", {
    target: "servicenow", serviceNowInstanceUrl: "https://dev12345.service-now.com/",
    serviceNowUser: "vantiq.integration", serviceNowPasswordSecret: "ServiceNowIntegration",
    allowedFields: "cmdb_ci"
})
```

To check a ServiceNow or Jira configuration before anything is sent, install it with `testMode: true` first. To change the configuration, reinstall with the new values, or update the namespace's `system.assemblyconfigs` record for this assembly **by its name**. Upserting the record re-applies the overlays at once; writing `{}` restores every default.

## Privileges and data

What this asset needs, what it stores and where data goes. Checked on Vantiq 1.45.0-SNAPSHOT (commit 59dfc4d, built 2026-10-22), 30 October 2026.

| Area | This asset |
|---|---|
| To install | A namespace developer or admin runs `Subscriber.installAssembly("com.vantiq.accel.itsm.TicketActions", <catalog>, <configuration>)`. There are no dependent assemblies. Reliable outbound delivery is needed only for its approvals, and is reached by name. You create the Secrets yourself, in the IDE; install only records their names. |
| To call | The interface is `com.vantiq.accel.itsm.Tickets`. `ticketKey`, `getTicket(key)`, `listTickets` and `healthCheck` only read. `raise`, `tryRaise`, `addNote`, `syncNow` and `getTicket(key, true)` write `Ticket` (and `ApprovalUse`), which is read-only for the `user` profile, so a `user`-profile caller can read tickets but not raise, note or refresh them: that write fails with the platform's access error rather than one of this asset's codes. Call the asset from your own procedure that runs with a developer profile. `addNote` needs no approval: with `internal: false` the note reaches the requester in the ITSM system. |
| | `MockItsm` is public too. `create`, `findByKey`, `get` and `addNote` are public because the asset calls an adapter by name, as it calls yours. They write only `MockTicket`, and `setStatus` changes only mock and emulated tickets. `emulate` writes only `MockTicket` and `MockRequest`. None of them reaches an outside system. `TicketsAssembly.generateResourceConfigs` is public as the assembly's generation procedure. |
| Secrets it reads | Three, each named by an install property. The asset holds only the names, and can't read the values. |
| | `serviceNowPasswordSecret` (default `com.vantiq.accel.itsm.ServiceNowPassword`): the ServiceNow user's password, with `serviceNowAuth: basic`. |
| | `serviceNowClientSecretSecret` (`com.vantiq.accel.itsm.ServiceNowClientSecret`): the OAuth client secret, with `serviceNowAuth: oauth`. |
| | `jiraApiTokenSecret` (`com.vantiq.accel.itsm.JiraApiToken`): the Jira API token. |
| Sources and outbound hosts | Three REMOTE sources, every one installed **inactive**. A source becomes active only when `target` selects it and `testMode` is off. The asset reaches no host other than these. |
| | `ServiceNow`: `serviceNowInstanceUrl`, Table API `api/now/table/<serviceNowTable>`. |
| | `ServiceNowOAuth`: `<serviceNowInstanceUrl>oauth_token.do`, only with `serviceNowAuth: oauth`. |
| | `Jira`: `jiraSiteUrl`, REST API v3 (`rest/api/3/issue`, `rest/api/3/search/jql`, `rest/api/3/project`). |
| | With `target: custom`, your adapter service decides what it reaches. |
| Inbound endpoints | None. Status changes are read by polling (`syncIntervalSeconds`), not received. |
| Types it writes | `Ticket`: key, target, ticket id, number and URL, status and history, title, severity, category, your `context`, the `approvalId` and who approved (`approvedBy`), the calling user, timestamps. Not the description, the fields or any note. Read-only for `user`; rows expire after 365 days. |
| | `ApprovalUse`: approval id, key, ticket row, user, time. Rows expire after 30 days. |
| | `SyncRun`: one row, the time of the last scheduled sync. It doesn't expire. |
| | `MockTicket`: mock and emulated tickets, with the whole request as sent and the notes. Rows expire after 30 days. |
| | `MockRequest`: each emulated request (method, path, query, body). Rows expire after 1 day. |
| Audit records and logs | With `auditRecords` `tagged` (the default) or `all`, one native `audits` record per `raise` and `addNote` decision: `op` `itsm.raise` or `itsm.addNote`; the decision (created, existing, denied, failed or duplicate; added or failed); `contextId` and `taskId` from your context; the user; the key, target, testMode, ticket id and number, the approval's own id (a caller's id only when it is well formed) and approver, severity, the names of extra fields, the error code and retryable flag; for notes, internal or not and the length. **Never the title, description, category, field values or note text.** A note's record carries the context of the raise that opened the ticket. Audits are permanent. Logs: a warning when an audit record can't be written, and debug lines for concurrent updates. |
| Model calls | None. |
| Data leaving the namespace | To the configured ITSM system only: the title, description, severity (as urgency and impact, or priority), category, assignment group, allow-listed fields, the key and the notes you add. Nothing in `testMode`, or with the mock target. |
| Runs as | The caller's identity. The scheduled sync runs as the service's own scheduled procedure. Nothing uses `asOrgAdmin`. |

Data retention: `Ticket` rows 365 days, `ApprovalUse` 30 days, `MockTicket` 30 days, `MockRequest` 1 day; the one `SyncRun` row and the audit records are permanent. The tickets themselves live in your ITSM system under its own retention.

## Raising a ticket

```
// 1. The key, from the alert.
var key = com.vantiq.accel.itsm.Tickets.ticketKey("vibration-monitor", "PUMP-101", "HIGH_VIBRATION")

// 2. Is there already a ticket? Then there's nothing to approve.
var existing = com.vantiq.accel.itsm.Tickets.getTicket(key)

// 3. Ask for an approval bound to the key (Reliable outbound delivery shown; any approval source works).
var asked = com.vantiq.accel.notify.Hub.requestApproval(channel: "teams", approver: "29:...", target: "Ops approvals",
    question: "Open a P2 incident for high vibration on PUMP-101?", context: {ticketKey: key, alertId: "A-1042"})

// 4. Once ApprovalDecided says approved:
var ticket = com.vantiq.accel.itsm.Tickets.raise({
    source: "vibration-monitor", assetId: "PUMP-101", condition: "HIGH_VIBRATION",
    title: "High vibration on PUMP-101", description: "RMS 11.2 mm/s for 10 minutes.",
    severity: 2, category: "hardware", assignmentGroup: "<group sys_id>",
    context: {collaborationId: "...", contextId: "...", taskId: "..."}
}, asked.approvalId)
// {key, target, ticketId, number: "INC0010042", url, status: "open", created: true}
```

| Request property | Meaning |
|---|---|
| `key` | Your own key, stored in upper case. Without it the key is `ticketKey(source, assetId, condition)`, so `assetId` and `condition` are then required. |
| `title` | Required, at most 160 characters. |
| `description` | At most 4000 characters. |
| `severity` | 1 (highest) to 5. Defaults to 3. |
| `category` | At most 40 characters. |
| `assignmentGroup` | At most 100 characters. For ServiceNow, give the group's sys_id. |
| `fields` | Extra target fields, each named in `allowedFields`. They can't replace a field the asset sets itself. |
| `context` | Your own ids, at most 2000 characters as JSON. It comes back on `TicketRaised` and `TicketChanged`, and its `contextId` and `taskId` tag the audit records. |

Unknown request properties are refused rather than ignored, so a misspelt field never drops data silently.

- **From a VEH or a GenAI tool,** call `tryRaise` instead of `raise`. It runs the same pipeline but returns `{ok: false, error: {code, name, message, retryable, httpStatus}}` instead of throwing. An exception stops a VEH's event path, and in a GenAI Tool task it aborts the whole flow instead of reaching the model.
- **From an agent,** the skill reads `contextId` and `taskId` with `io.vantiq.ai.Agent.getCurrentTask()` and passes them in `context`: a shared service can't read the agent's task itself.
- **Notes:** `addNote(key, text, internal)`. `internal` defaults to true: a work note in ServiceNow, an internal comment in Jira Service Management. `false` makes the note visible to the requester. Notes need no approval; the ticket they go on was approved.
- **Reading:** `getTicket(key, refresh)` returns the ticket that holds the key, or the most recent one that had it, or null. `listTickets(status, limit)` lists tickets, newest first.

## Approvals

`raise` reads the approval through `approvalProcedure`, which is called by name with one argument, `approvalId`. It must return the approval, or null when there is none:

```
{approvalId, status, decidedAt, decidedBy, context: {ticketKey}}
```

- `status` must be `approved`. Any other status is refused, including `pending`, `rejected`, `expired`, `cancelled` and `decided` (a custom option).
- `approvalId` is the approval's own id. It is what is recorded as used, whatever spelling the caller passed. Return the same id for the same approval every time; the fingerprint (key and `decidedAt`) catches a source that doesn't, so keep `decidedAt` stable too.
- `decidedAt` (a DateTime, or ISO-8601 text; anything else is refused) must be within `approvalMaxAgeSeconds`, and not more than a minute in the future.
- `expiresAt`, when the source returns one, must not have passed: the Hub's approvals expire `approvalTimeoutSeconds` after they are asked.
- `context.ticketKey` must equal the request's key, ignoring case, so an approval for one alert can't open a ticket for another.
- `decidedBy` is stored as `approvedBy` and written to the audit record.

The default, `com.vantiq.accel.notify.Hub.getApproval`, returns exactly this. Ask with `requestApproval`, `askApprover` or the `RequestApproval` event, and put the key in `context.ticketKey`. To use another approval system, write a procedure with this signature and result, and set `approvalProcedure` to its full name.

The Hub is reached by name, not declared in `dependentAssemblies`. A declared dependency would install the Hub, and its six channel sources, into every namespace that only wants ServiceNow tickets behind its own approval system. `healthCheck` reports a missing approval procedure as an issue instead. The release suite covers both paths: the Hub's own `getApproval`, and a stub approval source in the custom-target run.

Refusals are `approvalRequired` (no approval given) and `approvalInvalid` (with the reason: malformed id, unknown, not approved, expired, too old, decided in the future, bound to another key or to none, or already used). An approval is used up whenever a raise records a ticket, created or found in the target. If the raise fails before that, it stays usable for a retry; after a create whose outcome is unknown, only for a retry of the same key.

## Targets

### ServiceNow

| Request | ServiceNow (Table API) |
|---|---|
| key | `correlation_id`, with `correlation_display` set to `Vantiq` |
| `title` | `short_description` |
| `description` | `description` |
| `severity` 1 to 5 | `urgency` and `impact` 1/1, 1/2, 2/2, 2/3 and 3/3, which give priorities 1 to 5 in ServiceNow's default priority matrix |
| `category` | `category` |
| `assignmentGroup` | `assignment_group` |
| `fields` | sent as they are |
| note, internal | PATCH `work_notes` |
| note, public | PATCH `comments` |

- Lookup: `GET api/now/table/<table>?sysparm_query=correlation_id=<key>^active=true^ORDERBYDESCsys_created_on`. New, in-progress, on-hold and resolved incidents are active; closed and cancelled ones are not.
- Status: inactive is `closed`; a state in `serviceNowResolvedStates` is `resolved`; anything else is `open`. `targetStatus` is the state value. A record the Table API no longer returns (HTTP 404) isn't closed on that evidence, because ServiceNow also answers 404 when an ACL hides it; the ticket keeps its status and gets a `syncError`.
- URL: `<instance>/<table>.do?sys_id=<sys_id>`.
- `healthCheck` reads one record of the table to prove the connection and the credentials.

### Jira Service Management (Cloud)

| Request | Jira (REST API v3) |
|---|---|
| key | a label |
| `title` | `summary` |
| `description` | `description`, as an Atlassian Document Format document with one paragraph per line |
| `severity` 1 to 5 | `priority` by name, from `jiraPriorityNames` |
| `category`, `assignmentGroup` | not sent (map them through `fields` if your project has such fields) |
| project, issue type | `jiraProjectKey`, `jiraIssueType` |
| `fields` | sent as they are |
| note | `POST issue/<id>/comment` with the `sd.public.comment` property, `internal` true or false |

- Lookup: `GET rest/api/3/search/jql` with `labels = "<key>" ORDER BY created DESC`, keeping the newest issue that isn't closed.
- Status: Jira's status categories To Do and In Progress are `open`. Done is `closed`, except a status named Resolved, which is `resolved`. `targetStatus` is the status name. An issue Jira no longer returns (HTTP 404, also its answer when the account lost access) gets a `syncError`, not `closed`.
- URL: `<site>/browse/<issue key>`.
- `healthCheck` reads the project.

### Mock

`MockItsm` keeps tickets in `MockTicket`, numbered `MOCK-` followed by eight characters. They have no URL. Change a ticket's status as someone working it would: `MockItsm.setStatus(<ticketId or number>, "new" | "inProgress" | "onHold" | "resolved" | "closed" | "cancelled")`. By default this refreshes the asset's own ticket at once, which publishes `TicketChanged`; pass `notify: false` to leave the change for the next sync, as a real ITSM change would. A title containing `[mock:itsm-fail-transient]` or `[mock:itsm-fail-permanent]` makes `create` fail, so a demo can show `targetError`.

### Custom adapters

Set `target: custom` and `customAdapterService` to a service with these four public procedures. The asset calls them by name, with named arguments:

| Procedure | Returns |
|---|---|
| `create(ticket Object)` | The new ticket. `ticket` is `{key, title, description, severity, category, assignmentGroup, fields}`. |
| `findByKey(key String)` | The newest ticket carrying the key that isn't closed, or null. |
| `get(ticketId String)` | The ticket, or null when it no longer exists. |
| `addNote(ticketId String, text String, internal Boolean)` | `{noteId}`, or `{}`. |

A ticket is `{ticketId, number, url, status, targetStatus}`, with `status` `open`, `resolved` or `closed`. Report a failure by throwing (retryable when the error code ends in `.retryable`) or by returning `{error: {message, retryable}}`. Returning it keeps the namespace's error log clean, because a public procedure that throws always leaves an error record. `MockItsm` is a complete example, and `healthCheck` checks that all four procedures exist.

The asset calls the adapter by name, so its procedures must be public, and anyone who can run procedures in the namespace can call your `create` directly, without the approval gate. Treat the adapter like the source it wraps: keep it out of MCP servers (don't pass it to `ServerKit.exposeService`) and out of agent and GenAI tool lists, and expose `com.vantiq.accel.itsm.Tickets` instead.

For **IBM Maximo** or **SAP S/4HANA Plant Maintenance**, the CMMS work orders recipe (`recipes/cmms-work-orders.md`) has the REST mapping, the key fields (`externalrefid`, `MaintNotifExtReferenceNumber`) and the gotchas, such as SAP's CSRF token. Wrap its `raiseInMaximo` or `raiseInSap` lookup and create in the four procedures above, and the asset adds the approval, idempotency, status sync and events. The key from `ticketKey` is 20 characters, so it fits SAP's 20-character reference as it is.

## Events and status sync

| Event | When | Payload |
|---|---|---|
| `TicketRaised` | A ticket is recorded for a key, created or found in the target | `{key, target, ticketId, number, url, context}` |
| `TicketChanged` | A ticket's status moves | `{key, target, ticketId, number, status, previousStatus, closed, context}` |

Subscribe on `/services/com.vantiq.accel.itsm.Tickets/TicketRaised` and `/services/com.vantiq.accel.itsm.Tickets/TicketChanged`, in a VEH or a rule. `status` is `open`, `resolved` or `closed`. `closed` is true once the ticket is closed or cancelled and its key is free again. Close your alert on `resolved` or `closed`: a ticket can reach `closed` without passing through `resolved`, for example Jira's usual To Do, In Progress, Done workflow, a cancellation, or two changes between polls. The events aren't reliable events, so a subscriber that was down misses them: reconcile from `listTickets` or `getTicket(key, true)` when it comes back.

Status changes are read from the target, not pushed by it:
- every `syncIntervalSeconds` (5 minutes by default) for every open and resolved ticket, up to 100 per run, least recently synced first;
- at once with `getTicket(key, true)` or `syncNow()`.

Only tickets of the configured target and testMode are read. A failed read keeps the ticket as it was, with the reason in `syncError`, and three retryable failures in a row (the target is down) end the run early. The sync also finishes raises that stopped half-way: a claim left in `creating` for longer than `claimTimeoutSeconds` gets its ticket recorded if the target has one, and is released if not. An adapter's `get` that returns null counts as closed; ServiceNow and Jira never report null.

The scheduled sync is a procedure that runs every minute and syncs when `syncIntervalSeconds` have passed since its last run, so an interval is rounded up to whole minutes. Its first run comes within a minute of the install. `healthCheck` shows the last run in `scheduledSync.lastRunAt`, and warns when no run is on record or when two intervals have gone by without one.

## Test mode

- **The mock target** (the default) runs everything inside the namespace: raise, notes, sync, events and failures. It is meant for demos and the release suite.
- **`testMode: true`** with `servicenow` or `jira` runs the real ServiceNow or Jira mapping, but `MockItsm.emulate` answers instead of the remote system, with that system's response and error shapes. Each request is logged in `MockRequest`, so you can see exactly what would be sent. The sources stay inactive, so nothing can leave the namespace. `MockItsm.setStatus` works on emulated tickets too.
  - The emulator checks what this asset always sends, and is stricter than the real systems in places.
  - It doesn't check credentials, ServiceNow ACLs and business rules, or the fields and workflows of your Jira project.
- Vantiq's native source Mock Mode is refused on installed sources (FINDINGS B21), which is why the asset has its own test mode.

## Errors

| Code | When | Retry? |
|---|---|---|
| `com.vantiq.accel.itsm.approvalRequired` | A write is needed and no approval was given | After asking for an approval |
| `com.vantiq.accel.itsm.approvalInvalid` | The approval id is malformed, or the approval is unknown, not approved, expired, too old, decided in the future, bound to another key or to none, or already used | With another approval |
| `com.vantiq.accel.itsm.invalidRequest` | The request, a key or a note is malformed; the message lists every problem | After fixing the request |
| `com.vantiq.accel.itsm.targetError` | The target refused or failed. The message starts with `[retryable]` (HTTP 408, 425, 429 and 5xx, timeouts, refused or reset connections) or `[not retryable]` (anything else, including an inactive source and an unknown host) | When `[retryable]`, with the same request and approval |

`tryRaise` returns the same codes as values, with `retryable` and `httpStatus` as separate fields.

## Verify

1. Run `com.vantiq.accel.itsm.Tickets.healthCheck()`.
   - `healthy: true` means the target is supported and complete, the approval procedure exists, and the store can be read. For ServiceNow and Jira it also means one read request succeeded.
   - `adapter` shows the target, the source, its URL, user and Secrets, and the check request's result.
   - `tickets` counts tickets by status, raises stopped half-way, and sync errors.
   - `scheduledSync` shows when the scheduled sync last ran and whether it is overdue. Run the check again a minute after the install: the warning that the sync hasn't run yet should be gone.
2. With the mock target, raise a ticket as in [Raising a ticket](#raising-a-ticket), resolve it with `MockItsm.setStatus`, and watch `TicketChanged`.
3. Reinstall with your target and `testMode: true`, raise once, and read `MockRequest` to see the requests.
4. Reinstall with `testMode: false`, check `healthCheck` again, and raise one real ticket.

**Release suite.** The asset folder's `tests/` directory holds the native Vantiq Tests suite (`com.vantiq.accel.itsm.tests.ReleaseSuite`, 22 tests) and its runner, `tests/run_release.py`. It loads the test-only service `com.vantiq.accel.itsm.tests.ReleaseTests` (not part of the assembly), sets the configuration, runs the suite, then runs `ReleaseTests.throwChecks` for the exceptions the throwing procedures raise (a native test fails whenever a public procedure throws), and removes the tickets and fixture approvals it created. Fixture approvals are bound to `RT-` keys, which `ticketKey` can never produce, and expire within minutes. It covers:
- key determinism, and that no derived key can carry the fixtures' `RT-` prefix;
- each approval refusal: missing, not approved, expired, past its `expiresAt`, too old, wrong key, reused, and reused through its code, `APR-` form, alias or an echoed id;
- idempotent repeats; ten concurrent raises for one key, with one ticket, one target ticket and one used approval as the result; the claim takeover, and its release keeping the stopped raise's approval;
- tickets raised under another target, instance or testMode letting go of their keys and staying out of the sync, and a ticket already in the target being recorded;
- state changes producing `TicketChanged`, the sync, the sync's recovery of stopped raises, and the scheduled sync picking up a change by itself within two minutes;
- each adapter's request mapping, target errors (with the approval reserved after an unknown outcome), invalid requests, audit records and `healthCheck`.

Run it once per target configuration: mock, ServiceNow in testMode, Jira in testMode, and custom with a stub approval source.

## Limits

- **Status sync is polling.** ServiceNow business rules and Jira webhooks could push changes, but they need an inbound endpoint this version doesn't create. The lag is at most `syncIntervalSeconds`.
- **One configuration per namespace.** After a reinstall that changes where tickets go (the target, testMode, the instance, site or adapter service, the ServiceNow table or Jira project), tickets raised before are *detached*: they keep their last status but aren't synced, and each lets go of its key for good (`retiredAt`, `syncError`) at the next raise with that key. `healthCheck` counts them.
- **The approval binds the key, not the content.** An approval for a P4 ticket with one description can open a P1 with another, for the same key. Put the severity in the approval question, and keep the key specific.
- **Jira's search lags behind its writes.** A retry seconds after a create timed out can miss the new issue and open a second one. Retry after a minute, or rely on the sync's recovery.
- **Reopened tickets don't take their key back.** A ticket that reopens after it closed is still tracked, but a new alert with its key opens a new ticket.
- **ServiceNow and Jira weren't reached in these tests.** Their request and response shapes were checked against the asset's emulator, which follows each vendor's published API, not against live instances. Not yet verified:
  - credentials, OAuth client credentials against an instance, ACLs and business rules;
  - a reference field such as `assignment_group` given by name rather than sys_id;
  - Jira Service Management's `sd.public.comment` property on a live site;
  - your project's priority names and issue types.

  Verify with a ServiceNow Personal Developer Instance or a Jira test site before relying on them.
- **`user`-profile callers** can read but can't raise, note or refresh (see "Privileges and data").
- **Approvals expire in the approval system too.** A Hub approval that times out unanswered has status `expired`. Ask again; the key stays the same.

## Changelog

- **0.1.2** (2026-12-08): fixes the scheduled sync in a namespace that has just installed the asset. On release 1.45.0 the service's state is null there, so in 0.1.1 the sync failed on every one-minute tick, status changes were never read back, and the namespace collected an error record a minute. The time of the last run is now kept in the one-row type `SyncRun`, and two server nodes that fire the same tick no longer both sync. `healthCheck` reports the last scheduled run and warns when the sync has stopped. Tickets, approvals and settings are unchanged; a plain reinstall is enough.
- **0.1.1** (2026-11-15): documentation only. Adds the `AGENTS.md` document for AI coding assistants, and lists `new` among the statuses `MockItsm.setStatus` takes. No change in behaviour.
- **0.1.0** (2026-10-30): first release. ServiceNow, Jira Service Management, mock and custom targets; approvals verified on the server and used once; idempotent and concurrency-safe raises; `TicketRaised` and `TicketChanged`; scheduled sync; testMode emulator; native audit records; `tryRaise` for VEHs and GenAI tools.
