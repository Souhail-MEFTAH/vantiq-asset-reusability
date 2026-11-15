# Vantiq Platform, Market, Partner Ecosystem and Existing Reusable Assets (as of October 2026)

Research date: 2026-10-20. Public sources only; no logins. Vendor statements are marked **[claim]**. Where a fact comes from a search-result snippet rather than a fetched page, it is marked **[snippet]** and should be treated as lower confidence.

---

## 1. What are Vantiq's current products and positioning?

### Takeaway
In 2026 Vantiq positions one product, the Vantiq platform, as "Operational AI for the Physical World". It is an event-driven, edge-to-cloud orchestration layer for agents, GenAI, IoT/sensors, legacy systems and people. Features such as Vantiq Edge, GenAI Builder, Agents (A2A), MCP servers, semantic indexes, Assemblies/Catalog and the VIA assistant are capabilities of that single platform, not separately marketed SKUs. "Physical AI" is a messaging theme (summit track, homepage), not a distinct product.

### Cited Findings
**Positioning and messaging**
- The homepage headline is "Operational AI for the Physical World". The tagline is "Real-Time Orchestration for AI-Powered Automated Actions in the Real World". The site describes the "Vantiq Operational AI Platform" as integrating and orchestrating agents, GenAI, IoT devices, sensors, streaming data, workflows, systems and humans. — [Vantiq homepage](https://vantiq.com/)
- The homepage nav lists four differentiators: Agentic AI, Generative AI, Real-time applications and Event-driven architecture (EDA). — [Vantiq homepage](https://vantiq.com/)
- **[claim]** "Edge-optimized", with 300K+ async events/sec and "up to 90% faster development". — [Vantiq homepage](https://vantiq.com/)
- The platform page describes four "patented layers": real-time AI orchestration, integration, real-time adaptability and learning, and mission-critical design. It also lists low/no-code tools plus conversational GenAI for building apps, "hundreds of prebuilt integrations", federated security, secure multi-tenancy, guaranteed messaging, dynamic routing, fault tolerance, multi-cloud/edge support and "patented auto edge-to-cloud partitioning". — [Vantiq Platform page](https://vantiq.com/platform/)
- **[claim]** "Patented AI technology prevents hallucinations and ensures trusted insights". Also claims automation of "80–90% of complex processes", development time cut "by up to 90%", and "low-millisecond latencies at massive scale". — [Vantiq Platform page](https://vantiq.com/platform/)
- **[claim]** Agentic positioning: Vantiq calls itself "the master orchestrator of AI agents, Generative AI, multi-agent systems and more". It describes "networks of specialized agents working together with people, enterprise systems, sensors, and deterministic software". It claims to orchestrate "AI agents and humans, enforcing governance and guardrails", and to be "the fastest and most comprehensive solution for building and operating agentic systems". The page does not mention A2A, MCP or VIA by name. — [Vantiq Agentic AI page](https://vantiq.com/agentic-ai/)
- "Physical AI" framing: the AI Reality Summit (Sept 28–29, 2026, Fairmont San Francisco) used the headline "Operational AI for the Physical World". It included a "Solving the Challenges of Physical AI" track covering edge intelligence, sensor/device integration, autonomous operations and situational awareness. — [AI Reality Summit page](https://vantiq.com/ai-reality-summit/)
- A search for a "Vantiq Edge" or "physical AI" product page found none. Edge is described as a deployment capability, not a marketed product. — [EdgeIR company page](https://www.edgeir.com/companies/vantiq) **[snippet]**; [Vantiq Platform page](https://vantiq.com/platform/)

**Technical description (Feb 2025 overview deck, hosted on the community site in Aug 2025)**
- Pillars: "Unified Development and Infrastructure", "AI, GenAI & Agentic AI at the Core", "Reliability & Scalability", "Real-Time Orchestration", "Trustworthy" (patented hallucination reduction) and "Agility and Speed".
- **[claim]** "Best-in-class 8ms processing time", "160+ pre-built integrations", hundreds of thousands of async events/sec "(battle tested)", and "P2P mesh-based networking between components with no points of failure".
- Deployment: "Cloud and infrastructure agnostic", "Modular and federated to run on any location edge-to-cloud", with "Automatic placement of application logic".
- Application development: "Low/No-Code", "Pre-built application components", design→develop→deploy→manage, and **[claim]** "90%+ reduction in application development time".
- Source for all of the above: [Vantiq Overview – Technical (PDF, Feb 2025)](https://community.vantiq.com/wp-content/uploads/2025/08/Vantiq-Overview_Technical-2.pdf)

**Platform components visible in public docs (dev.vantiq.com)**
- The docs index has these sections:
  - Core: IDE, API, Resource and VAIL guides.
  - Design Modeler.
  - Service Builder, Visual Event Handlers and App Components.
  - "Reference: AI": Agents, GenAI Builder Guide, Semantic Search Guide, LLM Reference, Open Inference Guide and **MCP Server Guide**.
  - Client Builder and Client Components.
  - Branding: **White-Labeling the VANTIQ IDE**, plus Android and iOS mobile app branding.
  - Assemblies Reference Guide.
  - Catalog Reference, API and Security guides.
  - External Sources: Email, MQTT, Remote, Video, AMQP, SMS, Chatbot, Push, Kafka, Google Pub/Sub and Enterprise Connectors.
  - Operations: Deployment Tool, CLI, Grafana, Reliable Messaging and **Vantiq Edge Reference Guide**.
  - Testing.
  - Source: [Vantiq docs index](https://dev.vantiq.com/docs/system/index.html)
- **Vantiq Edge** is defined as "non-clustered Vantiq servers designed to run in edge environments". It provides "all Vantiq core services" except Grafana monitoring, OAuth provider integration and clustering.
  - Docker packaging bundles the edge server, MongoDB, the AI Assistant, the GenAI Flow Service, Qdrant and the Unstructured API. It needs x86-64, 16 GB RAM and 64 GB storage.
  - An executable-JAR option runs on ARM or x86 with 8 GB RAM, but without the AI services.
  - Edge needs a license file from Vantiq Technical Support, and edge installs "usually communicate with a clustered Vantiq cloud installation".
  - Source: [Vantiq Edge Reference Guide](https://dev.vantiq.com/docs/system/vantiqedge/index.html)
- **VIA (Vantiq Intelligent Assistant)**: release 1.44 states "Version 1.0 of the Vantiq Intelligent Assistant (VIA) is available" and adds support for AI development tools through VIA. — [Vantiq release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- No public marketing page for VIA turned up. A web search for "Vantiq Intelligent Assistant" returned nothing from vantiq.com. — (negative search result; see Gaps)
- Digital twins appear only as a marketing reference on the Smart Cities page, which cites a white paper naming Ford, SoftBank and Total as digital-twin users. They are not a named product feature. — [Vantiq Smart Cities page](https://vantiq.com/smart-cities/)

**Company context relevant to strategy**
- HQ is Walnut Creek, CA. Offices are in Mexico City, Tokyo, Seoul, Manila, London, Dubai and Riyadh. Marty Sprinzen is Co-Founder & CEO. — [About Vantiq](https://vantiq.com/about-vantiq/)
- Paul Butterworth is identified as co-founder and CTO. — [PR Newswire, Aug 20, 2026 (plaintiff release)](https://www.prnewswire.com/news-releases/investors-sue-vantiq-inc-directors-over-alleged-40-million-insider-self-dealing-transaction-302856789.html); [AI Reality Summit page](https://vantiq.com/ai-reality-summit/)
- **Litigation (allegations only).** In July 2026 two minority stockholders filed a derivative suit in Delaware Chancery Court: *Colorado Land Development Co. v. Sprinzen et al.*, C.A. No. 2026-0943.
  - The suit alleges a May 2026 conversion of insider loans to equity at a **$40M valuation cap**. The release compares this with "recent valuations of $125 million to $182 million".
  - It alleges that insiders held about $11.2M of about $12.7M in outstanding notes.
  - It states the plaintiffs invested mostly in a **December 2024 Series B-2 round at a $125M valuation**.
  - These are plaintiff allegations. No company response was found.
  - Source: [PR Newswire, Aug 20, 2026](https://www.prnewswire.com/news-releases/investors-sue-vantiq-inc-directors-over-alleged-40-million-insider-self-dealing-transaction-302856789.html)
- Funding totals conflict between aggregators: CB Insights shows $57.16M over 11 rounds, while Wellfound shows $27.8M. Both cite an Aug 2019 $27.75M Series C. — [CB Insights](https://www.cbinsights.com/company/iqvantage/financials) **[snippet]**; contradicted by [Wellfound](https://wellfound.com/company/vantiq/funding) **[snippet]**

### Inferences
- "Operational AI for the Physical World" is the current umbrella message. An asset strategy should frame assets as operational, real-world patterns (sense → analyze → orchestrate → act). Assets framed as generic GenAI chat would cut against that message.
- Edge AI services (AI Assistant, GenAI Flow Service, Qdrant) ship only in the Docker edge package. Edge-targeted assets therefore need to declare which packaging they need.
- The litigation and the alleged down-round suggest a capital-constrained company in 2026. That favors reuse and partner-leverage strategies over large bespoke delivery teams. This is an inference from allegations, not established fact.

### Gaps
- No public product page or datasheet for VIA, "Vantiq Edge" as a SKU, a digital-twin feature or a "physical AI" product was found.
- No pricing or licensing model is public, beyond the free AWS Developer Edition (see Q4).
- Revenue, headcount and customer count were not found from reliable sources.

---

## 2. What has changed in recent releases (1.40–1.45)?

### Takeaway
Releases 1.40–1.45 moved Vantiq from GenAI flows toward a standards-based agent platform: A2A-based agents (1.43–1.44), hosted MCP servers (1.44) and MCP GenAI components (1.45). The same releases built out reuse mechanics: Public Catalog discovery UI (1.42), semantic indexes in the catalog (1.43) and Assembly-to-Assembly dependencies (1.44). VIA 1.0 shipped in 1.44.

### Cited Findings
- The release notes carry no dates. dev.vantiq.com lists releases through **1.44**, while test.vantiq.com already lists **1.45**, so 1.45 appears to be in rollout as of Oct 2026. — [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html); [Release notes (test)](https://test.vantiq.com/docs/system/releasenotes/index.html)
- **1.45**
  - GenAI Flow prompts can reference a Document or Temp Blob of any content type; PDFs are sent as files.
  - New MCP components: **McpResource, PromptFromMcp and McpList**.
  - EMAIL source: attachments, IMAP receive and OAuth 2.0.
  - IDE: improved Visual Event Handler and GenAI Flow graph layouts; a "Resource Changes" pane that logs resource updates, **"including changes made by an external AI assistant"**; type dump/load to `.dmp`; Agent Services testable from Service Builder; System Modeler adds Actor, Aggregate and Read Model types; GenAI Builder inline document editing.
  - No headline Assembly or Catalog changes in 1.45.
  - Source: [Release notes (test)](https://test.vantiq.com/docs/system/releasenotes/index.html)
- **1.44**
  - "The Agents and A2A built-in services have been expanded to cover all non-optional parts of the A2A specification." Adds GenAI agent Tasks, Discussions and agent-to-agent messaging.
  - "Added support for the definition of MCP Servers hosted by Vantiq", editable in the IDE.
  - "Version 1.0 of the Vantiq Intelligent Assistant (VIA) is available."
  - "An Assembly may depend on other Assemblies to provide its functionality"; dependents are subscribed to automatically.
  - Catalog: "connecting a new namespace to a renamed catalog".
  - Semantic indexes can be opened right after subscribe/install.
  - Guardrails-AI was removed, so affected flows must be regenerated.
  - Source: [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- **1.43**
  - "Agents are now more formally defined and implement a standard framework based on the A2A protocol."
  - Plan-and-execute agents.
  - The GenAI Tool component supports MCP tools.
  - Agent services can be created from Service Builder.
  - Remote semantic indexes, and "Semantic Indexes are now available in the catalog".
  - Source: [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- **1.42**
  - "Added a Public Catalog discovery UI to discover Client Components and themes, App Components, and GenAI Components."
  - Assembly configurations can use a custom generation procedure, and GenAI components can be visible in assemblies.
  - Agents can talk to users via conversations or notifications.
  - Guardrail components.
  - Source: [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- **1.41**: GenAI Builder adds strict typing plus Loop, Map, Procedure and Transform components, and a SemanticIndexWithCompression component. Semantic-index ingestion can use a GenAI Flow procedure. Adds a VIDEO source type. — [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- **1.40**: GenAI Builder tracing, auditing and streaming, plus Fallback and Tool components. External semantic indexes backed by external data sources. — [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- **Earlier lineage, for context** (all from [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)):
  - 1.32: Assemblies.
  - 1.34: Public Catalogs, catalog change logs, and assemblies created from zipped exports.
  - 1.35: Documents as visible assembly resources; Design Modeler.
  - 1.37: LLM and semantic-index resource types; catalogs can serve edge nodes.
  - 1.39: GenAI Builder (LangChain-based) and LLM Playground.
- The partner enablement deck (Oct 2, 2025) listed "Current Release 1.43" and "Coming with next release: Vantiq AI Agents". — [Partnering for Success deck (PDF)](https://community.vantiq.com/wp-content/uploads/2025/10/Partnering-for-Success_f.pdf)
- The AWS Marketplace Developer Edition is at version **1.42.11**, so it lags the current release. — [AWS Marketplace listing](https://aws.amazon.com/marketplace/pp/prodview-qhm4s4ax355fa)

### Inferences
- The catalog can now distribute Client Components and themes, App Components, GenAI Components, semantic indexes and dependent assemblies, and the platform exposes MCP/A2A. Packaging reusable assets as catalog-published assemblies, and exposing them to external agents via MCP/A2A, is natively supported. Constraints on an asset program are content and governance more than technology.
- The 1.45 "Resource Changes" pane that logs changes from an external AI assistant, plus VIA 1.0, signal that AI-assisted development is an intended workflow. Reusable assets could include instructions and context for AI assistants as well as code.
- The 1.44 Guardrails-AI removal, which required flows to be regenerated, shows that GenAI assets carry version-migration risk and need per-release validation.

### Gaps
- Release dates for 1.40–1.45 are not published on the release-notes pages.
- The second part of each release-notes page (beyond about 100K characters) was not read in full. Minor items for older releases may be missing.
- The public docs do not show which Public Catalogs Vantiq hosts, or their contents, without logging in.

---

## 3. Which industries and use cases does Vantiq emphasize, with named customers?

### Takeaway
Vantiq's industry nav lists Public Safety/Smart Cities, Defense, Healthcare, Manufacturing, Telecom, Financial Services, Smart Spaces, Energy and Cybersecurity. Its strongest public proof points are:
- disaster resilience and public safety: NTT Data's D-Resilio, KAFD;
- defense readiness: U.S. Air Force/Trackable Health, C4i VANGUARD AIX;
- healthcare operations: TransformativeMed, Huron, WoundRounds;
- agentic back-office HR in Japan: NTT ExC YourNavi-QAI.

The same patterns recur across industries: situational awareness and sensor/vision fusion, incident detection → dispatch/response, worker and field safety, command-center operations, and agentic workflows over legacy systems.

### Cited Findings
**Industry list**
- Nav: Public Safety, Defense, Healthcare, Manufacturing, Telecom, Financial Services, Smart Spaces, Energy, Cybersecurity. The footer lists "Smart Cities" instead of Public Safety. — [Vantiq homepage](https://vantiq.com/)

**Public safety, disaster and smart cities**
- **D-Resilio**: "Japan's national disaster resilience platform built by NTT Data on the Vantiq platform". It fuses live sensor data, forecasts and infrastructure updates for responders. — [D-Resilio case study](https://vantiq.com/case-studies/d-resilio-case-study/); [Smart Cities page](https://vantiq.com/smart-cities/)
- NTT Data and Vantiq added AI-powered integration to D-Resilio on Feb 21, 2025. — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)
- **KAFD** (smart city): **[claim]** manages "over 11,000 cameras across 95 buildings" for safety and security. — [Vantiq homepage](https://vantiq.com/)
- Smart-city use cases listed: real-time traffic detection, city situational awareness, autonomous dispatching, evacuation support, instantaneous tracking. Patterns: intelligent traffic lights (edge plus GenAI), evacuation protocols fusing drones, satellite, vision AI and sensors, optical-fiber-sensing threat detection, and natural-language operator/law-enforcement collaboration. — [Smart Cities page](https://vantiq.com/smart-cities/)
- **SoftBank**: smart-city signage example in Takeshiba. — [Agentic AI page](https://vantiq.com/agentic-ai/)
- **[claim]** "After two years and 288 person-months of effort with other tools, [SoftBank] … In just three months and 9 person-months, their intelligent system was up and running." — [Vantiq vs Others (PDF, Apr 2025)](https://community.vantiq.com/wp-content/uploads/2025/04/Vantiq_vs_Others_vF.pdf)
- **KMAC** (Korea) built its Urban Intelligence Platform on Vantiq. — [Vantiq Partners directory](https://vantiq.com/partners/)
- **Korea elderly care and smart city**: Etevers and Zeroweb expansion (Jun 10, 2025), and the "Carebell 2.0" launch (Oct 1, 2025). — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)
- Public-safety demos: heatstroke monitoring and prevention for field operations, real-time disaster response monitoring, firefighter safety monitoring, smart city, disaster management. — [Vantiq Demos](https://vantiq.com/demos/)
- **Ukraine**: Economic Transparency Operating System (ETOS) for industrial parks, with Economy of Trust (Nov 8, 2024). — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)

**Defense**
- **U.S. Air Force / Trackable Health AI**: health and readiness oversight using real-time intelligence and edge. **[claim]** "50% faster deployment time". — [Vantiq Case Studies](https://vantiq.com/case-studies/)
- **C4i Systems, VANGUARD AIX** (Mar 2025): Vantiq platform plus C4i's rugged AI Accelerator with an LLM, aimed at disconnected or contested environments and Agile Combat Employment. **[claim]** TRL-9 and deployable in under five minutes. — [EdgeIR](https://www.edgeir.com/vantiq-and-c4i-systems-unveil-edge-ai-solution-for-rapid-defense-response-20250401); [Army Technology](https://www.army-technology.com/news/vantiq-c4i-ai-solution/)
- **DoD Tradewinds "Awardable" status** (Jun 12, 2025). — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)
- **MMAA C&C** defense AI MOU (Jun 22, 2026). — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)

**Healthcare**
- **TransformativeMed**: AI-automated discharge workflows and EHR data interpretation to reduce patient-flow delays. — [TransformativeMed case study](https://vantiq.com/case-studies/transformativemed/)
- TransformativeMed partnership release, Sep 8, 2025. — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)
- **Huron** (Feb 4, 2025): agentic AI for hospital Operational and Clinical Command Centers covering ICU capacity, equipment availability and care-team coordination. Huron acts as advisor and integrator. No deployment outcomes have been published since. — [PR Newswire](https://www.prnewswire.com/news-releases/vantiq-and-huron-collaborate-to-redefine-operational-excellence-with-agentic-ai-302367257.html); [EdgeIR](https://edgeir.com/vantiq-huron-partner-to-bring-agentic-ai-to-life-in-hospital-command-centers-20250204) **[snippet]**
- **WoundRounds**: remote healthcare, mobile AI wound assessment. — [Vantiq homepage](https://vantiq.com/)
- **NL Health Services / Keyin College**: digital health innovation collaboration (Nov 24, 2025). — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)
- Healthcare use cases: aging in place, real-time health system (RPM, asset tracking, computer vision), emergency services (drones, wearables, EHR integration), virtual care (fall prevention, readmission reduction). — [Healthcare page](https://vantiq.com/healthcare/)
- **[claim]** 2025 CODiE Award for Best AI Solution for Healthcare. — [Vantiq news](https://vantiq.com/news/vantiq-wins-2025-codie-award-for-best-ai-solution-for-healthcare/)
- HIMSS25 presence (Feb 27, 2025). — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)

**Enterprise / HR (Japan)**
- **NTT ExC "YourNavi-QAI"**: GenAI-powered HR agent, launched Mar 31, 2025; alliance expanded Apr 23, 2026. — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/); [NTT ExC case study](https://vantiq.com/case-studies/ntt-exc-hr-agent-case-study/)
- **[claim]** It serves employee skills and career growth "across 900 companies". — [Vantiq homepage](https://vantiq.com/)

**Manufacturing, energy and other**
- **LS Thira-UTech** (manufacturing): replaced slow MES workflows with real-time AI that detects issues, finds root causes and recommends actions. — [LS Thira-UTech case study](https://vantiq.com/case-studies/ls-thira-utech-case-study/)
- **Electra** (energy, Israel grid): **[claim]** "10x speed to monitor the grid". — [Electra case study](https://vantiq.com/case-studies/electra/)
- **Store Intelligence** (retail, electronic shelf labels): **[claim]** "95% reduction in time to update prices". — [Case Studies](https://vantiq.com/case-studies/)
- **WaterBit** (agriculture): **[claim]** 30% water-efficiency increase; built in under two months. — [Case Studies](https://vantiq.com/case-studies/)
- **Mitsuiwa** (field-service dispatch): **[claim]** 67% response-time reduction. — [Case Studies](https://vantiq.com/case-studies/)
- **Daol TS** (Korea, Jun 2026): planned MES/ERP connections on the factory floor and models for logistics, smart cities and energy, via the Daol_Fusion AI appliance. — [PR Newswire, Jun 17, 2026](https://www.prnewswire.com/news-releases/vantiq-and-daol-ts-forge-strategic-partnership-to-expand-real-time-event-driven-ai-across-koreas-enterprise-manufacturing-logistics-public-and-energy-sectors-302803468.html)
- Manufacturing demos: "Agentic AI in Manufacturing" and "Multi AI-Agent Demo". Finance demo: "Transaction Monitoring". — [Vantiq Demos](https://vantiq.com/demos/)

**Telecom**
- Use cases: edge data filtering, MEC system management, dynamic MEC deployment and migration, enterprise MEC apps. Deployments listed: 5G satellites, MEC deployment, real-time edge analysis.
- Whitepaper: "The $70 Billion Opportunity in Edge-Native Telecom Applications" **[claim]**.
- Source for both: [Telecom page](https://vantiq.com/telecom-industry/)
- **ePLDT (PLDT group, Philippines)**, Jun 25, 2026: Vantiq adds real-time, edge-to-cloud orchestration to "Pilipinas AI", a sovereign AI stack hosted at the VITRO Sta. Rosa data center.
  - Targets: emergency response, public safety, citizen services, CX automation, cybersecurity response, logistics and healthcare operations.
  - The release does not describe the commercial model.
  - Source: [PR Newswire, Jun 25, 2026](https://www.prnewswire.com/news-releases/epldt-vantiq-sign-strategic-collaboration-to-advance-real-time-ai-applications-for-pilipinas-ai-302810708.html)

### Inferences
- Cross-industry use-case patterns that recur in case studies, demos and industry pages, and are candidates for industry-agnostic reusable assets:
  1. multi-sensor, vision and situational-awareness fusion;
  2. detect → AI-analyze → recommend → dispatch/notify (incident and disaster response);
  3. worker and field safety (heatstroke, firefighter, construction crew);
  4. command-center and patient-flow operations;
  5. agentic workflows over legacy enterprise systems (HR, EHR, MES/ERP);
  6. asset and infrastructure monitoring with root-cause analysis (grid, MES, pump troubleshooting).
- Public proof points are concentrated in Japan (NTT Data, NTT ExC, SoftBank), Korea (KMAC, Etevers/Zeroweb, Daol TS, SmartGate), the Middle East (KAFD) and U.S. defense and healthcare. Assets will need localization and regional partner packaging.
- Many case-study metrics are vendor claims with no methodology. Reusable "value-proof" assets, such as ROI calculators with transparent assumptions, would fill a credibility gap.

### Gaps
- Case studies carry no dates. Several homepage case cards link to the wrong URL: KAFD → Trackable Health, WoundRounds → TransformativeMed. KAFD and WoundRounds therefore have no dedicated public case study.
- No public case studies were found for financial services, cybersecurity or telco operators. Telco use cases are described generically.
- No independent, third-party verification of the outcome metrics was found.

---

## 4. What partner program does Vantiq run?

### Takeaway
Vantiq runs a partner program with four partner types: SI/Implementation, ISV, Technology Provider and OEM. It is supported by "Velocity Programs" (Jumpstart → Navigator → Innovation Lab / Accelerator / Customer Rapid Build), a role-based Vantiq Learning Academy with developer certification, joint marketing, and a login-gated Community portal. The public directory lists about 62 partners. Momentum from 2025 to 2026 is in APAC go-to-market alliances: Korea, Japan, the Philippines and Malaysia. The one confirmed cloud marketplace presence is a free Developer Edition AMI on AWS Marketplace.

### Cited Findings
**Program structure**
- The four engagement types (source: [Vantiq Partner Program](https://vantiq.com/partner-program/)):
  - **System Integrator/Implementation**: Vantiq provides "the technology and training".
  - **ISV**: adds AI orchestration, edge and real-time IoT to its products.
  - **Technology Provider**: sells region- or industry-specific solutions, with "full platform access, training and support".
  - **OEM**: embeds Vantiq in its products, for example IoT devices or cloud services.
- The public page shows no tiers, eligibility criteria or margins. **[claim]** Benefits: solutions in "weeks, not months", operational efficiency, new business models and reduced project risk. — [Vantiq Partner Program](https://vantiq.com/partner-program/)
- **Partnering for Success deck** (Tanya Quayyum, VP Alliances and Enablement, Oct 2, 2025). Source for all items below: [Partnering for Success (PDF)](https://community.vantiq.com/wp-content/uploads/2025/10/Partnering-for-Success_f.pdf)
  - "Velocity Programs: Path to Innovation" names Jumpstart, Navigator, Innovation Lab, Accelerator and Customer Rapid Build.
  - Phases: Learn & Explore (Academy, Eval License); Innovate & Build (use-case workshops, Developer Edition licenses, design and dev support); Validate & Deploy (prototype build, customer POC, co-marketing).
  - Joint marketing: announcements, solution briefs, customer success stories, testimonials and videos, events and webinars.
  - Next steps: technical bootcamps (Oct–Dec), a "Vantiq Sales & Developer Center", use-case discovery and solution workshops, and "Lookout for new co-sell assets; Developer tools, projects & frameworks".

**Training and certification ("Vantiq Learning Academy" / Vantiq Academy, not "Vantiq University")**
- Role-based pathways start with "Vantiq Fundamentals: Art of the Possible" and "Applications Developer Foundations".
- Tracks: Architects, Administrators, UI Developers, Server Developers and AI Developers.
- "Vantiq Catalog" and "Assemblies" modules appear in the UI and Server/AI developer tracks. Other modules include "Vantiq on Edge", Intro and Advanced GenAI Apps, and SW Dev Lifecycle.
- Source: [Partnering for Success (PDF)](https://community.vantiq.com/wp-content/uploads/2025/10/Partnering-for-Success_f.pdf)
- Applications Developer Foundations runs about 12 hours: 28 video lectures, 10 hands-on labs and a 40-question final exam. Advanced paths: Administrator, AI Developer, Architect, Server Developer and UI Developer. — [Vantiq Community on-demand training](https://community.vantiq.com/ondemand) **[snippet]**
- An instructor-led 3-day Applications Developer Certification course leads to "Vantiq Developer Certification". — [Vantiq Community – Instructor Led Training](https://community.vantiq.com/?p=403) **[snippet]**

**Named partners (public directory, about 62 entries; type labels as published)**
- Source for all bullets below: [Vantiq Partners directory](https://vantiq.com/partners/)
- **SI**: AMSYS, Atos, C4i Systems, Calibr8, Daikin, Deloitte, Etevers, Fujitsu, HTEC, Huron, Ingram Micro, KMAC, NEC NSS, NIS Solutions, NYC Citizen Crime Commission, Obayashi, Plug and Play, Radenta (Philippines), Rigado, RoviSys, Smart Radar System, SmartGate, Syllego, Texas A&M and TTI.
- **ISV**: NEC, NEOTech, NTT Data, NVIDIA, PwC, Red Hat, TechData, TOADS, Trackable Health, Vaidio and Zeroweb.
- **OEM**: Argosy, Innogrid and Trellis Data.
- **Technology**: AWS, Blaize, Casne, Contec, CVEDIA, Global HITSS, HPE, Kyndryl, MIT Media Lab, Mitsubishi Corp., NTT ExC, OGIS-RI, Oracle, Patero, ResilienX, SimbaChain, Smart City Council, Softura, Store Intelligence, Supermicro, Telemedicine.com, TransformativeMed and TYTYN.
- The Partner Program page shows "trusted by" logos including Blaize, NEC, Huron and USAF. It also carries a testimonial from NX2's CEO. — [Vantiq Partner Program](https://vantiq.com/partner-program/)
- **Kyndryl** is listed as a Technology partner, but no Kyndryl–Vantiq announcement was found. — [Vantiq Partners directory](https://vantiq.com/partners/); negative search result

**Recent partner announcements (2025–2026)**
- All from [PR Newswire release list](https://www.prnewswire.com/news/vantiq/) unless noted:
  - SmartGate (Korea), Mar 2, 2026.
  - NTT ExC alliance expansion, Apr 23, 2026.
  - Daol TS (Korea), Jun 17, 2026.
  - MMAA C&C (defense MOU), Jun 22, 2026.
  - ePLDT (Philippines), Jun 25, 2026.
  - NiSE Insight (Malaysia), late Jun 2026 ([Yahoo Finance](https://finance.yahoo.com/technology/ai/articles/vantiq-nise-insight-sign-strategic-131700326.html)).
  - Softura (healthcare and manufacturing), undated ([Vantiq news](https://vantiq.com/news/)).
  - IronYun and Syllego GenAI solution, Nov 20, 2024.
- **Daol TS model**: co-design solutions that embed Vantiq in the Daol_Fusion AI appliance; private LLM/SLM integration; joint PoCs; co-marketing. Distribution runs through Daol TS's **2,500+ reselling partners** in Korea. — [PR Newswire, Jun 17, 2026](https://www.prnewswire.com/news-releases/vantiq-and-daol-ts-forge-strategic-partnership-to-expand-real-time-event-driven-ai-across-koreas-enterprise-manufacturing-logistics-public-and-energy-sectors-302803468.html)
- **ePLDT model**: Vantiq is embedded as the real-time orchestration layer in a sovereign AI platform. — [PR Newswire, Jun 25, 2026](https://www.prnewswire.com/news-releases/epldt-vantiq-sign-strategic-collaboration-to-advance-real-time-ai-applications-for-pilipinas-ai-302810708.html)
- Vantiq exhibited at **CEATEC 2026** (Oct 13–16, Makuhari Messe, Japan). — [Vantiq JP newsletter vol. 36](https://vantiq.com/newsletters/vol-36/)

**Cloud marketplaces**
- **AWS Marketplace: "Vantiq Developer Edition"**, a free x86-64 AMI on Amazon Linux, version 1.42.11. It offers real-time event processing, a low-code IDE ("~90% graphical" **[claim]**), Bedrock/SageMaker/OpenAI integration, a built-in vector DB for RAG and "160+ integrations". It is the only Vantiq product from that seller. — [AWS Marketplace listing](https://aws.amazon.com/marketplace/pp/prodview-qhm4s4ax355fa)
- No Azure Marketplace or Google Cloud Marketplace listing was found. — negative search result (see Gaps)
- An AWS speaker (Ginniee Sahi) appeared at the 2026 AI Reality Summit. — [AI Reality Summit page](https://vantiq.com/ai-reality-summit/)

**White-label / OEM enablers**
- The docs include "White-Labeling the VANTIQ IDE" and Android and iOS mobile-app branding guides. — [Vantiq docs index](https://dev.vantiq.com/docs/system/index.html)

### Inferences
- The partner model in 2025–2026 is moving toward **embedding Vantiq into partner stacks**: appliances (Daol TS), sovereign AI clouds (ePLDT Pilipinas AI), rugged edge hardware (C4i) and partner-branded vertical solutions (D-Resilio, YourNavi-QAI, KMAC). Reusable assets for partners should be white-label-ready, configurable assemblies rather than finished apps.
- The directory's type labels look inconsistent (NVIDIA and PwC as "ISV", Daikin as "SI"). Several 2026 partners (Daol TS, ePLDT, NiSE Insight, MMAA C&C) did not appear in the directory listing retrieved. The public directory looks more like a logo wall than a structured, tiered program.
- The Oct 2025 deck promised "co-sell assets; Developer tools, projects & frameworks". That signals the enablement org already sees a gap in shareable assets for partners.

### Gaps
- No public data on tiers, discounts or margins, deal registration, MDF, or partner certification requirements.
- The current price of certification for partners was not verified.
- The Community portal's partner resources are login-gated and were not reviewed.
- No Azure or GCP marketplace listing was found. Absence is not proven, since marketplace search pages were not queried directly.
- The Kyndryl, Oracle, Red Hat and HPE relationships have no public detail beyond directory logos.

---

## 5. Do any public reusable assets already exist?

### Takeaway
Yes, but the content is thin compared with the mechanisms available. The platform has a mature reuse substrate:
- Assemblies: configurable, black-box packaged projects with a contract Interface and dependencies.
- Catalogs: Event, Service and Assembly catalogs with publisher/subscriber security.
- Public Catalogs, with a discovery UI since 1.42.

Public content consists of:
- a small GitHub Contributions set: 8 importable projects in the 1.44 export, plus a handful of component, theme and GenAI assemblies;
- versioned tutorial exports;
- open-source connector SDKs: extension sources, Camel Kamelet-generated assemblies published to a public "CamelCatalog", FHIR and NLP assemblies, and service connectors;
- 13 video-only demos.

The earlier partner solution marketplace, VANTIQ Connect (2019), appears to have been retired.

### Cited Findings
**Reuse mechanisms in the product**
- **Assemblies** (source: [Assemblies Reference Guide](https://dev.vantiq.com/docs/system/assemblies/index.html)):
  - An Assembly is a Vantiq Project flagged as reusable and configurable. "Assemblies provide higher level functionality than any individual Vantiq resource."
  - Authors publish them to a Catalog. A consumer "installs an Assembly from the Catalog", which copies resources into the consumer's namespace.
  - Configuration properties are typed, required or optional, and can map to App Components, client themes, source settings or schedules.
  - The **Interface** is the set of exposed event-driven services and is the integration contract. "Visible Resources are read-only from the Consumer's point of view."
  - Dependent assemblies are installed alongside the parent.
  - Versioning guidance only: "maintain the Interface or only to add to the Interface between versions". There is no formal versioning scheme.
- **Catalog** (source: [Vantiq Catalog Reference Guide (Community, dated Aug 19, 2023)](https://community.vantiq.com/docs/vantiq-catalog-reference-guide/)):
  - It "connects Namespaces across a distributed Application to quickly and easily execute operations and copy resources between Namespaces".
  - It has three sub-catalogs: Event, Service and Assembly.
  - Each catalog lives in a Catalog Namespace. Publishers and subscribers connect via access tokens.
  - Org admins can add a catalog for their whole organization via a longer-lived token.
  - Edge members must connect via VQS, and catalog admins can disable edge connections.
- **Public Catalog discovery UI** (1.42) covers Client Components and themes, App Components and GenAI Components. Semantic indexes became publishable to the catalog in 1.43. Assembly dependencies arrived in 1.44. — [Release notes (dev)](https://dev.vantiq.com/docs/system/releasenotes/index.html)
- The docs include tutorials for Assemblies, Catalogs ("eventbroker"), App Components and Client Components. — [Vantiq docs index](https://dev.vantiq.com/docs/system/index.html)

**GitHub (github.com/Vantiq): 38 public repos as of Oct 2026**
- Source for the repo count: [GitHub Vantiq org](https://github.com/Vantiq); [GitHub API repo list](https://api.github.com/orgs/Vantiq/repos?per_page=100)
- **Contributions** (MIT):
  - Each folder is "an export from a VANTIQ system". Contributions are importable from the IDE's Projects → Imports → contributions list.
  - Importable items: GoogleAPIs, GoogleMapsAPI, IntroductoryStarter, PublicUserRegistration, PumpAITroubleshooting (requires 1.38), TrackingRegion and WeatherEmergencyProject.
  - Other folders: DockerMonitor, GPSSetup, MultiSelect1 and TripPlanner. MSFaceAPIs, TwitterAPI and VisionDemo are deprecated as of 1.43.
  - Contributions arrive via pull request reviewed by Vantiq engineering. The repo has 2 stars and 0 forks.
  - Source: [Vantiq/Contributions](https://github.com/Vantiq/Contributions)
- **Contributions/ComponentAssemblies**: "Assembly projects with resources for Public Catalogs":
  - ClientComponents: GaugeWidgets, StatisticsWidget.
  - ClientThemes: Banana, Blackish, Cornflower, DarkCornflower, Pink.
  - GenAIComponents: GenAIBasics.
  - Source: [Vantiq/Contributions](https://github.com/Vantiq/Contributions); [GitHub API contents](https://api.github.com/repos/Vantiq/Contributions/contents/ComponentAssemblies)
- **vantiq-contributions** holds versioned zip exports per release, 1.28 through 1.44. The 1.44 export has 8 projects: GoogleAPIs, GoogleMapsAPI, IntroductoryStarter, PublicUserRegistration, PumpAITroubleshooting, TrackingRegion, TripPlanner and WeatherEmergencyProject. — [Vantiq/vantiq-contributions](https://github.com/Vantiq/vantiq-contributions)
- **vantiq-tutorials** holds versioned exports of completed tutorials, 1.28–1.44. — [Vantiq/vantiq-tutorials](https://github.com/Vantiq/vantiq-tutorials)
- **vantiq-blueprints** holds "Example projects that can be imported by VANTIQ users to jumpstart development". Its versions stop at **1.41** and its last push was Jan 21, 2025. An older "Blueprints" repo was last pushed in 2021. — [Vantiq/vantiq-blueprints](https://github.com/Vantiq/vantiq-blueprints); [GitHub API repo list](https://api.github.com/orgs/Vantiq/repos?per_page=100)
- **vantiq-extension-sources** (13 stars, active Sep 2026) contains:
  - Java and Python extension-source SDKs.
  - Sources: CSV, EasyModbus, JDBC, JMS, OPC UA, Object Recognition, Python Exec and UDP.
  - A Camel component/connector, **camelAssemblies**, plus **fhirAssembly** and **nlpAssembly**.
  - Repo-level **AGENTS.md** and **CLAUDE.md** files.
  - Source: [Vantiq/vantiq-extension-sources](https://github.com/Vantiq/vantiq-extension-sources)
- **camelAssemblies**: Vantiq projects generated from Apache Camel Kamelet definitions; each creates a source and a service for an external system. They "will be made available in a Vantiq Public Catalog" named **`CamelCatalog`**. Install the base `camelConnector` assembly first, then configure properties, using `@secrets()` for credentials. — [camelAssemblies README](https://github.com/Vantiq/vantiq-extension-sources/tree/master/camelAssemblies)
- **vantiq-service-connectors** contains the service-connector SDKs (Java Rx, Python) and a MongoDB Atlas connector. — [Vantiq/vantiq-service-connectors](https://github.com/Vantiq/vantiq-service-connectors)
- SDKs: Python, Node, Java/Android and iOS. Archived legacy connectors: Zapier, MuleSoft, Twitter, Salesforce. — [GitHub API repo list](https://api.github.com/orgs/Vantiq/repos?per_page=100)

**Other public asset channels**
- **Demos**: 13 videos, all "Watch now". The page offers no downloadable or importable version. Titles include agentic manufacturing, remote patient monitoring, heatstroke prevention, disaster response, PDF ingestion, firefighter safety, home health planning, smart city, transaction monitoring, ambulance coordination and multi-agent. — [Vantiq Demos](https://vantiq.com/demos/)
- **VANTIQ Connect**: launched Apr 2019 as a "Solution Center", a partner-driven catalog of applications built by SIs worldwide. — [GlobeNewswire, Apr 11, 2019](https://www.globenewswire.com/news-release/2019/04/11/1802774/0/en/VANTIQ-Connect-Launches-as-the-Solution-Center-for-Real-Time-Applications.html)
- In Oct 2026, `/connect/` and `/connect/solution/*` URLs return homepage content, for example [connected-hospital-application](https://vantiq.com/connect/solution/connected-hospital-application/) and [/connect/](https://vantiq.com/connect/). The partner directory still links OGIS-RI to a `/connect/solution/real-time-construction-crew-safety-monitoring/` URL. — [Vantiq Partners directory](https://vantiq.com/partners/)
- **AWS Marketplace Developer Edition** (free AMI) is the only public, self-service "starter" distribution found. — [AWS Marketplace listing](https://aws.amazon.com/marketplace/pp/prodview-qhm4s4ax355fa)
- The partner deck mentions forthcoming "co-sell assets; Developer tools, projects & frameworks" and a "Vantiq Sales & Developer Center". — [Partnering for Success (PDF)](https://community.vantiq.com/wp-content/uploads/2025/10/Partnering-for-Success_f.pdf)

### Inferences
- The technical building blocks for a governed asset marketplace already exist and are documented: assemblies with typed configuration, interface contracts and dependencies; catalogs with security; Public Catalog discovery; MCP/A2A exposure. The gap is **curated, industry- and use-case-level content** and a **front door**. Today's public content is mostly developer samples, UI widgets and themes, and connectors, not solution accelerators. The asset strategy could revive the VANTIQ Connect idea (partner-contributed solutions) on top of Public Catalogs.
- Assets are re-exported per release (1.28→1.44 folders), and blueprints stalled at 1.41. Keeping assets current across releases is a known maintenance burden that a reuse program must budget for, for example through CI-based re-export and validation per release.
- Camel Kamelet-generated assemblies in a public "CamelCatalog" are a working example of **programmatically generated, catalog-published, dependency-aware assets**. They could serve as a template for packaging connectors at scale.
- AGENTS.md/CLAUDE.md in the main connector repo, the 1.45 external-AI-assistant change log, and hosted MCP servers suggest that AI coding assistants are part of how assets are built and consumed. Assets could ship with assistant-readable context.

### Gaps
- Without logging in, it is unclear which Public Catalogs Vantiq hosts beyond "CamelCatalog", or how many assemblies they contain.
- Whether Community-portal resources include accelerators or templates could not be verified, because they are login-gated.
- No public information on whether partners can publish to a Vantiq-hosted public catalog, or on any revenue-sharing model for partner assets.
- The date VANTIQ Connect was retired is unknown, and no announcement of its retirement was found.

---

## 6. How do analysts and press describe Vantiq's competitors and differentiation?

### Takeaway
2024–2026 analyst coverage of Vantiq is sparse; no Gartner, Forrester or IDC evaluation was found. Third-party recognition consists of awards: Intellyx Digital Innovator 2025, CODiE 2025 for healthcare, an IoT infrastructure award and DoD Tradewinds Awardable. Competitor lists come from aggregators: CB Insights names HiveMQ, Percipient.ai and Torch.AI, with comparisons to Rayven, Nstream and SitScape. Vantiq's own comparison material contrasts it with unnamed "others": prepackaged or black-box solution vendors, services-heavy approaches, and cloud- or database-centric, data-driven platforms. It claims real-time, event-driven, edge-to-cloud mesh orchestration that customers own.

### Cited Findings
- **Intellyx 2025 Digital Innovator Award** (Jun 10, 2025). Intellyx gives the award to vendors that complete its briefing selection, so this is recognition rather than a comparative evaluation. — [PR Newswire release list](https://www.prnewswire.com/news/vantiq/); [Vantiq news](https://vantiq.com/news/vantiq-wins-2025-intellyx-digital-innovator-award/) **[snippet]**
- Other 2025 recognitions:
  - 2025 IoT Infrastructure Innovation Award (Jun 11, 2025).
  - Cooper Union honor (Jun 4, 2025).
  - The Software Report's "Top 50 Software CEOs" for Marty Sprinzen (Jan 9, 2025).
  - BIG Innovation Award for Dr. Ryan Vega (Jan 15, 2025).
  - Source: [PR Newswire release list](https://www.prnewswire.com/news/vantiq/)
- **CB Insights** lists Vantiq's top competitors as HiveMQ, Percipient.ai and Torch.AI. It also has comparison pages against Rayven, Nstream (formerly Swim), SitScape, Sentienz and Zero web. This is aggregator data, and Vantiq has not claimed the profile. — [CB Insights alternatives](https://www.cbinsights.com/company/iqvantage/alternatives-competitors) **[snippet]**; [CB Insights: Vantiq vs Nstream](https://www.cbinsights.com/compare/iqvantage-vs-swim) **[snippet]**
- **Vantiq's own comparison, "Vantiq vs Others" (Apr 2025)**. All claims below are **[claim]**. Source: [Vantiq vs Others (PDF)](https://community.vantiq.com/wp-content/uploads/2025/04/Vantiq_vs_Others_vF.pdf)
  - Vantiq "enables you to build, deploy and operate applications rapidly", whereas others "often deliver a black box application".
  - Vantiq "natively connects most anything from the physical and digital worlds", whereas others operate "only in the digital world".
  - Vantiq "is real-time, event driven", whereas others are "data driven" and use "databases / big data to predict into the future".
  - Vantiq is deployed "in any combination of edge to cloud", whereas others rely "heavily on cloud infrastructure and databases".
  - Vantiq offers "military-grade distributed mesh networks with federated and autonomous operations".
  - Vantiq "allows you to own, understand, manage and completely control your agentic systems".
  - It filters noise so only critical events are processed.
  - "Unlike providers of prepackaged solutions, Vantiq empowers businesses and integrators to create tailored solutions."
- A search snippet indicated an earlier Vantiq competitive-landscape whitepaper naming aPaaS players Appian, Mendix and OutSystems. When fetched in Oct 2026, the current page at that URL names no competitors and lists only Vantiq differentiators (300K+ events/sec, 90% faster development, edge-to-cloud, built-in governance). — [Vantiq competitive landscape whitepaper page](https://vantiq.com/resources/event-driven-architecture-landscape/vantiq-competitive-landscape-whitepaper/) (snippet contradicted by current page content)
- No Gartner Magic Quadrant, Hype Cycle, Market Guide, Forrester Wave or IDC MarketScape mention of Vantiq for 2024–2026 was found. — negative search result
- Trade press covering Vantiq in 2025–2026 is mostly defense, edge and IoT outlets (EdgeIR, Army Technology, Intelligence Community News) and regional business press (BusinessWorld PH, Yahoo Finance). Coverage is largely of partnership announcements. — [EdgeIR](https://www.edgeir.com/vantiq-and-c4i-systems-unveil-edge-ai-solution-for-rapid-defense-response-20250401); [Army Technology](https://www.army-technology.com/news/vantiq-c4i-ai-solution/); [Yahoo Finance](https://finance.yahoo.com/technology/ai/articles/vantiq-nise-insight-sign-strategic-131700326.html)

### Inferences
- Vantiq's differentiation story rests on four pillars:
  1. Real-time and event-driven, versus data-at-rest analytics.
  2. Physical-world integration with edge/mesh distribution, versus cloud-only agent frameworks.
  3. Orchestration of agents, GenAI, devices and humans with governance, versus single-agent tools.
  4. Ownership and speed to build, versus black-box solutions or services-heavy delivery.

  Reusable assets that demonstrate these points concretely, such as edge-to-cloud partitioned reference apps and multi-agent orchestration with human-in-the-loop, would directly support competitive positioning.
- The comparison material sets Vantiq against "providers of prepackaged solutions". A reuse strategy should therefore position assets as **accelerators that partners and customers own and extend**, not as packaged applications. That keeps it consistent with this message.
- Without analyst coverage, field teams and partners lack third-party validation. Well-documented reference implementations and customer-proof assets are more important as a result.

### Gaps
- No primary Gartner, Forrester or IDC documents mentioning Vantiq in 2024–2026 were found.
- A search snippet suggests Vantiq was a 2018 Gartner "Cool Vendor in Application Design and Development"; this was not verified on a primary page.
- No independent head-to-head comparisons were found against agent frameworks (LangGraph, CrewAI, Microsoft/AWS/Google agent platforms), streaming platforms (Confluent, Solace) or IoT/edge platforms (AWS IoT Greengrass, Azure IoT Operations). Competitive framing against these is inferred, not sourced.
- CB Insights competitor data is from search snippets only. The pages were not fetched.
