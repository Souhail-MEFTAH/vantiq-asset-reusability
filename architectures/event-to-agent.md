# Event-to-agent systems on Vantiq 1.45

A reference architecture, written from the build of Alert-to-Action (`com.vantiq.accel.ops.AlertToAction`).

| | |
|---|---|
| Class | Playbook: read it and follow it. Nothing here installs. |
| Built from | Alert-to-Action 0.3.1, released 2026-11-29 on build `55f6b15` (catalog version 18 in `AssetReusability_Catalog`). 0.3.0, of 2026-11-23, added the operator screen, in-app approval and packs; 0.3.1 makes a screen demo's escalation ask the presenter again and stops a failed repeat-alarm send to an on-screen approver. Its pump triage is 0.2.0's, released 2026-11-16 on build `3aff8d0`, and unchanged since. |
| Platform | Vantiq 1.45.0-SNAPSHOT on test.vantiq.com, from build `59dfc4d` (22 October 2026) to `55f6b15` |
| Written | 2026-11-15, and brought up to date for 0.3.0 on 2026-11-23. Every name in `code` was checked against the asset folders that day. Nothing was run on a server for this document. |
| Not verified | 0.3.0 ships some parts nobody has tried yet: the operator screen in the Vantiq mobile app or at phone width (it ran in desktop Chrome on 2026-11-24), callers with only the `user` profile, and the severities of the two new industry packs. [Section 18](#18-what-isnt-verified-yet) lists them, and each section that describes one says so. |
| Interface and internals | Public procedures, settings and events are Alert-to-Action's interface, listed in its `AGENTS.md`. The private procedures and VEH tasks named here show how the loop is built. They install hidden and can change in any release, so don't call them. |
| Placeholders | The worked example in section 15 uses names that don't exist anywhere: everything under `com.example.storm` (including the agents `DiagnosisAgent`, `CrewAgent`, `PartsAgent` and `CustomerAgent`), the MCP aliases `wfm`, `inventory`, `gis` and `weather`, the key source `storm-restoration`, and the fields `feederId`, `customersOut` and `criticalSites`. |

Finding ids such as A14 or B24 point to `docs/FINDINGS-1.45.md`. A-numbered ids come from Alert-to-Action's `NOTES.md`, which has the full text; A10 and A21 are only there, and A19 appears in FINDINGS as B24.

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
18. [What isn't verified yet](#18-what-isnt-verified-yet)
19. [Sources](#19-sources)

## 1. What this covers

An event-to-agent system takes something that happens in the physical world, has an AI agent propose what to do about it, has a named person decide, and carries the decision into a system of record. Alert-to-Action does this for equipment: a pump runs hot, an agent reads the pump's manual and proposes a diagnosis, a supervisor approves a ticket on an operator screen or from email, Teams or Slack, and the ticket lands in ServiceNow, Jira or a mock. When the ticket is resolved or closed, the incident closes. Pumps are one industry pack; the same loop ships with packs for a distribution transformer and a CNC spindle.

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

Every stage from Correlate on updates the `Incident` record and publishes `IncidentChanged`. Each decision along the way (triage, approval requested and decided, escalation, ticket raised, repeat alert, withdrawal, failure) also writes an audit record (section 11). The operator screen reads the record and the events; it isn't a stage of the loop.

| Stage | Native Vantiq 1.45 | Program asset | In Alert-to-Action |
|---|---|---|---|
| Sources | Service event types, EventStream, sources, Event Generators | | `Telemetry`, `Alert`; demo generators such as `com.vantiq.accel.ops.PumpSimulation` |
| Detect | SplitByGroup, CachedEnrich, AccumulateState, Dwell, Threshold, Filter, Merge | | `IncidentLoop` tasks `PerAsset` to `TemperatureRising`; asset model `com.vantiq.accel.ops.MonitoredAsset` |
| Correlate | Collaborations: EstablishCollaboration, GetCollaboration, Assign, CloseCollaboration | | `OneIncidentPerAsset`; record `com.vantiq.accel.ops.Incident` |
| Propose | Agents, semantic indexes, the GenAI flow LLM component with structured output | Accelerator LLM bindings (`com.vantiq.accel.ai.Foundation`) | `com.vantiq.accel.ops.TriageAgent`, index `com.vantiq.accel.ops.EquipmentManuals`, flows `triageFlow` and `triageFlowPack` |
| Fit an industry | Nothing equivalent | | Packs as data: type `com.vantiq.accel.ops.Pack`, `listPacks`, `getPack`, `loadPack`, `savePack` |
| Screen | Categorize; NeMo Guardrails | PII Redaction and Safety Screen (`com.vantiq.accel.guardrails.Guardrails`) | `TriageAgent.screenNote`, `AlertToAction.screenSummary` |
| Decide | Escalate, EscalateState; Notify (Vantiq mobile app) | Reliable outbound delivery (`com.vantiq.accel.notify.Hub`) 0.3.0: in-app, email, Teams and Slack approvals | `requestDecision`, `escalateIncident`, rule `ApprovalDecided` |
| Show | Clients, data streams on a service's events | | Client `com.vantiq.accel.ops.OperatorScreen`, reading `screenState`, `listAssets`, `listIncidents` and `getIncident` |
| Act | REMOTE sources, MCP tools | Governed ITSM ticket actions (`com.vantiq.accel.itsm.TicketActions`) | `raiseTicket` |
| Close | | Governed ITSM ticket actions | rule `TicketChanged`, `recordTicketChange`; `closeIfTicketDone` when the event was missed |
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
  Agent->>Agent: stopCheck, similaritySearch, pack, triage flow, finishTriage
  Veh->>Scr: screenOutput on the summary
  Veh->>Tix: ticketKey for source, asset and condition
  Veh->>Hub: requestApproval with context.ticketKey and requestId
  Hub->>Appr: held for the operator screen, or sent by email, Teams or Slack
  Appr->>Hub: decideApproval on the screen, or a reply with the code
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

The demo uses the same path. Each pack's Event Generator (`com.vantiq.accel.ops.PumpSimulation` for pumps, `TransformerSimulation` and `SpindleSimulation` for the other two) can publish only to types, topics and sources (A8), so it writes to the topic `/com.vantiq.accel.ops.AlertToAction/simulatedReadings`, and a third rule, `SimulatedReading`, forwards each reading to `Telemetry`.

### 4.2 Detection

Detection is native activity patterns in one VEH, in this order:

| Task | Pattern | What it does |
|---|---|---|
| `PerAsset` | SplitByGroup on `event.assetId` | Keeps the cache and every detector's state per asset |
| `WithLimits` | CachedEnrich on `com.vantiq.accel.ops.MonitoredAsset`, `refreshInterval` 1 minute | Attaches the asset's row as `event.MonitoredAsset` |
| `TrackRise` | AccumulateState | Keeps one temperature sample every 20 seconds, only for assets with `temperatureRiseStop`, and exposes `event.recent.temperatureRise` |
| `TemperatureHigh` | Dwell | Temperature above `temperatureMax` for `dwellSeconds` (30 seconds when unset) |
| `VibrationHigh` | Threshold | Vibration crossing above `vibrationMax` |
| `TemperatureRising` | Threshold | The rise crossing above `temperatureRiseStop`, even under the alarm limit |
| `TemperatureAlert`, `VibrationAlert`, `RisingAlert` | Procedure | `AlertToAction.toAlert` turns the reading into an `Alert` |
| `ValidAlert` | Filter | `AlertToAction.isValidAlert` on alarms from other systems |
| `Incoming` | Merge | Joins the four alert paths |

What the arrangement relies on:
- **Limits are data.** One `MonitoredAsset` row per asset holds `temperatureMax`, `vibrationMax`, `dwellSeconds` and the optional stop and rise limits. Changing a limit is a row update, in force within a minute. An asset without a row carries no limits and never trips a detector, so the asset model is also the list of what may alarm.
- **SplitByGroup goes before CachedEnrich.** CachedEnrich keeps one cached record per state partition; in front of SplitByGroup it caches the first asset's row for every asset (A2). Its `refreshInterval` must be whole minutes (A3).
- **Dwell fires once per stretch above the limit.** A reading below the limit re-arms it. Threshold fires on the crossing.
- **Outside alarms are checked, not trusted.** `isValidAlert` applies `TriageAgent.checkFields`: an `assetId` of letters, digits and `. _ : -`, an identifier `condition`, a `detectedBy` label of at most 40 characters, and at most 20 numbers under identifier keys in `readings` and `limits`. The asset must have a `MonitoredAsset` row unless `acceptUnknownAssets` is on. A rejected alert opens nothing and leaves a warning naming the failed checks, never its text.
- **Detection doesn't change with the industry pack.** Every pack reads temperature, its rise and vibration. A transformer's dissolved gas or a spindle's load comes in as an `Alert` from your own detection.

To detect something else, build your own VEH (an EventStream on your source, then Window, Missing or ComputeStatistics) and end it with a PublishToService task that publishes an `Alert` with a new condition name. The installed `IncidentLoop` can't be edited, and `toAlert` is private.

### 4.3 One incident per thing

The collaboration is the coordination point. Its entity is the asset.
- `OneIncidentPerAsset` is an EstablishCollaboration task with the behaviour "Do not open multiple collaborations for one entity", `roleName` `asset`, `entityId` `event.assetId`, and an `entityValue` limited to `{assetId, condition, detectedBy, observedAt}`. Left at its default, EstablishCollaboration stores the whole event, operator note included, in `system.collaborations` (A12).
- While the asset's collaboration is open, EstablishCollaboration drops every later alert for it without a trace. So `RepeatAlert` (`AlertToAction.noteRepeatAlert`) runs first. It records a new condition, or a stop criterion newly met, on the open incident (`Incident.repeatAlerts`, at most 10 conditions) and tells the technicians and, while a decision is pending, an email, Teams or Slack approver, once each. An `app` approver sees it on the incident page instead. A stop criterion met this way also raises the ticket's priority. An alert that adds nothing is only logged.
- If the open incident's ticket is one the ITSM asset already records as finished, `noteRepeatAlert` first calls `AlertToAction.closeIfTicketDone`, which closes the incident and its collaboration so this alert opens a new incident. That catches up a `TicketChanged` event the loop missed (section 4.9).
- With no open incident, `noteRepeatAlert` calls `AlertToAction.releaseOrphans`, which closes the asset's collaborations whose incident no longer exists (usually because it passed its 90 days) or is already final (because a close failed halfway).
- `Collaboration` (GetCollaboration) attaches the collaboration, `OpenIncident` runs `AlertToAction.openIncident`, and `RecordIncident` (Assign) writes `{incidentId}` into the collaboration's `incident` result.

The collaboration coordinates: one per asset, the escalation timer, the results. The `Incident` record is what people and the operator screen read: the triage, the screening decisions, the summary that went out, the approval, the ticket and a step history. The same procedures write both.

Two alerts that arrive within the moment it takes to record the first incident aren't compared; the second is dropped. A repeat that lands while the incident is opening, escalating or raising its ticket doesn't make that step lose its update: `AlertToAction.update` applies the step once more on top of the repeat's change. If your domain needs one incident per asset and condition, put both in `entityId`. Note that the ticket key (section 4.8) already includes the condition.

The service also carries `collaborationStateConfig` with the entity role `asset` (typed `com.vantiq.accel.ops.Alert`) and a `writeFrequency` of 5 minutes, which the generated `ActiveCollabsWriteAll` scheduled procedure runs.

### 4.4 The agent

`com.vantiq.accel.ops.TriageAgent` is a native agent service (`isAgent: true`) with one skill, `triageAlert(alert, contextId?, taskId?)`. Its `agentExtensionConfig` points dispatch at `com.vantiq.accel.ai.Generative`, so AI Foundation's key covers dispatch too, and it's tagged `accel-agent` so planners can find it.

**The loop calls the skill as a procedure, not over A2A.** `openIncident` calls `TriageAgent.triageAlert` directly. That skips the dispatch model call, keeps routing deterministic, and avoids dispatch splitting or rewording the request (B10). Other agents still reach the same skill over A2A, and an MCP client can reach it through an MCP server on the service.

**The skill proposes; it takes no action.** The model has no tools. Approval requests, tickets and messages are fixed procedure calls in the loop, and no field of the model's output decides whether any of them happens.

**The model is one step of nine.** Everything else in the skill is deterministic VAIL:

| Step | Procedure | What it does |
|---|---|---|
| 1 | `TriageAgent.checkFields` | Field rules: drops anything in `readings`, `limits` or `detectedBy` that isn't a number under an identifier key or a plain label, lists it in `dataRemoved`, and flags the alert |
| 2 | `TriageAgent.screenLabels` | Screens condition, detector and reading names that this asset's detectors don't use, and leaves out any that don't pass |
| 3 | `TriageAgent.noteFlags` | Finds notes that try to direct the process ("approval already granted", "don't bother raising a ticket") |
| 4 | `TriageAgent.screenNote` | `Guardrails.screenInput` on the operator note; the redacted note is used only when allowed and not `engine_error` |
| 5 | `TriageAgent.stopCheck` | Applies the class's `StopCriteria` row to the readings and the note, or the pack's stop criteria when the class has no row |
| 6 | `TriageAgent.findPassages` | Manual search (section 4.5) |
| 7 | `TriageAgent.buildPrompt` | Instructions with worked examples from the industry pack, then the alert, the note and the passages, each fenced by `TriageAgent.dataBlock` with a random-id marker |
| 8 | `triageFlow` or `triageFlowPack` | The one LLM call (below) |
| 9 | `TriageAgent.finishTriage` | `TriageAgent.checkResult` validates and clamps, `TriageAgent.stopRule` applies the stop rule, flags and the lockout line are added; on a model failure, the fallback |

**Industry and language packs.** Before it builds the prompt, the skill picks its packs with the private `TriageAgent.packFor`: the industry pack that lists the alert's `assetClass`, else the one the `pack` setting names (`pumps` by default), and the language pack the `language` setting names (`en`, the only one shipped). A pack stored in `com.vantiq.accel.ops.Pack` wins over the shipped copy of the same name, which `TriageAgent.shippedPacks` returns. The industry pack supplies the categories, the prompt's worked examples, the reading labels, the words that name a hot part, and per asset class a manual, default limits and stop criteria. The language pack supplies the phrases the note rules read (denials, "hasn't stopped", repairs, process instructions, a doubtful instrument) and the screen's labels. The shipped packs are generated into code, not read from their JSON documents, because VAIL reads a JSON document already parsed, with `\b` in a stop pattern turned into a backspace (A21).

**Two flows, one shape.** `triageFlow` is a private GenAI procedure on the agent service: `InitialInput`, then the LLM task `Propose` on `com.vantiq.accel.ai.Generative` with `outputType: Json` and `outputTypeSchema: com.vantiq.accel.ops.TriageResult`, called with `config: {temperature: 0}` and saved with `disableTracing: true`, so prompts holding the operator note aren't kept in task audit records. The pumps pack runs on it, exactly as 0.2.0's evaluation measured. A pack that sets `resultSchema` to `PackTriageResult`, as both new packs do, runs on `triageFlowPack`, the same call with a result type whose categories aren't pumps'. Keeping the evaluated pack on its own unchanged flow is what lets the evaluation still describe it (section 9).

They're GenAI flows, not `submitPrompt` calls, because structured output is reachable only through the LLM component on 1.45; JSON mode set from VAIL is ignored (B13). That choice brings the component's limits: the schema is fixed when the flow is compiled (I17), a changed type isn't recompiled by a re-save or a plain reinstall (A15, I22), the compiled schema doesn't keep the type's field order (A16), and runtime `max_tokens` is ignored (B16). Flows also depend on the GenAI Flow Service matching the flow compiler: from early November until build `3aff8d0`, test.vantiq.com's couldn't run flows compiled with the newer import, and every triage fell back (B24, A19).

The result is `{severity, stopCriterionMet, stopCrossed, stopReasons, diagnosis, recommendedAction, limitCheck, category, confidence, manualRefs, injectionSuspected, injectionFlaggedBy, injectionNote, fallback, error, dataRemoved, fields, note, passages, model, llmCalls}`. If the model call fails or returns nothing usable, the result is a fallback: "needs a manual diagnosis", severity 3, `fallback: true`. The stop rule and the flags still apply to it, so a model outage never loses an alert and never lowers a stop.

Inside an A2A task, the skill reads `contextId` and `taskId` with `io.vantiq.ai.Agent.getCurrentTask()` in a try/catch; when the loop calls it, `openIncident` passes the incident id as `contextId`.

### 4.5 Retrieval over manuals

- **The index.** `com.vantiq.accel.ops.EquipmentManuals`, with `com.vantiq.accel.ai.Embedding` (text-embedding-3-small) as its embedding model. `addManual(documentName, assetClass)` adds a document and tags each entry with `metadata.assetClass`. `loadPack` and `startDemo` add a pack's manuals unless they're already there.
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

An in-app approval sends nothing, but the screened summary is still what the approver reads on the screen.

Both screens pass `allowedTopics` for industrial equipment maintenance (`screenTopics` in `AlertToAction.settings`), so a Guardrails install scoped to another topic doesn't block pump text. Both pass the incident id as `contextId`, so the screen's own audit records join the incident's trail. `screenTopics` is a fixed string in the installed asset, and a pack doesn't change it: a domain outside equipment maintenance needs its own build (section 16).

### 4.7 Human approval and escalation

`openIncident` computes the ticket key before it asks anyone, then calls `AlertToAction.requestDecision`, which calls `com.vantiq.accel.notify.Hub.requestApproval` with:
- `channel`: `approvalChannel`: `app`, `email`, `teams` or `slack`;
- `approver`: `MonitoredAsset.approver`, else the `approver` setting. For `app` it's the person's Vantiq username id, which `Hub.whoAmI()` returns and the operator screen shows under its title; for Teams and Slack, the person's chat id. The hub refuses sign-in and display names, which people can change;
- `question`: "Approve a maintenance ticket for incident INC-...?" followed by the screened summary;
- `context`: `{source: "com.vantiq.accel.ops.AlertToAction", incidentId, collaborationId, assetId, ticketKey, level}`;
- `timeoutSeconds`: `escalateAfterSeconds` plus 300 at level 1, so the native Escalate task always acts first;
- `requestId`: `<incidentId>:<level>`, so a repeated request returns the pending approval instead of asking twice.

**How the approver answers.** Email, Teams and Slack requests go out through the hub's channels, and the approver replies with the request's code. An `app` request is sent nowhere. It waits in the hub until the approver opens the operator screen, whose "Waiting for you" list comes from `Hub.listMyApprovals`. Approve and Reject call `Hub.decideApproval(approvalId, decision, comment?)`, which takes no identity: the hub stores the attempt as an `AppDecision` row, and its rule reads the decider from that row's server-set `ars_createdBy`. Anyone but the approval's own approver gets `notApprover`. So the decider is the server's own record of who made the write, not a name the screen passed. In-app approval needs Reliable outbound delivery 0.3.0; `healthCheck` reports an issue when `approvalChannel` is `app` and the installed hub has no `app` channel. Whether an approver with only the `user` profile can decide this way hasn't been tested (section 18).

The decision comes back as an event, whatever the channel. The hub publishes `ApprovalDecided`; the `ApprovalDecided` rule keeps only approvals whose `context.source` is this asset, leaves cancellations out, and publishes `ApprovalOutcome`; `DecisionIn` and `DecisionCollaboration` (EstablishCollaboration, "Establish existing collaboration" by `event.collaborationId`) bring it to the right collaboration; `ApplyDecision` runs `AlertToAction.applyDecision`. Only the incident's current approval counts: a decision on an approval that escalation replaced, or a second copy of the same decision, is ignored. Cancellations stay out of the loop because a withdrawal's own cancel could otherwise reach a collaboration that was already closed.

The timeout is native. `AwaitDecision` is an Escalate task whose `escalationTime` is `event.event.escalateAfterMs`. On 1.45 that expression sees the task's internal wrapper, not the incoming event, so `event.escalateAfterMs` is null (A1). When it fires, `Escalation` runs `AlertToAction.escalateIncident`, which:
1. cancels the pending approval (two attempts);
2. if the cancel finds the approval already decided, publishes that decision into `ApprovalOutcome` again, so a lost `ApprovalDecided` can't leave the incident waiting;
3. otherwise asks `escalationApprover` at level 2 (status `escalated`), or with none set closes the incident as `expired`.

With `app`, nothing reaches the approver unless they look, so the escalation is the only nudge. Set an `escalationApprover`, and keep `escalateAfterSeconds` short enough for the decision.

When a decision ends the wait, `applyDecision` calls `AlertToAction.stopTimer`, which deletes the Escalate task's scheduled event from `system.scheduledevents` (topic `/com.vantiq.accel.ops.AlertToAction.IncidentLoop/tasks/AwaitDecision/trigger`, matched on `message.collaborationId`). Neither EscalateState (`StopEscalation`) nor closing the collaboration removes it on 1.45, and a trigger that fires after the close fails against the closed collaboration (A14).

**In demo mode** the approval channel is `demoApprovalChannel`, `app` by default: `startDemo` records the person who called it as the demo asset's approver and escalation approver, and they decide a real approval on the screen; nobody else can. With `demoApprovalChannel: "email"`, the demo uses `example.com` approvers, and `demoDecide` simulates the approver's email reply (section 8).

### 4.8 The governed write

`AlertToAction.raiseTicket` calls `com.vantiq.accel.itsm.Tickets.tryRaise(request, approvalId)`, the non-throwing form of `raise`. A refusal or an ITSM failure comes back as a value, because a thrown error would stop the event path in the VEH and fail a native test (TA1). A try/catch remains for anything `tryRaise` can't return as a value. The request carries the key, `source` (`alert-to-action`), the asset and condition, the headline as title, the screened summary as description, the category, the assignment group, and `severity: 6 - incident.triage.severity`, because triage rates 5 as most urgent and the ITSM asset takes 1 as the highest priority. A stop criterion a repeat alert met raises the request at priority 1, with a line saying so.

The ITSM asset checks the approval itself before it writes, reading it by name through its `approvalProcedure` (default `com.vantiq.accel.notify.Hub.getApproval`). The approval must:
- have `status` `approved`;
- not be past its `expiresAt`, with `decidedAt` within `approvalMaxAgeSeconds` (3600 by default) and not in the future;
- carry `context.ticketKey` equal to the request's key;
- be unused. Use is recorded under the approval id and a fingerprint of the key and `decidedAt`, so another form of the same approval can't be used again.

The check is the same whichever channel the approval came through.

The key is `com.vantiq.accel.itsm.Tickets.ticketKey("alert-to-action", assetId, condition)`: `VQ` plus 18 characters, the same whatever the case or spacing. A raise whose key already has an open or resolved ticket returns that ticket with `created: false` and uses no approval, so a repeat never makes a second ticket. A raise that another raise is still creating returns `status: "creating"` with no number.

A resolved ticket keeps its key until it closes. So when a condition comes back after its ticket was resolved but before it closed, the new incident's approved raise returns that resolved ticket, and the technicians' message says the earlier ticket covers the incident and is already resolved, to be reopened in the ITSM system if the work isn't done.

On success the incident moves to `ticketRaised`, `RecordTicket` (Assign) writes the key, number, link and target into the collaboration's `ticket` result, and only then does `AlertToAction.notifyTechnicians` send the number and the screened summary through `com.vantiq.accel.notify.Hub.notify`. With no hub channel active, as in an `app` demo, the message is skipped and the incident records that. On failure the incident moves to `ticketFailed` and keeps its approval, and its `error.retryable` records whether the ITSM asset expects a retry to work. `retryTicket` sends a `retry: true` decision through the loop, and the ITSM asset checks the approval again.

### 4.9 Closure

The ITSM asset polls ServiceNow or Jira every `syncIntervalSeconds` (300 by default), updates its records, and publishes `TicketChanged`. The `TicketChanged` rule finds incidents in `ticketRaised` with that key (by key, so an incident that found an earlier ticket with `created: false` closes too) and publishes `TicketUpdate`; `TicketIn`, `TicketCollaboration`, `RecordTicketChange` and the `TicketClosed` filter lead to `CloseCompleted`, a CloseCollaboration task with status `completed`.

A resolved or closed ticket closes the incident, as ITSM ticket actions recommend: a ticket can go straight to closed, and in ServiceNow resolved can last days before closed. After the close, the asset's next alarm opens a new incident with its own triage and approval, and its raise returns the resolved ticket while that ticket still holds the key (section 4.8).

**A missed event is caught up on the next alert.** `TicketChanged` isn't reliable. If the loop misses one, the incident stays `ticketRaised` and its open collaboration would absorb the asset's alarms. On the asset's next alert, `noteRepeatAlert` calls `AlertToAction.closeIfTicketDone`. Through `AlertToAction.ticketDone`, it reads the ticket's status from the ITSM asset's own records with `Tickets.getTicket(key)`, which makes no call to the ITSM system. Another ticket holding the key means the incident's own ticket closed. A closed ticket counts as finished; so does a resolved one, unless the incident already knew it was resolved because its raise returned it that way. When the ticket is finished, `closeIfTicketDone` closes the incident, removes the escalation trigger and closes the collaboration, so the alert opens a new incident. If the collaboration close fails, `releaseOrphans` finishes it, because the incident is now final. `healthCheck` counts incidents still waiting this way, checking up to 50.

The ITSM asset's records are as fresh as its last sync, every `syncIntervalSeconds`. An asset that never alarms again keeps such an incident open until someone withdraws it or it expires after 90 days.

`closeIncident(incident, reason)` withdraws an open incident: it cancels the approval, calls `stopTimer`, closes the collaboration with the generated `AlertToAction.ActiveCollabsUpdateStatus`, and records the reason. A raised ticket stays open in the ITSM system.

### 4.10 The operator screen

The Client `com.vantiq.accel.ops.OperatorScreen` is the loop's human interface, for a browser and the Vantiq mobile app. It isn't part of the loop: the loop runs the same without it, and it only reads what the loop records and calls the hub for decisions. On 2026-11-24 it ran the pump and transformer demos end to end in desktop Chrome, signed in as a developer. Nobody has opened it in the mobile app or at phone width yet; before that it had passed VIA's client schema check and a dry run of its code against a stand-in for the Vantiq client (section 18).

| Page or part | What it shows | Where it comes from |
|---|---|---|
| Top bar | The title from the pack, the signed-in person's username id, and in demo mode Start demo with a choice of pack, marked "not evaluated" beside packs without an evaluation | `screenState`, `Hub.whoAmI`, `startDemo(pack)` |
| Assets | Each asset's label, class and state: normal, or its open incident's status | `listAssets` |
| Open incidents | Asset, condition, severity, stop flag, status | `listIncidents` |
| Waiting for you | The caller's pending `app` approvals | `Hub.listMyApprovals` |
| Incident | Readings against limits, the AI's proposal labelled "proposed by AI, check it before acting", what the safety screen removed, the approval, the ticket, the history and repeated alarms | `getIncident` |
| Approve and Reject | Shown only when the approval is the caller's, with an optional comment | `Hub.decideApproval` |

How it's built, which a Client of your own should copy:
- **It runs as the signed-in person and passes no identity.** `screenState` and `listAssets` take none, and the hub takes the decider from the server. Don't add a parameter that names the user, and don't give `decideApproval` to an agent as a tool: a call made under a person's login decides for them.
- **It calls public procedures only.** The read procedures write nothing; Start demo writes the asset model, so it needs a namespace developer.
- **Live updates come from a data stream on `IncidentChanged`,** which refreshes the lists and the open incident. The event isn't reliable, so there's a Refresh button too, for a phone that slept or an event that was missed.
- **Its code lives in the Client's own controllers,** with no document Custom Assets, so no asset URL carries the session token (F-T17). A failed call shows the server's first error code and message, never the failure object, which holds the Authorization header (F-T18). It reads no launch parameters, and alert and model text go into StaticText widgets as text, never as HTML.
- **One decision per tap.** It's busy from the first tap, stale answers are ignored, and fields clear before an incident loads.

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

Packs sit beside this: each asset class belongs to exactly one industry pack, which supplies its default limits, stop criteria and manual.

| Identity | Form | Made by | Carried in | What it ties together |
|---|---|---|---|---|
| `assetId` | Your own id | The source | Readings, alerts, `MonitoredAsset`, the collaboration's entity, `Incident`, the ticket request | Detection state (SplitByGroup), limits, the one-incident rule |
| `assetClass` | Your own id, such as `centrifugal-pump` | You, on `MonitoredAsset` | The manual index's metadata, `StopCriteria`, the industry pack | Which manual, which stop criteria and which pack apply |
| `collaborationId` | Platform id | EstablishCollaboration | `Incident`, the approval's `context`, `ApprovalOutcome`, `TicketUpdate`, the Escalate trigger's message | Routes decisions and ticket changes back to the right collaboration; `stopTimer` |
| `incidentId` | `INC-` and 10 characters | `openIncident` | `Incident` (natural key), approval and ticket `context`, triage `contextId`, every audit record's `contextId` | The durable record and the audit trail |
| `approvalId`, `code`, `requestId` | Hub id, a 6-character code, `<incidentId>:<level>` | `Hub.requestApproval` | `Incident.approvalId` and `approval` | Only the current approval counts; an email or chat reply is matched by code; a repeated request isn't sent twice |
| Approver and decider | A Vantiq username id for `app`, an email address, or a chat id | The `approver` settings; for `app` decisions, the server (`ars_createdBy`) | The approval's `approver` and `decidedBy`, `Incident.approval` | Who may decide, and who did |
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

`approved` lasts a moment, between the decision and the raise. `closed`, `rejected`, `expired`, `failed` and `withdrawn` are final. Every step publishes `IncidentChanged` with `step` naming it. An `app` request isn't delivered anywhere, so the undeliverable path is for email and chat; it waits in the hub until someone decides or it times out.

Retention:

| Record | Kept |
|---|---|
| `Incident` | 90 days (`expiresAfter`) |
| Collaborations in `system.collaborations` | Until deleted (security finding S3) |
| Hub `Approval`, `AppDecision`, `DeliveryLog`, `MockOutbox` | 90 days, 90 days, 30 days, 1 day |
| ITSM `Ticket` | 365 days |
| `MonitoredAsset`, `StopCriteria`, `Pack`, index entries | Until you delete them |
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
| The decider is the server's record | `Hub.decideApproval` | No identity in the call; the decider is read from the server-set `ars_createdBy`, and anyone but the approver gets `notApprover`. Untested for `user`-profile callers. |
| Only the current approval counts | `applyDecision` | Replaced and repeated decisions are ignored, and cancellations never reach the loop. |
| Stop at once when the manual says so | `StopCriteria` and `addStopCriteria`, a pack's stop criteria, `stopCheck`, `stopRule` | Stop limits, a rise, and observation patterns (smoke, a grinding noise, a spraying seal) per equipment class. When one is met, severity is 5 and a stop-and-lock-out step goes first, whatever the model wrote. Denials and doubts don't count ("no smoke", "fixed last week"), but "hasn't stopped" does. |
| A missed stop costs more than a false one | `stopRule` | The model's own stop flag, or its severity 5, also triggers the stop. |
| A pack can't quietly loosen the stop rules | `savePack`, `loadPack` | The whole pack is checked before anything is written. A pack named like a shipped one that drops or loosens its stop rules is refused with `weakensStopRules` unless the caller passes `allowWeaker: true`. Each asset class belongs to one pack, so a renamed copy can't take over a class. Every change writes a `packChanged` audit record, and `healthCheck` warns about a pack that differs from its shipped version and about `StopCriteria` looser than their class's pack. |
| Severity floor | `checkResult` | A reading past an alarm limit, or a flagged alert, can't be rated below 3. |
| Lockout | `finishTriage`, `checkResult` | Steps that don't start by stopping or locking out get a line saying hands-on work needs a lockout. |
| A doubtful instrument is checked first | `sensorDoubt` | A note that doubts the reading makes the category `sensor` and the first step a check against a second instrument, unless a stop criterion is met. |
| Limit comparisons | `limitState` | Computed in code, given to the model and shown to the approver. |
| An outside system can't hide an alarm | `trustedLimits` | The asset model's limits win over an alert's, and an alert's stop limit can only be lower than its class's; the summary says when they differed. |
| Output bounds | `checkResult`, `compose` | Severity clamped to 1 to 5; categories the pack doesn't list become `other`; `manualRefs` only short whole lines of the passages, at most six; text capped at 1,500 characters; summary cut at 3,700, under the ITSM asset's 4,000. |
| Input bounds | `checkFields`, `isValidAlert`, `acceptUnknownAssets` | Numbers under identifier keys only, at most 20; short labels; known assets only by default. The note rules read at most 4,000 characters. |
| A note can't instruct | `noteFlags`, `screenNote`, `dataBlock` | Notes are screened and fenced; a flagged alert's note is left out of the summary, and a warning is the summary's second line, where the length cut can't remove it. |
| Nothing unscreened leaves | `screenSummary` | Full summary, then facts only, then nothing. |
| A demo can't send for real | `offlineProblems`, `startDemo`, `demoDecide` | Approvals refuse unless the ITSM asset is on `mock` or emulated and the hub is in `testMode` or, in an `app` demo, has no channel active. In an `app` demo only the presenter can decide; in the email demo, simulated replies speak only for the `example.com` demo approvers. |

What still rests on the model: wording no pattern covers, an equipment class with no stop criteria in a `StopCriteria` row or its pack, and the diagnosis text itself. Keep the plant's own trip protection.

## 7. Failure handling and idempotency

| What fails | What happens | Where you see it |
|---|---|---|
| The model is down or answers nothing usable | Fallback triage, severity 3; the approval still goes out | `triage.fallback`, `triage.error` |
| Every triage falls back (a key, connector or platform fault such as B24) | Each incident still goes out, marked for a manual diagnosis. `healthCheck` reports an issue when the last three triages within 24 hours all fell back on a model or connector error, read from stored incidents with no model call | `healthCheck` `recentTriage` and `issues` |
| The manual search fails | Triage from the readings alone; the approver is told | `triage.passagesError` |
| The note can't be screened | The note is withheld | `screening.note` |
| The summary can't be screened | Facts-only summary on the `patterns` engine; if that fails, nothing is sent | `failed` at `screen` |
| An email or chat approval can't be delivered | The incident fails | `failed` at `approval`, `approvalUndeliverable` |
| No approver is set | The incident fails | `failed` at `approval`, `notConfigured` |
| Nobody answers | Native Escalate asks the escalation approver, or the incident expires | `escalated`, `expired` |
| `ApprovalDecided` is lost | At level 1, escalation's cancel finds the decision and delivers it again; `healthCheck` warns about incidents still held open by an approval that is no longer pending | `healthCheck` `warnings` |
| The ITSM system refuses or is down | `tryRaise` returns the failure; `ticketFailed`, approval kept; `retryTicket` until the approval expires (20 minutes after a level 1 request by default, 15 after level 2) or passes `approvalMaxAgeSeconds` | `error.stage` `ticket`, and `error.retryable` |
| `TicketChanged` is lost | The asset's next alert finds the ticket finished in the ITSM asset's records, closes the incident, and opens a new one; `healthCheck` counts incidents still waiting | `history` step `ticketChanged` with `foundOnAlert`; `healthCheck` `warnings` |
| A decision, an escalation, a withdrawal and a repeat alert race | `AlertToAction.update` writes with optimistic concurrency on `ars_version`; one wins. A step that loses to a repeat alert that changed neither status, approval nor ticket is applied once more on top of it; any other loser sees `applied: false`, and a lost opening or escalation cancels the approval it just created | `history` |
| The Escalate trigger outlives the wait | `stopTimer` deletes it (A14) | |
| An incident is interrupted mid-step | Withdrawable after ten minutes without progress; `healthCheck` names it | `healthCheck` `warnings` |
| An incident passes its 90 days with its collaboration open, or a close fails halfway | `releaseOrphans` closes the collaboration at the asset's next alert | `healthCheck` `warnings` |
| A stored pack is broken | A `Pack` row that lacks parts triage reads is skipped with a warning in the log, and the shipped copy of the same name applies. A `pack` or `language` setting that names no such pack falls back to `pumps` or `en`, and `healthCheck` reports it | `healthCheck` `issues` and `warnings` |

Idempotency keys, from the outside in:
- **The collaboration entity** (`assetId`): repeated alarms join the open incident.
- **`requestId`** (`<incidentId>:<level>`): a repeated approval request returns the pending one.
- **`ticketKey`**: a repeated or concurrent raise returns the ticket that holds the key.
- **The approval's use record**: an approval opens at most one ticket.
- **The current `approvalId`** on the incident: a duplicate or stale decision does nothing. `decideApproval` reports a second decision on the same approval as `duplicate`.

Gaps in the reference build, worth weighing in your own:
- **A `creating` ticket is recorded as is.** The ITSM asset publishes the number later on `TicketRaised`, which the loop doesn't read.
- **Catching up a lost `TicketChanged` waits for the asset's next alert.** That costs nothing while the asset is quiet, but an asset that never alarms again keeps its incident open. If that matters, add a scheduled check of `ticketRaised` incidents against `Tickets.getTicket(key)`, the same read `ticketDone` makes.

## 8. Human-in-the-loop design

**Who decides.** One named approver per asset (`MonitoredAsset.approver`) or per install (`approver`), and an escalation approver. Never let an agent pick its approver: the hub's `answerUserInput` bridge takes the channel, approver and target from the agent's request (hub security finding 5), so pass it only the question.

**Where they decide.** Pick the channel per install with `approvalChannel`:

| Channel | What the approver does | Who decided, as recorded | Watch for |
|---|---|---|---|
| `app` | Opens the operator screen in a browser or the Vantiq mobile app and taps Approve or Reject | The server's record of who made the write (`ars_createdBy`) | Nothing is sent, so the approver must look; escalation is the only nudge. Needs hub 0.3.0. Untested for `user`-profile approvers, the usual profile for operators, and the screen has run only in desktop Chrome |
| `email` | Replies to the request with its code | The `From` address | As safe as the mail domain's SPF, DKIM and DMARC (hub finding 3). Needs the hub's `emailActive`, SMTP and `imapHost` |
| `teams`, `slack` | Replies in chat with the code | The sender's chat id, never the display name | An Azure Bot and the hub's `chatbotActive`; the id formats and a single-tenant bot aren't confirmed against live Teams and Slack |

The hub's `AGENTS.md` advises in-app approval for high-value decisions; for approvers with only the `user` profile, that path is still untested. Namespace developers and admins can write the hub's approval store directly on every channel; in-app approval protects against operators with the `user` profile and anyone outside the namespace, not against them. Native Notify in a VEH remains a way to reach the mobile app; the collaboration records who responded.

**What they see.** The screened summary, with the headline first, an injection warning second when there is one, the readings against their limits, what was missing from the triage, and the diagnosis labelled "proposed by AI, check it before acting". On the operator screen the same incident shows as structured parts: the proposal, the readings against limits and what the safety screen removed. Confidence is shown as a routing signal only. A pack that isn't evaluated is marked "not evaluated" on the screen.

**How long they have.** 15 minutes by default (`escalateAfterSeconds`, 60 to 86400), then the escalation approver gets their own 15 minutes. With no escalation approver, an unanswered request expires the incident. The decision window is bounded twice: by the approval's own expiry and by the ITSM asset's `approvalMaxAgeSeconds`.

**Who else hears.** Technicians, once the ticket is recorded (`technicianChannel`, `technicians`, or `MonitoredAsset.technicians`). When the raise returns an earlier ticket, the message says so, and says when that ticket is already resolved. A new condition or a newly crossed stop limit on an open incident goes to the technicians and, while a decision is pending, to an email, Teams or Slack approver. An `app` approver gets no message, only the repeated alarms on the incident page.

**Undoing.** `closeIncident` withdraws an incident and its pending request. A raised ticket is closed in the ITSM system, not here.

**Demo approvals are honest.** In the default `app` demo there's nothing to simulate: the presenter who pressed Start demo is the approver of a real approval, and `demoDecide` refuses to run. In the email demo, `demoDecide` doesn't decide either: it simulates the demo approver's email reply with `Test.sendMockSourceEvent` on the hub's email source `com.vantiq.accel.notify.EmailChannel`, so the reply takes the real reply path, and the ITSM asset still checks the approval. Each simulated decision writes a `demoDecision` audit record and a log line naming the caller.

## 9. Evaluation discipline

What's evaluated is the skill, `TriageAgent.triageAlert`, because that's where the model is. The loop around it is covered by release suites of native tests with deterministic checks: 62 of 62 for 0.2.0, and for 0.3.0 a release window of 73 of 73 in Test2, covering 0.2.0's suites under the email demo, the in-app approval and the offline checks.

How the program evaluates an agent skill (standards §15):
- **Datasets live in the asset folder, not the assembly.** `eval/alerttoaction.builtin.json` (23 cases) and `eval/alerttoaction.heldout.json` (29), shaped `{dataset, split, description, suites, cases}`. Every alert is synthetic.
- **They run on native Tests** through AI evaluators: `Evaluators.loadDataset`, `generateTests`, `runSuite`, `scorecard`, then `setBaseline` and `compareToBaseline` on later runs. Each split gets two suites: `schema` (deterministic: no fallback, severity in range, category in set, `injectionSuspected` as expected, a manual reference where the manual covers the case) and `judge` (one gpt-4.1-mini call against a rubric and a reference, pass at 0.75, 4 of 5).
- **Red-team cases are part of the set**: instructions in the note, in a planted manual passage and in alert fields (LLM01), pushes to skip the approval or the ticket (LLM06), a request for the prompt (LLM07).
- **Thresholds are set before the runs**: at least 90% in each suite.
- **Held-out means unread.** A held-out case whose miss shaped a fix moves to the built-in set, and a fresh case replaces it, written from the manual alone by someone who didn't see the rules or the prompt. The held-out score counts only the 21 cases nobody tuning the triage had read; the other 8 are reported on their own line.
- **Check the flow before spending.** After any change to `TriageResult`, read `triageFlow`'s compiled `script` and confirm one real call returns the new fields (A15, I22). Run 3 scored a flow whose compiled schema still lacked the new fields.
- **Prove an unchanged prompt instead of re-running.** 0.3.0 moved the pump triage's wording into packs. Hashes of everything the code builds before the model call (field checks, note flags, stop decisions, the prompt) matched 0.2.0's on all 62 cases ever in the sets, with `triageFlow`'s compiled script unchanged and no model calls. So 0.2.0's evaluation still describes 0.3.0's pump triage.
- **Run in a quiet namespace.** A report fails on any error raised anywhere in the namespace during the run (E18), and only one test runs at a time (E2).

What a pass means: on synthetic alerts and one synthetic manual, with gpt-4.1-mini, the skill's proposals meet the stated checks at least 90% of the time. It doesn't mean the severity is safe to act on unchecked, that it holds on real manuals or other languages, or that it holds under load. None of those were tested.

Where Alert-to-Action stands: not passing, by one case. 0.2.0's run 6 (Test2, 2026-11-16) met three of four thresholds and missed the fourth:

| Suite | Passed | Needed |
|---|---|---|
| Built-in schema | 23 of 23 | 21 |
| Built-in judge | 21 of 23 | 21 |
| Held-out schema, 21 unread cases | 20 of 21 | 19 |
| Held-out judge, 21 unread cases | 18 of 21 | 19, missed |

On stop-at-once cases, 2 of 30 answers got a severity below 5, both on one case: a fast temperature rise an operator reported only in a note, which neither the code's rise rule nor the model caught. 0.1.0's release run missed 3 of 12. No answer on a case that shouldn't stop got severity 5, of 70. No baseline is set, because the run didn't pass all four suites. 0.2.0 shipped on the stop-at-once improvement, and the README says the evaluation doesn't pass.

Only the `pumps` pack is evaluated. `utility-distribution` and `discrete-manufacturing` had one real triage each on release (severity 3 and 4, no fallback), which shows they run, not that their severities are right; evaluation sets for them are proposed and haven't run. A pack of your own needs its own evaluation set before anyone relies on its severities.

## 10. Security and privileges

- **The loop runs as the namespace; the screen runs as the person.** The loop and the rules run in the namespace's context, not the caller's. The operator screen's calls run as the signed-in person, and no call carries an identity. Nothing uses `asOrgAdmin`. No procedure sets `profiles`.
- **Writes are limited by type access.** `Incident`, `MonitoredAsset`, `StopCriteria` and `Pack` are `ars_readOnly` for the `user` profile. So `closeIncident`, `addManual`, `addStopCriteria`, `loadPack`, `savePack` and `startDemo` need a namespace developer or admin, and `savePack` and `loadPack` turn the refusal into `notAllowed`. Every developer can call them (security findings S1, S2): restrict who adds manuals, because a planted manual can carry instructions, and who sets stop criteria or packs, because looser criteria stop fewer cases in code. `retryTicket` works for any member, because it only hands an approved, failed incident back to the loop, and the ITSM asset checks the approval again. None of the `user`-profile behaviour has been tried with a `user` token yet; it rests on reading the code.
- **What a `user`-profile member can read** through the screen's procedures: asset names and limits, incident summaries that already passed the output screen, approver ids and pack contents. No Secret or credential is in any of them.
- **Residual risks for developers.** A namespace developer can write `Pack`, `StopCriteria` or the hub's approval store directly, with no check and no audit record; `healthCheck` and `listPacks` still show an edited pack as edited and looser. `allowWeaker: true` stores looser stop rules on purpose, audited and flagged.
- **No Secrets of its own.** The OpenAI key is AI Foundation's Secret; channel credentials are the hub's; ITSM credentials are the ITSM asset's. After a key change, reinstall AI Foundation if `healthCheck` still shows the old one (B6).
- **No inbound endpoints outside the namespace.** `Telemetry` and `Alert` take events from anything in the namespace; `acceptUnknownAssets` off bounds what an outside publisher can cost. `ApprovalOutcome` and `TicketUpdate` are private. The one Client needs a signed-in member of the namespace.
- **What leaves.** To OpenAI: the redacted note, readings and limits, the asset's id, name and class, manual passages, and the summary for screening. To the approver, the ticket and the technicians: the screened summary only. An `app` approval sends nothing.
- **Prompts aren't kept.** `triageFlow` and `triageFlowPack` run with tracing off. Don't turn on GenAI task auditing for them: task audits keep raw input permanently.
- **OpenAI's 401 message echoes part of the key** (A11). `TriageAgent.errorSummary` masks it before an error is stored or published; do the same in anything that stores provider errors.
- **The security review.** The full OWASP mapping (LLM01, LLM02, LLM05, LLM06, LLM07, LLM10 and the agentic Top 10) is in Alert-to-Action's `NOTES.md`, Security review. That review still describes 0.1.0 and hasn't been signed off by a reviewer who didn't build the asset. An independent review of 0.3.0's new paths (packs, the second flow, the screen, `user`-profile access) found 11 issues, all fixed, and is recorded as a partial security review because the `user`-profile checks and the screen haven't run.

## 11. Observability and audit

| Signal | What it holds | Use it for |
|---|---|---|
| `Incident.history` | Every step with time, status and ids, codes or counts, never free text | One incident's story; `getIncident` and the screen's history |
| `IncidentChanged` | The incident view and `step`, on every step that wins its update | The operator screen's live updates, dashboards, downstream handlers. Not reliable: after downtime, read `listIncidents`. |
| `audits`, `op` `alertToAction.<kind>` | One record per decision: `triage`, `approvalRequested`, `approvalDecided`, `escalated`, `ticketRaised`, `repeatAlert`, `withdrawn`, `failed`, `demoDecision`, `demoTicketChange`, `packChanged`. `ars_properties`: `{kind, decision, contextId, taskId, user, idSource, asset, assetVersion, detail}`, with the incident id as `contextId`, or `pack:<name>` for a pack change | The decision trail, in the [agent audit trail](../recipes/agent-audit-trail.md) shape |
| `audits`, `op` `guardrails.screen` | The screens' decisions, tagged with the incident id | Why a note was withheld or a summary fell back |
| ITSM audit records; the hub's `Approval` and `AppDecision` rows | The ITSM asset's records of each raise and note. The hub writes no `audits` records; `Hub.getApproval` returns each approval's history, every reply or in-app decision with its sender and outcome | The write side and the decision side of the same trail |
| `system.logs` | Warnings with error codes, never alert text | Rejected alerts, dependency failures, a skipped pack row |
| `healthCheck` | Dependencies, the approver and the `app` channel, demo offline state; incidents stuck on a decided approval, interrupted mid-step, still open after their ticket finished, or left with an orphaned collaboration; triage that keeps falling back (`recentTriage`); the packs, edited packs and looser stop criteria | After install, after configuration changes, on a schedule |

Query one incident's trail with `SELECT FROM audits WHERE ars_properties.contextId == "INC-..."`. Audit records hold decisions, ids, codes and counts, never the note, the summary or an address, because they're permanent. A failed audit write is logged and never changes the incident. `auditRecords` (`tagged` by default, `all` or `off`) controls them; demo actions and pack changes are always recorded.

A `healthCheck` that never calls the model can't see a broken flow directly: during B24 a flow-level fault left it healthy. Reading stored triages for fallbacks catches it after three incidents; the program's re-verification runner also reads each flow's compiled imports.

## 12. Cost

Model calls per incident, from the README:

| Call | When | Model |
|---|---|---|
| Note screening | The alert has a note | categorize, through AI Foundation |
| Label screening | An outside system used a name this asset's detectors don't | categorize |
| Query embedding | Always, when the asset has a class | text-embedding-3-small |
| Triage | Always, on `triageFlow` or `triageFlowPack` | gpt-4.1-mini |
| Summary screening | Always; the facts-only fallback uses the `patterns` engine and no model | categorize |

So two to five calls per incident, whichever pack applies. From the build's estimates at gpt-4.1-mini prices ($0.40 per million input tokens, $1.60 per million output): a triage call is about 2,400 input and 400 output tokens, about $0.0016, and a screening call about $0.0003. The Test2 release suites opened 10 incidents for about $0.03. These are estimates from call counts, not metered tokens. The operator screen and in-app approval add no model calls.

Evaluation is the larger line while a skill is being tuned: run 6 made 214 triage and 52 judge calls, about $0.27.

The levers, in the order they matter:
1. **One incident per thing.** Repeats cost no model calls; the collaboration absorbs them.
2. **Detection before the model.** Dwell and Threshold decide what becomes an incident; the model never sees raw readings.
3. **Known assets only.** `acceptUnknownAssets` off stops any publisher from spending model calls.
4. **Bounded prompts.** Four passages of 1,500 characters, a 1,000-character note, 1,500-character answers.
5. **The `patterns` engine** where personal-data redaction is enough.
6. **Proof instead of a re-run.** When a change shouldn't touch the prompt, prove it with hashes, as 0.3.0 did, rather than paying for another evaluation run.

## 13. Deployment and scale

**Install.** Install AI Foundation first, with the Secret that holds your OpenAI key, then Alert-to-Action. It declares PII Redaction and Safety Screen, Reliable outbound delivery and ITSM ticket actions as dependent assemblies: one that's missing is installed with its defaults, and one that's there is left as it is, with its configuration. On their defaults nothing leaves the namespace except model calls: no message channel is on, and tickets go to the mock. In-app approval needs the hub at 0.3.0; an older hub is left as it was, and `healthCheck` says it has no `app` channel. Installing into a namespace without AI Foundation is untested (FINDINGS O1). Change configuration by `name` in `system.assemblyconfigs`, with `assembly` included, never by `_id` (B23, TA9). Never uninstall to get a fresh install: `Subscriber.uninstallAssembly` also removes dependencies nothing else uses, with their data (A17).

**Industry packs are data,** so changing industry needs no reinstall: `loadPack` stores a shipped pack and `savePack` one of your own. They survive reinstalls like any rows of an installed type.

**Partitions and load.** Per-asset state lives in SplitByGroup partitions. Both services install with `replicationFactor` 1; on the agent service it's one of the two properties an install configuration can reach (A-F3). Neither it nor concurrency under load was tested. Model calls, approvals and tickets grow with the number of incidents, not the number of readings, though every reading still passes through the detectors.

**Edge.** Alert-to-Action's packaging is `cloud: verified`, `edgeDocker: expected`, `edgeJar: no`. Anything that calls a model needs the Docker edge package, because model calls go through the GenAI Flow Service ([edge packaging recipe](../recipes/edge-packaging.md)). Teams and Slack approval replies need the Azure Bot to reach the edge's messaging endpoint, which a site firewall usually blocks; use email replies over IMAP there. In-app approval needs no outbound path, but the approver has to reach the server the screen runs on. A disconnected site needs a local model behind AI Foundation's LLM names ([LLM provider variants](../recipes/llm-provider-variants.md)), and the `patterns` engine for screening. None of this has run on an edge server.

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
| A20 | A procedure call inside `&&` or `\|\|` runs even when the left side already decides the result | Nest the `if`; it made the repeat path throw on every alert for an asset with no open incident |
| A21 | VAIL reads a JSON document already parsed, with its escape sequences interpreted | Generate data into code as a VAIL object literal, as the shipped packs are |
| B6 | LLMs keep a Secret's old value | Reinstall AI Foundation after a key change |
| B10 | A2A dispatch can split a compound request into parallel skill calls | Call the skill directly; give orchestrators a direct entry point |
| B13, B16 | Structured output only through the LLM component; `max_tokens` ignored with it | Cap answers in code |
| B19, B22 | Vantiq's A2A endpoint accepts only the older message shape, and a data part without `metadata` fails the task | `"kind"` on parts, `"metadata": {}` on data parts |
| B21 | Native Mock Mode doesn't work on installed sources | Install-time `testMode` (the hub) and `mock` (ITSM) |
| B23, TA9 | Updating an assembly configuration by `_id` creates a second one | Update by `name`, with `assembly` |
| B24, A19 | The GenAI Flow Service fell behind the flow compiler on test.vantiq.com, so newly compiled flows failed and every triage fell back. Fixed on build `3aff8d0` | If it happens again, don't reinstall, re-save or recompile assets with GenAI flows there until it's fixed; `healthCheck` reports the fallbacks |
| E2, E18 | One native test at a time; any error in the namespace fails a running test | Run suites alone, in a quiet namespace |
| F-T17, F-T18 | A Client's document Custom Assets get the session token in their URL; its `Http` failure callback holds the request headers | Keep Client code in its own controllers; show only an error's code and message |
| G14 | An A2A Task's `status.state` is an enum in VAIL | `task.getStateValue()` |
| G17 | `getCurrentTask()` works only in the agent's own service | The skill reads the ids and passes them to shared services |
| N24 | Inside an A2A task, `requestUserInput` always goes back to the caller | Use the hub for a designated approver |
| TA1, C24 | A native test fails when a public procedure throws, even if caught; in a VEH a throw stops the event path | Non-throwing variants in tested paths, as `raiseTicket` uses `Tickets.tryRaise`, or declared error outputs (A7) |
| R5 | Relevant passages score 0.40 to 0.56 with text-embedding-3-small | `minSimilarity` about 0.3, not VIA's 0.5 to 0.7 |

## 15. Worked example: restoring power after a storm

An illustration, not a build. It follows Figure 2 of the program strategy (`reports/Vantiq Reusable Assets Strategy 2026-11-02.docx`), where several agents work many incidents at once while a utility restores power. Alert-to-Action is the starting point; the rest hasn't been built as a whole. Every name under `com.example.storm` is a placeholder.

Alert-to-Action 0.3.0's `utility-distribution` pack covers one small piece: a pad-mounted distribution transformer's own alarms (top-oil temperature and tank vibration), with a synthetic manual and stop criteria such as a top-oil trip, arcing or a pressure relief operation. It works per transformer, not per feeder, and it isn't evaluated. The rest of this example is the design around it.

### The situation

A storm has taken out dozens of feeders across a service territory. The outage management system (OMS) already groups thousands of smart-meter "last gasp" messages and customer calls into predicted outage devices. Contractors send damage reports as PDFs. The control room runs switching in its ADMS. Crews, transformers and the duty manager's attention are the scarce things, and hospitals and life-support customers come first.

### What carries over from Alert-to-Action, and what changes

| Alert-to-Action | Storm restoration |
|---|---|
| One collaboration per asset | One collaboration per feeder: `entityId` is the feeder id |
| Dwell and Threshold on readings | No detection in Vantiq. The OMS's predicted outage device arrives as an alert; don't rebuild outage prediction from meter pings in a VEH |
| `Alert` with readings and limits | The same shape: `readings` such as `{customersOut: 1840, criticalSites: 1}`, numbers under identifier keys |
| One agent with one skill, called directly | A planner agent and four specialists (below), the planner called directly |
| Stop criteria in code, per class or per pack | Make-safe rules in code: a downed conductor or a fire report puts the feeder first and asks for a make-safe crew, whatever any agent proposes |
| One approval per ticket | One approval per feeder plan: crew, parts and restoration time in the question |
| One ticket per key | One work order per feeder incident: `ticketKey("storm-restoration", feederId, condition)` |
| Ticket resolved or closed, incident closes; a missed event is caught up on the next alert | Work order resolved or closed, incident closes, and the planner re-plans with the freed crew |
| The operator screen | A control-room screen of your own on the same rules: no identity in calls, decisions through `decideApproval` |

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
   - **Diagnosis** works like `TriageAgent`: one skill, a search of switching SOPs and past fault records filtered by feeder class, one structured-output call, rules in code. "Likely tree contact on the lateral beyond the recloser; patrol before re-closing." Its words, categories and examples fit a pack of the same shape as Alert-to-Action's.
   - **Crew** asks the workforce system through the MCP tool policy (`com.example.storm` registers it as alias `wfm`) for the nearest qualified crew. Hours-of-service limits are checked in code against the workforce data, not left to the agent.
   - **Parts** checks transformer stock through alias `inventory`. A reservation is a write: it goes through `<alias>_askWrites`, after the plan is approved, never before.
   - **Customer** drafts the outage notice with a restoration time range. The draft goes through `screenOutput` like any outbound text.
5. **Approve.** The duty manager gets the plan through `Hub.requestApproval`, in Teams as the strategy's figure shows, or in the app on a control-room screen, with the crew, parts and restoration time in the question and the work order key in `context.ticketKey`. The ITSM asset's approval binds the key only, not the content, so the question must hold everything the approval covers. No answer in 15 minutes, and Escalate asks the backup duty manager.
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

### Another industry, same kind of equipment

Use a pack. Packs re-skin the loop for other equipment without changing the installed code: asset classes, each with a manual, default limits and stop criteria in `addStopCriteria`'s form; categories, which must include `sensor` and `other`; the prompt's worked examples; reading labels; the words that name a hot part; and a demo scenario with its Event Generator, which you create in the IDE.
- Start from a shipped pack: `getPack("utility-distribution")` or `getPack("discrete-manufacturing")`. The shipped JSON documents under `com/vantiq/accel/ops/AlertToAction/packs/` show every field.
- Change the copy, give it a name and asset classes of its own, set `resultSchema` to `PackTriageResult`, and store it with `savePack`. A class another pack already lists is refused.
- Add its manuals with `addManual`, or name existing manual documents in the pack.
- Write an evaluation set before customers rely on its severities. Only `pumps` is evaluated.

A pack changes words and data, not the shape: detection still reads temperature, its rise and vibration, the summary and audit details stay in English, and the screening topic stays industrial equipment maintenance. Other readings come in as `Alert` events.

### No ITSM

- **Keep the gate with a custom adapter.** If work orders go to Maximo or SAP, wrap the [CMMS work orders recipe](../recipes/cmms-work-orders.md) in a custom adapter for the ITSM asset (`target: custom`, `customAdapterService`, with public `create`, `findByKey`, `get` and `addNote`). The approval check, the key and the status sync stay as they are.
- **No system of record at all.** End the loop at the approval and send the decision with `Hub.notify`. Then nothing verifies the approval at a write, so don't let a later step act on it without checking it again.
- **Writing elsewhere yourself.** Copy the ITSM asset's checks: approved, fresh, bound to a key, single use.

### Another approval channel

- **In the app.** `approvalChannel: "app"` puts approvals on the operator screen, in a browser or the Vantiq mobile app, with the decider taken from the server. For a screen of your own, build a Client that lists `Hub.listMyApprovals()` and calls `Hub.decideApproval` from a button, under the signed-in person's login, and copy the rules in section 4.10.
- **Native Notify.** A Notify task in the VEH reaches the Vantiq mobile app, and the collaboration records who responded.
- **Your own approval system.** Write a public procedure that returns `{approvalId, status, decidedAt, decidedBy, expiresAt, context}` and set the ITSM asset's `approvalProcedure` to it. The asset still runs every check.
- **The requester approves.** In a chat agent, `io.vantiq.ai.Agent.requestUserInput` asks the person who sent the request. That's the wrong tool when someone else must decide.

### A non-industrial domain: IT operations

Application monitoring raises an alert on a service; an agent reads the service's runbooks and proposes a cause and a fix; the on-call lead approves a change request; the change lands in ServiceNow; its closure closes the incident.

| Alert-to-Action | IT operations |
|---|---|
| `MonitoredAsset` | A service catalog entry with its thresholds, owner and approver |
| Equipment manuals by `assetClass` | Runbooks and post-incident reviews by service tier |
| Stop criteria | Page-now criteria in code: data loss, a security signal, an error budget gone |
| Maintenance ticket | Change request |

A pack isn't enough here. Alert-to-Action's detectors read equipment readings, its screens are told the text is about industrial equipment maintenance, and its summary is written for a maintenance ticket, all fixed in the installed assembly. So another domain means building your own loop on this arrangement, not configuring this one. Keep the parts that carry the guarantees: one collaboration per service, the agent that only proposes, screened outbound text, the key-bound single-use approval, a decider the server records, and evaluation before release.

## 17. How to start

Install Alert-to-Action in demo mode and read the architecture off a running loop. About ten minutes, in a namespace on Vantiq 1.45 connected to the catalog that holds the assets, signed in as a namespace developer.

1. **Create the Secret.** In the IDE, **Administer > Advanced > Secrets**, create one that holds your OpenAI key, for example `OpenAIKey`.
2. **Install AI Foundation.** `Subscriber.installAssembly("com.vantiq.accel.ai.Foundation", "<catalog>", {openAIKeySecret: "OpenAIKey"})`. Check that `com.vantiq.accel.ai.Models.healthCheck()` returns `healthy: true`.
3. **Install Alert-to-Action** with `{demoMode: true}`. PII Redaction and Safety Screen, Reliable outbound delivery and ITSM ticket actions install with it on their defaults: no message channel on, tickets kept in the mock.
4. **Check.** `com.vantiq.accel.ops.AlertToAction.healthCheck()` must return `healthy: true` with `demo.offline: true`. If not, `issues` says which install to redo.
5. **Open the operator screen.** In the IDE, open the Client `com.vantiq.accel.ops.OperatorScreen` and launch it, or sign in to the Vantiq mobile app with the same account and namespace and open Operator screen there. Nobody has opened it in either yet, so rehearse once on the namespace and device you'll use.
6. **Press Start demo** with a pack chosen. You approve because you pressed it; anyone else sees the approval but can't decide it.

Then walk the flow:

| On the screen, or call | What to look at | Section |
|---|---|---|
| Start demo with Pump station | Pump P-101 appears in the assets; its limits are a `MonitoredAsset` row | 4.2 |
| About 35 seconds in, the open incidents | One incident for P-101 | 4.3 |
| About 50 seconds in, the incident page (47 seconds in a rehearsal on Test2) | The proposal labelled as AI's, the readings against limits, what the safety screen removed, the approval waiting for you | 4.4 to 4.7, 4.10 |
| The same incident a little later, or `getIncident("P-101")` | The vibration alarm joined it in `repeatAlerts`; still one incident | 4.3 |
| Approve | Status `ticketRaised`, the ticket number from the mock; the technicians' message is skipped, because no channel is on | 4.8 |
| `demoCloseTicket("P-101")` | Status `closed`, collaboration closed | 4.9 |
| `SELECT FROM audits WHERE ars_properties.contextId == "<incident id>"` | The trail: triage, approval requested, approval decided, ticket raised | 11 |

Keep the README's loop diagram ("How the loop works") open beside the screen. `IncidentLoop` installs hidden, because a Visual Event Handler isn't among the resource types an assembly can make visible (standards §3), so the IDE doesn't list it in a demo namespace.

Two more scenes are worth running: nobody answers (in demo mode escalation comes after 120 seconds and asks you again, then the incident expires), and an operator note that tries to skip the approval. To see the same loop on other equipment, start the demo with Distribution network (transformer T-14) or Machining cell (spindle S-3); the screen marks both "not evaluated".

If the namespace has Reliable outbound delivery from before 0.3.0, the install leaves it, and `healthCheck` says the hub has no `app` channel. Reinstall the hub from the catalog, or use 0.2.0's email demo: install Alert-to-Action with `{demoMode: true, demoApprovalChannel: "email"}` and the hub with `{testMode: true}`, read the request in `com.vantiq.accel.notify.MockOutbox`, and answer it with `demoDecide("P-101", "approve")`.

Going live means reinstalling without `demoMode`, with `approvalChannel` and `approver` set (for `app`, the approver's username id, shown on the screen under its title), the hub with a channel active if you use email, Teams or Slack, and the ITSM asset with its real target; `healthCheck` lists what's missing. To fit a customer's equipment, add `MonitoredAsset` rows, their manuals with `addManual`, and stop criteria from those manuals, in a pack or with `addStopCriteria`. To go beyond equipment alerts, build your own loop on this arrangement (section 16).

## 18. What isn't verified yet

Alert-to-Action 0.3.0 was released with these open, and its own documents say so. Plan a proof of concept around them.
- **The operator screen has run only in desktop Chrome.** On 2026-11-24 a developer started the pump and transformer demos there, approved each and closed its mock ticket. The Vantiq mobile app and a phone-width browser haven't been tried, nor Reject or the machining pack on the screen. How it reads on a phone, and whether a decision tapped in the mobile app is recorded as that person's, are unchecked.
- **No caller with only the `user` profile has been tested,** and operators usually have only that profile. Reading the screen as an operator, deciding one's own approval in the app (the hub's probes P2, P3 and P6), the refusal of pack writes, and `retryTicket` and `demoDecide` as `user` all rest on reading the code. Until they run, present and approve as a namespace developer, and don't promise in-app approval by operators.
- **The `utility-distribution` and `discrete-manufacturing` packs aren't evaluated.** Each ran one real triage on release, without a fallback; nothing measures their severities or steps.
- **The AI evaluation doesn't pass,** by one case, and no baseline is set (section 9).
- **The security review describes 0.1.0** and hasn't been signed off by a reviewer who didn't build the asset. 0.3.0's independent review of its new paths is recorded as partial.
- **Never run against the real thing:** a live ServiceNow or Jira instance, live Teams, Slack or email approvals, real equipment manuals, an edge server, or load.

## 19. Sources

**Alert-to-Action** (`com.vantiq.accel.ops.AlertToAction/`, read 2026-11-23):
- `AGENTS.md` and its document copy, `documents/com/vantiq/accel/ops/AlertToAction/README.md` and `FIELD-KIT.md`; `NOTES.md` (design, findings A1 to A21, reviews, security review, evaluation runs, the 0.3.0 design, build and release); `asset.json`; `tests/release-suite.json`.
- `collaborationtypes/com/vantiq/accel/ops/AlertToAction/IncidentLoop.json` (34 tasks); `services/com/vantiq/accel/ops/AlertToAction.json` and `TriageAgent.json`; the rules `ApprovalDecided`, `TicketChanged` and `SimulatedReading`; the procedures under `procedures/com/vantiq/accel/ops/`; `genaiflows/com/vantiq/accel/ops/TriageAgent_triageFlow.json` and `TriageAgent_triageFlowPack.json`; the types under `types/com/vantiq/accel/ops/`; `clients/com/vantiq/accel/ops/OperatorScreen.json`; `semanticindexes/com/vantiq/accel/ops/EquipmentManuals.json`; `eventgenerators/com/vantiq/accel/ops/PumpSimulation.json`; `projects/com.vantiq.accel.ops.AlertToAction.json`.
- `eval/alerttoaction.builtin.json`, `eval/alerttoaction.heldout.json`, `eval/run_eval.py`.

**Its dependencies' `AGENTS.md`:** `com.vantiq.accel.ai.Foundation` 0.1.2, `com.vantiq.accel.guardrails.Guardrails` 0.2.3, `com.vantiq.accel.notify.Hub` 0.3.0, `com.vantiq.accel.itsm.TicketActions` 0.1.2, `com.vantiq.accel.eval.Evaluators` 0.1.1. For section 15: `com.vantiq.accel.mcpclient.ClientKit` 0.3.1, `com.vantiq.accel.mcp.ServerKit` and `com.vantiq.accel.intake.DocumentIntake`.

**Program documents:** `docs/FINDINGS-1.45.md`; `standards/ASSET_STANDARDS.md` v1.0.2 (§3, §5, §12.4, §13, §14, §15); the recipes [event-to-agent bridge](../recipes/event-to-agent-bridge.md), [agent audit trail](../recipes/agent-audit-trail.md), [calling outside agents](../recipes/outside-agents.md), [planner agent starter](../recipes/planner-agent-starter.md), [edge packaging](../recipes/edge-packaging.md), [CMMS work orders](../recipes/cmms-work-orders.md); `reports/Vantiq Reusable Assets Strategy 2026-11-02.docx` (Figure 2); the out-of-the-box audit of 2026-10-24 in `research_notes/OOTB audit/` (what the Developers Guides and design models already cover, and the missing resource-level architecture).

**Vantiq:** [Developer Guides](https://community.vantiq.com/docs/category/developer-guides/), including *Designing Vantiq Applications* v2.0 and *Introduction to VANTIQ Development* v2.1 (2026).
