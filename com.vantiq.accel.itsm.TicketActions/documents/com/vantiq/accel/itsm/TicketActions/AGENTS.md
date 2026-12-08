# Governed ITSM ticket actions (`com.vantiq.accel.itsm.TicketActions`) 0.1.2

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/itsm/TicketActions/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.1.1 files on 2026-11-15.

## What it does

It opens and tracks tickets in ServiceNow, Jira Service Management, a mock or your own adapter, in plain VAIL with no LLM in the write path. Over a native REMOTE source it adds a server-verified, single-use approval bound to the ticket key, one ticket per key under repeats and concurrent calls, ids and status changes coming back as events, a swappable target and a test mode. It declares no dependencies; approvals come from Reliable outbound delivery (`com.vantiq.accel.notify.Hub`) by name unless you set your own lookup.

It doesn't:
- receive pushes from ServiceNow or Jira. Status comes back by polling every `syncIntervalSeconds`, or on `syncNow` and `getTicket(key, true)`.
- check the ticket's content against the approval. The approval binds the key only, so put the severity in the approval question and keep keys specific.
- reach Maximo or SAP itself. Wrap the CMMS work orders recipe (`recipes/cmms-work-orders.md`) in a custom adapter.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.itsm.Tickets`:
- `ticketKey(source?: String, assetId?: String, condition?: String): String`: the key for an alert, `VQ` plus 18 letters and digits, the same whatever the case or spacing. Throws `com.vantiq.accel.itsm.invalidRequest` when `assetId` or `condition` is blank.
- `raise(request: Object, approvalId?: String): Object`: request `{key?, source?, assetId?, condition?, title, description?, severity?, category?, assignmentGroup?, fields?, context?}`, returns `{key, target, ticketId, number, url, status, created}`. A key a ticket already holds returns that ticket with `created: false` and needs no approval; `status: "creating"` means a concurrent raise is opening it and its ids follow on `TicketRaised`. Unknown request properties are refused. Throws `com.vantiq.accel.itsm.` plus `approvalRequired`, `approvalInvalid`, `invalidRequest` or `targetError`.
- `tryRaise(request: Object, approvalId?: String): Object`: the same pipeline, returning `{ok, ticket, error}` with error `{code, name, message, retryable, httpStatus}` instead of throwing.
- `addNote(key: String, text: String, internal?: Boolean): Object`: adds a note, internal by default (a ServiceNow work note, a Jira internal comment); `internal: false` reaches the requester. Needs no approval. Returns `{key, target, ticketId, number, internal, noteId, addedAt}`. Throws `invalidRequest` for a blank or unknown key, a ticket still creating or raised under another configuration, or text over 4000 characters, and `targetError` when the target refuses.
- `getTicket(key: String, refresh?: Boolean): Object`: the ticket holding the key, else the latest that had it, else null. With `refresh` true it reads the target first and may publish `TicketChanged`; a failed read comes back in `syncError`. Throws `invalidRequest` for a blank key.
- `listTickets(status?: String, limit?: Integer): Object[]`: newest first, filtered by `creating`, `open`, `resolved` or `closed`; 50 by default, 500 at most. Throws `invalidRequest` for any other status.
- `syncNow(): Object`: reads up to 100 open and resolved tickets of the current configuration, publishes `TicketChanged` for each move, and finishes raises stopped past `claimTimeoutSeconds`. Returns `{checked, changed, failed, skipped, recovered, halted, errors, syncedAt}`; `halted` means three retryable failures in a row.
- `healthCheck(): Object`: returns `{healthy, version, target, testMode, requireApproval, approvalProcedure, adapter, tickets, scheduledSync, issues, warnings}` and more. Checks the target, the approval procedure and the ticket store, and for ServiceNow and Jira sends one read request (to the emulator in testMode). `scheduledSync` is `{lastRunAt, overdue}`; a warning says when the scheduled sync hasn't run or has stopped. Run it after install and after any configuration change.

Service `com.vantiq.accel.itsm.MockItsm` (the mock target, the reference adapter and the testMode emulator; it writes only `MockTicket` and `MockRequest`):
- `create(ticket: Object): Object`, `findByKey(key: String): Object`, `get(ticketId: String): Object` and `addNote(ticketId: String, text: String, internal?: Boolean): Object`: the adapter contract, which `Tickets` calls for you. Failures come back as `{error: {message, retryable}}`; a title containing `[mock:itsm-fail-transient]` or `[mock:itsm-fail-permanent]` makes `create` fail. Read them as the model for a custom adapter; calling them skips the approval gate.
- `setStatus(ticket: String, status: String, notify?: Boolean): Object`: moves a mock or emulated ticket, by `ticketId` or number, to `new`, `inProgress`, `onHold`, `resolved`, `closed` or `cancelled`. With `notify` true (the default) it refreshes the asset's ticket at once. Throws `invalidRequest` for an unknown ticket or status.
- `emulate(target: String, request: Object): Object`: answers ServiceNow and Jira request documents in testMode and logs them. Only `Tickets` should call it.

Events (subscribe to `/services/com.vantiq.accel.itsm.Tickets/TicketRaised` and `/services/com.vantiq.accel.itsm.Tickets/TicketChanged`):
- `TicketRaised`: a ticket is recorded for a key, created or found in the target. Payload `{key, target, ticketId, number, url, context}`.
- `TicketChanged`: a ticket's status moved. Payload `{key, target, ticketId, number, status, previousStatus, closed, context}`; `status` is `open`, `resolved` or `closed`, and `closed` is true once the ticket is closed or cancelled and its key free.
- Neither is reliable. A subscriber that was down misses them: reconcile with `listTickets` or `getTicket(key, true)` when it comes back. `context` is the caller's own, from the raise.

Types: `com.vantiq.accel.itsm.Ticket`: one row per ticket (key, target, ids, URL, status, `targetStatus`, context, approval, history, `syncError`, `retiredAt`), written only by the asset, read-only for `user`, kept 365 days; read it through `getTicket` and `listTickets`. `com.vantiq.accel.itsm.MockTicket` (30 days) holds mock and emulated tickets, and `com.vantiq.accel.itsm.MockRequest` (1 day) every request the emulator answered: read it to see what testMode would have sent. The hidden one-row type `com.vantiq.accel.itsm.SyncRun` holds when the scheduled sync last ran; don't write to it. Other visible resources: the README document, and this file as the document `com/vantiq/accel/itsm/TicketActions/AGENTS.md`.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `target` | String | `mock` | `mock`, `servicenow`, `jira` or `custom` (the service in `customAdapterService`) |
| `testMode` | Boolean | `false` | For `servicenow` and `jira`: requests go to `MockItsm.emulate`, are logged in `MockRequest`, and nothing is sent. No effect on `mock` or `custom` |
| `requireApproval` | Boolean | `true` | `raise` writes only with a verified approval bound to the key. Off only where something else governs every call |
| `approvalProcedure` | String | `com.vantiq.accel.notify.Hub.getApproval` | Called by name with `approvalId`; returns the approval or null |
| `approvalMaxAgeSeconds` | Integer | `3600` | How long after its decision an approval can still open a ticket. 60 to 604800 |
| `claimTimeoutSeconds` | Integer | `300` | How long a raise (lookup and create) holds a key before another raise may take it over. 60 to 3600 |
| `syncIntervalSeconds` | Integer | `300` | How often open and resolved tickets are read back. 60 to 86400, or `0` for no scheduled sync |
| `allowedFields` | String | empty | Comma-separated target fields a request may set in `fields`. Empty allows none |
| `auditRecords` | String | `tagged` | Audit records for `raise` and `addNote`: `tagged` (context carries a `contextId`), `all` or `off`. Unknown values mean `tagged` |
| `customAdapterService` | String | empty | For `custom`: the service with public `create`, `findByKey`, `get` and `addNote` |
| `serviceNowInstanceUrl` | String | empty | For `servicenow`: the instance URL |
| `serviceNowTable` | String | `incident` | For `servicenow`: the table tickets are created in |
| `serviceNowAuth` | String | `basic` | For `servicenow`: `basic` or `oauth` (client credentials) |
| `serviceNowUser` | String | empty | For `basic`: the integration user's name |
| `serviceNowPasswordSecret` | Secret | `com.vantiq.accel.itsm.ServiceNowPassword` | For `basic`: the Secret holding the user's password |
| `serviceNowClientId` | String | empty | For `oauth`: the client id from the Application Registry |
| `serviceNowClientSecretSecret` | Secret | `com.vantiq.accel.itsm.ServiceNowClientSecret` | For `oauth`: the Secret holding the client secret |
| `serviceNowResolvedStates` | String | `6` | For `servicenow`: comma-separated state values that mean resolved |
| `jiraSiteUrl` | String | empty | For `jira`: the site URL |
| `jiraUser` | String | empty | For `jira`: the email address of the API token's account |
| `jiraApiTokenSecret` | Secret | `com.vantiq.accel.itsm.JiraApiToken` | For `jira`: the Secret holding the API token |
| `jiraProjectKey` | String | empty | For `jira`: the project tickets are created in, for example `OPS` |
| `jiraIssueType` | String | `Task` | For `jira`: the issue type name |
| `jiraPriorityNames` | String | `Highest,High,Medium,Low,Lowest` | For `jira`: five priority names for severity 1 to 5. Empty leaves the priority to Jira |

Secrets the person creates before installing: for `servicenow`, one holding the integration user's password or the OAuth client secret; for `jira`, one holding the API token. Use the default names above, or any names set in the Secret settings. None for `mock` or `custom`. Install doesn't check them; `healthCheck` does.
Dependencies: no `dependentAssemblies`. The default `approvalProcedure` calls Reliable outbound delivery (`com.vantiq.accel.notify.Hub` 0.2.3 or later) by name: install it yourself, or set your own lookup. The `customAdapterService` is also called by name.
Numbers outside their range are clamped, not refused. The generator `com.vantiq.accel.itsm.TicketsAssembly.generateResourceConfigs` turns these settings into source configurations at install and on reconfiguration, and activates a source only for its target with `testMode` off. It's public only for that; don't call it.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- With Reliable outbound delivery, ask with `requestApproval`, `askApprover` or the `RequestApproval` event, put the key in `context.ticketKey`, and raise once `ApprovalDecided` says approved. Compute the key with `ticketKey` first.
- For your own approval system, write a public procedure that takes `approvalId` and returns `{approvalId, status, decidedAt, decidedBy, expiresAt, context}` or null, and set `approvalProcedure` to its full name. The asset still checks everything: `status` is `approved`, `expiresAt` hasn't passed, `decidedAt` is within `approvalMaxAgeSeconds` and at most a minute ahead, `context.ticketKey` equals the key ignoring case, and the approval is unused. Use is recorded under the returned `approvalId` and a fingerprint of the key and `decidedAt`, so return the same id and the same `decidedAt` every time.
- For another ITSM system, copy the shape of `MockItsm`: public `create`, `findByKey`, `get` and `addNote`, returning `{ticketId, number, url, status, targetStatus}` with `status` `open`, `resolved` or `closed`. Report failures as `{error: {message, retryable}}`. Then set `target: custom` and `customAdapterService`.
- From an agent skill, read `contextId` and `taskId` with `io.vantiq.ai.Agent.getCurrentTask()` and pass them in `context`; a shared service can't read the agent's task.

## Known pitfalls

- `raise` throws. In a VEH that stops the event path, in a GenAI Tool task it aborts the flow, and in a native test any public procedure that throws fails the test even when caught (TA1). Use `tryRaise` there. An unknown id makes the Hub's `getApproval` throw too, which fails a native test even through `tryRaise` (TA1).
- Match errors on the code's last part (`tryRaise` returns it as `name`). Retry a `targetError` only when its message starts with `[retryable]` (or `retryable` is true), with the same request and approval; `[not retryable]` covers everything else, inactive sources and unknown hosts included. A custom adapter's thrown error counts as retryable only when its code ends in `.retryable`.
- An approval is used up whenever a raise records a ticket, created or found in the target. A raise that fails earlier frees it for a retry; after a `[retryable]` create failure it stays reserved for the same key only. A repeat on a held key uses nothing.
- Changing the target, `testMode`, instance, site, adapter service, table or project detaches earlier tickets: they stop syncing, and each gives up its key for good (`retiredAt`, `syncError`) at the next raise with that key, which then needs a new approval. Turning `testMode` off after a dry run is such a change. `healthCheck` counts them as detached. An upsert of `system.assemblyconfigs` without `assembly` fails (TA9).
- Set `claimTimeoutSeconds` above a custom adapter's slowest `create`. Below it, another raise can take the key over and a second ticket can be created; the slow raise then returns `targetError` naming the untracked one.
- Close alerts on `resolved` or `closed`: a ticket can reach `closed` without `resolved`. A reopened ticket doesn't take its key back. A ServiceNow or Jira 404 sets `syncError` rather than closing the ticket, because ACLs also answer 404; a custom adapter's `get` returning null counts as closed.
- Jira's search lags its writes: a retry seconds after a timed-out create can open a second issue, so retry after a minute. The ServiceNow and Jira mappings were checked against the emulator only, never a live instance.
- `user`-profile callers can read but not raise, note or refresh; the write fails with the platform's access error (N17). Call from a procedure that runs with a developer profile.
- In adapter or approval code: a `SELECT` assigned to a variable also sets a variable named after the type's last part (TA4); `create` and `before` are illegal variable names (TA6); a global-state `Value` property takes `getValue()` and `setValue()`, and `get()` and `set()` fail on every scheduled tick (TA8).
- Don't keep anything a scheduled procedure needs in service state. In a namespace that has just installed an assembly the state is null, and every read of it fails (D10). Keep it in a type, as the scheduled sync does with `SyncRun`. The same tick can also fire on two server nodes, so claim the turn with a unique index or `ars_version`.

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead.
- Don't turn `requireApproval` off, or point `approvalProcedure` at a lookup that approves everything, to get a test or demo through. Get a real approval bound to the test's key, or test refusals with `tryRaise` on the mock target.
- Don't call an adapter's `create` directly, and don't expose an adapter service through MCP (`ServerKit.exposeService`) or as an agent or GenAI tool: it writes without the approval gate. Expose `com.vantiq.accel.itsm.Tickets` instead.
- Don't activate the asset's REMOTE sources by hand or try native Mock Mode on them (B21). Use `target` and `testMode`.
- Don't raise or add notes against `servicenow` or `jira` with `testMode` off unless the person asked for real tickets. `addNote` needs no approval, and with `internal: false` it reaches the requester.
- Don't put personal data in titles. `Ticket` keeps the title and approver, and audit records are permanent.

## See also

- README document `com/vantiq/accel/itsm/TicketActions/README.md`, and `NOTES.md` (build log, findings TA1 to TA10, security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/projects/context/assembly-interface.md`, `vantiq://via/catalogs/instructions/subscribe.txt`, `vantiq://via/services/context/event-types.txt`, `vantiq://via/services/manifest.txt`.
