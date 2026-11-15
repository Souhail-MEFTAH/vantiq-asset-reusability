# Agent audit trail on native records

Keep one record of what an agent did, who approved it and why. Tag native `audits` records with the A2A conversation id (`contextId`), and join them with the agent's stored discussion in one query. Everything here is native Vantiq 1.45. The only code is a small audit service and a few lines in your skills.

## Replaces

The **Agent audit trail** asset idea. The out-of-the-box audit of 2026-10-24 rated it "assembled from OOTB parts". Each record it wanted already exists natively:

| Record | Native feature |
|---|---|
| What the user and the agent said | **Discussions**: every message and artifact of a conversation, stored by the agent. The discussion id is the A2A `contextId`. |
| What the agent's LLM steps saw and produced | **GenAI Flow task auditing** (1.40): a per-task `enableAuditing` switch writes an `audits` record with the task's input and output. |
| Screening, authorizer and approval decisions | **User-defined audits**: `INSERT audits(...)` from any procedure. Records can't be updated, and only namespace admins can delete them. |
| Who approved | `io.vantiq.ai.Agent.requestUserInput` for the requester, or the Notification Hub's `askApprover` for a designated approver. |

What this recipe adds is two conventions and one query:
- a tagging rule (every record carries the `contextId` and `taskId`);
- workarounds for the two places where the ids don't arrive by themselves: tool authorizers and GenAI task audits;
- `AuditTrail.forRequest(contextId)`, which returns the whole conversation in one object.

## What you need

- Vantiq 1.45. Checked on test.vantiq.com 1.45.0-SNAPSHOT (build of 22 Oct 2026). Discussions and A2A Tasks are from 1.44, task auditing from 1.40.
- A native agent: one you built with the [planner agent starter](planner-agent-starter.md), Vantiq's TripPlanner sample, or VIA's MinimalAgent example. The examples point dispatch at `com.vantiq.accel.ai.Generative` (gpt-4.1-mini) through `agentExtensionConfig`.
- The developer profile, to create services, procedures and GenAI procedures.
- Access to `audits`:
  - any caller can insert;
  - reading needs a profile that can read audits (the Administer menu shows them);
  - deleting needs the namespace admin profile.
- Optional:
  - PII Redaction and Safety Screen (`com.vantiq.accel.guardrails.Guardrails` 0.2.1) for the screening step. From 0.2.1 it writes its own screening records when you pass the ids.
  - The MCP tool policy (`com.vantiq.accel.mcpclient.ClientKit` 0.2.1) for MCP tools. From 0.2.1 its authorizers write their own records when you pass the ids in the ask input.
  - The Notification Hub (`com.vantiq.accel.notify.Hub` 0.2.0 or later) for approvals by someone other than the requester.

All names below use the package `com.example.agents` and an agent `com.example.agents.RefundAgent`. Replace them with your own. The code is the code that ran in [Verify](#verify), renamed from the scratch package.

## Steps

### 1. Send messages with discussions on

Agents create discussions by default, but only when the client asks for one: the message must carry the extension `https://vantiq.com/agents/discussion`. With no `contextId`, the agent starts a new discussion, and its id comes back as the task's `contextId`. Send the same `contextId` to continue it. The Discussion Widget does both for you. From VAIL:

```vail
// Sends a text message to an agent over A2A with the discussion extension, so the agent keeps a
// persistent discussion, and returns {state, reply, taskId, contextId}. Pass contextId to continue the
// discussion and taskId to answer an input-required question.
package com.example.agents

STATELESS PROCEDURE Client.send(
    agentName String REQUIRED DESCRIPTION "Fully qualified name of the agent service.",
    text String REQUIRED DESCRIPTION "The message to send.",
    contextId String DESCRIPTION "The discussion id (contextId) from an earlier reply.",
    taskId String DESCRIPTION "The taskId of an input-required task, to answer its question."
): Object

var message = io.vantiq.a2a.Message.build(parts: [io.vantiq.a2a.Part.buildText(text)], contextId: contextId, taskId: taskId, extensions: ["https://vantiq.com/agents/discussion"])
var task = io.vantiq.ai.A2A.messageSend(agentName, message)
var reply = null
if (task.status.message != null) {
    reply = ""
    for (part in task.status.message.parts) {
        if (part.kind == "text") {
            reply = reply + part.text
        }
    }
}
// status.state is an enum in VAIL: use getStateValue(), never status.state == "completed".
return {state: task.getStateValue(), reply: reply, taskId: task.id, contextId: task.contextId}
```

### 2. The audit service

One procedure writes every decision record. An audit record needs `entity` (a resource reference) and `message`; `op` is optional. Put your own fields in `ars_properties`, which is stored as given and can be queried by path (`"ars_properties.contextId"`).

```vail
// Writes one native audit record for an agent decision (screen, authorizer, approval or outcome), tagged
// with the A2A taskId and contextId so a whole request can be queried later. Pass the ids when you have
// them; otherwise it reads them from the current A2A task.
package com.example.agents

STATELESS PROCEDURE AuditTrail.record(
    kind String REQUIRED DESCRIPTION "What was decided: screen, authorizer, approval or outcome.",
    decision String REQUIRED DESCRIPTION "The decision, for example allowed, blocked, approve, reject or completed.",
    detail Object DESCRIPTION "Facts behind the decision, for example the screening categories or the tool arguments.",
    contextId String DESCRIPTION "The A2A contextId (the discussion id). Read from the current task when omitted.",
    taskId String DESCRIPTION "The A2A taskId. Read from the current task when omitted.",
    agent String DESCRIPTION "The agent service the decision belongs to."
): Object

var ctx = contextId
var tid = taskId
var source = "parameters"
if (ctx == null || tid == null) {
    try {
        var task = io.vantiq.ai.Agent.getCurrentTask()
        if (ctx == null) {
            ctx = task.contextId
        }
        if (tid == null) {
            tid = task.id
        }
        source = "getCurrentTask"
    } catch (noTask) {
        source = "none"
    }
}
var service = agent
if (service == null) {
    service = "com.example.agents.RefundAgent"
}
var audit = {
    entity: {resource: "services", resourceId: service},
    op: "agent." + kind,
    message: "Agent " + kind + ": " + decision + " (task " + tid + ", context " + ctx + ")",
    ars_properties: {kind: kind, decision: decision, contextId: ctx, taskId: tid, user: Context.username(), detail: detail, idSource: source}
}
INSERT audits(audit)
return {kind: kind, decision: decision, contextId: ctx, taskId: tid, idSource: source}
```

Record what was decided and the facts behind it, not raw user text. The screening record that PII Redaction and Safety Screen writes holds the categories and personal-data counts, never the message itself.

### 3. Tag each decision in the skill

Read the ids once at the top of the skill and pass them to every record, and to every shared service that writes its own. Only the agent's own service can read the task: a service the skill calls, such as the screen, can't (FINDINGS G17). The skill below screens the customer's reason, checks the order through an LLM tool call (step 4), asks the requester to approve, and writes a summary through an audited GenAI procedure (step 5).

```vail
// Handles a customer's refund request for one order: screens the reason, checks the order, asks the
// requester to approve, and reports the outcome. Dispatch to this skill when the user asks for a refund,
// money back or to return an order. Input: the order id, the amount and the customer's reason. Returns:
// a String with the outcome.
package com.example.agents

STATELESS PROCEDURE RefundAgent.requestRefund(
    orderId String REQUIRED DESCRIPTION "The order id, for example A-1042.",
    amount Real REQUIRED DESCRIPTION "The amount to refund, in the order's currency.",
    reason String REQUIRED DESCRIPTION "The customer's reason, word for word."
): String

var taskId = null
var contextId = null
try {
    var task = io.vantiq.ai.Agent.getCurrentTask()
    taskId = task.id
    contextId = task.contextId
} catch (noTask) {
    log.debug("requestRefund called outside an A2A task")
}
var agent = "com.example.agents.RefundAgent"

// 1. Safety screen. PII Redaction and Safety Screen 0.2.1 writes the audit record itself, tagged with
//    the ids passed here; it can't read them from the task on its own.
var screen = com.vantiq.accel.guardrails.Guardrails.screenInput(text: reason, contextId: contextId, taskId: taskId)

var outcome = "Refund refused: the request didn't pass screening."
if (screen.allowed) {
    // 2. Policy check through an LLM tool call; the authorizer records its own decision. The authorizer
    //    can't see the A2A task, so the prompt hands it the conversation id as the tool's requestId.
    var checkText = ""
    try {
        var check = io.vantiq.ai.LLM.submitPrompt(llmName: "com.vantiq.accel.ai.Generative",
            prompt: "Call lookupOrder with orderId " + orderId + " and requestId " + contextId + ". Then answer with exactly one word: eligible if the order is refundable, otherwise ineligible.",
            tools: ["procedures/com.example.agents.Orders.lookupOrder"],
            functionAuthorizer: "procedures/com.example.agents.AuditTrail.authorizeTool",
            runtimeConfig: {max_tokens: 10})
        checkText = "" + check
    } catch (denied) {
        // A denied tool call raises io.vantiq.llm.function.exec.denied; the authorizer already recorded it.
        checkText = "ineligible"
    }
    if (checkText.toLowerCase().indexOf("ineligible") >= 0) {
        outcome = "Refund refused: order " + orderId + " isn't refundable."
    } else {
        // 3. Approval from the requester, recorded with who answered.
        var reply = io.vantiq.ai.Agent.requestUserInput("Approve a refund of " + amount + " for order " + orderId + "? Reply approve or reject.")
        var replyText = reply.toString()
        var approved = replyText.toLowerCase().indexOf("approve") >= 0
        var approvalDecision = "reject"
        if (approved) {
            approvalDecision = "approve"
        }
        var r2 = com.example.agents.AuditTrail.record("approval", approvalDecision, {reply: replyText, approver: Context.username()}, contextId, taskId, agent)
        if (approved) {
            outcome = "Refund of " + amount + " for order " + orderId + " approved."
        } else {
            outcome = "Refund for order " + orderId + " rejected by the approver."
        }
    }
}

// 4. Customer-facing summary from an audited GenAI task, then the outcome record. The flow input
//    carries the ids, so the audited prompt task records them.
var summary = RefundAgent.summarizeOutcome({contextId: contextId, taskId: taskId, outcome: outcome}, {})
var r3 = com.example.agents.AuditTrail.record("outcome", "completed", {outcome: outcome}, contextId, taskId, agent)
return "" + summary
```

- The screen's record has `op: "guardrails.screen"` and the same `ars_properties` fields as `AuditTrail.record` (`kind: "screen"`, `decision: "allowed"` or `"blocked"`, `contextId`, `taskId`, `user`), plus `asset` and `assetVersion`. Its `detail` holds the direction, categories, `blockedBy`, personal-data counts and engine. The asset's `auditRecords` setting decides when it writes: `tagged` (the default) only when a `contextId` is passed, `all` always, `off` never.
- On Guardrails 0.2.0, write the screening record yourself: `AuditTrail.record("screen", <"allowed" or "blocked">, {categories: screen.categories, blockedBy: screen.blockedBy, pii: screen.pii}, contextId, taskId, agent)`. That is the version that ran in Verify runs 1 and 2. The 0.2.1 call above was checked by the asset's own release test, from inside an A2A task (Verify row 10).
- `requestUserInput` returns `input-required` to the caller; the skill resumes when the caller answers with the same `taskId` (step 1's `Client.send`).
- `reply.toString()` must be its own statement: VAIL won't chain a method onto a procedure call.

### 4. Record authorizer decisions

A tool authorizer runs before every tool call that `submitPrompt` (`functionAuthorizer`) or a GenAI Tool task (`authorizer`) makes. **It runs outside the A2A task**: `getCurrentTask()` throws inside it, so it can't find the ids by itself. Give the tool a `requestId` parameter, put the `contextId` in the prompt, and read it from the arguments:

```vail
// Looks up an order by its id and returns its status, total and whether it is still refundable. Use it
// before deciding whether an order can be refunded.
package com.example.agents

STATELESS PROCEDURE Orders.lookupOrder(
    orderId String REQUIRED DESCRIPTION "The order id, for example A-1042.",
    requestId String DESCRIPTION "The request id given in your instructions. Pass it unchanged; it links this call to the audit trail."
): Object

// Replace with your real lookup.
var refundable = orderId.startsWith("A-")
return {orderId: orderId, status: "delivered", total: 80.0, currency: "EUR", refundable: refundable}
```

```vail
// Tool authorizer for the agent's LLM calls: allows lookupOrder only for order ids that start with A-,
// denies every other tool, and writes an audit record for each decision. An authorizer runs outside the
// A2A task, so getCurrentTask() fails here: the conversation id arrives as the tool's requestId argument.
package com.example.agents

STATELESS PROCEDURE AuditTrail.authorizeTool(name String, arguments Object): Boolean

var allowed = false
var contextId = null
var orderId = ""
if (arguments != null) {
    if (arguments.requestId != null) {
        contextId = "" + arguments.requestId
    }
    if (arguments.orderId != null) {
        orderId = "" + arguments.orderId
    }
}
if (name.endsWith("lookupOrder")) {
    allowed = orderId.startsWith("A-")
}
var decision = "deny"
if (allowed) {
    decision = "allow"
}
var rec = AuditTrail.record("authorizer", decision, {tool: name, arguments: arguments}, contextId, null, null)
return allowed
```

- The authorizer receives the tool's full name (`com.example.agents.Orders.lookupOrder`), so match on the end of it.
- Only the `contextId` reaches the authorizer this way, so its records join by conversation, not by task.
- The authorizer gets nothing but `(name, arguments)`, and `toolParameterOverride` is applied after it, so an override can't carry the id either (FINDINGS C19, C20).

**MCP tools through the MCP tool policy.** An MCP server fixes its tools' arguments, so the `requestId` trick doesn't work there. Instead, call the policy's generated procedure with the ids in its input, and its authorizer writes the records (MCP tool policy 0.2.1):

```vail
var answer = com.vantiq.accel.mcpclient.McpServers.cmms_ask(
    input: {question: "Which work orders are open for pump P-7?", contextId: contextId, taskId: taskId})
```

- Each allowed or denied call writes one record with `op: "mcpclient.authorizer"`, `kind: "authorizer"`, `decision: "allow"` or `"deny"`, the ids, and in `detail` the server, the tool and the argument **names** (never the values).
- The ids reach the authorizer through a short-lived run record the generated flow opens and closes. When asks of the same kind with different `contextId`s overlap, the record gets no ids and says `idSource: "ambiguous"`, with `detail.candidateContextIds` listing them. It never guesses.
- The same `auditRecords` setting applies: `tagged` (the default), `all` or `off`.

### 5. Audit your own GenAI tasks with the ids in the input

A task-audit record holds only `{task, input, output}`, with no A2A ids. For flows you own, pass an Object that contains the ids, and turn auditing on for the first task that receives it. That task's record then holds `input.contextId`.

GenAI procedure `summarizeOutcome` on the agent service (save the service before the flow):

```json
{
  "name": "summarizeOutcome",
  "serviceName": "com.example.agents.RefundAgent",
  "description": "Writes the customer-facing sentence for a refund outcome. Input: Object {contextId, taskId, outcome}. Output: String. Its prompt and LLM tasks have auditing on, so the prompt task's audit record carries the ids.",
  "isComponent": false,
  "isPrivate": false,
  "returnType": null,
  "disableTracing": true,
  "assembly": {
    "Input": {"component": "io.vantiq.ai.components.InitialInput", "configuration": {}, "children": ["Prompt"]},
    "Prompt": {
      "component": "io.vantiq.ai.components.PromptFromTemplate",
      "configuration": {"promptTemplate": {"type": "String", "value": "Rewrite this refund outcome for the customer in one short sentence. Keep the amount and currency exactly as written: {outcome}"}},
      "enableAuditing": true,
      "children": ["Summarize"]
    },
    "Summarize": {
      "component": "io.vantiq.ai.components.LLM",
      "configuration": {"llm": "com.vantiq.accel.ai.Generative", "outputType": "String"},
      "enableAuditing": true,
      "children": []
    }
  }
}
```

The `Prompt` task's record has `input: {contextId, taskId, outcome}`. The `Summarize` task's record has the rendered prompt and the LLM's answer, but no ids. Turn auditing on only where the record is worth keeping: the GenAI Builder documentation warns against auditing every task.

### 6. Audit the agent's dispatch tasks (optional, mind the cost)

Every agent has two generated GenAI procedures that decide what to do with a message:

| Flow | Task | What its audit record holds |
|---|---|---|
| `<agent>:a2a_dispatchPlan` | `Planner` | The full planner prompt (about 9 KB, including the user's message) and the plan it produced |
| `<agent>:a2a_dispatchSkill` | `Conversation.0.SelectSkill` (a Tool task inside the `Conversation` sub-flow) | The request and the skill call it chose, with its arguments |

There is no solver task in these flows. The final answer is written outside them, and isn't audited.

To audit them, read each flow (`select` on `system.genaiflows`), set `"enableAuditing": true` on `Planner` and on `SelectSkill` inside `Conversation.subassemblies[0]`, and save the flow back with its whole `assembly`. In the IDE, open the agent's generated flow in the GenAI Builder and tick the task's auditing box.

- The setting survived two later saves of the agent service and its skill. The generated flows weren't regenerated, so they stayed at the same version.
- Install regenerates the generated flows (finding A-F4), so re-check the setting after installing an assembly of agents. That wasn't tested.
- **These records keep the raw user message, permanently.** Dispatch runs before any skill code, so screening or redaction inside the skill comes too late. Screen and redact before the message reaches the agent, or leave the dispatch tasks unaudited where messages may hold personal data.

### 7. Record approvals from a designated approver

`requestUserInput` (step 3) always asks the person who sent the request. When someone else must approve, call the Notification Hub (0.2.0) from the skill. Pass the ids in `context`, which comes back in every result and in the `ApprovalDecided` event.

```vail
// In the skill, instead of requestUserInput:
var approval = com.vantiq.accel.notify.Hub.askApprover(channel: "teams", approver: "<approver's Bot Framework id>",
    question: "Approve a refund of " + amount + " for order " + orderId + "?", target: "msteams:Approvals",
    context: {contextId: contextId, taskId: taskId, orderId: orderId})
var r2 = com.example.agents.AuditTrail.record("approval", "" + approval.decision,
    {approvalId: approval.approvalId, status: approval.status, approver: approval.approver, decidedBy: approval.decidedBy, channel: approval.channel, comment: approval.comment},
    contextId, taskId, agent)
```

- `askApprover` waits for the decision, at most the Hub's `approvalMaxWaitSeconds` (900 by default). For longer approvals, call `requestApproval` and record the decision from a rule on `/services/com.vantiq.accel.notify.Hub/ApprovalDecided`, reading `contextId` from the event's `context`.
- Mobile approvals through the native Notify pattern keep `username` and the device in the collaboration results. Write the same `approval` record from the VEH that handles the response.

### 8. Query one conversation

`AuditTrail.forRequest(contextId)` returns the discussion's messages, every decision record, the audited tasks of your own flows, and the agent's dispatch-task audits.

```vail
// Returns one audit view of an agent conversation: the stored discussion (every message), the decision
// records written with this contextId (screen, authorizer, approval, outcome), the audited GenAI tasks
// whose input carried the contextId, and the agent's dispatch-task audits inside the conversation's time
// window. Dispatch audits carry no A2A ids, so that last part is matched by agent, user and time.
package com.example.agents

STATELESS PROCEDURE AuditTrail.forRequest(
    contextId String REQUIRED DESCRIPTION "The A2A contextId, which is the discussion id."
): Object

// 1. The discussion: owner, creator and status come from system.discussions; the messages only come back
//    from the owning agent's generated discussionsGetById (replace RefundAgent with your agent).
var discussion = SELECT ONE FROM system.discussions WHERE id == contextId
var agent = null
var startedAt = null
var startedBy = null
var status = null
var messages = []
if (discussion != null) {
    // owner is a resource reference: {resource: "services", resourceId: "<agent>"}.
    agent = discussion.owner.resourceId
    startedAt = discussion.ars_createdAt
    startedBy = discussion.ars_createdBy
    status = discussion.status
    var full = com.example.agents.RefundAgent.discussionsGetById(contextId, false, {includeMessages: true, includeArtifacts: false})
    if (full != null && full.messages != null) {
        for (m in full.messages) {
            var text = ""
            for (p in m.parts) {
                if (p.kind == "text") {
                    text = text + p.text
                }
            }
            var state = null
            if (m.metadata != null) {
                state = m.metadata.taskState
            }
            messages.push({role: m.role, taskId: m.taskId, state: state, text: text})
        }
    }
}

// 2. Decision records tagged with the contextId.
var decisions = []
var lastAt = startedAt
for (a in SELECT FROM audits WHERE {"ars_properties.contextId": contextId} ORDER BY ars_createdAt ASC) {
    decisions.push({at: a.ars_createdAt, kind: a.ars_properties.kind, decision: a.ars_properties.decision, taskId: a.ars_properties.taskId, user: a.ars_properties.user, detail: a.ars_properties.detail})
    lastAt = a.ars_createdAt
}

// 3. Audited tasks of your own flows whose input object carried the contextId.
var flowTasks = []
for (a in SELECT FROM audits WHERE {"ars_properties.input.contextId": contextId} ORDER BY ars_createdAt ASC) {
    flowTasks.push({at: a.ars_createdAt, flow: a.entity, task: a.ars_properties.task, input: a.ars_properties.input})
}

// 4. Dispatch-task audits (planner and skill selection): same agent and user, inside the time window.
var dispatchTasks = []
if (agent != null) {
    var flows = ["/system.genaiflows/" + agent + ":a2a_dispatchPlan", "/system.genaiflows/" + agent + ":a2a_dispatchSkill"]
    var qual = {entity: {"$in": flows}, ars_createdBy: startedBy, ars_createdAt: {"$gte": startedAt, "$lte": lastAt}}
    for (a in SELECT FROM audits WHERE qual ORDER BY ars_createdAt ASC) {
        dispatchTasks.push({at: a.ars_createdAt, flow: a.entity, task: a.ars_properties.task, output: a.ars_properties.output})
    }
}

var result = {contextId: contextId, agent: agent, startedBy: startedBy, startedAt: startedAt, status: status, messages: messages, decisions: decisions, flowTasks: flowTasks, dispatchTasks: dispatchTasks}
return result
```

Abridged result for a conversation with two refund requests (the second one denied by the authorizer):

```text
messages:
  user                                       "Please refund 45 EUR for order A-2001. Reason: wrong size delivered."
  agent  task 0db448e3  input-required       "Approve a refund of 45.0 for order A-2001? Reply approve or reject."
  user   task 0db448e3                       "approve"
  agent  task 0db448e3  completed            "A refund of 45 EUR for order A-2001 has been approved ..."
  user                                       "Also refund 20 EUR for order B-77. Reason: it arrived late."
  agent  task 1d975cca  completed            "A refund for order B-77 ... cannot be processed ..."
decisions:
  19:34:14  screen      allowed    task 0db448e3
  19:34:15  authorizer  allow      (no task)    lookupOrder {orderId: A-2001, requestId: 0db448e4...}
  19:34:20  approval    approve    task 0db448e3
  19:34:21  outcome     completed  task 0db448e3
  19:34:41  screen      allowed    task 1d975cca
  19:34:41  authorizer  deny       (no task)    lookupOrder {orderId: B-77, requestId: 0db448e4...}
  19:34:42  outcome     completed  task 1d975cca
flowTasks:     summarizeOutcome Prompt x2, each with {contextId, taskId, outcome}
dispatchTasks: a2a_dispatchPlan Planner, a2a_dispatchSkill SelectSkill, once per new request
```

### 9. Read audits elsewhere

- IDE: the Administer menu lists audit records. This recipe didn't open it.
- Any caller with read access can `SELECT FROM audits WHERE {"ars_properties.contextId": "<id>"}`, or run `forRequest` through REST or an MCP tool.

## Gotchas you found

| # | Gotcha | What to do |
|---|---|---|
| 1 | **GenAI task-audit records carry no A2A `taskId` or `contextId`**, even when the flow runs inside an agent skill or is the agent's own dispatch flow. A record is `entity: /system.genaiflows/<service>:<flow>`, `op: execute`, `message: "Executed the task <task> of GenAI Flow ..."` and `ars_properties: {task, input, output}`. The end user is the record's `ars_createdBy`: the identity that sent the A2A message, not the GenAI connector. | For your own flows, put the ids in the input object (step 5). Match dispatch audits by agent, user and time window (step 8). |
| 2 | **A tool authorizer runs outside the A2A task.** `getCurrentTask()` throws inside it, so a record written there had null ids. The same goes for any other service the skill calls: only the agent's own service can read the task (G17). | Give your own tools a `requestId` parameter and put the `contextId` in the prompt (step 4). Pass the ids to shared services, such as the screen and the MCP tool policy, as parameters. |
| 3 | **Task audits store the raw input and output for good.** The `Planner` record held the user's unredacted email address and the whole 9 KB planner prompt. Audits can't be updated, and only namespace admins can delete them. | Screen and redact before the message reaches the agent, or don't audit dispatch tasks. In your own records, store decisions and counts, not raw text. |
| 4 | `system.discussions` can be queried directly (owner, status, creator), but its rows don't include the messages. Only the owning agent's generated `discussionsGetById` returns them. | Call `<agent>.discussionsGetById(contextId, false, {includeMessages: true})` (step 8). |
| 5 | A discussion's `owner` is a resource reference. `"" + owner` gives `[resource:services, resourceId:...]`, and `.replace(...)` on it fails with `MissingMethodException`. | Use `owner.resourceId`. |
| 6 | In the discussion, a user's first message of a task has no `taskId`; the agent's messages and the user's answers to `input-required` do. Answering `input-required` resumes the skill without a new dispatch, so it adds no dispatch audits. | Group messages by the `taskId` of the agent message that follows them. |
| 7 | Saving procedures, services and flows writes resource-change audits (`op` insert, update or delete, `ars_properties: {}`). Setting up and removing this recipe's scratch resources wrote 95 of them. | Filter on `ars_properties.contextId`, never on `op` or time alone. |
| 8 | `audits.entity` is a resource-reference field: a `$regex` on it fails with `io.vantiq.modelmgr.domain.resourceref.illegal`. | Match exact references with `$in`, as step 8 does. |
| 9 | The A2A reply the user sees comes from the dispatcher's formatting step, not from your skill's return value. Without "keep the currency", the summary flow also turned 80 EUR into "$80.00". | Audit the outcome in the skill (step 3), and spell out in prompts what must not change. |
| 10 | The Notification Hub returns `status: "undeliverable"` at once when the approval's channel isn't active. It still keeps your `context` and `requestId`, and records `requestedBy`. | Run `Hub.healthCheck()` and check `approvalChannels` before relying on Hub approvals. |
| G14 | `task.status.state` is an enum in VAIL and never equals `"completed"`. | Use `task.getStateValue()` (step 1). |
| G16 | The MCP `delete` tool with a `qual` on `serviceName` and `name` fails for GenAI procedures. | Delete flows by their `<service>:<name>` id. Deleting an agent service also deletes its skills, its `a2a_*` flows and its `PartitionedState` type. Delete the agent's discussions first, with `discussionsDelete`. |

## Verify

Run on 2026-10-25 (UTC) in `AssetReusability_Test2`, under the scratch package `com.vantiq.accel.recipe.audittrail`, with the real OpenAI key behind `com.vantiq.accel.ai.Generative` and PII Redaction and Safety Screen 0.2.0 installed.

| # | What ran | Result |
|---|---|---|
| 1 | All resources saved: tool, audit service, agent shell, `summarizeOutcome`, skill, full agent | No `vailErrors`. |
| 2 | Auditing turned on for `Planner` and `SelectSkill` in the generated `a2a_dispatchPlan` and `a2a_dispatchSkill` flows | Saved as version 2 of each flow. Still on after two later saves of the agent service and its skill (no regeneration). |
| 3 | Run 1, first version of the code: "Please refund 80 EUR for order A-1042. Reason: the parcel arrived damaged; contact me at jane.doe@example.com.", then "approve" with the same `taskId` and `contextId` | `input-required`, then `completed`. Records: screen `allowed` (categories `pii`, 1 email), authorizer `allow`, approval `approve`, outcome. The authorizer record had `contextId: null` and `taskId: null` (gotcha 2). Task audits for `Planner`, `SelectSkill` and `Summarize` held no A2A ids (gotcha 1); the `Planner` input held the raw email address (gotcha 3). |
| 4 | `RefundAgent.discussionsGetById` on run 1's `contextId` | All four messages and the final artifact, with `taskId`s and `taskState`, and the creator. |
| 5 | `SELECT FROM system.discussions WHERE id == <contextId>` | Owner, status and creator, without messages (gotcha 4). |
| 6 | Run 2, final code: a new discussion, "Please refund 45 EUR for order A-2001. Reason: wrong size delivered.", "approve", then "Also refund 20 EUR for order B-77. Reason: it arrived late." in the same discussion | Two tasks under one `contextId`. The authorizer recorded `allow` for A-2001 and `deny` for B-77, both with the `contextId` from `requestId`. The B-77 skill caught `function.exec.denied` and refused. |
| 7 | `AuditTrail.forRequest(<run 2 contextId>)` | Six messages, seven decision records, two `summarizeOutcome` `Prompt` records found by `input.contextId`, and four dispatch-task records found by agent, user and time (the abridged result in step 8). |
| 8 | `Hub.requestApproval(channel: "email", ..., context: {contextId, taskId}, requestId: ...)` | `status: "undeliverable"`, `deliveryStatus: "skipped"`, with `context`, `requestId` and `requestedBy` kept (gotcha 10). Test2's Hub has no active approval channel and isn't in test mode, so no decision could be made. |
| 9 | A throwaway audit record written, then deleted with the namespace admin profile | Deleted (count 1). The documentation says callers without admin rights can't delete audits; that wasn't tested. |
| 10 | 2026-10-26, the asset releases' own checks in Test2: PII Redaction and Safety Screen 0.2.1 called from a scratch agent's skill with the ids it read; MCP tool policy 0.2.1 `echo_ask` and `echo_askWrites` with ids, one allowed and one denied call | Screen: one `guardrails.screen` record with the task's `contextId` and `taskId`. Called without ids, the screen couldn't read the task (G17). Policy: one `allow` and one `deny` record with both ids, found by `{"ars_properties.contextId": ...}`. Details in each asset's `NOTES.md`, 0.2.1. |

Spend: about 22 gpt-4.1-mini calls, roughly $0.01.

Afterwards I deleted both discussions (`discussionsDelete`), the `summarizeOutcome` flow by id, the agent service (with its skill, generated flows and `PartitionedState` type), and the other three scratch services and their procedures. A final query found no services, procedures, flows, types, discussions or collaborations left.

What stays in Test2:
- **117 `audits` records** from this work: 11 decision records, 11 GenAI task-audit records, and 95 resource-change records the platform wrote for the scratch resources. A namespace admin can delete them by `auditId` or by `ars_properties.contextId`.
- **In the Notification Hub's data**, from check 8: one `Approval` record (status `undeliverable`, `requestId: "audittrail-recipe-probe"`) and one skipped delivery. Hub approval records expire after 90 days. Both rows were lost on 2026-11-02, when an uninstall in Test2 cascaded to the Hub (FINDINGS A17); the audit records were not affected.

Not exercised:
- the Administer > Audits view;
- a Hub approval that was actually decided, and the `ApprovalDecided` rule;
- a requester and an approver with different identities: one token sent every message, so `Context.username()` and `ars_createdBy` were the same user throughout;
- the dispatch-task auditing setting after an install;
- the Discussion Widget;
- a screening `blocked` decision through the agent. The screen's logic is covered by the Guardrails suites.

To verify your own copy:

1. Send a message with step 1's `Client.send`, answer any `input-required`, and keep the `contextId`.
2. `AuditTrail.forRequest(contextId)` returns the messages, one decision record per check, and, if you audit them, the dispatch tasks.
3. Every record in `decisions` has the same `contextId`; every record except the authorizer's has a `taskId`.

## Migrating

There's no asset to migrate from: the audit trail was an idea. To add it to existing work:

| Where | Change |
|---|---|
| Agents built from the [planner agent starter](planner-agent-starter.md) or Vantiq's TripPlanner sample | Add steps 1 to 3 to each skill, step 5 to the planner's own GenAI procedure (pass the ids in its input), and optionally step 6. |
| PII Redaction and Safety Screen | Upgrade to 0.2.1 and pass `contextId` and `taskId` to `screenInput` and `screenOutput` (step 3); it writes the records. On 0.2.0, record each result yourself. |
| MCP tool policy (MCP Client Kit) | Upgrade to 0.2.1 and pass `contextId` and `taskId` in the `<alias>_ask` or `<alias>_askWrites` input (step 4); its authorizers write the records. Your own Tool tasks that use `authorizeTool` get untagged records, and only with `auditRecords: all`. |
| Notification Hub approvals | Pass `{contextId, taskId}` in `context` (step 7). |
| The retired Agent Starter Kit's agents | Same as the first row, after moving to native agents. |

## Limits on 1.45

- Task audits identify neither the A2A request nor the flow run, so two audited tasks of one flow run can't be linked except by time.
- Dispatch-task records are matched by agent, user and time window. Two conversations by the same user with the same agent at the same time can mix.
- The authorizer's `requestId` depends on the LLM copying the id. If it changes the value, that record falls out of the join. `toolParameterOverride` can't force the value: it's applied after the authorizer (C20).
- The MCP tool policy tags its records only while one ask of that kind is open, or several share a `contextId`. Concurrent asks from different conversations give `ambiguous` records.
- Audits are permanent for anyone but namespace admins, and the documentation doesn't state a retention period. A 9 KB record per audited planner call adds up.
- Discussions exist only when the client sends the discussion extension and the agent hasn't disabled them. A2A Tasks themselves live in memory and are gone after the task completes.
- The audit service writes records; it doesn't stop a decision whose record fails to save. Wrap `record` in try/catch if an audit failure must not break the request, or let it fail closed if it must.

## Sources

- **VIA docs** (read through the `vantiq` MCP endpoint):
  - `vantiq://via/agents/context/agent-state.md` (Tasks, Discussions, the Discussion Management API)
  - `vantiq://via/agents/context/agent-invocation.md`
  - `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/a2a.md` and `.../agent.md`
  - `vantiq://via/genaiflows/context/flows/format.md` (the per-task `enableAuditing` field)
  - `vantiq://via/llms/context/tools.md` (tool references in `submitPrompt`, the tool authorizer)
- **Vantiq documentation:**
  - [Resource Reference Guide](https://dev.vantiq.com/docs/system/resourceguide/index.html), Audits and User Defined Audits (record fields, `INSERT audits`, who can delete)
  - [GenAI Builder](https://dev.vantiq.com/docs/system/genaibuilder/index.html), GenAI Flow Task Auditing
- **Workspace:**
  - `research_notes/OOTB audit/agents_protocols.md`, sections 5 (Agent audit trail) and 6 (Approval step)
  - `com.vantiq.accel.notify.Hub/documents/com/vantiq/accel/notify/Hub/README.md`, Approvals
  - [Planner agent starter](planner-agent-starter.md) and `docs/FINDINGS-1.45.md` (G14, G16)
- **Live checks:** the [Verify](#verify) section of this recipe.
