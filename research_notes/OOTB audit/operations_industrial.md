# OOTB audit: operations and industrial assets

Audit date: 2026-10-24. Platform: test.vantiq.com 1.45.0-SNAPSHOT, namespace `AssetReusability_Test`, read-only.

**Scope.** This audit looks for overlap between eight operations and industrial assets and what Vantiq 1.45 already does or ships. It is deliberately skeptical: every native feature that covers part of an asset is listed. It also checks whether a Vantiq-published sample, tutorial, accelerator or catalog already does the job.

## Method and evidence limits

- **VIA documentation.** The `vantiqVia` MCP server failed to connect (HTTP 401). I read the same `vantiq://via/...` URIs through the `vantiq` MCP endpoint's `resources/read`, using `tools/sync_project.py`'s `Mcp` class. Citations give the URI and section.
- **Live checks.** These were `select` calls only, on `system.sourceimpls`, `system.sharedcatalogs`, `system.catalogs`, `system.services`, `system.llms`, `system.projects` and `system.tensorflowmodels`. Nothing was created, changed or deleted.
- **Public sources.** I used the GitHub API for Vantiq/Contributions, vantiq-extension-sources, vantiq-blueprints and vantiq-tutorials, the dev.vantiq.com docs, the test.vantiq.com release notes, vantiq.com demo pages, quay.io and Maven Central.
- **Not verified.**
  - What the shared `CamelCatalog` contains. Listing its entries needs `Broker.connectToSharedCatalog`, which changes the namespace. Its contents are inferred from the camelAssemblies README and the Kamelet list.
  - Internal Vantiq demo source projects (heatstroke, firefighter, agentic manufacturing).
  - Any login-gated Community content.

---

## 1. Notification Hub (built, `com.vantiq.accel.notify.Hub` 0.1.0)

**Verdict: Partly OOTB.** The verdict is borderline with *Assembled from OOTB parts*. Every channel send is one native `PUBLISH`, and test mode is native Mock Mode. The only capability the product lacks is reliable outbound delivery: a per-send log, error classification and retry with backoff.

### What Vantiq does or ships natively

| Hub feature | Native equivalent | Citation |
|---|---|---|
| Email send, HTML, attachments, OAuth | EMAIL source: SMTP `PUBLISH` with `text`, `html`, `attachments` (literal or `ref`, inline `contentId`), and OAuth 2.0 XOAUTH2. Attachments and OAuth are new in 1.45. | `vantiq://via/sources/context/EMAIL.txt` §"Authenticating with OAuth 2.0"; `vantiq://via/sources/context/EMAIL-usage.txt` §"PUBLISH to an EMAIL source", §"Attachments"; [1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) |
| SMS | SMS source (Twilio), publish-only, `to` in `USING` | `vantiq://via/sources/context/SMS.txt`; `vantiq://via/sources/context/SMS-usage.txt` |
| Teams and Slack | CHATBOT source (Azure Bot Service) covers Slack, Teams and others, two-way. Arbitrary sends use `{text, service, channel}`. Any webhook or Web API (Teams Workflows, Slack `chat.postMessage`) is a REMOTE `PUBLISH`, which is what the Hub itself uses. | `vantiq://via/sources/context/CHATBOT-usage.txt` §"PUBLISH — send to an arbitrary channel"; `vantiq://via/sources/manifest.txt` (REMOTE) |
| Mobile push to users, groups or everyone | `Notification.sendPayload`, `sendPayloadToGroups`, `sendPayloadToAll`, `retractPayload`. Payloads persist as `ArsPayloadMessage`. | `vantiq://via/sources/context/PUSH_NOTIF-usage.txt`. Live: `system.services` `Notification` interface in `AssetReusability_Test` |
| Notify a person and capture the reply | Notify activity pattern, with `response`, `firstResponse` and `responseTimeout` events, `maxResponseTime`, and retract by `payloadId`. It works through the Vantiq Mobile app only. | [Apps reference, Notify](https://dev.vantiq.com/docs/system/apps/index.html); `vantiq://via/collaborationtypes/context/activity-pattern-list.txt` §"User Interaction" |
| Test mode | Source Mock Mode: `mockMode`, `mockProcedures`, `Test.startSourceMocking` and `Test.stopSourceMocking`. Mock procedures can throw to simulate failures (Hub NOTES N11). The Hub's `setTestMode` wraps these calls. | `vantiq://via/sources/context/common-usage.txt` §"Mock Mode at runtime" |
| Connection-level recovery | Unhealthy sources auto-reactivate within 5 minutes, and an `/types/system.sources/update` rule can watch for that. | `vantiq://via/sources/context/common-usage.txt` §"Source lifecycle at runtime" |
| Delayed retry mechanics | One-time scheduled `PUBLISH ... SCHEDULE` plus a rule. The Hub uses exactly this native mechanism. | Hub NOTES N16 |
| Third-party sink connectors | The Vantiq Camel Connector assemblies, served from the shared `CamelCatalog`, are generated from Kamelets. The 4.4.3 Kamelet set includes `slack-sink`, `mail-sink`, `aws-ses-sink`, `aws-sns-sink` and `telegram-sink`. | Live: `system.sharedcatalogs` lists `CamelCatalog`. [camelAssemblies README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelAssemblies); [Kamelets v4.4.3](https://github.com/apache/camel-kamelets/tree/v4.4.3/kamelets) |

### The delta

1. Native reliability covers inbound only. The common-usage doc says outbound reliability "is controlled by source-type-specific settings" (`common-usage.txt` §"Reliable delivery"). Nothing native retries a failed EMAIL, SMS or REMOTE publish.
2. The Hub keeps a `DeliveryLog` of every outbound attempt. The only native persistence is `ArsPayloadMessage`, and that is for push only.
3. The Hub classifies transient and permanent errors.
4. It offers one channel-agnostic call that validates recipients.
5. Its install-time generator works around Secret-typed credentials for sources (NOTES N1). That workaround is a platform gap to report, not an asset feature.

### Weak points a PM will raise

- The Hub **omits the one native multi-recipient channel**, push through `Notification.sendPayloadToGroups`.
- It gives up two-way chat by choosing webhooks over CHATBOT.
- None of its real sends has been tested; all sends so far were mocked.

### Recommendation: keep, narrowed to the delta

- Reframe it as **"Reliable outbound delivery for Vantiq sources"**: a delivery log, retry with backoff, error classification and a mock-based test harness over EMAIL, SMS, REMOTE and push.
- Stop pitching channel access ("send to Teams, Slack, email and SMS"), because that is native.
- Add push as a channel.
- Document CHATBOT as the native path for two-way Teams and Slack.
- File N1 as a product bug.

**Confidence: high** that the channel layer is native. **Medium** that the retry and log are a real gap: no native outbound retry was found, but there may be undocumented settings.

### Questions for product management

- Is outbound retry or a delivery log for sources on the roadmap? If it is, the Hub's delta disappears.
- Is the Notify pattern going to support browser, email or Teams responders, or will it stay mobile-only?
- Is CHATBOT (Azure Bot Service) still the recommended Teams and Slack path, given Microsoft's push toward Teams Workflows webhooks?
- Will Secret-typed assembly properties map to source credentials without a custom generation procedure (N1)?

---

## 2. Alert-to-Action (planned flagship solution accelerator)

**Verdict: Partly OOTB.** The loop of detection, collaboration, knowledge lookup, notifying a person and waiting for a reply is native, and Vantiq already ships it as a sample and a tutorial. What is missing is approval over enterprise channels and a governed action in an ITSM system.

### What Vantiq does or ships natively

| Stage | Native equivalent | Citation |
|---|---|---|
| Event detection | Visual Event Handler (VEH) patterns Threshold, Dwell, Missing, Window, ComputeStatistics, Filter and Branch | `vantiq://via/collaborationtypes/context/activity-pattern-list.txt` §"Analytics & ML" |
| Incident state | Collaborations: EstablishCollaboration, Assign, GetCollaboration, CloseCollaboration, Escalate and EscalateState. Since 1.45, Escalate works inside LoopWhile. | `activity-pattern-list.txt` §"Collaboration"; `vantiq://via/collaborations/context/common.txt`; 1.45 release notes |
| Agent triage | A2A agents with a planning dispatcher, skills, Tasks and Discussions | `vantiq://via/agents/manifest.txt`; `vantiq://via/agents/context/agent-planning.md` |
| SOP and manual lookup | AnswerQuestion VEH pattern, the RAG component and semantic indexes | `activity-pattern-list.txt` §"GenAI"; `vantiq://via/genaiflows/manifest.txt` (`<aicomp_rag>`) |
| Human approval | `io.vantiq.ai.Agent.requestUserInput`, forwarded up the A2A chain. `io.vantiq.Callback.invoke` asks a question in the Conversation widget. `Event.request` runs a Notify-then-Reply handler, but that path is mobile-only. | `vantiq://via/agents/context/agent-user-input.md`; `vantiq://via/agents/context/agent-user-input-bridge.md` §"Notification" |
| Dispatch with timeout and fallback | Recommend (nearest responder), then Notify, Delay, Retract, next responder, Assign and Track | [Advanced Collaborations tutorial](https://dev.vantiq.com/docs/system/tutorials/advancedcollaborations/index.html) |
| Action in an external system | GenAI Tool component with `mcpTools` and an `authorizer` that gates state-changing calls, plus the `aiExecute = authorized` procedure annotation. A plain REMOTE `PUBLISH` also works. | `vantiq://via/genaiflows/context/components/resources/tool.md` §"MCP tools"; `vantiq://via/llms/context/tools.md` §"Tool authorizer" |
| Vendor action endpoint | ServiceNow ships its own Action Fabric MCP server. No ServiceNow Kamelet exists, but `camel-servicenow` exists at 4.4.3 and the Camel connector runs arbitrary routes. | [ServiceNow Community](https://www.servicenow.com/community/now-assist-articles/action-fabric-mcp-server-mcp-client-and-a2a-explained/ta-p/3557794); [camelConnector README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelConnector) ("routesDocument"); Maven Central check |
| **Shipped equivalent sample** | **PumpAITroubleshooting** (Vantiq Contributions, importable from IDE Projects > Imports, in the 1.44 export). A pump sensor goes out of range, the `IssueDetection` service raises an event, and the `InboundIssue` VEH opens a collaboration. It runs AnswerQuestion over the pump manual, sends the technician a **Notify** (task `NotifyUser`), takes follow-up questions and closes the collaboration. | [Contributions/PumpAITroubleshooting](https://github.com/Vantiq/Contributions/tree/master/PumpAITroubleshooting); its `InboundIssue.json` tasks are EstablishCollaboration, AnswerQuestion, Notify and CollaborationStatus |
| Assembly sample of alert-to-notify | WeatherEmergencyProject (the Assembly Tutorial). A weather source feeds detection, which raises a warning or evacuation alert, starts a collaboration and notifies a client. | [Contributions/WeatherEmergencyProject](https://github.com/Vantiq/Contributions/tree/master/WeatherEmergencyProject) |

### The delta

1. **Approval outside the Vantiq Mobile app.** This means Teams, Slack, email or browser, with a timeout and an escalation that feeds back into the collaboration or the agent. Notify is mobile-only.
2. **A governed write to the ITSM system.** The approval record must bind to the tool authorizer, the incident or work-order id must flow back to the collaboration, and a re-delivered alert must not create a second ticket.
3. **A swappable target**, so a customer can use another ITSM in place of ServiceNow.
4. **A demo that runs in test mode.**

Items 1 and 2 are the same "Human Approval" building block that the strategy lists separately (Wave 1). The backlog also records it ("an approval step that extends ... Assign, Escalate, Notify to Teams, Slack and email", README backlog).

### Recommendation: keep, narrowed to the delta

- Ship the delta as building blocks:
  - **Human Approval**, over Teams, Slack, email and browser, bridged to `requestUserInput` or `Event.request`;
  - **a governed ITSM action step**.
- Rebuild the reference scenario **from PumpAITroubleshooting** and the Advanced Collaborations dispatch loop, rather than a new framework.
- Present Alert-to-Action as a field kit (blueprint plus demo) that shows how native patterns meet the two new blocks. Don't present it as a new event-to-action engine.
- Merge assets 4 and 5 into it as scenarios.

**Confidence: high** on the overlap. **Medium** on the size of the approval gap: CHATBOT inbound replies could serve as Teams or Slack approval with no new code, given an Azure bot.

### Questions for product management

- Is a browser, Teams or email version of Notify, or a general "human task" primitive, planned? If so, the main delta is product work.
- Is PumpAITroubleshooting maintained? It uses `gpt-3.5-turbo` and was last changed in January 2024. Would PM rather update it than see a new kit?
- Should ServiceNow be reached only through its own MCP server, or also through a supported REST or Camel path?
- Does Vantiq have internal or partner ServiceNow integrations, for example from Mitsuiwa field-service dispatch, that could be reused?

---

## 3. Email Triage Agent (deferred solution accelerator)

**Verdict: Assembled from OOTB parts.**

### What Vantiq does or ships natively

- **Mailbox reading.** The EMAIL source polls IMAP (new in 1.45) with these settings:
  - `folder`, `pollingInterval`, `maxMessagesPerPoll` and `includeAttachments`;
  - `postProcess` set to `markSeen`, `delete` or `move:<folder>`;
  - OAuth 2.0 tokens that the source fetches and refreshes itself.

  Delivery is at-least-once, keyed on `messageId`. Sources: `vantiq://via/sources/context/EMAIL.txt` §"Receiving mail: the `imap` block", §"Authenticating with OAuth 2.0"; `EMAIL-usage.txt` §"Receiving mail".
- **Attachments to the model.** Inbound attachments arrive as Temp Blobs and can go to an LLM directly as `file` or `image` blocks (`EMAIL-usage.txt` §"Inbound attachments"; `vantiq://via/llms/context/content.md`). Temp Blob storage needs the `documentExpansion` quota (`vantiq://via/common/context/quotas.md`).
- **Classification.** The Categorize component returns `category` and `categoryScores`. **"Classify-then-route — Categorize → Branch"** is a documented common composition (`vantiq://via/genaiflows/context/components/ai-patterns/categorize.md`; `vantiq://via/genaiflows/context/components/catalog.md` §"Common compositions").
- **Extraction and acting.** These use strict-typed GenAI flows (1.41), the SubmitPrompt and GenAIFlow VEH patterns, agents, and an EMAIL `PUBLISH` for replies.
- **Shipped demo.** "Building an Automated PDF Ingestion and Monitoring App" is a video only ([Vantiq Demos](https://vantiq.com/demos/)).
- **Our own Document Intake** already provides extraction with a review queue, verified on email text (internal README).

### The delta

There is no product-level delta. What would remain is a tuned category set, an evaluation set and reply drafting with approval, and the last of those is the Human Approval block.

### Recommendation: drop and replace with a how-to recipe

The recipe is:

1. An EMAIL source with an `imap` block.
2. A VEH on `/sources/<name>`.
3. A GenAI flow that runs Categorize, then Branch.
4. Document Intake for structured fields.
5. Agent or Human Approval for any action.

Publish it as an "email input" recipe for Document Intake rather than as an accelerator.

**Confidence: high.**

### Questions for product management

- Will `documentExpansion` get a non-zero default so that inbound attachments work without a system administrator?
- Is Microsoft 365 (Graph or EWS) mail on the roadmap beyond IMAP with XOAUTH2?

---

## 4. Video-alert verification and dispatch (idea)

**Verdict: Partly OOTB.**

### What Vantiq does or ships natively

| Capability | Native equivalent | Citation |
|---|---|---|
| Camera frames | VIDEO source: poll or SELECT frames from IP cameras, RTSP and files as Temp Blobs, with `saveAs`. It needs the Video Assistant service connector and the `documentExpansion` quota. | `vantiq://via/sources/context/VIDEO.txt`; `VIDEO-usage.txt` §"Polled source events"; quay.io publishes `vantiq/videoassistant` |
| Vision-language check of a frame | LLM prompts can reference a Temp Blob or Document image (1.44) or any file type (1.45). An NVIDIA NIM provider exists. | `vantiq://via/llms/context/content.md` §"References" ("a frame from a video source"); `vantiq://via/llms/manifest.txt` |
| Detector models | Open Inference Protocol over REMOTE (1.43). The Open Inference tutorial runs Triton image classification, and says only the image acquisition step changes for a VIDEO frame. | `vantiq://via/sources/context/openinference-usage.txt`; [Open Inference tutorial](https://dev.vantiq.com/docs/system/tutorials/openinference/index.html) |
| Built-in YOLO | The `TensorFlowOperation` service offers `processTempImage` (YOLO) and `executeTFModelOnTempImage`. **But `system.tensorflowmodels` reports "Support ... has not been installed" on test.vantiq.com.** There is also the `objectRecognitionSource` extension (YOLO). | Live: `system.services` and `system.tensorflowmodels` selects; [vantiq-extension-sources/objectRecognitionSource](https://github.com/Vantiq/vantiq-extension-sources/tree/master/objectRecognitionSource) |
| Tracking and zones | TrackMotion and WithinTrackingRegion VEH patterns, and the TrackingRegion contribution | `activity-pattern-list.txt` §"Analytics & ML"; [Contributions/TrackingRegion](https://github.com/Vantiq/Contributions/tree/master/TrackingRegion) |
| Camera-based alerting shipped before | **Back-to-Work Accelerator** (2020, "included free of charge with a standard Vantiq license"). It covers camera-based mask and PPE compliance, physical distancing and occupancy alerts. Blueprint exports run up to 1.41. | [vantiq.com/backtowork](https://vantiq.com/backtowork); [vantiq-blueprints/1.41/Back to Work](https://github.com/Vantiq/vantiq-blueprints/tree/master/1.41) |
| Dispatch | As for Alert-to-Action: Notify, Recommend, Escalate and Track | See asset 2 |

### The delta

1. **Verifying an alert raised by a third-party video management or analytics system.** This means taking the alert's timestamp and fetching a **clip or frame burst** around it; the VIDEO source returns single frames on a poll or query, not clips around an event time.
2. **A structured verdict**: confirmed, rejected or unverified, with reasoning.
3. **False-positive suppression metrics.**

NVIDIA's VSS blueprint ships this as an Alert Verification microservice ([NVIDIA docs](https://docs.nvidia.com/vss/3.1.0/alert-verification-service.html)). Vantiq could orchestrate it rather than rebuild it.

### Recommendation: merge into Alert-to-Action

Make it a "verify" stage. That stage is one GenAI Component that takes a frame set and a prompt and returns a verdict, plus an adapter for video management system webhooks. Don't build a separate solution accelerator.

**Confidence: medium.** Clip retrieval and the status of TensorFlow on SaaS weren't fully confirmed.

### Questions for product management

- Is TensorFlow model support (`system.tensorflowmodels`) deprecated on SaaS, and is it edge-only?
- Can the VIDEO source or the Video Assistant return a short clip or a frame burst for a time window?
- Is the Back-to-Work Accelerator retired? Should a refreshed camera-safety blueprint replace it?

---

## 5. Asset monitoring to work order (idea)

**Verdict: Assembled from OOTB parts.** Most of it is a Vantiq-published sample.

### What Vantiq does or ships natively

- **The pump-troubleshooting sample exists: `Vantiq/Contributions/PumpAITroubleshooting`.**
  - Its README calls it "a monitoring and field service application for industrial pumps".
  - A `Sim` client simulates out-of-range temperature or vibration.
  - The `IssueDetection` service tracks device status and raises an issue to `IssueManagement`.
  - The `InboundIssue` VEH opens a collaboration and queries `pumpIndex`, a semantic index over the pump manual `PWI_IOM.pdf`, for repair steps.
  - It sends the technician the `DeviceIssue` client through **Notify** (Vantiq Mobile) and supports follow-up questions and `PumpControl` status checks.
  - It requires 1.38, is listed in the IDE's contributions import list, and is in the 1.44 export ([vantiq-contributions/1.44](https://github.com/Vantiq/vantiq-contributions/tree/master/1.44)).
- **Native parts:**
  - VEH Threshold and Dwell;
  - partitioned-state services;
  - AnswerQuestion with semantic indexes;
  - Notify;
  - a REMOTE `PUBLISH` for a work-order API.

  Citations are the same as asset 2.
- **The agentic manufacturing case** (LS Thira-UTech) is video only. It names MES but no CMMS ([demo page](https://vantiq.com/demos/agentic-ai-in-manufacturing-demo/)).

### The delta

- Creating the CMMS work order. That is one REMOTE call, or an MCP tool call through the Tool component.
- Updating the sample to agents and current models.

Neither is a new capability.

### Recommendation: merge into Alert-to-Action

Make it Alert-to-Action's industrial reference scenario. Ask the owners to update PumpAITroubleshooting, which still uses `gpt-3.5-turbo`, instead of creating a second kit.

**Confidence: high.**

### Questions for product management

- Who owns Contributions, and will PumpAITroubleshooting be re-verified for 1.45? Could it be published as an assembly?
- Was the work-order step left out on purpose, because CMMS integration is partner territory?

---

## 6. CMMS action packs (Maximo, SAP) (idea)

**Verdict: Assembled from OOTB parts.**

### What Vantiq does or ships natively

- **REMOTE source.** It offers request documents, OAuth on-demand token fetch through a second REMOTE source, `@secrets()`, polling for status sync and `asFullResponse` (`vantiq://via/sources/context/REMOTE.txt` §"OAuth"; `REMOTE-usage.txt`).
- **GenAI Tool component.** It supports `mcpTools` with an `authorizer` for state-changing tools (`tool.md` §"MCP tools"; `llms/context/tools.md` §"Tool authorizer").
- **Camel connector.** It runs arbitrary Camel routes; `camel-olingo4` (OData, for example SAP S/4HANA APIs) and `camel-servicenow` exist at 4.4.3. There is no Maximo, SAP or ServiceNow Kamelet in the 4.4.3 set ([camelConnector README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelConnector); Maven Central check; [Kamelets v4.4.3](https://github.com/apache/camel-kamelets/tree/v4.4.3/kamelets)).
- **Vendor MCP servers.** Maximo has only community MCP servers, none from IBM (examples: [Maximo Enterprise MCP](https://socket.dev/pypi/package/maximo-enterprise-mcp), [glama.ai listing](https://glama.ai/mcp/servers/MaxisTechnology-Dev/Maximo-MCP)). No official SAP MCP server was found, which matches the strategy report.
- **Our own MCP Client Kit** already adds a server registry, allow-lists and a write-tool policy.

### The delta

- Per-vendor know-how: work-order field mapping, Maximo API-key and OSLC conventions, SAP CSRF-token and OData conventions, and status sync back from the CMMS.
- A test against real instances, which this group doesn't have.

Each of these is documentation and configuration, under a day per system for create-only.

### Recommendation: drop and replace with a how-to recipe

Write one recipe per CMMS, each using a REMOTE source or an MCP server with an authorizer. If Alert-to-Action needs a common shape, keep a canonical `WorkOrder` interface inside it.

**Confidence: medium.** Without Maximo or SAP test systems the effort can't be confirmed.

### Questions for product management

- Do any customers or partners (for example Electra or LS Thira-UTech) already have Maximo or SAP PM integrations that could be published as recipes?
- Is there a product position on SAP access through partner gateways versus direct OData?

---

## 7. Worker and field safety (idea)

**Verdict: Partly OOTB.** All the mechanics are native, and Vantiq has shipped a workplace-safety accelerator before. The delta is domain content, not platform capability.

### What Vantiq does or ships natively

- **Mechanics.**
  - Detection uses Threshold, Dwell and Missing for lost wearables.
  - Notify reaches the at-risk worker.
  - `Recommend.nearbyRecommendations` finds nearest rest areas or colleagues.
  - Track handles location (`level`, `destinationRadius`, `arrival` events).
  - Escalate and CloseCollaboration handle the auto-escalation and auto-close the heatstroke page describes.

  Sources: `activity-pattern-list.txt` §"Collaboration", §"User Interaction"; [Apps reference, Track and Recommend](https://dev.vantiq.com/docs/system/apps/index.html).
- **The same loop as a tutorial.** In Advanced Collaborations, a patient's heart rate signals distress. The handler ranks responders by distance, notifies them, waits, retracts and moves to the next, then assigns and tracks one to arrival ([tutorial](https://dev.vantiq.com/docs/system/tutorials/advancedcollaborations/index.html)).
- **Weather-triggered alerts** are in the WeatherEmergencyProject assembly tutorial.
- **A shipped safety accelerator.** The Back-to-Work Accelerator covers physical distancing, symptom detection (thermal and acoustic), contact tracing, access management, PPE compliance and asset monitoring. It came with blueprint plugins up to 1.41 ([vantiq.com/backtowork](https://vantiq.com/backtowork); [vantiq-blueprints](https://github.com/Vantiq/vantiq-blueprints/tree/master/1.41/Back%20to%20Work/plugins)).
- **The two demos** are videos. The heatstroke page says the app was "built in just one week" ([heatstroke](https://vantiq.com/demos/heatstroke-monitoring-and-prevention-for-field-operations/), [firefighter](https://vantiq.com/demos/firefighter-safety-monitoring-application/)). The firefighter demo is described as threshold-based mobile notifications with no AI.

### The delta

- The heat-stress risk model (four tiers, ML estimate of core body temperature).
- Wearable, drone and weather simulators.
- The command-center client.
- Packaging the existing demo projects.

None of this is a product gap.

### Recommendation: keep, narrowed to the delta

Do this only if the demo source projects can be obtained. Publish them as **blueprints** (patterns to study) in the Back-to-Work lineage, which stalled at 1.41. Include only the risk scoring and simulators. Don't build notification, escalation or tracking logic, which Notify, Track and Escalate already provide. Don't make it an installable assembly.

**Confidence: medium.** The internal demo projects weren't seen.

### Questions for product management

- Do the heatstroke and firefighter demo projects exist as importable source, and who owns them?
- Is Back-to-Work officially retired? Would PM accept a refreshed "Worker Safety" blueprint as its successor?
- Does Track (mobile location) remain supported for field workers without the Vantiq Mobile app?

---

## 8. OT connector packs and SAP through gateways (idea)

**Verdict: Partly OOTB** for the OT packs. The SAP part is not an asset.

### What Vantiq does or ships natively

- **Connector framework.** The EXTENSION source type ("Enterprise Connector") is built in (live: `system.sourceimpls` lists `EXTENSION`). The VIA doc tells developers to create the type from the connector's shipped `*Impl.json` (`vantiq://via/sources/context/EXTENSION.txt` §"The connector").
- **Vantiq-published, maintained connectors.**
  - [`opcuaSource`](https://github.com/Vantiq/vantiq-extension-sources/tree/master/opcuaSource) ships `opcuaImpl.json`. Its last test fix was in September 2026.
  - [`EasyModbusSource`](https://github.com/Vantiq/vantiq-extension-sources/tree/master/EasyModbusSource) ships `EasyModbusImpl.json`.
  - Both include Dockerfiles and gradle tasks to build and push images to *your own* registry.
- **The packaging pattern already exists.**
  - The `camelAssemblies` assemblies are published to the shared **`CamelCatalog`**, which is registered on test.vantiq.com (live `system.sharedcatalogs`).
  - Each one includes a `_Deployment.deployToK8s()` procedure that pulls a **public** connector image from quay.io.
  - `fhirAssembly` is another connector assembly ([camelAssemblies README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelAssemblies) §"Deploying the Camel Connector to Kubernetes").
- **OT through Camel.** OT protocols are reachable through the Camel connector's arbitrary routes. `camel-plc4x` (Modbus, S7 and others) exists at 4.4.3, and `camel-milo` (OPC UA) exists in Camel 4.x (Maven Central). This is untested with Vantiq.
- **OT through gateways.** The native MQTT, Kafka and AMQP sources cover OT data that a gateway publishes as MQTT or Sparkplug (`vantiq://via/sources/manifest.txt`).
- **SAP.** The Kamelet set has no SAP entry. SAP OData is reachable through REMOTE or `camel-olingo4`.

### The delta

1. **Public prebuilt OPC UA and Modbus images.** quay.io/vantiq publishes `camelconnector-source`, `videoassistant`, `genaiflowservice`, `pythonservice`, `unstructured-api` and `test-connector`, but no OPC UA or Modbus image (quay.io API check).
2. **Catalog assemblies with configuration properties and a K8s deployment procedure** for those two connectors, following the Camel template.

This is release engineering for the connector maintainers, not accelerator design.

### Recommendation: merge

Hand this to the vantiq-extension-sources maintainers. Ask them to publish OPC UA and Modbus images and assemblies to a shared catalog alongside `CamelCatalog`. For SAP, drop it as an asset: write a REMOTE OData how-to and treat gateway access as a partner-program item.

**Confidence: high** on the overlap. **Medium** on the Camel OT route, which wasn't tested.

### Questions for product management

- Why are OPC UA and Modbus not in a shared catalog with public images, as the Camel connectors are? Is that already planned?
- Which OT gateways (Kepware, Litmus, HiveMQ, Sparkplug) does Vantiq officially position?
- Is there an SAP partner connector, and who owns that relationship?

---

## Summary

| # | Asset | Verdict | Native or shipped overlap (key) | Delta | Recommendation | Confidence |
|---|---|---|---|---|---|---|
| 1 | Notification Hub | Partly OOTB | EMAIL, SMS, CHATBOT, REMOTE and PUSH sources; `Notification.sendPayloadToGroups`; Notify; Mock Mode | Outbound delivery log, error classification, retry with backoff | Keep, narrowed: "reliable outbound delivery"; add push; stop pitching channels | High (channels) / medium (gap) |
| 2 | Alert-to-Action | Partly OOTB | VEH detection, collaborations, Escalate, agents, `requestUserInput`, Tool with MCP plus authorizer; **PumpAITroubleshooting**; Advanced Collaborations tutorial | Approval outside the mobile app; governed ITSM write with correlation and idempotency; swappable target | Keep, narrowed: build Human Approval and an ITSM action step; reference kit from the pump sample; absorb assets 4 and 5 | High |
| 3 | Email Triage Agent | Assembled from OOTB parts | EMAIL IMAP, OAuth and attachments (1.45); Categorize then Branch (documented composition); file input to LLMs | None at product level | Drop; recipe on top of Document Intake | High |
| 4 | Video-alert verification | Partly OOTB | VIDEO source, image prompts from Temp Blobs, Open Inference, YOLO service (not installed on SaaS), TrackMotion; Back-to-Work camera modules | Clip or frame-burst verification of third-party alerts with a verdict; NVIDIA VSS already ships this | Merge into Alert-to-Action as a verify stage | Medium |
| 5 | Asset monitoring to work order | Assembled from OOTB parts | **PumpAITroubleshooting**: detect, collaboration, RAG on manual, Notify technician | CMMS call; update the sample | Merge into Alert-to-Action; update the sample | High |
| 6 | CMMS action packs | Assembled from OOTB parts | REMOTE with OAuth, Tool with MCP plus authorizer, Camel arbitrary routes | Vendor field mapping and auth know-how | Drop; one recipe per CMMS | Medium |
| 7 | Worker and field safety | Partly OOTB | Notify, Track, Recommend nearby, Escalate; Advanced Collaborations tutorial; **Back-to-Work Accelerator** | Heat-stress model, simulators, demo packaging | Keep, narrowed: blueprint from existing demo source only | Medium |
| 8 | OT connector packs and SAP | Partly OOTB (OT); SAP is not an asset | OPC UA and Modbus connectors with sourceimpl JSON; `CamelCatalog` packaging and K8s deployment; MQTT for gateways | Public OPC UA and Modbus images and catalog assemblies | Merge (connector team); drop SAP, write an OData recipe | High / medium |
