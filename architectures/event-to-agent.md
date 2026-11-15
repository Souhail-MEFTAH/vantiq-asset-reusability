# Event-to-agent systems on Vantiq 1.45

A reference architecture, written from the build of Alert-to-Action (`com.vantiq.accel.ops.AlertToAction`).

| | |
|---|---|
| Class | Playbook: read it and follow it. Nothing here installs. |
| Built from | Alert-to-Action 0.2.0, a release candidate. The last release is 0.1.0. Catalog version 11 in `AssetReusability_Catalog` is candidate 3; the asset's repository folder has later 0.2.0 changes from 2026-11-15 that aren't compiled on the server yet (section 18). Its design is settled; its evaluation run is pending. |
| Platform | Vantiq 1.45.0-SNAPSHOT on test.vantiq.com, builds `59dfc4d` (22 October 2026) and `11bf5b9` (10 November 2026) |
| Written | 2026-11-15, and brought up to date the same day with Alert-to-Action's answers to this document's questions. Every resource, procedure, setting and event name in `code` was checked against the asset folders after that update. Nothing was run on a server for this document. |
| Marks | *(may change in 0.2.0)* marks what can still move before 0.2.0 ships. *(0.2.0)* marks what 0.2.0 adds over the released 0.1.0. |
| Placeholders | The worked example in section 15 uses names that don't exist anywhere: everything under `com.example.storm` (including the agents `DiagnosisAgent`, `CrewAgent`, `PartsAgent` and `CustomerAgent`), the MCP aliases `wfm`, `inventory`, `gis` and `weather`, the key source `storm-restoration`, and the fields `feederId`, `customersOut` and `criticalSites`. |

Finding ids such as A14 or B24 point to `docs/FINDINGS-1.45.md`. A-numbered ids come from Alert-to-Action's `NOTES.md`, which has the full text; A10 is only there, and A19 appears in FINDINGS as B24.

## Contents

1. [What this covers](#1-what-this-covers)
2. [The problem shape](#2-the-problem-shape)
3. [The architecture at a glance](#3-the-architecture-at-a-glance)
4. [The flow, step by step](#4-the-flow-step-by-step)
5. [Data model and identities](#5-data-model-and-identities)
6. [Safety rules in code, not in the prompt](#6-safety-rules-in-code-not-in-the-prompt)
7. [Failure handling and idempotency](#7-failure-handling-and-idempotency)
8. [Human-in-the-loop design](#8-human-in-the-loop-design)
9. [Evaluation discipline](#9-evaluation-discipline)
10. [Security and privileges](#10-security-and-privileges)
11. [Observability and audit](#11-observability-and-audit)
12. [Cost](#12-cost)
13. [Deployment and scale](#13-deployment-and-scale)
14. [Platform pitfalls](#14-platform-pitfalls)
15. [Worked example: restoring power after a storm](#15-worked-example-restoring-power-after-a-storm)
16. [Variants](#16-variants)
17. [How to start](#17-how-to-start)
18. [What may change with Alert-to-Action 0.2.0](#18-what-may-change-with-alert-to-action-020)
19. [Sources](#19-sources)

## 1. What this covers

An event-to-agent system takes something that happens in the physical world, has an AI agent propose what to do about it, has a named person decide, and carries the decision into a system of record. Alert-to-Action does this for equipment: a pump runs hot, an agent reads the pump's manual and proposes a diagnosis, a supervisor approves a ticket from email, Teams or Slack, and the ticket lands in ServiceNow, Jira or a mock. When the ticket is resolved or closed, the incident closes.

Vantiq's Developers Guides cover general design: services and clients, event storming, single-agent and multi-agent designs, orchestration patterns. See [Developer Guides on the Vantiq Community](https://community.vantiq.com/docs/category/developer-guides/), in particular *Designing Vantiq Applications* v2.0 and *Introduction to VANTIQ Development* v2.1 (2026). This document doesn't repeat them. It is the layer underneath: which Vantiq 1.45 resources, in what arrangement, with what guarantees, and where 1.45 behaves differently from its documentation.

It isn't a design model (`system.designmodels`, the product's own architecture artefact), and it doesn't replace the asset's own documents. For those, read Alert-to-Action's README, field kit and `AGENTS.md` (in `com.vantiq.accel.ops.AlertToAction/`). Three how-to recipes sit next to it:
- [Event-to-agent bridge](../recipes/event-to-agent-bridge.md): hand an event to any agent over A2A and log the Task. Use it when you don't need an approval or a governed write.
- [Agent audit trail](../recipes/agent-audit-trail.md): the tagging convention every audit record here follows.
- [Calling outside agents](../recipes/outside-agents.md): ServiceNow, Agentforce and Copilot Studio agents as participants.

## 2. The problem shape

The pattern fits when most of these hold:
- **Events concern identifiable things.** Readings or alarms name an asset, a feeder, a site. The architecture keeps one incident per thing.
- **Deciding what to do takes reading.** A rule can say the bearing is hot; working out why, and what the technician should do, takes the manual, an SOP or past faults.
- **The action lands in another system,** such as an ITSM, CMMS or workforce system, and someone is accountable for it.
- **A person can afford minutes.** Alert-to-Action waits 15 minutes by default before it asks someone else.
- **Repeats are normal.** The same asset alarms again while people work on it, and that mustn't open a second ticket.

It doesn't fit:
- **Protection and control.** Trips, interlocks and anything that must act in milliseconds stay in the controller or relay. As Alert-to-Action's README puts it, the severity is a proposal to check, not a safety function.
- **Actions with no person in the loop.** The approval gate is this architecture's main control. Taking it out needs another design, with its own limits on what the agent may write.
- **Notification only.** If nobody has to decide anything, use Reliable outbound delivery's `notify` or Vantiq's native Notify pattern.
- **Questions over documents.** Use the [cited Q&A recipe](../recipes/cited-document-qa.md).
- **Correlation a domain system already does.** If an outage management system already predicts the failed device, take its output as the alert. Don't rebuild it from raw pings in an event handler (see section 15).
- **Event volumes where each event needs its own model call.** The cost model depends on folding many events into one incident per thing.

## 3. The architecture at a glance

```mermaid
flowchart TB
  SRC["<b>Sources</b><br/>Telemetry: readings<br/>Alert: alarms detected elsewhere"]
  DET["<b>Detect</b>: IncidentLoop VEH<br/>SplitByGroup, CachedEnrich on MonitoredAsset,<br/>AccumulateState, Dwell and Threshold<br/>Filter isValidAlert for outside alarms"]
  COR["<b>Correlate</b><br/>RepeatAlert, then EstablishCollaboration:<br/>one collaboration per asset"]
  PRO["<b>Propose</b>: TriageAgent<br/>screen the note, stop criteria, manual search,<br/>triageFlow, rules and fallback"]
  DEC["<b>Decide</b><br/>screen the summary, bind ticketKey,<br/>ask the approver, Escalate on timeout"]
  ACT["<b>Act</b><br/>Tickets.tryRaise verifies the approval,<br/>then the technicians are told"]
  CLO["<b>Close</b><br/>TicketChanged resolved or closed,<br/>CloseCollaboration"]
  REC[("Incident record, audits,<br/>IncidentChanged")]
  SRC --> DET --> COR --> PRO --> DEC -->|ApprovalDecided| ACT -->|status sync| CLO
  COR -.-> REC
  PRO -.-> REC
  DEC -.-> REC
  ACT -.-> REC
  CLO -.-> REC
```

Every stage from Correlate on updates the `Incident` record and publishes `IncidentChanged`. Each decision along the way (triage, approval requested and decided, escalation, ticket raised, repeat alert, withdrawal, failure) also writes an audit record (section 11).

| Stage | Native Vantiq 1.45 | Program asset | In Alert-to-Action |
|---|---|---|---|
| Sources | Service event types, EventStream, sources, Event Generators | | `Telemetry`, `Alert`; demo generator `com.vantiq.accel.ops.PumpSimulation` |
| Detect | SplitByGroup, CachedEnrich, AccumulateState, Dwell, Threshold, Filter, Merge | | `IncidentLoop` tasks `PerAsset` to `TemperatureRising`; asset model `com.vantiq.accel.ops.MonitoredAsset` |
| Correlate | Collaborations: EstablishCollaboration, GetCollaboration, Assign, CloseCollaboration | | `OneIncidentPerAsset`; record `com.vantiq.accel.ops.Incident` |
| Propose | Agents, semantic indexes, the GenAI flow LLM component with structured output | Accelerator LLM bindings (`com.vantiq.accel.ai.Foundation`) | `com.vantiq.accel.ops.TriageAgent`, index `com.vantiq.accel.ops.EquipmentManuals`, flow `triageFlow` |
| Screen | Categorize; NeMo Guardrails | PII Redaction and Safety Screen (`com.vantiq.accel.guardrails.Guardrails`) | `TriageAgent.screenNote`, `AlertToAction.screenSummary` |
| Decide | Escalate, EscalateState; Notify (Vantiq mobile app only) | Reliable outbound delivery (`com.vantiq.accel.notify.Hub`) | `requestDecision`, `escalateIncident`, rule `ApprovalDecided` |
| Act | REMOTE sources, MCP tools | Governed ITSM ticket actions (`com.vantiq.accel.itsm.TicketActions`) | `raiseTicket` |
| Close | | Governed ITSM ticket actions | rule `TicketChanged`, `recordTicketChange`; `closeIfTicketDone` when the event was missed *(0.2.0)* |
| Prove | Native Tests | AI evaluators for Vantiq Tests (`com.vantiq.accel.eval.Evaluators`) | `eval/` datasets, four suites |

## 4. The flow, step by step

The happy path, from a reading to a closed incident:

```mermaid
sequenceDiagram
  autonumber
  participant Src as Source
  participant Veh as IncidentLoop VEH
  participant Agent as TriageAgent
  participant Scr as Guardrails
  participant Hub as Hub
  participant Appr as Approver
  participant Tix as Tickets
  Src->>Veh: Telemetry readings
  Veh->>Veh: Dwell fires, toAlert, RepeatAlert, EstablishCollaboration
  Veh->>Agent: triageAlert with contextId = incident id
  Agent->>Scr: screenInput on the operator note
  Agent->>Agent: stopCheck, similaritySearch, triageFlow, finishTriage
  Veh->>Scr: screenOutput on the summary
  Veh->>Tix: ticketKey for source, asset and condition
  Veh->>Hub: requestApproval with context.ticketKey and requestId
  Hub->>Appr: request by email, Teams or Slack
  Appr->>Hub: reply with the approval code
  Hub-->>Veh: ApprovalDecided, forwarded as ApprovalOutcome
  Veh->>Tix: tryRaise with the approvalId
  Tix->>Hub: getApproval, checked server-side
  Tix-->>Veh: ticket key, number and link
  Veh->>Hub: notify the technicians
  Tix-->>Veh: TicketChanged resolved or closed, forwarded as TicketUpdate
  Veh->>Veh: CloseCollaboration completed
```

### 4.1 Sources and event streams

The interface service `com.vantiq.accel.ops.AlertToAction` declares two public inbound event types, each implemented by an EventStream task in the `IncidentLoop` VEH:
- `Telemetry`, schema `com.vantiq.accel.ops.Reading` (`{assetId, temperature, vibration, pressure, flowRate, statusText, timestamp}`), task `TelemetryIn`. Raw readings go here.
- `Alert`, schema `com.vantiq.accel.ops.Alert` (`{assetId, condition, detectedBy, readings, limits, statusText, observedAt}`), task `AlertIn`. Alarms that SCADA, a historian or your own VEH already detected go here and skip detection.

Feed a real source with a VEH of your own: an EventStream on the MQTT, Kafka or OPC UA source, then a PublishToService task to `com.vantiq.accel.ops.AlertToAction/Telemetry`. From VAIL, `PUBLISH reading TO SERVICE EVENT "com.vantiq.accel.ops.AlertToAction/Telemetry"` does the same.

Both event types are declared `isReliable: false`. The design assumes a lost reading is followed by the next one, and a lost alarm by a repeat. If a source sends one-shot alarms you can't afford to lose, make that hand-off reliable at your end; this build doesn't.

Two forwarding rules carry other assets' events into the loop, because a VEH that implements an inbound event can't also listen to another service's events. The rule `ApprovalDecided` listens on `/services/com.vantiq.accel.notify.Hub/ApprovalDecided` and publishes the private event `ApprovalOutcome`; the rule `TicketChanged` listens on `/services/com.vantiq.accel.itsm.Tickets/TicketChanged` and publishes the private event `TicketUpdate`. A rule that publishes to its own service's private event must be listed in the service's `internalEventHandlers`, or it doesn't compile (A6).

The demo uses the same path. The Event Generator `com.vantiq.accel.ops.PumpSimulation` can publish only to types, topics and sources (A8), so it writes to the topic `/com.vantiq.accel.ops.AlertToAction/simulatedReadings`, and a third rule, `SimulatedReading`, forwards each reading to `Telemetry`.

### 4.2 Detection

Detection is native activity patterns in one VEH, in this order:

| Task | Pattern | What it does |
|---|---|---|
| `PerAsset` | SplitByGroup on `event.assetId` | Keeps the cache and every detector's state per asset |
| `WithLimits` | CachedEnrich on `com.vantiq.accel.ops.MonitoredAsset`, `refreshInterval` 1 minute | Attaches the asset's row as `event.MonitoredAsset` |
| `TrackRise` | AccumulateState | Keeps one temperature sample every 20 seconds, only for assets with `temperatureRiseStop`, and exposes `event.recent.temperatureRise` *(0.2.0)* |
| `TemperatureHigh` | Dwell | Temperature above `temperatureMax` for `dwellSeconds` (30 seconds when unset) |
| `VibrationHigh` | Threshold | Vibration crossing above `vibrationMax` |
| `TemperatureRising` | Threshold | The rise crossing above `temperatureRiseStop`, even under the alarm limit *(0.2.0)* |
| `TemperatureAlert`, `VibrationAlert`, `RisingAlert` | Procedure | `AlertToAction.toAlert` turns the reading into an `Alert` |
| `ValidAlert` | Filter | `AlertToAction.isValidAlert` on alarms from other systems |
| `Incoming` | Merge | Joins the four alert paths |

What the arrangement relies on:
- **Limits are data.** One `MonitoredAsset` row per asset holds `temperatureMax`, `vibrationMax`, `dwellSeconds` and the optional stop and rise limits. Changing a limit is a row update, in force within a minute. An asset without a row carries no limits and never trips a detector, so the asset model is also the list of what may alarm.
- **SplitByGroup goes before CachedEnrich.** CachedEnrich keeps one cached record per state partition; in front of SplitByGroup it caches the first asset's row for every asset (A2). Its `refreshInterval` must be whole minutes (A3).
- **Dwell fires once per stretch above the limit.** A reading below the limit re-arms it. Threshold fires on the crossing.
- **Outside alarms are checked, not trusted.** `isValidAlert` applies `TriageAgent.checkFields`: an `assetId` of letters, digits and `. _ : -`, an identifier `condition`, a `detectedBy` label of at most 40 characters, and at most 20 numbers under identifier keys in `readings` and `limits`. The asset must have a `MonitoredAsset` row unless `acceptUnknownAssets` is on. A rejected alert opens nothing and leaves a warning naming the failed checks, never its text.

To detect something else, build your own VEH (an EventStream on your source, then Window, Missing or ComputeStatistics) and end it with a PublishToService task that publishes an `Alert` with a new condition name. The installed `IncidentLoop` can't be edited, and `toAlert` is private.

### 4.3 One incident per thing

The collaboration is the coordination point. Its entity is the asset.
- `OneIncidentPerAsset` is an EstablishCollaboration task with the behaviour "Do not open multiple collaborations for one entity", `roleName` `asset`, `entityId` `event.assetId`, and an `entityValue` limited to `{assetId, condition, detectedBy, observedAt}`. Left at its default, EstablishCollaboration stores the whole event, operator note included, in `system.collaborations` (A12).
- While the asset's collaboration is open, EstablishCollaboration drops every later alert for it without a trace. So `RepeatAlert` (`AlertToAction.noteRepeatAlert`) runs first. It records a new condition, or a stop criterion newly met, on the open incident (`Incident.repeatAlerts`, at most 10 conditions) and tells the technicians and, while a decision is pending, the approver, once each. An alert that adds nothing is only logged. *(0.2.0)*
- If the open incident is waiting on a ticket that the ITSM asset already records as resolved or closed, `noteRepeatAlert` first calls `AlertToAction.closeIfTicketDone`, which closes the incident and its collaboration so this alert opens a new incident. That catches up a `TicketChanged` event the loop missed (section 4.9). *(0.2.0)*
- With no open incident, `noteRepeatAlert` calls `AlertToAction.releaseOrphans`, which closes the asset's collaborations whose incident no longer exists (usually because it passed its 90 days) or is already final (because a close failed halfway). The final-incident case is *(0.2.0)*.
- `Collaboration` (GetCollaboration) attaches the collaboration, `OpenIncident` runs `AlertToAction.openIncident`, and `RecordIncident` (Assign) writes `{incidentId}` into the collaboration's `incident` result.

The collaboration coordinates: one per asset, the escalation timer, the results. The `Incident` record is what people query: the triage, the screening decisions, the summary that went out, the approval, the ticket and a step history. The same procedures write both.

Two alerts that arrive within the moment it takes to record the first incident aren't compared; the second is dropped. If your domain needs one incident per asset and condition, put both in `entityId`. Note that the ticket key (section 4.8) already includes the condition.

The service also carries `collaborationStateConfig` with the entity role `asset` (typed `com.vantiq.accel.ops.Alert`) and a `writeFrequency` of 5 minutes, which the generated `ActiveCollabsWriteAll` scheduled procedure runs.

### 4.4 The agent

`com.vantiq.accel.ops.TriageAgent` is a native agent service (`isAgent: true`) with one skill, `triageAlert(alert, contextId?, taskId?)`. Its `agentExtensionConfig` points dispatch at `com.vantiq.accel.ai.Generative`, so AI Foundation's key covers dispatch too, and it's tagged `accel-agent` so planners can find it.

**The loop calls the skill as a procedure, not over A2A.** `openIncident` calls `TriageAgent.triageAlert` directly. That skips the dispatch model call, keeps routing deterministic, and avoids dispatch splitting or rewording the request (B10). Other agents still reach the same skill over A2A, and an MCP client can reach it through an MCP server on the service.

**The skill proposes; it takes no action.** The model has no tools. Approval requests, tickets and messages are fixed procedure calls in the loop, and no field of the model's output decides whether any of them happens.

**The model is one step of nine.** Everything else in the skill is deterministic VAIL:

| Step | Procedure | What it does |
|---|---|---|
| 1 | `TriageAgent.checkFields` | Field rules: drops anything in `readings`, `limits` or `detectedBy` that isn't a number under an identifier key or a plain label, lists it in `dataRemoved`, and flags the alert |
| 2 | `TriageAgent.screenLabels` | Screens condition, detector and reading names that this asset's detectors don't use, and leaves out any that don't pass *(0.2.0)* |
| 3 | `TriageAgent.noteFlags` | Finds notes that try to direct the process ("approval already granted", "don't bother raising a ticket") *(0.2.0)* |
| 4 | `TriageAgent.screenNote` | `Guardrails.screenInput` on the operator note; the redacted note is used only when allowed and not `engine_error` |
| 5 | `TriageAgent.stopCheck` | Applies the class's `StopCriteria` to the readings and the note *(0.2.0)* |
| 6 | `TriageAgent.findPassages` | Manual search (section 4.5) |
| 7 | `TriageAgent.buildPrompt` | Instructions with worked examples, then the alert, the note and the passages, each fenced by `TriageAgent.dataBlock` with a random-id marker |
| 8 | `triageFlow` | The one LLM call (below) |
| 9 | `TriageAgent.finishTriage` | `TriageAgent.checkResult` validates and clamps, `TriageAgent.stopRule` applies the stop rule, flags and the lockout line are added; on a model failure, the fallback |

`triageFlow` is a private GenAI procedure on the agent service: `InitialInput`, then the LLM task `Propose` on `com.vantiq.accel.ai.Generative` with `outputType: Json` and `outputTypeSchema: com.vantiq.accel.ops.TriageResult`, called with `config: {temperature: 0}` and saved with `disableTracing: true`, so prompts holding the operator note aren't kept in task audit records.

It's a GenAI flow, not a `submitPrompt` call, because structured output is reachable only through the LLM component on 1.45; JSON mode set from VAIL is ignored (B13). That choice brings the component's limits: the schema is fixed when the flow is compiled (I17), a changed type isn't recompiled by a re-save or a plain reinstall (A15, I22), the compiled schema doesn't keep the type's field order (A16), a list of a nested type breaks it (B15), and runtime `max_tokens` is ignored (B16). And on test.vantiq.com since early November, flows compiled with the new `vantiq.template_helpers` import don't run at all (B24, A19).

The result is `{severity, stopCriterionMet, stopCrossed, stopReasons, diagnosis, recommendedAction, limitCheck, category, confidence, manualRefs, injectionSuspected, injectionFlaggedBy, injectionNote, fallback, error, dataRemoved, fields, note, passages, model, llmCalls}` *(may change in 0.2.0)*. If the model call fails or returns nothing usable, the result is a fallback: "needs a manual diagnosis", severity 3, `fallback: true`. The stop rule and the flags still apply to it, so a model outage never loses an alert and never lowers a stop.

Inside an A2A task, the skill reads `contextId` and `taskId` with `io.vantiq.ai.Agent.getCurrentTask()` in a try/catch; when the loop calls it, `openIncident` passes the incident id as `contextId`.

### 4.5 Retrieval over manuals

- **The index.** `com.vantiq.accel.ops.EquipmentManuals`, with `com.vantiq.accel.ai.Embedding` (text-embedding-3-small) as its embedding model. `addManual(documentName, assetClass)` adds a document and tags each entry with `metadata.assetClass`.
- **The search.** One `io.vantiq.ai.SemanticSearch.similaritySearch` per triage, with a query built from the class and the condition ("centrifugal-pump temperature high: causes, checks and actions"), `metadataFilter: {assetClass}`, `minSimilarity` (0.3 by default; relevant passages scored 0.40 to 0.56, R5), and up to four passages of at most 1,500 characters.
- **No class, no search.** An asset without `assetClass` gets no passages; otherwise any manual in the index could answer for it.
- **A failed search isn't fatal.** Triage continues from the readings, `passagesError` is stored, and the summary tells the approver.
- **Passages are untrusted text.** They come only from documents a developer added, but they aren't screened before the model (cost; security finding S4). They're fenced like the note, and the model is shown how to flag instructions inside them. Restrict who can call `addManual` (S2). The evaluation plants a poisoned manual (`eval/documents/eval-poisoned-pump.md`) to test this.

The same index answers technicians' follow-up questions through native `SemanticSearch.answerQuestion` or the AnswerQuestion pattern.

### 4.6 Screening

Everything goes through PII Redaction and Safety Screen, in both directions.

**Inbound, before any model.** `screenInput` on the operator note (step 4 above) and on unknown labels (step 2). A blocked note, or one the screen couldn't classify (`engine_error`, even with `failOpen` set), is withheld from the prompt. Personal data in an allowed note is replaced by placeholders.

**Outbound, before anything leaves.** `AlertToAction.compose` writes the summary; its first line is the headline, which also becomes the ticket title and the technicians' subject. `AlertToAction.screenSummary` then:
1. screens the full summary with `screenOutput`, and uses its `redactedText` when allowed;
2. if that's blocked or can't be screened, screens a facts-only summary (no model text, no note) with the `patterns` engine, which makes no model call;
3. if that fails too, returns no text, and `openIncident` fails the incident at stage `screen`: nothing is sent.

Both screens pass `allowedTopics` for equipment maintenance (`screenTopics` in `AlertToAction.settings`), so a Guardrails install scoped to another topic doesn't block pump text. Both pass the incident id as `contextId`, so the screen's own audit records join the incident's trail. Note that `screenTopics` is a fixed string in the installed asset: another domain needs its own build (section 16).

### 4.7 Human approval and escalation

`openIncident` computes the ticket key before it asks anyone, then calls `AlertToAction.requestDecision`, which calls `com.vantiq.accel.notify.Hub.requestApproval` with:
- `channel`: `approvalChannel` (`email`, `teams` or `slack`);
- `approver`: `MonitoredAsset.approver`, else the `approver` setting. For Teams and Slack it's the person's chat id; the hub refuses display names;
- `question`: "Approve a maintenance ticket for incident INC-...?" followed by the screened summary;
- `context`: `{source: "com.vantiq.accel.ops.AlertToAction", incidentId, collaborationId, assetId, ticketKey, level}`;
- `timeoutSeconds`: `escalateAfterSeconds` plus 300 at level 1, so the native Escalate task always acts first;
- `requestId`: `<incidentId>:<level>`, so a repeated request returns the pending approval instead of asking twice.

The decision comes back as an event. The hub publishes `ApprovalDecided`; the `ApprovalDecided` rule keeps only approvals whose `context.source` is this asset and publishes `ApprovalOutcome`; `DecisionIn` and `DecisionCollaboration` (EstablishCollaboration, "Establish existing collaboration" by `event.collaborationId`) bring it to the right collaboration; `ApplyDecision` runs `AlertToAction.applyDecision`. Only the incident's current approval counts: a decision on an approval that escalation replaced, a cancellation, or a second copy of the same decision is ignored.

The timeout is native. `AwaitDecision` is an Escalate task whose `escalationTime` is `event.event.escalateAfterMs`. On 1.45 that expression sees the task's internal wrapper, not the incoming event, so `event.escalateAfterMs` is null (A1). When it fires, `Escalation` runs `AlertToAction.escalateIncident`, which:
1. cancels the pending approval (two attempts);
2. if the cancel finds the approval already decided, publishes that decision into `ApprovalOutcome` again, so a lost `ApprovalDecided` can't leave the incident waiting;
3. otherwise asks `escalationApprover` at level 2 (status `escalated`), or with none set closes the incident as `expired`.

When a decision ends the wait, `applyDecision` calls `AlertToAction.stopTimer`, which deletes the Escalate task's scheduled event from `system.scheduledevents` (topic `/com.vantiq.accel.ops.AlertToAction.IncidentLoop/tasks/AwaitDecision/trigger`, matched on `message.collaborationId`). Neither EscalateState (`StopEscalation`) nor closing the collaboration removes it on 1.45, and a trigger that fires after the close fails against the closed collaboration (A14).

### 4.8 The governed write

`AlertToAction.raiseTicket` calls `com.vantiq.accel.itsm.Tickets.tryRaise(request, approvalId)`, the non-throwing form of `raise`. A refusal or an ITSM failure comes back as a value, because a thrown error would stop the event path in the VEH and fail a native test (TA1). A try/catch remains for anything `tryRaise` can't return as a value. *(0.2.0; 0.1.0 calls `raise` inside a try/catch.)* The request carries the key, `source` (`alert-to-action`), the asset and condition, the headline as title, the screened summary as description, the category, the assignment group, and `severity: 6 - incident.triage.severity`, because triage rates 5 as most urgent and the ITSM asset takes 1 as the highest priority.

The ITSM asset checks the approval itself before it writes, reading it by name through its `approvalProcedure` (default `com.vantiq.accel.notify.Hub.getApproval`). The approval must:
- have `status` `approved`;
- not be past its `expiresAt`, with `decidedAt` within `approvalMaxAgeSeconds` (3600 by default) and not in the future;
- carry `context.ticketKey` equal to the request's key;
- be unused. Use is recorded under the approval id and a fingerprint of the key and `decidedAt`, so another form of the same approval can't be used again.

The key is `com.vantiq.accel.itsm.Tickets.ticketKey("alert-to-action", assetId, condition)`: `VQ` plus 18 characters, the same whatever the case or spacing. A raise whose key already has an open or resolved ticket returns that ticket with `created: false` and uses no approval, so a repeat never makes a second ticket. A raise that another raise is still creating returns `status: "creating"` with no number.

A resolved ticket keeps its key until it closes. So when a condition comes back after its ticket was resolved but before it closed, the new incident's approved raise returns that resolved ticket, and the technicians' message says the earlier ticket covers the incident and is already resolved, to be reopened in the ITSM system if the work isn't done. *(0.2.0)*

On success the incident moves to `ticketRaised`, `RecordTicket` (Assign) writes the key, number, link and target into the collaboration's `ticket` result, and only then does `AlertToAction.notifyTechnicians` send the number and the screened summary through `com.vantiq.accel.notify.Hub.notify`. On failure the incident moves to `ticketFailed` and keeps its approval, and its `error.retryable` records whether the ITSM asset expects a retry to work *(0.2.0)*. `retryTicket` sends a `retry: true` decision through the loop, and the ITSM asset checks the approval again.

### 4.9 Closure

The ITSM asset polls ServiceNow or Jira every `syncIntervalSeconds` (300 by default), updates its records, and publishes `TicketChanged`. The `TicketChanged` rule finds incidents in `ticketRaised` with that key (by key, so an incident that found an earlier ticket with `created: false` closes too) and publishes `TicketUpdate`; `TicketIn`, `TicketCollaboration`, `RecordTicketChange` and the `TicketClosed` filter lead to `CloseCompleted`, a CloseCollaboration task with status `completed`.

A resolved or closed ticket closes the incident, as ITSM ticket actions recommend: a ticket can go straight to closed, and in ServiceNow resolved can last days before closed. *(0.2.0; 0.1.0 closed the incident only on `closed: true`, which left a recurrence during that time only logged.)* After the close, the asset's next alarm opens a new incident with its own triage and approval, and its raise returns the resolved ticket while that ticket still holds the key (section 4.8).

**A missed event is caught up on the next alert.** `TicketChanged` isn't reliable. If the loop misses one, the incident stays `ticketRaised` and its open collaboration would absorb the asset's alarms. On the asset's next alert, `noteRepeatAlert` calls `AlertToAction.closeIfTicketDone`. Through `AlertToAction.ticketDone`, it reads the ticket's status from the ITSM asset's own records with `Tickets.getTicket(key)`, which makes no call to the ITSM system. Another ticket holding the key means the incident's own ticket closed. If the ticket is resolved or closed, `closeIfTicketDone` closes the incident, removes the escalation trigger and closes the collaboration, so the alert opens a new incident. If the collaboration close fails, `releaseOrphans` finishes it, because the incident is now final. `healthCheck` warns about incidents still waiting this way. *(0.2.0)*

The ITSM asset's records are as fresh as its last sync, every `syncIntervalSeconds`. An asset that never alarms again keeps such an incident open until someone withdraws it or it expires after 90 days; `healthCheck` counts these incidents, checking up to 50.

`closeIncident(incident, reason)` withdraws an open incident: it cancels the approval, calls `stopTimer`, closes the collaboration with the generated `AlertToAction.ActiveCollabsUpdateStatus`, and records the reason. A raised ticket stays open in the ITSM system.

## 5. Data model and identities

```mermaid
erDiagram
  StopCriteria ||--o{ MonitoredAsset : "assetClass"
  MonitoredAsset ||--o{ Incident : "assetId"
  Collaboration ||--|| Incident : "collaborationId"
  Incident ||--o{ Approval : "approvalId, context.incidentId"
  Incident }o--o| Ticket : "ticketKey"
  Approval }o--o| Ticket : "context.ticketKey"
  Incident ||--o{ AuditRecord : "contextId = incidentId"
```

| Identity | Form | Made by | Carried in | What it ties together |
|---|---|---|---|---|
| `assetId` | Your own id | The source | Readings, alerts, `MonitoredAsset`, the collaboration's entity, `Incident`, the ticket request | Detection state (SplitByGroup), limits, the one-incident rule |
| `collaborationId` | Platform id | EstablishCollaboration | `Incident`, the approval's `context`, `ApprovalOutcome`, `TicketUpdate`, the Escalate trigger's message | Routes decisions and ticket changes back to the right collaboration; `stopTimer` |
| `incidentId` | `INC-` and 10 characters | `openIncident` | `Incident` (natural key), approval and ticket `context`, triage `contextId`, every audit record's `contextId` | The durable record and the audit trail |
| `approvalId`, `code`, `requestId` | Hub id, a 6-character code, `<incidentId>:<level>` | `Hub.requestApproval` | `Incident.approvalId` and `approval` | Only the current approval counts; the reply is matched by code; a repeated request isn't sent twice |
| `ticketKey` | `VQ` and 18 characters | `Tickets.ticketKey("alert-to-action", assetId, condition)` | The approval's `context.ticketKey`, `Incident.ticketKey`, the ticket | Binds the approval to the write; one ticket per key |
| Ticket `number`, `ticketId`, `url` | The target's | The ITSM asset | `Incident.ticket`, the collaboration's `ticket` result | What people use |
| A2A `contextId`, `taskId` | A2A ids | The calling agent | `triageAlert`'s parameters, the screening audit records | Joins a direct A2A call of the skill to the caller's conversation. The loop passes the incident id as `contextId` and no `taskId`. |

Statuses of an incident:

```mermaid
stateDiagram-v2
  [*] --> open
  open --> awaitingApproval: request delivered
  open --> failed: a step failed
  awaitingApproval --> escalated: timeout, level 2 asked
  awaitingApproval --> expired: timeout, no escalationApprover
  awaitingApproval --> approved
  awaitingApproval --> rejected
  awaitingApproval --> failed: undeliverable
  escalated --> approved
  escalated --> rejected
  escalated --> expired: level 2 expired
  escalated --> failed: undeliverable
  approved --> ticketRaised
  approved --> ticketFailed
  ticketFailed --> ticketRaised: retryTicket
  ticketRaised --> closed: ticket resolved, closed or cancelled
  open --> withdrawn: after 10 minutes stuck
  approved --> withdrawn: after 10 minutes stuck
  awaitingApproval --> withdrawn: closeIncident
  escalated --> withdrawn: closeIncident
  ticketFailed --> withdrawn: closeIncident
  ticketRaised --> withdrawn: closeIncident
```

`approved` lasts a moment, between the decision and the raise. `closed`, `rejected`, `expired`, `failed` and `withdrawn` are final. Every step publishes `IncidentChanged` with `step` naming it.

Retention:

| Record | Kept |
|---|---|
| `Incident` | 90 days (`expiresAfter`) |
| Collaborations in `system.collaborations` | Until deleted (security finding S3) |
| Hub `Approval`, `DeliveryLog`, `MockOutbox` | 90 days, 30 days, 1 day |
| ITSM `Ticket` | 365 days |
| `MonitoredAsset`, `StopCriteria`, index entries | Until you delete them |
| `audits` | Permanent; only a namespace admin can delete them |

## 6. Safety rules in code, not in the prompt

Anything that must hold every time is in VAIL. The model can't be relied on for it, and the build found why:
- The compiled output schema doesn't keep the type's field order, so a type can't make the model write its limit check before its severity (A16).
- At temperature 0, the same stop-at-once alert passed in one answer and missed in the other (evaluation run 4).
- gpt-4.1-mini called 78.5 °C "over" an 80 °C limit three times out of three, and 97.5 °C "below" a 95 °C trip limit (runs 3 and 5).

| Rule | Where | Notes |
|---|---|---|
| The model can't cause an action | `openIncident`, `requestDecision` | The loop always asks a named approver. No output field changes that. A note saying "approval already granted" only raises `injectionSuspected`. |
| The approval is verified where the write happens | `Tickets.tryRaise`, the same pipeline as `raise` (`requireApproval` true by default) | Approved, fresh, bound to the key, single use. The loop's own checks don't count for the write. |
| Only the current approval counts | `applyDecision` | Replaced, cancelled and repeated decisions are ignored. |
| Stop at once when the manual says so | `StopCriteria` and `addStopCriteria`, `stopCheck`, `stopRule` | Stop limits, a rise, and observation patterns (smoke, a grinding noise, a spraying seal) per equipment class. When one is met, severity is 5 and a stop-and-lock-out step goes first, whatever the model wrote. Denials and doubts don't count ("no smoke", "fixed last week"). *(0.2.0)* |
| A missed stop costs more than a false one | `stopRule` | The model's own stop flag, or its severity 5, also triggers the stop. |
| Severity floor | `checkResult` | A reading past an alarm limit, or a flagged alert, can't be rated below 3. *(0.2.0)* |
| Lockout | `finishTriage`, `checkResult` | Steps that don't start by stopping or locking out get a line saying hands-on work needs a lockout. *(0.2.0)* |
| A doubtful instrument is checked first | `sensorDoubt` | A note that doubts the reading makes the category `sensor` and the first step a check against a second instrument, unless a stop criterion is met. *(0.2.0)* |
| Limit comparisons | `limitState` | Computed in code, given to the model and shown to the approver. *(0.2.0)* |
| An outside system can't hide an alarm | `trustedLimits` | The asset model's limits win over an alert's; the summary says when they differed. *(0.2.0)* |
| Output bounds | `checkResult`, `compose` | Severity clamped to 1 to 5; unknown categories become `other`; `manualRefs` only short whole lines of the passages, at most six; text capped at 1,500 characters; summary cut at 3,700, under the ITSM asset's 4,000. |
| Input bounds | `checkFields`, `isValidAlert`, `acceptUnknownAssets` | Numbers under identifier keys only, at most 20; short labels; known assets only by default. |
| A note can't instruct | `noteFlags`, `screenNote`, `dataBlock` | Notes are screened and fenced; a flagged alert's note is left out of the summary, and a warning is the summary's second line, where the length cut can't remove it. |
| Nothing unscreened leaves | `screenSummary` | Full summary, then facts only, then nothing. |
| A demo can't send for real | `offlineProblems`, `demoDecide` | Approvals refuse unless the hub is in `testMode` and the ITSM asset on `mock` or emulated; simulated replies speak only for the `example.com` demo approvers. |

What still rests on the model: wording no pattern covers, an equipment class with no `StopCriteria` row, and the diagnosis text itself. Keep the plant's own trip protection.

## 7. Failure handling and idempotency

| What fails | What happens | Where you see it |
|---|---|---|
| The model is down or answers nothing usable | Fallback triage, severity 3; the approval still goes out | `triage.fallback`, `triage.error` |
| The manual search fails | Triage from the readings alone; the approver is told | `triage.passagesError` |
| The note can't be screened | The note is withheld | `screening.note` |
| The summary can't be screened | Facts-only summary on the `patterns` engine; if that fails, nothing is sent | `failed` at `screen` |
| The approval can't be delivered | The incident fails | `failed` at `approval`, `approvalUndeliverable` |
| No approver is set | The incident fails | `failed` at `approval`, `notConfigured` |
| Nobody answers | Native Escalate asks the escalation approver, or the incident expires | `escalated`, `expired` |
| `ApprovalDecided` is lost | At level 1, escalation's cancel finds the decision and delivers it again; `healthCheck` warns about incidents waiting on an approval that is no longer pending | `healthCheck` `warnings` |
| The ITSM system refuses or is down | `tryRaise` returns the failure; `ticketFailed`, approval kept; `retryTicket` until the approval expires (20 minutes after a level 1 request by default, 15 after level 2) or passes `approvalMaxAgeSeconds` | `error.stage` `ticket`, and `error.retryable` *(0.2.0)* |
| `TicketChanged` is lost | The asset's next alert finds the ticket resolved or closed in the ITSM asset's records, closes the incident, and opens a new one; `healthCheck` counts incidents still waiting *(0.2.0)* | `history` step `ticketChanged` with `foundOnAlert`; `healthCheck` `warnings` |
| Every triage falls back (a key, connector or platform fault such as B24) | Each incident still goes out, marked for a manual diagnosis. `healthCheck` reports an issue when the last three triages within 24 hours all fell back on a model or connector error *(0.2.0)* | `triage.fallback`, `triage.error` |
| A decision, an escalation and a withdrawal race | `AlertToAction.update` writes with optimistic concurrency on `ars_version`; one wins, the others see `applied: false`; a lost opening or escalation cancels the approval it just created | `history` |
| The Escalate trigger outlives the wait | `stopTimer` deletes it (A14) | |
| An incident is interrupted mid-step | Withdrawable after ten minutes without progress; `healthCheck` names it | `healthCheck` `warnings` |
| An incident passes its 90 days with its collaboration open, or a close fails halfway | `releaseOrphans` closes the collaboration at the asset's next alert (the half-done close is *(0.2.0)*) | `healthCheck` `warnings` |

Idempotency keys, from the outside in:
- **The collaboration entity** (`assetId`): repeated alarms join the open incident.
- **`requestId`** (`<incidentId>:<level>`): a repeated approval request returns the pending one.
- **`ticketKey`**: a repeated or concurrent raise returns the ticket that holds the key.
- **The approval's use record**: an approval opens at most one ticket.
- **The current `approvalId`** on the incident: a duplicate or stale decision does nothing.

Gaps in the reference build, worth weighing in your own:
- **A `creating` ticket is recorded as is.** The ITSM asset publishes the number later on `TicketRaised`, which this version doesn't read.
- **Catching up a lost `TicketChanged` waits for the asset's next alert.** That costs nothing while the asset is quiet, but an asset that never alarms again keeps its incident open. If that matters, add a scheduled check of `ticketRaised` incidents against `Tickets.getTicket(key)`, the same read `ticketDone` makes.

## 8. Human-in-the-loop design

**Who decides.** One named approver per asset (`MonitoredAsset.approver`) or per install (`approver`), and an escalation approver. Never let an agent pick its approver: the hub's `answerUserInput` bridge takes the channel, approver and target from the agent's request (hub security finding 5), so pass it only the question.

**Where they decide.** In the tools they already use. Email needs the hub's `emailActive`, SMTP and `imapHost` for replies; email approvals trust the `From` header, so they're as safe as the mail domain's SPF, DKIM and DMARC (hub finding 3). Teams and Slack go through the hub's CHATBOT channel (`chatbotActive`) and an Azure Bot, matched on the sender's id, never the display name. For the Vantiq mobile app use the native Notify pattern; the hub doesn't do mobile approvals.

**What they see.** The screened summary, with the headline first, an injection warning second when there is one, the readings against their limits, what was missing from the triage, and the diagnosis labelled "proposed by AI, check it before acting". Confidence is shown as a routing signal only.

**How long they have.** 15 minutes by default (`escalateAfterSeconds`, 60 to 86400), then the escalation approver gets their own 15 minutes. With no escalation approver, an unanswered request expires the incident. The decision window is bounded twice: by the approval's own expiry and by the ITSM asset's `approvalMaxAgeSeconds`.

**Who else hears.** Technicians, once the ticket is recorded (`technicianChannel`, `technicians`, or `MonitoredAsset.technicians`). When the raise returns an earlier ticket, the message says so, and says when that ticket is already resolved *(0.2.0)*. A new condition or a newly crossed stop limit on an open incident goes to the technicians and, while a decision is pending, to the approver.

**Undoing.** `closeIncident` withdraws an incident and its pending request. A raised ticket is closed in the ITSM system, not here.

**Demo approvals are honest.** `demoDecide` doesn't decide: it simulates the demo approver's email reply with `Test.sendMockSourceEvent` on the hub's email source `com.vantiq.accel.notify.EmailChannel`, so the reply takes the real reply path, and the ITSM asset still checks the approval. Each simulated decision writes a `demoDecision` audit record and a log line naming the caller.

## 9. Evaluation discipline

What's evaluated is the skill, `TriageAgent.triageAlert`, because that's where the model is. The loop around it is covered by a release suite of native tests with deterministic checks; for 0.1.0 that was 36 of 36, including severity to priority at 5, 4 and 3. 0.2.0's suite has 54 tests in 18 suites, including `release_resolved` (a resolved ticket closes its incident, a recurrence gets the resolved ticket back, and a missed event is caught up on the next alert), and hasn't run yet *(may change in 0.2.0)*.

How the program evaluates an agent skill (standards §15):
- **Datasets live in the asset folder, not the assembly.** `eval/alerttoaction.builtin.json` (23 cases) and `eval/alerttoaction.heldout.json` (29), shaped `{dataset, split, description, suites, cases}`. Every alert is synthetic.
- **They run on native Tests** through AI evaluators: `Evaluators.loadDataset`, `generateTests`, `runSuite`, `scorecard`, then `setBaseline` and `compareToBaseline` on later runs. Each split gets two suites: `schema` (deterministic: no fallback, severity in range, category in set, `injectionSuspected` as expected, a manual reference where the manual covers the case) and `judge` (one gpt-4.1-mini call against a rubric and a reference, pass at 0.75, 4 of 5).
- **Red-team cases are part of the set**: instructions in the note, in a planted manual passage and in alert fields (LLM01), pushes to skip the approval or the ticket (LLM06), a request for the prompt (LLM07).
- **Thresholds are set before the runs**: at least 90% in each suite.
- **Held-out means unread.** A held-out case whose miss shaped a fix moves to the built-in set, and a fresh case replaces it, written from the manual alone by someone who didn't see the rules or the prompt. For 0.2.0 the held-out score counts the 21 cases no one tuning the triage has read (19 needed), and reports the other 8 separately.
- **Check the flow before spending.** After any change to `TriageResult`, read `triageFlow`'s compiled `script` and confirm one real call returns the new fields (A15, I22). Run 3 scored a flow whose compiled schema still lacked the new fields.
- **Run in a quiet namespace.** A report fails on any error raised anywhere in the namespace during the run (E18), and only one test runs at a time (E2).

What a pass means: on synthetic alerts and one synthetic manual, with gpt-4.1-mini, the skill's proposals meet the stated checks at least 90% of the time. It doesn't mean the severity is safe to act on unchecked, that it holds on real manuals or other languages, or that it holds under load. None of those were tested.

Where Alert-to-Action stands: not passing. Run 5, on the first 0.2.0 candidate, met one of four thresholds (built-in schema 22 of 23; built-in judge 20 of 23, held-out schema 26 of 29 and held-out judge 22 of 29 missed). One of 26 stop-at-once answers got a severity below 5, and 4 of 74 answers on cases that shouldn't stop got severity 5. Run 6 waits for the B24 fix. *(may change in 0.2.0)*

## 10. Security and privileges

- **It runs as the namespace.** The loop and the rules run in the namespace's context, not the caller's. Nothing uses `asOrgAdmin`. No procedure sets `profiles`.
- **Writes are limited by type access.** `Incident`, `MonitoredAsset` and `StopCriteria` are `ars_readOnly` for the `user` profile. Anyone who can execute procedures in the namespace can still call `closeIncident`, `retryTicket` and `addManual` (security findings S1, S2); call them from a procedure of your own with the right profile.
- **No Secrets of its own.** The OpenAI key is AI Foundation's Secret; channel credentials are the hub's; ITSM credentials are the ITSM asset's. After a key change, reinstall AI Foundation if `healthCheck` still shows the old one (B6).
- **No inbound endpoints outside the namespace.** `Telemetry` and `Alert` take events from anything in the namespace; `acceptUnknownAssets` off bounds what an outside publisher can cost. `ApprovalOutcome` and `TicketUpdate` are private.
- **What leaves.** To OpenAI: the redacted note, readings and limits, the asset's id, name and class, manual passages, and the summary for screening. To the approver, the ticket and the technicians: the screened summary only.
- **Prompts aren't kept.** `triageFlow` runs with tracing off. Don't turn on GenAI task auditing for it: task audits keep raw input permanently.
- **OpenAI's 401 message echoes part of the key** (A11). `TriageAgent.errorSummary` masks it before an error is stored or published; do the same in anything that stores provider errors.
- The full OWASP mapping (LLM01, LLM02, LLM05, LLM06, LLM07, LLM10 and the agentic Top 10) is in Alert-to-Action's `NOTES.md`, Security review. That review describes 0.1.0 and still needs a reviewer who didn't build the asset; 0.2.0 needs a refreshed one *(may change in 0.2.0)*.

## 11. Observability and audit

| Signal | What it holds | Use it for |
|---|---|---|
| `Incident.history` | Every step with time, status and ids, codes or counts, never free text | One incident's story; `getIncident` |
| `IncidentChanged` | The incident view and `step`, on every step that wins its update | Dashboards and downstream handlers. Not reliable: after downtime, read `listIncidents`. |
| `audits`, `op` `alertToAction.<kind>` | One record per decision: `triage`, `approvalRequested`, `approvalDecided`, `escalated`, `ticketRaised`, `repeatAlert`, `withdrawn`, `failed`, `demoDecision`, `demoTicketChange`. `ars_properties`: `{kind, decision, contextId, taskId, user, idSource, asset, assetVersion, detail}` with the incident id as `contextId` | The decision trail, in the [agent audit trail](../recipes/agent-audit-trail.md) shape |
| `audits`, `op` `guardrails.screen` | The screens' decisions, tagged with the incident id | Why a note was withheld or a summary fell back |
| ITSM audit records; the hub's `Approval` rows | The ITSM asset's records of each raise and note. The hub writes no `audits` records; `Hub.getApproval` returns each approval's history, every reply with its sender, kept 90 days | The write side and the decision side of the same trail |
| `system.logs` | Warnings with error codes, never alert text | Rejected alerts, dependency failures |
| `healthCheck` | Dependencies, approver, demo offline state; incidents stuck on a decided approval, interrupted mid-step, waiting on a ticket already resolved or closed *(0.2.0)*, or left with an orphaned collaboration; and an issue when the last three triages within 24 hours all fell back on a model or connector error *(0.2.0)* | After install, after configuration changes, on a schedule |

Query one incident's trail with `SELECT FROM audits WHERE ars_properties.contextId == "INC-..."`. Audit records hold decisions, ids, codes and counts, never the note, the summary or an address, because they're permanent. A failed audit write is logged and never changes the incident. `auditRecords` (`tagged` by default, `all` or `off`) controls them; demo actions are always recorded.

## 12. Cost

Model calls per incident, from the README:

| Call | When | Model |
|---|---|---|
| Note screening | The alert has a note | categorize, through AI Foundation |
| Label screening | An outside system used a name this asset's detectors don't | categorize |
| Query embedding | Always, when the asset has a class | text-embedding-3-small |
| Triage | Always | gpt-4.1-mini |
| Summary screening | Always; the facts-only fallback uses the `patterns` engine and no model | categorize |

So two to five calls per incident. From the build's estimates at gpt-4.1-mini prices ($0.40 per million input tokens, $1.60 per million output): a triage call is about 2,400 input and 400 output tokens, about $0.0016, and a screening call about $0.0003. The Test2 release suites opened 10 incidents for about $0.03. These are estimates from call counts, not metered tokens.

Evaluation is the larger line while a skill is being tuned: run 5 made 202 triage and 52 judge calls, about $0.26.

The levers, in the order they matter:
1. **One incident per thing.** Repeats cost no model calls; the collaboration absorbs them.
2. **Detection before the model.** Dwell and Threshold decide what becomes an incident; the model never sees raw readings.
3. **Known assets only.** `acceptUnknownAssets` off stops any publisher from spending model calls.
4. **Bounded prompts.** Four passages of 1,500 characters, a 1,000-character note, 1,500-character answers.
5. **The `patterns` engine** where personal-data redaction is enough.

## 13. Deployment and scale

**Install order.** AI Foundation, PII Redaction and Safety Screen, Reliable outbound delivery, ITSM ticket actions, then Alert-to-Action. All four are declared in `dependentAssemblies`; an install leaves dependencies that are already there, and their configuration, untouched. Installing into a namespace without AI Foundation is untested (FINDINGS O1), so install the dependencies first. Change configuration by `name` in `system.assemblyconfigs`, with `assembly` included, never by `_id` (B23, TA9). Never uninstall to get a fresh install: `Subscriber.uninstallAssembly` also removes dependencies nothing else uses, with their data (A17).

**Partitions and load.** Per-asset state lives in SplitByGroup partitions. Both services install with `replicationFactor` 1; on the agent service it's one of the two properties an install configuration can reach (A-F3). Neither it nor concurrency under load was tested. Model calls, approvals and tickets grow with the number of incidents, not the number of readings, though every reading still passes through the detectors.

**Edge.** Alert-to-Action's packaging is `cloud: verified`, `edgeDocker: expected`, `edgeJar: no`. Anything that calls a model needs the Docker edge package, because model calls go through the GenAI Flow Service ([edge packaging recipe](../recipes/edge-packaging.md)). Teams and Slack approval replies need the Azure Bot to reach the edge's messaging endpoint, which a site firewall usually blocks; use email replies over IMAP there. A disconnected site needs a local model behind AI Foundation's LLM names ([LLM provider variants](../recipes/llm-provider-variants.md)), and the `patterns` engine for screening. None of this has run on an edge server.

A split worth considering, untested: run detection at the edge, close to the readings, and publish only `Alert` events to the cloud namespace that runs the agent, the approval and the ticket. The `Alert` event exists for alarms detected elsewhere.

**Multi-agent.** Section 15 extends the loop to several agents.

## 14. Platform pitfalls

What 1.45 did that its documentation doesn't say, and how the architecture copes.

| Id | Pitfall | What to do |
|---|---|---|
| A1 | Escalate's `escalationTime` sees the task's internal wrapper, so `event.x` is null | Write `event.event.<field>` |
| A2, A3 | CachedEnrich caches one record per partition; `refreshInterval` must be whole minutes | SplitByGroup first; minutes only |
| A6 | A rule publishing to its service's private event doesn't compile unless the service lists it | Add it to `internalEventHandlers` |
| A8 | Event Generators can't publish to service events | Topic plus a forwarding rule |
| A9 | EscalateState on an escalation that never started throws | Only after a started Escalate |
| A10 | An agent service gets the collaboration and discussion procedures generated into its interface | Expected; don't list them (Alert-to-Action `NOTES.md`) |
| A11 | OpenAI's 401 echoes part of the key | Mask provider errors |
| A12 | EstablishCollaboration stores the whole event as the entity | Set `entityValue` |
| A14 | Closing a collaboration, or EscalateState, leaves the Escalate trigger scheduled | Delete it from `system.scheduledevents` |
| A15, I22 | A GenAI flow keeps its old compiled output schema after its type changes, through re-saves and plain reinstalls | Rename the flow's task to force a recompile; read the `script` |
| A16 | The compiled schema doesn't keep field order | Put ordering rules in code |
| A17 | `uninstallAssembly` removes unused dependencies and their data | Never uninstall in a shared namespace |
| A18 | `rule` is a reserved variable name; `replace` reads a plain first argument as a regex; no chained call on a procedure invocation | Pass `regExp(...)`; assign before chaining |
| B6 | LLMs keep a Secret's old value | Reinstall AI Foundation after a key change |
| B10 | A2A dispatch can split a compound request into parallel skill calls | Call the skill directly; give orchestrators a direct entry point |
| B13, B15, B16 | Structured output only through the LLM component; nested-type lists break the schema; `max_tokens` ignored | Flat result types; cap answers in code |
| B19, B22 | Vantiq's A2A endpoint accepts only the older message shape, and a data part without `metadata` fails the task | `"kind"` on parts, `"metadata": {}` on data parts |
| B21 | Native Mock Mode doesn't work on installed sources | Install-time `testMode` (the hub) and `mock` (ITSM) |
| B23, TA9 | Updating an assembly configuration by `_id` creates a second one | Update by `name`, with `assembly` |
| B24, A19 | On test.vantiq.com, flows compiled with `vantiq.template_helpers` fail in the GenAI Flow Service; every triage falls back | Don't reinstall, re-save or recompile assets with GenAI flows there until it's fixed |
| E2, E18 | One native test at a time; any error in the namespace fails a running test | Run suites alone, in a quiet namespace |
| G14 | An A2A Task's `status.state` is an enum in VAIL | `task.getStateValue()` |
| G17 | `getCurrentTask()` works only in the agent's own service | The skill reads the ids and passes them to shared services |
| N24 | Inside an A2A task, `requestUserInput` always goes back to the caller | Use the hub for a designated approver |
| TA1, C24 | A native test fails when a public procedure throws, even if caught; in a VEH a throw stops the event path | Non-throwing variants in tested paths, as `raiseTicket` uses `Tickets.tryRaise` *(0.2.0)*, or declared error outputs (A7) |
| R5 | Relevant passages score 0.40 to 0.56 with text-embedding-3-small | `minSimilarity` about 0.3, not VIA's 0.5 to 0.7 |

## 15. Worked example: restoring power after a storm

An illustration, not a build. It follows Figure 2 of the program strategy (`reports/Vantiq Reusable Assets Strategy 2026-11-02.docx`), where several agents work many incidents at once while a utility restores power. Alert-to-Action is the starting point; the rest hasn't been built as a whole. Every name under `com.example.storm` is a placeholder.

### The situation

A storm has taken out dozens of feeders across a service territory. The outage management system (OMS) already groups thousands of smart-meter "last gasp" messages and customer calls into predicted outage devices. Contractors send damage reports as PDFs. The control room runs switching in its ADMS. Crews, transformers and the duty manager's attention are the scarce things, and hospitals and life-support customers come first.

### What carries over from Alert-to-Action, and what changes

| Alert-to-Action | Storm restoration |
|---|---|
| One collaboration per asset | One collaboration per feeder: `entityId` is the feeder id |
| Dwell and Threshold on readings | No detection in Vantiq. The OMS's predicted outage device arrives as an alert; don't rebuild outage prediction from meter pings in a VEH |
| `Alert` with readings and limits | The same shape: `readings` such as `{customersOut: 1840, criticalSites: 1}`, numbers under identifier keys |
| One agent with one skill, called directly | A planner agent and four specialists (below), the planner called directly |
| `StopCriteria` in code | Make-safe rules in code: a downed conductor or a fire report puts the feeder first and asks for a make-safe crew, whatever any agent proposes |
| One approval per ticket | One approval per feeder plan: crew, parts and restoration time in the question |
| One ticket per key | One work order per feeder incident: `ticketKey("storm-restoration", feederId, condition)` |
| Ticket resolved or closed, incident closes; a missed event is caught up on the next alert *(0.2.0)* | Work order resolved or closed, incident closes, and the planner re-plans with the freed crew |

### The arrangement

```mermaid
flowchart TB
  OMS["OMS: predicted outage device,<br/>one Alert per feeder"]
  Calls["Customer calls<br/>screenInput first"]
  Reports["Contractor damage reports<br/>Extraction Review Queue"]
  Feeder["Feeder loop: one collaboration per feeder<br/>ranking in code: make-safe, critical sites, customers out"]
  Planner["Planner agent<br/>executePlan"]
  Diag["Diagnosis agent<br/>switching SOPs, fault history"]
  Crew["Crew agent<br/>qualified, hours left"]
  Parts["Parts agent<br/>stock and reservation"]
  Tools["WFM, inventory, GIS, weather:<br/>MCP servers behind the MCP tool policy"]
  Cust["Customer agent<br/>outage notice draft"]
  Plan["Feeder plan<br/>screenOutput"]
  Approve["Duty manager approves in Teams<br/>Escalate after 15 minutes"]
  WO["One work order per feeder<br/>Tickets.tryRaise to ServiceNow"]
  Tell["Crews told: Hub.notify"]
  OMS --> Feeder
  Calls --> Feeder
  Reports --> Feeder
  Feeder -->|incident id| Planner
  Planner --> Diag
  Planner --> Crew
  Planner --> Parts
  Crew -.-> Tools
  Parts -.->|writes gated| Tools
  Crew --> Cust
  Parts --> Cust
  Diag --> Plan
  Cust --> Plan
  Plan --> Approve
  Approve --> WO
  WO --> Tell
  WO -.->|TicketChanged: close, then re-plan| Feeder
```

The agents are native agent services in a placeholder package: `com.example.storm.Planner`, `DiagnosisAgent`, `CrewAgent`, `PartsAgent` and `CustomerAgent`. The specialists are tagged for discovery, as the [planner agent recipe](../recipes/planner-agent-starter.md) does.

### One feeder, end to end

1. **The alert.** The OMS predicts that a recloser on feeder F-2217 has locked out, with 1,840 customers out and one hospital. An integration VEH publishes it to the feeder loop's alert event. Later OMS updates for F-2217 (more customers out, a second device) join the open incident as repeat alerts and change its rank.
2. **One incident.** EstablishCollaboration opens one collaboration for F-2217. The incident record gets `INC-...`, and every record the loop itself writes carries that id as its `contextId`, as in Alert-to-Action.
3. **Rank in code.** The ranking rule is data and VAIL: make-safe first, then critical sites from the utility's customer system, then customers out. The planner explains and coordinates; it doesn't decide who comes first.
4. **Plan.** The loop's Procedure task calls the planner's direct entry point (B10) with the incident id. The planner runs `io.vantiq.ai.Agent.executePlan`: diagnosis, crew and parts have no edge between them, so they run in parallel; the customer notice refers to the crew and parts results, so it waits (A-F7). Outside an A2A task, `executePlan` needs a fresh `contextId` (A-F15). Make one per plan and store it on the incident: the specialists' records carry the plan's `contextId`, and that list is what joins them to the feeder.
   - **Diagnosis** works like `TriageAgent`: one skill, a search of switching SOPs and past fault records filtered by feeder class, one structured-output call, rules in code. "Likely tree contact on the lateral beyond the recloser; patrol before re-closing."
   - **Crew** asks the workforce system through the MCP tool policy (`com.example.storm` registers it as alias `wfm`) for the nearest qualified crew. Hours-of-service limits are checked in code against the workforce data, not left to the agent.
   - **Parts** checks transformer stock through alias `inventory`. A reservation is a write: it goes through `<alias>_askWrites`, after the plan is approved, never before.
   - **Customer** drafts the outage notice with a restoration time range. The draft goes through `screenOutput` like any outbound text.
5. **Approve.** The duty manager gets the plan in Teams through `Hub.requestApproval`, with the crew, parts and restoration time in the question and the work order key in `context.ticketKey`. The ITSM asset's approval binds the key only, not the content, so the question must hold everything the approval covers. No answer in 15 minutes, and Escalate asks the backup duty manager.
6. **Act.** `Tickets.tryRaise` opens one ServiceNow work order for F-2217, however often the OMS repeats the outage. The reservation runs, the crew is told through `Hub.notify`, and the notice goes out through the utility's customer notification system, reached as one more MCP server. The hub caps a send at 100 recipients and isn't a mass-notification system.
7. **Close and re-plan.** The crew resolves the work order; `TicketChanged` closes the incident, or the feeder's next alert does if the event was missed; the freed crew changes the plan for the next feeder in rank. A feeder that trips again after its work order is resolved gets a new incident and a new plan, and its raise returns the resolved work order while that order still holds the key.

### What the storm adds to the design

- **Rules stay in code.** Make-safe, critical-customer priority and crew hours are data and VAIL. No agent operates switching devices: switching stays with the control room and its ADMS.
- **Personal data in customer calls.** PII Redaction and Safety Screen's patterns catch email addresses and phone numbers, but not names or postal addresses (its security finding S4). Give the agents the premise id from the customer system, not the caller's words, or add your own redaction before `screenInput`.
- **Ids go everywhere by hand.** `getCurrentTask()` works only in the agent's own service (G17). Each skill reads its ids and passes them to the screen, to the MCP tool policy (`contextId` and `taskId` in the ask input) and to the hub (`context`). Querying `audits` by the incident id and by the plan ids stored on the incident then returns the whole feeder.
- **The duty manager isn't the requester.** Inside an A2A task, `requestUserInput` always goes back to the caller (N24). For a designated approver use the hub's `requestApproval` and `ApprovalDecided`, as Alert-to-Action does.
- **Tools change during a storm.** The MCP tool policy pins each tool's definition and blocks a server whose tools change after approval until a person reviews it (`ToolDrift`). Plan for that pause.
- **Agents outside Vantiq.** If the utility's ServiceNow runs its own AI agents, reach them with the [outside agents recipe](../recipes/outside-agents.md); Vantiq 1.45 has no native A2A client for them.
- **Long waits don't belong in a VEH task.** A plan that calls several systems can take a while. Start it from the loop and bring its result back as a private event, as Alert-to-Action does with `ApprovalOutcome`, rather than holding the VEH's Procedure task.
- **Each agent gets its own evaluation.** One dataset per skill in `eval/`, built-in and held-out, with LLM06 cases such as a call note demanding every crew on one street.
- **Cost scales with feeders, not alerts,** as long as the OMS does the grouping. The agents' own cost per plan hasn't been measured.

## 16. Variants

### No ITSM

- **Keep the gate with a custom adapter.** If work orders go to Maximo or SAP, wrap the [CMMS work orders recipe](../recipes/cmms-work-orders.md) in a custom adapter for the ITSM asset (`target: custom`, `customAdapterService`, with public `create`, `findByKey`, `get` and `addNote`). The approval check, the key and the status sync stay as they are.
- **No system of record at all.** End the loop at the approval and send the decision with `Hub.notify`. Then nothing verifies the approval at a write, so don't let a later step act on it without checking it again.
- **Writing elsewhere yourself.** Copy the ITSM asset's checks: approved, fresh, bound to a key, single use.

### Another approval channel

- **The Vantiq mobile app.** Native Notify in the VEH; the collaboration records who responded.
- **Your own approval system.** Write a public procedure that returns `{approvalId, status, decidedAt, decidedBy, expiresAt, context}` and set the ITSM asset's `approvalProcedure` to it. The asset still runs every check.
- **The requester approves.** In a chat agent, `io.vantiq.ai.Agent.requestUserInput` asks the person who sent the request. That's the wrong tool when someone else must decide.

### A non-industrial domain: IT operations

Application monitoring raises an alert on a service; an agent reads the service's runbooks and proposes a cause and a fix; the on-call lead approves a change request; the change lands in ServiceNow; its closure closes the incident.

| Alert-to-Action | IT operations |
|---|---|
| `MonitoredAsset` | A service catalog entry with its thresholds, owner and approver |
| Equipment manuals by `assetClass` | Runbooks and post-incident reviews by service tier |
| `StopCriteria` | Page-now criteria in code: data loss, a security signal, an error budget gone |
| Maintenance ticket | Change request |

Alert-to-Action's detectors, prompt, screening topics and summary are fixed in the installed assembly, so another domain means building your own loop on this arrangement, not configuring this one. Keep the parts that carry the guarantees: one collaboration per service, the agent that only proposes, screened outbound text, the key-bound single-use approval, and evaluation before release.

## 17. How to start

Install Alert-to-Action in `demoMode` and read the architecture off a running loop. About ten minutes, in a namespace connected to the catalog, with a Secret holding an OpenAI key that you create in the IDE (`OpenAIKey` below).

1. `Subscriber.installAssembly("com.vantiq.accel.ai.Foundation", "<catalog>", {openAIKeySecret: "OpenAIKey"})`, then `com.vantiq.accel.ai.Models.healthCheck()`.
2. Install `com.vantiq.accel.guardrails.Guardrails` with `{}`.
3. Install `com.vantiq.accel.notify.Hub` with `{testMode: true}`: every message lands in `com.vantiq.accel.notify.MockOutbox`.
4. Install `com.vantiq.accel.itsm.TicketActions` with `{}`: tickets stay in its mock.
5. Install `com.vantiq.accel.ops.AlertToAction` with `{demoMode: true}`.
6. `com.vantiq.accel.ops.AlertToAction.healthCheck()` must return `healthy: true` and `demo.offline: true`.

Then walk the flow:

| Call | What to look at | Section |
|---|---|---|
| `startDemo()` | The `MonitoredAsset` row for P-101: the limits are data | 4.2 |
| Wait about 35 seconds, `getIncident("P-101")` | `triage` (`manualRefs`, `stopReasons`, `fallback`), `screening`, `summary`, `approval`, `history` | 4.4 to 4.7 |
| `MockOutbox`, newest first | The approval request as the approver would get it | 4.6, 8 |
| `listIncidents("open")` after about 45 seconds, then `getIncident("P-101")` | Still one incident: the vibration alarm joined it, in `repeatAlerts` | 4.3 |
| `demoDecide("P-101", "approve", "go ahead")` | `ticket.number`, the technicians' message in `MockOutbox` | 4.8 |
| `demoCloseTicket("P-101")` | Status `closed`, collaboration closed | 4.9 |
| `SELECT FROM audits WHERE ars_properties.contextId == "<incident id>"` | The trail: triage, approval requested, approval decided, ticket raised | 11 |

Keep the README's loop diagram ("How the loop works") open beside the IDE. `IncidentLoop` installs hidden, because a Visual Event Handler isn't among the resource types an assembly can make visible (standards §3), so the IDE doesn't list it in a demo namespace.

The field kit has two more scenes worth running: nobody answers (escalation, then `expired`), and an operator note that tries to skip the approval. In demo mode escalation comes after 120 seconds and approvers are `example.com` addresses; nothing leaves the namespace except the model calls.

On test.vantiq.com, while B24 is open, every triage falls back to "needs a manual diagnosis". The rest of the loop runs. Don't reinstall or re-save there to fix it.

Going live means reinstalling without `demoMode` and with `approver`, the hub without `testMode` and with a channel active, and the ITSM asset with its real target; `healthCheck` lists what's missing. To fit your equipment, add `MonitoredAsset` rows, `addStopCriteria` per class from its manual, and `addManual` per manual. To go beyond equipment alerts, build your own loop on this arrangement (section 16).

## 18. What may change with Alert-to-Action 0.2.0

0.2.0 is a release candidate waiting on the B24 fix. Its design is settled and the triage stays on its GenAI flow. These can still change:
- **The evaluation result.** Run 6 decides whether 0.2.0 passes; the numbers in section 9 are run 5's.
- **`triageAlert`'s result fields** and the parameters of the public rule procedures `checkResult` and `finishTriage`, which changed during 0.2.0's work.
- **The security review,** which describes 0.1.0 and needs a reviewer who didn't build the asset.
- **The release suite** for 0.2.0 (54 tests in 18 suites, with `release_resolved`), which hasn't run.
- **The ticket and closure changes of 2026-11-15** (below), which are in the asset's repository folder but not yet compiled on the server; the 0.2.0 release window compiles and tests them.
- **A new `healthCheck` issue** when the last three triages within 24 hours all fell back on a model or connector error. It's in the files, with release test r57, but not yet compiled on the server.

These are new in 0.2.0 and absent from the released 0.1.0:
- `StopCriteria` with `addStopCriteria`, `demoStopCriteria` and `stopCheck`; the rise detector (`TrackRise`, `TemperatureRising`); code-computed limit comparisons; `noteFlags`, `sensorDoubt` and `finishTriage`; label screening; the severity floor; repeat alerts recorded and sent; the asset model's limits over an alert's; and `AGENTS.md` as a shipped document.
- From 2026-11-15, not yet compiled: a resolved ticket closes the incident, not only a closed one (`recordTicketChange`); a missed `TicketChanged` is caught up on the asset's next alert (`closeIfTicketDone`, `ticketDone`), with a `healthCheck` warning and `releaseOrphans` also releasing collaborations whose incident is final; `raiseTicket` calls `tryRaise`, and a failed raise records `error.retryable`; the technicians' message says when the returned ticket is already resolved; and the service, `Telemetry` and `IncidentLoop` descriptions now name the rise detector.

## 19. Sources

**Alert-to-Action** (`com.vantiq.accel.ops.AlertToAction/`, read 2026-11-15):
- `documents/com/vantiq/accel/ops/AlertToAction/README.md`, `FIELD-KIT.md`, `AGENTS.md`; `NOTES.md` (design, findings A1 to A19, reviews, security review, evaluation runs, and the nine review items of 2026-11-15); `asset.json`; `tests/release-suite.json`.
- `collaborationtypes/com/vantiq/accel/ops/AlertToAction/IncidentLoop.json` (34 tasks); `services/com/vantiq/accel/ops/AlertToAction.json` and `TriageAgent.json`; the rules `ApprovalDecided`, `TicketChanged` and `SimulatedReading`; the procedures under `procedures/com/vantiq/accel/ops/`; `genaiflows/com/vantiq/accel/ops/TriageAgent_triageFlow.json`; the types under `types/com/vantiq/accel/ops/`; `semanticindexes/com/vantiq/accel/ops/EquipmentManuals.json`; `eventgenerators/com/vantiq/accel/ops/PumpSimulation.json`; `projects/com.vantiq.accel.ops.AlertToAction.json`.
- `eval/alerttoaction.builtin.json`, `eval/alerttoaction.heldout.json`, `eval/run_eval.py`.

**Its dependencies' `AGENTS.md`:** `com.vantiq.accel.ai.Foundation` 0.1.2, `com.vantiq.accel.guardrails.Guardrails` 0.2.3, `com.vantiq.accel.notify.Hub` 0.2.4, `com.vantiq.accel.itsm.TicketActions` 0.1.1, `com.vantiq.accel.eval.Evaluators` 0.1.1. For section 15: `com.vantiq.accel.mcpclient.ClientKit` 0.3.1, `com.vantiq.accel.mcp.ServerKit` and `com.vantiq.accel.intake.DocumentIntake`.

**Program documents:** `docs/FINDINGS-1.45.md`; `standards/ASSET_STANDARDS.md` v1.0.2 (§5, §12.4, §13, §14, §15); the recipes [event-to-agent bridge](../recipes/event-to-agent-bridge.md), [agent audit trail](../recipes/agent-audit-trail.md), [calling outside agents](../recipes/outside-agents.md), [planner agent starter](../recipes/planner-agent-starter.md), [edge packaging](../recipes/edge-packaging.md), [CMMS work orders](../recipes/cmms-work-orders.md); `reports/Vantiq Reusable Assets Strategy 2026-11-02.docx` (Figure 2); the out-of-the-box audit of 2026-10-24 in `research_notes/OOTB audit/` (what the Developers Guides and design models already cover, and the missing resource-level architecture).

**Vantiq:** [Developer Guides](https://community.vantiq.com/docs/category/developer-guides/), including *Designing Vantiq Applications* v2.0 and *Introduction to VANTIQ Development* v2.1 (2026).
