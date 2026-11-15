# OOTB audit: blueprints, edge packaging, Intersection Twin and existing Vantiq assets

Audited 2026-10-24 against Vantiq 1.45 (test.vantiq.com, build `1.45.0-SNAPSHOT`).

Scope:
- Part 1: the "Building on 1.45" blueprint, the Command-center blueprint, Edge packaging variants and the Intersection Twin (0.5.0).
- Part 2: every reusable asset Vantiq already publishes, mapped to the program's components.

The question for each asset is whether Vantiq already does it, or already ships it. The audit looked for overlaps; it did not try to defend the assets.

Verdict labels:
- **Already OOTB**: a shipped feature, or a Vantiq-published template, sample, guide or assembly, covers it.
- **Assembled from OOTB parts**: every piece is native, and wiring them together takes less than about a day.
- **Partly OOTB**: native features or existing material cover a large share, but the asset adds something real.
- **Not OOTB**: it needs substantial design or code beyond what exists.

## Method and evidence keys

**VIA platform docs.** Read through the `vantiq` MCP endpoint with `resources/read`, using the repo's `tools/sync_project.py` client. ReadMcpResourceTool wasn't available in this session, and the separate `vantiqVia` server failed authentication (HTTP 401). URIs are cited inline as `vantiq://via/...`.

**Live platform checks.** All read-only, run with `python -I` through `tools/sync_project.py`. Nothing was created, changed, connected or deleted, and the token was never printed.

| Key | Check | Result |
|---|---|---|
| L1 | `select system.catalogs` in `AssetReusability_Test`, `AssetReusability_Test2` and `AssetReusability_Catalog` | Each namespace has one catalog connection: `AssetReusability_Catalog` (catalogVersion 4). It is the host in `AssetReusability_Catalog` and a member in the other two. No other catalogs are connected. |
| L2 | `select system.sharedcatalogs` (from Test) | Two system-wide shared catalogs, both hosted on staging.vantiq.com:<br>- `CamelCatalog`, registered 2024-01-27: "assemblies for creating Camel Connectors".<br>- `VantiqComponentCatalog`, registered 2025-04-01: "Components that can be used in Clients, Event Handlers, and GenAI Flows", tags `#clients #themes #collaborationtypes #genaicomponents`.<br>Neither is connected. Listing their entries would need `Broker.connectToSharedCatalog`, which is a change, so their contents come from GitHub (P10, P11). |
| L3 | `select system.projects` in Test and Test2, plus catalogs and projects in `vantiqSandbox` | Test and Test2 hold only the 10 `com.vantiq.accel.*` assemblies and their own default projects. No Vantiq-published assembly is installed anywhere. `vantiqSandbox` has no projects and no catalogs. |

**Platform documentation.** Pages were fetched from dev.vantiq.com and test.vantiq.com `/docs/system/...`; the 1.45 notes come from test.vantiq.com.

| Key | Document | What it covers here |
|---|---|---|
| D1 | [Assemblies Reference Guide](https://dev.vantiq.com/docs/system/assemblies/index.html) and VIA `vantiq://via/projects/context/assemblies.md`, `assembly-interface.md`, `assembly-configurable-properties.md`, `assembly-configuration.md` | <ul><li>Packaging ("highly recommended").</li><li>Visible resources. The guide lists App Components, Clients, Client Components, Tests, Test Suites, Event Generators, Documents, Storage Managers, GenAI Components, LLMs and Types.</li><li>Configuration property types, required and default rules, and `configurationMappings`.</li><li>`ResourceConfig.get` and `getOrDefault`, `customGenerationProcedure` (starting from `AssemblyGeneration.generateAssemblyResourceConfigs`), `selectData`, `dependentAssemblies`, and the `_configProperties` endpoint.</li><li>`system.assemblyconfigs` generating `system.resourceconfigs` overlays, and "fetched with the `configure` option set to `true` reflects the configured values".</li><li>"Configure as Consumer", Assembly Integration Tests, and the interface as a contract ("only add to the Interface between versions").</li></ul> |
| D2 | [Catalog Reference Guide](https://dev.vantiq.com/docs/system/broker/index.html) and VIA `vantiq://via/catalogs/...` (`overview.txt`, `catalogFormat.txt`, `instructions/connect.txt`, `publish.txt`, `subscribe.txt`) | <ul><li>`Broker.createCatalog(name, allowEdge)` and `Broker.connect(token, uri, useVQS)` ("Set `useVQS` to `true` when connecting from an edge installation").</li><li>Shared (public) catalogs and `catalogPermissions`.</li><li>`Publisher.publishAssembly(..., changeLog, group)`, `Subscriber.installAssembly(name, catalog, configuration)`, and "assemblies are refreshed by reinstalling".</li><li>"Enabling Edge Connections" and "Connecting From an Edge Installation".</li></ul> |
| D3 | [MCP Server Guide](https://dev.vantiq.com/docs/system/mcpservers/index.html) | <ul><li>Endpoint `<vantiqServer>/mcp/<mcpServerResourceId>`.</li><li>A token with "the 'user' profile in the current namespace and 'expandedUser' in the system namespace".</li><li>An instructions document.</li><li>Prompt templates whose "substitution variables ... will be exposed as arguments".</li></ul> |
| D4 | [Agents guide](https://dev.vantiq.com/docs/system/agents/index.html) | <ul><li>Dispatch uses `io.vantiq.a2a.agentDispatch` "configured to use the model `openai/gpt-4.1`" with `VANTIQ_A2A_SECRET`.</li><li>"The LLM used for request dispatching can be reconfigured" through `https://vantiq.com/agents/requestDispatch`.</li></ul> |
| D5 | [LLM Reference Guide](https://dev.vantiq.com/docs/system/llms/index.html) and [Resource Reference Guide](https://dev.vantiq.com/docs/system/resourceguide/index.html) | <ul><li>Image and file references in prompts.</li><li>The `documentExpansion` quota: "the files referenced in one prompt can add up to at most three quarters of the quota". Temp Blobs need the quota.</li><li>Public documents: the `public/` prefix is served "without requiring an authenticated user via the URL `/ui/docs/NS/<namespace>/<relativePath>`", and "the `/docs` URI always require[s] authentication".</li></ul> |
| D6 | [API Reference Guide](https://dev.vantiq.com/docs/system/api/index.html) | "A request can target a specific namespace by either including the HTTP header `X-Target-Namespace` or using the `targetNamespace` URI parameter." |
| D7 | [VAIL Reference Guide](https://dev.vantiq.com/docs/system/rules/index.html) | <ul><li>"Package Scoping and Name Resolution": in a packaged rule, `/topics/sensor` and `Robots` are "automatically qualified with the package scope".</li><li>"To use a built-in service from a packaged resource, import it after the package line".</li><li>`search(str, pattern)`: "The pattern is a regular expression".</li></ul> |
| D8 | [Testing Reference Guide](https://dev.vantiq.com/docs/system/tests/index.html), [Event Generators](https://dev.vantiq.com/docs/system/eventgenerators/index.html) | `Test.startSourceMocking(sourceName, mockQueryProcedure, mockPublishProcedure)`; unit and integration tests; Event Generators for synthetic feeds. |
| D9 | [Vantiq Edge Reference Guide](https://dev.vantiq.com/docs/system/vantiqedge/index.html) | <ul><li>**Docker deployment** (recommended): 16 GB RAM and 64 GB disk, x86 required. It includes the GenAI Flow Service, Qdrant, Unstructured API and AI Assistant.</li><li>**Executable JAR**: 8 GB RAM and 32 GB disk. It "only supports the deployment of the Vantiq Edge server with MongoDB", with no AI Assistant, GenAI Flow Service or Qdrant.</li><li>Setup imports the `genAIFlowServiceEdge.zip` and `videoAssistantServiceEdge.zip` projects.</li><li>No clustering, Grafana or OAuth at the edge. The guide doesn't say how applications get onto an edge node.</li></ul> |
| D10 | [Deployment Tool User's Guide](https://dev.vantiq.com/docs/system/deploymentuser/index.html), [Deployment tutorial](https://dev.vantiq.com/docs/system/tutorials/deploymenttutorial/index.html) | Deploys a project to an environment of nodes, with partitions, deploy parameters, a "deploy as an assembly" checkbox and "Edit Assembly Configuration". The tutorial deploys to two cloud namespaces, not to an edge node. |
| D11 | [Client Builder User's Guide](https://dev.vantiq.com/docs/system/cbuser/index.html) and VIA `vantiq://via/clients/context/clients-overview.txt` | <ul><li>Widgets: DynamicMapViewer (Google Maps), FloorplanViewer, MapViewer, Canvas ("suitable for drawing custom graphics"), and StaticHtml "as the basis for your own custom widgets". There is **no 3D or WebGL widget**.</li><li>**Custom Assets**: "add 3rd party JavaScript libraries to your Client ... dynamically loaded into your Client at start time".</li><li>**Mark as Public** and Public Clients.</li></ul> |
| D12 | [Release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) | <ul><li>**1.34**: Public Catalogs and assembly change logs.</li><li>**1.35**: installed resources not editable; org admins can auto-install resources into new namespaces.</li><li>**1.37**: catalogs support edge nodes and VQS.</li><li>**1.42**: Public Catalog discovery UI; NLP moved to the `com.vantiq.nlp.NaturalLanguageProcessing` assembly "in the component public catalog".</li><li>**1.44**: dependent assemblies; MCP servers; "Design Model templates have been removed as an option when creating new Design Models".</li><li>**1.45**: file references in prompts; McpResource, PromptFromMcp and McpList components; EMAIL IMAP, OAuth and attachments; the Deployment Tool deploys dependent projects; catalog preview with change history.</li></ul> |
| D13 | [Server Development Standards](https://community.vantiq.com/docs/vantiq-developers-guide-series-server-development-standards/) ([PDF](https://community.vantiq.com/wp-content/uploads/2025/04/VANTIQ-Developers-Guide-Server-Development-Standards-V1.0.pdf), v0.3, 2025-03-17) | <ul><li>"All server-side resources should be in a package"; lowercase reversed-domain packages; PascalCase resources and camelCase properties.</li><li>A description on every procedure, parameter and event; unit tests for every public procedure; test services in a `Test` sub-package; mock services for sources.</li><li>"Replication Factor ... set to 1 in an Edge/Standalone environment".</li><li>"Public documents should be avoided and if they are used, they should only be used in conjunction with public clients."</li></ul> |
| D14 | [Developers Guide: Introduction to Vantiq Development v2.0](https://community.vantiq.com/wp-content/uploads/2026/03/VANTIQ-Developers-Guide-Introduction-to-Vantiq-Development-v2.0.pdf) (2026-03-30), and VIA `vantiq://via/designmodels/context/intro-guide.txt` and `designing-guide.txt` | Situational awareness, human in the loop, AI agents as role participants, built-in escalation, service types, the design-model workflow, deployment partitioning and Grafana monitoring. |
| D15 | [GenAI Builder Guide](https://dev.vantiq.com/docs/system/genaibuilder/index.html) | <ul><li>"GenAI Flow Task Auditing ... create a permanent record of the execution of specific tasks".</li><li>The Tool component's `authorizer`.</li><li>The NeMoGuardrails, Categorize, RAG and MCP components.</li></ul> |

**Public sources**

| Key | Source | Content |
|---|---|---|
| P1 | [vantiq.com/smart-cities](https://vantiq.com/smart-cities/) | Use cases: "Intelligent Traffic Lights", real-time traffic detection and digital twins. No architecture, no 3D, no command-center content. |
| P2 | [vantiq.com/demos](https://vantiq.com/demos/) | 13 demos, all "Watch now" videos. Nothing can be downloaded or imported. |
| P3 | [vantiq.com/repository](https://vantiq.com/repository/) categories ([public-safety](https://vantiq.com/repository/public-safety/), [smart-city](https://vantiq.com/repository/smart-city/), [manufacturing](https://vantiq.com/repository/manufacturing/), [defense](https://vantiq.com/repository/defense/), [other](https://vantiq.com/repository/other/)) | Video demos and 2-pagers. Relevant items:<ul><li>Police Real-Time Command and Control System Demo</li><li>Smart City Demo</li><li>Quezon City incident monitoring ("single command platform")</li><li>Tollway License Plate Recognition and Traffic Operations</li><li>Heatstroke and Firefighter Safety</li><li>T-Mobile Retail Security (camera feeds to alerts)</li><li>Smart Oil Rig</li><li>Energy and Utility (predictive maintenance, crew dispatch)</li><li>Drone threat detection</li><li>Ambulance coordination</li><li>Patient discharge</li></ul> |
| P4 | [Public Safety 2-pager](https://community.vantiq.com/wp-content/uploads/2026/05/Vantiq-Public-Safety-2-pager-3.pdf) (May 2026, page images read) | <ul><li>Use cases: "National-to-Individual Command & Control", "Multi-Domain Command & Control", "Multi-Drone Command & Control", and "hospital control centers".</li><li>Deployments: "Real-Time Traffic Management System (Texas A&M Transportation Institute & Vantiq)", which "coordinates sensors, V2X, and AI to dynamically adjust signals"; NEC and KAFD; D-Resilio.</li></ul> |
| P5 | [D-Resilio 2-pager](https://community.vantiq.com/wp-content/uploads/2026/05/Vantiq-D-Resilio-2-Pager-2.pdf) (May 2026, page images read) | A "Disaster Response Solution" brief with a conceptual flow:<ul><li>Inputs: 9 feeds (seismic, social, satellite, flood, mobile spatial, weather, roadway, dispatch and medical, drone).</li><li>Center: "AI-Driven Disaster Response Command & Control Platform".</li><li>Outputs: citizen alerts, autonomous response actions and emergency services coordination.</li></ul>It also has six core features and metrics. It is not a technical architecture. |
| P6 | [Huron collaboration release](https://vantiq.com/news/vantiq-and-huron-collaborate) (2025-02-04) | Agentic AI for hospital operational and clinical command centers. No architecture and no outcomes have been published since. |
| P7 | [GitHub Vantiq org](https://github.com/Vantiq), [API repo list](https://api.github.com/orgs/Vantiq/repos?per_page=100) | 38 public repos, listed 2026-10-24. The repos with assets are in Part 2. |
| P8 | [Vantiq/Contributions](https://github.com/Vantiq/Contributions) and [vantiq-contributions](https://github.com/Vantiq/vantiq-contributions) | <ul><li>Importable from the IDE (Projects > Imports > contributions): GoogleAPIs, GoogleMapsAPI, IntroductoryStarter, PublicUserRegistration, PumpAITroubleshooting, TrackingRegion and WeatherEmergencyProject.</li><li>Also in the repo: DockerMonitor, GPSSetup, MultiSelect1 and TripPlanner.</li><li>Deprecated as of 1.43: MSFaceAPIs, TwitterAPI and VisionDemo.</li><li>Versioned exports run 1.28 to 1.44; there is **no 1.45 folder**.</li></ul> |
| P9 | [Vantiq/Blueprints](https://github.com/Vantiq/Blueprints) (last commit 2020-06-29) and [vantiq-blueprints](https://github.com/Vantiq/vantiq-blueprints) (1.28 to 1.41, last push 2025-01-21) | <ul><li>The "Back-To-Work Accelerator" and its plugins.</li><li>The "Field Service Management" blueprint, in Blueprints only.</li></ul> |
| P10 | [Contributions/ComponentAssemblies](https://github.com/Vantiq/Contributions/tree/master/ComponentAssemblies) | <ul><li>The assemblies "imported into the Vantiq public clouds as a Public Catalog", which is `VantiqComponentCatalog` (L2).</li><li>GaugeWidgets and StatisticsWidget client components; 5 themes; GenAIBasics (`analyzeConversation`).</li></ul> |
| P11 | [vantiq-extension-sources](https://github.com/Vantiq/vantiq-extension-sources) and its [camelAssemblies README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelAssemblies) | <ul><li>Extension sources: CSV, EasyModbus, JDBC, JMS, OPC UA, Object Recognition, Python Exec and UDP.</li><li>Assemblies: `camelConnector`, Kamelet-generated assemblies for `CamelCatalog`, `fhirAssembly` and `nlpAssembly`.</li><li>The Camel 4.4.3 Kamelet catalog has 239 Kamelets, among them salesforce-*, slack-*, jira-*, mail-imap-source, ms-exchange-online-imap-oauth-source, mail-sink, mqtt*, kafka* and telegram-*. It has **none for SAP, ServiceNow, Maximo, OPC UA, Modbus or Teams** (checked against [apache/camel-kamelets v4.4.3](https://github.com/apache/camel-kamelets/tree/v4.4.3/kamelets)).</li></ul> |
| P12 | [Vantiq/vantiq-tutorials](https://github.com/Vantiq/vantiq-tutorials) and [Vantiq/Tutorials](https://github.com/Vantiq/Tutorials) | 1.44 exports of 19 tutorials, among them Assembly, App Components, Advanced Collaborations, Introduction to Collaboration, GenAI Builder, Conversation, Open Inference, Floor Plan, Deployment and the test tutorials. |
| P13 | Community docs: [Developer Guides](https://community.vantiq.com/docs/category/developer-guides/), [Operations](https://community.vantiq.com/docs/category/operations-management/) (including [Production Applications Best Practices](https://community.vantiq.com/docs/production-applications-best-practices/)) and [Academy AI Developer path](https://community.vantiq.com/groups/ai-developer) | <ul><li>Server and Client Builder development standards; the Developers Guide series.</li><li>Production best practices: no assemblies, catalog, edge or secrets content.</li><li>Academy courses: Applications Developer Foundations, Introduction to Generative AI, GenAI Builder, App & GenAI Components, and Advanced GenAI Applications. Lab projects are behind a login.</li></ul> |

**Internal material (not published).** The T-Mobile San Jose pilot lives in `..\T-Mobile San Jose Pilot\TMO_SanJose`:
- It is an ordinary project, not an assembly: "Meridian Ave Smart Corridor (T-Mobile Kinetic Edge x City of San Jose)", covering 8 intersections.
- It has 41 `CorridorOrchestrator` procedures, among them `planModel`, `greenWaveModel`, `whatIfPlans`, `getTimingView` and `requestTimingPlan`.
- Its types include `Intersection`, `TimingPlan` and `WindowPlan`.
- `SmartCorridor.html` is a 279 KB page built on three.js r128.

---

## Part 1: Per-asset audit

### Summary

| Asset | Status | Verdict | Recommendation | Confidence |
|---|---|---|---|---|
| "Building on 1.45" blueprint | In development | **Partly OOTB** | Keep, narrowed: 1.45 errata and field notes only, linking the official guides for everything else | High that roughly a third of the material duplicates the docs; medium that the rest is new |
| Command-center blueprint | Idea | **Partly OOTB** | Merge into Alert-to-Action, as a design model and architecture section | Medium |
| Edge packaging variants | Idea | **Assembled from OOTB parts** | Drop and replace with a link, plus an "Edge" row in every asset README | Medium-high |
| Intersection Twin 0.5.0 | Built | **Not OOTB** for the 3D view and the signal-plan model. The data plane is assembled from OOTB parts, and the delivery duplicates Public Clients and Custom Assets. | Keep, narrowed: a mobility demo kit, re-hosted as a Vantiq Client | High |

---

### 1. "Building on 1.45" blueprint (in development)

Publishes `standards/ASSET_STANDARDS.md` (v0.4) and `docs/FINDINGS-1.45.md` as a field guide.

**Verdict: Partly OOTB.** About a third of the standards restate Vantiq's own documentation. The rest consists of genuine 1.45 bugs, documentation errors, and install-time behaviour found empirically, and none of that is documented anywhere checked.

#### Native or existing coverage, section by section

| Program content | Existing Vantiq coverage | Status |
|---|---|---|
| Standards §1: catalog setup (bootstrap token, `Broker.connect`, publish and install commands), and FINDINGS F14 | D2: connect.txt, publish.txt, subscribe.txt; Catalog Reference Guide "Connecting To A Catalog" | **Duplicate.** Only the B4 detail is new (requested token type and expiry are ignored). |
| Standards §2: package everything, PascalCase and camelCase, package roots | D1: "highly recommended ... Packages"; D13 §2.1, §3, §3.3 | **Duplicate.** The program's naming differs from D13: D13 uses `AlertManagementService`-style suffixes and `template/` document paths. The flat-name exception for MCP prompts (B1) is new. |
| Standards §3: `visibleResources`, configuration property rules, `dependentAssemblies`, `selectData`, `customGenerationProcedure` | D1 (all VIA assembly docs) | **Duplicate**, with one error. §3 lists 9 visible types and omits Tests, Test Suites and Event Generators, which D1 allows. |
| Standards §3: don't list generated resources; the IDE rewrites the project and drops `importedProject` (F18, A-F4, R6, C7) | Not found in D1, D12 or VIA project docs | **New** |
| Standards §3: house conventions (`healthCheck`, README document, `accelVersion`, `#tags`) | None. These are program conventions. | Program style, not platform knowledge |
| Standards §4: configuration targets per resource type, `_configProperties`, `ResourceConfig.getOrDefault`, assemblyconfigs producing resourceconfigs overlays, configured view (F7, F15, N3) | D1: `assembly-configurable-properties.md` and `assembly-configuration.md` ("A resource fetched with the `configure` option set to `true` reflects the configured values") | **Duplicate** |
| Standards §4: what each resource actually exposes. An LLM exposes only `apiKeySecret`; an MCP server, semantic index and GenAI flow expose nothing; agents can't change dispatch (F1, F2, R8, A-F3). | The endpoint is documented in D1; the outcomes are not | **New** (empirical) |
| Standards §4: a Secret-typed property can't map to source credentials and needs a `customGenerationProcedure` (N1, N2); install doesn't check that Secrets exist (N13); LLMs cache the old Secret value (B6) | D1 lists `Secret` only as a type, with no guidance | **New, and the most valuable part** |
| Standards §5: files and images in prompts, and the `documentExpansion` limit of about 3.75 MB (I1, I-contract) | D5: "at most three quarters of the quota"; D12 1.45 | **Duplicate.** The 3.75 MB figure is three quarters of the quota. |
| Standards §5: point agent dispatch at the Foundation LLM with `agentExtensionConfig` (A-F1) | D4: "The LLM used for request dispatching can be reconfigured" | **Duplicate.** New: that the setting survives install, and that the shipped dispatch model is `gpt-5.4-mini`, not D4's `gpt-4.1` (B9). |
| Standards §5: prompting, RAG floor, categorize names, NeMo cost (A-F11, R5, G3, G1) | Not platform docs | New, but specific to gpt-4.1-mini and `text-embedding-3-small`, so it will go stale |
| Standards §6: a description on every procedure and parameter, public versus private, tests for public procedures, mocked sources (also §9.7) | D13 §4.6, §5.1.1, §5.1.3, §5.3.2; D8 `Test.startSourceMocking` | **Duplicate** |
| Standards §6: imports inside packages, packaged rules qualifying topic names, one-time `PUBLISH ... SCHEDULE` (R2, N8, N12, N16) | D7: "Package Scoping and Name Resolution", the import guidance and the scheduling guidance | **Duplicate** |
| Standards §6: VAIL runtime defects (B7, B8, B11, B13, dynamic `EXECUTE`, MessageFormat quotes, reserved words) | Not documented | **New** |
| Standards §6: `search()` doesn't take `regExp()` (B12) | D7 says the "pattern is a regular expression" | **New.** It is a documentation or behaviour bug. |
| Standards §7: MCP endpoint `/mcp/<id>`, `user` plus `expandedUser`, the instructions document | D3 | **Duplicate** |
| Standards §7: MCP servers can't go in an assembly (B3); a null field breaks the endpoint (B5); prompts need flat names (B1); tool naming and the 45-character limit (F5); hidden documents are served (F17); servers survive reinstall (F21) | Not documented | **New** |
| FINDINGS F19: prompt arguments aren't derived from `${...}` | D3 says the variables "will be exposed as arguments" | **New.** It contradicts the guide, which makes it a bug report. |
| FINDINGS F9: "The REST API always uses the token's default namespace, and `?namespace=` is rejected" | D6: `X-Target-Namespace` header or `targetNamespace` parameter | **F9 is wrong.** The twin's F-T12 later used the header. Correct or delete F9 before publishing. |
| Twin F-T11: public documents and the `/ui/docs/NS/...` route | D5 (exact URL form, "`/docs` ... always require authentication"); D13 §3.4.1 | **Duplicate** |
| F16 visibility on install; installed resources read-only (A-F16); reinstall to update | D1, D2, D12 1.35 | **Duplicate** |
| Standards §8: the interface as a contract; `changeLog` on publish | D1, D2, D12 1.34 | **Duplicate**, except for the semver convention |
| Standards §9: testing gate (manual publish, then install in a second namespace) | D1 "Configure as Consumer" and "Assembly Integration Tests"; D8; D10 test settings | **Partly duplicate.** The program ignores native integration tests, which can configure an assembly under test. |
| Standards §10: `vantiq import metadata`; `sync_project.py` because snapshot download returns 404 (B2) | CLI guide; VIA `project-import.md` | Import is duplicate; B2 and its workaround are new |
| `dependentAssemblies` behaviour with an existing dependency, and the author-namespace save error (R1) | D1 doesn't say how a dependency's configuration is supplied | **New** |

Rough tally:
- **Standards:** §1, §2, §6 style rules, the §4 mapping targets, the §7 basics and §8 restate the docs.
- **FINDINGS:** all 14 B items and about half of the F table are new (F3–F6, F8, F11–F13, F17, F19–F21 and parts of F1 and F2). F7, F14, F15 and F16 are documented, and F9 is wrong.

#### The delta

- A list of 1.45 defects and documentation errors, each with a workaround: B1–B14, B12, F19 and the gpt-4.1 drift.
- Install-time behaviour nobody documents:
  - Secrets in source credentials, and the LLM Secret cache.
  - What `_configProperties` actually returns per resource.
  - Generated resources and the IDE round trip.
  - `dependentAssemblies`.
- How MCP servers behave when packaged.

#### Recommendation: Keep, narrowed

1. Ship only the new items, as "Vantiq 1.45 errata and field notes". Each item links to the official section it amends: D1, D2, D3, D4, D7 or D13.
2. Replace §1, §2, the §4 targets, §6 style and §8 with links.
3. **File B1–B14, F19 and B12 with product first.** Re-check them on 1.45 GA before publishing, because every finding comes from `1.45.0-SNAPSHOT` commit `fefd558` and some may already be fixed. A field guide built on snapshot bugs goes stale at GA.
4. Fix F9 and the §3 visible-types list.
5. Reconcile with D13 or list the deviations explicitly. For example, D13 says to use public documents only with public Clients, and the Intersection Twin doesn't.
6. Move the house conventions (`healthCheck`, README, version tags) to the program's contributor guide. They aren't platform knowledge.

**Confidence.**
- High for the duplicates: each one is quoted from a live doc page.
- Medium for "new": absence was checked in D1–D15 and the release notes, but not in login-gated Developer Hub articles or internal engineering wikis.

**Questions for product management**
1. Have B1–B14 been filed and triaged? Which are fixed in 1.45 GA?
2. Should the Server Development Standards (D13, v0.3, March 2025) gain an assemblies and catalogs section, instead of the field publishing a parallel standard?
3. Who fixes the documentation errors: the agents guide (`gpt-4.1`), the MCP guide (prompt arguments) and the VAIL guide (`search()`)?
4. Will a 1.45 export land in `vantiq-contributions`, which currently stops at 1.44? Should the errata live there?

---

### 2. Command-center blueprint (idea)

A reference architecture written up from the D-Resilio and hospital command-center patterns.

**Verdict: Partly OOTB.** Vantiq already publishes command-and-control solution briefs, video demos and generic architecture guidance. What it doesn't publish is a technical, resource-level reference architecture.

#### Native or existing coverage

- **Solution briefs.**
  - P4, the Public Safety 2-pager: "National-to-Individual Command & Control", "Multi-Domain Command & Control" and "Multi-Drone Command & Control", plus the TTI traffic, NEC and KAFD, and D-Resilio deployments.
  - P5, the D-Resilio 2-pager: a conceptual architecture diagram (9 feeds into a "Command & Control Platform", out to 3 kinds of action), six core features and metrics.
  - The [D-Resilio case study](https://vantiq.com/case-studies/d-resilio-case-study/).
- **Video demos (P3).**
  - Police Real-Time Command and Control System Demo: "one real-time operational view".
  - Smart City Demo: "single real-time operational view".
  - Quezon City Real-Time City Incident Monitoring: "single command platform".
  - Disaster Management Demo; Coordinating Ambulance Transport; Patient Discharge Management.
- **Hospital pattern.** Only the Huron press release exists (P6). No architecture, deployment or outcome has been published.
- **Generic architecture.** D14, the Developers Guide v2.0, and the VIA design-model guides cover:
  - situational awareness, human in the loop, AI agents as role participants and built-in escalation;
  - service types (integration, business, utility, data, agent);
  - the design-model workflow, deployment partitioning and Grafana monitoring.

  That is most of the generic substance a command-center blueprint would contain.
- **Native architecture artefact.** Design models (`system.designmodels`) are the product's own way to express an application's architecture. They can be shipped in a project or assembly. Design Model templates were removed in 1.44 (D12).

**Not found:**
- a component- or resource-level command-center architecture (which sources, services, collaborations, agents, clients and catalogs, with scaling, HA and an edge or cloud split);
- anything importable.

#### The delta

A resource-level architecture that maps a command center onto Vantiq resources and onto the program's own assets: Alert-to-Action, Notification Hub, Approval step, Agent audit trail and Edge. That is real, but it is a document layered over existing collateral.

#### Weak points a PM will raise

- **D-Resilio is NTT Data's platform.** Writing up its internals needs NTT Data's consent. The public 2-pager is all Vantiq can freely use.
- **The hospital command-center pattern has no public deployment.** Huron is an advisor, and nothing has been published since February 2025.
- **Two patterns, one owned by a partner and one unproven,** are a thin basis for a "reference" architecture.

#### Recommendation: Merge

- Fold the content into Alert-to-Action (the flagship) as its reference architecture.
- Ship it as a design model inside that assembly plus one architecture section in its README, linking P4, P5 and D14.
- Don't publish a standalone blueprint.

**Confidence: Medium.** The partner Sales Hub and parts of the Developer Hub are behind a login, and the partner deck mentions forthcoming "co-sell assets". Sales Engineering may already hold command-center architecture slides that this audit couldn't see.

**Questions for product management**
1. Do Sales Engineering or product marketing already have a command-center technical architecture behind P4 and P5?
2. May field material describe D-Resilio beyond the public 2-pager?
3. Is the hospital command center an active pipeline, or only the 2025 Huron announcement?
4. Would a design model shipped in Alert-to-Action satisfy the need for a "blueprint"?

---

### 3. Edge packaging variants (idea)

Package the accelerators for Vantiq Edge variants: the Docker edge package and the 8 GB edge JAR.

**Verdict: Assembled from OOTB parts.** The same assemblies install on an edge node through the catalog or the Deployment Tool, so nothing needs repackaging. What's missing is a per-asset compatibility note.

#### Native or existing coverage

- **Assemblies are the documented unit for edge.** VIA `assemblies.md` says to publish an assembly "when consumers need to run and own the resources locally (e.g. ... run them offline/at the edge)".
- **Catalog edge connections (D2, D12 1.37).**
  - `Broker.createCatalog(name, allowEdge)`.
  - `Broker.connect(token, uri, useVQS)`, with `useVQS: true` from an edge installation.
  - The "Enabling Edge Connections" and "Connecting From an Edge Installation" sections.
  - Installing an assembly is then the ordinary `Subscriber.installAssembly`.
- **Deployment Tool (D10).**
  - Deploys a project to an environment of nodes, with partitions, deploy parameters, a "deploy as an assembly" checkbox and "Edit Assembly Configuration".
  - Since 1.45, it deploys dependent projects automatically.
- **CLI.** `vantiq import metadata` loads the export folders onto any server, and the CLI can be downloaded from the Edge edition (D12 1.37).
- **Edge variants are already defined by product (D9).**
  - Docker: 16 GB, with the GenAI Flow Service, Qdrant, Unstructured API and AI Assistant.
  - JAR: 8 GB, server and MongoDB only, with no GenAI Flow Service or Qdrant.
  - Edge setup imports the `GenAIFlowService` and `VideoAssistant` service-connector projects.
- **Edge tuning.**
  - D13 §5.1.2.1 sets replication factor 1 at the edge.
  - The accelerators already expose `replicationFactor` as install-time configuration (standards §4, verified), so no variant is needed for that.

#### The delta (small)

1. **A compatibility matrix.**
   - Assets that need the GenAI Flow Service or Qdrant can't run on the JAR edge: AI Foundation, Document Q&A, Document Intake, Guardrails, Agent Starter Kit and MCP Client Kit. FINDINGS F12 shows LLM calls go through the GenAI Flow Service.
   - Notification Hub and the Intersection Twin's data plane should run on the JAR.
   - The MCP Server Kit on the edge is untested.
2. **Disconnected sites.**
   - AI Foundation calls OpenAI over the internet; a local model belongs in AI Foundation variants, using Open Inference or another provider in D5.
   - The twin loads three.js from cdnjs; its README already says to host a copy.

Neither point needs separate packages.

**Not verified:** no edge installation was available. Catalog install over VQS, MCP servers on the edge, and the JAR running Notification Hub were all untested.

#### Recommendation: Drop and replace with a link

- Link D9, D2 (edge connection) and D10.
- Add an "Edge" row (Docker, JAR, disconnected) to each asset's README.
- Fold the local-model need into AI Foundation variants.

**Confidence: Medium-high.** The mechanisms are documented and clear, but nothing was tested on an edge node.

**Questions for product management**
1. Which edge targets matter to customers: Docker at 16 GB, the JAR at 8 GB, or partner appliances such as C4i VANGUARD or Daol_Fusion?
2. Is fully disconnected operation a requirement? If so, which local LLM is supported at the edge?
3. Is there an edge test box with a catalog that allows edge connections?
4. Do MCP servers and agents run on Vantiq Edge?

---

### 4. Intersection Twin (built, 0.5.0)

Folder `com.vantiq.accel.mobility.IntersectionTwin`.

**Verdict: Not OOTB** for the parametric 3D intersection view and the signal-plan model.

Two caveats a PM will raise:
- The data plane (types, `ingest`, topic and REST reads) is **assembled from OOTB parts**.
- The delivery (a standalone public document asking for a token) **duplicates Public Clients and Custom Assets** and goes against Vantiq's own Server Development Standards.

#### Native or existing coverage

- **Vantiq Clients (D11).**
  - There is no 3D or WebGL widget.
  - 2D options: DynamicMapViewer (Google Maps, markers, data streams), FloorplanViewer (an image with live markers) and MapViewer.
  - Canvas is "suitable for drawing custom graphics", and StaticHtml can be "the basis for your own custom widgets" bound to a data stream.
  - **Custom Assets** load third-party JavaScript such as three.js "at start time".
  - **Mark as Public** runs a Client anonymously.
  - Client Components package reusable UI and can be published to catalogs.

  Together these give a native way to host the same three.js scene inside a Vantiq Client.
- **Published samples.**
  - [Floor Plan tutorial](https://dev.vantiq.com/docs/system/tutorials/imagemaptutorial/index.html): FloorplanViewer driven by Event Generators.
  - [GoogleMapsAPI](https://github.com/Vantiq/Contributions/tree/master/GoogleMapsAPI): DynamicMapViewer extended with heat maps, markers and shapes.
  - [TrackingRegion](https://github.com/Vantiq/Contributions/tree/master/TrackingRegion): region-editor client components.
  - [GPSSetup](https://github.com/Vantiq/Contributions/tree/master/GPSSetup).

  These are the 2D alternatives.
- **Smart-city and traffic material.**
  - The "Intelligent Traffic Lights" use case (P1).
  - The Smart City Demo and the Tollway LPR and Traffic Operations video (P3).
  - The TTI "Real-Time Traffic Management System" that "dynamically adjust[s] signals" (P4).

  All of these are marketing or video. **There is no traffic or intersection template on GitHub, in the tutorials or in a catalog**, and no traffic assembly is visible from the sandbox (L2, L3). `CamelCatalog` and `VantiqComponentCatalog` couldn't be listed (L2), but their GitHub sources contain nothing traffic-related (P10, P11).
- **The T-Mobile San Jose pilot (internal).**
  - An 8-intersection corridor project with green-wave, what-if and timing-plan procedures, and a three.js r128 `SmartCorridor.html`.
  - The twin's own README says "The pilot drew one fixed intersection". It is field-built and unpublished, so it doesn't make the twin OOTB.
  - The pilot is still the closer fit for a corridor or operator story, which the twin dropped.
- **Synthetic feeds.**
  - Event Generators and Captures (D8). The program's own backlog says "Demos use Event Generators and Captures, not a new simulator", yet the twin ships its own simulator.
  - The simulator is signal-plan-aware, which Event Generators can't be, so it is only partly replaceable.
- **Standards conflict.**
  - D13 §3.4.1: "Public documents should be avoided and if they are used, they should only be used in conjunction with public clients."
  - The twin's viewer is a `public/` document with no public Client (NOTES design decisions 3 and 14). The `/ui/docs/NS/...` behaviour the twin "found" (F-T11) is documented in D5.

#### The delta

None of the following exists natively or in published material:
- intersection geometry from data: 2 to 6 legs at any angle, lanes and destinations, medians, and either driving side;
- 3D rendering of counts as queues, with signal heads and pedestrian signals;
- phase-based signal plans and their editor;
- a plan-aware simulation, identical on the server and offline in JS;
- a layout editor.

Size: about 2,800 lines of VAIL and a 166 KB viewer.

#### Weak points a PM will raise

- **It's a vertical demo, not an accelerator.** One pilot is the only demand evidence, and it overlaps none of the other 24 components.
- **It bypasses the platform's UI layer.**
  - It uses a standalone page instead of a Client.
  - It takes a bearer token in the page and stores it in `sessionStorage`.
  - It depends on three.js r128 (2021) from cdnjs.
- **"Twin" overstates it.** It draws counts; it has no controller integration (NTCIP), no calibration and no basemap, even though DynamicMapViewer exists.

#### Recommendation: Keep, narrowed

Position it as a **mobility demo kit**, not a core accelerator.

1. Re-host the viewer as a Vantiq Client: a Canvas or StaticHtml widget with three.js as a Custom Asset, packaged as a Client Component. Use a Public Client only if the demo has to be anonymous.
2. Retire the public-document route.
3. Add a DynamicMapViewer corridor view.
4. Document Event Generators for replaying recorded feeds, and keep the plan-aware simulator only as a timing demo.
5. Decide whether the pilot's corridor features (green wave, what-if plans) are the more valuable asset.

**Confidence: High** that nothing OOTB or published provides a 3D or traffic intersection view: the docs, GitHub, the repository pages and the sandbox were all checked. **Medium** on other teams' unpublished demos.

**Questions for product management**
1. Is mobility or traffic a target vertical for the accelerator library, or one account's pilot?
2. Is a 3D, twin or WebGL widget on the Client Builder roadmap? (vantiq.com promotes "Digital Twins" (P1).)
3. Is hosting a token-prompting viewer as a `public/` document acceptable to security, given that D13 says not to?
4. Should the reusable asset be the pilot's corridor orchestration (signal timing plans, green wave, operator approval) rather than the single-intersection view?

---

## Part 2: Existing Vantiq-published assets and their overlaps

The program's component list has 25 entries: 9 built and 16 proposed. All are mapped below. **Strength** of overlap:
- **S**: covers the same job.
- **P**: covers a large part.
- **W**: adjacent or partial.

### 2.1 Importable or installable assets (templates, samples, assemblies, blueprints, tutorials)

| Asset | Channel and status | Link | What it is | Overlapping program components |
|---|---|---|---|---|
| PumpAITroubleshooting | Contribution, importable from the IDE, 1.38+ (1.44 export) | [GitHub](https://github.com/Vantiq/Contributions/tree/master/PumpAITroubleshooting) | Pump sensor simulation → `IssueDetection` → collaboration → semantic search over the pump manual → mobile notification to a technician → follow-up Q&A. "Not intended to be used as is". | Asset monitoring to work order (P), Alert-to-Action (P), Document Q&A (P), Event-to-agent bridge (W), Notification Hub (W) |
| TripPlanner | Contribution, repo only, 1.43+ | [GitHub](https://github.com/Vantiq/Contributions/tree/master/TripPlanner) | A planning agent plus three tool agents over A2A, with a client and a collaboration. "Very basic (and incomplete)". | Agent Starter Kit (S: template agent plus planner orchestrator), Event-to-agent bridge (W) |
| WeatherEmergencyProject (Assembly Tutorial) | Contribution, importable; tutorial 1.32–1.44 | [GitHub](https://github.com/Vantiq/Contributions/tree/master/WeatherEmergencyProject), [tutorial](https://dev.vantiq.com/docs/system/tutorials/assemblytutorial/index.html) | Weather source → detection app with a swappable App Component → collaboration → resident notification Client. Configurable properties for the component, source activation and theme. | Alert-to-Action (P), Notification Hub (W), "Building on 1.45" (P: the reference assembly-authoring example) |
| TrackingRegion | Contribution, importable, 1.38+ | [GitHub](https://github.com/Vantiq/Contributions/tree/master/TrackingRegion) | Four client components for editing tracking regions over an image or map | Worker and field safety (W: zones), Intersection Twin (W) |
| GoogleMapsAPI | Contribution, importable | [GitHub](https://github.com/Vantiq/Contributions/tree/master/GoogleMapsAPI) | DynamicMapViewer extended with the Google Maps API (heat maps, custom markers, shapes) | Intersection Twin (W: 2D map alternative), Command-center blueprint (W: operator map) |
| GPSSetup | Contribution, repo only | [GitHub](https://github.com/Vantiq/Contributions/tree/master/GPSSetup) | Converts XY image points to GPS for the ConvertCoordinates activity pattern | Intersection Twin (W) |
| IntroductoryStarter (Engine Monitor) | Contribution, importable (1.44 export) | [GitHub](https://github.com/Vantiq/Contributions/tree/master/IntroductoryStarter) | Starting project for the Introductory and System Model tutorials | Asset monitoring to work order (W) |
| DockerMonitor | Contribution, repo only | [GitHub](https://github.com/Vantiq/Contributions/tree/master/DockerMonitor) | Container resource monitoring client with alert ideas | Asset monitoring to work order (W) |
| GoogleAPIs, PublicUserRegistration, MultiSelect1 | Contributions | [GitHub](https://github.com/Vantiq/Contributions) | REMOTE sources for Google APIs; public sign-up Client; a multi-select widget example | None. PublicUserRegistration shows the public-Client pattern the twin should use (W). |
| VisionDemo, MSFaceAPIs, TwitterAPI | Contributions, **deprecated 1.43** | [GitHub](https://github.com/Vantiq/Contributions) | Vision and face API samples | Video-alert verification (W, deprecated) |
| VantiqComponentCatalog: GaugeWidgets, StatisticsWidget, 5 themes, GenAIBasics (`analyzeConversation`) | Public catalog on staging.vantiq.com, visible as a shared catalog (L2); Discover button since 1.42 | [GitHub source](https://github.com/Vantiq/Contributions/tree/master/ComponentAssemblies) | Client components, themes and one GenAI component that summarizes or analyzes a conversation | Command-center blueprint (W: dashboard widgets), Agent audit trail (W: `analyzeConversation`) |
| `com.vantiq.nlp.NaturalLanguageProcessing` | Component public catalog (D12 1.42); source in `nlpAssembly` | [GitHub](https://github.com/Vantiq/vantiq-extension-sources/tree/master/nlpAssembly) | Deprecated NLP ported into an assembly | Email Triage Agent (W: intent classification) |
| CamelCatalog: `camelConnector` plus Kamelet assemblies (Camel 3.21 and 4.4.3) | Public catalog on staging.vantiq.com, visible as a shared catalog (L2); connector deployed through K8s (`deployToK8s`) | [README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelAssemblies) | Generated `_source` and `_sink` assemblies, among them slack, mail-imap, ms-exchange-online-imap-oauth, mail-sink, jira, salesforce, mqtt, kafka, aws-* and azure-*. **No SAP, ServiceNow, Maximo, OPC UA or Modbus.** | OT connector packs and SAP (P: MQTT and Kafka only), CMMS action packs (W: Jira and Salesforce, no Maximo or SAP), Notification Hub (P: Slack, mail, Telegram sinks), Email Triage Agent (P: IMAP and Exchange sources) |
| Extension sources: OPC UA, EasyModbus, JDBC, JMS, CSV, UDP, Object Recognition, Python Exec | Open-source SDK and connectors, active September 2026 | [GitHub](https://github.com/Vantiq/vantiq-extension-sources) | Java and Python extension-source SDKs and ready connectors | OT connector packs and SAP (S for OPC UA and Modbus; no SAP), Video-alert verification (W: Object Recognition), Edge (W) |
| `fhirAssembly` | Open source, "preliminary" | [GitHub](https://github.com/Vantiq/vantiq-extension-sources/tree/master/fhirAssembly) | FHIR R4 integration assembly | Command-center blueprint (W: hospital pattern) |
| Service connectors: MongoDB Atlas, plus Java and Python SDKs | Open source | [GitHub](https://github.com/Vantiq/vantiq-service-connectors) | Service-connector framework | OT connector packs (W: the packaging pattern) |
| `unstructured-api` (fork) | Open source; ships in the Docker edge package (D9) | [GitHub](https://github.com/Vantiq/unstructured-api) | The document-parsing service behind the `Unstructured*` components | Document Intake (P), Document Q&A (W) |
| Back-To-Work Accelerator, plus plugins: Access Management, Asset Monitoring (Centrak RTLS), Contact Tracing, Physical Distance, Safety Compliance, Symptom Detection (GiConnect) | Blueprint, importable (2020), versioned to **1.41**, stale | [Blueprints](https://github.com/Vantiq/Blueprints/tree/master/Back%20to%20Work), [vantiq-blueprints](https://github.com/Vantiq/vantiq-blueprints) | Workplace model (buildings, floors, spaces, assets, sensors) and a SmartBuilding dashboard with FloorplanViewer. Vantiq called it an "Accelerator". | Worker and field safety (P), Asset monitoring to work order (W: RTLS), Command-center blueprint (W). Also a **precedent for a "base plus plugins" accelerator** that went stale after 1.41. |
| Field Service Management | Blueprint (2020–21), repo only | [GitHub](https://github.com/Vantiq/Blueprints/tree/master/Field%20Service%20Management) | Ticketing, **work orders**, assets, automated technician dispatch by location and skill, SLA escalation, and mobile notifications | Asset monitoring to work order (P), CMMS action packs (W: internal work-order model, no external CMMS), Approval step (W: escalation), Worker and field safety (W), Notification Hub (W) |
| Introduction to Collaboration; Advanced Collaborations | Tutorials (1.34–1.44) | [Intro](https://dev.vantiq.com/docs/system/tutorials/introcollaboration/index.html), [Advanced](https://dev.vantiq.com/docs/system/tutorials/advancedcollaborations/index.html) | Collaborations with Assign, Escalate and Notify, and human in the loop | Approval step (P), Alert-to-Action (P), Notification Hub (W), Agent audit trail (W) |
| GenAI Builder; Conversation | Tutorials (1.44) | [GenAI Builder](https://dev.vantiq.com/docs/system/tutorials/genaibuilder/index.html), [Conversation](https://dev.vantiq.com/docs/system/tutorials/conversationtutorial/index.html) | A semantic index with RAG flows; LLM conversations in a Client | Document Q&A (P), AI Foundation (W) |
| Open Inference | Tutorial (1.44) | [Tutorial](https://dev.vantiq.com/docs/system/tutorials/openinference/index.html) | Self-hosted model inference | AI Foundation variants (W), Edge packaging variants (W) |
| Floor Plan | Tutorial (1.28–1.44) | [Tutorial](https://dev.vantiq.com/docs/system/tutorials/imagemaptutorial/index.html) | A live FloorplanViewer fed by Event Generators | Intersection Twin (W: 2D alternative), Worker and field safety (W) |
| Assemblies; Catalogs; App Components; Client Components | Tutorials | [Assemblies](https://dev.vantiq.com/docs/system/tutorials/assemblytutorial/index.html), [Catalogs](https://dev.vantiq.com/docs/system/tutorials/eventbroker/index.html), [Client Components](https://dev.vantiq.com/docs/system/tutorials/clientcomponenttutorial/index.html) | Authoring, publishing and installing reusable resources | "Building on 1.45" (S for the authoring basics), Intersection Twin (W: how to package the viewer properly) |
| Deployment | Tutorial | [Tutorial](https://dev.vantiq.com/docs/system/tutorials/deploymenttutorial/index.html) | Multi-node partitioned deployment | Edge packaging variants (P) |
| Testing tutorials (Introductory, Source, Debugging) | Tutorials | [Docs index](https://dev.vantiq.com/docs/system/index.html) | Unit and integration tests and source mocking | Evaluation harness (W: functional, not LLM evaluation), "Building on 1.45" (W: testing gate) |
| GenAIFlowService and VideoAssistant edge projects | Product downloads, part of edge setup (D9) | [Edge guide](https://dev.vantiq.com/docs/system/vantiqedge/index.html) | Service-connector projects that switch on GenAI and VIDEO sources at the edge | Edge packaging variants (P), Video-alert verification (W: VIDEO ingestion at the edge) |
| Academy: Applications Developer Foundations, Introduction to GenAI, GenAI Builder, App & GenAI Components, Advanced GenAI Applications | Login-gated course labs | [AI Developer path](https://community.vantiq.com/groups/ai-developer) | Course projects; contents not visible | Probably Document Q&A and the reusable-component basics (unverified) |
| IDE "new application" templates | **None in 1.44+.** Design Model templates were removed in 1.44 (D12). The IDE's Projects > Imports lists Contributions (P8) and, per its README, Blueprints (P9). | — | — | None |

### 2.2 Published collateral (not importable)

| Asset | Link | Overlapping program components |
|---|---|---|
| Public Safety 2-pager (command and control use cases; TTI traffic signals; NEC and KAFD; D-Resilio) | [PDF](https://community.vantiq.com/wp-content/uploads/2026/05/Vantiq-Public-Safety-2-pager-3.pdf) | Command-center blueprint (P), Intersection Twin (W: TTI) |
| D-Resilio 2-pager and case study | [PDF](https://community.vantiq.com/wp-content/uploads/2026/05/Vantiq-D-Resilio-2-Pager-2.pdf), [case study](https://vantiq.com/case-studies/d-resilio-case-study/) | Command-center blueprint (P), Alert-to-Action (W) |
| Police Real-Time Command and Control; Smart City; Quezon City incident monitoring; Disaster Management (videos) | [Public safety](https://vantiq.com/repository/public-safety/), [Smart city](https://vantiq.com/repository/smart-city/) | Command-center blueprint (P), Alert-to-Action (W) |
| Tollway LPR and Traffic Operations; Smart City Demo (videos) | [Smart city](https://vantiq.com/repository/smart-city/) | Intersection Twin (W) |
| Heatstroke Monitoring; Firefighter Safety; Team Readiness wearables (videos and 2-pagers) | [Public safety](https://vantiq.com/repository/public-safety/), [Defense](https://vantiq.com/repository/defense/) | Worker and field safety (P), Alert-to-Action (W) |
| T-Mobile Retail Security; Smart Oil Rig; Drone threat detection (videos) | [Other](https://vantiq.com/repository/other/), [Defense](https://vantiq.com/repository/defense/) | Video-alert verification (P) |
| Energy and Utility Operations 2-pager (predictive maintenance, crew dispatch); Agentic AI in Manufacturing; Multi-agent manufacturing (videos) | [Other](https://vantiq.com/repository/other/), [Manufacturing](https://vantiq.com/repository/manufacturing/) | Asset monitoring to work order (P), Agent Starter Kit (W) |
| PDF Ingestion and Monitoring; NeuroSync clinical reports; TransformativeMed discharge (videos and 2-pagers) | [Demos](https://vantiq.com/demos/), [Repository](https://vantiq.com/repository/) | Document Intake (W), Document Q&A (W) |
| NTT ExC HR inquiry agents 2-pager | [PDF](https://community.vantiq.com/wp-content/uploads/2026/05/NTT-ExC-Case-Study-Datasheet-2-1.pdf) | Agent Starter Kit (W), Email Triage Agent (W: routing) |
| Developers Guide series (Introduction v2.0, Designing, Intelligence), Server and Client Builder Development Standards, Production Applications Best Practices | [Developer Guides](https://community.vantiq.com/docs/category/developer-guides/) | "Building on 1.45" (P), Command-center blueprint (P: generic architecture) |
| Smart Cities "Intelligent Traffic Lights" and Digital Twin white paper | [Smart cities](https://vantiq.com/smart-cities/), [Digital twin](https://vantiq.com/digital-twin/) | Intersection Twin (W: marketing only) |

### 2.3 Shipped features that act as reusable assets (cross-reference)

Sibling audits cover these in depth; they are listed here so the overlap table is complete.

| Feature | Doc | Overlapping program components |
|---|---|---|
| Collaborations and activity patterns (Assign, Escalate, Notify), `requestUserInput` for agents | D14, collaboration tutorials | Approval step (P), Alert-to-Action (P) |
| GenAI Flow Task Auditing; collaboration records | D15 | Agent audit trail (P) |
| NeMoGuardrails, Categorize, RAG, Tool `authorizer`; McpList, McpResource and PromptFromMcp (1.45) | D15, D12 | Guardrails (P), Document Q&A (P), MCP Client Kit (P) |
| MCP Server resource (1.44) | D3 | MCP Server Kit (P) |
| Agents, A2A, the Discussion widget, dispatch override | D4, D12 1.44 | Agent Starter Kit (P), Event-to-agent bridge (P) |
| EMAIL source with IMAP, OAuth and attachments (1.45); SMS, Push and CHATBOT sources | D12 1.45, source guides | Email Triage Agent (P), Notification Hub (P) |
| File and Temp Blob references in prompts (1.45) | D5 | Document Intake (P) |
| LLM resources for many providers; Open Inference | D5 | AI Foundation (P), AI Foundation variants (P) |
| Event Generators and Captures | D8 | Intersection Twin demo (W), every demo's data |
| Tests, Test Suites, Assembly Integration Tests | D1, D8 | Evaluation harness (W), "Building on 1.45" (P) |
| VIDEO source and Video Assistant | D9, Video source guide | Video-alert verification (P) |
| Catalog edge connections; Deployment Tool; Edge Docker and JAR | D2, D9, D10 | Edge packaging variants (S) |
| Org admins can auto-install resources into new namespaces (1.35) | D12 | Distribution of every asset (W) |

### 2.4 Component-by-component view

| Program component | Strongest existing Vantiq overlap | Nothing published found for |
|---|---|---|
| AI Foundation (built) | LLM resources and providers; GenAI Builder tutorial | A shared, install-configured LLM pair |
| MCP Server Kit (built) | MCP Server resource and guide (D3) | Packaging MCP servers in assemblies (B3) and short tool names |
| MCP Client Kit (built) | McpList, McpResource and PromptFromMcp (1.45); Tool `authorizer` | An MCP server registry with a write-tool policy |
| Document Q&A (built) | GenAI Builder tutorial; PumpAITroubleshooting; native RAG | Cited answers with metadata passthrough |
| Document Intake (built) | 1.45 file references; Unstructured components; PDF ingestion video | Typed extraction with a review queue |
| Guardrails (built) | NeMoGuardrails component | Categorize-based screening suite and recipes |
| Agent Starter Kit (built) | **TripPlanner** contribution; Agents guide | A packaged, configurable template; the B10 workaround |
| Notification Hub (built) | Native EMAIL, SMS and Push sources; Notify pattern; Camel slack, mail and telegram sinks | One `notify` interface with a delivery log and retries |
| Intersection Twin (built) | Floor Plan tutorial, GoogleMapsAPI (2D); traffic videos; internal pilot | Any 3D or traffic intersection view |
| AI Foundation variants | Multi-provider LLM resources; Open Inference; the Back-To-Work base-plus-plugins precedent | Same-name LLM variant assemblies |
| Alert-to-Action | **WeatherEmergencyProject**, **PumpAITroubleshooting**, Advanced Collaborations | A current, configurable, AI-enabled packaged version |
| Approval step | Collaboration tutorials (Assign, Escalate) | Approvals in Teams, Slack or email |
| Evaluation harness | Testing framework (functional only) | LLM output evaluation |
| Cost and ROI meter | — | Anything |
| Event-to-agent bridge | PumpAITroubleshooting (event to collaboration to LLM); Agents | A generic bridge assembly |
| Agent audit trail | GenAI Flow Task Auditing; GenAIBasics `analyzeConversation` | A joined audit across collaborations, tools and guardrails |
| Email Triage Agent | 1.45 EMAIL IMAP and OAuth; Camel `mail-imap-source` and `ms-exchange-online-imap-oauth-source` | A triage agent |
| Video-alert verification | VIDEO source and Video Assistant; Object Recognition source; retail, oil-rig and drone videos | An importable verification flow |
| Asset monitoring to work order | **PumpAITroubleshooting**, **Field Service Management blueprint** (stale), Energy 2-pager | A current version that links to an external CMMS |
| CMMS action packs | Camel Jira and Salesforce; the FSM internal work-order model | **Maximo, SAP PM and ServiceNow** |
| Worker and field safety | **Back-To-Work Accelerator** (stale, 1.41); Heatstroke and Firefighter demos | A current, packaged version |
| Command-center blueprint | Public Safety and D-Resilio 2-pagers; Police C2 video; Developers Guide | A resource-level architecture |
| Edge packaging variants | Edge guide, catalog edge connections, Deployment Tool | An edge compatibility matrix |
| OT connector packs and SAP | **OPC UA and EasyModbus extension sources**; Camel MQTT and Kafka | **SAP**, historians and Ignition |
| "Building on 1.45" blueprint | Assemblies and Catalog guides; Server Development Standards; VIA docs | 1.45 bugs and empirical install behaviour |

## Cross-cutting observations

1. **Vantiq has run this program before.**
   - The Back-To-Work "Accelerator" (2020) shipped as a base plus plugins.
   - Blueprints were "made by members of the VANTIQ Sales Engineering Team".
   - Both stalled: Blueprints in 2021, and vantiq-blueprints at 1.41 in January 2025. Contributions also lack a 1.45 export.

   A PM will ask what keeps this library from the same fate. The answer needs a named owner and per-release re-verification.
2. **The closest existing samples to the flagship ideas already exist:** WeatherEmergencyProject (Alert-to-Action), PumpAITroubleshooting (Asset monitoring to work order) and TripPlanner (Agent Starter Kit). Each new asset's README should name the sample it supersedes and say what it adds. Otherwise the "already exists" criticism stands.
3. **Real white space, where nothing published was found:**
   - Cost and ROI meter;
   - CMMS packs for Maximo, SAP and ServiceNow;
   - SAP and historian connectors;
   - LLM evaluation;
   - an approval step in Teams, Slack or email;
   - 3D or traffic visualization.

## Not verified

- The contents of `CamelCatalog` and `VantiqComponentCatalog` on the server. Connecting would be a change; GitHub sources were used instead.
- Login-gated Academy labs, the Developer Hub and the partner Sales Hub.
- Whether the 1.45 IDE still offers the Blueprints import type, and the 1.45 Contributions list. Neither was checked in the UI.
- Any edge installation behaviour: no edge node was available.
- The Vantiq YouTube channel was not enumerated beyond the videos linked from vantiq.com.
