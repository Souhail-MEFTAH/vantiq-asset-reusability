# Planner agent starter on native agents

Build a team of Vantiq agents with native 1.45 features: a template agent with skills, and a planner orchestrator that discovers the team by tag, plans each request with a GenAI procedure and runs the plan over A2A.

## Replaces

The **Agent Starter Kit** (`com.vantiq.accel.agents.StarterKit` 0.1.0). Native Vantiq is enough because everything the kit installed is configuration of built-in features, and Vantiq already publishes each part:

- **The orchestrator** is Vantiq's TripPlanner sample (`TripPlannerDiscussion.userRequestSkill` in [Vantiq/Contributions](https://github.com/Vantiq/Contributions/tree/master/TripPlanner)). It uses the same flow: tag query, agent cards, ReWOO planner GenAI procedure, then `io.vantiq.ai.Agent.executePlan`.
- **The template agent** is VIA's MinimalAgent example (`vantiq://via/agents/context/examples/MinimalAgent.json`), plus documented calls: `getCurrentTask`, `requestUserInput`, and the discussion id as a foreign key.
- **Testing:** 1.45 adds agent test messages in the Service Builder, and the Show > GenAI Agents pane lists every agent with its tags and skills.

What the kit added was its test findings. They are in [Gotchas you found](#gotchas-you-found).

## What you need

- Vantiq 1.45. Checked on test.vantiq.com 1.45.0-SNAPSHOT. The agent framework dates from 1.43, and Tasks, Discussions and full A2A from 1.44.
- A generative LLM for planning and dispatch. The examples use `com.vantiq.accel.ai.Generative` (openai/gpt-4.1-mini) from AI Foundation, the shared-LLM prerequisite. Any generative `system.llms` resource works. You can also use the server-managed `io.vantiq.a2a.agentDispatch`, but only after someone fills in `VANTIQ_A2A_SECRET` in the IDE; it is created empty (see the gotchas).
- The developer profile in the namespace, to create types, services, procedures, GenAI procedures and documents.
- For calls from outside Vantiq, an access token for the namespace. These checks used a developer token; a least-privilege token wasn't tested.
- Nothing to install. GenAI procedures run their Python Transform in the built-in GenAI Flow service.

All names below use the package `com.example.agents`. Replace it with your own. Save each resource in the IDE (the Type editor, Service Builder, procedure editor, GenAI Builder and Documents), or through the Vantiq VIA MCP server's `upsert`. **Save in the order given**: a service's skills must exist before its interface lists them, and a GenAI procedure's service must exist before the flow.

## Steps

### 1. The domain type

The template agent keeps its state in the database, with the conversation id (`contextId`) as a foreign key. This is the pattern `vantiq://via/agents/context/agent-state.md` describes under "Multi-Agent Discussions".

Type `com.example.agents.Ticket`:

```json
{
  "name": "com.example.agents.Ticket",
  "role": "standard",
  "properties": {
    "ticketId": {"type": "String", "required": true},
    "title": {"type": "String", "required": true},
    "priority": {"type": "String"},
    "status": {"type": "String"},
    "contextId": {"type": "String"},
    "createdAt": {"type": "DateTime"}
  },
  "naturalKey": ["ticketId"],
  "indexes": [
    {"keys": ["ticketId"], "options": {"unique": true}},
    {"keys": ["contextId"], "options": {"unique": false}}
  ]
}
```

### 2. The template agent's skills

Each skill is a service procedure. Its description comment and each parameter's `DESCRIPTION` are all the dispatcher sees, so follow the contract in `vantiq://via/agents/context/agent-skills.md`:

- what the skill does;
- "Dispatch to this skill when the user asks to ..." with the words people actually use;
- the input, including what happens when an optional value is missing;
- the return value.

`TicketAgent.createTicket` shows the three agent calls you will reuse: Tasks (`getCurrentTask`), human in the loop (`requestUserInput`) and domain state.

```vail
// Opens a help-desk ticket and saves it in the current conversation. Dispatch to this skill when the
// user asks to 'open', 'create', 'log' or 'raise' a ticket, issue or incident. Input: a short title and
// an optional priority (low, medium or high); when the priority is missing, the skill asks the user.
// Returns: the saved ticket as an Object with ticketId, title, priority, status ("open") and contextId.
package com.example.agents

STATELESS PROCEDURE TicketAgent.createTicket(
    title String REQUIRED DESCRIPTION "A short title in the user's own words, for example 'VPN drops every hour'.",
    priority String DESCRIPTION "low, medium or high. Pass it only when the user stated one; otherwise leave it out and the skill asks."
): Object

// Tasks: the A2A task this call belongs to. Its contextId identifies the conversation.
// getCurrentTask() throws outside A2A dispatch (a direct execute), so guard it.
var taskId = null
var contextId = null
try {
    var task = io.vantiq.ai.Agent.getCurrentTask()
    taskId = task.id
    contextId = task.contextId
} catch (noTask) {
    log.debug("createTicket called outside an A2A task")
}

// Human in the loop: ask the original requester for a missing value. The question travels back
// through any orchestrator, and the call blocks until the requester answers.
var answer = priority
if ((answer == null || answer == "") && taskId != null) {
    var reply = io.vantiq.ai.Agent.requestUserInput("What priority should '" + title + "' have: low, medium or high?")
    answer = reply.toString()
}
var level = "medium"
if (answer != null) {
    var lower = answer.toLowerCase()
    if (lower.indexOf("high") >= 0) {
        level = "high"
    } else if (lower.indexOf("low") >= 0) {
        level = "low"
    }
}

// Domain state: persist the entity with the conversation id as a foreign key.
var ticket = {ticketId: uuid(), title: title, priority: level, status: "open", contextId: contextId, createdAt: now()}
INSERT com.example.agents.Ticket(ticket)
return ticket
```

`TicketAgent.listTickets` reads the state back, scoped to the conversation:

```vail
// Lists help-desk tickets in the current conversation. Dispatch to this skill when the user asks to
// 'list', 'show' or 'what are' their tickets, issues or incidents, or which ones are open. Input: an
// optional status filter (open or closed). Returns: an array of ticket Objects (ticketId, title,
// priority, status), newest first. The array is empty when nothing matches.
package com.example.agents

STATELESS PROCEDURE TicketAgent.listTickets(
    status String DESCRIPTION "Optional filter: open or closed. Leave it out to list every ticket."
): Object ARRAY

var qual = {}
try {
    qual.contextId = io.vantiq.ai.Agent.getCurrentTask().contextId
} catch (noTask) {
    log.debug("listTickets called outside an A2A task, so every conversation is listed")
}
if (status != null && status != "") {
    qual.status = status.toLowerCase()
}
var tickets = []
for (row in SELECT FROM com.example.agents.Ticket WITH LIMIT = 50 WHERE qual ORDER BY createdAt DESC) {
    tickets.push({ticketId: row.ticketId, title: row.title, priority: row.priority, status: row.status})
}
return tickets
```

### 3. The template agent

Service `com.example.agents.TicketAgent`:

- `isAgent: true` makes the server generate the A2A framework.
- `isAgentSkill: true` makes a procedure dispatchable.
- The tag is what the planner discovers.
- `agentExtensionConfig` points dispatch at your LLM instead of `io.vantiq.a2a.agentDispatch`.
- Each interface entry's parameters and return type must match its procedure, or the service reports `vailErrors`.

```json
{
  "name": "com.example.agents.TicketAgent",
  "description": "Opens and lists help-desk tickets for the people it talks to. Use for requests to raise, log or review a ticket, issue or incident.",
  "isAgent": true,
  "agentExtensionConfig": {
    "https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}
  },
  "ars_properties": {"tags": ["helpdesk"]},
  "interface": [
    {
      "name": "createTicket",
      "description": "Opens a help-desk ticket and saves it in the current conversation. Dispatch to this skill when the user asks to 'open', 'create', 'log' or 'raise' a ticket, issue or incident. Input: a short title and an optional priority (low, medium or high); when the priority is missing, the skill asks the user. Returns: the saved ticket as an Object with ticketId, title, priority, status (\"open\") and contextId.",
      "isAgentSkill": true,
      "parameters": [
        {"name": "title", "type": "String", "multi": false, "required": true, "description": "A short title in the user's own words, for example 'VPN drops every hour'."},
        {"name": "priority", "type": "String", "multi": false, "required": false, "description": "low, medium or high. Pass it only when the user stated one; otherwise leave it out and the skill asks."}
      ],
      "returnType": {"type": "Object", "multi": false}
    },
    {
      "name": "listTickets",
      "description": "Lists help-desk tickets in the current conversation. Dispatch to this skill when the user asks to 'list', 'show' or 'what are' their tickets, issues or incidents, or which ones are open. Input: an optional status filter (open or closed). Returns: an array of ticket Objects (ticketId, title, priority, status), newest first. The array is empty when nothing matches.",
      "isAgentSkill": true,
      "parameters": [
        {"name": "status", "type": "String", "multi": false, "required": false, "description": "Optional filter: open or closed. Leave it out to list every ticket."}
      ],
      "returnType": {"type": "Object", "multi": true}
    }
  ]
}
```

Don't author what the server generates for every agent: `a2a_dispatchPlan`, `a2a_dispatchSkill`, `discussions*`, `ActiveCollabs*` and `<Agent>.PartitionedState`.

### 4. The planner prompt

Document `com/example/agents/planner-prompt.txt`. It's TripPlanner's ReWOO prompt, rewritten to return JSON and to use the platform tool names `system.llm` and `system.user`. `${availableAgents}` and `${task}` are filled in at run time. Literal braces must be doubled (`{{` and `}}`).

```text
You are the planner for a team of Vantiq agents. Break the user's request into the smallest set of steps that fully answers it, and name the tool that produces the evidence for each step.

Tools:
${availableAgents}
* system.llm[input] - A general-purpose language model. Use it to reason over, compare, summarize or reformat the evidence from earlier steps. Input: a complete, self-contained instruction that includes the evidence variables it needs.
* system.user[input] - Asks the person who made the request a question. Use it only when the request is missing information that no agent can supply. Input: the question.

Rules:
- Use an agent when its description or skills match the work. Write its input as a clear natural-language request, phrased as if the user were talking to that agent directly. Pass on every detail the user gave (names, titles, priorities, dates, ids) and nothing else: no descriptions, reasons, deadlines or advice the user didn't write. For example, "open a ticket for the broken printer" becomes "Open a ticket titled 'Broken printer'", not one with an added description.
- Store each step's result in a variable #E1, #E2, ... numbered in order. A later step uses an earlier result by writing its variable inside its input, for example "Summarize #E1 in two sentences".
- Steps run in parallel unless a step mentions another step's variable. When a step must happen after another one, even without using its result (for example listing tickets after opening one), start its input with "After #E1, ...".
- Steps that are truly independent must not mention each other's variables.
- Use only the tool names listed above, spelled exactly. Never invent a tool.
- Keep the plan short, usually 1 to 4 steps. Don't add a final "answer the user" step: the system writes the final answer from the evidence.
- If no agent can help, return a single system.llm step that explains what the team can't do.

Reply with only a JSON array and no other text, in this form:
[
  {{"plan": "What this step does and why", "evidence": {{"name": "#E1", "tool": "<tool name>", "input": "<input for the tool>"}}}},
  {{"plan": "What the next step does", "evidence": {{"name": "#E2", "tool": "<tool name>", "input": "<input that may mention #E1>"}}}}
]

Request: ${task}
```

### 5. The planner orchestrator

Save the parts in this order:

1. The service from step 5d with `"interface": []`, because the GenAI procedure needs its service to exist.
2. The GenAI procedure (5a).
3. The skill (5c).
4. The full service (5d).

**5a. GenAI procedure** `planRequest` on service `com.example.agents.Planner`: prompt from the template, then the LLM, then a Python transform to an `io.vantiq.ai.PlanningGraph`. The server generates the `Planner.planRequest(input, config)` procedure for it.

```json
{
  "name": "planRequest",
  "serviceName": "com.example.agents.Planner",
  "description": "Builds a ReWOO plan for a request and returns it as an io.vantiq.ai.PlanningGraph. Input: {task, availableAgents}.",
  "isComponent": false,
  "isPrivate": false,
  "returnType": {
    "type": "Object"
  },
  "assembly": {
    "Input": {
      "component": "io.vantiq.ai.components.InitialInput",
      "configuration": {},
      "children": [
        "BuildPrompt"
      ]
    },
    "BuildPrompt": {
      "component": "io.vantiq.ai.components.PromptFromTemplate",
      "configuration": {
        "promptTemplate": {
          "type": "documents",
          "value": "com/example/agents/planner-prompt.txt"
        }
      },
      "children": [
        "Planner"
      ]
    },
    "Planner": {
      "component": "io.vantiq.ai.components.LLM",
      "configuration": {
        "llm": "com.vantiq.accel.ai.Generative",
        "outputType": "String"
      },
      "children": [
        "ToPlanningGraph"
      ]
    },
    "ToPlanningGraph": {
      "component": "io.vantiq.ai.components.Transform",
      "configuration": {
        "transformInPlace": false,
        "transformation": {
          "type": "Code Block",
          "value": {
            "language": "python",
            "code": "# Turns the planner's ReWOO-style JSON array into an io.vantiq.ai.PlanningGraph.\n# Each step {\"plan\", \"evidence\": {\"name\": \"#E1\", \"tool\", \"input\"}} becomes a node. A step whose\n# input mentions an earlier step's variable gets an edge from that step, so independent steps run\n# in parallel and dependent ones wait for their evidence.\nimport re\nfrom langchain_core.utils.json import parse_json_markdown\n\nsteps = parse_json_markdown(input)\nif isinstance(steps, dict):\n    wrapped = [steps.get(k) for k in (\"steps\", \"plan\", \"evidence\") if isinstance(steps.get(k), list)]\n    steps = wrapped[0] if wrapped else [steps]\n\nnodes = []\nfor step in steps:\n    evidence = step.get(\"evidence\") or {}\n    nodes.append({\n        \"id\": str(evidence.get(\"name\")),\n        \"desc\": str(step.get(\"plan\", \"\")),\n        \"tool\": str(evidence.get(\"tool\")),\n        \"input\": str(evidence.get(\"input\", \"\"))\n    })\n\nedges = []\nfor src in nodes:\n    pattern = re.escape(src[\"id\"]) + r\"(?![0-9])\"\n    for tgt in nodes:\n        if src[\"id\"] != tgt[\"id\"] and re.search(pattern, tgt[\"input\"]):\n            edges.append({\"source\": src[\"id\"], \"target\": tgt[\"id\"]})\n\nreturn {\"nodes\": nodes, \"edges\": edges}"
          }
        }
      },
      "inputType": {
        "type": "String"
      },
      "outputType": {
        "type": "Object"
      },
      "children": []
    }
  }
}
```

**5b. The transform's code**, the same code as in the JSON above, readable. Each step `{"plan", "evidence": {"name": "#E1", "tool", "input"}}` becomes a node. A step that mentions another step's variable gets an edge from it. Steps without an edge run in parallel.

```python
# Turns the planner's ReWOO-style JSON array into an io.vantiq.ai.PlanningGraph.
# Each step {"plan", "evidence": {"name": "#E1", "tool", "input"}} becomes a node. A step whose
# input mentions an earlier step's variable gets an edge from that step, so independent steps run
# in parallel and dependent ones wait for their evidence.
import re
from langchain_core.utils.json import parse_json_markdown

steps = parse_json_markdown(input)
if isinstance(steps, dict):
    wrapped = [steps.get(k) for k in ("steps", "plan", "evidence") if isinstance(steps.get(k), list)]
    steps = wrapped[0] if wrapped else [steps]

nodes = []
for step in steps:
    evidence = step.get("evidence") or {}
    nodes.append({
        "id": str(evidence.get("name")),
        "desc": str(step.get("plan", "")),
        "tool": str(evidence.get("tool")),
        "input": str(evidence.get("input", ""))
    })

edges = []
for src in nodes:
    pattern = re.escape(src["id"]) + r"(?![0-9])"
    for tgt in nodes:
        if src["id"] != tgt["id"] and re.search(pattern, tgt["input"]):
            edges.append({"source": src["id"], "target": tgt["id"]})

return {"nodes": nodes, "edges": edges}
```

**5c. The routing skill** `Planner.routeRequest`. It's TripPlanner's `userRequestSkill` adapted to 1.45. It shows the skill names in the agent list, uses the same LLM for `system.llm` steps and for the final answer, and adds a `contextId` fallback so the skill can also be called directly.

```vail
// Routes every user message to the help-desk team: plans it across the agents tagged 'helpdesk', runs
// the plan and answers from the results. Call this skill exactly once per user message and pass the whole
// message, even when it asks for several things. Input: the user's complete message. Returns: the
// answer as a String.
package com.example.agents

STATELESS PROCEDURE Planner.routeRequest(
    request String REQUIRED DESCRIPTION "The user's entire message, word for word."
): String

// 1. Discover the team by tag and describe it from each agent's A2A card (TripPlanner's selectAgents).
var qual = {isAgent: true, "ars_properties.tags": "helpdesk"}
var agentsWithDesc = []
for (svc in SELECT name FROM system.services WHERE qual) {
    var card = io.vantiq.ai.A2A.getAgentCard(svc.name)
    var skills = []
    for (skill in card.skills) {
        skills.push(skill.name)
    }
    agentsWithDesc.push({name: svc.name, desc: card.description + " Skills: " + skills.join(", ") + "."})
}
var template = "@repeat(agents)* ${name}[input] - ${desc}
@endrepeat"
var availableAgents = io.vantiq.text.Template.format(template, {agents: agentsWithDesc})

// 2. Plan with the GenAI procedure: prompt template, then LLM, then transform to io.vantiq.ai.PlanningGraph.
var plan = Planner.planRequest({task: request, availableAgents: availableAgents}, {})
log.info("Planner plan for '{}': {}", [request, plan])

// 3. Run the plan. Inside an A2A task, pass a null contextId so the steps join the task's conversation.
//    Called directly (VAIL, REST) there is no task, and executePlan then requires a contextId.
var contextId = null
try {
    io.vantiq.ai.Agent.getCurrentTask()
} catch (noTask) {
    contextId = uuid()
}
var options = {}
options["system.llm"] = {llm: "com.vantiq.accel.ai.Generative"}
var result = io.vantiq.ai.Agent.executePlan(plan, request, contextId, options)
return result.response
```

**5d. The orchestrator service** `com.example.agents.Planner`. The `tools` algorithm maps a message to the one skill with a single tool call. The default `planning` algorithm would plan once in the dispatcher and again in `planRequest`.

```json
{
  "name": "com.example.agents.Planner",
  "description": "Front door for the help-desk team. Plans each message across the agents tagged 'helpdesk', runs the plan and answers from the results.",
  "isAgent": true,
  "agentExtensionConfig": {
    "https://vantiq.com/agents/requestDispatch": {"algorithm": "tools", "llm": "com.vantiq.accel.ai.Generative"}
  },
  "ars_properties": {"tags": ["orchestrator"]},
  "interface": [
    {
      "name": "routeRequest",
      "description": "Routes every user message to the help-desk team: plans it across the agents tagged 'helpdesk', runs the plan and answers from the results. Call this skill exactly once per user message and pass the whole message, even when it asks for several things. Input: the user's complete message. Returns: the answer as a String.",
      "isAgentSkill": true,
      "parameters": [
        {"name": "request", "type": "String", "multi": false, "required": true, "description": "The user's entire message, word for word."}
      ],
      "returnType": {"type": "String", "multi": false}
    }
  ]
}
```

### 6. Call agents over A2A from VAIL

`io.vantiq.ai.A2A.messageSend` (or its twin `io.vantiq.ai.A2A.sendMessage`) works from any service. Read the outcome with `task.getStateValue()`, and return plain fields.

```vail
// Sends a text message to an agent over A2A and returns the outcome as plain data.
package com.example.agents

STATELESS PROCEDURE AgentClient.ask(
    agentName String REQUIRED DESCRIPTION "Fully qualified name of the agent service.",
    text String REQUIRED DESCRIPTION "The message to send.",
    contextId String DESCRIPTION "contextId of an earlier task, to continue that conversation.",
    taskId String DESCRIPTION "taskId of an input-required task, to answer its question."
): Object

var message = io.vantiq.a2a.Message.build(parts: [io.vantiq.a2a.Part.buildText(text)], contextId: contextId, taskId: taskId)
var task = io.vantiq.ai.A2A.messageSend(agentName, message)

// task.status.state is an enum in VAIL: test task.getStateValue(), never status.state == "completed".
// Return plain fields: a raw Task can't be returned from a procedure.
var reply = null
if (task.status.message != null) {
    reply = task.status.message.parts[0].text
}
return {state: task.getStateValue(), reply: reply, taskId: task.id, contextId: task.contextId}
```

Service `com.example.agents.AgentClient`:

```json
{
  "name": "com.example.agents.AgentClient",
  "description": "Calls agents over A2A from VAIL.",
  "interface": [
    {
      "name": "ask",
      "description": "Sends a text message to an agent over A2A and returns {state, reply, taskId, contextId}.",
      "parameters": [
        {"name": "agentName", "type": "String", "multi": false, "required": true, "description": "Fully qualified name of the agent service."},
        {"name": "text", "type": "String", "multi": false, "required": true, "description": "The message to send."},
        {"name": "contextId", "type": "String", "multi": false, "required": false, "description": "contextId of an earlier task, to continue that conversation."},
        {"name": "taskId", "type": "String", "multi": false, "required": false, "description": "taskId of an input-required task, to answer its question."}
      ],
      "returnType": {"type": "Object", "multi": false}
    }
  ]
}
```

- To continue a conversation, pass the earlier task's `contextId`.
- When `state` is `input-required`, `reply` holds the agent's question. Answer with the same `taskId`.

### 7. Call agents from outside Vantiq

**HTTP (A2A HTTP+JSON).** Every agent card advertises `https://<server>/a2a/<agent>`; get it with `io.vantiq.ai.A2A.getAgentCard("<agent>")`. POST a message to `<url>/message:send` with a bearer token. Keep the token in an environment variable, never in the command:

```bash
curl -s -X POST "https://test.vantiq.com/a2a/com.example.agents.TicketAgent/message:send" -H "Authorization: Bearer $VANTIQ_TOKEN" -H "Content-Type: application/json" -d '{"message": {"role": "user", "kind": "message", "messageId": "6f1c0e52-0d3a-4c1e-9a77-1b2c3d4e5f60", "parts": [{"kind": "text", "text": "List my open tickets."}]}}'
```

The response is the A2A Task: `id`, `contextId`, `status.state`, `status.message.parts`, and `artifacts` holding the skill's typed result. Send a new `messageId` each time. Add `"contextId"` to continue a conversation, or `"taskId"` to answer an `input-required` question.

**MCP.** The Vantiq VIA MCP server's `a2aSendMessage` tool sends any agent a message, and these checks used it. It is defined as one MCP tool mapped to `io.vantiq.ai.A2A/messageSend`, so an MCP client gets dispatch, Tasks and `input-required`. Exposing skill procedures directly as tools skips all three.

**Vantiq Clients.** `client.a2aMessageSend(agentName, message)` and `client.a2aMessageStream(...)`, or the Discussion Widget.

### 8. Test with 1.45's agent test messages

- **Service Builder.** Open the agent; in the Interface tab, the General section can send the agent a test message and show the response. This runs the real dispatch path. Executing a skill procedure doesn't, because it skips dispatch, Tasks, discussions and `requestUserInput`.
- **Show > GenAI Agents.** It lists every agent with its description, tags and skills. Use it to check that the planner's tag query will find a new agent.
- **Outside the IDE**, use the VIA MCP server's `a2aSendMessage`, step 6 or step 7.

Send these to the agent you're testing:

| Send to | Message | Expect |
|---|---|---|
| `TicketAgent` | `Open a ticket titled 'VPN drops every hour'.` | `input-required`, asking for the priority |
| `TicketAgent`, same `taskId` and `contextId` | `High` | `completed`; the ticket in `artifacts` with `priority: "high"` |
| `TicketAgent`, same `contextId` | `List my open tickets.` | `completed`; only this conversation's tickets |
| `Planner` | `Open a low-priority ticket titled 'Printer jam on floor 3'.` | `completed`; the planner delegated to `TicketAgent` |

## Gotchas you found

| # | Gotcha | What to do |
|---|---|---|
| B10 | **Compound requests race over A2A.** The dispatcher can split "open X, then list Y" into two parallel calls of the planner's one skill. That happened with both the `planning` and `tools` algorithms on gpt-4.1-mini, and even with "call exactly once" in the description. | When order matters, call the skill directly from VAIL or REST, as in `Planner.routeRequest(...)`. It makes one plan, and "After #E1, ..." chains the steps. |
| G14 | In VAIL, `task.status.state` is an enum: it prints `Completed`, but `== "completed"` is always false. A raw Task can't be returned from a procedure (`not.json.object`). | Use `task.getStateValue()` and return plain fields (step 6). |
| G15 | `io.vantiq.ai.A2A.messageSend` (A2A service doc) and `io.vantiq.ai.A2A.sendMessage` (agent-invocation doc) both exist and behave the same. | Pick one. |
| A-F1, A-F2, B9 | The default dispatcher `io.vantiq.a2a.agentDispatch` is `openai/gpt-5.4-mini` (the docs say gpt-4.1). It reads `VANTIQ_A2A_SECRET`, which is created **empty** when the first agent service is saved. Requests then fail with "Missing credentials". | Set `agentExtensionConfig.requestDispatch.llm` to an LLM whose key you manage. The generated `a2a_*` flows still name `agentDispatch`; the override applies at run time. Or fill in `VANTIQ_A2A_SECRET` in the IDE. |
| A-F15 | `executePlan` called outside an A2A task fails with `executePlan.contextId ... required`. | Pass a fresh `contextId` when there's no task, and null inside one (step 5c). A non-null `contextId` sends `system.user` questions to the legacy `<Agent>.a2a_requestUserInput` bridge. |
| new | `executePlan` runs only inside an **agent** service. From a client it fails with `io.vantiq.service.required`; from a plain service, with `io.vantiq.service.not.agent`. | Put planners on an `isAgent` service. |
| A-F7 | `executePlan` runs steps without an edge between them in parallel. | The prompt tells the planner to write "After #E1, ..." when order matters. |
| A-F18 | gpt-4.1-mini planners add details the user never gave. An abstract "don't add details" rule isn't enough. | Keep the concrete counter-example in the prompt. |
| A-F9 | `getCurrentTask()` throws outside A2A dispatch, for example a direct execute or an MCP tool call. | Wrap it in try/catch, as both skills do. |
| new | VAIL won't chain a method onto a procedure call: `requestUserInput(...).toString()` fails to compile with "Chained expressions cannot be applied to a VAIL procedure invocation". A property access such as `getCurrentTask().contextId` compiles. | Assign the result first, then call the method. |
| new | The A2A HTTP endpoint advertises protocol 1.0, but it decodes parts in the older shape. `{"text": ...}` parts with `"role": "ROLE_USER"` fail with HTTP 500 "Failed to decode". | Send `"kind": "text"` parts and `"role": "user"` (step 7). |
| A-F5 | Saving a GenAI procedure before its service fails with `io.vantiq.aimanager.component.service.not.found`. | Save the service shell first (step 5). |
| G16 | The MCP `delete` tool with a `qual` on `serviceName` and `name` fails for GenAI procedures. | Delete a flow by its `<service>:<name>` id. Deleting an agent service also deletes its skills, its `a2a_*` flows and its `PartitionedState` type. |
| TripPlanner | The published sample's planner flow hard-codes `io.vantiq.a2a.agentDispatch`, so it needs `VANTIQ_A2A_SECRET`. It parses a text plan ("Plan: ... #E1 = Tool[input]") whose tools are named `LLM` and `User`. | This recipe uses a JSON plan with `system.llm` and `system.user`; the `system.llm` step was checked. TripPlanner's `LLM` and `User` names weren't tested. |

## Verify

Run on 2026-10-25 (UTC) in `AssetReusability_Test2`, with the code above deployed under the scratch package `com.vantiq.scratch.plannerrecipe` and the real OpenAI key behind `com.vantiq.accel.ai.Generative`. Afterwards I deleted every scratch resource (the flow by id, then the services, type and document). A final query found no services, procedures, types, flows or documents left in the package.

| # | What ran | Result |
|---|---|---|
| 1 | All resources saved in the order above | No `vailErrors` on the three services. The first save of `createTicket` failed on the chained `.toString()`; the code above is the fixed version. |
| 2 | `TicketAgent.createTicket("Sample: badge reader offline", "High")` and `listTickets("open")`, executed directly | Ticket saved with `priority: "high"` and `contextId: null`. The list returned it. |
| 3 | `a2aSendMessage` to `TicketAgent`: "Open a ticket titled 'VPN drops every hour'." | `input-required`: "What priority should 'VPN drops every hour' have: low, medium or high?" |
| 4 | `AgentClient.ask(TicketAgent, "High", taskId, contextId)` from VAIL | `{state: "completed", reply: "Ticket created successfully ..."}`. The same task resumed, and the ticket was saved with `priority: "high"` and the conversation's `contextId`. |
| 5 | HTTP `POST https://test.vantiq.com/a2a/<TicketAgent>/message:send` from outside Vantiq, same `contextId`, "List my open tickets." | HTTP 200, a Task with `state: "completed"`. It listed only that conversation's ticket, also as a typed data artifact. |
| 6 | `a2aSendMessage` to `Planner`: "Open a low-priority ticket titled 'Printer jam on floor 3'." | `completed`. The logged plan had one `TicketAgent` step, and the ticket was created with low priority. |
| 7 | `Planner.routeRequest("Open a high-priority ticket titled 'Laptop will not boot', then list the open tickets.")`, executed directly | One plan, `#E1` creates and `#E2` ("After #E1, ...") lists, with edge `#E1 -> #E2`. The answer listed the new ticket. |
| 8 | A one-node `system.llm` plan run by `executePlan` inside the Planner agent, with no user request | `{evidence: {"#E1": "OK"}}`, and no `response` because there was no user request. Run from a plain service, it failed with `io.vantiq.service.not.agent`; called directly from a client, with `io.vantiq.service.required`. |

Spend: about 19 gpt-4.1-mini calls, roughly $0.03.

Not exercised: the Service Builder test-message button and the Show > GenAI Agents pane (IDE UI), `requestUserInput` through the planner, and a least-privilege token for external calls.

To verify your own copy:

1. Show > GenAI Agents lists your agent with its tag.
2. The four test messages in step 8 return the expected states.
3. A compound request executed directly against your routing skill logs one plan with an edge.

## Migrating from the Agent Starter Kit

| Kit resource | Native way | What a caller changes |
|---|---|---|
| Agent `com.vantiq.accel.agents.TemplateAgent` (`createWorkItem`, `listWorkItems`, `completeWorkItem`) | Your own agent built like steps 2 and 3. Copy the kit's work-item skills if you need them; they use the same calls. | Send A2A messages to your agent's name instead. |
| Type `com.vantiq.accel.agents.WorkItem` | Your own type (step 1) | Copy any rows you need with `SELECT` and `INSERT` before retiring the kit. |
| Agent `com.vantiq.accel.agents.Orchestrator`, skill `handleRequest(request)`, over A2A | Your planner agent, skill `routeRequest(request)` (step 5) | Change the agent name in A2A calls. The team tag changes from `accel-agent` to your own tag on your agents. |
| `Orchestrator.handleRequest(request)` called directly (the B10 workaround) | `Planner.routeRequest(request)` called directly | Change the procedure name. The signature (`request` String in, answer String out) is the same. |
| `Orchestrator.planRequest({task, availableAgents}, {})` | `Planner.planRequest({task, availableAgents}, {})` | Change the procedure name only. |
| Planner prompt `com/vantiq/accel/agents/StarterKit/planner-prompt.md` | Your prompt document (step 4), the same rules with your domain's example | None |
| `StarterKit.listAgents(tag)` | `SELECT name FROM system.services WHERE {isAgent: true, "ars_properties.tags": tag}`, plus `io.vantiq.ai.A2A.getAgentCard(name)`, or Show > GenAI Agents | Inline the query, as `routeRequest` does. |
| `StarterKit.healthCheck()` | `com.vantiq.accel.ai.Models.healthCheck()` for the LLM key, Show > GenAI Agents for discovery, and a Service Builder test message for dispatch | There's no single call; script these if you need a health probe. |
| Assembly property `agentTag` | The tag in `routeRequest`'s query. Read it with `ResourceConfig.getOrDefault` if you package your agents as an assembly. | None |
| Dispatch on AI Foundation (`agentExtensionConfig`) | The same block on your agents (steps 3 and 5d) | None |
| The kit README's advice to expose skills through the MCP Server Kit | One MCP tool mapped to `io.vantiq.ai.A2A/messageSend`, as VIA's `a2aSendMessage` does (step 7) | MCP clients call one tool with the agent name and a message, instead of one tool per skill. |

The kit stays installed until the retirement decision. To remove it later, run `Subscriber.uninstallAssembly("com.vantiq.accel.agents.StarterKit")` in each consumer namespace after callers have moved. **Uninstalling also removes every dependency nothing else uses, and those assets lose their type rows and configuration** (FINDINGS A17). Check what else would go, and record its configuration and row counts first.

## Limits on 1.45

- Compound requests over A2A can race (B10). Use a direct call when order matters.
- `agentExtensionConfig` can't be set at install (A-F3). An assembly of agents fixes its dispatch LLM when it's published.
- Plans run only inside agent services. A direct call has no Task, so the planner's `system.user` questions need the legacy `a2a_requestUserInput` bridge; the routing skill above doesn't define it.
- ReWOO plans once and doesn't re-plan. The 1.44 release notes mention dynamic algorithms such as LLMCompiler; this recipe doesn't use them.
- A2A Tasks live in memory and are lost when an agent restarts. Persist anything you need, as the type in step 1 does.
- Each orchestrated A2A request costs about 5 or 6 LLM calls: dispatch, plan, one dispatch and answer per agent step, and the final answer.

## Sources

- **VIA agent docs** (read through the `vantiq` MCP endpoint):
  - `vantiq://via/agents/manifest.txt`
  - `.../context/agent-definition.md` (discovery by tag, agent cards)
  - `.../context/agent-skills.md` (the description contract)
  - `.../context/examples/MinimalAgent.json` and `MinimalAgent_summarizeText.vail`
  - `.../context/agent-state.md` (Tasks, Discussions, the discussion id as a foreign key)
  - `.../context/agent-user-input.md`
  - `.../context/agent-planning.md`
  - `.../context/agent-extension-config.md`
  - `.../context/agent-invocation.md`
  - `.../instructions/test.md`
  - `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/agent.md` and `.../a2a.md`
  - `vantiq://via/genaiflows/context/components/resources/prompt-from-template.md`, `.../llm.md` and `.../primitives/transform.md`
  - The TripPlanner walkthrough listed in the manifest returns "Resource not found" (B9).
- **The TripPlanner sample:** [github.com/Vantiq/Contributions/tree/master/TripPlanner](https://github.com/Vantiq/Contributions/tree/master/TripPlanner). Files used:
  - `procedures/com/vantiq/trip/TripPlannerDiscussion_userRequestSkill.vail`
  - `TripPlannerDiscussion_selectAgents.vail`
  - `genaiflows/com/vantiq/trip/TripPlannerDiscussion_planTripRequest.json`
  - `documents/rewooPlanPrompt.txt`
  - `services/com/vantiq/trip/agents/FlightAgent.json`
- **[Vantiq release notes](https://test.vantiq.com/docs/system/releasenotes/index.html):**
  - 1.45 UI, IDE: "send a test message to the Agent" in the Service Builder Interface tab.
  - Show > GenAI Agents.
  - 1.44: Tasks, Discussions, A2A.
  - 1.43: the agent framework.
- **Live checks:**
  - The [Verify](#verify) section of this recipe.
  - The Agent Starter Kit's `NOTES.md` (A-F1 to A-F18).
  - `docs/FINDINGS-1.45.md` (B9, B10, G14, G15, G16).
