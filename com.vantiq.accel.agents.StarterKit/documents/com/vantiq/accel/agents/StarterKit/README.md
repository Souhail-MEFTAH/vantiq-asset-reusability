# Agent Starter Kit (com.vantiq.accel.agents.StarterKit) v0.1.0

> **Retired on 2026-10-25.** This asset is no longer in the catalog. Use the recipe "Planner agent starter on native agents" (`recipes/planner-agent-starter.md` in the program repository) instead.

A working pair of Vantiq agents to copy from. The **template agent** shows the pieces every agent needs: dispatch-quality skill descriptions, Tasks, domain state and human-in-the-loop input. The **orchestrator** plans each request across a team of agents that it discovers by tag, then runs the plan. Both agents dispatch with the AI Foundation LLM, so one OpenAI key covers everything.

## What you get

| Resource | Kind | Purpose |
|---|---|---|
| `com.vantiq.accel.agents.TemplateAgent` | Agent (service, `isAgent: true`) | Template to copy. Tracks work items with three skills: `createWorkItem`, `listWorkItems`, `completeWorkItem`. Tagged `accel-agent`. |
| `com.vantiq.accel.agents.Orchestrator` | Agent | One skill, `handleRequest`, which discovers the agents tagged `agentTag`, plans with the GenAI procedure `planRequest`, and runs the plan with `io.vantiq.ai.Agent.executePlan`. |
| `com.vantiq.accel.agents.StarterKit` | Service | `healthCheck()` and `listAgents(tag)`. |
| `com.vantiq.accel.agents.WorkItem` | Type | The template agent's domain entity. |
| `com/vantiq/accel/agents/StarterKit/README.md` | Document | This guide. |
| `com/vantiq/accel/agents/StarterKit/planner-prompt.md` | Document (hidden) | The orchestrator's planner prompt. |

## Before you install

1. Install **AI Foundation** (`com.vantiq.accel.ai.Foundation`) from the same catalog and set its `openAIKeySecret` to a Secret holding your OpenAI key. Both agents dispatch with its LLM, `com.vantiq.accel.ai.Generative`, and the orchestrator also plans and answers with it.
2. Don't create `io.vantiq.a2a.agentDispatch` or `VANTIQ_A2A_SECRET`. The server creates both when an agent service is saved, and the Secret starts **empty**. The kit's agents don't use them (see [Dispatch LLM](#dispatch-llm)). Fill in `VANTIQ_A2A_SECRET` with an OpenAI key only if you build agents that keep the default dispatcher. Otherwise their requests fail with `Missing credentials`.

## Configuration

| Property | Type | Default | Description |
|---|---|---|---|
| `agentTag` | String | `accel-agent` | The orchestrator delegates to every agent whose `ars_properties.tags` contains this tag. `healthCheck` reports the agents it finds. |

## Verify

1. Run `com.vantiq.accel.agents.StarterKit.healthCheck()`. You want `healthy: true`. `problems` explains anything that's wrong, and `discovery.agents` lists the orchestrator's team.
2. Send the template agent a request through A2A (see [Test through A2A](#test-through-a2a)), for example *"Create a work item titled 'Renew the TLS certificate' with high priority."* The task should come back `completed`, with the new item in its artifacts.

## How the template agent works

| Concept | Where to look |
|---|---|
| **Skill descriptions** | Each skill's description comment says when to dispatch to it (trigger phrases), what goes in, and what comes back. Every parameter has a `DESCRIPTION`. The dispatcher only sees these words, so they decide whether requests are routed correctly. |
| **Tasks** | `TemplateAgent.taskContext()` calls `io.vantiq.ai.Agent.getCurrentTask()` to get the task id and its `contextId` (the discussion id). The call throws outside A2A dispatch, so it's wrapped in try/catch and the skills still work when they're called directly. |
| **Domain state** | `createWorkItem` saves a `WorkItem` with the discussion id as a foreign key, and `listWorkItems` and `completeWorkItem` look items up by it. State lives in the database, not in memory, so it survives restarts and works across requests in the same discussion. |
| **Human in the loop** | When `createWorkItem` gets no priority, it calls `io.vantiq.ai.Agent.requestUserInput(...)`. The task goes to `input-required`, the question reaches the original requester even through the orchestrator, and the skill resumes with the answer. |

## Clone the template into your own agent

1. **Pick names.** For example, the agent `com.acme.orders.OrderAgent` and the entity `com.acme.orders.Order`.
2. **Copy the type.** Save `com.vantiq.accel.agents.WorkItem` under your name and replace its properties with your entity's. Keep a natural key and an indexed `contextId`.
3. **Copy the procedures.** For each `TemplateAgent_*` procedure, change the `package` line and the service name in `PROCEDURE TemplateAgent.<name>`, then rewrite the body for your domain. Keep `taskContext` as it is. Save procedures before the service.
4. **Copy the service.** Copy `com.vantiq.accel.agents.TemplateAgent`, rename it, and rewrite the `description` (what the agent is for, in one or two sentences) and each skill's `interface` entry. Keep:
   - `isAgent: true`, and `isAgentSkill: true` on every skill.
   - `agentExtensionConfig`, so dispatch keeps using AI Foundation.
   - `ars_properties.tags: ["accel-agent"]` (or your `agentTag`), so the orchestrator finds it.
   - Make each `interface` entry's `parameters` and `returnType` match its procedure exactly. A mismatch shows up in the service's `vailErrors`.
5. **Don't copy generated resources.** The server generates `a2a_dispatchPlan`, `a2a_dispatchSkill`, `discussions*`, `ActiveCollabs*` and `<Agent>.PartitionedState` for every agent.
6. **Check discovery** with `StarterKit.listAgents("accel-agent")`, then test it through A2A.

Skill-description checklist (rewrite until dispatch routes reliably):
- Start with what the skill does, in one sentence.
- Add "Dispatch to this skill when the user asks to ..." with the verbs and nouns people actually use.
- Describe the input in plain words and say which parameters are optional and what happens when they're missing.
- Describe the return value.
- Write parameter descriptions as instructions to the dispatcher, for example "Pass it only when the user stated one".

## Test through A2A

Always test agents through A2A rather than by executing a skill. `execute` skips dispatch, discussions, Tasks and `requestUserInput`.

- **From an MCP client** connected to the Vantiq VIA server: call `a2aSendMessage` with `agentName` and a message `{role: "user", messageId: <new UUID>, parts: [{kind: "text", text: "..."}]}`. Check that `status.state` is `completed` and read the reply in `status.message` and `artifacts`.
- **From VAIL:**

  ```
  var task = io.vantiq.ai.A2A.sendMessage("com.vantiq.accel.agents.TemplateAgent", io.vantiq.a2a.Message.forValue("List my open work items"))
  log.info("{}: {}", [task.status.state, task.status.message])
  ```

- **Continuing a discussion:** pass the `contextId` from the previous task in the next message, so that `listWorkItems` sees the items created earlier.
- **`input-required`:** when the task asks a question (for example the priority), answer with a new message that has the **same `taskId`**.
- **The orchestrator:** send the same kinds of requests to `com.vantiq.accel.agents.Orchestrator`. Each `handleRequest` call logs its plan (`Orchestrator: plan for ...` at INFO). To see a plan without running it, execute `Orchestrator.planRequest({task: "...", availableAgents: "..."}, {})`.

## The orchestrator

`handleRequest` follows the planner-as-GenAI-procedure pattern:

1. `StarterKit.listAgents(agentTag)` reads each tagged agent's A2A agent card (its description and skill names).
2. `Orchestrator.planRequest`, a GenAI procedure (prompt template, then the LLM, then a transform), asks the LLM for a ReWOO plan: steps that store results in `#E1`, `#E2` and so on, using agents, `system.llm` or `system.user` as tools. The transform turns the plan into an `io.vantiq.ai.PlanningGraph`, with an edge wherever a step mentions another step's variable. Steps with no edge between them run in parallel, so the prompt tells the planner to write "After #E1, ..." when one step must wait for another, for example listing items after creating one.
3. `io.vantiq.ai.Agent.executePlan(plan, request, null, {"system.llm": {llm: "com.vantiq.accel.ai.Generative"}})` sends each agent step as an A2A subtask that shares the orchestrator's `contextId`, runs the `system.llm` steps, and writes the final `response`.

**Calling it.** Through A2A, the orchestrator's own dispatcher first maps the message to `handleRequest`. The orchestrator uses the `tools` dispatch algorithm (one tool call, no extra planning), but on 1.45 with gpt-4.1-mini the dispatcher may still split a compound message ("create X, then list Y") into several `handleRequest` calls that run **in parallel**, so the order between the parts isn't guaranteed. When order matters, call `handleRequest` directly. It then makes one plan for the whole request and chains the steps:

```
var answer = com.vantiq.accel.agents.Orchestrator.handleRequest("Log a high-priority work item to patch the VPN gateway, then tell me which work items are open.")
```

Direct calls work from VAIL, REST or an MCP tool. They start a fresh `contextId` for the plan, and the planner can't ask the user follow-up questions.

To change how it plans, edit `planner-prompt.md`. Its variables are `${task}` and `${availableAgents}`, and literal braces must be written as `{{` and `}}`. To give the orchestrator a different team, change `agentTag`, or copy the orchestrator and tag a different set of agents.

## Dispatch LLM

Both agents set:

```json
"agentExtensionConfig": {
  "https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}
}
```

The orchestrator also sets `"algorithm": "tools"`, because its only skill does its own planning. Dispatch then uses AI Foundation's LLM and Secret instead of `io.vantiq.a2a.agentDispatch` and `VANTIQ_A2A_SECRET`. On 1.45 the generated `a2a_dispatchPlan` and `a2a_dispatchSkill` flows still name `io.vantiq.a2a.agentDispatch`; the override is applied when the agent runs. To use the default dispatcher in your copy, remove the block and fill in `VANTIQ_A2A_SECRET`.

## Exposing skills as MCP tools (optional)

With the MCP Server Kit installed, you can expose agent skills to Claude, Copilot or Cursor:

```
com.vantiq.accel.mcp.ServerKit.exposeService(
    serviceName: "com.vantiq.accel.agents.TemplateAgent",
    procedures: ["listWorkItems", "createWorkItem", "completeWorkItem"])
```

- Always pass `procedures`. An agent's interface also contains generated `discussions*` and `ActiveCollabs*` procedures that shouldn't be tools.
- MCP calls run the skill directly, without dispatch. There is no Task, so `contextId` is null (items aren't tied to a discussion and `listWorkItems` lists everything) and `requestUserInput` isn't called (a missing priority defaults to `medium`). Write skills so they still work that way, as the template does.
- The MCP client's own model does the routing, so the skill descriptions matter just as much.
- To give an MCP client one tool that plans across the whole team, expose the orchestrator's skill: `exposeService(serviceName: "com.vantiq.accel.agents.Orchestrator", procedures: ["handleRequest"])`. It runs as a direct call (see [The orchestrator](#the-orchestrator)).

## Limits

- `agentExtensionConfig` can't be changed at install, so dispatch always uses `com.vantiq.accel.ai.Generative`. To switch provider, install a Foundation variant that defines the same LLM name.
- A2A Tasks are kept in memory and are lost when an agent restarts. Work items are persisted.
- Each A2A message without a `contextId` starts a new discussion. Pass the `contextId` along to keep a conversation.
- Through A2A, a compound message may be split into parallel `handleRequest` calls (see [The orchestrator](#the-orchestrator)). Call `handleRequest` directly when order matters.
- The orchestrator plans once and doesn't re-plan. A step that fails leaves its error in the evidence, and the final answer reports it.
- Each orchestrated A2A request makes about 5 or more LLM calls on gpt-4.1-mini: orchestrator dispatch, the plan, a dispatch and an answer for each agent step, and the final answer. That's roughly $0.01 per request.
