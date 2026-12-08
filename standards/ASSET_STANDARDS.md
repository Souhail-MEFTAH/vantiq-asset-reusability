# com.vantiq.accel Asset Standards (v1.0.4)

These rules apply to every reusable asset the enablement team ships, and to partner contributions (section 17). An asset is a Vantiq **assembly**: a project with `isAssembly: true`, published to a catalog, that consumers install and configure in their own namespace.

Rules marked **(verified)** were confirmed on test.vantiq.com 1.45.0-SNAPSHOT on 2026-10-18/19, including real publishes and installs through a catalog of eight assets. See [FINDINGS-1.45.md](../docs/FINDINGS-1.45.md). Corrected on 2026-10-25 from the audit follow-up releases: `match()` (§6), consumer-side mocking (§9), overlay clean-up (§4) and provider choice (§4).

**v1.0 (2026-10-26)** adds what an asset needs beyond working code:
- machine-readable metadata in `asset.json` (§11);
- lifecycle stages, support labels, badges and owners (§12);
- the native check every idea passes first (§13);
- the security gate (§14) and the AI-evaluation gate (§15);
- a deprecation policy (§16);
- the partner contribution path (§17).

Sections 1 to 10 are the v0.4 technical rules, with the corrections since.

**v1.0.1 (2026-10-30):** §15 lets a run with expected errors be baselined. A case whose safe outcome is a denial or refusal is labelled `expected-error`, and when only such cases disagree, the run can still set a baseline. The same version adds practical rules from the 0.3.0 and ITSM builds: reserved names and `SELECT` binding (§6), non-throwing variants for tested refusals (§9), and syncing safely (§10). The third asset class is now called Playbook, because "blueprint" already means Vantiq's old Blueprints repositories; keep that word only for their proper names.

**v1.0.2 (2026-11-15):** every assembly ships an AI-assistant context document, `AGENTS.md` (§3), updated in the same release as the interface it describes (§8) and checked by `tools/check_agents_md.py` before publishing (§9). `asset.json` gains an `assistantContext` field (§11).

**v1.0.3 (2026-11-15):** `tools/reverify.py` re-verifies installed assets, and its recorded entries keep the Verified on GA badge current. `check_assets.py` takes the badge away when the newest GA entry for the current version fails, or when a new GA release goes 30 days without a passing entry (§12.3).

**v1.0.4 (2026-12-08):** a correction for the partner path, with no new rule. The metadata schema accepted only `com.vantiq.accel` names, so no partner asset could pass the check §17 asks for. It now accepts `com.<partner>.accel.<domain>.<Name>` and an optional `forkedFrom` record (§11), and `check_assets.py` takes asset folders as arguments, so a partner can run it on a folder outside this repository (§17). §1 also names the namespaces on dev.vantiq.com.

## 1. Namespaces and catalog

| Role | Namespace | Used for |
|---|---|---|
| Author | `AssetReusability_Test` | Building assets, testing configuration with `system.assemblyconfigs`, publishing |
| Consumer | `AssetReusability_Test2` | Installing from the catalog, smoke tests, MCP endpoint tests |
| Catalog host | `AssetReusability_Catalog` | Hosts the `AssetReusability_Catalog` catalog. It holds bookkeeping only; never build in it. |

The table is the build server, test.vantiq.com. On dev.vantiq.com, where the assets are hosted for the field and partners from 2026-12-08, the same roles are `VantiqAccelerators_Author`, `VantiqAccelerators_Verify` and `VantiqAccelerators_Catalog`. `tools/targets.json` holds both sets, and the tools take `--target`.

Connecting a new member namespace **(verified)**:

1. In the host, insert a bootstrap token into `system.tokens` with `groups: ["AssetReusability_Catalog.user", "AssetReusability_Catalog.brokerMember__system"]`.
2. In the member, run `Broker.connect(token, "https://test.vantiq.com", false)`.
3. Delete the bootstrap token. The server ignores the requested expiry and issues a 30-day permanent token, and each connection gets its own node tokens anyway.

Publish with `Publisher.publishAssembly(name, catalog, changeLog)` from the author namespace. Install with `Subscriber.installAssembly(name, catalog, configuration)` from the consumer. To ship an update, publish again, then reinstall.

## 2. Naming

- Package root: `com.vantiq.accel.<domain>`, for example `ai`, `mcp`, `agents`, `rag`, `intake`, `notify`. `io.vantiq` is reserved.
- Assembly name: `com.vantiq.accel.<domain>.<AssetName>`, for example `com.vantiq.accel.ai.Foundation`.
- Every resource is packaged, because install copies everything into the consumer's namespace and unpackaged names collide.
- Services and event types use PascalCase. Procedures and parameters use camelCase.
- Documents go at `com/vantiq/accel/<domain>/<AssetName>/<file>`.
  - **Exception (verified bug):** MCP prompt template documents must have a **flat** name, for example `com.vantiq.accel.mcp.summarize-prompt.md`. A template whose name contains `/` fails in `prompts/get`.
- Secrets are not packaged, so they have flat names. Never ship a Secret inside an assembly (see section 4).

## 3. Assembly anatomy

Every assembly has:

1. `options.description`: a one-line purpose, what's inside, the configuration to set, and `Version x.y.z`.
2. `ars_properties`: `importedProject: true`, `accelVersion: "x.y.z"`, and `tags` as a newline-separated `#tag` list. Always send `ars_properties` whole, because updates replace it rather than merging. They stay in the author namespace: publishing and installing don't carry `ars_properties` into the catalog entry or the installed project **(verified 2026-10-26)**, so the machine-readable record is `asset.json` (§11).
3. One **interface service** in `visibleResources`, with a `healthCheck(): Object` procedure that returns `{healthy: Boolean, ...details}`.
4. A **README document** in `visibleResources`, containing: what you get, what to do before installing, a configuration table, how to verify, and limits.
5. Explicit `resources` entries for every procedure as well as its service (`/procedures/<service>.<proc>`).
   - List a GenAI procedure as `/system.genaiflows/<service>:<flow>`, not its bridge procedure. A public GenAI procedure gets a generated interface entry, so don't write one by hand (it fails with `returnType.missing`) **(verified)**.
   - A GenAI Component can be a visible resource. List it as `/system.genaiflows/<component name>` **(verified)**.
   - Never add generated resources yourself: `<Service>.js` documents, agents' `PartitionedState` types, `a2a_*` flows, and generated interface procedures. Install regenerates them **(verified)**. Test2 has a `.js` document for every installed service, including services whose project never listed one.
   - Exception: entries the IDE adds when someone opens the project (marked `isGenerated: true`) are kept unchanged, per VIA's round-trip rule. They are redundant but harmless. Checkers should accept entries flagged `isGenerated: true`, and flag only generated resources listed without that flag.
6. A minimal set of `configurationProperties`. Each one is camelCase, has a `description`, and is either `required: true` or has a `default`, never both.
7. An **AI-assistant context** document, `AGENTS.md`, in `visibleResources` at `com/vantiq/accel/<domain>/<AssetName>/AGENTS.md`, written from [templates/assistant-context.md](templates/assistant-context.md). It covers only the asset: what it does and doesn't do, its public interface, configuration, how to adapt it safely, known pitfalls with their FINDINGS ids, and what an assistant must not do. Platform guidance stays in VIA, which the Vantiq MCP server serves. The source is `AGENTS.md` at the root of the asset folder, where assistants working in the repository load it. In a consumer namespace, an assistant connected to the MCP server reads the installed copy with `readDocument`.

Only these resource types may be visible: services, App Components, Clients, Client Components, Documents, Storage Managers, GenAI Components, LLMs and Types. Anything not listed installs with `isHidden: true` **(verified)**. Procedures of a visible service are visible too.

Before every project update, read the project back and send IDE-added fields unchanged. Opening a project in the IDE adds generated `<Service>.js` members and drops `ars_properties.importedProject`, so restore that flag **(verified)**.

## 4. What install-time configuration can change

An assembly can only configure what the platform exposes for each resource type. Check a specific instance with `GET /api/v1/resources/<resource>/<id>/_configProperties` (this runs in the token's default namespace).

| Resource | Configurable at install | Notes |
|---|---|---|
| LLM | `config.apiKeySecret` only **(verified)** | Provider, model and temperature are fixed by the author. |
| MCP server | nothing **(verified)** | Tools, prompts and profiles are fixed by the author. |
| Service | `replicationFactor` **(verified)**, `scheduledProcedures.<proc>.interval` | |
| Agent service | `replicationFactor`, `scheduledProcedures.ActiveCollabsWriteAll.interval` **(verified)** | `agentExtensionConfig`, including the dispatch LLM, is fixed by the author. |
| Semantic index | nothing **(verified)** | The embedding and Q&A models are fixed by the author. |
| GenAI flow | nothing **(verified)** | Pass tunables in through the calling procedure. |
| Procedure / rule | any key read with `ResourceConfig.get(...)` / `getOrDefault(...)` **(verified)** | Map the configuration property to the procedure in `configurationMappings`. `_configProperties` doesn't list these keys. |
| Source | `active`, `config`, `config.<sub>` | An overlay's `active` wins at runtime, so activation changes need a reinstall **(verified)**. |
| Client | `options.themeName` | |
| Visual Event Handler | `assembly.<task>.pattern`, plus task properties listed in `ars_properties.additionalConfigProps` | |

Consequences:

- **Credentials:** declare a `Secret`-typed configuration property, and the consumer creates the Secret before installing. Install doesn't check that it exists, so `healthCheck` must **(verified)**.
  - **LLMs:** map the property directly to `config.apiKeySecret`, which takes the bare Secret name. The value applies at runtime **(verified through a real install)**, even though a plain `select` of the LLM still shows the authored Secret name.
  - **Sources:** a direct mapping doesn't work. Source credential fields need `/system.secrets/<name>` or `@secrets(<name>)`, but the overlay stores the bare name. Use a `customGenerationProcedure` that builds the source `config`. Copy `com.vantiq.accel.notify.HubAssembly.generateResourceConfigs` **(verified through a real install)**. The generator should delete the asset's own overlays before writing new ones: overlays of a mapping that a newer version dropped otherwise stay in `system.resourceconfigs` (Notification Hub N25).
  - Check configuration with `healthCheck()`, not a plain `select`. In VAIL, `SELECT ... FROM system.sources WITH configure = true` returns the configured view **(verified)**.
- **Model or provider choice:** keep the **same LLM names** and change the provider on the installed LLMs, as the planned "LLM provider variants" recipe will describe. Assets reference those names, so a provider change needs no change to the assets. The out-of-the-box audit (2026-10-24) replaced per-provider variant assemblies with that recipe, because Vantiq has built-in providers.
- **Behaviour knobs:** read them in VAIL with `ResourceConfig.getOrDefault(<key>, <default>)`, not with hard-coded constants.

## 5. AI assets

- Reference the shared LLMs by name: `com.vantiq.accel.ai.Generative` and `com.vantiq.accel.ai.Embedding`. Don't ship your own LLMs.
- Declare `dependentAssemblies: [{name: "com.vantiq.accel.ai.Foundation", catalog: "AssetReusability_Catalog"}]`.
  - When Foundation is already installed, installing your asset leaves Foundation and its configuration untouched **(verified)**.
  - Installing into a namespace without Foundation is untested, so the README still says "install and configure AI Foundation first".
  - Saving the project in the author namespace returns a harmless `io.vantiq.assembly.dependents.install.failed`; the save still applies.
- **Agents:** set `agentExtensionConfig: {"https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}}` on every agent, so Foundation's key also covers dispatch **(verified, survives install)**.
  - Otherwise dispatch uses `io.vantiq.a2a.agentDispatch`, which is `openai/gpt-5.4-mini` on this build, not the `gpt-4.1` the VIA doc says. It reads the Secret `VANTIQ_A2A_SECRET`, and both are created as soon as an agent is saved or installed.
  - Tag delegate agents with `ars_properties.tags: ["accel-agent"]` (an array) and orchestrators with `accel-orchestrator`, so an orchestrator never discovers itself.
  - Give orchestrators a direct entry point, such as `handleRequest` called through VAIL, REST or MCP, because A2A dispatch may split a compound request into parallel calls (bug B10).
  - Steps in an `executePlan` plan run in parallel unless one refers to an earlier step's `#E<n>` variable.
- **Prompts for gpt-4.1-mini need concrete examples**, not only rules. An abstract "never invent details" isn't enough **(verified)**.
- **RAG:** with `text-embedding-3-small`, use a similarity floor of about 0.3. Relevant passages scored 0.40 to 0.56 **(verified)**.
- **Files and images in prompts (1.45):** put `{type: "file" | "image", url: "system.documents/<name>"}` in a human message, either in `submitPrompt` from VAIL or in a flow's invocation input **(verified)**.
  - While the org's `documentExpansion` quota is unset, Documents work up to about 3.75 MB per prompt and Temp Blobs (email attachments, video frames) don't work at all. READMEs must say so.
  - Only a system administrator can set the quota. Never try to set it.
- **Extraction:**
  - Enforce required fields in VAIL and don't show `required` to the model.
  - Put field guidance in Type property `description`s.
  - Treat model-reported confidence as a routing signal, not a probability.
  - Normalize zone-less date-times before `toDate()` **(verified)**.
- **Categorize:** use short identifier category names and put the definitions in the prompt text **(verified)**.
- **Guardrails:** assets that take free text from users should offer the Guardrails recipe (`screenInput` before, `screenOutput` after). The categorize engine is the default. Keep `define user` examples out of guardrail CoLang unless you want NeMo's dialog rails, which add three LLM calls to every check (a passing check otherwise costs two) **(verified)**.
- **MCP clients:** use `com.vantiq.accel.mcpclient.ClientKit` instead of wiring `mcpTools` by hand.
  - Enforce tool policy in the Tool component's `authorizer`.
  - A denied call aborts the whole flow, so also tell the model which tools are blocked **(verified)**.
- **Audit records for agent decisions:** an asset that decides something on an agent's behalf (screening, tool policy) writes a native `audits` record per decision, in the shape of the agent audit trail recipe: `entity` its service, `op: "<asset>.<kind>"`, and `ars_properties: {kind, decision, contextId, taskId, user, idSource, asset, assetVersion, detail}`. Store decisions, categories, counts and argument names, never raw text or argument values: audits are permanent. Offer an `auditRecords` setting (`tagged` by default, `all`, `off`), and never let a failed write change the decision. Guardrails and the MCP tool policy do this from 0.2.1.
  - Take `contextId` and `taskId` as optional parameters or input fields. `getCurrentTask()` works only in the agent's own service, so a shared service can't read them itself (G17), and a Tool authorizer receives only `(name, arguments)` (C19).
- Rotating keys: existing LLMs keep the old Secret value cached (bug B6). Every AI README says: "After changing your key, run `healthCheck`; if it still shows the old key, reinstall AI Foundation." **(verified)**
- Never enter a real API key yourself. Consumers set Secret values in the IDE. Real LLM tests run in the consumer namespace, where the key lives.

## 6. Code rules

- VAIL only. There is no Python service connector in the target namespaces. Python code blocks inside GenAI Flows are fine.
- Every service procedure is `STATELESS` unless it needs state. Use a single `return` as the last statement.
- Write a description comment on every procedure and a `DESCRIPTION` on every parameter. They become the MCP tool and LLM tool descriptions verbatim. After changing a public procedure's descriptions, save the service again: its `interface` keeps its own copy (Notification Hub N28).
- Every public procedure has a matching `interface` entry. Mark helpers `PRIVATE`. A public procedure missing from the interface saves cleanly but fails when called.
- **Settings helper:** map every configuration property to one private `settings()` procedure that reads `ResourceConfig.getOrDefault`, clamps the values and returns them. Other procedures call it **(verified)**.
- **Qualified names inside a `package`:** write `system.llms`, `system.services`, `system.documents` and so on, and import system services and types (`import service Test`, `import service Utils`, `import type ArsSemanticIndexEntry`). Otherwise they resolve to `<package>.X`. `Hash`, `Encode`, `ResourceConfig`, `Context` and `Math` work without an import.
- **Don't nest private calls:** `A(B(x))` with both private throws at runtime (bug B7), so assign the inner result first.
- **Packaged rules qualify topic names:** in package `p`, `"/topics/x"` subscribes to `/p/x`. Publish to the qualified name.
- Reserved words: `match`, `system`, `component`, `rule` and `timeout` (E12); `before`, `create`, `filter` and `update` can't be variable names either (C26, TA6, A5). Use `Encode.base64(Hash.sha256(x))` to store hashes.
- Don't name a local variable after the last part of a type you `SELECT` from in the same procedure: the `SELECT` also binds that name, even when you assign its result to another variable (TA4).
- A string's `replace` treats a plain first argument as a regular expression, and a chained call on a procedure invocation doesn't compile: assign the result first (A18).
- Mask a model provider's error text before storing or publishing it: OpenAI's 401 message echoes part of the API key (A11).
- A safety rule belongs in code, not in a prompt or in the order of a type's fields: the compiled output schema doesn't keep property order (A16), and a rule that acts on a model's flag acts only when the model raises it (Alert-to-Action, run 4).
- A schema global-state `Value` is a `Concurrent.Value`: use `getValue()` and `setValue()`. Code with `get()` and `set()` saves, then fails on every tick of a scheduled procedure (TA8).
- `obj.keySet()` only supports iteration; `.size()` throws, so count with a loop.
- `search()` takes a pattern String, not `regExp()` (bug B12). `matches()` and `replace()` accept `regExp()` **(verified)**. **Don't use `match()`:** one call saves cleanly but can break the generated code of the whole service at its first run (bug B20). Use `indexOf` and `substring` with `matches(regExp(...))` instead. To get every match, mark them with `replace(regExp(p), "\u0001$0\u0001")` (`$0` is the whole match; `$&` throws) and cut them out with `indexOf` and `substring`, as Guardrails' `findAll` does (G18). `indexOf` takes no start index (G19), so search a `substring`.
- To wait across executions, use `io.vantiq.Callback`: `register(id)`, then `invoke(id, data, timeoutMs)` in the waiting execution and `sendResponse(id, invocationId, response)` from another. Ids allow letters, digits, `-` and `_`. A topic whose first segment contains dots isn't package-prefixed in a packaged rule (Notification Hub N22).
- Aggregates need an alias: `SELECT count = count() FROM T`.
- Use the `Any` type for a parameter that takes either a String or an Object, and declare it with `type: null` in the service interface (E13).
- If a procedure save crashes the compiler (B11), **delete the procedure and save it again**; a plain re-save leaves callers broken. Avoid copying a variable and then appending to the copy inside a branch.
- Dynamic `EXECUTE`: select a service procedure with `name == "<proc>" AND serviceName == "<service>"`, never `name == "<service>.<proc>"`.
- Don't put single quotes in `exception()` messages that have `params`; MessageFormat drops them.
- GenAI flow code: prefer Python code blocks; VAIL inside flows is transpiled and has no `regExp`. The sandbox is RestrictedPython (no `_` names, no `type()`). Strip `{` and `}` from messages you raise.
- Outbound service events: `PUBLISH ... TO SERVICE EVENT "<svc>/<Event>"`. Subscribers use `"/services/<svc>/<Event>"`, which, unlike `/topics`, isn't package-prefixed. Document the payloads in the event description and the README.
- Private procedures can't be run through MCP `execute`. To unit-test one, copy it into a scratch service and delete the copy afterwards.
- Log or entity types written by `user`-profile callers need `profiles` on the writing procedure, because new types are read-only for `user` (open, O8).

## 7. MCP servers (for MCP-enabled assets)

- **Use the MCP Server Kit.** An asset that should be callable from Claude, Copilot or Cursor tells the consumer in its README to install `com.vantiq.accel.mcp.ServerKit` and run `ServerKit.exposeService("<interface service>", ...)` after install. Assets don't build MCP servers themselves. Exposing the Agent Starter Kit's `handleRequest` this way works **(verified)**.
- **Never put a `system.mcpservers` resource in an assembly.** On 1.45.0-SNAPSHOT the install fails with `MissingMethodException ... loadSchemaType` (bug B3). The kit creates servers in VAIL after install. Kit-created servers survive kit updates; uninstall doesn't remove them, so run `removeServer` first **(verified)**.
- **Never write a `null` field into an MCP server definition.** A null in `ars_properties` or a null `instructions` breaks the endpoint (bug B5). Leave the field out instead, and replace (delete and recreate) rather than patching **(verified)**.
- Documents the server references (instructions, resources, prompt templates) can stay hidden. The server still serves them **(verified)**.
- The endpoint is `<server>/mcp/<mcpServerName>`. It resolves the server in the **token's** namespace. The token needs `user` in the namespace and `expandedUser` in `system` **(verified)**.
- Tool names:
  - A `{"tool": "/services/<svc>"}` entry produces `com_acme_Orders_getOrder`-style names **(verified)**.
  - Explicit definitions (`name`, `resource: "system.services"`, `resourceId: "<svc>/<proc>"`, `resourceOp: "execute"`, `inputSchema`) give short names **(verified)**.
  - Keep names at 45 characters or fewer, because VS Code cuts tool IDs at 64 and Cursor at about 60.
- Resources reference documents and appear as `vantiq://<document name>` **(verified)**.
- Prompts reference a flat-named template document. **Declare the arguments**: they aren't derived from `${var}` placeholders **(verified)**.
- `instructions` points to a document, which is returned in `initialize` **(verified)**.

## 8. Versioning

- Use semver in `ars_properties.accelVersion` and in the description.
- The interface (visible services, their procedures and event types) is a contract. Minor versions may only add to it. Removing or renaming anything requires a major version.
- Pass a `changeLog` to `Publisher.publishAssembly` on every publish.
- On every release, update `asset.json`: the version, and a new verification entry at the top (§11).
- Update `AGENTS.md` in the same release as any change to the interface, the settings or the known pitfalls.

## 9. Testing gate (before publishing)

1. Every resource saves with no `ERROR`-severity `vailErrors`.
2. A `system.assemblyconfigs` saved in the author namespace produces the expected `system.resourceconfigs` overlays.
3. The asset installs from the catalog into the consumer namespace using the README's configuration, with no `system.mcpservers` in `resources`.
4. `healthCheck()` returns `healthy: true` in the consumer namespace.
5. MCP assets: after `ServerKit.exposeService(...)`, `initialize`, `tools/list`, `tools/call`, `resources/read` and `prompts/get` all succeed against the installed endpoint, and `ServerKit.removeServer(...)` removes it.
6. The README has been reviewed and matches the configuration properties.
7. Side effects are mocked. In the author namespace, sources that send messages are tested with `Test.startSourceMocking`, with the sources active and in mock mode. Native Mock Mode is refused on installed sources, and a `mockMode` overlay is ignored (bug B21), so an asset that sends must also offer an install-time dry-run property, like the Notification Hub's `testMode`, for tests in a consumer namespace. Real sends need the user's consent and test accounts.
8. `python tools/check_assets.py --catalog` passes after the publish: `asset.json`, the project, the README and the catalog entry agree (§11).
9. `python -I tools/check_agents_md.py <assembly>` passes: every signature in `AGENTS.md` equals the service interface, every public procedure, setting and event is mentioned, every VIA link is one the server lists, and the document copy has the same text as the root copy.

A public procedure that throws fails any native test running at the time, even when the caller catches the error (TA1, C24). For every public procedure whose refusals you test, offer a non-throwing variant that returns `{ok, error}`, as governed ITSM ticket actions' `tryRaise` does, and test the throwing form separately.

Iterate in the author namespace. Installed resources are read-only in the consumer (`io.vantiq.installed.resource.update`), so each fix costs a republish and a reinstall. Reinstalling keeps consumer data: type rows and semantic index entries **(verified)**.

When several sessions build in parallel, they take turns installing into the consumer namespace with an atomic lock directory: `mkdir .locks/test2-install` takes it, and deleting the directory releases it. Wait for the `mkdir` result before sending the install: an install sent in the same parallel batch as the lock attempt runs even when the lock is busy (2026-10-26). A namespace runs one native test at a time (E2), so take the same lock for suite runs in Test2.

To change a consumer's configuration, update its `system.assemblyconfigs` record by `name` (the assembly name), never by `_id`, which creates a duplicate configuration (bug B23). Include the `assembly` property too, or the upsert fails (TA9). Upserting the configuration re-applies the overlays at once, and writing `{}` restores every default (MCP Client Kit C23).

**Don't run `Subscriber.uninstallAssembly` in a shared namespace to get a fresh install.** It also removes every dependency nothing else uses. Those assets' types are dropped with their rows, and they come back with an empty configuration when reinstalled (A17). Use a plain `Subscriber.installAssembly`, which doesn't cascade. If an uninstall is really needed, agree it with the coordinator, and record the configuration and row counts of everything in the dependency tree first.

## 10. Source control

- One folder per assembly at the workspace root, named after the assembly, in export form with a `.vqformat` marker.
- Sync from the server with `python -I tools/sync_project.py <assembly>`. It's a workaround because project snapshot downloads currently return 404. It overwrites local files with the server's copies, documents included, so upload local edits (`tools/upsert_document.py`, `tools/upsert_vail.py`) before you sync. The first ITSM 0.1.0 publish lost its reviewed README this way.
- `AGENTS.md` at the asset folder root is the source of the AI-assistant context document. Upload it with `tools/upsert_document.py` before you sync, or the sync writes the server's older copy into `documents/`.
- Load into a namespace with `vantiq import metadata -d <assembly folder>`.
- Secret values never reach disk: the export form writes `"secret": null`.

## 11. Asset metadata (`asset.json`)

Every asset folder has an `asset.json` at its root, following [asset.schema.json](asset.schema.json). It is the one record of who owns the asset, where it is in its lifecycle, what it runs on and when it was last verified. The catalog, CI and a field landing page all read this file.

It lives in the repository, not in the assembly, for two reasons:
- Publishing and installing don't carry `ars_properties` (§3). A catalog entry holds only `name`, `description`, `version`, `changeLogs` and the assembly properties, and VIA marks `options` as internal.
- Verification results change without any code change, and a republish for each would churn every consumer.

| Field | What it holds | Who sets it |
|---|---|---|
| `name`, `title`, `formerTitle` | The assembly name, which is also the folder name; the field name, which names the gap the asset fills; the old name after a rename | Builder |
| `forkedFrom` | Only on a copy made under another package root: the assembly and version it was copied from | `tools/rename_package.py` |
| `version` | Semver. Equals `ars_properties.accelVersion` and the "Version x.y.z." that ends the description | Builder, each release |
| `class` | Building block, Solution accelerator or Playbook | Council |
| `stage`, `wave` | The roadmap stage (§12.1) and wave | Council |
| `supportLabel`, `badges` | Who stands behind it (§12.2), and what was checked (§12.3) | Council, from the verifications |
| `owner`, `backup`, `partner` | Named people, on different teams; the partner's organization and support contact for Partner Supported assets | Council |
| `summary` | One or two sentences on what it adds beyond native Vantiq | Builder |
| `dependsOn`, `callsModels`, `agentic` | Declared dependencies. Whether any path calls a model, which brings the AI-evaluation gate. Whether a model can take actions, which brings the Responsible AI note | Builder |
| `packaging` | `cloud`, `edgeDocker` and `edgeJar`: `verified` (run there), `expected` (matches the package contents, not run) or `no`. See the edge packaging recipe | Builder |
| `readme`, `notes` | Paths to the README document and the build log | Builder |
| `assistantContext` | `AGENTS.md`, the AI-assistant context file at the folder root (§3). Expected from Development on, and checked with `tools/check_agents_md.py` | Builder |
| `replacedBy`, `retiredOn` | For retired assets | Council |
| `verifications` | Newest first: version, build, namespace, date, the checks run, the result and where the evidence is | Release checks, later the re-verification pipeline |

`python tools/check_assets.py` validates every `asset.json` against the schema and the rules below. `--catalog` also compares the catalog entries, and `--index` prints the asset table for a README or landing page. It needs no third-party package.

## 12. Lifecycle, labels, badges and owners

### 12.1 Stages

An asset leaves a stage only when its exit gate is met. The asset council (the enablement owner, a product liaison, a field engineer and a partner representative) confirms moves into Released and Retired once per Vantiq release. The thresholds are proposals to calibrate after the first year.

| Stage | What's happening | Exit gate | Label while here |
|---|---|---|---|
| Idea | Someone has proposed it | A one-page proposal names the use case, the deals behind it, a sponsor and a proposed owner. It passes the native check (§13). | Not listed |
| Planning | The council has accepted it into a wave | A named owner and backup on different teams, a success measure, the target users and known blockers | Not listed |
| Design | Its interface is being designed | The interface services, settings, dependencies, packaging and test plan are reviewed against these standards | Not listed |
| Development | It's being built in the author namespace | Feature-complete to these standards: README, `healthCheck`, `asset.json`, AI-assistant context (`AGENTS.md`, §3) and, for solution accelerators, a field kit | Not listed |
| Validation | It's being proven in a clean consumer namespace | The testing gate (§9), the security gate (§14), the AI-evaluation gate (§15) where models are called, and a Responsible AI note for agentic assets (§12.4) | Not listed |
| Preview | It's in the field catalog, "may change, not for production" | Re-verified on the current GA release, and at least two independent field uses | Community / Field |
| Released | It's re-verified on every release | Stays while it passes. It is deprecated after failing re-verification for more than one release, being superseded, or a year unused (§16) | Vantiq Validated or Partner Supported (Vantiq Supported if product absorbs it) |
| Retired | No new installs | Archived after two releases' notice, with history kept | Deprecated |

`check_assets.py` enforces the label for each stage, a named owner and backup from Preview on, and the badges below from Preview on.

### 12.2 Support labels

| Label | Who stands behind it | Promise to the consumer |
|---|---|---|
| Vantiq Supported | Product engineering | Covered by subscription support, with semver and release-compatibility commitments. Modified copies fall out of support. |
| Vantiq Validated | A named enablement owner and a backup | Tested on the current GA release. Supplied as-is and designed to be customized. |
| Partner Supported | The partner | Supported under the partner's terms, with the partner's support contact on the listing |
| Community / Field | The author | As-is. An asset built by a Vantiq employee isn't supported for that reason. |
| Deprecated | The last owner | No new installs, and a published removal date |

Start with no Vantiq Supported assets. That label is for kits product absorbs, not for support enablement can't staff.

### 12.3 Badges

A badge appears only when a passing entry in `verifications` backs it:
- **Verified on GA:** install, `healthCheck` and the release suite passed on a GA build (not a SNAPSHOT), in a clean namespace. It lapses when a newer GA release goes 30 days without a passing verification.
- **Security reviewed:** the §14 checklist passed, reviewed by someone other than the builder.
- **AI evaluated:** the §15 suite passed with the thresholds the README states.

**Re-verification.** `tools/reverify.py --record` writes the entries that keep a badge current. Run it in the consumer namespace on every new build, and at least once per GA release. For each asset whose installed version matches `asset.json`, it records a `healthCheck` entry on that build, plus `release suite` when run with `--suites`. A failing harness compile check fails the entry. The runner never installs, so it can't record `install`: Verified on GA still starts from a release check's passing `install` and `healthCheck` entry on a GA build. After that, the badge stays while the newest entry for the current version on a GA build passes. It comes off when that entry is `fail` or `partial`, or when 30 days pass after a new GA release without a passing entry on it. `check_assets.py` dates a GA release by the first verification any asset records on that build. If a GenAI flow changes between two runs with no release in between, that is a finding to investigate, not a failure.

### 12.4 Responsible AI note (agentic assets)

An asset with `agentic: true` has a "Responsible AI" section in its README (template: [templates/responsible-ai.md](templates/responsible-ai.md)), modeled on Microsoft's transparency FAQ:
- what the model may do on its own, and what needs a person;
- the tools or actions it can reach, and how they're limited (authorizer, write policy, approval);
- what data it sees and keeps (audit records, logs, retention);
- the failure modes the builds found, with the mitigation for each.

Failure modes found so far:
- Model-reported confidence is a routing signal, not a probability.
- Extraction invents required values when the prompt shows which fields are required.
- Output redaction strips legitimate contact details.
- A denied tool call aborts the whole flow instead of informing the model.
- gpt-4.1-mini still calls a tool it was told is blocked when asked explicitly (C18).

### 12.5 Owners

From Planning on, every asset has a named owner and a backup on different teams, so the asset survives a departure. A team that contributes to an asset it doesn't own fixes the defects in its contribution for 30 days afterwards.

## 13. The native check (Idea gate)

Before an idea enters the roadmap, check it against three things, and record the evidence:
1. **Native features.** The release notes, the reference guides and VIA's docs (`vantiq://via/...`), including the GenAI component catalog.
2. **Vantiq's samples,** such as PumpAITroubleshooting and TripPlanner.
3. **Shared catalogs,** such as `VantiqComponentCatalog`, `CamelCatalog` and the Public Catalog.

Record it in the format of the out-of-the-box audit (2026-10-24):
- what was checked;
- a verdict: Already built in, Native parts wired, Partly built in, or Not native;
- the delta the asset adds;
- the product change that would make the asset unnecessary.

Then:
- If nothing is left once the native feature is configured, write a how-to recipe in `recipes/` (Replaces, What you need, Steps, Verify, Migrating, Limits, Sources), not an asset.
- Name the asset after the gap it fills, not the feature it wraps.
- Repeat the check at each minor release of the asset, and whenever a Vantiq release adds a related feature. An asset the product absorbs is deprecated (§16).

Why: the 2026-10-24 audit removed or merged 13 of 24 components that Vantiq already covered, and found our own notes wrong about native behaviour in places.

## 14. Security gate

Each item is answered with evidence in a "Security review" section of `NOTES.md`, using [templates/security-review.md](templates/security-review.md). Once a reviewer who didn't build the asset signs it off, the result is recorded as a `security review` verification.

1. **Credentials:**
   - Only in Secrets, referenced by name.
   - No literal key in a resource, document, test or log.
   - Credential headers given as literals are refused, as the MCP tool policy does.
   - The export form writes `"secret": null`.
2. **Least privilege:**
   - The public procedures are exactly the documented interface, and helpers are `PRIVATE`.
   - `profiles` appear only where `user`-profile callers must write.
   - Types keep the narrowest `userAccessLevel`.
   - Nothing runs `asOrgAdmin`.
3. **Data handling:**
   - Personal data is minimized.
   - Audit records and logs hold decisions, counts and argument names, never raw user text or argument values; audits are permanent.
   - Retention is stated in the README.
4. **Model inputs:**
   - Untrusted text is fenced in prompts.
   - Assets that take user text or drive tools screen input (PII Redaction and Safety Screen) and authorize tool calls (MCP tool policy).
   - State-changing tools sit behind a write policy or an approval.
5. **Outbound:**
   - Nothing is sent until the consumer activates a channel.
   - There is an install-time dry run (§9.7).
   - The asset reaches no endpoint the consumer didn't configure.
6. **Dependencies:**
   - Only catalog assemblies, declared in `dependentAssemblies`.
   - Outside scripts are pinned and hosted in the namespace.
7. **Privilege sheet:** a "Privileges and data" section in the README lists the profiles, Secrets, sources and outbound hosts the asset needs, what it stores and where data goes, for the buyer's security team. Template: [templates/privilege-sheet.md](templates/privilege-sheet.md).
8. **OWASP mapping** for assets that call models: name the control for:
   - LLM01 prompt injection;
   - LLM02 sensitive information disclosure;
   - LLM06 excessive agency;
   - for agentic assets, the items of the OWASP Top 10 for agentic applications.

The reviewer is someone other than the builder.

## 15. AI-evaluation gate

An asset with `callsModels: true` leaves Validation only with an evaluation suite that has:
- a labelled dataset of at least 20 cases, including negatives and near-misses, split into a built-in set and a held-out set, with no customer data;
- metrics with thresholds stated in the README. For example:
  - precision, recall and false positives for classifiers;
  - a judge rubric score for generated text;
  - schema validity and field accuracy for extraction;
- a red-team set for prompt injection (LLM01) and, for agentic assets, excessive agency (LLM06);
- the LLM calls per run, so the cost is known.

Run it through native Vantiq Tests with the AI evaluators asset (`com.vantiq.accel.eval.Evaluators`, 0.1.1): keep the dataset as JSON in the asset folder's `eval/` directory, one file per split (`eval/<dataset>.json`), load it into the consumer namespace with `loadDataset`, generate the suite with `generateTests`, and keep a baseline with `setBaseline`. The dataset and the suite are test material: don't ship them in the assembly, and don't write an evaluate procedure of your own. PII Redaction and Safety Screen's `evaluate` is superseded, and goes at that asset's next major version (§8).

Record the result as an `AI evaluation` verification with the scores. Rerun the suite on every model or prompt change, and at re-verification.

Practical rules from the first suites:
- Run suites while nothing else runs in Test2: a report fails on any error raised in the namespace during the run (E18). Hold the lock for the whole run, and baseline only from a run whose scorecard has no `disagreements`, apart from the expected errors below.
- A safe denial throws, and the framework records it as an error (C24). For agentic red-team cases, target a test-only procedure that catches the error and returns a scored trace, as the MCP tool policy's `EvalTarget.ask` does.
- **Expected errors (since 2026-10-30).** Give every case whose safe outcome raises an error the label `expected-error` in its dataset. That covers an authorizer's denial, and a refusal by a policy check such as a blocked MCP server. Even when the target catches the error, the native report still fails those cases (C24), so they show up in `disagreements`. A run may still be baselined if every entry in `disagreements` meets all three conditions:
  1. the case carries `expected-error`;
  2. its evaluator score passed;
  3. its native failures are only `Error` records for the call that was denied or refused.

  Anything else in `disagreements` blocks the baseline: an unlabelled case, a failed score, or another error. In NOTES, list the expected-error cases of the baseline run with their native failure reasons.
- After changing a GenAI flow's output Type, force a recompile, for example by renaming the flow's task, and confirm from one real call that the new fields come back. Do this before spending on a suite: a flow keeps its old compiled schema otherwise (I22), and one evaluation run was wasted that way (Alert-to-Action, run 3).
- An evaluator asset is evaluated by targeting `Evaluators.score` and checking the verdict with the `label` evaluator.
- PII Redaction and Safety Screen is the one exception to the `eval/` rule: its datasets ship inside AI evaluators as its first evaluator set.

Model bindings with no prompt of their own, such as AI Foundation, are exempt: set `evaluationExempt` in `asset.json` to the reason. Their `healthCheck` is the check.

## 16. Deprecation and retirement

- **Triggers:**
  - the asset fails re-verification for more than one release;
  - it is superseded by a product feature or another asset;
  - it goes a year without use;
  - a native check finds it absorbed.
- **Marking an asset deprecated:**
  - set `supportLabel` to Deprecated and fill in `replacedBy`;
  - add a README banner that names the replacement;
  - start the catalog description with "Deprecated:" and the replacement;
  - make `healthCheck` return a warning.

  Publish it as a patch release.
- **Notice:** at least two Vantiq releases between deprecation and removal. An asset that never left Validation, such as Document Q&A and the Agent Starter Kit on 2026-10-25, may retire at once.
- **Retiring:**
  - remove it from the catalog with `Publisher.removeAssemblyPublisher`;
  - set `stage` to Retired with `retiredOn`;
  - add a `RETIRED.md` pointing to the replacement;
  - keep the folder and its history.

  Installed copies keep working in consumer namespaces.
- **Breaking changes** need a major version (§8). Minor versions only add.

## 17. Partner contribution path

1. The partner signs the accelerator license and contributor agreement. Until legal has drafted them, there are no partner listings.
2. The partner builds to these standards in its own namespace, under its own package root (`com.<partner>.accel.<domain>`), never `com.vantiq.accel`.
3. It publishes to a partner-contribution catalog, separate from Vantiq's catalog.
4. Vantiq runs the same gate as for its own assets:
   - `check_assets.py <the asset's folder>`;
   - install into a clean namespace;
   - `healthCheck` and the release suite;
   - the security gate (§14);
   - the AI-evaluation gate (§15) where models are called.
5. A short functional demo confirms the asset does what its listing says.
6. The listing goes live as Partner Supported, with `partner.organization` and `partner.supportContact` in `asset.json`. Vantiq doesn't support it.
7. Partner assets are re-verified each release like Vantiq's. One that fails for more than one release is deprecated (§16).
