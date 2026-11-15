# OOTB audit: agents, protocols and approvals assets

Audit date: 2026-10-24. Platform: test.vantiq.com 1.45.0-SNAPSHOT, namespaces `AssetReusability_Test` and `AssetReusability_Test2`, read-only.

**Scope.** This audit covers six assets: three built (MCP Server Kit, MCP Client Kit, Agent Starter Kit) and three ideas (Event-to-agent bridge, Agent audit trail, Approval step). For each one it looks for overlap with what Vantiq 1.45 already does or ships. It is deliberately skeptical: every native feature that covers part of an asset is listed, and so is every Vantiq-published sample, training or blog post that already teaches it.

## Method and evidence limits

- **VIA documentation.** No ReadMcpResourceTool was available in this session, and the `vantiqVia` MCP server failed to connect (HTTP 401). I read the same `vantiq://via/...` URIs through the `vantiq` MCP endpoint's `resources/read`, using `tools/sync_project.py`'s `Mcp` class. Citations give the URI and section. `vantiq://via/agents/context/trip-planner-walkthrough.md` still returns "Resource not found" (B9).
- **Live checks.** All read-only:
  - `select` on `system.mcpservers`, `system.activitypatterns`, `audits`, `system.collaborations`, `system.genaiflows`, `system.services` and `system.catalogs`.
  - `execute` of read procedures: `io.vantiq.ai.A2A.getAgentCard`, `<Agent>.discussionsList` and `Broker.getAllAssemblies`.
  - MCP `tools/list` on Vantiq's own VIA endpoint.
  - Four read-only HTTP probes of an agent's advertised A2A URL. The task lookups used a fake id, and no message was sent.
  - Nothing was created, changed or deleted, and the token was never printed.
- **Public and Vantiq-published sources.**
  - Pages on dev.vantiq.com and test.vantiq.com: the release notes, MCP Server Guide, GenAI Builder, LLM Reference and Apps reference.
  - The Vantiq GitHub org:
    - `Vantiq/Contributions` (public).
    - `Vantiq/docs` and `Vantiq/training` (private to Vantiq, so these citations need org access).
- **Not verified.**
  - What the IDE's MCP Server editor can author, such as explicit tool names or annotations. No UI was opened.
  - The contents of a GenAI Flow task-audit record. I didn't enable auditing on a flow.
  - The contents of a stored discussion. None was active, and `ArsDiscussion` isn't readable directly.
  - Whether an external A2A client can POST a message to the agent endpoint. I didn't send one.
  - The Vantiq public component catalog. The namespaces are connected only to `AssetReusability_Catalog`.

### Two facts that apply to every asset below

- **The `vantiq` MCP server is itself a native MCP server.**
  - Its endpoint is `/mcp/io.vantiq.via.mcpServer`. Live, it is a `system.mcpservers` instance in the `system` namespace (`ars_version` 17).
  - It defines its tools in the explicit form: short `name`, `resource`, `resourceOp`, `inputSchema` and `outputSchema`, with MCP `annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`).
  - Its `a2aSendMessage` tool maps to `resource: system.services, resourceOp: execute, resourceId: io.vantiq.ai.A2A/messageSend`.
  - So **Vantiq already exposes A2A agents over MCP with a single tool definition**.
- **Every Vantiq agent is natively reachable over A2A from outside Vantiq.**
  - Live, `io.vantiq.ai.A2A.getAgentCard("com.vantiq.accel.agents.TemplateAgent")` advertises `supportedInterfaces: [{url: "https://test.vantiq.com/a2a/com.vantiq.accel.agents.TemplateAgent", protocolBinding: "HTTP+JSON", protocolVersion: "1.0"}]`.
  - A read-only `GET /a2a/<agent>/tasks/<fake id>` returned an A2A-shaped error (`TASK_NOT_FOUND`, domain `a2a-protocol.org`). The endpoint is served.

---

## 1. MCP Server Kit (built, `com.vantiq.accel.mcp.ServerKit` 0.1.1)

**Verdict: Partly OOTB.** The verdict is borderline with *Assembled from OOTB parts*. Hosting MCP servers is a shipped product feature (1.44), with an IDE editor and, since 1.45, generated client config. The kit's only real capability is a naming knob the product lacks; the rest is workarounds for 1.45 bugs and client documentation.

### What Vantiq does or ships natively

| Kit feature | Native equivalent | Citation |
|---|---|---|
| Turn a service into an MCP server | `system.mcpservers`, created with Add > MCP Server. A service reference produces one tool per public procedure, with descriptions from the procedure comments. It also offers instructions, resources, resource templates and prompts. The server is served at `<server>/mcp/<resourceId>`. | [MCP Server Guide](https://dev.vantiq.com/docs/system/mcpservers/index.html) §"Defining an MCP Server", §"Tools", §"Accessing an MCP Server"; [1.44 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) ("Added support for the definition of MCP Servers hosted by Vantiq", "can now be created and edited in the IDE") |
| Generated input schemas | `{tool: "/services/<svc>"}` derives `tools/list` from the service interface. | FINDINGS F4; live `system.mcpservers` `com.vantiq.accel.mcptest.TestServer` in Test and Test2 |
| Short tool names | The explicit tool form (`{name, description, resource, resourceId, resourceOp, inputSchema}`) is native. It is **what Vantiq's own VIA server uses**, with annotations and `outputSchema` as well. The public guide doesn't document it. | Live `selectOne system.mcpservers io.vantiq.via.mcpServer`; FINDINGS F5 |
| Organization-wide servers | Native ("organization wide" flag). **The kit doesn't support it.** | MCP Server Guide §"MCP Server Resource"; kit README §Limits |
| Tool annotations, `outputSchema`, resource templates | Native. VIA's server sets `readOnlyHint`, `destructiveHint` and `idempotentHint`. **The kit emits none of them.** | Live VIA server definition; MCP Server Guide §"Resource Templates" |
| Client setup | 1.45 adds a **Generate Config** button in the MCP Server pane that produces `.mcp.json` JSON. A Vantiq Developer How-To blog post (July 2026) walks through Claude Code `.mcp.json` setup with a bearer header, token creation and least-privilege profiles. The 1.45 training class "Vantiq MCP Servers" covers token hygiene (never a personal token; edit down admin profiles). | [1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) §"UI Enhancements > IDE"; `Vantiq/training` `blog/MCPServer.txt` ([video](https://youtu.be/lEBJH7MICn0)); `Vantiq/training` `class/Integration/145_Integration_L5_5.1_MCPServers.txt` ([video](https://youtu.be/HD4I-SfC-V0)) |
| Token requirements | The `user` profile in the namespace plus `expandedUser` in `system`. The kit's README and CLIENT_SETUP restate this. | MCP Server Guide §"Accessing an MCP Server" |
| Prompt arguments | The guide says a template's substitution variables "will be exposed as `arguments`". On 1.45 they aren't (F19), and the kit's warning covers this. | MCP Server Guide §"Prompts"; FINDINGS F19 |

### The delta

1. **Tool-name override.** A `{tool: ...}` entry can't take a `name` (`io.vantiq.aimanager.mcpserver.tool.ambiguous`, F5), so service-derived tools are always `<package_with_underscores>_<Service>_<proc>`. Clients cut tool IDs at about 60 to 64 characters, including their own server prefix. `exposeService` writes the explicit form for you and copies each signature into a JSON schema.
2. **Drift lint.** `describeServer` flags explicit definitions that no longer match the interface. Only the kit's own short-name mode creates that drift.
3. **Workarounds for native bugs:**
   - B3: a server can't ship in an assembly, so the kit creates it in code.
   - B5: a `null` breaks the endpoint, so the kit never writes nulls.
   - B1: prompt templates with `/` in the name fail, so the kit refuses them.
   - F19: prompt arguments aren't derived, so the kit warns.
   All four disappear when product fixes them.
4. **Client guide beyond Claude Code.** It covers VS Code's `servers` key, Cursor, Claude Desktop through `mcp-remote` (with Windows quoting), and claude.ai custom connectors. This is documentation, not a capability.

### Weak points a PM will raise

- The kit relies on a tool-definition form the public guide doesn't document, even though Vantiq's own server uses it.
- Kit-created servers are *less* capable than hand-written native ones: no annotations, no `outputSchema`, no resource templates and no organization-wide flag.
- It has never run from a real Claude, Copilot or Cursor client (FINDINGS O6). Stateless MCP 2026-07-28 interoperability is unverified (O11).

### Recommendation: keep, narrowed to the delta

- Reframe it as a stopgap **"MCP short-name and lint shim"**: `exposeService` (short names only) plus `describeServer`. Sunset it when product ships a name or prefix override on generated tools and fixes B3 and B5.
- Add annotation output, so kit servers match the native form.
- Move `CLIENT_SETUP.md` into a how-to recipe that starts from the 1.45 Generate Config button and adds only what that output lacks: VS Code, Cursor and claude.ai.
- File the naming knob, B1, B3, B5 and the F19 doc mismatch as product requests.

**Confidence: high** on the overlap: a live definition, the docs and the release notes. **Medium** on what the IDE editor can author, which wasn't opened.

### Questions for product management

- Is the explicit tool form (`name`, `resource`, `resourceOp`, `inputSchema`, `annotations`) supported for customers? Can the IDE editor author it?
- Will generated tools get a `name` or `toolPrefix` override (F5)? That would remove the kit's main reason to exist.
- When will B3 (MCP servers in assemblies) and B5 (null breaks the endpoint) be fixed?
- Does Generate Config cover VS Code (`servers`) and Cursor, or only `.mcp.json`?
- Is the gap between the guide's claim that template variables "will be exposed as `arguments`" and the observed `arguments: []` a bug or a doc error?

---

## 2. MCP Client Kit (built, `com.vantiq.accel.mcpclient.ClientKit` 0.1.0)

**Verdict: Partly OOTB.** Vantiq natively consumes external MCP servers in GenAI flows, covering tools, resources, prompts and listings, with Secrets and a tool-authorizer hook. The kit's real addition is a per-tool policy and a shared registry. Most of its procedures are thin wrappers around native components.

### What Vantiq does or ships natively

| Kit feature | Native equivalent | Citation |
|---|---|---|
| Call external MCP tools from an LLM | The Tool component's `mcpTools`: `{alias: {url, transport, headers}}` with `@secrets(...)`. Added in 1.43. | `vantiq://via/genaiflows/context/components/resources/tool.md` §"MCP tools"; `vantiq://via/llms/context/tools.md` §"Tool sources"; [LLM Reference](https://dev.vantiq.com/docs/system/llms/index.html) §"MCP Tools"; 1.43 release notes |
| Servers chosen at run time | `mcpTools` and `mcpServers` can be overridden per execution (wholesale replacement). | `tool.md` §"Runtime configuration"; `mcp-list.md` §"MCP servers"; FINDINGS C1 |
| `listTools`, `listResources`, `listPrompts` | The McpList component (1.45). VIA itself recommends exposing a listing "as a one-task GenAI Procedure", which is exactly what the kit's private flows are. | `vantiq://via/genaiflows/context/components/resources/mcp-list.md` §"Authoring guidelines"; [1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) |
| `readResource`, `renderPrompt` | The McpResource component (with `contentOnly`, URI templates and binary-as-base64) and PromptFromMcp, both 1.45. | `vantiq://via/genaiflows/context/components/resources/mcp-resource.md`; `.../prompt-from-mcp.md` |
| Authorizer and write gate | The `authorizer` (`name, arguments`) on Tool, and `functionAuthorizer` on `submitPrompt`. `aiExecute = authorized` covers VAIL tools; MCP tools are implicitly `allow`. `invocationLimit`. `toolParameterOverride` keeps secrets out of prompts. | `vantiq://via/llms/context/tools.md` §"Tool authorizer", §"Tool parameter override"; LLM Reference §"Tool Authorizer" |
| Tool annotations for write detection | McpList rows include `annotations` when a server declares them. | `mcp-list.md` §"Kind" |
| `ask` | PromptFromMessages followed by a Tool with an authorizer is the documented composition. A Vantiq training class demonstrates consuming another namespace's MCP server through a GenAI procedure attached to a Conversation widget. | `tool.md` §"JSON examples"; `Vantiq/training` `145_Integration_L5_5.1_MCPServers.txt` |
| `GuardedMcpTool` | A Tool task with a default `authorizer`. User-defined Components with `appliedTo` are native. | `vantiq://via/genaiflows/context/flows/components.md`; FINDINGS C2 |
| Secrets in headers | `@secrets(<name>)` in `headers`. | `tool.md` §"MCP tools" |

**What isn't native:**

- There is no MCP source type: the sources manifest lists none.
- MCP tools can't be used from `submitPrompt` or the SubmitPrompt activity pattern ("MCP tools are an `<aicomp_tool>` feature only", `llms/context/tools.md` §"Tool support").
- No component calls one MCP tool deterministically without an LLM. The kit doesn't add that either.

### The delta

1. **Per-tool allow and deny across servers.**
   - The native Tool component exposes every tool of each configured server. VIA says "there is no per-tool selection" (`mcp-list.md` §"Authoring guidelines").
   - The authorizer receives only `(name, arguments)`, not the server. The kit's cached catalog maps a tool name to its servers, so `allowedTools` and `writeTools` can be enforced.
   - A one-server allow-list in an authorizer is trivial VAIL. The multi-server, annotation-aware policy is the real addition.
2. **A registry as data.** Aliases, URLs and Secret names live in one type, reused by every flow through `connectionConfig`, instead of JSON pasted into each flow. This saves setup time, but it's also the only way to change servers without republishing flows.
3. **An optional per-call approval hook** (`writeApprovalProcedure`). It overlaps with asset 6.

### Weak points a PM will raise

- **The live round trip has never run** (FINDINGS O9). If `@secrets(...)` doesn't resolve in *runtime* headers, the registry design falls back to creating a flow per server set (kit `NOTES.md` §"Not verified").
- A native denial aborts the whole flow (C3), so the policy can't be fed back to the model. The kit can only steer it with the prompt.
- Six of its 14 public procedures (`listTools`, `listResources`, `listPrompts`, `readResource`, `renderPrompt`, `ask`) repackage native components.

### Recommendation: keep, narrowed to the delta

- Reframe it as **"MCP tool policy for the native Tool component"**: the registry, `authorizeTool`, `authorizeWriteTool`, `checkTool`, `connectionConfig` and `GuardedMcpTool`.
- Demote `ask` and the list, read and render procedures to recipe examples, or keep them clearly labeled as conveniences.
- Don't put the kit in front of field teams until O9 passes.
- File per-tool selection on `mcpTools`, and a server alias in the authorizer call, as product requests. Either would shrink the kit to a recipe.

**Confidence: high** that consuming MCP servers is native. **Medium** on how much the delta is worth, until the live test closes.

### Questions for product management

- Is per-tool selection (an allow-list) on `mcpTools` planned?
- Could the authorizer receive the server alias, and would a denial be returned to the LLM instead of aborting the flow?
- Does `@secrets(...)` resolve in runtime-config headers? Is OAuth for external MCP servers planned, or only static headers?
- Is a deterministic call-a-tool component planned? Events need it (asset 4).

---

## 3. Agent Starter Kit (built, `com.vantiq.accel.agents.StarterKit` 0.1.0)

**Verdict: Already OOTB.** The orchestrator is the Vantiq-published TripPlanner pattern, nearly line for line, and the template agent is VIA's MinimalAgent example plus documented calls. What the kit adds is test findings and one documented configuration block.

### What Vantiq does or ships natively

| Kit feature | Native or published equivalent | Citation |
|---|---|---|
| Orchestrator `handleRequest`: tag discovery, then agent cards, then planner GenAI procedure, then `executePlan` | **`TripPlannerDiscussion.userRequestSkill`** in Vantiq/Contributions, updated 2026-06-18 for discussions and 2026-07-20. It has one routing skill, the same `isAgent` plus `ars_properties.tags` query, the same `getAgentCard` loop, and the same `* ${name}[input] - ${desc}` template rendered into a ReWOO planner prompt, then `executePlan`. | [Contributions/TripPlanner](https://github.com/Vantiq/Contributions/tree/master/TripPlanner) (`procedures/com/vantiq/trip/TripPlannerDiscussion_userRequestSkill.vail`, `_selectAgents.vail`, `genaiflows/.../TripPlanner_planTripRequest.json`) |
| Planner pattern documentation | Input, then PromptFromTemplate, then LLM, then Transform to a `PlanningGraph`, then `executePlan` or `executePlanAsSequence`. | `vantiq://via/agents/context/agent-planning.md` §"Planning Agents"; `vantiq://via/agents/context/agent-definition.md` §"Discovering and Describing Agents" |
| Template agent with skills | An `isAgent` service with `isAgentSkill` interface entries and dispatch-quality descriptions. The VIA example even includes the `getCurrentTask` try/catch the kit's `taskContext` uses. | `vantiq://via/agents/context/examples/MinimalAgent.json`; `.../MinimalAgent_summarizeText.vail`; `vantiq://via/agents/context/agent-skills.md` |
| Domain state keyed by discussion | Documented: "the discussion id can be used as a foreign key to find the entity". | `vantiq://via/agents/context/agent-state.md` §"Multi-Agent Discussions" |
| Human in the loop | `io.vantiq.ai.Agent.requestUserInput`, forwarded up the A2A chain to the original requester. | `vantiq://via/agents/context/agent-user-input.md` |
| Dispatch LLM override | `agentExtensionConfig.requestDispatch.llm` and `algorithm: tools`. | `vantiq://via/agents/context/agent-extension-config.md` |
| `listAgents`, `healthCheck` discovery | 1.45 IDE: Show > GenAI Agents lists every agent with its tags and skills. | [1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) §"UI Enhancements > IDE" |
| "Test through A2A" | 1.45 Service Builder: the Interface tab can "send a test message to the Agent". VIA's `test.md` gives the A2A test workflow. The VIA MCP server has `a2aSendMessage`. | 1.45 release notes; `vantiq://via/agents/instructions/test.md`; live VIA `tools/list` |
| Expose the orchestrator to MCP clients | Vantiq's native pattern is one MCP tool that maps to `io.vantiq.ai.A2A/messageSend`, as in VIA's `a2aSendMessage` and the CakeWalk `askForeman` tool in Vantiq training. That keeps dispatch, Tasks and `input-required`. The kit instead advises exposing skills directly through the Server Kit, which bypasses them (its README says so). | Live VIA server definition; `Vantiq/training` `145_Integration_L5_5.1_MCPServers.txt`, `blog/MCPServer.txt` |
| Training | The AI Multi-Agent Architecture class (1.44) uses CakeWalk, a ForemanOrchestrator coordinating agents, and `requestUserInput` for a purchase authorization. | `Vantiq/training` `class/Agents/144_AIA_L1_1.5_AgentService.txt` ([video](https://youtu.be/Q9iMxKy5xnI)) |

### The delta

There's no product capability. The additions are:

- Dispatch on AI Foundation's LLM, a single documented config block (F1).
- The direct-call `contextId` fallback for `executePlan` (F15).
- The B10 workaround: call `handleRequest` directly for compound requests.
- `healthCheck`.
- Prompting lessons: give the planner a concrete counter-example (F18).
- Corrections to VIA's docs: the dispatcher model and when its LLM and Secret are created (B9, F2).

All of these are knowledge, not code a customer needs installed.

### Recommendation: drop and replace with a how-to recipe

- Write **"Build a planner orchestrator on 1.45"**. Point to TripPlannerDiscussion and the VIA docs, then list the gotchas: F1, F2, F7, F14 and B10, F15, F18, the empty `VANTIQ_A2A_SECRET`, and B9.
- Show the native way to expose an orchestrator over MCP: one tool mapped to `io.vantiq.ai.A2A/messageSend`.
- Retire the assembly once the recipe exists. If field teams want something installable, ask product to publish TripPlanner as a catalog assembly instead of maintaining a fork.

**Confidence: high.**

### Questions for product management

- Is TripPlanner the supported reference for orchestrators? Would product publish it as a catalog assembly?
- Is B10 known: does the dispatcher split a compound message into parallel calls of one skill?
- Will `agentExtensionConfig` become configurable at install (F3)?
- When will the missing TripPlanner walkthrough and the outdated prerequisites doc be fixed (B9)?

---

## 4. Event-to-agent bridge (idea)

**Verdict: Assembled from OOTB parts.** For A2A, every piece is native, and a fire-and-forget push is under a day of VAIL. For MCP, the idea isn't buildable as stated: MCP has no standard way for a server to push to an outside host yet, and Vantiq's endpoint is request and response.

### What Vantiq does or ships natively

| Bridge function | Native equivalent | Citation |
|---|---|---|
| Detect the event | VEH patterns: EventStream, Threshold, Dwell, Missing, Join, Window and others, plus Procedure, PublishToSource and GenAIFlow. | `vantiq://via/collaborationtypes/context/activity-pattern-list.txt`; live `system.activitypatterns` (67 patterns) |
| Outside agents **pull** from Vantiq over A2A | Every agent card advertises an A2A 1.0 HTTP+JSON endpoint, and the endpoint answers. | Live `getAgentCard`; live probe `GET /a2a/<agent>/tasks/<id>` returned `TASK_NOT_FOUND` |
| Outside agents **pull** over MCP | One MCP tool mapped to `io.vantiq.ai.A2A/messageSend` reaches any agent. Vantiq's own VIA server and the CakeWalk training example do this. | Live VIA server definition (`a2aSendMessage`); `Vantiq/training` `blog/MCPServer.txt` |
| **Push** to an outside agent | A REMOTE source (REST, OAuth, `@secrets`), plus the `io.vantiq.a2a.Message` and `Part` builders to form the payload, plus a JSON-RPC `message/send` POST. `io.vantiq.ai.A2A.messageSend` accepts only a Vantiq `agentName`, so there is **no native remote A2A client**. | `vantiq://via/sources/context/REMOTE-usage.txt`; `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/a2a.md` (`messageSend(agentName ...)`) |
| Push to an outside MCP host | Not possible natively, and not standardized. The MCP Triggers & Events working group only began in August 2026. Vantiq can call an outside agent's MCP tools only through an LLM-mediated Tool task, because no component makes a deterministic `tools/call`. | `research_notes/Vantiq asset reuse strategy/agentic_ai_ecosystem_trends.md` (MCP roadmap); `tool.md` §"Mode" |
| Retries and a delivery log for outbound sends | Not native. It's the Notification Hub's delta. | `research_notes/OOTB audit/operations_industrial.md` §1 |

### The delta

- A generic **outbound A2A client for non-Vantiq agents**: send to a URL or agent card, poll `tasks/get` or stream, handle `input-required`, and authenticate to Agentforce, ServiceNow or Copilot Studio.
- A basic version (POST one alert as a message and log the Task) is a REMOTE source plus about 30 lines of VAIL. Lifecycle handling adds perhaps a day.

### Recommendation: drop and replace with a how-to recipe

- Write **"Hand a Vantiq alert to an external agent"**:
  - VEH detection, then a REMOTE POST of an A2A `message/send`, with the Task logged.
  - The reverse direction: external agents call the agent's own A2A endpoint, or one MCP tool mapped to `A2A/messageSend`.
- Drop the MCP push half until the spec defines triggers.
- Ask product for remote agents in `A2A.messageSend` and in `PlanningGraph` agent nodes.
- If product says no, a narrow **remote A2A client** building block could be justified later. Fold its delivery logging into the Notification Hub rather than creating a new asset.

**Confidence: medium.** The inbound endpoint was confirmed live. The outbound REMOTE path wasn't prototyped, and no message was sent to the A2A endpoint.

### Questions for product management

- Is calling non-Vantiq A2A agents (by URL or agent card) from `A2A.messageSend` or from plans on the roadmap?
- Is the advertised `/a2a/<agent>` endpoint supported for outside clients? What is its auth model (a Vantiq token only, or OAuth)? Are A2A push-notification webhooks supported?
- Will Vantiq's MCP endpoint support server-initiated notifications once the spec defines them?

---

## 5. Agent audit trail (idea)

**Verdict: Assembled from OOTB parts.** Each record the asset wants to join already exists natively, and several are explicitly described as audit features. The only gap is one correlated view, and it hinges on a correlation key not yet confirmed.

### What Vantiq does or ships natively

| Audit element | Native equivalent | Citation |
|---|---|---|
| What the user and the agent said and did | **Discussions**: a persistent record of client-to-agent interactions, including messages and artifacts. VIA says discussions "can be used to audit actions taken by both the user and the agent". They're read through the generated `discussionsGetById` and `discussionsList`. | `vantiq://via/agents/context/agent-state.md` §"Discussions", §"Discussion Management API"; live `TemplateAgent` interface (generated `discussions*`) |
| Per-request history | A2A Task `history` and `artifacts`, plus `getDispatchPlan()`. These live in memory only and are discarded when the task completes. | `agent-state.md` §"Tasks"; `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/agent.md` |
| LLM decisions and tool calls | **GenAI Flow Task Auditing** (1.40): a per-task switch writes a permanent `audits` record with the task's inputs, outputs, timestamp and security context. Live, every task in the generated `a2a_dispatchPlan` flow has an `enableAuditing` field. | [GenAI Builder](https://dev.vantiq.com/docs/system/genaibuilder/index.html) §"GenAI Flow Task Auditing"; 1.40 release notes; live `system.genaiflows` in Test2 |
| Tool-authorizer decisions | `audits` accepts user-defined records (`INSERT audits(...)` from any procedure, so from an authorizer too). Types can be flagged `audited`. Records are immutable and visible under Administer. `system.logs` also keeps the `log.info` lines authorizers write. | [Resource Reference Guide](https://dev.vantiq.com/docs/system/resourceguide/index.html) §"Audits", §"User Defined Audits"; live `audits` in Test2 (2,051 records); FINDINGS C9 |
| Who approved, when, from which device | The Notify `response` event and the collaboration `results.responses` carry the username, response time, device id and location. | [Apps reference](https://dev.vantiq.com/docs/system/apps/index.html) §"Notify"; live `system.activitypatterns` `Notify` |
| Changes made by AI coding assistants | VIA Session records (1.44) and the Resource Changes pane (1.45). | 1.44 and 1.45 release notes |
| Token usage | GenAI Flow Service LLM metrics and the "LLM Activity" Grafana dashboard (1.44). | 1.44 release notes |

### The delta

1. **One correlated record per agent request.** This means joining the discussion, GenAI task audits, authorizer and guardrail decisions, and approvals on the A2A `contextId` or `taskId`. That works only if each record carries the id. It's unverified for GenAI task-audit records, and our own Guardrails and Client Kit don't write it today.
2. **Retention and export** of that view.

The join itself is a query procedure, about a day's work once the ids are present.

### Recommendation: drop and replace with a how-to recipe

- Write **"Audit an agent end to end with native records"**:
  - Enable discussions on the client side.
  - Turn on task auditing for the planner, Tool and solver tasks.
  - Write an `audits` record in each authorizer and guardrail decision, tagged with `getCurrentTask().contextId`.
  - Query by `contextId`.
- Merge the one code change into existing kits: the Client Kit authorizer and Guardrails should insert native `audits` records with the `contextId`.

**Confidence: medium.** I didn't inspect an actual task-audit record or a stored discussion.

### Questions for product management

- Do GenAI task-audit records include the A2A `taskId` and `contextId`, and the end user, when the flow runs inside an agent?
- Can `enableAuditing` be set on the generated `a2a_dispatch*` flows, and does it survive regeneration on save and install (A-F4)?
- How long are discussions retained? Is an agent run-trace or observability view planned?

---

## 6. Approval step (idea)

**Verdict: Partly OOTB.** Mobile approvals are fully native: request, response, timeout, escalation and record. So are in-conversation approvals for whoever started an agent request. The real gap is narrow: **a designated approver who isn't the requester, reached on Teams, Slack or email**, through one call that VEHs, procedures and agents share.

### What Vantiq does or ships natively

| Approval function | Native equivalent | Citation |
|---|---|---|
| Ask named users and capture their decision | The Notify pattern sends a Client form to the listed `users`. It raises `response` and `firstResponse` events with `submitValue`, `username` and device info, supports `firstResponseFilter`, and keeps responses in collaboration results. | Apps reference §"Notify"; live `system.activitypatterns` `Notify` (`configurationProperties`, `events`, `results`) |
| Timeout and escalation | Notify's `maxResponseTime` raises `responseTimeout`. Escalate and EscalateState can expire, cancel or renew an escalation, and since 1.45 Escalate can run inside LoopWhile (repeat reminders). | Apps reference §"Escalate", §"EscalateState"; [1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html) §"Visual Event Handlers" |
| Roles and cleanup | Assign sets collaborator roles. Closing a collaboration retracts pending notifications and cancels scheduled escalations. | `vantiq://via/collaborations/context/common.txt` §"Status Lifecycle" |
| Synchronous "ask and wait" from code | `Event.request(serviceEvent, data, timeout)` triggers a handler such as **Event → Notify → Reply** and returns the answer. VIA documents this exact chain for agent approvals. | `vantiq://via/agents/context/agent-user-input-bridge.md` §"Notification"; `.../built-in-services/event-processing.md` |
| In-browser approval | `io.vantiq.Callback.invoke` to a Conversation widget. VIA's example asks whether withdrawing money is OK. Conversation widgets have had Action Buttons since 1.42. | `agent-user-input-bridge.md` §"Direct Communication"; 1.42 release notes |
| Agent approval | `requestUserInput` ("obtain permission prior to acting") returns `input-required` to the original A2A caller, even from a downstream agent. `aiExecute = authorized` plus an authorizer gates tool calls. Vantiq's CakeWalk training uses `requestUserInput` for a purchase authorization. | `vantiq://via/agents/context/agent-user-input.md`; `vantiq://via/llms/context/tools.md` §"Tool authorizer"; `Vantiq/training` `144_AIA_L1_1.5_AgentService.txt`; FINDINGS A-F8 |
| Channel building blocks | CHATBOT source: Teams and Slack through Azure Bot Service, with inbound `message` events and replies. EMAIL source: IMAP receive since 1.45, plus SMTP. SMS (outbound only) and PUSH_NOTIF. | `vantiq://via/sources/context/CHATBOT.txt`, `CHATBOT-usage.txt`; `vantiq://via/sources/context/EMAIL.txt` §"Receiving mail"; 1.45 release notes |
| Our own adjacent assets | Notification Hub: outbound only (Teams Workflows webhook, Slack Web API). Document Intake: a review queue with `approve` and `reject`. | `com.vantiq.accel.notify.Hub` README; `com.vantiq.accel.intake.DocumentIntake/NOTES.md` |

**Native limits found:**

- VIA says "the Vantiq Notify pattern is limited to use on a mobile device" (`agent-user-input-bridge.md` §"Notification").
- The Chat pattern starts a chatroom "in the Vantiq Mobile App", not in Teams or Slack (Apps reference §"Chat").
- `requestUserInput` always goes to the request's **initiator**, not to a separate approver.
- The CHATBOT source drops every Bot Framework activity except `message` (`CHATBOT-usage.txt` §"Source events in rules"). Card actions sent as `invoke` activities (Teams `Action.Execute`, for example) would never arrive.

### The delta

1. **Approver ≠ requester on non-mobile channels.** Post the request to Teams, Slack or email, then correlate the reply to the pending approval: a CHATBOT message with an approval id, an email reply over IMAP, or a signed REST link.
2. **One callable contract.** Implement it as the documented `a2a_requestUserInput` bridge plus an `Event.request` service event, so agents keep calling `requestUserInput`, VEHs and procedures call the same event, and mobile users keep Notify.
3. Optional quorum, delegation and approval records, written as native `audits` (see asset 5).

### Recommendation: keep, narrowed to the delta, and build it inside the Notification Hub

- Don't present this as "approvals for Vantiq". Present it as **"Teams, Slack and email channels for Vantiq's native human-in-the-loop"**: inbound reply correlation added to the Hub's existing channels and Secrets, exposed through the native bridge and `Event.request` hooks.
- Mobile approvals, timeouts and escalation stay native and get a recipe.

**Confidence: medium-high** on the native coverage. **Medium** on feasibility: Teams and Slack button clicks through CHATBOT weren't tested.

### Questions for product management

- Is Notify (or a successor) planned for channels other than the mobile app?
- Can `requestUserInput` route to someone other than the initiator, such as a manager?
- Does the CHATBOT source pass through Teams Adaptive Card submits, and are Slack interactive buttons supported through Azure Bot Service? Is CHATBOT still the strategic Teams and Slack path?
- Would product rather own approval channels in the platform than in an accelerator?

---

## Summary

| # | Asset | Verdict | Key native or shipped overlap | Delta | Recommendation | Confidence |
|---|---|---|---|---|---|---|
| 1 | MCP Server Kit | Partly OOTB | `system.mcpservers` with the IDE editor (1.44); service-derived tools; explicit tool form used by Vantiq's own VIA server; organization-wide servers; Generate Config for `.mcp.json` (1.45); Vantiq blog and training on client setup | A short-name override for generated tools; drift lint; B1, B3, B5 and F19 workarounds; client notes beyond Claude Code | Keep, narrowed: a stopgap "short-name and lint shim" with a sunset; add annotations; turn CLIENT_SETUP into a recipe | High |
| 2 | MCP Client Kit | Partly OOTB | Tool `mcpTools` with `@secrets` (1.43); McpList, McpResource and PromptFromMcp (1.45); runtime overrides; authorizer; `aiExecute`; training demo | Per-tool allow and write policy across servers (native has no per-tool selection, and the authorizer can't see the server); a shared registry | Keep, narrowed: "MCP tool policy"; demote `ask` and list, read, render; finish O9 first | Medium |
| 3 | Agent Starter Kit | Already OOTB | **TripPlannerDiscussion** in Vantiq/Contributions (same orchestrator code shape); VIA MinimalAgent; documented planner pattern, `requestUserInput`, discussion-as-foreign-key and `agentExtensionConfig`; 1.45 agent test and GenAI Agents pane; CakeWalk training | Test findings and one config block | Drop and replace with a how-to recipe ("planner orchestrator on 1.45" plus gotchas); ask product to publish TripPlanner | High |
| 4 | Event-to-agent bridge | Assembled from OOTB parts | VEH detection; a native A2A 1.0 endpoint per agent (confirmed live); an MCP tool mapped to `A2A/messageSend`; REMOTE source and A2A message builders | An outbound client for non-Vantiq A2A agents (not native: `messageSend` takes local names only); MCP push not standardized | Drop and replace with a how-to recipe; request remote-agent support from product | Medium |
| 5 | Agent audit trail | Assembled from OOTB parts | Discussions ("can be used to audit"); GenAI Flow Task Auditing (1.40, `enableAuditing` on every task); user-defined `audits`; Notify response records; `system.logs` | One correlated view by `contextId`; unverified id propagation | Drop and replace with a how-to recipe; make the Client Kit and Guardrails write native `audits` | Medium |
| 6 | Approval step | Partly OOTB | Notify with response, timeout and record; Escalate; Event → Notify → Reply via `Event.request`; `Callback.invoke`; `requestUserInput` and `input-required`; `aiExecute = authorized`; CHATBOT and EMAIL IMAP sources | A designated approver on Teams, Slack or email with reply correlation, behind the native bridge so agents, VEHs and procedures call it the same way | Keep, narrowed, built inside the Notification Hub | Medium-high |
