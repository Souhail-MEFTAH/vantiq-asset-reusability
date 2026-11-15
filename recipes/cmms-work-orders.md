# CMMS work orders

Turn an alert into one maintenance work order in IBM Maximo Manage or SAP S/4HANA Plant Maintenance. Repeat alerts for the same problem don't open a second one, and the write is governed by your MCP tool policy.

Two routes, both built from native Vantiq 1.45 parts:

1. **MCP.** The CMMS, or a gateway in front of it, offers MCP tools. The write goes through the MCP tool policy's generated `<alias>_askWrites` procedure and its write gate.
2. **REST.** A REMOTE source calls the vendor's REST or OData API from VAIL, with a field mapping per vendor and no LLM.

## Replaces

**CMMS action packs** (Maximo, SAP), an asset idea that was never built. The 2026-10-24 out-of-the-box audit (`research_notes/OOTB audit/operations_industrial.md`, section 6) found it to be native parts wired together:

- REMOTE sources, with on-demand OAuth tokens and `@secrets(...)`;
- the GenAI Tool component, with `mcpTools` and an `authorizer` for tools that change state;
- the Camel connector, which runs arbitrary routes (`camel-olingo4` reaches SAP OData).

What the audit found missing was per-vendor know-how: the work-order field mapping, Maximo's API-key and OSLC conventions, and SAP's CSRF-token and OData conventions. This recipe adds that know-how, plus two things the audit asked for:

- an idempotency key, so one problem opens one work order;
- the write under the MCP tool policy (`com.vantiq.accel.mcpclient.ClientKit` 0.2.0), so only an explicit write path can create work orders.

SAP comes from the OT and SAP work that was handed off (audit section 8: "write a REMOTE OData how-to").

## What you need

- **Vantiq 1.45.**
- **An alert** with an asset id, a condition and a severity. For example, from a Visual Event Handler's Threshold or Dwell activity, or from the `PumpAITroubleshooting` sample's `IssueDetection` service.
- **For the MCP route:**
  - An MCP server for your CMMS. Neither IBM nor SAP publishes one: Maximo has community MCP servers, and SAP is reached through gateways such as the SAP Integration Suite (audit sections 6 and 8). If you build your own gateway, step 4 shows the tool contract to give it.
  - The MCP tool policy kit, `com.vantiq.accel.mcpclient.ClientKit` 0.2.0, installed. Its generated `askWrites` flows use AI Foundation's `com.vantiq.accel.ai.Generative`, or whatever its `askLlm` setting names.
  - A Secret holding the MCP server's token. Paste only the token string.
- **For the REST route:**
  - Network access from the Vantiq server to the CMMS API.
  - **Maximo Manage:** an API key, held in a Secret.
  - **SAP S/4HANA:** a user, or an OAuth client, allowed to create maintenance notifications through `API_MAINTNOTIFICATION`. Hold its password or client secret in a Secret.
- **Profiles:** a developer of the namespace, to create the sources, the service and the registration.

## Steps

The examples use the package `com.example.cmms` and a service `com.example.cmms.AlertToWorkOrder`. Replace both with your own. Add an interface entry for each public procedure.

### 1. The alert and its idempotency key

Every route uses the same alert shape: `{assetId, condition, severity, detail}`, with `severity` from 1 (highest) to 5. Derive a key from the asset and the condition, so that every repeat of the same problem carries the same key:

```js
// Returns the idempotency key for an alert: the same asset and condition always give the same key,
// so a repeated alert finds the work order the first one opened. 20 characters, which fits SAP's
// MaintNotifExtReferenceNumber and Maximo's externalrefid.
package com.example.cmms

STATELESS PROCEDURE AlertToWorkOrder.workOrderKey(
    assetId String REQUIRED DESCRIPTION "Asset or equipment id, for example PUMP-101.",
    condition String REQUIRED DESCRIPTION "What the alert detected, for example HIGH_VIBRATION."
): String

var digest = Encode.base64(Hash.sha256(assetId.trim().toUpperCase() + "|" + condition.trim().toUpperCase()))
var alnum = digest.replace("[^A-Za-z0-9]", "").toUpperCase()
var key = "VQ" + alnum.substring(0, 18)
return key
```

Each route stores the key on the work order and looks it up before creating. A work order is found only while it's open, so the same problem after a repair opens a new one.

- **Keep the key at 20 characters or fewer.** SAP's `MaintNotifExtReferenceNumber` is limited to 20.
- **Choose the condition granularity on purpose.** `HIGH_VIBRATION` on `PUMP-101` is one work order however often it fires. Add a shift or a date to the condition if you want one per day.

## Route 1: MCP

### 2. Register the CMMS's MCP server under your tool policy

```js
var r = com.vantiq.accel.mcpclient.ClientKit.registerServer(
    alias: "maximo",
    url: "https://<your MCP gateway>/mcp",
    tokenSecret: "MaximoMcpToken",
    allowedTools: ["findOpenWorkOrder", "createWorkOrder"],
    writeTools: ["createWorkOrder"],
    description: "Maximo work orders through our MCP gateway")
// r.verification.ok: the server answered; r.generated lists com.vantiq.accel.mcpclient.McpServers.maximo_*
```

- `allowedTools` keeps every other tool on the server away from the LLM.
- `writeTools` marks the create as a write, so only `maximo_askWrites` and `ClientKit.authorizeWriteTool` let it run. A server that annotates the tool with `readOnlyHint: false` gets the same treatment automatically.
- The kit generates seven procedures, `com.vantiq.accel.mcpclient.McpServers.maximo_*`, with the token reference in their saved configuration. A runtime config override can't carry `@secrets` (FINDINGS B17). Change the registration with `registerServer` and the procedures are rewritten; their callers pick up the change without being saved again.
- To approve each write yourself, for example by asking a planner first, set the kit's `writeApprovalProcedure` setting (see the kit README).

### 3. Raise the work order through `askWrites`

```js
// Turns an alert into a CMMS work order through the CMMS's MCP tools, under the MCP tool policy:
// the generated <alias>_askWrites flow lets the LLM call createWorkOrder only because the policy
// marks it as a write and this call uses the write flow. The prompt makes the LLM look for an open
// work order with the alert's key first, and the key is passed to createWorkOrder as externalRef.
package com.example.cmms

STATELESS PROCEDURE AlertToWorkOrder.raiseViaMcp(
    alert Object REQUIRED DESCRIPTION "{assetId, condition, severity (1 highest to 5), detail}."
): Object

var key = AlertToWorkOrder.workOrderKey(alert.assetId, alert.condition)
var priority = 3
if (alert.severity != null) {
    priority = alert.severity
}
var title = alert.condition + " on " + alert.assetId
if (title.length() > 40) {
    title = title.substring(0, 40)
}
var question = "An alert needs a maintenance work order.\n" +
    "Asset: " + alert.assetId + "\nCondition: " + alert.condition + "\nDetail: " + alert.detail + "\n" +
    "Idempotency key: " + key + "\n\n" +
    "1. Call findOpenWorkOrder with assetId " + alert.assetId + " and externalRef " + key + ".\n" +
    "2. If it found an open work order, do not create another one.\n" +
    "3. Otherwise call createWorkOrder once with assetId " + alert.assetId + ", title \"" + title + "\", description \"" + alert.detail + "\", priority " + priority + " and externalRef " + key + ".\n" +
    "Reply with JSON only, no other text: {\"workOrderId\": \"<id>\", \"created\": true or false}."
var answer = com.vantiq.accel.mcpclient.McpServers.maximo_askWrites(
    input: {question: question}, config: {max_tokens: 150, temperature: 0})

// The answer should be the JSON object; tolerate code fences or extra words around it.
var parsed = null
var start = answer.indexOf("{")
var end = answer.lastIndexOf("}")
if (start >= 0 && end > start) {
    try {
        parsed = parse(answer.substring(start, end + 1))
    } catch (parseError) {
        parsed = null
    }
}
var result = {key: key, workOrderId: null, created: null, answer: answer}
if (parsed != null) {
    result.workOrderId = parsed.workOrderId
    result.created = parsed.created
}
return result
```

- **Use `<alias>_askWrites`, never `<alias>_ask`, for the create.** The read-only flow's authorizer denies `createWorkOrder`, and the denial stops the whole flow with "The Tool createWorkOrder has not been authorized to execute" (C3). That was checked: no work order was created.
- **Spell out the steps.** Vantiq has no component that calls one MCP tool without an LLM (audit, section 2). The prompt is what makes the model look up before it creates. Step 4 adds a second guard at the CMMS end.
- **Each alert costs two or three LLM calls:** look up, create, then answer. A repeat costs two: look up, then answer.
- **Call it from your alert path.** For example, call it from a Procedure activity in the VEH that raises the alert, or from the procedure the `IssueDetection` service calls.

### 4. Make the create idempotent at the CMMS end

If you run the MCP gateway yourself, make `createWorkOrder` return the open work order that already carries the same `externalRef`, instead of creating a second one. Then a model that skips the lookup still can't duplicate. This is the contract the test used, as a Vantiq service exposed through the MCP Server Kit. The type `com.example.cmms.MockWorkOrder` holds the work orders:

```js
// Creates a maintenance work order in the mock CMMS. Idempotent on externalRef: when an open work
// order already carries that externalRef, it is returned with created: false instead of a new one.
package com.example.cmms

STATELESS PROCEDURE MockCmms.createWorkOrder(
    assetId String REQUIRED DESCRIPTION "Asset or equipment id the work is for, for example PUMP-101.",
    title String REQUIRED DESCRIPTION "Short title of the work, at most 40 characters.",
    externalRef String REQUIRED DESCRIPTION "The caller's idempotency key for this alert. A second call with the same key returns the open work order instead of creating one.",
    description String DESCRIPTION "Longer description of the problem.",
    priority Integer DEFAULT 3 DESCRIPTION "1 (highest) to 5 (lowest)."
): Object

var key = externalRef
var existing = SELECT ONE FROM com.example.cmms.MockWorkOrder WHERE externalRef == key AND status == "OPEN"
var result = null
if (existing != null) {
    result = {workOrderId: existing.workOrderId, status: existing.status, created: false}
} else {
    var shortTitle = title
    if (shortTitle.length() > 40) {
        shortTitle = shortTitle.substring(0, 40)
    }
    var p = priority
    if (p == null) {
        p = 3
    }
    var wo = {
        workOrderId: "WO-" + uuid().substring(0, 8).toUpperCase(),
        assetId: assetId, title: shortTitle, description: description,
        priority: p, status: "OPEN", externalRef: key, createdAt: now()
    }
    INSERT com.example.cmms.MockWorkOrder(wo)
    result = {workOrderId: wo.workOrderId, status: wo.status, created: true}
}
return result
```

`findOpenWorkOrder(assetId, externalRef)` returns `{found, workOrder}` from the same type. In a real gateway, the create looks up `externalrefid` in Maximo or `MaintNotifExtReferenceNumber` in SAP first, as steps 8 and 9 do. Expose both tools with annotations, so the tool policy and MCP clients know which one writes:

```js
com.vantiq.accel.mcp.ServerKit.exposeService(serviceName: "com.example.cmms.MockCmms",
    toolNaming: "short",
    annotations: {
        createWorkOrder: {title: "Create a maintenance work order", readOnlyHint: false, destructiveHint: false, idempotentHint: true},
        findOpenWorkOrder: {title: "Find the open work order for an asset", readOnlyHint: true, idempotentHint: true}})
```

A type that an MCP tool writes needs `"userAccessLevel": "ars_readWrite"` when the server's token has only the `user` profile. New types default to read-only for `user` (N17).

## Route 2: REST

### 5. The REMOTE sources

**Maximo Manage.** IBM recommends sending the API key in an `apikey` header rather than as a query parameter. IBM's guide shows the object structures under both `.../oslc/os/` and `.../api/os/`, depending on how authentication is set up; use the one your instance serves. End the URI with `/`, so `path` values append to it (REMOTE path resolution):

```json
{
  "name": "com.example.cmms.Maximo",
  "type": "REMOTE",
  "active": true,
  "config": {
    "uri": "https://<maximo host>/maximo/api/os/",
    "requestDefaults": {
      "headers": {"apikey": "@secrets(MaximoApiKey)"},
      "requestTimeout": "30 seconds"
    }
  }
}
```

**SAP S/4HANA.** The OData service path is `/sap/opu/odata/sap/API_MAINTNOTIFICATION`. With an OAuth client (client-credentials grant), let the source fetch tokens on demand through a second REMOTE source for the authorization server:

```json
{
  "name": "com.example.cmms.SapPm",
  "type": "REMOTE",
  "active": true,
  "config": {
    "uri": "https://<s4 host>/sap/opu/odata/sap/API_MAINTNOTIFICATION/",
    "oauthSourceName": "com.example.cmms.SapOAuth",
    "oauthGrantType": "client_credentials",
    "oauthClientId": "<client id>",
    "oauthClientSecret": "@secrets(SapPmClientSecret)",
    "requestDefaults": {"requestTimeout": "30 seconds"}
  }
}
```

```json
{"name": "com.example.cmms.SapOAuth", "type": "REMOTE", "active": true,
 "config": {"uri": "https://<your token endpoint>"}}
```

For a system with basic authentication, use `"username": "<user>", "password": "/system.secrets/SapPmPassword", "passwordType": "secret"` instead of the `oauth*` properties. Which one applies depends on how your SAP system exposes the API.

### 6. Field mapping: Maximo Manage (`mxapiwodetail`)

| Alert | Maximo attribute | Notes |
|---|---|---|
| `assetId` | `assetnum` | Must exist at `siteid`. |
| your site | `siteid` | Required with `assetnum`. |
| `condition` + `assetId` | `description` | The work order's short description. |
| `detail` | `description_longdescription` | The long description. |
| `severity` | `wopriority` | Map your scale to the site's priorities. |
| your work type | `worktype` | For example corrective maintenance; site-specific. |
| key (step 1) | `externalrefid` | The idempotency key, and the lookup filter. |
| (returned) | `wonum`, `status` | Request them with the `properties` header. |

IBM's public pages show `wonum`, `status`, `description`, `assetnum` and `siteid`. Before relying on the other attributes, confirm them in your instance's schema with IBM's documented route, `GET .../oslc/jsonschemas/mxapiwodetail`.

```js
// Maps an alert to a Maximo Manage work-order create request on the mxapiwodetail object structure.
// site holds your Maximo site and work type. Returns the request document parts for the REMOTE call.
package com.example.cmms

STATELESS PROCEDURE AlertToWorkOrder.mapToMaximo(
    alert Object REQUIRED DESCRIPTION "{assetId, condition, severity, detail}.",
    key String REQUIRED DESCRIPTION "The alert's idempotency key from workOrderKey.",
    site Object REQUIRED DESCRIPTION "{siteid, worktype}, for example {siteid: \"BEDFORD\", worktype: \"CM\"}."
): Object

var priority = 3
if (alert.severity != null) {
    priority = alert.severity
}
var body = {
    siteid: site.siteid,
    assetnum: alert.assetId,
    description: alert.condition + " on " + alert.assetId,
    description_longdescription: alert.detail,
    worktype: site.worktype,
    wopriority: priority,
    externalrefid: key
}
var request = {
    path: "mxapiwodetail",
    query: {lean: "1"},
    headers: {properties: "wonum,status,externalrefid"},
    body: body
}
return request
```

### 7. Field mapping: SAP Plant Maintenance (maintenance notification)

The alert becomes a maintenance notification, entity set `MaintenanceNotification`, which planners then turn into a maintenance order. Orders have their own service, `API_MAINTENANCEORDER`, if you'd rather create the order directly (not covered here).

| Alert | SAP property | Limit | Notes |
|---|---|---|---|
| `condition` + `assetId` | `NotificationText` | 40 | The short text. |
| your notification type | `NotificationType` | 2 | For example `M2`. Use your system's type. |
| `assetId` | `TechnicalObject` | 40 | The equipment, or a functional location. |
| `severity` | `MaintPriority` | 1 | Map your scale to the priorities of the notification type. |
| `detail` | `MaintNotifLongTextForEdit` | 1333 | The long text. |
| key (step 1) | `MaintNotifExtReferenceNumber` | 20 | The idempotency key, and the lookup filter. |
| your plant | `MaintenancePlanningPlant` | | The maintenance planning plant. |
| (returned) | `MaintenanceNotification` | | The new notification's number. |

The property names and limits come from SAP's Cloud SDK for the `API_MAINTNOTIFICATION` service. Check them against your system's `$metadata`.

```js
// Maps an alert to an SAP S/4HANA maintenance notification (API_MAINTNOTIFICATION, entity set
// MaintenanceNotification). plant holds your notification type and planning plant. Lengths are cut
// to the API's limits: NotificationText and TechnicalObject 40, MaintNotifLongTextForEdit 1333,
// MaintPriority 1 character.
package com.example.cmms

STATELESS PROCEDURE AlertToWorkOrder.mapToSap(
    alert Object REQUIRED DESCRIPTION "{assetId, condition, severity, detail}.",
    key String REQUIRED DESCRIPTION "The alert's idempotency key from workOrderKey (at most 20 characters).",
    plant Object REQUIRED DESCRIPTION "{notificationType, planningPlant}, for example {notificationType: \"M2\", planningPlant: \"1010\"}."
): Object

var text = alert.condition + " on " + alert.assetId
if (text.length() > 40) {
    text = text.substring(0, 40).trim()
}
var techObject = alert.assetId
if (techObject.length() > 40) {
    techObject = techObject.substring(0, 40)
}
var longText = ""
if (alert.detail != null) {
    longText = alert.detail
}
if (longText.length() > 1333) {
    longText = longText.substring(0, 1333)
}
var priority = "3"
if (alert.severity != null) {
    priority = ("" + alert.severity).substring(0, 1)
}
var body = {
    NotificationText: text,
    NotificationType: plant.notificationType,
    TechnicalObject: techObject,
    MaintPriority: priority,
    MaintNotifLongTextForEdit: longText,
    MaintNotifExtReferenceNumber: key,
    MaintenancePlanningPlant: plant.planningPlant
}
var request = {path: "MaintenanceNotification", body: body}
return request
```

### 8. Raise in Maximo

```js
// Turns an alert into a Maximo Manage work order over REST, without an LLM: it looks for an open work
// order carrying the alert's key in externalrefid, and creates one only when there is none.
package com.example.cmms

STATELESS PROCEDURE AlertToWorkOrder.raiseInMaximo(
    alert Object REQUIRED DESCRIPTION "{assetId, condition, severity, detail}."
): Object

var site = {siteid: "BEDFORD", worktype: "CM"}
var closed = ["CLOSE", "CAN", "COMP"]
var key = AlertToWorkOrder.workOrderKey(alert.assetId, alert.condition)

// 1. Look for an open work order with this key.
var found = SELECT ONE FROM SOURCE com.example.cmms.Maximo WITH
    method = "GET", path = "mxapiwodetail",
    query = {lean: "1", "oslc.where": "externalrefid=\"" + key + "\"", "oslc.select": "wonum,status,externalrefid"}
var open = null
if (found != null) {
    if (found.member != null) {
        for (w in found.member) {
            if (!closed.includes(w.status)) {
                open = w
            }
        }
    }
}

// 2. Create one only when none is open.
var result = null
if (open != null) {
    result = {key: key, created: false, wonum: open.wonum, status: open.status}
} else {
    var req = AlertToWorkOrder.mapToMaximo(alert, key, site)
    var created = SELECT ONE FROM SOURCE com.example.cmms.Maximo WITH
        method = "POST", path = req.path, query = req.query, headers = req.headers, body = req.body
    result = {key: key, created: true, wonum: created.wonum, status: created.status}
}
return result
```

- Use `SELECT ... WITH method = "POST"` to create. `PUBLISH` to a REMOTE source is fire-and-forget, so you wouldn't get the new `wonum` back.
- `CLOSE`, `CAN` and `COMP` are the statuses treated as closed here. Use your site's own values.
- String values in `oslc.where` take double quotes, for example `externalrefid="VQ..."` (IBM's filtering guide).

### 9. Raise in SAP

SAP Gateway rejects a modifying request without a CSRF token: HTTP 403, "CSRF token validation failed". Fetch a token with `X-CSRF-Token: Fetch` on a GET, and send it back on the POST with the session cookies. The lookup GET and the token fetch can be one request:

```js
// Turns an alert into an SAP S/4HANA maintenance notification over OData, without an LLM. One GET
// both looks for a notification carrying the alert's key and fetches the CSRF token; the POST sends
// the token back with the session cookies, as SAP Gateway requires for modifying requests.
package com.example.cmms

STATELESS PROCEDURE AlertToWorkOrder.raiseInSap(
    alert Object REQUIRED DESCRIPTION "{assetId, condition, severity, detail}."
): Object

var plant = {notificationType: "M2", planningPlant: "1010"}
var key = AlertToWorkOrder.workOrderKey(alert.assetId, alert.condition)

// 1. Look up by key, and fetch a CSRF token in the same request.
var lookup = SELECT ONE FROM SOURCE com.example.cmms.SapPm WITH
    method = "GET", path = "MaintenanceNotification",
    query = {"$filter": "MaintNotifExtReferenceNumber eq '" + key + "'", "$select": "MaintenanceNotification,NotifProcessingPhase", "$format": "json"},
    headers = {"X-CSRF-Token": "Fetch", Accept: "application/json"},
    asFullResponse = true
var token = null
for (h in lookup.headers.keySet()) {
    if (h.toLowerCase() == "x-csrf-token") {
        token = lookup.headers[h]
    }
}
if (typeOf(token) == "List") {
    token = token[0]
}
var cookieParts = []
if (lookup.cookies != null) {
    for (c in lookup.cookies.keySet()) {
        var cv = lookup.cookies[c]
        if (typeOf(cv) == "Object") {
            cv = cv.value
        }
        cookieParts.push(c + "=" + cv)
    }
}

// Processing phases 4 (completed) and 5 (deletion flag) count as closed.
var open = null
if (lookup.body != null && lookup.body.d != null && lookup.body.d.results != null) {
    for (n in lookup.body.d.results) {
        if (n.NotifProcessingPhase != "4" && n.NotifProcessingPhase != "5") {
            open = n
        }
    }
}

// 2. Create one only when none is open.
var result = null
if (open != null) {
    result = {key: key, created: false, notification: open.MaintenanceNotification}
} else {
    var req = AlertToWorkOrder.mapToSap(alert, key, plant)
    var created = SELECT ONE FROM SOURCE com.example.cmms.SapPm WITH
        method = "POST", path = req.path, body = req.body,
        headers = {"X-CSRF-Token": token, Cookie: cookieParts.join("; "), Accept: "application/json"}
    result = {key: key, created: true, notification: created.d.MaintenanceNotification}
}
return result
```

- `asFullResponse: true` returns `{status, headers, cookies, body}`, which is how the token and cookies are read. The shapes of `headers` and `cookies` weren't checked against a live SAP system, so the code tolerates both a value and a list.
- The phase values are an assumption: 4 completed and 5 deletion flag are counted as closed. Check what your system uses.

## Gotchas

| # | Gotcha | What to do |
|---|---|---|
| B17 | A runtime `config.mcpTools` header can't carry `@secrets(...)`. The token resolves only in a flow's saved configuration. | Register the server with the tool policy and call its generated procedures (step 2). |
| C3 | A tool call the authorizer denies stops the whole flow, and the LLM never sees the denial. | Creates go through `<alias>_askWrites`. Read-only questions through `<alias>_ask` can't create, by design. |
| C18 | The LLM still calls a blocked tool when the request asks for it outright. | Don't rely on the prompt to block writes; the policy is what blocks them. |
| new | No native component calls one MCP tool without an LLM, so "look up, then create" depends on the prompt. | Spell out the steps (step 3), and make the create idempotent at the CMMS end (step 4). Both were checked. |
| N17 | New types are read-only for the `user` profile, so an MCP tool running under a `user` token can't insert. | Set `"userAccessLevel": "ars_readWrite"` on the type the tool writes. |
| SAP | `MaintNotifExtReferenceNumber` holds at most 20 characters, and `NotificationText` 40. | `workOrderKey` returns exactly 20; `mapToSap` truncates the texts. |
| SAP | A POST without the token and the cookies from the fetch returns 403. | Fetch with `X-CSRF-Token: Fetch`, then send the token and the cookies together (step 9). |
| Maximo | Without a `properties` header, a create returns only a location, not the record's fields. | Send `properties: wonum,status,externalrefid` (step 6). |
| REMOTE | A source `uri` without a trailing `/` drops its last path segment when a `path` is resolved against it. | End `uri` with `/` and use relative paths. |
| REMOTE | `PUBLISH` returns nothing. | Use `SELECT ... WITH method = "POST"` for creates (step 8). |

## Verify

1. `AlertToWorkOrder.workOrderKey("PUMP-101", "HIGH_VIBRATION")` returns the same 20-character key every time, whatever the case and spacing.
2. **MCP route:**
   1. `ClientKit.listServers()` shows your CMMS alias with `createWorkOrder` as `stateChanging: true`.
   2. `McpServers.<alias>_ask(input: "Create a work order ...")` fails with "The Tool createWorkOrder has not been authorized to execute".
   3. `raiseViaMcp(alert)` returns `created: true`, and the same alert again returns `created: false` with the same id.
   4. `system.logs` shows `MCP tool policy: allowed tool findOpenWorkOrder`, then `... createWorkOrder (..., stateChanging true)`.
3. **REST route:** `mapToMaximo` and `mapToSap` return the request bodies you expect for one of your alerts. Then, against a test tenant, `raiseInMaximo` or `raiseInSap` creates one work order, and returns `created: false` for a repeat.

### What was run (2026-10-25, AssetReusability_Test2)

Everything ran under the scratch package `com.vantiq.accel.recipe.cmms`, with the registry alias `recipe-cmms-mock` and the existing Test2 token Secret. The code above is that code, with the package and the alias (`maximo`) renamed. Afterwards, every scratch resource was deleted: the services, procedures, type, sources, the MCP server, the registry row and its 7 generated flows. A final query found nothing left in the package, and the `echo` registration and its flows were identical to a snapshot taken first.

| Step | What ran | Result |
|---|---|---|
| 1 | `workOrderKey("PUMP-101", "HIGH_VIBRATION")`, then `(" pump-101 ", "high_vibration")` | `VQ2L1QSX4OGH3MBBGFBT` both times: 20 characters. |
| 4 | The mock's `createWorkOrder` executed twice directly with the same `externalRef`, then `findOpenWorkOrder` | `created: true`, then the same `workOrderId` with `created: false`; one open work order. |
| 4 | `ServerKit.exposeService` with the annotations above | Server `com.vantiq.accel.recipe.cmms.MockCmmsMcp`, 2 annotated tools. |
| 2 | `registerServer` with `allowedTools` and `writeTools` | `verification.ok`, 2 tools; `createWorkOrder` `stateChanging: true`, `findOpenWorkOrder` `false`; 7 procedures generated. |
| Gate | `recipe_cmms_mock_ask` (read-only) asked to create a work order | Failed with "The Tool createWorkOrder has not been authorized to execute"; the log shows the denial; no work order was created. |
| 3 | `raiseViaMcp` with `{PUMP-101, HIGH_VIBRATION, severity 2, ...}` | `{workOrderId: "WO-356DF660", created: true}`. The log shows `findOpenWorkOrder`, then `createWorkOrder (stateChanging true)` allowed. |
| 3 | The identical alert again | `{workOrderId: "WO-356DF660", created: false}`. Only `findOpenWorkOrder` was called; still one work order. |
| 4 | `recipe_cmms_mock_askWrites` told to call `createWorkOrder` directly with the same key, skipping the lookup | The tool returned the existing `WO-356DF660` with `created: false`; still one work order. |
| 6, 7 | `mapToMaximo` and `mapToSap` on the sample alert, plus a 47-character equipment id and a long condition | The bodies shown in the tables. `NotificationText` and `TechnicalObject` were cut to 40, and `MaintPriority` was `"2"`. |
| 8, 9 | `raiseInMaximo`, `raiseInSap` against scratch sources at `https://maximo.invalid/...` and `https://sap.invalid/...` | All six procedures compiled. Both ran up to the first HTTP call, which failed to resolve the host, as intended. |

Spend: about 8 gpt-4.1-mini calls, under US$0.005.

**Not verified:**
- any call to a real Maximo or SAP system: the lookups, the creates, Maximo's response shape (`member`), the OData v2 JSON shape (`d.results`), and the `headers` and `cookies` shapes from `asFullResponse`;
- OAuth against SAP;
- the Maximo attributes beyond `wonum`, `status`, `description`, `assetnum` and `siteid`;
- SAP's processing-phase values;
- a community or SAP-gateway MCP server;
- wiring to a live alert stream.

## Migrating

No asset existed, so there's nothing to uninstall.

- **From a hand-written integration that PUBLISHes a create on every alert:** add the key (step 1) and the lookup-then-create (steps 8 and 9) first, or you'll keep opening duplicates.
- **From the REST route to the MCP route, when your CMMS gets an MCP server:** register it (step 2) and switch callers from `raiseInMaximo` to `raiseViaMcp`. Keep the same key, so the work orders already open are found.
- **Changing vendors:** keep the alert shape and the key, and swap the mapping procedure.

## Limits on 1.45

- **The MCP route needs an LLM for a deterministic job.** Vantiq has no component that calls one MCP tool without an LLM. Each alert costs two or three LLM calls, and the lookup-then-create order depends on the prompt plus the CMMS's own idempotency. The REST route has neither cost nor dependency.
- **One server per generated ask flow.** A single LLM session can't use the tools of two CMMSs.
- **No vendor MCP servers.** IBM and SAP publish none (audit, sections 6 and 8). Plan for a community server, an integration-suite gateway, or your own.
- **REMOTE OAuth supports `client_credentials` and `refresh_token` only.** Other grants need a token you refresh yourself.
- **Status isn't synced back.** Use a polling `query` on the REMOTE source and a rule if alerts must close with their work orders (not covered here).
- **The closed-status lists are assumptions** until checked on your system.

## Sources

- **IBM Maximo REST API Guide** (IBM's public guide):
  - [Create and update](https://ibm-maximo-dev.github.io/maximo-restapi-documentation/crud/create_and_update): `POST` to the object-structure collection; `properties` header; `x-method-override: PATCH`.
  - [API keys](https://ibm-maximo-dev.github.io/maximo-restapi-documentation/authentication/apikey): the `apikey` header is recommended over the query parameter; `lean=1`.
  - [Filtering](https://ibm-maximo-dev.github.io/maximo-restapi-documentation/query/filtering): `oslc.where` with double-quoted strings.
- **IBM Maximo Manage docs:** [JSON schema](https://www.ibm.com/docs/en/masv-and-l/maximo-manage/cd?topic=apis-json-schema), `GET /oslc/jsonschemas/mxapiwodetail`, with `wonum`, `status` and `description`.
- **SAP Cloud SDK for S/4HANA** (SAP's published API bindings):
  - [MaintenanceNotification entity](https://javadoc.io/static/com.sap.cloud.sdk.s4hana/s4hana-api-odata-onpremise/3.78.0/com/sap/cloud/sdk/s4hana/onpremise/datamodel/odata/namespaces/maintenancenotification/MaintenanceNotification.html): property names and maximum lengths.
  - [Constant values](https://javadoc.io/static/com.sap.cloud.sdk.s4hana/s4hana-api-odata-onpremise/3.78.0/constant-values.html): service paths `/sap/opu/odata/sap/API_MAINTNOTIFICATION` and `/sap/opu/odata/sap/API_MAINTENANCEORDER`.
- **SAP Help:** [CSRF protection in SAP Gateway](https://help.sap.com/saphelp_em92/helpdata/en/b3/5c22518bc72214e10000000a44176d/content.htm). `X-CSRF-Token: Fetch` on a non-modifying request; the token and the cookie go back on modifying requests; 403 otherwise.
- **Vantiq docs** (`vantiq://via/...`):
  - `sources/context/REMOTE.txt`: config, `oauth*` properties, path resolution, Secrets.
  - `sources/context/REMOTE-usage.txt`: SELECT and PUBLISH, `asFullResponse`, `@secrets` in headers.
  - `genaiflows/context/components/resources/tool.md` and `llms/context/tools.md`: MCP tools and the authorizer.
- **This workspace:**
  - `research_notes/OOTB audit/operations_industrial.md`, sections 5, 6 and 8.
  - The MCP tool policy README and `NOTES.md` (`com.vantiq.accel.mcpclient.ClientKit` 0.2.0): B17, C3, C12 to C18.
  - The MCP Server Kit README: `exposeService` annotations.
