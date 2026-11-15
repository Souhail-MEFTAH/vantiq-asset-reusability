# Agentic AI Ecosystem Trends (2025–2026) Shaping Demand for Reusable Assets

Research date: 2026-10-20. Every statistic is dated. Forecasts are marked **[FORECAST]**. Sources written by vendors, or by vendors selling competing products, are flagged as such. Several 2026 data points come only from secondary blogs and are flagged "secondary / unverified".

---

## 1. Model Context Protocol (MCP): state and adoption as of 2026

### Takeaway
By October 2026, MCP is the de facto standard for connecting agents to tools and data. It is under neutral Linux Foundation governance through the Agentic AI Foundation (AAIF), and every hyperscaler and major SaaS vendor supports it. The 2026-07-28 spec made the protocol stateless and HTTP-native and added enterprise-managed authorization. Enterprises now face governance problems more than adoption problems: gateways, registries, identity, and tool-poisoning defense.

### Cited Findings

**Governance and scale**
- The Linux Foundation announced the Agentic AI Foundation (AAIF) on 9 Dec 2025. Its three launch projects were Anthropic's MCP, Block's goose and OpenAI's AGENTS.md. Platinum members are AWS, Anthropic, Block, Bloomberg, Cloudflare, Google, Microsoft and OpenAI. Gold members include Cisco, Datadog, IBM, Salesforce and Shopify. — [SD Times](https://sdtimes.com/ai/linux-foundation-forms-agentic-ai-foundation-to-be-new-home-for-mcp-goose-and-agents-md/); [Enterprise AI World (LF release)](https://www.enterpriseaiworld.com/Articles/News/News/The-Linux-Foundation-Announces-the-Formation-of-the-Agentic-AI-Foundation-172815.aspx)
- At the AAIF launch (Dec 2025), MCP had 10,000 published servers and 97 million monthly SDK downloads. — [SD Times](https://sdtimes.com/ai/linux-foundation-forms-agentic-ai-foundation-to-be-new-home-for-mcp-goose-and-agents-md/); [The Stack](https://www.thestack.technology/new-foundation-openai-anthropic-block-ai-agent/)
- By mid-2026, the Tier 1 SDKs see "close to half a billion downloads a month", and the TypeScript and Python SDKs have each passed 1 billion total downloads. The official Ruby SDK reached 1.0 on 27 Jul 2026. — [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/)
- The MCP blog footer describes the project as "a Series of LF Projects, LLC". Den Delimarsky became a Lead Maintainer in April 2026, and Clare Liguori joined as a Core Maintainer. — [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/)

**Spec evolution (auth, remote servers, stateless core)**
- The previous spec release came out in November 2025 (2025-11-25). — [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/)
- The 2026-07-28 release candidate was published on 21 May 2026, beta SDKs on 29 Jun 2026, and the final spec on 28 Jul 2026. The project calls it "the largest revision of the protocol since launch." — [MCP Blog: RC](https://blog.modelcontextprotocol.io/posts/2026-07-28-release-candidate/); [MCP Blog: SDK betas](https://blog.modelcontextprotocol.io/posts/sdk-betas-2026-07-28/); [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/)
- 2026-07-28 removed protocol-level sessions and the initialization handshake (SEP-2575, SEP-2567). Servers can now scale horizontally on standard HTTP infrastructure, for example behind a round-robin load balancer with no sticky sessions. Tasks for long-running work moved into an official extension (SEP-2663). MCP Apps (server-rendered UIs) shipped as an extension. — [MCP Blog: New Roadmap, 22 Aug 2026](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/); [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/)
- Third-party migration guides add more detail. The `Mcp-Session-Id` header is gone, protocol metadata travels in `_meta` on every request, and a new `server/discover` method exists. Roots, Sampling and Logging are deprecated but stay in the spec during a deprecation window. These points are secondary, so verify them against the final spec. — [AAIF blog](https://aaif.io/blog/mcp-2026-07-28-whats-changing-and-how-to-migrate); [Developers Digest](https://www.developersdigest.tech/blog/mcp-2026-07-28-breaking-changes); [WorkOS](https://workos.com/blog/mcp-2026-spec-agent-authentication)
- Authorization changes:
  - The Enterprise-Managed Authorization extension became stable on 18 Jun 2026. It provides "zero-touch OAuth": the organization manages MCP server authorization centrally, so users sign in once. Anthropic, Microsoft and Okta are cited as adopters. — [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/)
  - 2026-07-28 also added issuer validation and issuer-bound client credentials, and made Client ID Metadata Documents the preferred way to register clients. — [MCP Blog: New Roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/)
- The 9 Mar 2026 roadmap set four priority areas: transport evolution and scalability, agent communication, governance maturation, and enterprise readiness. — [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/); [Obot summary](https://obot.ai/blog/mcp-is-growing-up-the-2026-roadmap-takes-shape/)
- The 22 Aug 2026 roadmap sets five priority areas:
  1. Agentic messaging primitives: server-initiated events such as webhooks and channels, streamed results, and steering work mid-flight, with a "Triggers & Events" Working Group.
  2. HTTP-native transport unification.
  3. Agent identity and enterprise security: DPoP, Workload Identity Federation, the ID-JAG grant, and token exchange, with IETF OAuth/WIMSE engagement.
  4. Improved primitives: a standard contract for tool results, and "progressive discovery" of tools.
  5. SDK developer experience.

  — [MCP Blog: New Roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/)

**Official MCP Registry**
- The official MCP Registry launched in preview on 8 Sep 2025 as the primary source of truth for server metadata. It is designed so that enterprises can run private subregistries that use it upstream and apply their own security and privacy criteria. — [MCP Blog: Registry preview](https://blog.modelcontextprotocol.io/posts/2025-09-08-mcp-registry-preview/)
- More than 160 servers registered within days of launch. — [Obot](https://obot.ai/blog/update-on-the-mcp-registry-project-new-chatgpt-support-for-mcp-and-what-it-means-for-enterprise-ai/)
- A 2026 vendor guide says the registry holds "nearly 2,000 servers" (secondary / unverified). A gateway comparison describes the registry as still in technical preview in mid-2026 (secondary). — [QVeris](https://qveris.ai/guides/mcp-registry/); [Maxim comparison](https://getmaxim.ai/articles/top-5-enterprise-mcp-gateway-solutions-in-2026/)

**Vendors shipping MCP servers or clients**
- OpenAI adopted MCP in March 2025 and added MCP support to ChatGPT apps in September 2025. — [Wikipedia: MCP](https://en.wikipedia.org/wiki/Model_Context_Protocol)
- Salesforce hosted MCP servers became generally available in April 2026 (29 Apr per secondary reviews). MCP clients such as Claude, ChatGPT and Cursor can work with Salesforce data under the signed-in user's permissions. — [Salesforce Developers blog](https://developer.salesforce.com/blogs/2026/04/salesforce-hosted-mcp-servers-are-now-generally-available); [Cleanlist review](https://www.cleanlist.ai/blog/2026-10-05-salesforce-mcp-server-review)
- ServiceNow's Action Fabric MCP server reached GA in May 2026 with Anthropic as a launch partner. Workday has gone "headless", exposing HR and finance data to outside agents over MCP. Microsoft offers an MCP server for Dynamics 365 ERP. — [The New Stack](https://thenewstack.io/workday-headless-mcp-agents/)
- Microsoft Copilot Studio supports MCP. SAP has no single official MCP server: S/4HANA and ECC are reached through the SAP Integration Suite MCP gateway (secondary). — [Aiondata](https://www.aiondata.io/mcp-servers)
- On 14 Oct 2026, Precisely launched an MCP server that connects Claude, ChatGPT and Copilot to SAP automation workflows. — [PR Newswire](https://www.prnewswire.com/news-releases/precisely-launches-mcp-server-for-precisely-automate-connecting-ai-assistants-to-sap-automation-302907674.html)

**Enterprise MCP gateways** (all sources below are vendor-authored comparisons)
- AWS Bedrock AgentCore Gateway (launched 2025) is a managed MCP endpoint. It turns existing APIs and Lambda functions into MCP tools, and adds PrivateLink and interceptor-based access control. Its main drawback is AWS lock-in. — [Maxim](https://getmaxim.ai/articles/top-5-enterprise-mcp-gateway-solutions-in-2026/); [Sacra](https://sacra.com/chat/h/2ffcd3eb-8d9a-48b1-b06c-4f0a71fa38f5/)
- Azure API Management's AI gateway can expose REST APIs as MCP servers, govern MCP tools and add semantic caching, with a self-hosted gateway option. — [Sacra](https://sacra.com/chat/h/2ffcd3eb-8d9a-48b1-b06c-4f0a71fa38f5/); [NeuralTrust](https://neuraltrust.ai/blog/mcp-gateways-uk-enterprise)
- Kong offers an MCP gateway as a plugin layer, with an MCP registry and per-tool ACLs.
- Cloudflare offers MCP Server Portals: one URL for all authorized servers, identity propagation through Cloudflare Access, and "shadow MCP" detection using its DLP engine. — [Maxim](https://getmaxim.ai/articles/top-5-enterprise-mcp-gateway-solutions-in-2026/)
- One analysis argues the hyperscaler gateways are becoming the default governance layer for single-cloud enterprises, while Kong-style gateways serve multi-cloud and on-prem estates. — [Sacra](https://sacra.com/chat/h/2ffcd3eb-8d9a-48b1-b06c-4f0a71fa38f5/)
- Other gateway and security vendors: Runlayer, Lasso, MCP Manager (Usercentrics), Obot. — [Obot: 13 best MCP gateways](https://obot.ai/blog/the-13-best-mcp-gateways-for-enterprise-teams/); [Maxim: MCP security tools](https://www.getmaxim.ai/articles/best-mcp-security-tools-in-2026/)

**Security concerns**
- The OWASP MCP Top 10 ranks tool poisoning as MCP03. Tool poisoning hides instructions in tool descriptions or metadata. In a related "rug pull" attack, a server changes its tool definitions after the user has approved them. Invariant Labs demonstrated tool poisoning in April 2025. — [MCP Playground](https://mcpplaygroundonline.com/blog/mcp-security-tool-poisoning-owasp-top-10-mcp-scan)
- The MCPTox benchmark (arXiv 2508.14925) is reported to have found attack success rates of up to 72.8% against poisoned tool descriptions. I saw this figure only in a vendor summary and did not check it against the paper. — [Maxim](https://www.getmaxim.ai/articles/best-mcp-security-tools-in-2026/)
- Commentators point out three limits:
  - The 2026 authorization update does not address tool poisoning, supply-chain risk or shadow servers. — [Obot](https://obot.ai/blog/the-13-best-mcp-gateways-for-enterprise-teams/)
  - Authorization is optional in the protocol, so enforcement has to be added around servers. — [NeuralTrust](https://neuraltrust.ai/blog/mcp-gateways-uk-enterprise)
  - A gateway controls which tools an agent can reach, not what the agent does inside the connected app. — [Maxim](https://www.getmaxim.ai/articles/best-mcp-security-tools-in-2026/)
- The MCP maintainers published "Tool Annotations as Risk Vocabulary: What Hints Can and Can't Do" (16 Mar 2026). The roadmap's identity work (DPoP, token exchange, issuer-bound credentials) targets token theft and token-handling risks. — [MCP Blog, posts index](https://blog.modelcontextprotocol.io/posts/); [MCP Blog: New Roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/)

**What enterprises use MCP for**
- The dominant pattern is connecting assistants and agents (Claude, ChatGPT, Copilot, Cursor) to systems of record under the user's own permissions: CRM (Salesforce), ITSM (ServiceNow), HR and finance (Workday), ERP (Dynamics 365, SAP). — [Salesforce](https://developer.salesforce.com/blogs/2026/04/salesforce-hosted-mcp-servers-are-now-generally-available); [The New Stack](https://thenewstack.io/workday-headless-mcp-agents/); [Aiondata](https://www.aiondata.io/mcp-servers)
- A second pattern is wrapping existing internal APIs or Lambda functions as governed MCP tools behind a gateway. — [Sacra](https://sacra.com/chat/h/2ffcd3eb-8d9a-48b1-b06c-4f0a71fa38f5/)

### Inferences
- MCP is now table stakes, not a differentiator. Any platform asset that is not reachable as an MCP server, or cannot call MCP tools, will look dated to buyers in late 2026. Assets need to target the stateless 2026-07-28 spec, not the 2025 session-based transport.
- The roadmap's "Triggers & Events" and server-initiated events work (Aug 2026) shows that the protocol is only now standardizing push and event semantics. An event-driven platform could stake a claim here by packaging an "event-to-agent" MCP server (a stream or alert pushing into an agent) ahead of the spec.
- Value is shifting from building servers to governing them, as the growth of gateways, subregistries, enterprise-managed auth and shadow-MCP detection shows. Reusable assets that ship a governed MCP surface sell better than raw connectors. Such assets would include allow-listing, audit logging, per-tool approval and identity propagation.
- Packaged MCP servers for systems of record are now mostly shipped by the SoR vendors themselves (Salesforce, ServiceNow, Workday, Microsoft). A platform vendor should consume those servers rather than rebuild them. The exceptions are gaps such as SAP, where there is no single official server, and, inferred, CMMS and OT systems.

### Gaps
- I did not verify the details of the 2025-06-18 and 2025-11-25 spec changes (for example structured tool output, elicitation and URL-mode elicitation) this session.
- I found no official current server count for the MCP Registry, and no confirmation of whether it has left preview as of Oct 2026.
- I found no independent survey quantifying the share of enterprises running MCP in production.
- I found nothing on native Windows MCP support in this session.

---

## 2. Agent2Agent (A2A): governance, adoption, relationship to MCP

### Takeaway
A2A is the accepted standard for agent-to-agent interoperability. It reached v1.0 with Linux Foundation stewardship and hyperscaler support. Reports from August 2026 say it moved into the AAIF beside MCP, but primary confirmation is pending. Its production footprint is materially smaller than MCP's, and much of the "150+ organizations" is endorsement rather than deployment.

### Cited Findings
- Google originated A2A (announced April 2025) and moved it to the Linux Foundation in June 2025. — [Wikipedia: Agent2Agent](https://en.wikipedia.org/wiki/Agent2Agent)
- In a 9 Apr 2026 one-year press release, the Linux Foundation reported the following (self-reported):
  - Support grew "from more than 50 to over 150" organizations, including AWS, Cisco, Google, IBM, Microsoft, Salesforce, SAP and ServiceNow.
  - The core repo passed 22,000 GitHub stars.
  - SDKs grew from Python only to five production languages: Python, JavaScript, Java, Go and .NET.
  - More than 60 organizations support the Agent Payments Protocol (AP2).

  — [PR Newswire (LF)](https://www.prnewswire.com/news-releases/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year-302737641.html); [AIwire](https://www.hpcwire.com/aiwire/2026/04/09/linux-foundation-a2a-protocol-marks-one-year-with-broad-enterprise-and-cloud-adoption/)
- A2A v1.0 is the "first stable specification". It adds multi-protocol support, enterprise-grade multi-tenancy, modernized security flows, Signed Agent Cards for cryptographic identity, and a web-aligned architecture. — [PR Newswire (LF)](https://www.prnewswire.com/news-releases/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year-302737641.html)
- Platform integration:
  - Microsoft has integrated A2A into Azure AI Foundry and Copilot Studio.
  - AWS supports it through Amazon Bedrock AgentCore Runtime.
  - Production use is reported in supply chain, financial services, insurance and IT operations, but no customers are named.

  — [PR Newswire (LF)](https://www.prnewswire.com/news-releases/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year-302737641.html)
- A2A's 2026 roadmap includes an interoperability specification, consolidation of registry efforts, expanded testing and tooling, and security best practices. — [PR Newswire (LF)](https://www.prnewswire.com/news-releases/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year-302737641.html)
- **Relationship to MCP:** the Linux Foundation positions A2A as complementary. A2A covers how agents talk to each other across organizational boundaries; MCP covers how an agent connects to tools and data. — [PR Newswire (LF)](https://www.prnewswire.com/news-releases/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year-302737641.html)
- Several outlets report that Google transferred A2A to the AAIF in August 2026, placing it next to MCP. The reported date is either 17 or 20 Aug 2026, and sources conflict. A figure of 250+ members comes from a secondary blog. I found no primary LF or AAIF release. — [Enterprise DNA](https://enterprisedna.co/resources/news/google-a2a-aaif-agent-protocol-open-standard-august-2026/); [The Robotics Media](https://theroboticsmedia.com/article/google-a2a-protocol-agentic-ai-foundation-linux-foundation-mcp-anthropic-august-20-2026); [Happyrock](https://happyrock.cloud/blog/2026-09-01_b_en/)
- **Skeptical view:** the "150+ supporting organizations" figure spans everything from "putting a logo on a website" to "running in production". A2A's production deployment scale is significantly smaller than MCP's. — [Glukhov analysis](https://www.glukhov.org/ai-systems/comparisons/a2a-protocol-2026-adoption/)
- **Real-time example:** Confluent's Streaming Agents use A2A to send insights derived from streams to third-party agents in Salesforce and ServiceNow (Feb 2026). — [SiliconANGLE](https://siliconangle.com/2026/02/26/confluent-intelligence-adds-streaming-agents-mix-enable-agent-agent-collaboration/); [Confluent Q1 2026](https://www.confluent.io/blog/2026-q1-confluent-intelligence-update/)
- A2A featured in Google's Cloud Next 2026 agent announcements. — [The Next Web](https://thenextweb.com/news/google-cloud-next-ai-agents-agentic-era)

### Inferences
- A2A matters most where a platform's agents must hand work to agents inside SaaS suites the platform does not own, such as Agentforce, ServiceNow, Copilot Studio or Gemini Enterprise. For a real-time and event platform, the Confluent pattern is the model to follow: detect in stream, then delegate to the SoR agent over A2A.
- Since A2A production use lags MCP, an A2A asset is a credibility and partner-integration asset more than a volume driver. It should rank below MCP assets but above bespoke point-to-point integrations.
- (Observation from this workspace, not external research.) The Vantiq MCP connector in this environment exposes an `a2aSendMessage` tool, which suggests the platform already has A2A plumbing that an accelerator could wrap.

### Gaps
- I found no primary LF or AAIF press release confirming the August 2026 transfer of A2A into the AAIF.
- I found no independent count of A2A production deployments, and no named enterprise production customers.

---

## 3. Agent marketplaces and stores: what form they take and what sells

### Takeaway
Every major platform now runs an agent marketplace. Each one is tied to its own runtime: AWS Marketplace with AgentCore, Salesforce AgentExchange with Agentforce, Microsoft's Agent Store with Copilot, Google's Gemini Enterprise, and the ServiceNow Store. Listings fall into four kinds: pre-built agents, agent tools and MCP servers, dev and ops tooling (observability, guardrails), and professional services. I found no reliable public data on which categories actually sell best.

### Cited Findings
- **AWS Marketplace** opened an "AI Agents and Tools" category on 16 Jul 2025. Listings span four kinds: pre-built agents, agent tools, agent development solutions, and professional services. They deploy as SaaS, containers, AMIs, APIs or on Amazon Bedrock AgentCore. — [Channel Insider](https://www.channelinsider.com/ai/the-new-aws-marketplace-category-for-ai-agents-and-tools/); [Suger seller guide](https://www.suger.io/resources/blog/ai-agents-on-aws-marketplace/)
- One comparison says AWS agents run in the buyer's own AWS account and support MCP and A2A. Seller fees conflict across secondary sources: 3% for SaaS versus 20% for public server-based listings. — [AgentMarketplace.ai](https://agentmarketplace.ai/ai-agent-marketplaces); [Suger](https://www.suger.io/resources/blog/ai-agents-on-aws-marketplace/)
- **Salesforce AgentExchange** brings AppExchange, Slack Marketplace and the Agentforce catalogue under one brand. Agents run inside Agentforce, so buyers need Salesforce plus Agentforce (secondary). — [RapidClaw](https://rapidclaw.dev/blog/ai-agent-marketplace-guide-2026); [Planetary Labour](https://planetarylabour.com/articles/agentic-ai-enterprise)
- **ServiceNow Store:** secondary sources say an AI agents category was added in either 2025 or January 2026; they conflict. — [Planetary Labour](https://planetarylabour.com/articles/agentic-ai-enterprise); [Shaffay Bajwa](https://shaffaybajwa.com/ai-agent-marketplace/)
- **Microsoft:**
  - A native Agent Store inside Microsoft 365 Copilot and a unified Microsoft Marketplace are reported by secondary sources. — [WindowsForum](https://windowsforum.com/threads/microsoft-agent-store-and-marketplace-enterprise-ai-agents-at-scale.382162/)
  - A "Windows Agent Store" was reported at Build 2026 (secondary). — [DEV Community](https://dev.to/akaranjkar08/microsoft-build-2026-developer-preview-windows-agent-runtime-multi-model-copilot-and-the-agentic-5pi)
  - As of 19 Oct 2026, Copilot Studio agents in Frontier preview can receive dedicated Microsoft Entra identities (secondary roundup). — [Big Hat Group](https://www.bighatgroup.com/blog/copilot-weekly-2026-10-19/)
- **Microsoft and UiPath** announced a bidirectional integration. UiPath agents and automations can be embedded in Copilot Studio, and Copilot agents can be brought into UiPath Studio. — [Microsoft Copilot blog](https://www.microsoft.com/en-us/microsoft-copilot/blog/copilot-studio/announcing-agentic-automation-with-bidirectional-integration-between-microsoft-copilot-studio-uipath/)
- **Google:** at Cloud Next 2026, Google renamed Vertex AI to the Gemini Enterprise Agent Platform and folded Agentspace into Gemini Enterprise. One report cites a $750M partner fund aimed at system integrators. — [The Next Web](https://thenextweb.com/news/google-cloud-next-ai-agents-agentic-era); [Pasquale Pillitteri](https://pasqualepillitteri.it/en/news/1311/gemini-enterprise-agent-platform-google-next-2026)
- **Industrial marketplaces:** Siemens' Digital Twin Composer was slated for the Siemens Xcelerator Marketplace in mid-2026. — [Siemens](https://news.siemens.com/en-us/digital-twin-composer-ces-2026/)
- **Gartner on "agent washing" (June 2025):** many vendors selling "agentic" products do not actually offer agentic AI. — [The Register](https://www.theregister.com/2025/06/29/ai_agents_fail_a_lot/); [BigDATAwire](https://www.hpcwire.com/bigdatawire/this-just-in/gartner-predicts-over-40-of-agentic-ai-projects-will-be-canceled-by-end-of-2027/)
- **MIT NANDA (Aug 2025):** buying AI tools from specialized vendors and building partnerships "succeed about 67% of the time", while internal builds succeed "only one-third as often". — [Fortune](https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/)

### Inferences
- Marketplaces are distribution channels tied to a runtime, not neutral stores. To be listed and transacted, a platform vendor's accelerators need packaging that fits each channel: a SaaS or container listing for AWS (ideally AgentCore- and MCP-compatible), an Agentforce-native or A2A-callable listing for AgentExchange, and so on.
- The MIT buy-versus-partner finding (67% vs roughly 22%) is the strongest evidence that enterprises prefer pre-built, partner-delivered assets over DIY. It directly supports a field and partner accelerator strategy.
- The four-way listing taxonomy (agents, tools, dev solutions, services) suggests that a vendor's catalogue should mix full vertical agents with horizontal tools (MCP servers, guardrail and eval components) and services-backed "solution kits".

### Gaps
- I found no public sales, install or GMV data per category for any agent marketplace (AWS, AgentExchange, Microsoft, Google, ServiceNow).
- I found no primary source for the ServiceNow Store AI-agent category launch date, nor for Microsoft Agent Store specifics.
- I did not cover UiPath's own agentic marketplace or Agentic Automation adoption figures this session.

---

## 4. Use cases with the strongest evidence of production adoption and ROI, and pilot failure rates

### Takeaway
Adoption is broad but scaled value is narrow. As of mid-2026, only about 37% of organizations report any EBIT impact from AI (McKinsey 2026), and agent scaling is concentrated in large firms. Customer service and internal workflow and knowledge automation have the strongest production evidence. Back-office automation shows the best ROI per MIT. Field service, industrial and physical AI evidence is real but largely vendor-reported. The widely cited failure rates (MIT's 95% and Gartner's 40% cancellation forecast) reflect weak integration and unclear value, not model limits.

### Cited Findings

**Analyst forecasts**
- **[FORECAST] Gartner (26 Aug 2025):**
  - 40% of enterprise apps will feature task-specific AI agents by end of 2026, up from less than 5% in 2025.
  - In a best case, agentic AI drives about 30% of enterprise application software revenue by 2035, surpassing $450B.

  — [Gartner press release](https://www.gartner.com/en/newsroom/press-releases/2025-08-26-gartner-predicts-40-percent-of-enterprise-apps-will-feature-task-specific-ai-agents-by-2026-up-from-less-than-5-percent-in-2025)
- **[FORECAST] Gartner (25 Jun 2025):**
  - More than 40% of agentic AI projects will be canceled by end of 2027, due to escalating costs, unclear business value or inadequate risk controls.
  - At least 15% of day-to-day work decisions will be made autonomously by 2028.
  - 33% of enterprise software will include agentic AI by 2028.

  — [BigDATAwire](https://www.hpcwire.com/bigdatawire/this-just-in/gartner-predicts-over-40-of-agentic-ai-projects-will-be-canceled-by-end-of-2027/)
- **[FORECAST] Gartner (5 Mar 2025):** agentic AI will autonomously resolve 80% of common customer service issues without human intervention by 2029, with a 30% reduction in operational costs. — [Gartner press release](https://www.gartner.com/en/newsroom/press-releases/2025-03-05-gartner-predicts-agentic-ai-will-autonomously-resolve-80-percent-of-common-customer-service-issues-without-human-intervention-by-20290)
- **Gartner 2026 Hype Cycle for Agentic AI:** most agentic innovations sit at the Peak of Inflated Expectations. A figure of "17% of enterprises have deployed agents to production" is attributed to it by a secondary blog and is unverified. — [Institute PM](https://www.institutepm.com/knowledge-hub/gartner-hype-cycle-agentic-ai-2026)

**McKinsey surveys**
- **McKinsey State of AI 2025** (fielded mid-2025, 1,993 respondents, 105 nations):
  - 88% use AI regularly in at least one function, up from 78%.
  - In any given business function, no more than 10% are scaling AI agents.
  - Secondary summaries add that 62% are at least experimenting with agents, 23% are scaling agents somewhere, and only 7% report fully scaled AI. These figures were not verified against McKinsey's text.

  — [McKinsey](https://www.mckinsey.com/capabilities/tech-and-ai/our-insights/the-state-of-ai-2025); [IDM](https://idm.net.au/node/15415); [Rajnandan](https://rajnandan.com/posts/mckinsey-state-of-ai-2025-analysis/)
- **McKinsey State of AI 2026** ("On the road to ROI", published 25 Aug 2026; fielded 4 May–8 Jun 2026; 1,719 respondents, 97 countries):
  - The share reporting that AI contributed to EBIT is "essentially unchanged from a year ago, at 37 percent."
  - 40% of respondents at organizations with more than $1B revenue are scaling agents in at least one function, up from 27%. Smaller organizations are flat at 22% (secondary).
  - High performers hold at about 6% (secondary).
  - About 20% say AI operating costs, including token costs, constrained their AI use.
  - 60% expect to increase AI investment.

  The primary PDF timed out on fetch. — [McKinsey PDF](https://www.mckinsey.com/~/media/mckinsey/business%20functions/quantumblack/our%20insights/the%20state%20of%20ai/the-state-of-ai-in-2026-on-the-road-to-roi-aug-2026.pdf); [MarketScale](https://www.marketscale.com/industries/software-and-technology/80-of-workers-say-ai-helps-but-only-37-see-ebit-impact.md); [UD analysis](https://www.ud.hk/en/insight/article/agent-scaling-ebit-gap-2026-09-07); [IDM](https://idm.net.au/node/15761)

**Pilot failure rates**
- **MIT NANDA, *The GenAI Divide: State of AI in Business 2025*** (lead author Aditya Challapally; Fortune coverage 18 Aug 2025):
  - "The 95% failure rate for enterprise AI solutions represents the clearest manifestation of the GenAI Divide." Only about 5% of pilots achieve rapid revenue acceleration.
  - Method: 150 leader interviews, a survey of 350 employees, and analysis of 300 public deployments.
  - More than half of GenAI budgets go to sales and marketing tools, but the biggest ROI is in back-office automation: eliminating BPO, cutting agency costs, and streamlining operations.
  - The cause is a "learning gap": tools that don't learn from or adapt to workflows, plus flawed enterprise integration.

  — [Fortune](https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/)
- Caveat: the 95% figure comes from preliminary research, not a universal failure rate. — [Let's Data Science](https://letsdatascience.com/news/mit-report-documents-genai-pilot-roi-gap-e0924d7d)
- BCG is reported (via an aggregator) to find that 5% of more than 1,250 firms achieve value at scale and 60% achieve no material value. Not verified against BCG. The same aggregator notes that PagerDuty's often-quoted "171% ROI" is expected ROI, not measured ROI. — [Digital Applied (aggregator)](https://www.digitalapplied.com/blog/agentic-ai-statistics-2026-definitive-collection-150-data-points)

**Practitioner survey: LangChain State of Agent Engineering** (fielded 18 Nov–2 Dec 2025, n=1,340; skews toward tech companies, 63%, and small firms, about 49% under 100 people)
- 57.3% have agents in production. That rises to 67% of organizations with 10k+ employees.
- Primary use cases are customer service (26.5%), research and data analysis (24.4%), and internal workflow automation (18%).
- At 10k+ organizations, internal productivity leads at 26.8%.

— [LangChain](https://www.langchain.com/state-of-agent-engineering)

**Use-case evidence**
- **Customer service:** this is the most-cited production case. The Klarna example (2.3M chats/month) is widely repeated but came only from a secondary compilation here. — [Digital Applied (aggregator)](https://www.digitalapplied.com/blog/agentic-ai-statistics-2026-definitive-collection-150-data-points)
- **Field service** (vendor survey and claims, Salesforce, Jan 2026; 6,500 service professionals and 350 U.S. mobile workers):
  - Organizations using AI report at least moderate improvement in technician utilization (88%) and dispatcher productivity (85%).
  - Technicians estimate agents could handle 35% of their admin tasks.
  - One customer with more than 1,500 field engineers reported a 40% boost in referral revenue and a 10% cut in replacement-part costs.

  — [Salesforce](https://www.salesforce.com/service/field-service-management/trends/)
- **IT operations:** the LF names IT ops among A2A production verticals (Apr 2026). ServiceNow's MCP server GA (May 2026) points to ITSM as a primary integration target. — [PR Newswire (LF)](https://www.prnewswire.com/news-releases/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year-302737641.html); [The New Stack](https://thenewstack.io/workday-headless-mcp-agents/)
- **Industrial operations and digital twins** (vendor claims):
  - PepsiCo uses Siemens and NVIDIA's Digital Twin Composer. AI agents in the model are claimed to catch up to 90% of potential issues before physical changes. — [Siemens](https://news.siemens.com/en-us/digital-twin-composer-ces-2026/)
  - Siemens Erlangen reports up to 85% lower PCB engineering effort and 40% faster time-to-market (single source, 20 Oct 2026). — [TechTimes](https://www.techtimes.com/articles/329237/20261020/nvidia-siemens-prove-autonomous-factory-ai-needs-no-prototypes-erlangen-engineering-down-85.htm)
- **Real-time and event-driven:** Confluent made Streaming Agents GA in Q2 2026. They are event-driven agents inside Flink and Kafka pipelines with a 99.99% SLA, acting on live signals rather than batch snapshots. — [Confluent Q2 2026](https://www.confluent.io/blog/2026-q2-confluent-cloud-launch/)

### Inferences
- The highest-evidence use cases are the ones closest to systems of record with clear unit economics: customer service, ITSM and IT ops, and back-office document and workflow automation. These have the most production deployments and the clearest ROI narratives.
- For a real-time platform, the strongest differentiated position is a hybrid: operational and field and industrial events trigger agents that act in ITSM, CMMS or field-service systems. This connects the platform's strength (events) to the use cases with proven ROI (service, IT ops).
- The Gartner cancellation drivers (cost, unclear value, risk controls) and MIT's "learning gap" and integration finding point to the same conclusion. Accelerators should ship with built-in ROI instrumentation, cost controls and workflow integration, not only agent logic.
- Agent scaling is concentrated in organizations with more than $1B revenue (40% vs 22%, McKinsey 2026). That is the target segment for field-team accelerators.

### Gaps
- I found no independent (non-vendor) ROI study for IT ops agents, document-processing agents, or field-service agents in 2026.
- I found no Forrester or IDC agentic AI data this session.
- I found no independent data on physical AI ROI.
- I could not verify the Gartner Hype Cycle 2026 "17% deployed" figure or McKinsey's 2026 per-function agent breakdown, because the PDF timed out.

---

## 5. Cross-cutting needs that could be packaged as reusable assets

### Takeaway
The recurring blockers are quality and reliability, security and identity, latency, and cost. Most teams have observability, but only about half run evals, and human review remains the default safety net. That makes eval harnesses, guardrails and policy gateways, human-in-the-loop approval, cost controls and governed system-of-record connectors the most reusable horizontal assets.

### Cited Findings
- **LangChain survey (Nov–Dec 2025, n=1,340):**
  - Barriers: quality is the top barrier (32%) and latency is second (20%). Security ranks second among enterprises with more than 2k employees (24.9%). Cost is cited less often than in prior years.
  - Observability: 89% have some observability and 62% have detailed tracing. Among organizations with agents in production, 94% have observability and 71.5% have full tracing.
  - Evals: 52.4% run offline evals and 37.3% run online evals. Online evals rise to 44.8% among organizations in production.
  - Review methods: human review is used by 59.8% and LLM-as-judge by 53.3%.
  - Models: more than three-quarters use multiple models.

  — [LangChain](https://www.langchain.com/state-of-agent-engineering)
- **"Measuring Agents in Production"** (arXiv 2512.04123; 306 practitioners, 20 case studies):
  - 74% depend primarily on human evaluation.
  - 68% of agents execute at most 10 steps before human intervention.
  - Reliability is the top development challenge.

  — [arXiv](https://arxiv.org/html/2512.04123v3)
- **Cost control:** about 20% of McKinsey 2026 respondents say AI operating costs, including tokens, constrained AI use. — [McKinsey PDF](https://www.mckinsey.com/~/media/mckinsey/business%20functions/quantumblack/our%20insights/the%20state%20of%20ai/the-state-of-ai-in-2026-on-the-road-to-roi-aug-2026.pdf); [MarketScale](https://www.marketscale.com/industries/software-and-technology/80-of-workers-say-ai-helps-but-only-37-see-ebit-impact.md)
- Gartner cites escalating costs and inadequate risk controls as drivers of projected project cancellations (June 2025). — [BigDATAwire](https://www.hpcwire.com/bigdatawire/this-just-in/gartner-predicts-over-40-of-agentic-ai-projects-will-be-canceled-by-end-of-2027/)
- **Guardrails, security and identity:**
  - MCP gateways enforce authentication, tool allow-lists, content policy and DLP on every call; scanners vet servers before use. — [MCP Playground](https://mcpplaygroundonline.com/blog/mcp-security-tool-poisoning-owasp-top-10-mcp-scan); [Maxim](https://www.getmaxim.ai/articles/best-mcp-security-tools-in-2026/)
  - Enterprise-Managed Authorization went stable on 18 Jun 2026, and agent identity (DPoP, workload identity, token exchange) is a top MCP roadmap item. — [MCP Blog](https://blog.modelcontextprotocol.io/posts/); [MCP Roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/)
  - Copilot Studio agents can now get dedicated Entra identities (Oct 2026, secondary). — [Big Hat Group](https://www.bighatgroup.com/blog/copilot-weekly-2026-10-19/)
  - Gartner's Anushree Verma stresses that strong security and governance are needed as agents act without humans (Aug 2025). — [Gartner](https://www.gartner.com/en/newsroom/press-releases/2025-08-26-gartner-predicts-40-percent-of-enterprise-apps-will-feature-task-specific-ai-agents-by-2026-up-from-less-than-5-percent-in-2025)
- **Workflow integration and memory:** MIT attributes failures to tools that "don't learn from or adapt to workflows" and to flawed integration. — [Fortune](https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/)
- **ITSM, CRM, ERP and HR integration:** official MCP servers now exist from Salesforce (GA Apr 2026), ServiceNow (GA May 2026), Workday and Microsoft Dynamics 365. SAP relies on its Integration Suite MCP gateway or third parties such as Precisely (Oct 2026). — [Salesforce](https://developer.salesforce.com/blogs/2026/04/salesforce-hosted-mcp-servers-are-now-generally-available); [The New Stack](https://thenewstack.io/workday-headless-mcp-agents/); [Aiondata](https://www.aiondata.io/mcp-servers); [PR Newswire](https://www.prnewswire.com/news-releases/precisely-launches-mcp-server-for-precisely-automate-connecting-ai-assistants-to-sap-automation-302907674.html)
- **Long-running work and approvals:** MCP made Tasks an official extension for long-running work (2026-07-28), and the Aug 2026 roadmap targets steering work mid-flight and server-initiated events. These are the protocol building blocks for asynchronous human-in-the-loop approval. — [MCP Roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/)

### Inferences
Prioritized horizontal asset candidates, by evidence strength:
1. **Evaluation and quality harness:** offline and online evals, LLM-as-judge plus a human review queue. Quality is the number one barrier, and about half of teams lack evals.
2. **Human-in-the-loop approval workflow:** human review is used by about 60% of teams, and 68% of agents hand off within 10 steps.
3. **Governed tool and MCP gateway pattern:** allow-lists, audit, identity propagation, DLP and tool-description pinning against rug pulls.
4. **Cost and token budget controls with ROI instrumentation:** McKinsey's 20% cost constraint, Gartner's cost driver, and the flat 37% EBIT share all point here.
5. **Connectors to ITSM, ERP and CMMS:** consume the vendor MCP servers where they exist, and build where gaps exist (CMMS, OT, SAP).
6. **Observability and tracing:** this is near-universal already, so it is a hygiene feature rather than a differentiator.

RAG over enterprise documents, document extraction and notifications are expected building blocks, but this session found no quantified demand data on them.

### Gaps
- I found no quantitative survey isolating demand for RAG, document extraction, notifications, or CMMS integration as agent components.
- I found no data on guardrail product adoption rates.

---

## 6. Edge, real-time and physical AI agents: sensors, video, robotics, digital twins

### Takeaway
NVIDIA leads, through Omniverse and Metropolis, often paired with Siemens for industrial digital twins. Confluent is establishing "streaming agents" as a product category for event-driven agents. Deployments are early, flagship-driven and mostly vendor-reported. Video analytics agents and digital-twin-in-the-loop agents are the most concrete patterns.

### Cited Findings
- **Siemens and NVIDIA "Industrial AI Operating System" (CES, Jan 2026):** Siemens and NVIDIA expanded their partnership. NVIDIA supplies AI infrastructure and simulation libraries; Siemens supplies industrial AI expertise and software. — [Siemens press](https://press.siemens.com/global/en/pressrelease/siemens-and-nvidia-expand-partnership-build-industrial-ai-operating-system); [Siemens CES press](https://press.siemens.com/global/en/pressrelease/siemens-unveils-technologies-accelerate-industrial-ai-revolution-ces-2026); [CIO.com](https://www.cio.com/article/4114691/siemens-at-ces-ai-as-an-operating-system-for-industry.html)
- **Digital Twin Composer:**
  - Siemens' Digital Twin Composer combines Siemens digital twin tools, NVIDIA Omniverse simulation and real-time plant data, and was slated for the Xcelerator Marketplace in mid-2026.
  - PepsiCo is the flagship user. Agents in the model are claimed to catch up to 90% of issues before physical changes (vendor claim).

  — [Siemens](https://news.siemens.com/en-us/digital-twin-composer-ces-2026/)
- **Other Siemens and NVIDIA work:**
  - In July 2026, Siemens expanded the NVIDIA partnership to bring self-verifying agentic AI to semiconductor and PCB design. — [Siemens–NVIDIA partnership page](https://www.siemens.com/en-us/company/artificial-intelligence/siemens-nvidia-partnership/)
  - The Erlangen electronics factory is the first fully AI-driven adaptive site. First results: up to 85% lower engineering effort and 40% faster time-to-market (single source, 20 Oct 2026). — [TechTimes](https://www.techtimes.com/articles/329237/20261020/nvidia-siemens-prove-autonomous-factory-ai-needs-no-prototypes-erlangen-engineering-down-85.htm)
- **NVIDIA Metropolis VSS (video search and summarization) blueprint:**
  - VSS is a reference architecture for video analytics agents over live and recorded streams.
  - NVIDIA reports these VSS 3 benchmarks on one H100: 330 concurrent streams for agentic search (0.79s ingestion, 2.24s retrieval) and 147 streams for alert verification (1.01s latency).
  - Deployments include Linker Vision (smart cities) and Foxconn (industrial work verification).

  — [NVIDIA Developer blog](https://developer.nvidia.com/blog/transform-video-into-instantly-searchable-actionable-intelligence-with-ai-agents-and-skills/); [NVIDIA blog: Omniverse + Metropolis](https://blogs.nvidia.com/blog/vision-ai-agent-skills-omniverse-metropolis/)
- **Confluent streaming agents:**
  - Streaming Agents became GA in Q2 2026. They are described as event-driven microservices with an AI "brain" on managed Flink and Kafka, and they scale to multi-agent systems.
  - Confluent Intelligence added A2A and multivariate anomaly detection in Q1 2026.

  — [Confluent Q2 2026](https://www.confluent.io/blog/2026-q2-confluent-cloud-launch/); [Confluent Q1 2026](https://www.confluent.io/blog/2026-q1-confluent-intelligence-update/); [Confluent: Introducing Streaming Agents](https://www.confluent.io/blog/introducing-streaming-agents/)

### Inferences
- The physical AI and edge stack is consolidating around NVIDIA for perception and simulation, Siemens and other OT incumbents for industrial context, and Kafka and Flink for event transport. A real-time agent platform's opening is the orchestration layer between them: turning video, sensor and twin alerts into governed actions in ITSM, CMMS or field-service systems with human approval. No source documents a packaged product for this layer.
- Confluent's GA Streaming Agents with A2A is the closest competitor to an event-driven agent platform. Accelerators that show detect-decide-act loops across edge, stream and enterprise systems, with HITL and audit, would differentiate against a stream-only offering.
- Video-alert verification (VSS) is a concrete, benchmarked pattern. Wrapping VSS or other vision-model alerts into an agentic triage, approval and dispatch flow is a candidate reusable asset.

### Gaps
- I found no analyst (Gartner, IDC) market sizing for physical AI or edge agents.
- I found no robotics-agent production deployment counts.
- I found no independent ROI data on digital-twin agents.
- I found no documented Confluent–NVIDIA Metropolis integration; the pairing is inferred.
- I did not cover other edge leaders (AWS IoT/Greengrass, Azure IoT Operations, Microsoft Fabric Real-Time Intelligence, Rockwell, Schneider, Palantir) this session.
