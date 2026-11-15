# MCP short-name shim (`com.vantiq.accel.mcp.ServerKit`) 0.1.4

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/mcp/ServerKit/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.1.4 files on 2026-11-15.

## What it does

It creates and manages Vantiq-hosted MCP servers (`system.mcpservers`) at run time, so Claude, GitHub Copilot, Cursor and other MCP clients can call a service's public procedures as tools. Over a hand-written server it adds short tool names with input schemas copied from the service interface, tool annotations, checked instructions, resources and prompts, and drift checks. It exists because an assembly can't ship an MCP server on 1.45 (B3) and service-derived tools get long qualified names (F5); it's a stopgap until the product names tools itself. It has no dependencies.

It doesn't:
- connect clients or create their access tokens. `CLIENT_SETUP.md` covers endpoints, tokens, each client's config and troubleshooting; send people there instead of repeating it.
- call outside MCP servers from Vantiq. Use `com.vantiq.accel.mcpclient.ClientKit` for that.
- enforce anything per tool. Annotations are hints; the caller's token decides what a call can do.
- create organization-wide servers, `outputSchema` or resource templates.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.mcp.ServerKit`:
- `exposeService(serviceName: String, serverName?: String, displayName?: String, procedures?: String[], toolNaming?: String, toolPrefix?: String, instructionsDocument?: String, resourceDocuments?: Object[], prompts?: Object[], version?: String, annotations?: Object): Object`: creates the server, or replaces one the kit created, and returns `{server, displayName, service, namespace, endpoint, toolNaming, tools, annotatedTools, resources, prompts, warnings, nextSteps}`. Defaults: `serverName` is `<serviceName>Mcp`, `displayName` is `<simple name> (Vantiq)`, `version` is `1.0.0`, and every public procedure is exposed. It validates everything first and throws `com.vantiq.accel.mcp.invalidRequest`, with every problem in one message and nothing written, for: a platform service (`io.vantiq.*`, `system.*`) or the kit itself, a service outside `allowedServicePrefixes`, an unknown service, procedure or document, a bad `toolNaming` or annotation, a prompt template name with `/`, or a same-named server the kit didn't create. Missing procedure descriptions, a missing `instructionsDocument` and undeclared prompt arguments come back as `warnings`.
- `describeServer(serverName: String): Object`: returns `{server, exists, displayName, version, managedByKit, service, toolNaming, endpoint, tools, resources, prompts, healthy, issues}` for any MCP server in the namespace, kit-made or not. An unknown name returns `exists: false` with one issue; it doesn't throw. `issues` lists missing services and documents, tools whose procedure is no longer public, new public procedures not yet exposed (only when every procedure was exposed with `short` naming), and prompt templates whose names contain `/`. It doesn't detect changed parameters or descriptions.
- `listServers(): Object[]`: the servers the kit created in this namespace (tagged `ars_properties.accelKit`), each `{server, displayName, version, service, toolNaming, endpoint}`.
- `removeServer(serverName: String): Object`: deletes a kit server and returns `{server, removed: true}`. A missing server, or one the kit didn't create, returns `removed: false` with a `reason` and is left alone.
- `healthCheck(): Object`: runs `describeServer` on every kit server and returns `{checkedAt, kitVersion, namespace, healthy, serverCount, servers, configuration}`, each server `{server, service, endpoint, tools, healthy, issues}` with `tools` as a count. `healthy` is also true when there are no servers. Run it after install and after any configuration change.

Events: None. Types: None.

Generated at run time: one `system.mcpservers` record per server, named by `serverName` and served at `https://<your server>/mcp/<server name>`. Short tools are named after the procedure, with `toolPrefix` in front if set; qualified tools are named like `com_acme_Orders_getOrder`. Resources appear to clients as `vantiq://<document name>`. These records aren't installed resources: a reinstall of the kit keeps them (F21), and an uninstall doesn't remove them.

Other visible resources: the README, `com/vantiq/accel/mcp/ServerKit/CLIENT_SETUP.md` and this file, `com/vantiq/accel/mcp/ServerKit/AGENTS.md`.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `defaultToolNaming` | Enum: `short`, `qualified` | `short` | The naming `exposeService` uses when it gets no `toolNaming`. Existing servers keep their naming until exposed again. |
| `allowedServicePrefixes` | String[] | `[]` | When non-empty, `exposeService` refuses any service whose name doesn't start with one of these. It's a plain prefix match, so end each prefix with a dot (`com.acme.public.`). Empty allows any service except platform services. Existing servers aren't re-checked. |

Secrets the person creates before installing: None. Each MCP client uses a Vantiq access token the person creates, as `CLIENT_SETUP.md` describes.
Dependencies: None.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- Keep each `exposeService` call, with all its arguments, in a setup procedure of your own and re-run it unchanged after every interface change. A re-run deletes and re-creates the whole definition, so it must repeat the instructions, resources, prompts and annotations (B5).
- Give each exposed procedure a description comment and each parameter a `DESCRIPTION`. They become the tool description and the input schema, which is all the client's model sees. Object and user-defined types become `object`. So does an `Any` parameter, because the interface stores it as `type: null` (E13, I6); a client may then refuse to send a String for it.
- Choose tools with `procedures`. Mark them with `annotations`, keyed by procedure name (not the prefixed tool name), using only `title`, `readOnlyHint`, `destructiveHint`, `idempotentHint` and `openWorldHint`. Annotations need `short` naming; under `qualified` they're dropped with a warning.
- Instructions, resource and prompt documents can stay hidden; the server still serves them (F17). Prompt templates use `${name}` placeholders.

## Known pitfalls

- Short tools copy the interface when `exposeService` runs. After adding, removing or changing a public procedure, save the service as well (its `interface` keeps its own copy of the descriptions, N28), then run `exposeService` again.
- After `removeServer` and a new `exposeService` with the same name, the endpoint answered HTTP 400 for over a minute, until `exposeService` ran a second time (C29). If a re-created server answers 400, run the same call again.
- A `null` anywhere in a server definition breaks its endpoint: `instructions: null` fails `initialize`, and a null in `ars_properties` makes every call to that server fail with `More than one instance of type: ArsMcpServer ... was found` once the namespace holds two or more servers (B5). The kit never writes nulls; hand edits can.
- Prompt template documents need flat names such as `com.acme.orders.triage-prompt.md`. With `/` in the name, `prompts/get` fails with "Prompt 'com' not found" (B1). `exposeService` refuses such names and `describeServer` flags old ones.
- Prompt arguments aren't inferred from the placeholders (F19), and `prompts/get` rejects a call that leaves out any declared argument, even one with `required: false` (C12). Declare them all and have clients pass them all.
- Protocol revisions (O11): the endpoint negotiates up to `2025-11-25` through `initialize`. It's stateless, so a 2026-07-28 client's `tools/list` and `tools/call` work without `initialize`, but `server/discover` returns `-32601`, unknown versions and mismatched headers aren't rejected, and GET and DELETE return 405. Recommend clients that use `initialize` or fall back to it, such as the official MCP SDK v2 clients; a 2026-07-28-only client may fail at discovery. No real client has been run against a kit server yet (O6).
- The endpoint looks the server up in the token's namespace unless the request sends `X-Target-Namespace`. A token for another namespace gets HTTP 400, sometimes as the misleading duplicate-instance error above (F20).
- A Vantiq GenAI flow that calls a kit server, directly or through `com.vantiq.accel.mcpclient.ClientKit`, must keep an `Authorization: Bearer @secrets(<name>)` header in the flow's saved configuration. In a runtime `config.mcpServers` or `config.mcpTools` override the Secret isn't substituted and the call gets HTTP 401 (B17).
- Refusal of `user`-profile callers by `exposeService` and `removeServer` hasn't been verified (security review finding 4). Keep those two for developers.

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead. If the kit must go, run `removeServer` for each `listServers()` entry first, because uninstalling leaves the servers behind.
- Don't write or patch `system.mcpservers` records yourself. You skip the platform-service block, the allow-list and the validation, and a null breaks the endpoint (B5). Never put a `system.mcpservers` resource in an assembly; the install fails (B3).
- Don't try options against a live server name. `exposeService` replaces the whole definition; use a scratch `serverName` and `removeServer` it afterwards.
- Don't use `qualified` naming with every procedure on a service that changes state. The server points at the whole service, so a new public procedure becomes a tool with no re-run or review (F5).
- Don't mark a procedure that changes state `readOnlyHint: true`. Some clients run such tools without asking (security review finding 3).
- Don't clear or widen `allowedServicePrefixes` to get a service through; move the service under an allowed package (security review finding 1).
- Don't publish secrets, or documents built from untrusted text, as instructions, resources or prompts. Clients pass them to their models (security review finding 2).

## See also

- README document `com/vantiq/accel/mcp/ServerKit/README.md`, client setup in `com/vantiq/accel/mcp/ServerKit/CLIENT_SETUP.md`, and `NOTES.md` (build log and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/services/context/procedure-interface.txt`, `vantiq://via/services/manifest.txt`, `vantiq://via/documents/manifest.txt`, `vantiq://via/catalogs/instructions/subscribe.txt`.
