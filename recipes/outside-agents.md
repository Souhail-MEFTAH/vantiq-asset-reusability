# Calling outside agents: ServiceNow, Agentforce and Copilot Studio

Have a Vantiq agent, rule or event handler ask an agent on another platform to do something, wait for its answer, and record the answer where your own work is recorded. ServiceNow AI agents are called over A2A. Salesforce Agentforce and Microsoft Copilot Studio don't yet take A2A calls from a server, so they are called through their own REST APIs. All three go through one client with one call log and one audit record per answer.

## Replaces

The strategy's gap row **"Calling outside agents"**: Vantiq agents can't natively call Agentforce, ServiceNow or Copilot Studio agents.

**Native check (2026-11-15): confirmed, Vantiq 1.45 has no client for agents outside Vantiq.**

- Every procedure of the `io.vantiq.ai.A2A` service names its target by local agent service: `sendMessage`, `sendStreamingMessage`, `getTask`, `subscribeToTask` and `cancelTask` take `agentName`, as do the deprecated `messageSend` and `messageStream` and `getAgentCard`. That is true in VIA's `a2a.md` and in the product docs source, last changed on 12 November ("Document A2A related Agent changes").
- Live on test.vantiq.com (build `11bf5b9`, 10 Nov 2026): `getAgentCard` and `messageSend` given an agent's A2A URL both fail with `io.vantiq.resource.not.found`, because the URL is looked up as a service name.
- Plan steps (`Agent.executePlan`) dispatch to agents in the same way, by name.
- The 1.43, 1.44 and 1.45 release notes describe A2A only between Vantiq agents and for outside callers coming in. The GenAI Flow component catalog has no A2A component.
- The one native route that reaches outside agents is MCP: the Tool component calls an MCP server's tools through an LLM. That doesn't help here. Agentforce and Copilot Studio expose agents over MCP only to a signed-in user, and ServiceNow's MCP server exposes skills and flows, not AI agents (see the vendor table).
- Neither Vantiq's samples (`Vantiq/Contributions`, `Vantiq/training`) nor the one catalog connected to these namespaces has an outbound client. A search of the `Vantiq/vantiq-issues` tracker for "A2A" and "remote agent" found no issue asking for one.

What is native, and is all this recipe uses: REMOTE sources with Secrets and OAuth client credentials, scheduled service events, native `audits` records, and the A2A message shapes. No LLM and no GenAI flow are involved, so the recipe also works while GenAI flows are broken on a server (FINDINGS B24).

## Which route for which vendor

Checked in each vendor's documentation on 2026-11-15. "Server caller" means a Vantiq service calling with its own credential, with no person signing in.

| Vendor | What a server caller can use | Endpoint | Credential | Notes |
|---|---|---|---|---|
| **ServiceNow AI agents** | **A2A**, JSON-RPC 2.0, `message/send`. Protocol 0.3 on the platform; 1.0 when Premium Chat is enabled | `https://<instance>.service-now.com/api/sn_aia/a2a/v2/agent/id/<agent_id>`; card at `.../api/sn_aia/a2a/v2/agent_card/id/<agent_id>` | OAuth client credentials (Application Registry entry with scope `a2aauthscope`, token from `/oauth_token.do`) or an API key in header `x-sn-apikey` (0.3 only so far) | Needs Yokohama Patch 11+ or Zurich Patch 4+, Now Assist AI Agents 6.0+, "Allow third party access" on in settings and on each agent. Synchronous mode is documented for testing; production is asynchronous with push notifications to a callback. No streaming |
| **Salesforce Agentforce** | **Agent API** (REST). No native A2A server is documented; Salesforce's guidance routes A2A through a MuleSoft broker | `https://api.salesforce.com/einstein/ai-agent/v1/` (`api.gov.salesforce.com` for Government Cloud) | OAuth client credentials on an External Client App with a Run As user; scopes `api`, `chatbot_api`, `sfap_api`, `refresh_token`/`offline_access`; token from `https://<my-domain>.my.salesforce.com/services/oauth2/token` | Session, then messages with a `sequenceId` that goes up by one. Calls time out at 120 seconds. One request at a time per session (HTTP 423 otherwise). Agent-as-MCP-tool exists but needs a user signing in (authorization code with PKCE) |
| **Microsoft Copilot Studio** | **Direct Line 3.0** with the web channel secret. The A2A channel (preview, early-release environments) and the MCP channel (preview) accept only a signed-in Entra user | `https://directline.botframework.com/v3/directline/` | The Direct Line secret from Settings > Security > Web channel security, sent as a bearer | Asynchronous: post a message, then poll activities with a watermark. Replies carry `replyToId`. No end-of-turn marker. A transfer to a person arrives as an `event` named `handoff.initiate` |
| Any other A2A agent | A2A, JSON-RPC or HTTP+JSON, protocol 0.3 or 1.0 | From its agent card | As its card says | One row in the registry (step 1) |

## What you need

- Vantiq 1.45. Checked on test.vantiq.com 1.45.0-SNAPSHOT, build `11bf5b9` of 10 Nov 2026.
- The developer profile in the namespace.
- For each outside agent: its endpoint, and a credential in a Secret. **Whoever holds the credential creates and fills the Secret in the IDE.** The code only names it.
  - ServiceNow: an OAuth client id and secret, or an API key.
  - Agentforce: the agent's id (`0Xx...`), your My Domain URL, and the External Client App's consumer key and secret.
  - Copilot Studio: the agent's Direct Line secret.
- No LLM. Nothing here calls a model.

All names below use the package `com.example.outside`. Replace it with your own. Save the resources **in the order given**: types, sources, service, procedures, then the rule.

## Steps

### 1. The registry and the call log

`OutsideAgent` holds one row per outside agent, so callers name an agent (`servicenow.itsm`) rather than a URL. `binding` picks the route: `JSONRPC` or `HTTP+JSON` for A2A, `AGENT-API` for Agentforce, `DIRECT-LINE` for Copilot Studio. `settings` carries vendor values such as the Agentforce agent id, and path overrides for a gateway.

```json
{
  "name": "com.example.outside.OutsideAgent",
  "role": "standard",
  "properties": {
    "name": {"type": "String", "required": true},
    "vendor": {"type": "String"},
    "source": {"type": "String", "required": true},
    "binding": {"type": "String", "required": true},
    "protocolVersion": {"type": "String"},
    "sendPath": {"type": "String"},
    "blocking": {"type": "Boolean"},
    "pollSeconds": {"type": "Integer"},
    "maxWaitSeconds": {"type": "Integer"},
    "settings": {"type": "Object"}
  },
  "naturalKey": ["name"],
  "indexes": [{"keys": ["name"], "options": {"unique": true}}]
}
```

`OutsideAgentCall` has one row per request: what was asked, the outside agent's ids, the state, the reply and any error. `cursor` is the Agent API's last `sequenceId` or Direct Line's watermark. The reply text lives here, not in the audit record.

```json
{
  "name": "com.example.outside.OutsideAgentCall",
  "role": "standard",
  "properties": {
    "callId": {"type": "String", "required": true},
    "agent": {"type": "String"},
    "binding": {"type": "String"},
    "request": {"type": "String"},
    "localContextId": {"type": "String"},
    "localTaskId": {"type": "String"},
    "remoteTaskId": {"type": "String"},
    "remoteContextId": {"type": "String"},
    "cursor": {"type": "String"},
    "state": {"type": "String"},
    "reply": {"type": "String"},
    "question": {"type": "String"},
    "result": {"type": "Object"},
    "errorKind": {"type": "String"},
    "error": {"type": "String"},
    "httpStatus": {"type": "Integer"},
    "polls": {"type": "Integer"},
    "startedAt": {"type": "DateTime"},
    "updatedAt": {"type": "DateTime"},
    "deadline": {"type": "DateTime"}
  },
  "naturalKey": ["callId"],
  "indexes": [
    {"keys": ["callId"], "options": {"unique": true}},
    {"keys": ["localContextId"], "options": {"unique": false}},
    {"keys": ["remoteTaskId"], "options": {"unique": false}}
  ]
}
```

### 2. One REMOTE source per outside agent

The source holds the endpoint and the credential, so no procedure ever sees a key. `requestTimeout` bounds one HTTP exchange; keep it under two minutes, the platform's limit for a request.

**ServiceNow over OAuth client credentials.** The second source stands for ServiceNow's token endpoint; the platform fetches and refreshes the token.

```json
{
  "name": "com.example.outside.ServiceNowAuth",
  "type": "REMOTE",
  "config": {"uri": "https://<instance>.service-now.com/oauth_token.do"}
}
```

```json
{
  "name": "com.example.outside.ServiceNowAgent",
  "type": "REMOTE",
  "config": {
    "uri": "https://<instance>.service-now.com/api/sn_aia/a2a/v2/agent/id/<agent_id>",
    "oauthSourceName": "com.example.outside.ServiceNowAuth",
    "oauthGrantType": "client_credentials",
    "oauthClientId": "<client id from the Application Registry entry>",
    "oauthClientSecret": "@secrets(com.example.outside.ServiceNowClientSecret)",
    "requestDefaults": {"contentType": "application/json", "requestTimeout": "90 seconds"}
  }
}
```

With an API key instead, drop the `oauth*` properties and add `"headers": {"x-sn-apikey": "@secrets(com.example.outside.ServiceNowApiKey)"}` to `requestDefaults`.

**Agentforce over the Agent API.** The same OAuth pattern against your org's token endpoint. Keep the trailing slash on the URI: the procedures send relative paths.

```json
{
  "name": "com.example.outside.SalesforceAuth",
  "type": "REMOTE",
  "config": {"uri": "https://<my-domain>.my.salesforce.com/services/oauth2/token"}
}
```

```json
{
  "name": "com.example.outside.AgentforceAgent",
  "type": "REMOTE",
  "config": {
    "uri": "https://api.salesforce.com/einstein/ai-agent/v1/",
    "oauthSourceName": "com.example.outside.SalesforceAuth",
    "oauthGrantType": "client_credentials",
    "oauthClientId": "<consumer key of the External Client App>",
    "oauthClientSecret": "@secrets(com.example.outside.SalesforceClientSecret)",
    "requestDefaults": {"contentType": "application/json", "requestTimeout": "100 seconds"}
  }
}
```

**Copilot Studio over Direct Line.** The secret goes in as a bearer token.

```json
{
  "name": "com.example.outside.CopilotDirectLine",
  "type": "REMOTE",
  "config": {
    "uri": "https://directline.botframework.com/v3/directline/",
    "accessToken": "/system.secrets/com.example.outside.CopilotDirectLineSecret",
    "accessTokenType": "secret",
    "requestDefaults": {"contentType": "application/json", "requestTimeout": "30 seconds"}
  }
}
```

Then one `OutsideAgent` row per agent:

```json
[
  {"name": "servicenow.itsm", "vendor": "ServiceNow AI agent over A2A", "source": "com.example.outside.ServiceNowAgent",
   "binding": "JSONRPC", "protocolVersion": "0.3", "blocking": true, "pollSeconds": 10, "maxWaitSeconds": 300},
  {"name": "agentforce.service", "vendor": "Agentforce over the Agent API", "source": "com.example.outside.AgentforceAgent",
   "binding": "AGENT-API", "settings": {"agentId": "<agent id, 0Xx...>", "instanceUrl": "https://<my-domain>.my.salesforce.com"}},
  {"name": "copilot.helpdesk", "vendor": "Copilot Studio over Direct Line", "source": "com.example.outside.CopilotDirectLine",
   "binding": "DIRECT-LINE", "pollSeconds": 5, "maxWaitSeconds": 120, "settings": {"userId": "vantiq"}}
]
```

- `blocking: true` asks an A2A agent to answer before it replies. If an agent can run longer than the source's `requestTimeout`, set it to `false`: the agent then answers `working` at once, and the client polls.
- `pollSeconds` and `maxWaitSeconds` apply to polling. Microsoft suggests polling Direct Line every 5 or 10 seconds.
- `sendPath` overrides the A2A send path; `settings.sessionsPath`, `messagesPath`, `endPath`, `conversationsPath` and `activitiesPath` override the REST paths. Placeholders are `:agentId`, `:sessionId` and `:conversationId` (see the gotchas for why not braces).

### 3. The service

Two event types: `PollCall` schedules the next poll of a task that is still working, and `Answered` tells anyone waiting that a call has an answer.

```json
{
  "name": "com.example.outside.OutsideAgents",
  "description": "Calls agents outside Vantiq (Agentforce, ServiceNow, Copilot Studio or any A2A server) through REMOTE sources, logs every call in OutsideAgentCall, polls tasks that are still working, and writes one audit record per answer.",
  "eventTypes": {
    "PollCall": {
      "description": "A scheduled poll of an outside agent's task that is still working: callId.",
      "direction": "INBOUND",
      "isReliable": false,
      "implementingResource": "system.rules/com.example.outside.OutsideAgents.PollCall"
    },
    "Answered": {
      "description": "An outside agent's call reached an answer: callId, agent, state (completed, failed, rejected, canceled, input-required, auth-required, handed-off, timed-out or error), reply, question, data, the remote and local A2A ids, errorKind and error.",
      "direction": "OUTBOUND",
      "isReliable": false
    }
  }
}
```

The service shows `io.vantiq.service.eventType.implementation.resource.not.found` until the rule in step 6 exists.

### 4. One A2A request: `exchange` and `classifyFailure`

`exchange` builds the message in the shape the agent's protocol version wants, sends it over the agent's binding, and reads the Task or Message that comes back. It never throws, so callers handle one result shape.

| | 0.3 (ServiceNow today) | 1.0 |
|---|---|---|
| Message | `"kind"` on the message and every part, `role: "user"` | No `kind`, `role: "ROLE_USER"` |
| JSON-RPC methods | `message/send`, `tasks/get`, `tasks/cancel` | `SendMessage`, `GetTask`, `CancelTask` |
| HTTP+JSON paths | `message:send`, `tasks/<id>`, `tasks/<id>:cancel` | The same |
| States | `input-required` | `TASK_STATE_INPUT_REQUIRED` |
| Reply | JSON-RPC `result`, a Task or a Message | `{task: ...}` or `{message: ...}` |

```vail
// Makes one A2A request to an outside agent through its REMOTE source and returns the answer in one shape,
// whatever the binding or protocol version: {state, reply, question, data, remoteTaskId, remoteContextId,
// errorKind, error, httpStatus}. operation is send, get or cancel. It never throws: transport, HTTP and
// protocol failures come back as state "error" with an errorKind.
package com.example.outside

STATELESS PROCEDURE OutsideAgents.exchange(
    agent Object REQUIRED DESCRIPTION "The OutsideAgent row: source, binding, protocolVersion, sendPath and blocking.",
    operation String REQUIRED DESCRIPTION "send, get or cancel.",
    text String DESCRIPTION "For send: the request in plain language.",
    data Object DESCRIPTION "For send: structured context, sent as a data part.",
    remoteContextId String DESCRIPTION "The outside agent's contextId, to continue its conversation.",
    remoteTaskId String DESCRIPTION "The outside agent's taskId. Required for get and cancel; for send, it answers an input-required question."
): Object

var v10 = agent.protocolVersion == "1.0"
var blocking = agent.blocking != false

// The message in the shape the agent's protocol version expects. 0.3 puts "kind" on the message and on every
// part and uses role "user". 1.0 drops "kind" and uses ROLE_USER.
var message = null
if (operation == "send") {
    var parts = []
    if (v10) {
        parts.push({text: text})
        if (data != null) {
            parts.push({data: data})
        }
        message = {messageId: uuid(), role: "ROLE_USER", parts: parts}
    } else {
        parts.push({kind: "text", text: text})
        if (data != null) {
            parts.push({kind: "data", data: data, metadata: {}})
        }
        message = {kind: "message", messageId: uuid(), role: "user", parts: parts}
    }
    if (remoteContextId != null) {
        message.contextId = remoteContextId
    }
    if (remoteTaskId != null) {
        message.taskId = remoteTaskId
    }
}
var configuration = {blocking: blocking}
if (v10) {
    configuration = {returnImmediately: !blocking}
}

// The request. JSON-RPC posts every operation to the agent's URL; HTTP+JSON uses one path per operation.
var httpMethod = "POST"
var path = agent.sendPath
var body = null
if (agent.binding == "JSONRPC") {
    var names = {send: "message/send", get: "tasks/get", cancel: "tasks/cancel"}
    if (v10) {
        names = {send: "SendMessage", get: "GetTask", cancel: "CancelTask"}
    }
    var params = {id: remoteTaskId}
    if (operation == "send") {
        params = {message: message, configuration: configuration}
    }
    body = {jsonrpc: "2.0", id: uuid(), method: names[operation], params: params}
} else if (operation == "send") {
    if (path == null) {
        path = "message:send"
    }
    body = {message: message, configuration: configuration}
} else if (operation == "get") {
    httpMethod = "GET"
    path = "tasks/" + remoteTaskId
} else {
    path = "tasks/" + remoteTaskId + ":cancel"
    body = {}
}

var out = {state: "error", reply: null, question: null, data: null, remoteTaskId: remoteTaskId, remoteContextId: remoteContextId, errorKind: null, error: null, httpStatus: null}
var src = agent.source
var response = null
try {
    if (httpMethod == "GET") {
        response = SELECT ONE FROM SOURCE @src WITH method = "GET", path = path
    } else if (path == null) {
        response = SELECT ONE FROM SOURCE @src WITH method = "POST", body = body
    } else {
        response = SELECT ONE FROM SOURCE @src WITH method = "POST", path = path, body = body
    }
} catch (failure) {
    var why = com.example.outside.OutsideAgents.classifyFailure(failure)
    out.errorKind = why.errorKind
    out.httpStatus = why.httpStatus
    out.error = why.error
}

if (response != null) {
    // JSON-RPC wraps the answer in result (or reports an error object). A2A 1.0 HTTP+JSON wraps it as
    // {task: ...} or {message: ...}. Vantiq's own A2A endpoint returns the Task itself.
    var found = response
    if (agent.binding == "JSONRPC") {
        found = null
        if (response.error != null) {
            out.errorKind = "protocol"
            out.error = "JSON-RPC error " + response.error.code + ": " + response.error.message
        } else {
            found = response.result
        }
    } else if (response.task != null) {
        found = response.task
    } else if (response.message != null) {
        found = response.message
    }
    if (found != null) {
        var state = null
        var said = []
        if (found.status != null) {
            state = "" + found.status.state
            if (found.status.message != null) {
                said = found.status.message.parts
            }
            out.remoteTaskId = found.id
            out.remoteContextId = found.contextId
        } else if (found.parts != null) {
            // A Message instead of a Task is a direct, final reply with no task to follow.
            state = "completed"
            said = found.parts
            out.remoteContextId = found.contextId
        }
        if (state == null) {
            out.errorKind = "protocol"
            out.error = "The answer is neither an A2A Task nor a Message."
        } else {
            // 1.0 states look like TASK_STATE_INPUT_REQUIRED, 0.3 states like input-required.
            state = state.toLowerCase()
            if (state.indexOf("task_state_") == 0) {
                state = state.substring(11)
            }
            out.state = state.replace("_", "-")
            var answerText = null
            for (part in said) {
                if (part.text != null) {
                    if (answerText == null) {
                        answerText = part.text
                    } else {
                        answerText = answerText + "\n" + part.text
                    }
                }
            }
            // Many agents put the result in artifacts rather than in the status message.
            if (found.artifacts != null) {
                for (artifact in found.artifacts) {
                    for (part in artifact.parts) {
                        if (part.data != null && out.data == null) {
                            out.data = part.data
                        } else if (part.text != null && answerText == null) {
                            answerText = part.text
                        }
                    }
                }
            }
            if (out.state == "input-required" || out.state == "auth-required") {
                out.question = answerText
            } else {
                out.reply = answerText
            }
        }
    }
}
return out
```

`classifyFailure` turns a REMOTE source exception into an error kind. A REMOTE source throws on any HTTP status of 400 or more and puts the status code in `params[3]`.

```vail
// Turns an exception from a REMOTE source call into {errorKind, httpStatus, error}. A REMOTE source throws on
// HTTP status 400 and above, with the status code in params[3]. Timeouts and connection failures have no
// status; anything else without one is a fault in our own code or data (internal), not the remote agent's.
package com.example.outside

STATELESS PROCEDURE OutsideAgents.classifyFailure(
    failure Object REQUIRED DESCRIPTION "The exception caught around SELECT FROM SOURCE."
): Object

var status = null
if (failure.params != null && failure.params.size() >= 4) {
    status = failure.params[3]
}
var code = ""
if (status != null) {
    code = "" + status
}
var said = "" + failure.message
var lower = said.toLowerCase()
var kind = "internal"
if (code == "401" || code == "403") {
    kind = "auth"
} else if (code == "404") {
    kind = "not-found"
} else if (code == "423") {
    kind = "busy"
} else if (code == "429") {
    kind = "rate-limited"
} else if (code == "408" || code == "504" || lower.indexOf("timeout") >= 0 || lower.indexOf("timed out") >= 0) {
    kind = "timeout"
} else if (code.indexOf("5") == 0) {
    kind = "server"
} else if (code.indexOf("4") == 0) {
    kind = "request"
} else if (lower.indexOf("connect") >= 0 || lower.indexOf("host") >= 0 || lower.indexOf("resolve") >= 0 || lower.indexOf("refused") >= 0 || lower.indexOf("reset") >= 0 || lower.indexOf("ssl") >= 0) {
    kind = "network"
}
return {errorKind: kind, httpStatus: status, error: said}
```

### 5. The REST fallbacks: `restExchange`

The same answer shape for the two vendors without a server-side A2A endpoint.

- **Agent API.** With no `remoteContextId` it starts a session, then sends the message with the next `sequenceId`. Replies are the `message` fields of the `Inform` entries. The API takes text only, so structured context is appended to the text as JSON. If you defined context variables in the agent, send them instead.
- **Direct Line.** It opens a conversation if needed and posts the message. Direct Line only acknowledges a post, so the answer comes back `working` and is collected by polling. A poll keeps the agent's messages whose `replyToId` is ours and skips the echo of our own message. A turn is over when the agent says `inputHint: "acceptingInput"`, or when a poll brings nothing new after a reply.
- `handed-off` means the agent passed the conversation to a person: an Agent API `Escalation` entry, or a Direct Line `handoff.initiate` event.

```vail
// The fallback for outside agents that don't take A2A calls from a server: Salesforce's Agent API (binding
// AGENT-API, synchronous) and Direct Line 3.0 for Copilot Studio (binding DIRECT-LINE, polled). Returns the
// same answer shape as exchange, plus cursor: the last Agent API sequenceId, or the Direct Line watermark.
// operation is send, get (DIRECT-LINE: collect replies) or end (AGENT-API: close the session). Never throws.
package com.example.outside

STATELESS PROCEDURE OutsideAgents.restExchange(
    agent Object REQUIRED DESCRIPTION "The OutsideAgent row: source, binding and settings.",
    operation String REQUIRED DESCRIPTION "send, get or end.",
    text String DESCRIPTION "For send: the message in plain language.",
    data Object DESCRIPTION "For send: structured context. The Agent API takes text only, so it is appended as JSON.",
    remoteContextId String DESCRIPTION "The Agent API sessionId or the Direct Line conversationId, to continue it.",
    remoteTaskId String DESCRIPTION "DIRECT-LINE get: the id of the message whose replies we are waiting for.",
    cursor String DESCRIPTION "The last Agent API sequenceId in the session, or the Direct Line watermark.",
    soFar String DESCRIPTION "DIRECT-LINE get: the reply text collected by earlier polls."
): Object

var s = agent.settings
if (s == null) {
    s = {}
}
var src = agent.source
var out = {state: "error", reply: null, question: null, data: null, remoteTaskId: remoteTaskId, remoteContextId: remoteContextId, cursor: cursor, errorKind: null, error: null, httpStatus: null}
var step = operation
try {
    if (agent.binding == "AGENT-API") {
        // Paths can be overridden in settings, for example when a gateway sits in front of the API. The
        // placeholders are plain words because String.replace() reads its first argument as a regular expression.
        var sessionsPath = s.sessionsPath
        if (sessionsPath == null) {
            sessionsPath = "agents/:agentId/sessions"
        }
        var messagesPath = s.messagesPath
        if (messagesPath == null) {
            messagesPath = "sessions/:sessionId/messages"
        }
        var endPath = s.endPath
        if (endPath == null) {
            endPath = "sessions/:sessionId"
        }
        var session = remoteContextId
        if (operation == "end") {
            var ended = SELECT ONE FROM SOURCE @src WITH method = "DELETE", path = endPath.replace(":sessionId", session), headers = {"x-session-end-reason": "UserRequest"}
            out.state = "completed"
        } else {
            var next = 1
            if (session == null) {
                step = "start session"
                var opened = SELECT ONE FROM SOURCE @src WITH method = "POST", path = sessionsPath.replace(":agentId", s.agentId), body = {externalSessionKey: uuid(), instanceConfig: {endpoint: s.instanceUrl}, streamingCapabilities: {chunkTypes: ["Text"]}, bypassUser: true}
                session = opened.sessionId
            } else if (cursor != null) {
                next = toInteger(cursor) + 1
            }
            step = "send message"
            var said = text
            if (data != null) {
                said = text + "\n\nContext (JSON): " + stringify(data)
            }
            out.remoteContextId = session
            out.cursor = "" + next
            var answer = SELECT ONE FROM SOURCE @src WITH method = "POST", path = messagesPath.replace(":sessionId", session), body = {message: {sequenceId: next, type: "Text", text: said}}
            // The reply is in messages[]: Inform entries carry the text, SessionEnded closes the session.
            out.state = "completed"
            var reply = null
            for (m in answer.messages) {
                if (m.type == "Failure") {
                    out.state = "failed"
                } else if (m.type == "Escalation") {
                    out.state = "handed-off"
                } else if (m.type == "SessionEnded") {
                    out.data = {sessionEnded: true}
                }
                if (m.message != null) {
                    if (reply == null) {
                        reply = m.message
                    } else {
                        reply = reply + "\n" + m.message
                    }
                }
            }
            out.reply = reply
        }
    } else if (agent.binding == "DIRECT-LINE") {
        var userId = s.userId
        if (userId == null) {
            userId = "vantiq"
        }
        var activitiesPath = s.activitiesPath
        if (activitiesPath == null) {
            activitiesPath = "conversations/:conversationId/activities"
        }
        if (operation == "send") {
            var conversation = remoteContextId
            if (conversation == null) {
                step = "start conversation"
                var conversationsPath = s.conversationsPath
                if (conversationsPath == null) {
                    conversationsPath = "conversations"
                }
                var started = SELECT ONE FROM SOURCE @src WITH method = "POST", path = conversationsPath, body = {}
                conversation = started.conversationId
            }
            step = "post message"
            var activity = {type: "message", from: {id: userId}, text: text}
            if (data != null) {
                activity.value = data
            }
            var posted = SELECT ONE FROM SOURCE @src WITH method = "POST", path = activitiesPath.replace(":conversationId", conversation), body = activity
            out.remoteContextId = conversation
            out.remoteTaskId = posted.id
            // Direct Line only acknowledges the post. The answer is collected by polling.
            out.state = "working"
        } else {
            step = "collect replies"
            var query = {}
            if (cursor != null) {
                query.watermark = cursor
            }
            var page = SELECT ONE FROM SOURCE @src WITH method = "GET", path = activitiesPath.replace(":conversationId", remoteContextId), query = query
            if (page.watermark != null) {
                out.cursor = page.watermark
            }
            // Our own message comes back too. Keep the agent's replies to it: Copilot Studio sets replyToId.
            var mine = remoteTaskId
            if (mine != null && mine.indexOf("|") < 0) {
                mine = remoteContextId + "|" + mine
            }
            var fresh = null
            var settled = false
            var handoff = false
            for (a in page.activities) {
                var fromUs = a.from != null && a.from.id == userId
                if (!fromUs) {
                    if (a.type == "message" && a.text != null && a.replyToId == mine) {
                        if (fresh == null) {
                            fresh = a.text
                        } else {
                            fresh = fresh + "\n" + a.text
                        }
                        settled = a.inputHint == "acceptingInput"
                    } else if (a.type == "event" && a.name == "handoff.initiate") {
                        handoff = true
                    } else if (a.type == "endOfConversation") {
                        settled = true
                    }
                }
            }
            var collected = soFar
            if (fresh != null) {
                if (collected == null) {
                    collected = fresh
                } else {
                    collected = collected + "\n" + fresh
                }
            }
            out.reply = collected
            // A turn has no end marker. It is over when the agent says it accepts input again, or when a poll
            // brings nothing new after a reply.
            if (handoff) {
                out.state = "handed-off"
            } else if (settled || (fresh == null && collected != null)) {
                out.state = "completed"
            } else {
                out.state = "working"
            }
        }
    } else {
        out.errorKind = "request"
        out.error = "restExchange handles AGENT-API and DIRECT-LINE, not " + agent.binding + "."
    }
} catch (failure) {
    var why = com.example.outside.OutsideAgents.classifyFailure(failure)
    out.state = "error"
    out.errorKind = why.errorKind
    out.httpStatus = why.httpStatus
    out.error = step + ": " + why.error
}
return out
```

To close an Agent API session when you're done with it: `OutsideAgents.restExchange(agent, "end", null, null, sessionId, null, null, null)`, which sends `DELETE sessions/<id>` with `x-session-end-reason: UserRequest`.

### 6. `ask`, `pollCall`, `finish` and the poll rule

`ask` is what callers use. It looks the agent up, sends, logs the call and returns the answer at once. A task that is still `working` is handed to the scheduler, which polls it every `pollSeconds` until it ends or `maxWaitSeconds` passes.

```vail
// Sends a request to an outside agent listed in OutsideAgent and returns its answer as {callId, state, reply,
// question, data, remoteTaskId, remoteContextId, errorKind, error}. A final answer, a question
// (input-required) or an error comes back at once, logged in OutsideAgentCall and audited. A task that is
// still working comes back as working; it is polled on a schedule until it ends or maxWaitSeconds passes,
// and the call log and the Answered event carry the final answer. To answer a question or continue a
// conversation, call again with the remoteContextId (and, for a question, the remoteTaskId) from the answer.
package com.example.outside

STATELESS PROCEDURE OutsideAgents.ask(
    agentName String REQUIRED DESCRIPTION "The outside agent's name in OutsideAgent, for example servicenow.itsm.",
    text String REQUIRED DESCRIPTION "The request in plain language, or the answer to the agent's question.",
    data Object DESCRIPTION "Structured context sent with the request, for example the alert.",
    remoteContextId String DESCRIPTION "The outside agent's contextId (A2A), sessionId (Agent API) or conversationId (Direct Line) from an earlier answer.",
    remoteTaskId String DESCRIPTION "The outside agent's taskId, when answering its input-required question.",
    localContextId String DESCRIPTION "Your own A2A contextId (the discussion id), for the audit trail.",
    localTaskId String DESCRIPTION "Your own A2A taskId, for the audit trail."
): Object

var wanted = agentName
var agent = SELECT ONE FROM com.example.outside.OutsideAgent WHERE name == wanted
if (agent == null) {
    exception("com.example.outside.unknownAgent", "No outside agent named " + agentName + " in OutsideAgent.")
}
var rest = agent.binding == "AGENT-API" || agent.binding == "DIRECT-LINE"

// Continuing a conversation: pick up its cursor (Agent API sequenceId, Direct Line watermark) from the
// most recent call in it.
var cursor = null
if (remoteContextId != null) {
    var thread = remoteContextId
    var latest = null
    for (earlier in SELECT FROM com.example.outside.OutsideAgentCall WHERE remoteContextId == thread) {
        if (earlier.cursor != null && (latest == null || earlier.updatedAt > latest.updatedAt)) {
            latest = earlier
        }
    }
    if (latest != null) {
        cursor = latest.cursor
    }
}

var started = now()
var answer = null
if (rest) {
    answer = com.example.outside.OutsideAgents.restExchange(agent, "send", text, data, remoteContextId, remoteTaskId, cursor, null)
} else {
    answer = com.example.outside.OutsideAgents.exchange(agent, "send", text, data, remoteContextId, remoteTaskId)
}
var maxWait = agent.maxWaitSeconds
if (maxWait == null) {
    maxWait = 300
}
var call = {callId: uuid(), agent: agentName, binding: agent.binding, request: text,
    localContextId: localContextId, localTaskId: localTaskId,
    remoteTaskId: answer.remoteTaskId, remoteContextId: answer.remoteContextId, cursor: answer.cursor,
    state: answer.state, reply: answer.reply, question: answer.question, result: answer.data,
    errorKind: answer.errorKind, error: answer.error, httpStatus: answer.httpStatus,
    polls: 0, startedAt: started, updatedAt: now(), deadline: started.plusMillis(maxWait * 1000)}
if (!rest) {
    call.cursor = null
}
var pending = answer.state == "submitted" || answer.state == "working"
if (pending && answer.remoteTaskId == null) {
    call.state = "error"
    call.errorKind = "protocol"
    call.error = "The agent answered " + answer.state + " without a task id to follow."
    pending = false
}
INSERT com.example.outside.OutsideAgentCall(call)
if (pending) {
    var every = agent.pollSeconds
    if (every == null) {
        every = 10
    }
    PUBLISH {callId: call.callId} TO SERVICE EVENT "com.example.outside.OutsideAgents/PollCall" SCHEDULE {interval: every * 1000}
} else {
    com.example.outside.OutsideAgents.finish(call)
}
return {callId: call.callId, state: call.state, reply: call.reply, question: call.question, data: call.result,
    remoteTaskId: call.remoteTaskId, remoteContextId: call.remoteContextId, errorKind: call.errorKind, error: call.error}
```

`pollCall` runs when a scheduled poll comes due. A transient failure while polling (timeout, network, server error, busy, rate limit) doesn't end the call, because the outside task is probably still running. Past the deadline it asks an A2A agent to cancel and closes the call as `timed-out`.

```vail
// Polls one outside call that is still working, when its scheduled poll comes due. A transient failure
// (timeout, network, server error, busy or rate limit) keeps the call waiting. Past the deadline it asks an A2A
// agent to cancel the task (Direct Line has no cancel) and stops waiting. Once the call has an answer it is
// finished: audited and announced on the Answered event. Otherwise the next poll is scheduled.
package com.example.outside

STATELESS PROCEDURE OutsideAgents.pollCall(
    callId String REQUIRED DESCRIPTION "The OutsideAgentCall to poll."
): Object

var wanted = callId
var call = SELECT ONE FROM com.example.outside.OutsideAgentCall WHERE callId == wanted
var outcome = {callId: callId, state: "not-pending"}
if (call != null && (call.state == "submitted" || call.state == "working")) {
    var agentKey = call.agent
    var agent = SELECT ONE FROM com.example.outside.OutsideAgent WHERE name == agentKey
    var rest = agent.binding == "AGENT-API" || agent.binding == "DIRECT-LINE"
    var changes = {polls: call.polls + 1, updatedAt: now()}
    if (now() > call.deadline) {
        // Past the deadline: ask an A2A agent to stop, then stop waiting whatever it answers.
        var stopped = "not sent: the binding has no cancel"
        if (!rest) {
            var stop = com.example.outside.OutsideAgents.exchange(agent, "cancel", null, null, call.remoteContextId, call.remoteTaskId)
            stopped = "answered " + stop.state
        }
        changes.state = "timed-out"
        changes.errorKind = "deadline"
        changes.error = "No answer within " + agent.maxWaitSeconds + " seconds. Cancel request " + stopped + "."
    } else {
        var answer = null
        if (rest) {
            answer = com.example.outside.OutsideAgents.restExchange(agent, "get", null, null, call.remoteContextId, call.remoteTaskId, call.cursor, call.reply)
        } else {
            answer = com.example.outside.OutsideAgents.exchange(agent, "get", null, null, call.remoteContextId, call.remoteTaskId)
        }
        var transient = ["timeout", "network", "server", "busy", "rate-limited"]
        if (answer.state == "error" && transient.contains(answer.errorKind)) {
            // The task is probably still running; keep waiting until the deadline.
            changes.errorKind = answer.errorKind
            changes.error = "Last poll failed: " + answer.error
        } else {
            changes.state = answer.state
            changes.reply = answer.reply
            changes.question = answer.question
            changes.result = answer.data
            changes.errorKind = answer.errorKind
            changes.error = answer.error
            changes.httpStatus = answer.httpStatus
            if (rest) {
                changes.cursor = answer.cursor
            }
        }
    }
    UPDATE com.example.outside.OutsideAgentCall(changes) WHERE callId == wanted
    var updated = SELECT ONE FROM com.example.outside.OutsideAgentCall WHERE callId == wanted
    if (updated.state == "submitted" || updated.state == "working") {
        var every = agent.pollSeconds
        if (every == null) {
            every = 10
        }
        PUBLISH {callId: callId} TO SERVICE EVENT "com.example.outside.OutsideAgents/PollCall" SCHEDULE {interval: every * 1000}
    } else {
        com.example.outside.OutsideAgents.finish(updated)
    }
    outcome = {callId: callId, state: updated.state, polls: updated.polls}
}
return outcome
```

`finish` writes the audit record and publishes `Answered`. It records the ids and the outcome, not the reply text, following the audit trail recipe's rule.

```vail
// Closes the books on an outside call that has an answer (final, a question, or an error): writes one native
// audit record tagged with the caller's own A2A contextId and taskId, the same tags the agent audit trail
// recipe uses, and publishes the Answered event for whoever is waiting on the result. The audit record holds
// the ids and the outcome, not the reply text; the reply stays in OutsideAgentCall.
package com.example.outside

STATELESS PROCEDURE OutsideAgents.finish(
    call Object REQUIRED DESCRIPTION "The OutsideAgentCall row."
): Object

var detail = {callId: call.callId, agent: call.agent, binding: call.binding, remoteTaskId: call.remoteTaskId, remoteContextId: call.remoteContextId, errorKind: call.errorKind, httpStatus: call.httpStatus, polls: call.polls}
var audit = {
    entity: {resource: "services", resourceId: "com.example.outside.OutsideAgents"},
    op: "agent.outside",
    message: "Outside agent " + call.agent + ": " + call.state + " (remote task " + call.remoteTaskId + ", context " + call.localContextId + ")",
    ars_properties: {kind: "outside-agent", decision: call.state, contextId: call.localContextId, taskId: call.localTaskId, user: Context.username(), detail: detail, idSource: "parameters"}
}
INSERT audits(audit)
var answered = {callId: call.callId, agent: call.agent, state: call.state, reply: call.reply, question: call.question, data: call.result, remoteTaskId: call.remoteTaskId, remoteContextId: call.remoteContextId, localContextId: call.localContextId, localTaskId: call.localTaskId, errorKind: call.errorKind, error: call.error}
PUBLISH answered TO SERVICE EVENT "com.example.outside.OutsideAgents/Answered"
return answered
```

The rule is named `<service>.<event type>`, and its `package` line is the service name. **Save it twice**: the first save fails (see the gotchas).

```vail
// Runs the scheduled poll of an outside agent's task that is still working.
package com.example.outside.OutsideAgents

RULE PollCall
WHEN EVENT OCCURS ON "/services/com.example.outside.OutsideAgents/PollCall" AS due

com.example.outside.OutsideAgents.pollCall(due.value.callId)
```

Read the rule and the service back after saving; neither should show `vailErrors`.

### 7. Getting the answer back where it belongs

**The audit trail.** Pass your own `localContextId` and `localTaskId` to `ask`. The record `finish` writes has the same `ars_properties` tags as the [agent audit trail recipe](agent-audit-trail.md) (`kind`, `decision`, `contextId`, `taskId`, `user`, `detail`), so `AuditTrail.forRequest(contextId)` returns the outside call with the rest of the conversation. The outside agent's own ids are in `detail`, so its administrators can find the same exchange on their side. Query `OutsideAgentCall` by `localContextId` for the replies themselves.

**From a Vantiq agent's skill.** Wrap the outside agent in a skill, as in the event-to-agent bridge recipe's proxy agent. The skill reads its task's ids, calls `ask`, and turns the outside agent's question into its own `requestUserInput`, so the question reaches the person who started the request, however many agents sit in between.

```vail
// Asks the ServiceNow service desk agent to act on an operational problem and returns its answer. Dispatch to
// this skill when a request needs the IT service desk: opening, updating or checking an incident or a request.
// Input: the request in plain language. Returns: the service desk's answer as a String.
package com.example.outside

STATELESS PROCEDURE ServiceDeskProxy.askServiceDesk(
    request String REQUIRED DESCRIPTION "The request, in plain language, with every detail the user gave."
): String

var contextId = null
var taskId = null
try {
    var task = io.vantiq.ai.Agent.getCurrentTask()
    contextId = task.contextId
    taskId = task.id
} catch (noTask) {
    log.debug("askServiceDesk called outside an A2A task")
}
var answer = com.example.outside.OutsideAgents.ask("servicenow.itsm", request, null, null, null, contextId, taskId)
// The outside agent's question becomes this agent's question to its own caller.
if (answer.state == "input-required") {
    var reply = io.vantiq.ai.Agent.requestUserInput(answer.question)
    answer = com.example.outside.OutsideAgents.ask("servicenow.itsm", reply.toString(), null, answer.remoteContextId, answer.remoteTaskId, contextId, taskId)
}
var said = "The service desk's task is " + answer.state + "."
if (answer.reply != null) {
    said = said + " " + answer.reply
} else if (answer.error != null) {
    said = said + " " + answer.error
}
return said
```

A skill waits for its answer, so give such an agent `blocking: true` and a source timeout long enough for it. If the outside task can take minutes, don't call it from a skill: start it from an event (below) and let `Answered` carry the result.

**Into a collaboration, or anything event-driven.** Subscribe to `Answered`: a rule, or a Visual Event Handler whose EventStream reads `com.example.outside.OutsideAgents` / `Answered`. In a collaboration, put the id you track (an alert id, a work order) in `data` when you call `ask` and in your own records, find the active collaboration by that entity with EstablishCollaboration, and store the answer with Assign. For a call that was polled, this is the only way the answer arrives, because `ask` returned before the outside agent finished.

### 8. Timeouts, errors and retries

| `state` / `errorKind` | Meaning | What to do |
|---|---|---|
| `completed` | The outside agent finished. `reply` and `data` hold its answer. | Use it. |
| `input-required` (A2A) | The agent asks a question; `question` holds it. | Answer with `ask(agent, answer, null, remoteContextId, remoteTaskId, ...)`. |
| `auth-required` (A2A) | The agent needs credentials it won't take from this caller. | A person has to act on the vendor side. |
| `handed-off` | The agent passed the conversation to a person. | Tell your user; nothing more will come back on this call. |
| `failed`, `rejected`, `canceled` | The agent ended the task. `reply` may say why. | Don't retry blindly; read the reason. |
| `working` | Still running. | Wait for `Answered`; the scheduler polls. |
| `timed-out` / `deadline` | No answer within `maxWaitSeconds`. An A2A agent was asked to cancel. | Raise `maxWaitSeconds`, or treat it as failed. |
| `error` / `timeout` | One HTTP exchange took longer than the source's `requestTimeout`. | **The outcome is unknown:** the outside agent may have done the work. Don't resend; check on the vendor side, or use `blocking: false` so a task id comes back at once. |
| `error` / `auth` | HTTP 401 or 403. | Check the Secret and the vendor's grants. After changing a Secret, re-save the source. |
| `error` / `not-found` | HTTP 404: wrong URL, agent id or task id. | Check the source URI and the registry. |
| `error` / `busy`, `rate-limited` | HTTP 423 (Agent API: the session is already handling a request) or 429. | Retry later. Polling retries on its own until the deadline. |
| `error` / `server`, `network` | HTTP 5xx, or a connection failure. | Retry later. Polling retries on its own. |
| `error` / `request` | Another 4xx. The agent refused the request as sent. | Read `error`, which includes the response body. |
| `error` / `protocol` | A JSON-RPC error object (it arrives with HTTP 200), or an answer that is neither a Task nor a Message. | Read `error`; JSON-RPC -32001 is "task not found". |
| `error` / `internal` | A fault in our code or data, not the agent's. | Read `error`. |

There are no automatic retries on send: an A2A `message/send` or an Agent API message isn't safe to repeat, because the agent may act twice.

### 9. Test without a vendor account

No vendor accounts were available, so the client was tested against a **stand-in agent built from plain Vantiq procedures** and called over public HTTPS like any outside endpoint. That needs no model and no GenAI flow, and every case is repeatable.

The trick: any procedure can be called as `POST https://<server>/api/v1/resources/procedures/<procedure>` with a Vantiq access token, and the JSON body's properties become its parameters. A procedure with parameters `jsonrpc`, `id`, `method` and `params` is therefore a JSON-RPC endpoint, and one with `message`, `configuration` and `metadata` takes an A2A 1.0 `message:send` body. Point a REMOTE source at it, authenticated with an access-token Secret, and register it in `OutsideAgent`. For the Agent API, point `settings.sessionsPath` and `messagesPath` at a procedure whose parameters are the Agent API's body fields. Direct Line's GET polling can't be imitated this way.

The stand-in chose its behaviour by keyword in the request:

| Request contains | Stand-in answers | Expect from `ask` |
|---|---|---|
| (anything else) | `completed`, with a case id in a data artifact | `completed`, `reply`, `data` |
| `refund` | `input-required`: "Which order number...?" | `input-required`; answering with the `remoteTaskId` gives `completed` |
| `long` | `working`, then `completed` on the second `tasks/get` | `working`; the log shows `completed` with `polls: 2` |
| `fail` | `failed` with a reason | `failed` |
| `crash` | An exception, so HTTP 400 | `error` / `request`, `httpStatus: 400` |
| `slow` | Answers after about 8 seconds | `error` / `timeout` with a 5-second `requestTimeout` |
| An unknown `taskId` | JSON-RPC error -32001 | `error` / `protocol` |

## Gotchas you found

| # | Gotcha | What to do |
|---|---|---|
| new | **`String.replace()` reads its first argument as a regular expression.** `path.replace("{sessionId}", id)` throws "Illegal repetition near index 1". | Use placeholders without regex characters (`:sessionId`), or escape them. |
| new | **An event type's handler rule fails on its first save** with `io.vantiq.rulemgr.vail.service.eventType.invalid.direction` ("does not have the expected direction (OUTBOUND)"), although the event type is INBOUND and the rule is its implementing resource. | Save the rule again. The second save binds it (`boundService` is set) and the error clears. |
| new | A REMOTE source throws on HTTP status 400 and above. The status code is in the exception's `params[3]` and the response body in its message. Timeouts throw "The request to source ... timed out and was canceled." | Catch around every `SELECT FROM SOURCE` and classify (step 4). |
| new | JSON-RPC errors come back with HTTP 200, so no exception is raised. | Check `response.error` before `response.result`. |
| new | A timeout on send leaves the outside agent's work in an unknown state. | Don't resend. Use `blocking: false` for slow agents, so the task id comes back before any timeout. |
| new | Direct Line echoes your own message back in the activity list, has no end-of-turn marker, and only acknowledges a post. | Filter on `replyToId`, skip `from.id` equal to yours, and end the turn on `inputHint: "acceptingInput"` or a quiet poll. |
| new | The Agent API needs `sequenceId` to go up by one per message in a session, and answers HTTP 423 to a second request while one is running. | The client keeps the last `sequenceId` in `cursor`. Don't call one session in parallel. |
| B19, B22 | Vantiq's own A2A endpoint accepts only the older message shape and needs `metadata` on data parts. Not rechecked on this build. | When the outside agent is another Vantiq server, register it as `HTTP+JSON` with `protocolVersion: "0.3"`. |
| docs | A REMOTE source resolves its Secret when the source is activated. | After changing a Secret's value, re-save or restart the source. |
| docs | `delete` with a `qual` fails for rules (`io.vantiq.resource.not.found`). | Delete rules by name. |

## Verify

Run on 2026-11-15, about 19:51 to 20:06 UTC, in `AssetReusability_Test2` (build `11bf5b9`). The code above was deployed under the scratch package `com.vantiq.accel.recipe.outsideagent`. The stand-in and the caller were both in Test2: the only access-token Secret available for a stand-in is a Test2 token, and creating a new one would mean handling a token value. Each call still left Vantiq over public HTTPS and came back in with a bearer token taken from that Secret, which was referenced by name and never read.

| # | What ran | Result |
|---|---|---|
| 1 | Saved the types, sources, service, procedures and rule in order | No `vailErrors` on any procedure. The rule failed its first save (gotcha) and bound on the second. The service's `implementation.resource.not.found` cleared once the rule existed. |
| 2 | `ask` to the JSON-RPC 0.3 stand-in, with a data part and local ids | `completed`, the reply and the case data artifact. Audit record tagged with the local `contextId` and `taskId` and the remote ids in `detail`. |
| 3 | The same through a source with no credential | `error` / `auth`, `httpStatus: 401`, "Authentication failed". |
| 4 | `refund`, then the answer `A-1042` with the returned `remoteTaskId` | `input-required` with the question, then `completed` on the same remote task with the credit note. |
| 5 | `long` | `working` at once. Polled by the scheduled `PollCall` event at 5 and 10 seconds; `completed`, `polls: 2`. |
| 6 | `fail` and `crash` | `failed` with the agent's reason; `error` / `request`, `httpStatus: 400` with the response body. |
| 7 | `ask` to the A2A 1.0 HTTP+JSON stand-in, which rejects any part with `kind` | `completed` with the data artifact, so the 1.0 message shape was right. |
| 8 | An answer to an unknown task id | `error` / `protocol`, "JSON-RPC error -32001: Task not found". |
| 9 | `slow` (stand-in takes about 8 seconds) with a 5-second `requestTimeout` | `error` / `timeout` after 5 seconds. |
| 10 | `long` with `maxWaitSeconds: 3` | The first poll was past the deadline. `tasks/cancel` answered `canceled`, and the call closed as `timed-out`. |
| 11 | A test rule subscribed to `Answered` | It received every answer published after it was saved (8), with the local and remote ids. |
| 12 | Agent API stand-in: a message with data, then a second message in the same session asking for a person | `sequenceId` 1, then 2. Data appended as JSON. The `Escalation` entry gave `handed-off`. The first attempt failed with the regex gotcha; fixed and rerun. |
| 13 | The real vendor endpoints, with no credential and a made-up agent id | `api.salesforce.com/einstein/ai-agent/v1/agents/<id>/sessions`: HTTP 404 with an empty body (`not-found`; it doesn't say whether the token or the id is missing). `directline.botframework.com/v3/directline/conversations`: HTTP 403 "Missing token or secret" (`auth`). |
| 14 | Cleanup | Deleted the two rules, two services, seven sources, four types and the 18 `outside-agent` audit records. A final query found nothing left in the package. |

Spend: no model calls, so $0.

**Unverified:**
- A real ServiceNow, Agentforce or Copilot Studio agent. Each needs an account and a credential in a Secret.
- The OAuth client-credentials sources in step 2. The platform's OAuth fetch wasn't run, and whether the OAuth source's `uri` should be the token endpoint itself or the server's base URL is untested.
- ServiceNow's API-key header and its asynchronous push-notification mode. This client polls instead.
- Direct Line end to end: posting, the `replyToId` match, the quiet-poll rule, `handoff.initiate` and `endOfConversation`. The parsing follows Microsoft's documented samples but never ran.
- The Agent API's `Failure` and `SessionEnded` entries (not confirmed in Salesforce's reference) and the `DELETE` that ends a session.
- The JSON-RPC 1.0 method names (`SendMessage` and the rest) and the HTTP+JSON `tasks/<id>` and `:cancel` paths against a real server.
- The proxy agent skill in step 7. Saving a new agent compiles GenAI dispatch flows, which failed on this server when the recipe was written (FINDINGS B24, fixed since on build `3aff8d0`), and the step hasn't been run since. The pattern of a skill forwarding over REMOTE was run in the event-to-agent bridge recipe on 2026-10-25.
- The collaboration wiring in step 7.
- B19 and B22 on this build.

## Migrating

There was no asset, so there's nothing to migrate. If you followed the [event-to-agent bridge recipe](event-to-agent-bridge.md), its steps 4 and 6 sent one A2A message to an outside agent without handling questions, long tasks or errors; move those calls to `ask` and keep the detection. When Vantiq's A2A procedures accept outside agents, replace `exchange` for A2A agents with the native call and keep the registry, log, audit and `Answered` event. The REST fallbacks stay until Salesforce and Microsoft accept A2A from a server caller.

## Limits on 1.45

- No native A2A client for agents outside Vantiq. This recipe is the workaround.
- A2A push notifications aren't received; long tasks are polled. ServiceNow recommends push for production.
- No streaming: the client waits for whole answers and polls. ServiceNow's A2A has no streaming either; Agentforce and Direct Line do.
- One HTTP exchange can't run longer than about two minutes, the platform's request limit. Use `blocking: false` and polling beyond that.
- The Direct Line secret gives access to that one agent with no user identity. Copilot Studio's per-user routes (A2A, MCP, the Agents SDK) need an Entra user signing in, which a server caller can't do.
- Polling holds no thread, but each poll is a scheduled event and a request to the vendor; keep `pollSeconds` at 5 seconds or more.

## Sources

- **Vantiq docs:**
  - VIA, through the `vantiq` MCP endpoint: `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/a2a.md`, `vantiq://via/agents/context/agent-invocation.md` and `agent-definition.md`, `vantiq://via/genaiflows/manifest.txt` (the component catalog), `vantiq://via/sources/context/REMOTE.txt` and `REMOTE-usage.txt` (OAuth, request documents, errors on status 400 and above), `vantiq://via/collaborations/context/common.txt`.
  - The product docs source, `Vantiq/docs`: `locale/en/md/dev/agents.md` ("Sending from A2A Clients", Tasks) and `rules.md` ("A2A", "Scheduled Events", "Iteration Is Not a Way to Wait"), as of the commit of 2026-11-12.
  - [Vantiq 1.45 release notes](https://test.vantiq.com/docs/system/releasenotes/index.html), the 1.43 to 1.45 sections.
- **[A2A protocol specification](https://a2a-protocol.org/latest/specification/):** bindings, methods, message and Task shapes.
- **ServiceNow:** [A2A protocol](https://www.servicenow.com/docs/r/intelligent-experiences/a2a-protocol.html), [Set up A2A](https://www.servicenow.com/docs/r/intelligent-experiences/set-up-google-a2a.html), [ServiceNow as the secondary agent](https://www.servicenow.com/docs/r/intelligent-experiences/a2a-secondary-agent.html), [MCP server setup](https://www.servicenow.com/docs/r/intelligent-experiences/configure-client-connect-server.html). ServiceNow employees' community articles, not product docs: [exposing agents over A2A](https://www.servicenow.com/community/ceg-ai-coe-articles/expose-servicenow-ai-agents-to-external-systems-with-google-a2a/ta-p/3525805), [A2A 1.0 update](https://www.servicenow.com/community/servicenow-otto-articles/update-google-a2a-1-0-specification-for-servicenow-otto-ai/ta-p/3610899), [MCP Server Console FAQ](https://www.servicenow.com/community/servicenow-otto-articles/mcp-server-console-faq/ta-p/3550125).
- **Salesforce:** [Agent API: get started](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-get-started.html), [examples](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-examples.html), [considerations](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-considerations.html), [troubleshooting](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-troubleshooting.html), [headless agents](https://developer.salesforce.com/docs/ai/agentforce/guide/headless.html), [hosted MCP servers and Agentforce](https://developer.salesforce.com/docs/platform/hosted-mcp-servers/guide/agentforce.html), [agentic integration patterns](https://architect.salesforce.com/docs/architect/fundamentals/guide/agentic-integration-patterns.html).
- **Microsoft:** [Copilot Studio MCP and A2A channels](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/publication-channels-mcp-agent-to-agent), [web channel security](https://learn.microsoft.com/en-us/microsoft-copilot-studio/configure-web-security), [connect to a custom app](https://learn.microsoft.com/en-us/microsoft-copilot-studio/publication-connect-bot-to-custom-application), [Direct Line performance testing](https://learn.microsoft.com/en-us/microsoft-copilot-studio/guidance/conversational-agents-performance-testing-direct-line) (`replyToId`, `role`), [generic handoff](https://learn.microsoft.com/en-us/microsoft-copilot-studio/configure-generic-handoff), [Direct Line: start a conversation](https://learn.microsoft.com/en-us/azure/bot-service/rest-api/bot-framework-rest-direct-line-3-0-start-conversation), [send an activity](https://learn.microsoft.com/en-us/azure/bot-service/rest-api/bot-framework-rest-direct-line-3-0-send-activity), [receive activities](https://learn.microsoft.com/en-us/azure/bot-service/rest-api/bot-framework-rest-direct-line-3-0-receive-activities), [Agents SDK client](https://learn.microsoft.com/en-us/microsoft-copilot-studio/publication-integrate-web-or-native-app-m365-agents-sdk), [quotas](https://learn.microsoft.com/en-us/microsoft-copilot-studio/requirements-quotas).
- **Live checks:** the [Verify](#verify) section of this recipe; `docs/FINDINGS-1.45.md` (B19, B22, B24).
