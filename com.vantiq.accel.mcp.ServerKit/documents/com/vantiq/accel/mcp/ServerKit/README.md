# MCP short-name shim (formerly MCP Server Kit) - com.vantiq.accel.mcp.ServerKit v0.1.4

Turn any Vantiq service into a Vantiq-hosted MCP server that Claude, GitHub Copilot, Cursor and other MCP clients can call. One procedure call creates the server. The kit can also describe, list, check and remove the servers it creates.

For AI coding assistants, the document `com/vantiq/accel/mcp/ServerKit/AGENTS.md` sums up the interface, the configuration and the pitfalls.

## What you get

| Resource | Kind | Purpose |
|---|---|---|
| `com.vantiq.accel.mcp.ServerKit` | Service | `exposeService`, `describeServer`, `listServers`, `removeServer`, `healthCheck` |
| `com/vantiq/accel/mcp/ServerKit/README.md` | Document | This guide |
| `com/vantiq/accel/mcp/ServerKit/CLIENT_SETUP.md` | Document | Connecting Claude, Copilot and Cursor |
| `com/vantiq/accel/mcp/ServerKit/AGENTS.md` | Document | Context for AI coding assistants: interface, configuration, pitfalls |

## Before you install

- Vantiq 1.45 or later.
- A service to expose. Its public procedures become MCP tools, and each procedure's description comment becomes the tool description. Give every procedure a description and every parameter a `DESCRIPTION`, because that's all the client's model sees when it decides which tool to call.

## Configuration

| Property | Type | Default | Description |
|---|---|---|---|
| `defaultToolNaming` | Enum: `short`, `qualified` | `short` | The tool naming used when `exposeService` isn't given `toolNaming`. |
| `allowedServicePrefixes` | String, multi | none: any service except platform services (`io.vantiq.*`, `system.*`) and the kit itself, which are always blocked | Only services whose names start with one of these prefixes can be exposed, for example `com.acme.public.`. It's a plain prefix match, so end each prefix with a dot. |

## Privileges and data

What this asset needs, what it stores and where data goes. Checked on 1.45.0-SNAPSHOT (commit 59dfc4d), 2026-10-26.

| Area | This asset |
|---|---|
| To install | A namespace developer or administrator. It has no dependencies. |
| To call | `exposeService` and `removeServer` create and delete `system.mcpservers`, so they need a profile that can write that resource, normally a developer's. `describeServer`, `listServers` and `healthCheck` only read. |
| Secrets it reads | None |
| Sources and outbound hosts | None |
| Inbound endpoints | One MCP endpoint per server it creates, `https://<your server>/mcp/<server name>`. Every request needs a Vantiq access token. |
| Types it writes | None. The servers it creates are ordinary `system.mcpservers` resources in your namespace. |
| Audit records and logs | None of its own. The platform's resource-change audits record server saves. |
| Model calls | None. Your MCP clients' models read the tool names, descriptions, annotations, resources and prompts it publishes. |
| Data leaving the namespace | Whatever the exposed procedures return to the MCP clients that call them, and the documents you publish as resources and prompts. |
| Runs as | Each tool call runs the procedure as the calling client's token. |

## Quick start

1. Install the kit from the catalog.
2. Expose your service:

   ```
   com.vantiq.accel.mcp.ServerKit.exposeService(
       serviceName: "com.acme.Orders",
       instructionsDocument: "com/acme/orders/mcp-instructions.md")
   ```

   The result has the `endpoint` (`https://<server>/mcp/com.acme.OrdersMcp`), the tool names, any `warnings`, and `nextSteps`.
3. Create an access token that grants at least the **user** profile in this namespace and **expandedUser** in `system`, plus whatever the tools' procedures need. Keep its privileges to the minimum.
4. Connect your client. See `CLIENT_SETUP.md`.
5. Verify with `describeServer("com.acme.OrdersMcp")`, or check every kit server at once with `healthCheck()`.

## Procedures

| Procedure | What it does |
|---|---|
| `exposeService(serviceName, serverName?, displayName?, procedures?, toolNaming?, toolPrefix?, instructionsDocument?, resourceDocuments?, prompts?, version?, annotations?)` | Creates or updates the MCP server. It's safe to run again, and running it again is how you pick up interface changes. It validates everything first and reports every problem in one error. |
| `describeServer(serverName)` | Returns the endpoint, tools, resources, prompts and `issues`: missing services or documents, procedures no longer public, new procedures not yet exposed, and prompt names that will fail. Works for any MCP server, including ones the kit didn't create. |
| `listServers()` | Lists the servers the kit created in this namespace. |
| `removeServer(serverName)` | Deletes a server the kit created. Servers created any other way are left alone. |
| `healthCheck()` | Runs `describeServer` on every kit server. Returns `healthy: true` when none has issues. |

Defaults: `serverName` is `<serviceName>Mcp`, `displayName` is `<simple name> (Vantiq)`, `version` is `1.0.0`, and all public procedures are exposed.

## Tool naming

| | `short` (default) | `qualified` |
|---|---|---|
| Tool name | the procedure name, for example `getOrder` (`toolPrefix` is added in front if set) | the platform name, for example `com_acme_Orders_getOrder` |
| Interface changes | copied when you run `exposeService`. Run it again after a change; `describeServer` flags any drift. | picked up automatically |
| Best for | every client. VS Code cuts tool IDs at 64 characters and Cursor at about 60, and short names stay well inside both limits. | services whose interface changes often and have short package names |

A short tool copies its procedure's parameters into a JSON schema. String, Integer, Real, Boolean and DateTime become their JSON types, arrays become `array`, and other types become `object`. An untyped (`Any`) parameter also becomes `object`, although it takes a String too, so a client may refuse to send a String for it. The kit means to give it no `type`, but the service interface stores `Any` without a type, which the kit doesn't recognize yet. The fix is due in the next code release.

## Tool annotations

Clients use MCP tool annotations to decide which calls to confirm with the user. Pass them by procedure name:

```
exposeService(
    serviceName: "com.acme.Orders",
    annotations: {getOrder: {readOnlyHint: true},
                  cancelOrder: {destructiveHint: true, idempotentHint: true}})
```

- The keys are the MCP spec's: `title`, `readOnlyHint`, `destructiveHint`, `idempotentHint` and `openWorldHint`. The hints take `true` or `false`, and `title` takes a String. Anything else, or a procedure that isn't exposed, is refused.
- They are hints for the client, not enforcement. The token's privileges decide what a call can do.
- Annotations need `short` tool naming. With `qualified` naming the tools come straight from the service and can't carry them, so the kit ignores them with a warning.
- Vantiq's own MCP server marks its tools the same way.

## Resources and prompts

```
exposeService(
    serviceName: "com.acme.Orders",
    resourceDocuments: [{document: "com/acme/orders/returns-policy.md", name: "returnsPolicy", title: "Returns policy"}],
    prompts: [{document: "com.acme.orders.triage-prompt.md", name: "triageOrder",
               description: "Triage a problem order",
               arguments: ["orderId", {name: "tone", description: "formal or friendly", required: false}]}])
```

- Resources appear to clients as `vantiq://<document name>`.
- Prompt templates use `${name}` placeholders. **Declare the arguments.** The server doesn't infer them, and clients only offer the arguments it lists.
- **Prompt template documents need flat names**, such as `com.acme.orders.triage-prompt.md`. On 1.45, a template whose name contains `/` fails when a client fetches it. The kit refuses such names and suggests a flat one.

## Security

- MCP tool calls run the procedure as the caller's token. Give each client its own token with the least privilege, and never commit tokens to source control (`CLIENT_SETUP.md` shows how to keep them out of config files).
- The kit refuses to expose `io.vantiq.*` and `system.*` services and itself. Use `allowedServicePrefixes` to restrict it further.
- Expose read-only or idempotent procedures by default, use `procedures` to choose a subset, and mark each tool with `annotations`.
- Annotations are hints that clients may act on, not enforcement. Some clients run a tool marked `readOnlyHint: true` without asking, so never mark a procedure that changes state as read-only.
- With `allowedServicePrefixes` left empty, a developer can expose any service in the namespace except platform services. Set it at install to the packages you mean to publish.
- Tool descriptions come from your procedure comments, and resources and prompts from documents you name. Clients pass that text to their models, so treat it as published content.
- A server is visible only in the namespace where it's created.

## Updating and uninstalling

- After changing the service's interface, run `exposeService` again with the same arguments.
- **Before uninstalling the kit, run `removeServer` for each entry from `listServers()`.** The servers are ordinary resources the kit created, not installed resources, so uninstalling doesn't remove them.

## Limits (1.45.0-SNAPSHOT)

- The kit creates servers in code because an assembly that contains an MCP server can't be installed on this build.
- Prompt templates need flat names, and prompt arguments must be declared.
- Organization-wide servers aren't supported yet, and the kit writes no `outputSchema` or resource templates. Vantiq's own MCP server has both.
- **MCP revisions.** The endpoint negotiates up to `2025-11-25` through `initialize`. It is stateless, so a 2026-07-28 client's `tools/list` and `tools/call` work without `initialize`, but `server/discover` isn't implemented, and unknown versions and mismatched headers aren't rejected. Promise clients that use `initialize`; a client that speaks only 2026-07-28 may fail at discovery.

## Changes

- **0.1.4 (2026-11-15):** documentation only, no change in behaviour.
  - Ships `com/vantiq/accel/mcp/ServerKit/AGENTS.md`, context for AI coding assistants, as a visible document.
  - The asset is now titled "MCP short-name shim".
  - Corrected: the `allowedServicePrefixes` default (platform services are always blocked), the prefix example in the setting's description (it needs its trailing dot), how `Any` parameters are advertised, and what `CLIENT_SETUP.md` says was tested without `initialize`.
  - `healthCheck` and `exposeService` still report `kitVersion` 0.1.3, because no code changed.
- **0.1.3 (2026-10-27):** documentation only. Added a "Privileges and data" section, and three Security notes: annotations are hints, set `allowedServicePrefixes`, and tool text is published content.
- **0.1.2 (2026-10-25):** tool annotations, untyped `Any` parameters, and the MCP revisions limit.
- **0.1.1 and 0.1.0 (2026-10-19):** first releases.
