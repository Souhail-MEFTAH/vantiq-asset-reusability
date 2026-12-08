# Governed ITSM ticket actions (com.vantiq.accel.itsm.TicketActions): session notes

The newest entry comes first.

# 0.1.2 notes (2026-12-08 UTC)

A bug-fix release, approved by the user on 2026-12-08 ("Yes, release 0.1.2"). It fixes the scheduled sync in a namespace that has just installed the asset (FINDINGS D10; the entry below this one has the defect). Built and released on release 1.45.0, build `82eef0d`, on both servers.

## What changed

- **The scheduled sync reads no service state.** `Tickets.scheduledSync` now asks the new private procedure `Tickets.takeSyncTurn` whether a sync is due, and calls `syncNow` when it gets the turn. It stays `GLOBAL`, because a scheduled procedure must be stateful.
- **The last run is one row of a new type, `com.vantiq.accel.itsm.SyncRun`** (`name` "scheduled", `lastRunAt`). The rule is the one 0.1.1 had: a turn is due when no run is recorded, or `syncIntervalSeconds` less five seconds have passed since the last one. So the first sync still comes on the first tick after an install.
- **Only one caller takes a turn.** The first run inserts the row against the unique index on `name`; later runs update it with its `ars_version`. On dev the same tick fires from two server nodes in one namespace (FINDINGS D12), and the in-memory state used to keep the second from syncing again. A failed insert or update is a lost turn only when the row shows that another caller got there first; anything else is rethrown.
- **`healthCheck` reports the scheduled sync:** `scheduledSync: {lastRunAt, overdue}`. It warns when no run is on record, and when two intervals and two minutes have passed without one. Both are warnings, not issues, because `healthy` says whether `raise` can work. In 0.1.1 the sync could fail every minute while `healthCheck` stayed clean.
- **`TicketsState` and the service's `globalType` stay,** with nothing reading the state. A scheduled procedure has to belong to a stateful service, and removing a type from an installed assembly isn't worth the risk for a description. The type's description says so.
- **Counts:** 6 types, 52 procedures (15 public, 37 private).
- **Documents:** the README (hidden implementation, types written, retention, the status-sync section, Verify, the suite's contents, the changelog) and AGENTS.md (the `healthCheck` shape, `SyncRun`, and a pitfall: keep nothing a scheduled procedure needs in service state).

**Why a row and not the clock.** The plan in the status page was to work out from the clock whether a sync is due and store nothing. Two things on dev changed that. The tick can fire twice in a minute, from two nodes, and a clock test would send both to the target. And a clock test moves the first sync after an install to the next multiple of the interval, up to a day away for the longest setting. The row keeps 0.1.1's behaviour and makes the turn exclusive.

## Tests

- **New test `scheduledSync`** (22 in the suite now). It opens a ticket, resolves it in the target without telling the asset, sets `SyncRun.lastRunAt` a day back, and waits for the `TicketChanged` that only the scheduled run can publish. Its timeout is 120 seconds, because the tick can be a minute away. In every run below it ended within a second of the top of the minute. On 0.1.1 in a new install this is the test that would have failed.
- **`health`** now also expects a scheduled run on record and not overdue, and reports 0.1.2.
- `run_release.py`: the new test, its output and a per-test timeout.

| When (UTC) | Namespace | Configuration | Native tests | Throw checks |
|---|---|---|---|---|
| 2026-12-08 19:53 | Test | mock | 22/22 | 9/9 |
| 2026-12-08 19:55 | Test | ServiceNow, testMode | 22/22 | 9/9 |
| 2026-12-08 19:57 | Test | Jira, testMode | 22/22 | 9/9 |
| 2026-12-08 19:59 | Test | custom (`MockItsm`, stub approvals) | 22/22 | 9/9 |
| 2026-12-08 20:06 | dev `VantiqAccelerators_Verify`, installed 0.1.2 | mock | 22/22 | 9/9 |
| 2026-12-08 20:20 | Test2, installed 0.1.2 | mock | 22/22 | 9/9 |

Each cleanup removed the run's tagged approvals and tickets and nothing else (Test: 115 → 85 approvals, tagged 30 → 0; Verify: 30 → 0, all tagged; Test2: 212 → 182, tagged 30 → 0). The configuration is back to `{}` in Test and Test2.

**Not tested directly:** the two lost-turn branches of `takeSyncTurn`. They run only when two callers reach the same turn within milliseconds. Verify, where two nodes fired the tick under 0.1.1, has logged no error from the sync since the install, and its marker moves once per interval.

## Security review, what 0.1.2 adds

The 0.1.0 review below still describes the asset, and is still unsigned. The delta:
- one type, `SyncRun`, read-only for `user` like `Ticket`, holding a name and a time and no personal data;
- one private procedure, which reads and writes that type only;
- no new public procedure, setting, source, outbound request or audit record.

## Release

- **Test (author):** the type, the four procedures, the service definition (its interface text for `healthCheck`), both documents and the project were uploaded one by one. The first scheduled run was on record at 19:53:00Z, seven seconds after the first `healthCheck`.
- **Published** to `AssetReusability_Catalog` at 20:01:37Z (catalog version 4), with a change log.
- **dev author:** loaded with `tools/deploy_project.py`, no compile errors, first scheduled run at 19:59:00Z. **Published** to `VantiqAccelerators_Catalog` at 20:01:48Z (catalog version 2).
- **dev `VantiqAccelerators_Demo`,** the reproduction left failing on purpose: plain install over 0.1.1 with its configuration `{}`, under the dev lock, 20:02:04Z to 20:02:16Z. The last error from the sync is at 20:02:00Z. The first scheduled run is at 20:03:01Z and the next at 20:08:00Z. The other four configurations in the namespace are unchanged.
- **dev `VantiqAccelerators_Verify`:** installed with `{}`, which takes the `{syncIntervalSeconds: 0}` workaround off. First scheduled run at 20:05:01Z, no error since 18:04Z (the last one under 0.1.1 before the workaround). Then the suite above, and the configuration back to `{}`.
- **Test2:** plain install over 0.1.1, keeping `{}`, 20:19:26Z to 20:19:35Z, under the Test2 lock taken at 19:39Z for the day's release windows. Every other asset's configuration is unchanged. First scheduled run at 20:20:00Z, no error from the sync since. `healthCheck` is healthy at 0.1.2 here, and Alert-to-Action's and the hub's are healthy too. Then the suite above, and the configuration back to `{}`.
- `check_assets.py --catalog` passes for this asset with the owner warning only, and `check_agents_md.py` passes.

# 0.1.1 on the released build (2026-12-08 UTC)

No code changed. These are the first runs of 0.1.1 on release 1.45.0, build `82eef0d`: on dev.vantiq.com, where the asset was installed from `VantiqAccelerators_Catalog` into namespaces that had never held it, and in Test2, which moved to the same build some time after 29 November.

## Defect: the scheduled sync fails in a new install (FINDINGS D10)

- **What happens.** In `VantiqAccelerators_Verify` and `VantiqAccelerators_Demo`, `Tickets.scheduledSync` fails on every one-minute tick on record: `Cannot get property 'lastSyncAt' on null object`. The service's global state is null there. The records (`ArsRuleSnapshot`, name `com.vantiq.accel.itsm.Tickets.scheduledSync`) start at 03:44Z in Verify and 03:45Z in Demo, seven and four minutes after the installs (03:37Z and 03:41Z); whether earlier ticks ran isn't known. Verify logs two a minute from 03:45Z, from two server nodes, and Demo one (FINDINGS D12).
- **Where it doesn't happen.** The dev author namespace and the fork in `VantiqAccelerators_PartnerTest`, both loaded from source, and Test and Test2. The service definition is the same in all of them: `globalType` `com.vantiq.accel.itsm.TicketsState`, one `Value` property, which the service-state documentation says is initialized for us.
- **What didn't fix it.** Installing again, and setting the service's `active` to false and back to true.
- **What it costs.** Nothing reads ticket changes back on a schedule, so a caller that waits for `TicketChanged` (Alert-to-Action) never hears that a ticket closed. Raising, reading and `syncNow` work. `healthCheck` stays healthy because it doesn't touch the state.
- **Workaround, checked in Verify.** Install with `{syncIntervalSeconds: 0}`: `scheduledSync` returns before it reads the state, and the errors stop. `Tickets.syncNow()` by hand still syncs.
- **Fix planned when this was written:** decide from the clock whether a sync is due and keep nothing in service state. 0.1.2, released later the same day, keeps the last run in a type instead; its notes above say why.
- **Not tried:** a first install on test.vantiq.com, and why the state is null. Report D10 to product.

Until 0.1.2 was installed, Verify ran with `{syncIntervalSeconds: 0}` and Demo stayed on the default, still failing, so the fix could be checked against it.

## Test runs

| When (UTC) | Namespace | Configuration | Native tests | Throw checks | Note |
|---|---|---|---|---|---|
| 2026-12-08 | dev `VantiqAccelerators_Verify` | mock | 19/21 | 9/9 | `concurrentRaise` and `syncReadsChanges` failed on the scheduled sync's error (D10), raised during their run |
| 2026-12-08 19:34 | Test2 | `{}`, started by `tools/reverify.py --suites` | 20/21 | not run | A mistake, see below: `adapterMapping` needs `allowedFields`, which only `run_release.py` sets |
| 2026-12-08 19:39 | Test2 | mock | 19/21 | 9/9 | `concurrentRaise` and `stateChange` found tickets left by the 19:34 run; cleanup then removed them (approvals 208 → 151, tagged 57 → 0) |
| 2026-12-08 19:41 | Test2 | mock | 21/21 | 9/9 | Approvals 180 → 151 (tagged 29 → 0) |

**The 19:34 run was mine and was wrong.** I started the suite with `tools/reverify.py --suites`, which runs a suite as it stands. Its own documentation says this asset's suite needs the configuration and cleanup that `tests/run_release.py` does, and I ran it anyway. It left fixtures behind, which is why the next run failed two tests. The 19:41 run is the one that counts.

The two Test2 runs with `run_release.py` were under the Test2 lock. Afterwards the configuration was put back to `{}` by name and read back, `healthCheck` is healthy at 0.1.1 with the mock warning only, and the hub has no pending approval.

**Left in dev `VantiqAccelerators_Verify`:** the test service, the native tests and the suite, as in Test2.

# 0.1.1 notes (2026-11-15 UTC)

A documentation-only patch, approved by the user on 2026-11-15 ("Yes, ship them"). The server runs build `11bf5b9`, as FINDINGS records since 10 November; I didn't recheck it.

## What changed

- **`AGENTS.md` ships as a visible document,** `com/vantiq/accel/itsm/TicketActions/AGENTS.md`. Another session wrote it from `standards/templates/assistant-context.md`. Here it got the version (0.1.1) and a mention of itself among the visible resources. The project lists it in `resources` and `visibleResources`, with the description "Context for AI coding assistants: interface, configuration, pitfalls." The README points to it in its first section and in "What you get".
  - The template keeps the file at the asset folder's root, and `tools/upsert_document.py` uploads only files under `documents/`. So the root file is the one to edit, and `documents/com/vantiq/accel/itsm/TicketActions/AGENTS.md` is a byte-for-byte copy made for the upload. Keep the two identical.
- **Doc errors fixed,** from `docs/ASSISTANT-CONTEXT-REVIEW.md`:
  - Security review, least privilege: 36 procedures are `PRIVATE`, not 32. That makes 51 in all, 15 of them public; the build log's 47 was the count before the reviews added four.
  - Design, "Single use": an approval stays used when the ticket is found in the target (review finding 3). It is released only when a raise ends with no ticket.
  - Design, "Not expired": Hub approvals do have an expiry, `expiresAt`, and `verifyApproval` checks it, alongside `approvalMaxAgeSeconds`.
  - README, Mock: `setStatus` also takes `new`.
- **Version strings:** `Tickets.settings` (what `healthCheck` reports), the project's `accelVersion` and description, the README title, the changelog, and the test `ReleaseTests.health`. Nothing else in the code changed.

## Release

- **Uploads to Test:** the README and AGENTS.md (via `tools/upsert_document.py`), `Tickets.settings` and `ReleaseTests.health` (no `vailErrors`), then the project. `tools/sync_project.py` wasn't run. Before the uploads, Test still matched the 0.1.0 files: project `ars_version` 3, README 35,856 bytes, no ITSM procedure modified since 1 November.
- **Assistant-context check:** `extract_iface.py` and `verify_names.py` passed, with no errors, no unknown names, and every public procedure, setting and event mentioned. It found 14 signatures, 120 names, 140 source tokens, 3 shared, 13 field lists and 4 VIA URIs. `tools/check_agents_md.py` (standards v1.0.2) passes too, and confirms that the document copy matches the root copy. `asset.json` has `assistantContext: "AGENTS.md"`, and `check_assets.py --catalog` passes with only the owner warning.
- **Test:** `healthCheck` healthy, version 0.1.1.
- **Published** 0.1.1 to `AssetReusability_Catalog` at about 20:20 UTC, with a changeLog entry.
- **Installed in Test2** with a plain `Subscriber.installAssembly` (no configuration argument), under the Test2 lock from 20:21:19Z to 20:21:55Z.
  - Before: `healthCheck` reported 0.1.0, and the configuration was `{}` (`ars_version` 1; the record dates from the reinstall after the 2 November cascade, A17).
  - After: `healthCheck` healthy, version 0.1.1, no issues, and one warning (the mock target). The configuration read back by name is `{}`, still `ars_version` 1. The installed README is 36,352 bytes and AGENTS.md 16,687, both the same as local. Reliable outbound delivery's configuration is unchanged (`ars_version` 8).
  - `ReleaseTests.health`, updated in both namespaces, passes in both.
- **GenAI flows (B24):** I read the compiled `imports` of every flow visible in Test2 before and after the install. There were 58 flows, 15 of them in the namespace and 30 importing `vantiq.template_helpers`. The two reads are identical, modified times included.
- **Not rerun:** the release suite, since no behaviour changed and its last run (2026-11-01, 21/21 in four configurations) still covers the code.

# 0.1.0 notes (2026-10-30 UTC)

The first asset of the 2026-10-30 wave, ranked first because nearly every operational deal ends in opening a ticket. Built in `AssetReusability_Test` on 1.45.0-SNAPSHOT, commit 59dfc4d.

## Status

- **Published** from `AssetReusability_Test` to `AssetReusability_Catalog` on 2026-10-31 at about 05:40 UTC, with a change log. The catalog description ends "Version 0.1.0.". **Republished** at about 05:55 UTC with the README as reviewed (build log, step 9); no code changed.
- **Installed in `AssetReusability_Test2`** with `{}` (mock target, Reliable outbound delivery approvals), under the Test2 lock from 05:40:25Z to 05:50:07Z. **Reinstalled** from the republished copy on 2026-11-01, under the lock from 19:26:27Z to 19:36:02Z; the installed README is 35,856 bytes, the same as the local reviewed copy, and the release suite ran again in all four configurations.
  - `healthCheck`: `healthy: true`, version 0.1.0, no issues, one warning (the mock target), after both installs.
  - The three REMOTE sources are installed inactive. The scheduled sync (`scheduledProcedures.scheduledSync`, 60 s) and the global state type survived the install.
- **Release suite:**
  - Test2: 21/21 in each of four configurations, and 9/9 throw checks in each.
  - Test (author): 21/21 and 9/9 with the default configuration.
  - The Test configuration is back to `{}` in both namespaces.
- **Reliable outbound delivery's Test2 configuration wasn't touched:** `{emailActive: false, teamsActive: false, slackActive: false, smsActive: false}`, `ars_version` 21 before and after both windows; its `healthCheck` is healthy.
- **Build:** 1.45.0-SNAPSHOT, commit 59dfc4d.
- **Nothing was sent to an outside system, and no model was called.**
- **Not verified live:** a ServiceNow instance or a Jira site (see the README's Limits). A free ServiceNow Personal Developer Instance with a Secret the user creates would close that.
- `python -I tools/check_assets.py --catalog` passes for this asset; its only warning is the unnamed owner and backup.

## Native check

Restated in the README ("When to use native Vantiq instead"). Vantiq 1.45 reaches ITSM systems natively: REMOTE sources with `@secrets` and on-demand OAuth, the GenAI Tool component with MCP tools and an authorizer, the Camel connector (`camel-servicenow`), and ServiceNow's own Action Fabric MCP server. The 2026-10-24 audit (`research_notes/OOTB audit/operations_industrial.md`, section 2, "The delta") lists what is missing, and the asset adds only that: the approval-bound single-use write, idempotency under concurrency, ids and status flowing back, a swappable target, and a test mode. Maximo and SAP stay in the CMMS work orders recipe; the README shows how a custom adapter wraps it.

## Design

| Decision | Why |
|---|---|
| **One pipeline** (`Tickets.raiseCore`) shared by `raise` and `tryRaise`; one dispatch point (`callAdapter`) for every target; one transport (`send`) for ServiceNow and Jira; one failure builder (`callFailure`). | No duplicated logic between targets. A ServiceNow or Jira adapter is a request mapping and a record reader; everything else is shared. |
| **Two kinds of adapter.** ServiceNow and Jira are private procedures of `Tickets`. Mock and custom are services called by name through `ResourceAPI.executeOp`. `MockItsm` implements the same four-procedure contract a customer adapter does. | Keeping the REST adapters private means there is no public procedure that writes to a real ITSM system without the approval gate. The mock goes through the same dynamic dispatch as a custom adapter, so every mock run also tests the custom-adapter path. |
| **Approval through a named procedure**, `approvalProcedure`, default `com.vantiq.accel.notify.Hub.getApproval`, called with `ResourceAPI.executeOp`. Not a `dependentAssemblies` entry. | The Hub ships six channel sources and approval rules; a namespace that wants ServiceNow tickets behind its own approval system shouldn't get them. The standards declare dependencies for shared LLMs (§5), which every caller needs; here only the default caller does. `healthCheck` reports a missing approval procedure, and the release suite runs both the Hub and a stub approval source. The verification (approved, age, key binding, single use) stays in this asset, so a custom lookup can't weaken it: it only returns the record. |
| **"Not expired"** means the approval's status isn't `expired`, its own `expiresAt` hasn't passed when the source returns one (the Hub sets it `approvalTimeoutSeconds` after the approval is asked, and keeps it once decided), *and* it was decided within `approvalMaxAgeSeconds` (one hour) and not in the future. | A custom source may return no `expiresAt`, and a long Hub timeout would still leave an old decision usable. Without the age limit, an approval from last month could open a ticket today. |
| **Single use** through `ApprovalUse` with a unique index on `approvalId`, recorded after the key is claimed, under the source's own id and a fingerprint of key and decision time. It stays used whenever a ticket is recorded, created or found in the target (review finding 3). It is released only when the raise ends with no ticket, and after a create with an unknown outcome it stays reserved for the same key. | The unique index is atomic, so two concurrent raises can't both use one approval. A ticket found in the target may be the one the approval authorized, so it keeps the approval. Releasing when no ticket came of it lets the caller retry the same call. |
| **Idempotency** through the `Ticket` row itself: `openKey` has a unique index and equals the key while the ticket is creating, open or resolved; closing sets it to `key/ticketRef`. | One atomic insert decides between concurrent raises, and getTicket can show `creating` during the race. A ticket holds its key until it closes, because ServiceNow keeps resolved incidents active and a recurrence during the resolution window belongs to the same incident. |
| **Repeats need no approval.** A raise whose key is held returns the ticket with `created: false` before the approval is checked. | Nothing is written, so there is nothing to approve. A re-delivered alert with an already-used approval then returns the ticket instead of failing. |
| **Lookup before create** in the target (ServiceNow `correlation_id`, Jira label, adapter `findByKey`), after the claim. | Covers a raise that died after the remote create, a ticket opened by hand with the key, and a namespace whose local rows were lost. |
| **Stale claims** (`creating` for longer than `claimTimeoutSeconds`, 300) are taken over by the next raise with an optimistic-concurrency update, and recovered by the sync. | A raise can stop between steps (a restart, a timeout). Without this its key would stay held forever. |
| **Errors as values inside the pipeline**; `raise` throws them at the end, `tryRaise` returns them. The emulator and the mock answer failures as values too. | A native test fails whenever a public procedure throws during it, caught or not (TA1). Callers in VEHs and GenAI tools also need a non-throwing form: an exception stops a VEH path and aborts a GenAI flow (C3). |
| **Error codes** `com.vantiq.accel.itsm.<name>`, in the house form; `targetError` messages start with `[retryable]` or `[not retryable]`, and the exception `params` stay empty. | MessageFormat would mangle quotes and braces in a target's own error text if params were passed. |
| **testMode** routes ServiceNow and Jira request documents to `MockItsm.emulate`, which answers in each vendor's response and error shapes and logs the request. | Standards §9.7: native Mock Mode is refused on installed sources (B21). The emulator also checks the request shapes, which is the only verification possible without a live instance. |
| **Scheduled sync** as a GLOBAL scheduled procedure ticking every minute, with the interval read from the `syncIntervalSeconds` setting and the last run in global state. | A plain setting can be clamped and set to 0 to turn the sync off; the service's own schedule is fixed. |
| **Strict request validation**: unknown properties are refused, extra fields must be allow-listed and can't replace a field the adapter sets (the key field among them). | A misspelt field must not drop data from a governed write silently, and an allow-listed `correlation_id` or `labels` would break idempotency. |
| **Interface additions** beyond the fixed contract: `tryRaise`. | Additive (standards §8). Recorded in the shared notes folder for the Alert-to-Action session. |

## Platform findings (TA1 onwards)

| # | Finding |
|---|---|
| TA1 | **A native test fails whenever a public procedure throws during it, even when the test's own procedure catches the error.** The report lists `{resource: "Error", resourceId: "<procedure>", reason}`. An output marked `isError: true` is allowed only in service-level tests ("Only Service tests may define procedures as test outputs", `io.vantiq.nonservice.procedure.output`), and there it records the expected error but still as a failure, with or without an `eventObj`. So expected-error paths can't pass natively. Assets need a non-throwing variant of any procedure whose refusals are tested, as `tryRaise` is here. Extends C24 and E18. |
| TA2 | An exception from `SELECT ... FROM SOURCE` caught inside a procedure leaves **no** error record; only a rule or public procedure that terminates by exception does. A REMOTE HTTP failure has code `io.vantiq.sourcemgr.remote.query.client.failure` and params `[source, status message, response body as text, status as Integer]`. |
| TA3 | `asFullExchange: true` returns `{request: {version, method, uri, headers}, response: {version, status, statusMessage, headers, cookies, body}}`, with `body` as raw text, and doesn't throw on 4xx. `request.headers` carries the request's headers, so never log the exchange. (Not used in the asset; checked to choose the transport.) |
| TA4 | **A `SELECT` assigned to a variable still binds its default variable**, named after the last part of the type: `var stored = SELECT ONE name FROM system.secrets WHERE ...` also set `secrets` to null, overwriting a local list called `secrets`, and the next `secrets.push` failed with "Cannot invoke method add() on null object". Don't name a local after a type you select from in the same procedure. |
| TA5 | A **public** procedure call inside a private procedure's arguments, `ReleaseTests.expect(failures, com.vantiq.accel.itsm.Tickets.getTicket(key) == null, msg)`, throws `ClassCastException` at run time; assigning the result first works. A variant of B7, which was recorded for two private calls. |
| TA6 | `create` and `before` are refused as variable names ("illegal variable name"). `after` was renamed too, untested. |
| TA7 | A service saved **without** an `interface` gets an interface entry for each public procedure as the procedure is saved, with its descriptions and defaults. The standards' warning (a public procedure missing from an explicit interface fails when called) applies to services saved with an interface. |
| TA8 | A schema global-state property of type `Value` is a `Concurrent.Value`: `getValue()` and `setValue()`. `get()` and `set()` save cleanly and fail at the first tick of the scheduled procedure. A scheduled procedure that fails does so every tick, which also fails any native test running then (E18). |
| TA9 | Upserting `system.assemblyconfigs` needs the `assembly` property as well as `name`; without it the save fails with "Resource reference [resource:projects] is missing mandatory property 'resourceId'". |
| TA10 | `ResourceAPI.executeOp({op: "execute", resourceName: "system.procedures", resourceId: "<service>.<procedure>", object: {<named args>}})` calls an ordinary public service procedure by a computed name with named arguments and returns its value directly (C17 recorded it for GenAI procedures). |

## Build log

All times UTC, 2026-10-30.

1. **Read first:** standards v1.0, FINDINGS (B1 to B23), the CMMS work orders recipe, the audit's section 2, and the Hub's approval code (`getApproval`, `finishApproval`, the `Approval` type).
2. **Probes in Test** (scratch package `com.vantiq.accel.itsm.scratch`, deleted afterwards):
   - native tests and expected errors (TA1);
   - REMOTE error and exchange shapes against the Vantiq server itself, with no credentials (TA2, TA3).

   These decided two things: errors travel as values inside the pipeline, and the emulator answers rather than throws.
3. **Built in Test:** 5 types, 3 REMOTE sources (inactive), 3 services and 47 procedures (15 public, 32 private; the reviews later added 4 private ones, for 51 in all), then the project and the README. Every procedure saved with no `vailErrors`, each service got its interface (TA7), and the generator produced the overlays for every target.
4. **Ran with sample values** on the mock, then on ServiceNow and Jira in testMode:
   - `ticketKey`;
   - `raise` and its repeat;
   - `addNote`, `setStatus`, `syncNow` and `healthCheck`;
   - the request log of the emulator: the lookup, create and notes for each vendor.

   Fixed along the way:
   - a `SELECT` binding clobbered a local (TA4);
   - the global `Value` API (TA8).
5. **Release suite:** the test-only service `ReleaseTests` (25 procedures) and 17 native tests in `tests/`, run by `tests/run_release.py`. The first run passed 10 of 17. The failures were:
   - a B7 variant in the test code (TA5);
   - the scheduled sync failing every minute, which E18 charged to whichever test was running (TA8);
   - a real defect: a stale claim was returned as the existing ticket instead of being taken over, because the early "already open" check ran before the takeover logic. Fixed in `raiseCore`, with one `claimTimeoutSeconds` in `settings` instead of four copies of five minutes.

   After that, 17 of 17 for each of the four configurations.
6. **Throwing paths,** which a native test can't pass (TA1), were checked by direct calls in Test:
   - `raise` with a bad severity, and with no approval;
   - `listTickets("bogus")`;
   - `ticketKey` with a blank asset;
   - `addNote` with a blank text and an unknown key;
   - `raise` against `[mock:itsm-fail-transient]` with quotes and braces in the title (`[retryable] ...`, quotes intact);
   - an unknown Hub approval id.

   Each gave the documented code and message.
7. **End to end through the real Hub** in Test, while Alert-to-Action had the Hub in testMode there:
   1. `Hub.requestApproval` (email, `context.ticketKey: RT-E2E-HUB`) came back pending, and `tryRaise` gave `approvalInvalid` ("its status is pending").
   2. A simulated reply with `Test.sendMockSourceEvent` on `EmailChannel` ("Approve", `[APR-Z2YV9Q]`) made the approval approved.
   3. `raise` opened `MOCK-45CA90A2` with `created: true` and `approvedBy` set to the approver's address.

   - The approval and the ticket were removed afterwards.
   - No email was sent. The Hub's `DeliveryLog` row `403e1fd0-d488-11f1-8a91-be481b49a79d` shows `mocked: true`, `status: sent` after one mocked attempt, and the recipient `itsm-e2e-approver@example.invalid`.
   - The Hub's configuration was left as Alert-to-Action had set it (`{testMode: true}`). This run started before the coordinator's rule to confirm the Hub's state with that session first, and I told the coordinator.
8. **Reviews, fixes and release** (2026-10-31): see "Independent code review", "Tests" and "Test runs" below.
9. **README republish** (2026-10-31, about 05:55): after the first publish, `tools/sync_project.py` wrote the server's copy of every project member to disk, and the server still held the README from before both reviews, so the local README lost its review edits and the published 0.1.0 carried the old text. The edits were re-applied, the README uploaded to Test with `tools/upsert_document.py`, 0.1.0 republished, and Test2 reinstalled on 2026-11-01, once Alert-to-Action had released the lock it held from 2026-10-31 05:50Z. Lesson for the next asset: upload documents before running the sync, because it overwrites local files with the server's.

## Security review

- Asset: com.vantiq.accel.itsm.TicketActions 0.1.0
- Build checked: 1.45.0-SNAPSHOT, commit 59dfc4d, 2026-10-30
- Prepared by: the ITSM ticket actions session, the builder
- Status: Ready for sign-off
- Reviewer: ____________ (not the builder)
- Decision: pass / pass with findings / fail
- Date: ____________

| # | Item | Answer | Evidence |
|---|---|---|---|
| 1 | Credentials only in Secrets, referenced by name; no literal key in any resource, document, test or log; literal credential headers refused where the asset takes headers; export form writes `"secret": null` | Yes | <ul><li>The generator writes `/system.secrets/<name>` (ServiceNow password, Jira token) and `@secrets(<name>)` (ServiceNow OAuth client secret) from Secret-typed properties (`TicketsAssembly_generateResourceConfigs.vail`).</li><li>A grep of the folder for key, token and password literals found none outside the README's placeholders.</li><li>Callers can't pass headers: request documents are built inside `Tickets`, and `fields` go only into the body, behind `allowedFields`.</li><li>No Secret is in the assembly.</li><li>`healthCheck` reports Secret names and whether they exist, never values.</li></ul> |
| 2 | Least privilege | Yes, with finding 1 | <ul><li>Public procedures: the 8 of `Tickets` (`ticketKey`, `raise`, `tryRaise`, `addNote`, `getTicket`, `listTickets`, `syncNow`, `healthCheck`), the 6 of `MockItsm`, and `TicketsAssembly.generateResourceConfigs`. The other 36 are `PRIVATE`.</li><li>The ServiceNow and Jira adapters are private, so no public procedure opens a ticket in a real ITSM system except through the approval gate. `addNote` writes notes to an approved ticket without an approval of its own (finding 6).</li><li>No `profiles`, no `asOrgAdmin`.</li><li>Every standard type is `ars_readOnly` for `user`.</li></ul> |
| 3 | Data handling: personal data minimized; audits and logs hold decisions, counts and names, never raw text or argument values; retention stated | Yes, with findings 2 and 3 | <ul><li>`Ticket` keeps the title, but not the description, fields or notes.</li><li>The audit records from the release suite hold ids, decisions, error codes and field names. `auditTagged` checks that a sentinel word in the title never reaches the audit.</li><li>Retention is in the README: 365, 30, 30 and 1 days; audits permanent.</li></ul> |
| 4 | Model inputs | n/a | No model is called. The asset is itself the state-changing action behind an approval: an agent that calls `raise` can't write without a verified approval bound to the key. |
| 5 | Outbound: nothing sent until the consumer activates a channel; install-time dry run; no endpoint the consumer didn't configure | Yes | <ul><li>All three sources ship inactive. The generator activates one only when `target` selects it and `testMode` is off.</li><li>`testMode` is the dry run: the emulator answers and nothing is sent (the ServiceNow and Jira suite runs).</li><li>Hosts come only from `serviceNowInstanceUrl` and `jiraSiteUrl`.</li></ul> |
| 6 | Dependencies | Yes | <ul><li>No `dependentAssemblies`.</li><li>The Hub is called by name, only when it is the configured approval procedure.</li><li>No outside scripts.</li></ul> |
| 7 | Privilege sheet | Yes | README, "Privileges and data". |
| 8 | OWASP mapping | Yes | The table below. |

### OWASP mapping

| Risk | Control in this asset |
|---|---|
| LLM01 Prompt injection | n/a: no model. Text from callers never becomes instructions; it is data in a ticket. |
| LLM02 Sensitive information disclosure | <ul><li>Audit records hold ids and codes only.</li><li>`Ticket` doesn't keep descriptions or notes.</li><li>Secrets are referenced by name.</li></ul>The title and approver identity are stored (findings 2 and 3). |
| LLM05 Improper output handling | <ul><li>Target responses are read into fixed fields (`ticketId`, `number`, `url`, `status`, `targetStatus`), validated in `callAdapter`. Nothing from a response is executed.</li><li>Error text from a target is cut to 300 characters and returned to the caller.</li></ul> |
| LLM06 Excessive agency | <ul><li>The approval gate: approved, recent, bound to the key, used once, checked on the server.</li><li>Idempotency stops a looping agent from opening tickets in bulk.</li><li>`tryRaise` gives an agent tool a refusal it can read instead of an aborted flow.</li></ul> |
| LLM07 System prompt leakage | n/a: no prompts. |
| LLM10 Unbounded consumption | <ul><li>One ticket per key.</li><li>The sync reads at most 100 tickets per run, and recovers at most 20 stale claims.</li><li>Request sizes are capped: title 160 characters, description 4000, context 2000, notes 4000.</li></ul> |

### Findings

| # | Severity | Finding | Proposed fix |
|---|---|---|---|
| 1 | Medium | **A custom adapter's procedures are public, so they can be called without the approval gate.** The asset calls an adapter by name, which needs public procedures; anyone who can run procedures in the namespace can call the customer's `create` directly. The same holds for `MockItsm`, which only writes the local mock. | The README tells adapter authors to keep the service out of MCP servers and agent tools, and to treat it like the REMOTE source it wraps: reachable by namespace developers anyway. A later version could pass a single-use grant to the adapter. |
| 2 | Low | **`Ticket` keeps the request title and `approvedBy`.** A title written from alert data can hold personal data, and `approvedBy` is an email address or chat id. | Documented in the privilege sheet. Callers should keep personal data out of titles. |
| 3 | Low | **Audit records name the approver** (`detail.approvedBy`). Audits are permanent. | Kept on purpose: who approved a governed write is the record's point. Documented in the privilege sheet. |
| 4 | Low | **Whoever installs or reconfigures the asset chooses `approvalProcedure`**, and could point it at a procedure that approves everything, or set `requireApproval: false`. | Installing is a namespace developer's or admin's action. `healthCheck` warns when `requireApproval` is off, and the audit detail records `approvalRequired`. |
| 5 | Low | **`user`-profile callers can't raise, note or refresh** (N17). | Documented: call the asset from a procedure that runs with a developer profile. Not a weakness, but a deployment note. |
| 6 | Low | **`addNote` writes to the ITSM system without an approval.** With `internal: false` the note reaches the requester, and its audit record carries the context of the raise that opened the ticket, not the note's caller. | Documented in the privilege sheet. Notes only go on tickets that were approved, and `internal` defaults to true. A setting to switch off public notes could come in a later version. |
| 7 | Low | **A fixture left behind could authorize a ticket.** | Prevented by the release-suite safeguards agreed with the coordinator: fixture approvals are bound to `RT-` keys that `ticketKey` can never produce (asserted by `keyDeterminism`), and expire five minutes out. Cleanup deletes only rows tagged `context.itsmReleaseTest` and reports the counts. |

### Method

- Read every procedure, type, source and the project definition.
- Ran the release suite for each target (mock, ServiceNow and Jira in testMode, custom with a stub approval source): 68/68 before the review in Test, and 84/84 plus 36 throw checks after both reviews in Test2.
- Read the audit records the suite wrote.
- Nothing was sent to an outside system.
- Not checked:
  - a `user`-profile token;
  - a live ServiceNow or Jira instance;
  - what happens when a customer's custom adapter misbehaves beyond returning a malformed ticket (covered by `callAdapter`'s check).

## Independent code review

A fresh subagent that hadn't seen my reasoning reviewed the code, the standards and FINDINGS on 2026-10-30, reading files only. It found 2 high, 7 medium and 14 low findings. Every one was taken up: fixed, or documented where the change belongs to a later version. A second fresh subagent then checked only the two high fixes against the code (see below the table).

| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | High | **One approval could open several tickets.** The caller's string was the approval's identity, and `Hub.getApproval` also finds an approval by its code, in any case, with or without `APR-`. So each alias passed the "already used" check. | **Fixed.** `verifyApproval` uses the `approvalId` the approval source returns as the identity, for the "used" check, `ApprovalUse`, the ticket row and the audit, and refuses a result without one. `approvalReused` presents the code and `apr-` plus the lower-case code after the first ticket closed: both get `approvalInvalid`, already used. |
| 2 | High | **After a target change, old tickets kept their keys.** Real alerts got the old mock or emulated ticket, and nothing reached the new target. Emulated tickets would also have been read from the live instance. | **Fixed.** `Ticket` has an `emulated` flag. A ticket belongs to the configuration only when its target and flag match (`belongs`), and only such tickets hold keys, sync and take notes. `raise` retires a foreign holder first (`retire`: key freed, status kept, `syncError` set). The sync reads only tickets that belong, and `healthCheck` counts the others as detached. `foreignTicket` covers another target, and the same target in the other mode. |
| 3 | Medium | An approval stayed usable after its ticket was created but the create response was lost: the retry found the ticket and freed the approval again. | **Fixed.** The approval stays used whenever a ticket is recorded, created or found; only a raise that ends with no ticket frees it. Tested by `foundInTarget`. |
| 4 | Medium | `release` freed every approval that ever held the claim, and a takeover overwrote the claim's approval. | **Fixed.** `release(row, approvalId, freeAll)` frees only the failed raise's own approval; the sync's recovery, which found nothing, frees all. A takeover keeps the claim's approval, and `raiseCore` writes its own approval only once it has created the ticket. `claimedKey` checks both. |
| 5 | Medium | A custom adapter slower than the fixed 300-second claim timeout could let a takeover create a second ticket. | **Fixed.** `claimTimeoutSeconds` is a setting (60 to 3600). `raiseCore` re-reads the claim's `ars_version` just before `create`, and gives up (retryable) if it moved. If the claim was taken over while the create ran, it returns `targetError` naming the untracked ticket, logs a warning and audits a `duplicate`, instead of passing silently. The duplicate path wasn't run: it needs an adapter slower than the timeout. |
| 6 | Medium | Every UPDATE error was treated as a lost race, which hid missing write rights and store errors. | **Fixed.** `lostRace` counts a failure as a race only for the conflict code with a moved or missing row, and rethrows anything else. `applyRemote` and `claim` also notice a row deleted meanwhile, because an UPDATE that matches nothing doesn't fail. The sync counts a recovery only when it took effect. A `user`-profile refresh now fails with the platform's access error rather than returning stale data (README). |
| 7 | Medium | The README promised that `resolved` always arrives before `closed`. | **Fixed** in the README: close on `resolved` or `closed`; Jira Done, a cancellation, or two changes between polls go straight to closed. |
| 8 | Medium | The concurrency tests didn't force the race. | **Fixed.** `concurrentRaise` starts ten raises (five approvals, each presented twice), and `concurrentOutcome` checks one ticket row, one target ticket and one approval use. `claimedKey` runs the claim takeover and its release deterministically. |
| 9 | Medium | Coverage gaps. | **Fixed:**<ul><li>`foreignTicket`, `foundInTarget` and `syncRecovers` (both recovery branches);</li><li>`throwChecks`, run by `run_release.py` after the suite: 9 exceptions with their codes and prefixes;</li><li>`stateChange` fails on a leftover instead of closing it;</li><li>the runner checks each report's status;</li><li>`adapterMapping` counts only its own requests.</li></ul>**Not covered:** an adapter that *throws* a `.retryable` code. Such an adapter leaves an error record, which fails any native test (TA1). The mock reports failures as values instead. |
| 10a | Low | `claim` could return a null row after a quick release, or rethrow a unique-index error. | **Fixed.** The insert is retried once, and a null row gives a retryable `targetError`. |
| 10b | Low | `addNote` writes to the real system without an approval, and its audit carries the raise's context. | **Documented** (README, security review finding 6). Notes go on an approved ticket, and `internal` defaults to true. |
| 10c | Low | A ServiceNow 404 closed the ticket, but ACLs also answer 404. | **Fixed.** A 404 is a sync failure (`syncError`) for ServiceNow and Jira. An adapter's explicit null still means gone. |
| 10d | Low | Raw values went into the permanent audit: an unbounded approval id and the free-text category. | **Fixed.** The approval id must match `^[A-Za-z0-9._:~-]{1,100}$` before it is used or recorded, and the category is no longer audited. |
| 10e | Low | Given keys weren't normalized. | **Fixed.** Given keys are upper-cased, and the approval's `ticketKey` is compared without case. |
| 10f | Low | A `decidedAt` in the future passed the age check. | **Fixed.** More than a minute ahead is refused. |
| 10g | Low | Jira's search lags behind its writes. | **Documented** in Limits. |
| 10h | Low | The sync had no circuit breaker. | **Fixed.** It stops after three retryable failures in a row (`halted` in the report). |
| 10i | Low | The events aren't reliable events. | **Documented:** reconcile from `listTickets` or `getTicket(key, true)`. Reliable events need acknowledging subscribers; left for a later version. |
| 10j | Low | The retryable flag is only a message prefix on the throwing path. | **Kept.** With `params`, MessageFormat would mangle quotes and braces in a target's own text. `tryRaise` returns `retryable` as a Boolean, and Alert-to-Action uses `tryRaise`. |
| 10k | Low | The generator would act on any assembly name. | **Fixed:** it refuses any name but its own. |
| 10l | Low | The stale-claim test was written out four times. | **Fixed:** `settings` computes `staleBefore` once. |
| 10m | Low | `asset.json` had no owner or backup, and claimed a verification it didn't list. | Owner and backup are the council's (a warning in `check_assets.py`, as for every asset). The verifications are recorded at release. |
| 10n | Low | The approval binds the key, not the content. | **Documented** in Limits; a content hash could come in a later version. |

**Second review: the two high fixes only** (2026-10-31, a fresh subagent, files only). Its verdict: finding 1 closed for the Hub but partly open for custom approval sources; finding 2 closed for the five cases asked about but partly open elsewhere; and four defects the fixes had introduced. All resolved:

| # | What it found | Resolution |
|---|---|---|
| R1 | A custom approval source that echoes its input, or returns a new id on each call, still let one approval be reused. | Each use is also recorded under a fingerprint, `fp~<key>~<decidedAt>`, in the same `ApprovalUse` index (`useApproval`). The stub source now has an alias form (returns the canonical id) and an echo form (returns the input). `approvalReused` presents the alias or code *first*, checks the recorded ids, then refuses the id, the other spellings and the echo. |
| R2 | (Older) A create whose response was lost freed its approval, so a later ticket under another approval left it reusable. | A retryable create failure (5xx, timeout) keeps the approval's records as `outcome: unknown`, reserved for a retry of the same key (`verifyApproval` reserved, `useApproval` drops the reservation). `targetErrors` checks both the reserve and the free. |
| R3 | The target identity ignored the instance, site, adapter service, table and project. | `targetRef` (`settings`) holds all of them and is stored on each ticket, and `belongs`, the sync and `healthCheck` compare it. `foreignTicket` has a same-target, other-instance case. |
| R4 | A third writer between the read and the retire could leave the key with a foreign ticket. | `retire` tries again on the fresh row and reports whether the key is free. `raiseCore` returns a retryable error rather than a foreign ticket, also when the claim loses to one. |
| R5 | Retired tickets came back into the sync, and a retired creating claim could be recovered. | `retire` sets `retiredAt`, which `belongs`, both sync queries and `healthCheck` exclude, and deletes a creating claim instead, keeping its approval used. `foreignTicket` checks that a retired ticket isn't synced again, and that a foreign claim is deleted. |
| R6 | A misspelt target retired valid tickets before failing. | `raiseCore` refuses an unresolved target (`settings.resolved`) before reading the key. |
| R7 | `tryRaise` could throw on a numeric `decidedAt` or `expiresAt` from a custom source, and an `ApprovalUse` store failure was reported as "used a moment ago". | Values that are neither text nor DateTime are refused as unreadable. `useApproval` re-reads after a failed insert and rethrows anything but the unique index. Short-circuiting `&&` is relied on, as before; the suite exercises it with null on every new key. |


## Tests

**Native release suite** (`com.vantiq.accel.itsm.tests.ReleaseSuite`), run with `tests/run_release.py` once per configuration:
- mock;
- ServiceNow in testMode;
- Jira in testMode;
- custom (`customAdapterService` MockItsm, `approvalProcedure` the stub `ReleaseTests.lookupApproval`).

Results are in "Test runs" below.

**Before the review: 17 tests**, 68 of 68 over the four configurations in Test (2026-10-30). The first run passed 10 of 17, for the reasons in the build log.

**After the review: 21 tests plus 9 throw checks.** Each test is a unit test of one `ReleaseTests` procedure that returns `{passed, failures}`:

| Test | Checks |
|---|---|
| `keyDeterminism` | The fixed key for a known alert; case and spacing; a different asset; a missing versus blank source; a separator moved between parts; 20 derived keys that can never carry the fixtures' `RT-` prefix; `raise` deriving the same key |
| `approvalMissing` | No approval and a blank one give `approvalRequired`; nothing is written |
| `approvalNotApproved` | Rejected and pending approvals give `approvalInvalid`. An unknown id does too, in the stub run (the Hub throws for it, TA1; `throwChecks` covers the Hub) |
| `approvalExpired` | Hub status `expired`; approved but past its `expiresAt`; decided before `approvalMaxAgeSeconds`. Each gives `approvalInvalid`, and a fresh approval then works |
| `approvalWrongKey` | An approval bound to another key, or to none, gives `approvalInvalid` |
| `approvalReused` | Close the ticket, then reuse the approval: "already used". In the Hub runs, also its code and `apr-` plus the lower-case code (review finding 1). A new approval then opens a new ticket |
| `idempotentRepeat` | The same request, no approval, and a reworded request with the same key all return the same ticket with `created: false`. One row, one target ticket |
| `concurrentRaise` | Ten raises started at once with `EXECUTE ASYNC`, using five approvals, each presented twice. Outputs: a `RaiseResult` with `created: true` and one with `created: false` |
| `concurrentOutcome` | After it: one ticket row, one target ticket and one approval use for the key |
| `claimedKey` | A held key returns the claim with `created: false` and the approval unused; a stale claim is taken over on the same row, with the creating raise's approval; a failed takeover frees its own approval and keeps the stopped raise's (finding 4) |
| `foreignTicket` | A ticket of another target, and one of the same target in the other mode, let go of the key: the raise opens a ticket on the configured target (finding 2) |
| `foundInTarget` | A ticket already in the target is recorded with `created: false`, and the approval counts as used (finding 3) |
| `stateChange` | The ticket goes from new to in progress (no event), to resolved, to closed. Outputs: `TicketRaised`, `TicketChanged` resolved with the caller's context, and `TicketChanged` closed. A leftover ticket fails the test |
| `syncReadsChanges` | A silent change is seen by `syncNow`, and by `getTicket(key, true)` |
| `syncRecovers` | Stale claims: one whose ticket the target has is recorded with its approval kept; one the target doesn't know is released with its approval freed |
| `adapterMapping` | Per target, counting only the test's own requests. ServiceNow: the lookup query, every create field (urgency 1 and impact 2 for severity 2), `work_notes` and `comments`, number and URL. Jira: the JQL, project, issue type, summary, label, priority High, ADF description, components, the `sd.public.comment` internal flag, number and URL. Mock and custom: the adapter ticket and the notes |
| `targetErrors` | `[mock:itsm-fail-transient]` gives `targetError` retryable (HTTP 503 from the emulator); `[mock:itsm-fail-permanent]` gives not retryable (400); no claim is left, and the same approval then works |
| `invalidRequests` | 9 malformed requests, plus the reserved field for ServiceNow (`correlation_id`) or Jira (`labels`) |
| `auditTagged` | One `itsm.raise` record per tagged raise, with the decision, ids and approval and not the title; a refused raise is audited as `denied` with `approvalRequired` |
| `notesAndQueries` | `addNote`, `getTicket`, `listTickets` filter and limit, and an unknown key gives null |
| `health` | `healthCheck` is healthy for the configuration, and reports it |

**Throw checks** (`ReleaseTests.throwChecks`) run after the suite, outside native tests, because a native test fails whenever a public procedure throws (TA1). They check nine thrown errors:
- `raise`: `invalidRequest`, `approvalRequired`, `approvalInvalid` (unknown approval), `targetError` with the `[retryable] ` prefix, and with the `[not retryable] ` prefix;
- `invalidRequest` from `addNote`, `getTicket`, `listTickets` and `ticketKey`.

**Fixture safeguards, agreed with the coordinator:**
1. Fixture approvals are bound to `RT-` keys, which `ticketKey` can never produce.
2. They expire five minutes out (or already have, for the expiry test).
3. Cleanup deletes only Hub rows tagged `context.itsmReleaseTest`, first, and reports the tagged and total counts before and after.
4. The Hub's configuration isn't changed in Test or Test2.

**Cleanup** (`ReleaseTests.cleanup`) also removes the run's tickets and their mock tickets and approval uses. Audit records stay.

### Test runs

| When (UTC) | Namespace | Configuration | Native tests | Throw checks | Cleanup: Approval rows before → after (tagged) |
|---|---|---|---|---|---|
| 2026-10-30 17:20–17:32 | Test | mock, ServiceNow testMode, Jira testMode, custom (17-test suite, before the review) | 17/17 each, 68/68 | n/a | not counted then |
| 2026-10-31 05:30 | Test | mock | 20/21 (`concurrentOutcome` counted one approval's two records as two approvals; fixed in the test) | 9/9 | 64 → 35 (29 → 0) |
| 2026-10-31 05:36 | Test | `{}` (defaults) | 21/21 | 9/9 | 64 → 35 (29 → 0) |
| 2026-10-31 05:41 | Test2 | mock | 21/21 | 9/9 | 30 → 1 (29 → 0) |
| 2026-10-31 05:44 | Test2 | ServiceNow, testMode | 21/21 | 9/9 | 30 → 1 (29 → 0) |
| 2026-10-31 05:46 | Test2 | Jira, testMode | 21/21 | 9/9 | 30 → 1 (29 → 0) |
| 2026-10-31 05:48 | Test2 | custom (`MockItsm`, stub approvals) | 21/21 | 9/9 | 1 → 1 (0 → 0: the stub needs no Hub rows) |
| 2026-11-01 19:27 | Test2, republished install | mock | 21/21 | 9/9 | 30 → 1 (29 → 0) |
| 2026-11-01 19:30 | Test2, republished install | ServiceNow, testMode | 21/21 | 9/9 | 30 → 1 (29 → 0) |
| 2026-11-01 19:32 | Test2, republished install | Jira, testMode | 21/21 | 9/9 | 30 → 1 (29 → 0) |
| 2026-11-01 19:34 | Test2, republished install | custom (`MockItsm`, stub approvals) | 21/21 | 9/9 | 1 → 1 (0 → 0) |

The Approval counts show that cleanup deleted the tagged fixtures and nothing else: in Test the 35 rows left belong to other sessions, and in Test2 the one row left is an earlier session's.

The ServiceNow, Jira and custom configurations ran after the review in Test2 rather than in Test: the Alert-to-Action session was running its own native suite in Test against this asset, and switching the asset's Test configuration would have broken its runs. Test2 was held under the lock for the whole series.

No model calls; `evaluationExempt` is set in `asset.json`.

## What's left in the namespaces

**AssetReusability_Test (author):**
- **The project and its resources.** Configuration `{}`.
- **Test material.** The test-only service `com.vantiq.accel.itsm.tests.ReleaseTests` (34 procedures), the 21 native tests and the suite `com.vantiq.accel.itsm.tests.ReleaseSuite`, with their reports. Tests and suites survive reinstalls (E17).
- **Audit records,** which are permanent:
  - 2 per suite run, plus those of the 2026-10-30 probes;
  - the Alert-to-Action session's own records.
- **One closed ticket** of the Alert-to-Action session (`VQDXFGEDSFCCHE0CMOE4`), left as it was.
- **Emulator request log** (`MockRequest`), which expires after a day.

**AssetReusability_Test2 (consumer):**
- **The installed asset.** Configuration `{}`.
- **The same test material.**
- **16 audit records** from the eight suite runs.
- **72 error records** from the deliberate throw checks (9 per run).
- **No tickets, mock tickets or approval uses.** Cleanup removed them.
- **One approval row** in `com.vantiq.accel.notify.Approval` from before (an earlier session's); the 174 fixtures the runs inserted (29 in each of six Hub runs) were all deleted.

**Scratch probes of 2026-10-30** (`com.vantiq.accel.itsm.scratch`): deleted.
