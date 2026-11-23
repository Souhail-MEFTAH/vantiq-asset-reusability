# MCP tool policy (`com.vantiq.accel.mcpclient.ClientKit`) 0.3.1

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/mcpclient/ClientKit/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.3.1 files on 2026-11-15.

## What it does

It keeps one registry of external MCP servers (Jira, ServiceNow, GitHub, another Vantiq namespace) and enforces a per-server allow list and write list on every tool call. The native Tool component can't: it exposes every tool of a server, and its authorizer only sees the tool name and arguments. For each server the kit generates seven GenAI procedures with the connection and the `@secrets(...)` header in their saved configuration, because a runtime override doesn't resolve Secrets (B17). It pins every tool's definition, blocks a server whose tools change after approval (tool poisoning), and writes a native audit record per tool call. AI Foundation supplies the default LLM.

It doesn't:
- check argument values. It decides on tool names; the MCP server or your `writeApprovalProcedure` must judge the arguments.
- screen the question for PII or unsafe text (S3). Screen user text first, for example with PII Redaction and Safety Screen's `Guardrails.screenInput`.
- give per-user rights. Every caller of a server's generated procedures acts with that server's one token (S8).
- combine servers. Each generated ask flow uses one server's tools.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.mcpclient.ClientKit`:
- `registerServer(alias: String, url: String, tokenSecret?: String, transport?: String, headers?: Object, allowedTools?: String[], writeTools?: String[], description?: String, enabled?: Boolean): Object`: creates or replaces the registration by alias and writes its generated procedures. When the Secret exists it lists the tools once (no LLM call) to verify the server and cache the catalog; a new registration or a new URL pins every tool. Returns `{alias, created, server, verification, generated, warnings}`; a missing Secret or a pending tool change is only a warning, and an unreachable server shows as `verification.ok` false. Throws `com.vantiq.accel.mcpclient.invalidRequest` listing every problem: an alias outside `[A-Za-z][A-Za-z0-9_-]{0,39}`, a URL that isn't http(s) or misses `allowedUrlPrefixes`, a transport other than `streamable_http` or `sse`, a literal value in an `Authorization`, `X-Api-Key`, `Api-Key` or `Cookie` header, `tokenSecret` together with an `Authorization` header, an alias that maps to another alias's flow names, or generated names held by flows the kit didn't create.
- `removeServer(alias: String): Object`: deletes the registration and its generated procedures; the Secret stays. Returns `{alias, removed, flowsRemoved}`, with `removed: false` for an unknown alias.
- `listServers(includeDisabled?: Boolean): Object[]`: the registry by alias, with the Secret's name (never a value), `headerNames`, each cached tool with `allowed`, `stateChanging`, `pinned` and any pending `change`, `toolChanges`, the generated procedure names and `lastCheck`. Read-only.
- `regenerate(alias?: String): Object`: rebuilds one server's generated procedures, or every server's when `alias` is empty, and then also deletes kit-owned flows of unregistered aliases. Refreshes catalogs and checks pins on the way. Returns `{host, servers, compileErrors, orphansRemoved, nextToolCheck}`. Throws `com.vantiq.accel.mcpclient.server.unknown` for an unknown alias, and `com.vantiq.accel.mcpclient.generated.foreign` when a target name or the host service isn't kit-owned.
- `removeGenerated(): Object`: deletes every kit-owned generated procedure, the host service when it's kit-owned and empty, and the pending scheduled check. The registry and pins stay, so `regenerate()` restores everything. Returns `{flowsRemoved, removed, serviceRemoved, keptBecauseNotKitOwned, scheduledChecksRemoved}`.
- `checkTool(toolName: String, allowWrites?: Boolean): Object`: explains what the authorizer would decide, without calling the tool or the approval procedure. Returns `{tool, allowed, reason, servers, stateChanging, allowWrites, approval, warnings}`; `approval` reads `required: <proc>` when one is configured.
- `reviewToolChanges(alias: String): Object`: lists the live tools and returns `changes` (approved and live definitions side by side, with a summary), `liveHashes` and `next`, and stamps each change as reviewed at its live hash. Throws `com.vantiq.accel.mcpclient.server.unknown`, `com.vantiq.accel.mcpclient.server.disabled`, or `com.vantiq.accel.mcpclient.server.unreachable` with the server's error.
- `approveToolChanges(alias: String, tools?: String[], liveHashes?: Object): Object`: lists the tools again, re-pins the named tools (every pending one when `tools` is empty), drops the pins of removed tools and rebuilds the server's generated procedures. Each live hash must equal the one in `liveHashes`, or else the review stamp; otherwise it throws `com.vantiq.accel.mcpclient.invalidRequest` and approves nothing. Same server errors as `reviewToolChanges`. With nothing pending it returns a `note` and writes nothing.
- `authorizeTool(name: String, arguments?: Object): Boolean` and `authorizeWriteTool(name: String, arguments?: Object): Boolean`: authorizers for your own Tool tasks, read-only and write (after `writeApprovalProcedure`). They return `false` to deny, and write untagged audit records only with `auditRecords` `all`.
- `healthCheck(): Object`: lists every enabled server's tools through its `<alias>_listTools` (no LLM call), compares them with the pins, checks Secrets, generated-procedure sync and `askLlm`, and keeps the scheduled check running. Returns `{checkedAt, healthy, version, servers, registered, enabled, reachable, generatedFlows, askLlm, toolCheck, settings, issues}`. It writes the registry. Run it after install and after any configuration change.
- For the generated flows only; don't call them: `askBegin(alias: String, writes?: Boolean, question?: String, instructions?: String, contextId?: String, taskId?: String): Object` (refuses a run with `com.vantiq.accel.mcpclient.tool.drift`), `askEnd(runId?: String, answer?: String): String`, `authorizeAskTool(name: String, arguments?: Object): Boolean`, `authorizeAskWriteTool(name: String, arguments?: Object): Boolean`.

Generated procedures live in `com.vantiq.accel.mcpclient.McpServers`, a service the kit creates on first registration (it isn't installed). Each is named `<alias>_<kind>`, with `-` in the alias replaced by `_`. Call them from VAIL with an `input` argument, over REST, or from a Procedure task; callers always run the current version, with no re-save (C15).
- `<alias>_ask` and `<alias>_askWrites`: input a String or `{question, instructions?, contextId?, taskId?}`; returns the answer String. Each runs `askBegin`, PromptFromMessages with the baked policy, a Tool task on `askLlm` with `invocationLimit` and `authorizeAskTool` (or `authorizeAskWriteTool`), then `askEnd`. Only `<alias>_askWrites` can run a tool that changes state. Pass `config: {max_tokens}` per call.
- `<alias>_listTools`, `<alias>_listResources` and `<alias>_listPrompts` (McpList, input ignored, at most 500 rows), `<alias>_readResource` (input `{uri}`, returns the text) and `<alias>_renderPrompt` (input `{name, args}`, returns `[{role, content}]`).
- Each carries `ars_properties` `{accelKit, kitVersion, alias, kind, specHash}` and a description starting "Generated by MCP tool policy". The kit never overwrites or deletes a resource without those markers. `healthCheck` reports flows that are missing, stale, failing to compile, orphaned or foreign.
- A server registered with `enabled: false` gets stubs that raise "disabled". After `removeServer`, callers fail with an undefined-procedure error.

Events (subscribe to `/services/com.vantiq.accel.mcpclient.ClientKit/ToolDrift`):
- `ToolDrift`: fires once per new drift found by any check. Payload `{alias, url, mode, source, tools: [{tool, change, fields, summary}], detectedAt}`; the code also sends `decision`, `changes` and a per-tool `effect`. It carries no tool text beyond the summary. Not reliable, and known drift isn't announced again: reconcile from `healthCheck` (`servers[].tools.changes`) or the `mcpclient.drift` audit records.

Types: None visible. The registry (`McpServerConnection`) and open ask runs (`McpAskRun`) install hidden and read-only for users; read them through `listServers` and `healthCheck`.

Audit records go to the native `audits`: `op` `mcpclient.authorizer` for each decision (argument names, never values), `mcpclient.pin` and `mcpclient.drift`. Find a conversation's records with `{"ars_properties.contextId": "<contextId>"}`; `idSource` is `askInput`, `askInputShared`, `ambiguous` or `none`.

Other visible resources: the README document.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `answerInstructions` | String | Use the allowed tools, base answers on their results, don't guess | System prompt baked into the ask flows; the allowed and blocked tools are appended. Run `regenerate()` after a change |
| `askLlm` | String | `com.vantiq.accel.ai.Generative` | LLM of the ask flows. Run `regenerate()` after a change |
| `invocationLimit` | Integer | 3 | Tool calls per ask call, clamped to 1 to 10. Run `regenerate()` after a change |
| `allowedUrlPrefixes` | String[] | `[]` (any http or https URL) | `registerServer` accepts only URLs that start with one of these |
| `writeApprovalProcedure` | String | `""` | Public procedure `(alias String, tool String, arguments Object): Boolean` that must return `true` for every state-changing call; a missing, private or failing one denies. Empty: the write authorizer alone decides |
| `auditRecords` | String | `tagged` | `tagged`: a record per tool call tied to a `contextId`; `all`: untagged ones too; `off`: none. Unknown values count as `tagged`. Applies at once |
| `onToolDrift` | String | `block` | `block`: a changed or added tool stops the whole server; `warn`: changed tools keep running and are reported. Added tools stay denied in both. Unknown values count as `block`. Run `regenerate()` so the baked prompt matches |
| `toolCheckMinutes` | Integer | 60 | Scheduled pin check interval, 0 to 1440; 0 turns it off. Applies from the next `healthCheck`, `regenerate`, `registerServer` or approval |
| `checkToolsOnAsk` | Boolean | true | Lists and compares the server's tools at the start of every ask run, before the model sees them (no LLM call) |

Secrets the person creates before installing: one per server that needs a token, named in `tokenSecret` (for example `JiraMcpToken`), holding only the token string, with no `Bearer ` prefix or quotes. For a Vantiq-hosted MCP server, use an access token for the hosting namespace with the `user` profile.
Dependencies: `com.vantiq.accel.ai.Foundation` (its `com.vantiq.accel.ai.Generative` is the default `askLlm`). Called by name only: your `writeApprovalProcedure`, and whatever LLM `askLlm` names.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- In your own GenAI flow, call `<alias>_ask` from a Procedure task whose parameters code returns `{"input": {"question": ..., "contextId": ..., "taskId": ...}}`. In an agent skill, read `io.vantiq.ai.Agent.getCurrentTask()` there and pass its ids; the kit can't find them itself.
- For your own Tool task, set `authorizer` to `com.vantiq.accel.mcpclient.ClientKit.authorizeTool` (or `authorizeWriteTool`) and put `mcpTools` with the `@secrets(...)` header in its saved configuration (B17). It gets only the scheduled pin check (S11).
- Add a human approval for writes with `writeApprovalProcedure`; it receives the raw `(alias, tool, arguments)`, not the model's explanation. Route `ToolDrift` events to the person who reviews tool changes.
- When copying the pattern, keep the authorizer on every Tool task, the separate read and write flows (an authorizer can't see a per-call flag), and the pin check before the model sees the tools.

## Known pitfalls

- From 2 to 13 November 2026, test.vantiq.com couldn't run a GenAI flow compiled in that window: the compiler added an import of `vantiq.template_helpers` that the GenAI Flow Service there couldn't load (B24, fixed on build `3aff8d0`). (C32 in this asset's notes.) The kit installs no flows itself, but `registerServer`, `regenerate` and `approveToolChanges` re-save a server's seven generated procedures, so a server whose connector falls behind its flow compiler breaks them: `healthCheck` reports the server unreachable, `block` refuses its ask runs, and `reviewToolChanges` raises `com.vantiq.accel.mcpclient.server.unreachable`. Run `healthCheck` after each of those three. An expired token in the server's Secret gives the same unreachable report with a 401 in the message.
- A denied tool call aborts the whole flow with "The Tool <name> has not been authorized to execute"; the model gets no tool result and the caller gets a connector error, not an answer (C3). The model does call a blocked tool when asked for it explicitly (C18). Catch the error, and use `checkTool` for the reason.
- With `block`, one changed or added tool stops the whole server: its ask flows throw `com.vantiq.accel.mcpclient.tool.drift` before the model is called, and the authorizers deny all its tools, in your own Tool tasks too. A server that adds a tool blocks the same way, and an ask run is also refused when the server doesn't answer its tool check. Clear a block with `reviewToolChanges`, then `approveToolChanges`.
- First pins are trusted (S10): a new registration is pinned from whatever the server lists at that moment. Check `listServers` right after `registerServer`.
- The authorizer only knows tools in the cached catalog, and a `user`-profile caller's `healthCheck` can't refresh it. Run `healthCheck` or `regenerate` as a developer. A tool name offered by two enabled servers gets the stricter policy.
- Overlapping ask runs of the same kind with different `contextId`s get `ambiguous` records with `detail.candidateContextIds`; a run that fails stays open for up to 15 minutes. A `contextId` is whatever the caller passed (S2).
- `<alias>_renderPrompt` needs every templated argument as a String, including ones the prompt declares optional (C12).
- Your own Tool tasks, and ask flows with `checkToolsOnAsk` false, see a changed tool for up to `toolCheckMinutes` (S11). A tool's `title` and `outputSchema` aren't pinned.
- In a native test, a caught denial or refusal still fails as an `Error` (C24). Score a trace instead, as the README's Evaluation section does.

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead. If you must uninstall, run `removeGenerated()` first: uninstall leaves the generated procedures behind.
- Don't call `askBegin`, `askEnd`, `authorizeAskTool` or `authorizeAskWriteTool` yourself, or set the ask authorizers on your own Tool task: they'd take the ids of an open ask run (S1, S2).
- Don't expose `registerServer`, `regenerate` or `approveToolChanges` as a model's tool. A model must not approve its own tools. `healthCheck` and `reviewToolChanges` write the registry too.
- Don't approve a tool change no person has reviewed, and pass only the `liveHashes` that `reviewToolChanges` returned.
- Don't get past a block by setting `onToolDrift` to `warn`, `checkToolsOnAsk` to false or `toolCheckMinutes` to 0.
- Don't write `McpServerConnection` rows, edit generated procedures, or add resources to `com.vantiq.accel.mcpclient.McpServers`. Use `registerServer` and `regenerate`.
- Don't pass end-user text as `instructions`: it's appended to the system prompt unfenced (S4). Put it in `question`.
- Don't run `<alias>_askWrites` against a real server in a test: it changes state with the server's token. In production, set a `writeApprovalProcedure` first (S8, S9).

## See also

- README document `com/vantiq/accel/mcpclient/ClientKit/README.md`, and `NOTES.md` (build log and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/genaiflows/manifest.txt`, `vantiq://via/agents/manifest.txt`, `vantiq://via/projects/context/assembly-interface.md`, `vantiq://via/catalogs/instructions/subscribe.txt`.
