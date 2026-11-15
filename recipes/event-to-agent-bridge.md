# Event-to-agent bridge

Detect an event in Vantiq with a Visual Event Handler or a VAIL rule, hand it to an agent as an A2A message, and log the Task that comes back. The agent can be a Vantiq agent or one outside Vantiq.

## Replaces

The **Event-to-agent bridge** idea. It was never built: the 2026-10-24 out-of-the-box audit found that for A2A it is native parts wired together.

- **Detecting the event** is what Visual Event Handlers (EventStream, Filter, Threshold, Dwell, Missing and other patterns) and VAIL rules do.
- **Sending to a Vantiq agent:** `io.vantiq.ai.A2A.messageSend` with the `io.vantiq.a2a.Message` and `Part` builders.
- **Sending to an agent outside Vantiq:** the HTTP request goes through a REMOTE source. It keeps the credential in a Secret (`/system.secrets/...` or `@secrets(...)`) or uses OAuth.
- **Outside agents calling Vantiq:** every Vantiq agent already serves an A2A HTTP endpoint, advertised in its agent card.

**Not native:**
- An A2A client for agents outside Vantiq. `A2A.messageSend` and plan steps accept only a Vantiq agent name, and a product request is filed. This recipe works around it with a REMOTE source (step 4) and a proxy agent (step 6).
- Pushing to an outside MCP host. MCP has no server-initiated push yet.

## What you need

- Vantiq 1.45. Checked on test.vantiq.com 1.45.0-SNAPSHOT.
- The developer profile in the namespace.
- A generative LLM for the receiving Vantiq agent's dispatch. The examples use `com.vantiq.accel.ai.Generative` from AI Foundation.
- For an agent outside Vantiq:
  - Its A2A endpoint, from its agent card (`supportedInterfaces[].url`, or `url` on older cards).
  - The binding it speaks (HTTP+JSON or JSON-RPC) and its protocol version.
  - A credential: a Secret you create and fill in the IDE, here `com.example.bridge.OutsideAgentToken`, or an OAuth client set up as a second REMOTE source.

All names below use the package `com.example.bridge`. Replace it with your own. Save each resource in the IDE or through the VIA MCP server's `upsert`, **in the order given**.

## Steps

### 1. The hand-off log

Each hand-off writes one row: what was sent, to whom, and the Task's id, `contextId`, state and reply.

Type `com.example.bridge.AgentHandoff`:

```json
{
  "name": "com.example.bridge.AgentHandoff",
  "role": "standard",
  "properties": {
    "handoffId": {"type": "String", "required": true},
    "alertId": {"type": "String"},
    "target": {"type": "String"},
    "transport": {"type": "String"},
    "taskId": {"type": "String"},
    "contextId": {"type": "String"},
    "state": {"type": "String"},
    "reply": {"type": "String"},
    "error": {"type": "String"},
    "sentAt": {"type": "DateTime"}
  },
  "naturalKey": ["handoffId"],
  "indexes": [
    {"keys": ["handoffId"], "options": {"unique": true}},
    {"keys": ["alertId"], "options": {"unique": false}}
  ]
}
```

### 2. The receiving Vantiq agent

Any agent works. This one has a single skill, so the example stays small. See the [planner agent recipe](planner-agent-starter.md) for skill descriptions, Tasks and `requestUserInput`.

```vail
// Opens an incident for an operational alert and assigns it to the on-call team. Dispatch to this skill
// when a message asks to open, raise or log an incident for an alert, alarm or fault. Input: a short
// summary, the severity and the affected asset. Returns: the incident as an Object with incidentId,
// summary, severity, asset, assignedTeam and contextId.
package com.example.bridge

STATELESS PROCEDURE IncidentAgent.openIncident(
    summary String REQUIRED DESCRIPTION "One-sentence summary of the alert in the sender's words.",
    severity String DESCRIPTION "The alert's severity, for example high or critical.",
    asset String DESCRIPTION "The affected asset's id or name, for example pump P-101."
): Object

var contextId = null
try {
    contextId = io.vantiq.ai.Agent.getCurrentTask().contextId
} catch (noTask) {
    log.debug("openIncident called outside an A2A task")
}
var id = uuid()
var incident = {incidentId: "INC-" + id.substring(0, 8), summary: summary, severity: severity, asset: asset, assignedTeam: "on-call", contextId: contextId}
log.info("IncidentAgent: opened {} for {}", [incident.incidentId, asset])
return incident
```

```json
{
  "name": "com.example.bridge.IncidentAgent",
  "description": "Opens incidents for operational alerts and assigns them to the on-call team. Use for requests to open, raise or log an incident for an alert, alarm or fault.",
  "isAgent": true,
  "agentExtensionConfig": {
    "https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}
  },
  "interface": [
    {
      "name": "openIncident",
      "description": "Opens an incident for an operational alert and assigns it to the on-call team. Dispatch to this skill when a message asks to open, raise or log an incident for an alert, alarm or fault. Input: a short summary, the severity and the affected asset. Returns: the incident as an Object with incidentId, summary, severity, asset, assignedTeam and contextId.",
      "isAgentSkill": true,
      "parameters": [
        {"name": "summary", "type": "String", "multi": false, "required": true, "description": "One-sentence summary of the alert in the sender's words."},
        {"name": "severity", "type": "String", "multi": false, "required": false, "description": "The alert's severity, for example high or critical."},
        {"name": "asset", "type": "String", "multi": false, "required": false, "description": "The affected asset's id or name, for example pump P-101."}
      ],
      "returnType": {"type": "Object", "multi": false}
    }
  ]
}
```

### 3. Hand off to a Vantiq agent

`AlertBridge.handToAgent` sends a text part for the agent's dispatcher, plus the alert as a data part, then logs the Task. **Pass `{}` as the data part's metadata.** Without it, the receiving agent's dispatch fails (see the gotchas).

```vail
// Hands an alert to a Vantiq agent over A2A and logs the resulting Task in AgentHandoff.
package com.example.bridge

STATELESS PROCEDURE AlertBridge.handToAgent(
    alert Object REQUIRED DESCRIPTION "The alert: alertId, asset, severity and message.",
    agentName String DESCRIPTION "The agent to hand the alert to. Defaults to com.example.bridge.IncidentAgent."
): Object

var target = agentName
if (target == null || target == "") {
    target = "com.example.bridge.IncidentAgent"
}

// A text part for the agent's dispatcher, and the alert itself as a data part. Pass metadata ({}) to
// buildData: a data part without it makes the receiving agent's dispatch fail.
var text = "Open an incident for this alert. Asset: " + alert.asset + ". Severity: " + alert.severity + ". " + alert.message
var message = io.vantiq.a2a.Message.build(parts: [io.vantiq.a2a.Part.buildText(text), io.vantiq.a2a.Part.buildData(alert, {})])

var record = {handoffId: uuid(), alertId: alert.alertId, target: target, transport: "a2a", sentAt: now()}
try {
    var task = io.vantiq.ai.A2A.messageSend(target, message)
    record.taskId = task.id
    record.contextId = task.contextId
    // In VAIL a Task's status.state is an enum: read it with getStateValue().
    record.state = task.getStateValue()
    if (task.status.message != null) {
        record.reply = task.status.message.parts[0].text
    }
} catch (sendError) {
    record.state = "error"
    record.error = sendError.message
}
INSERT com.example.bridge.AgentHandoff(record)
return record
```

### 4. Hand off to an agent outside Vantiq

A REMOTE source holds the agent's A2A base URL and its credential. Keep the trailing slash on the URI, because the request path `message:send` is resolved relative to it.

Source `com.example.bridge.OutsideAgent`:

```json
{
  "name": "com.example.bridge.OutsideAgent",
  "type": "REMOTE",
  "config": {
    "uri": "https://agents.example.com/a2a/incident-agent/",
    "accessToken": "/system.secrets/com.example.bridge.OutsideAgentToken",
    "accessTokenType": "secret",
    "requestDefaults": {
      "contentType": "application/json",
      "requestTimeout": "60 seconds"
    }
  }
}
```

`AlertBridge.handToRemoteAgent` builds the A2A message as plain JSON, POSTs it with `SELECT ONE FROM SOURCE`, and logs the returned Task. The result is plain JSON, so `status.state` is a String here, unlike a VAIL Task (G14).

```vail
// Hands an alert to an agent outside Vantiq: POSTs an A2A message to the agent's HTTP+JSON endpoint
// through the REMOTE source com.example.bridge.OutsideAgent, and logs the returned Task in AgentHandoff.
package com.example.bridge

STATELESS PROCEDURE AlertBridge.handToRemoteAgent(
    alert Object REQUIRED DESCRIPTION "The alert: alertId, asset, severity and message."
): Object

var text = "Open an incident for this alert. Asset: " + alert.asset + ". Severity: " + alert.severity + ". " + alert.message
// The A2A message as plain JSON, in the shape Vantiq's endpoint accepts: "kind" on every part, role "user",
// and "metadata" on the data part (a Vantiq agent's dispatch fails on a data part without it).
var body = {message: {role: "user", kind: "message", messageId: uuid(), parts: [{kind: "text", text: text}, {kind: "data", data: alert, metadata: {}}]}}

var record = {handoffId: uuid(), alertId: alert.alertId, target: "com.example.bridge.OutsideAgent", transport: "remote", sentAt: now()}
try {
    var response = SELECT ONE FROM SOURCE "com.example.bridge.OutsideAgent" WITH method = "POST", path = "message:send", body = body
    // The result is plain JSON, so status.state is a String here. Some agents wrap the Task as {task: {...}}.
    var task = response
    if (response.task != null) {
        task = response.task
    }
    record.taskId = task.id
    record.contextId = task.contextId
    record.state = task.status.state
    if (task.status.message != null) {
        record.reply = task.status.message.parts[0].text
    }
} catch (sendError) {
    record.state = "error"
    record.error = sendError.message
}
INSERT com.example.bridge.AgentHandoff(record)
return record
```

The body above is the shape **Vantiq's own endpoint** accepts (B19). Other agents differ, so check the target's agent card and adapt the body and path:

| Target speaks | Request | Message shape | Result | Checked here? |
|---|---|---|---|---|
| Vantiq A2A endpoint (card: HTTP+JSON, `protocolVersion` 1.0) | `POST <url>/message:send` | `role: "user"`, `"kind"` on every part, `"metadata"` on data parts | The Task itself | Yes |
| A2A 1.0 HTTP+JSON, per the spec | `POST <url>/message:send` (some servers prefix `/v1`) | `role: "ROLE_USER"`, parts without `"kind"`, for example `{"text": "..."}` | `{task: {...}}` or `{message: {...}}`; `handToRemoteAgent` unwraps `task` | No |
| A2A 0.3 JSON-RPC | `POST <url>` with `{"jsonrpc": "2.0", "id": "1", "method": "message/send", "params": {"message": ...}}` | As for Vantiq | `{"result": <Task or Message>}`: read `response.result` | No (Vantiq's endpoint answers 404) |

For a long-running outside agent that returns `working`, poll `GET <url>/tasks/<taskId>` through the same source until the state is final. Vantiq's endpoint answered this for a completed task; the polling loop itself isn't shown or tested.

### 5. Detect the event

Service `com.example.bridge.AlertBridge` exposes two inbound event types, one per detection style, plus the hand-off procedures:

```json
{
  "name": "com.example.bridge.AlertBridge",
  "description": "Hands alerts to agents. Publish an alert to AlertRaised; high and critical alerts go to a Vantiq agent over A2A, or to an outside agent over REMOTE when target is remote. Every hand-off is logged in AgentHandoff. SensorReading events over 10 mm/s vibration go to the incident agent through a VEH.",
  "eventTypes": {
    "AlertRaised": {
      "description": "An operational alert: alertId, asset, severity (low, medium, high, critical), message, and optional target (remote for the outside agent).",
      "direction": "INBOUND",
      "isReliable": false,
      "implementingResource": "system.rules/com.example.bridge.AlertBridge.AlertRaised"
    },
    "SensorReading": {
      "description": "A sensor reading: sensorId, readingId, asset and vibration (mm/s). Readings over 10 mm/s are handed to the incident agent.",
      "direction": "INBOUND",
      "isReliable": false,
      "implementingResource": "system.collaborationtypes/com.example.bridge.AlertBridge.SensorReading/Readings"
    }
  },
  "interface": [
    {
      "name": "handToAgent",
      "description": "Hands an alert to a Vantiq agent over A2A and logs the resulting Task in AgentHandoff.",
      "parameters": [
        {
          "name": "alert",
          "type": "Object",
          "multi": false,
          "required": true,
          "description": "The alert: alertId, asset, severity and message."
        },
        {
          "name": "agentName",
          "type": "String",
          "multi": false,
          "required": false,
          "description": "The agent to hand the alert to. Defaults to com.example.bridge.IncidentAgent."
        }
      ],
      "returnType": {
        "type": "Object",
        "multi": false
      }
    },
    {
      "name": "handToRemoteAgent",
      "description": "Hands an alert to an agent outside Vantiq over the REMOTE source com.example.bridge.OutsideAgent and logs the returned Task in AgentHandoff.",
      "parameters": [
        {
          "name": "alert",
          "type": "Object",
          "multi": false,
          "required": true,
          "description": "The alert: alertId, asset, severity and message."
        }
      ],
      "returnType": {
        "type": "Object",
        "multi": false
      }
    }
  ]
}
```

Save the procedures, then the service, then the handlers. The service shows `io.vantiq.service.eventType.implementation.resource.not.found` until its handlers exist; the error clears once they're saved.

**Option A, a VAIL rule.** It's named `<service>.<event type>` and its `package` line is the service name. It forwards high and critical alerts and ignores the rest. Call procedures by their full names.

```vail
// Hands high and critical alerts to an agent: Vantiq agents over A2A, outside agents over the REMOTE source.
package com.example.bridge.AlertBridge

RULE AlertRaised
WHEN EVENT OCCURS ON "/services/com.example.bridge.AlertBridge/AlertRaised" AS alert

var severity = alert.value.severity
if (severity == "high" || severity == "critical") {
    if (alert.value.target == "remote") {
        com.example.bridge.AlertBridge.handToRemoteAgent(alert.value)
    } else {
        com.example.bridge.AlertBridge.handToAgent(alert.value, null)
    }
} else {
    log.info("AlertBridge: ignored {} alert {}", [severity, alert.value.alertId])
}
```

**Option B, a Visual Event Handler.** It's named `<service>.<event type>`; the event type's `implementingResource` ends with `/Readings`, the name of the EventStream task. It runs EventStream, then Filter, then a Procedure task. Swap the Filter for Threshold, Dwell or Missing to detect sustained or absent conditions.

```json
{
  "name": "com.example.bridge.AlertBridge.SensorReading",
  "description": "Hands vibration readings over 10 mm/s to the incident agent.",
  "active": true,
  "isEventHandler": true,
  "assembly": {
    "Readings": {
      "pattern": "EventStream",
      "configuration": {
        "inboundResource": "services",
        "inboundResourceId": "com.example.bridge.AlertBridge",
        "eventTypeName": "SensorReading",
        "childStreams": ["OverLimit"]
      }
    },
    "OverLimit": {
      "pattern": "Filter",
      "configuration": {
        "condition": "event.vibration > 10",
        "childStreams": ["HandToAgent"],
        "rejectionStreams": []
      }
    },
    "HandToAgent": {
      "pattern": "Procedure",
      "description": "Builds an alert from the reading and hands it to the incident agent over A2A (logged in AgentHandoff).",
      "configuration": {
        "procedure": "com.example.bridge.AlertBridge.handToAgent",
        "parameters": {
          "alert": "{alertId: event.sensorId + \"-\" + event.readingId, asset: event.asset, severity: \"high\", message: \"Vibration \" + event.vibration + \" mm/s, limit 10.\"}",
          "agentName": "\"com.example.bridge.IncidentAgent\""
        },
        "returnBehavior": "Use Return Value as Outbound event",
        "childStreams": [],
        "onErrorStreams": []
      }
    }
  }
}
```

### 6. Reach an outside agent from plans: a proxy agent

Plan steps (`io.vantiq.ai.Agent.executePlan`) and `A2A.messageSend` can only name Vantiq agents. Until the product request lands, give the outside agent a local stand-in: an agent with one skill that forwards over the REMOTE source. Tag it so planners discover it, for example with the planner recipe's tag query. Callers and plans then see an ordinary Vantiq agent.

```vail
// Forwards a request to the outside incident agent and returns its answer. Dispatch to this skill when a
// request needs the outside incident system, for example to open an incident there. Input: the request
// in natural language. Returns: the outside agent's reply as a String, or why it couldn't be reached.
package com.example.bridge

STATELESS PROCEDURE OutsideAgentProxy.askOutsideAgent(
    request String REQUIRED DESCRIPTION "The request to forward, in natural language, with every detail the user gave."
): String

var body = {message: {role: "user", kind: "message", messageId: uuid(), parts: [{kind: "text", text: request}]}}
var answer = null
try {
    var response = SELECT ONE FROM SOURCE "com.example.bridge.OutsideAgent" WITH method = "POST", path = "message:send", body = body
    var task = response
    if (response.task != null) {
        task = response.task
    }
    answer = "The outside agent's task is " + task.status.state + "."
    if (task.status.message != null) {
        answer = answer + " " + task.status.message.parts[0].text
    }
} catch (sendError) {
    answer = "The outside agent couldn't be reached: " + sendError.message
}
return answer
```

```json
{
  "name": "com.example.bridge.OutsideAgentProxy",
  "description": "Stands in for the outside incident agent so Vantiq planners and A2A callers can reach it. Use for requests that need the outside incident system.",
  "isAgent": true,
  "agentExtensionConfig": {
    "https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}
  },
  "ars_properties": {"tags": ["incident-team"]},
  "interface": [
    {
      "name": "askOutsideAgent",
      "description": "Forwards a request to the outside incident agent and returns its answer. Dispatch to this skill when a request needs the outside incident system, for example to open an incident there. Input: the request in natural language. Returns: the outside agent's reply as a String, or why it couldn't be reached.",
      "isAgentSkill": true,
      "parameters": [
        {"name": "request", "type": "String", "multi": false, "required": true, "description": "The request to forward, in natural language, with every detail the user gave."}
      ],
      "returnType": {"type": "String", "multi": false}
    }
  ]
}
```

### 7. The reverse direction: outside agents call Vantiq

Every Vantiq agent serves A2A HTTP+JSON at the URL in its card, `https://<server>/a2a/<agent>`:

- `POST <url>/message:send` with a bearer access token. The body is `{"message": {...}}` in the shape from step 4's first row, and the reply is the Task.
- `GET <url>/tasks/<taskId>` returns a task, including a completed one.
- Only these paths are served: `POST <url>` (JSON-RPC) returns 404, and `/v1/message:send` returns 400.

**An outside client that follows A2A 1.0 strictly can't call Vantiq yet (B19).** Its parts lack `"kind"`, and the endpoint answers HTTP 500 "Failed to decode". Until that's fixed, pick one:

1. Configure or patch the client to send the older shape: `"kind"` on every part, `"role": "user"`, and `"metadata": {}` on data parts.
2. Call through MCP instead. Use the VIA server's `a2aSendMessage` tool, or one MCP tool of your own mapped to `io.vantiq.ai.A2A/messageSend`; either keeps dispatch and Tasks.
3. Put a small translating proxy in front of the endpoint. That is outside Vantiq and not covered here.

### 8. Test

1. Publish events to the inbound event types. In the IDE, use the service's event type; from an MCP client, use the VIA server's `publish` tool with `system.services/com.example.bridge.AlertBridge/AlertRaised`.
2. Read the `AgentHandoff` rows. Each needs a `taskId`, a `state` of `completed`, and the agent's `reply`.
3. Test the receiving agent on its own with 1.45's Service Builder test message (Interface tab, General section).

| Publish to | Data | Expect in `AgentHandoff` |
|---|---|---|
| `AlertRaised` | `{"alertId": "ALR-1001", "asset": "pump P-101", "severity": "low", "message": "Oil temperature slightly above normal."}` | No row; the rule logs "ignored" |
| `AlertRaised` | `{"alertId": "ALR-1003", "asset": "pump P-101", "severity": "high", "message": "Vibration over 12 mm/s for 5 minutes."}` | `transport: "a2a"`, `state: "completed"`, reply with the incident |
| `AlertRaised` | `{"alertId": "ALR-1005", "asset": "compressor C-7", "severity": "critical", "message": "Discharge pressure 18 bar, limit 15.", "target": "remote"}` | `transport: "remote"`, `state: "completed"` |
| `SensorReading` | `{"sensorId": "VIB-7", "readingId": "r1", "asset": "fan F-3", "vibration": 8}` | No row; the Filter rejects it |
| `SensorReading` | `{"sensorId": "VIB-7", "readingId": "r2", "asset": "fan F-3", "vibration": 14}` | `alertId: "VIB-7-r2"`, `state: "completed"` |

## Gotchas you found

| # | Gotcha | What to do |
|---|---|---|
| new | **A data part without metadata breaks a Vantiq agent.** `io.vantiq.a2a.Part.buildData(data)`, or a raw `{"kind": "data", "data": ...}` part over HTTP, makes the receiving agent's dispatch fail. The Task comes back `failed` with "Cannot invoke ... getOrDefault ... because the return value of `io.vantiq.a2a.protocol.Part.getMetadata()` is null". Text-only parts are fine. | Pass metadata: `Part.buildData(alert, {})` in VAIL, or `"metadata": {}` in JSON. |
| B19 | Vantiq's A2A endpoint advertises protocol 1.0 but decodes only the older shape. | Send `"kind"` on parts and `"role": "user"` (step 4), and see step 7 for strict 1.0 clients. |
| new | Vantiq's A2A endpoint serves HTTP+JSON only, at `<url>/message:send`. `POST <url>` (JSON-RPC) returns 404. `<url>/v1/message:send` returns 400 "does not implement the native procedure v1/message/send". | Use the exact path. Outside clients configured for JSON-RPC can't call Vantiq agents. |
| product request | `A2A.messageSend` and plan steps take only Vantiq agent names, so there is no native client for outside A2A agents. | Use a REMOTE source and VAIL (step 4), and a proxy agent for plans (step 6). |
| G14 | A Task from `A2A.messageSend` has an enum `status.state` in VAIL. A Task parsed from a REMOTE response is plain JSON. | Use `task.getStateValue()` for the first and `task.status.state` for the second. |
| G15 | `A2A.messageSend` and `A2A.sendMessage` are the same. | Pick one. |
| docs | A service saved before its handlers shows `implementation.resource.not.found`. A rule saved before its service binding shows `eventType.unbound`. | Save the service, then the handlers, then confirm with a read-back that neither shows `vailErrors`. |
| docs | A REMOTE source's URI without a trailing slash drops its last path segment. | End the URI with `/` and use the relative path `message:send`. |
| docs | A REMOTE source resolves its Secret when the source is activated. | After changing the Secret's value, re-save or restart the source (not tested here). |
| G16 | The MCP `delete` tool with a `qual` fails for GenAI flows. | Delete flows by `<service>:<name>` id. Deleting an agent service also removes its generated `a2a_*` flows and `PartitionedState` type. |

## Verify

Run on 2026-10-25, about 19:30 to 19:37 UTC, in `AssetReusability_Test2`. The code above was deployed under the scratch package `com.vantiq.accel.recipe.eventbridge`, with the real OpenAI key behind `com.vantiq.accel.ai.Generative`.

The "outside" agent was a scratch Vantiq agent called the way an outside agent would be: through the REMOTE source, over its public A2A HTTP endpoint (`https://test.vantiq.com/a2a/<agent>/`). The source authenticated with an existing Test2 access-token Secret, referenced by name only; its value was never read.

| # | What ran | Result |
|---|---|---|
| 1 | Saved everything in the order above | No `vailErrors` on the three services, the rule or the VEH (`currentState: complete`). The service's `implementation.resource.not.found` cleared once each handler was saved. |
| 2 | `AlertRaised`, severity low (ALR-1001) | Ignored; no hand-off row |
| 3 | `AlertRaised`, high (ALR-1002), with `Part.buildData(alert)` | Hand-off logged, but the Task was `failed` with the `Part.getMetadata()` error. That's how the gotcha was found. |
| 4 | Same with `Part.buildData(alert, {})` (ALR-1003) | `state: "completed"`. The incident was opened, and the row has the `taskId`, `contextId` and reply. |
| 5 | `AlertRaised`, critical, `target: "remote"`, raw data part without metadata (ALR-1004) | The REMOTE POST succeeded (authenticated, Task returned and parsed), but the Task was `failed` with the same error. |
| 6 | Same with `"metadata": {}` (ALR-1005) | `transport: "remote"`, `state: "completed"`, reply with the incident |
| 7 | `SensorReading` at 8 mm/s, then 14 mm/s (VEH) | 8 was filtered out. 14 was handed off: `alertId: "VIB-7-r2"`, `state: "completed"`. |
| 8 | `a2aSendMessage` to `OutsideAgentProxy`: "Open an incident in the outside incident system: chiller CH-2 is offline, severity high." | `completed`. The proxy's skill forwarded over REMOTE, and the outside agent's reply came back as the proxy's answer. |
| 9 | HTTP probes of the endpoint | JSON-RPC `message/send` and `SendMessage` to `POST <url>`: 404. `POST <url>/v1/message:send`: 400. `GET <url>/tasks/<completed task id>`: 200 with the Task. |
| 10 | Cleanup | Deleted the rule, VEH, three services, source and type. A final query found no services, procedures, rules, VEHs, types, flows, sources or documents left in the package. |

Spend: about 10 gpt-4.1-mini calls, roughly $0.015.

**Unverified:**
- A real non-Vantiq agent, for example Agentforce, ServiceNow or Copilot Studio.
- The A2A 1.0 shapes and JSON-RPC binding in step 4's table.
- OAuth on the REMOTE source.
- Streaming, push notifications, and polling a `working` task.
- An `input-required` reply from an outside agent.
- A strict A2A 1.0 client calling Vantiq.

## Migrating

There was no asset, so there's nothing to migrate. If you call outside agents some other way today, move to step 4. When the product request lands and `A2A.messageSend` and plan steps accept outside agents, replace `handToRemoteAgent` and the proxy agent with direct calls, and keep the log and the detection unchanged.

## Limits on 1.45

- No native A2A client for outside agents (product request filed). The REMOTE source and proxy agent above are the workaround.
- Hand-offs are synchronous. `A2A.messageSend` and `SELECT FROM SOURCE` wait for the agent, so the rule or VEH waits too. Polling, streaming and `input-required` replies from outside agents aren't handled; the bridge logs whatever state comes back.
- No retries. A failed hand-off is logged with state `failed` or `error`; re-publish the event or add your own retry.
- Outside clients that follow A2A 1.0 strictly can't call Vantiq agents (B19), and Vantiq doesn't serve JSON-RPC.
- Vantiq can't push to an outside MCP host: MCP has no server-initiated push yet.
- Inbound A2A was checked with a Vantiq access token only. OAuth for inbound callers wasn't tested.

## Sources

- **VIA docs** (read through the `vantiq` MCP endpoint):
  - `vantiq://via/sources/context/REMOTE.txt` (configuration, path resolution, `accessToken`) and `REMOTE-usage.txt` (SELECT and PUBLISH, `@secrets`, OAuth, `asFullExchange`)
  - `vantiq://via/sources/context/secrets.txt`
  - `vantiq://via/services/context/event-types.txt` (inbound event types, rule and VEH binding, save-order errors)
  - `vantiq://via/rules/instructions/create-update.txt`
  - `vantiq://via/services/context/triggering-event-handlers.txt`
  - `vantiq://via/collaborationtypes/context/common.txt` and `common-patterns.txt` (VEH shape, Filter, Procedure)
  - `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/a2a.md` (`messageSend`, the `Message` and `Part` builders, Task)
  - `vantiq://via/agents/context/agent-invocation.md`
- **The A2A protocol specification:** [a2a-protocol.org](https://a2a-protocol.org/latest/specification/), for bindings, methods and message shapes.
- **[Vantiq 1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html):** the Service Builder agent test message.
- **The out-of-the-box audit:** `research_notes/OOTB audit/agents_protocols.md`, section 4, "Event-to-agent bridge".
- **Live checks:**
  - The [Verify](#verify) section of this recipe.
  - The [planner agent recipe](planner-agent-starter.md), where B19 was found.
  - `docs/FINDINGS-1.45.md` (B19, G14, G15, G16).
