# Alert-to-Action (`com.vantiq.accel.ops.AlertToAction`) 0.3.1, not yet released

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/ops/AlertToAction/README.md`, and `com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md` has the demo script and customization examples. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the released 0.3.0 files on 2026-11-24.

0.3.1 is in development in the author namespace: 0.3.0 is the release. Lines marked "(0.3.1, not released)" describe what changes in it.

## What it does

An equipment alert becomes an approved ITSM ticket. Native Dwell and Threshold detection on `Telemetry` readings, or an `Alert` from another system, opens one collaboration per asset. The agent `TriageAgent` proposes a diagnosis from the equipment manuals and the industry pack for the asset's class, the text that leaves is screened, a named approver decides on the operator screen, in Teams, Slack or email, with native Escalate on timeout, and the approved ticket is raised. When the ticket is resolved or closed, the incident closes. It composes four assets: AI Foundation, PII Redaction and Safety Screen, Reliable outbound delivery and ITSM ticket actions.

It doesn't:
- detect anything but high temperature, a fast temperature rise and high vibration. Detect other conditions yourself and publish an `Alert`.
- act on the model's output. The model only proposes; every ticket needs an approval that the loop always asks for and the ITSM asset verifies again.
- verify camera alerts with video. That's an extension point, and it needs the organization's `documentExpansion` quota.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.ops.AlertToAction` (errors are thrown as `com.vantiq.accel.ops.<code>`: `invalidRequest`, `notFound`, `notConfigured`, `conflict`, `demoModeOff`, `demoNotOffline`, `weakensStopRules`, `notAllowed`):
- `healthCheck(): Object`: `{healthy, issues, warnings, ...}`; healthy when `issues` is empty. Checks the dependencies, the approver and, in demo mode, that nothing can send for real. It also reports an issue when the last three triages within 24 hours all fell back on a model or connector error, read from stored incidents with no model call (`recentTriage`). It lists the packs (`packs`), warns about a pack that differs from its shipped version and about `StopCriteria` looser than their class's pack, and reports a `pack` or `language` setting that names no such pack. One five-token model call.
- `getIncident(incident: String): Object`: one incident in full. Takes an incident id (`INC-...`) or an asset id for its newest open incident.
- `listIncidents(status?: String, assetId?: String, limit?: Integer): Object[]`: short views, newest first. `status: "open"` means not closed.
- `closeIncident(incident: String, reason: String): Object`: withdraws an open incident: cancels its approval, removes its escalation timer, closes its collaboration. A raised ticket stays open in the ITSM system. Throws `conflict` while the incident is being opened or its ticket raised.
- `retryTicket(incident: String): Object`: raises the ticket again for an incident in `ticketFailed`, reusing its approval.
- `addManual(documentName: String, assetClass: String): Object`: adds a document to the manual index for one equipment class. Triage searches only the asset's class.
- `addStopCriteria(assetClass: String, limits?: Object, rises?: Object, observations?: Object[], source?: String): Object`: what the class's manual says means stop at once (stop limits, a temperature rise, observation patterns), so code decides those cases. Throws `invalidRequest` for a pattern that doesn't compile. New in 0.2.0.
- `demoStopCriteria(): Object`: the demo pump's stop criteria in the form `addStopCriteria` takes. No side effects.
- `compose(incident: Object, triage: Object, includeModelText: Boolean): String`: writes the summary before screening. No side effects.
- `screenState(): Object` and `listAssets(limit?: Integer): Object[]`: what the operator screen reads: the version, demo mode, the approval channel, the labels and the packs with a demo scenario; and the assets with their state. Only read, and take no identity.
- `listPacks(): Object[]` and `getPack(name: String): Object`: the industry and language packs this namespace can use, loaded or shipped. Only read.
- `loadPack(name: String): Object` and `savePack(pack: Object, allowWeaker?: Boolean): Object`: store a shipped pack, or one of your own, after validation, and apply an industry pack's stop criteria. A pack that loosens a shipped pack's stop rules is refused (`weakensStopRules`) unless `allowWeaker` is true. Every change writes an audit record. Only a namespace developer or admin can write packs (`notAllowed` otherwise).
- `startDemo(pack?: String): Object`, `demoDecide(incident: String, decision: String, comment?: String): Object`, `demoCloseTicket(incident: String): Object`: demo mode only; they throw `demoModeOff` otherwise and `demoNotOffline` when a dependency could send for real.

Service `com.vantiq.accel.ops.TriageAgent` (native agent, dispatch on `com.vantiq.accel.ai.Generative`):
- `triageAlert(alert: Object, contextId?: String, taskId?: String): Object`: the skill, callable directly or over A2A. Returns `{diagnosis, recommendedAction, severity, stopCriterionMet, stopCrossed, stopReasons, limitCheck, category, confidence, manualRefs, injectionSuspected, injectionNote, fallback, error, ...}`. It proposes only, and it falls back to "needs a manual diagnosis" when the model fails.
- `shippedPacks(): Object`: the shipped packs as `{name: pack}`, the copies loaded packs are compared with. Only reads.
- `checkFields`, `limitState`, `knownLabels`, `checkResult`, `stopCheck`, `noteFlags`, `sensorDoubt`, `finishTriage`: the deterministic triage rules, public only so they can be tested without a model. Don't build on them: their parameters can change in any release, as `checkResult`'s did in 0.2.0.

Events:
- `Telemetry` (inbound): `{assetId, temperature, vibration, pressure, flowRate, statusText, timestamp}`. Publish with `PUBLISH reading TO SERVICE EVENT "com.vantiq.accel.ops.AlertToAction/Telemetry"`. Assets without a `MonitoredAsset` row never trip a detector.
- `Alert` (inbound): `{assetId, condition, detectedBy, readings, limits, statusText, observedAt}`. `assetId` and `condition` are required; `readings` and `limits` hold at most 20 numbers under identifier keys. The asset model's limits override an alert's, and an alert's stop limit can only be lower than its class's. Invalid alerts are dropped with a warning in the log.
- `IncidentChanged` (outbound, not reliable): on every step, `{incidentId, assetId, status, step, severity, approval, ticket, error, ...}`. Subscribe to `/services/com.vantiq.accel.ops.AlertToAction/IncidentChanged`; after downtime, read state with `listIncidents`.
- `ApprovalOutcome` and `TicketUpdate` are private inbound events. Don't publish to them.

Types: `com.vantiq.accel.ops.MonitoredAsset` (you write one row per asset: limits, `dwellSeconds`, `assetClass`, optional `temperatureStop`, `vibrationStop`, `temperatureRiseStop`, `approver`, `technicians`, `assignmentGroup`), `com.vantiq.accel.ops.StopCriteria` (one row per class, written by `addStopCriteria`), `com.vantiq.accel.ops.Incident` (read only; expires after 90 days), `com.vantiq.accel.ops.Pack` (one row per loaded pack, written by `loadPack` and `savePack`; don't write it directly), and the event schemas `com.vantiq.accel.ops.Reading` and `com.vantiq.accel.ops.Alert`.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `demoMode` | Boolean | false | Offline demo with 120-second escalation, started from the operator screen |
| `demoApprovalChannel` | String | app | `app`: the presenter who pressed Start demo approves on the screen. `email`: the 0.2.0 demo with `example.com` approvers and `demoDecide` |
| `approvalChannel` | String | email | `app` (the operator screen; needs Reliable outbound delivery 0.3.0), `email`, `teams` or `slack` |
| `approver` | String | "" | For `app` a Vantiq username id, which people read on the screen; else an email address, or a Teams or Slack user id (never a display name). Required outside demo mode |
| `approvalTarget` | String | "" | Channel or conversation for `teams` and `slack` |
| `escalationApprover` | String | "" | Asked after `escalateAfterSeconds`; empty closes the incident as `expired`, except in an `app` demo, where the presenter is asked again (0.3.1, not released) |
| `escalateAfterSeconds` | Integer | 900 | 60 to 86400 |
| `technicianChannel` | String | email | `email`, `teams`, `slack`, `sms`, `chatbot` or `push` |
| `technicians` | String[] | [] | Told when a ticket is raised |
| `assignmentGroup` | String | "" | The ticket's assignment group |
| `auditRecords` | String | tagged | `tagged`, `all` or `off`; demo actions are always audited |
| `acceptUnknownAssets` | Boolean | false | Whether an `Alert` for an asset with no `MonitoredAsset` row opens an incident |
| `minSimilarity` | Real | 0.3 | Lowest similarity for a manual passage to reach the model, 0 to 0.95 |
| `pack` | String | pumps | The industry pack for an asset class no pack lists, and the default demo scenario |
| `language` | String | en | The language pack; only `en` ships |

`MonitoredAsset.approver`, `.technicians` and `.assignmentGroup` override the settings per asset.
Secrets the person creates before installing: None of its own.
Dependencies: `com.vantiq.accel.ai.Foundation`, `com.vantiq.accel.guardrails.Guardrails`, `com.vantiq.accel.notify.Hub` and `com.vantiq.accel.itsm.TicketActions`, declared in `dependentAssemblies`. Install and configure them first: channels and their Secrets belong to the hub, the ticket target and its Secret to ITSM ticket actions.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, `MonitoredAsset` rows, packs (`savePack`), `addStopCriteria` and `addManual`, or call the interface from a service of your own.
- To re-skin for another industry, start from `getPack("utility-distribution")` or `getPack("discrete-manufacturing")`, change the copy, give it a name and asset classes of its own, and store it with `savePack`. A class another pack already lists is refused. Triage uses the pack that lists the alert's `assetClass`. Keep `sensor` and `other` among the categories. Only `pumps` is evaluated; a pack of your own needs an evaluation set before customers rely on its severities.
- Pumps run on `triageFlow` and `TriageResult`, exactly as in 0.2.0's evaluation. Other packs set `resultSchema` to `PackTriageResult` and run on `triageFlowPack`. Don't change a pumps-schema pack's prompt parts without a new evaluation.
- Feed real readings to `Telemetry` from your own VEH (EventStream on your source, PublishToService). Publish already-detected alarms as `Alert`.
- For each equipment class, set stop criteria from its manual and test every pattern on real notes from the site. Without a row, stop-at-once decisions rest on the model.
- Going live means reinstalling without `demoMode` and with `approver`, the hub without `testMode` and with a channel active, and ITSM ticket actions with the real target. `healthCheck` lists what's missing.
- Don't copy `IncidentLoop` to add a detector: its tasks call private procedures such as `toAlert`, which a handler outside the service can't call. Detect in your own VEH and publish an `Alert`. If you build a whole loop of your own on the same patterns, keep what it relies on: Escalate's `escalationTime` reads `event.event.<field>` (A1); CachedEnrich goes after SplitByGroup (A2) with a whole-minute `refreshInterval` (A3); and the Escalate trigger must be deleted when a decision ends the wait, because closing the collaboration doesn't remove it (A14).

## Known pitfalls

- From early November until build `3aff8d0` (built 13 November), test.vantiq.com's GenAI Flow Service couldn't run flows compiled with the `vantiq.template_helpers` import, `triageFlow` among them (B24, A19). If a connector falls behind the flow compiler again, every triage falls back to "needs a manual diagnosis", severity 3, `fallback: true`, and `healthCheck` reports it once three incidents in a row have fallen back.
- A plain reinstall keeps `triageFlow`'s old compiled output schema when `TriageResult` changes (A15, I22). A version that changes the type renames the flow's task; after upgrading, check `triageFlow`'s `script` for the new fields. After upgrading from 0.1.0, call `addStopCriteria` for your classes.
- The compiled schema doesn't keep the type's property order, so field order can't make the model reason first (A16). Rules belong in code.
- One open incident per asset. A different condition on the same asset is recorded in `repeatAlerts`, not opened as a new incident. Limits are cached for a minute.
- With `app` approvals a repeated alarm isn't sent to the approver; the operator screen shows it, and `repeatAlerts.notification.approver` is `screen`. In 0.3.0 the send failed with a logged warning, because the hub has no app channel. (0.3.1, not released)
- `retryTicket` fails once the approval has expired (by default 20 minutes after a level 1 request, 15 after level 2) or is older than the ITSM asset's `approvalMaxAgeSeconds`. Then withdraw the incident and let the next alert ask again.
- A raise that another raise is still creating returns status `creating` with no number; this version doesn't read `TicketRaised`.
- ITSM ticket actions' `TicketChanged` isn't reliable. A missed one leaves the incident in `ticketRaised` until the asset's next alert, which reads the ticket's status, closes the incident and opens a new one; `healthCheck` counts the incidents still waiting.
- A resolved ticket keeps its key until it closes, so a condition that comes back in between gets a new incident whose raise returns the resolved ticket (`created: false`).
- Not verified in 0.3.0: the operator screen has been used only in desktop Chrome by a namespace developer (start page, incident page, Approve and closing the mock ticket, with the pumps and distribution packs), not in the Vantiq mobile app, at phone width, with Reject or with the machining pack; `user`-profile callers haven't been tested: the refusal of pack writes, reading the screen as an operator, and deciding only your own approval rest on reading the code; and the `utility-distribution` and `discrete-manufacturing` packs aren't evaluated. Don't describe these as tested.
- A reinstall replaces the shipped packs but not the copies `loadPack` stored. When `healthCheck` says a loaded pack you never edited differs from its shipped version, run `loadPack(name)` to take the new copy. The 2026-11-24 republish of 0.3.0 added screen labels to `en`.
- In an `app` demo an unanswered approval asks the presenter again at level 2, and `healthCheck` doesn't warn about the missing escalationApprover there. A level 2 approval nobody answers closes the incident as `expired`. Released 0.3.0 instead expires the incident after the first 120 seconds, and its warning is accurate. (0.3.1, not released)
- Stop-at-once cases worded in ways no pattern covers can still get a severity below 5. Treat severity as a proposal and keep the plant's own trip protection. The AI evaluation doesn't pass: 0.2.0's run missed one threshold by one case, and a fast rise an operator reported in a note got severity 3 (README, Evaluation).

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Uninstalling this asset once removed the hub, the screen and ITSM ticket actions with all their rows.
- Don't raise tickets around the loop, and don't let model output decide whether an approval is asked. The approval check in ITSM ticket actions must stay on.
- Don't send text to approvers, tickets or technicians that hasn't passed the output screen.
- Don't use `demoDecide` or `demoCloseTicket` to stand in for a real person, and don't weaken the demo's offline check. Real sends need the person's consent.
- Don't pass `allowWeaker: true` to `savePack` to get a pack stored. It's for a looser stop rule someone has decided on; the refusal names what the pack loosens.
- Don't give the operator screen's identity to a call: the screen passes none, and Reliable outbound delivery's `decideApproval` takes the decider from the server. Don't give `decideApproval` to an agent as a tool.
- Don't publish to the private events, and don't turn on `acceptUnknownAssets` without a reason: it lets any publisher in the namespace open incidents and spend model calls.
- `closeIncident`, `addManual`, `addStopCriteria`, `savePack` and `loadPack` write types that are read-only for the `user` profile, so they need a namespace developer or admin; every developer can call them (security findings S1, S2). Restrict who adds manuals, because a planted manual can carry instructions, and who sets stop criteria or packs, because looser criteria stop fewer cases in code; `healthCheck` warns about criteria looser than their pack. `retryTicket` works for any member: it only raises again a ticket that was approved and failed.

## See also

- README and field kit documents above, and `NOTES.md` (findings A1 to A21, security review, evaluation runs, the 0.3.0 build) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/collaborationtypes/manifest.txt`, `vantiq://via/collaborations/manifest.txt`, `vantiq://via/agents/manifest.txt`, `vantiq://via/genaiflows/manifest.txt`.
