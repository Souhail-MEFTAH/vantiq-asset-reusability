# 1.45 Test Findings

Server: test.vantiq.com, build `1.45.0-SNAPSHOT` (commit `fefd558`, 2026-10-10). Tested 2026-10-18 and 2026-10-19 UTC.

The server has since moved to a newer snapshot: `Context.buildInfo` reports commit `59dfc4d`, built 2026-10-22. The agent audit trail recipe recorded that build on 2026-10-25, so checks from then on ran on it. The bugs B1 to B14 were found on `fefd558`, and not all of them have been rechecked since. The server ran `df21f4c` (built 2026-11-03) by 11 November, and `11bf5b9` (built 2026-11-10) on 15 November; B24 and the outside-agents recipe were found on those builds. On 2026-11-15 the product package rechecked about 30 items on `11bf5b9`. Entries below note what changed, and [PRODUCT-REPORTS.md](PRODUCT-REPORTS.md) gives every item's recheck status.

Namespaces: `AssetReusability_Test` (author, publisher), `AssetReusability_Test2` (consumer), `AssetReusability_Catalog` (catalog host).

On 2026-12-08 the assets were also loaded, published and installed on dev.vantiq.com, which runs release 1.45.0 (commit `82eef0d`, built 2026-12-05). What that showed is in [Behaviour confirmed on dev.vantiq.com](#behaviour-confirmed-on-devvantiqcom-release-1450-2026-12-08). Everything else on this page was found on the pre-release builds above and hasn't been rechecked on 1.45.0 unless an entry says so.

## Bugs to report to product

### B3. An assembly that contains an MCP server can't be installed (blocker for MCP assets)

- **Steps:** Put a `system.mcpservers` resource in an assembly's `resources`, publish it with `Publisher.publishAssembly`, then run `Subscriber.installAssembly` in another namespace.
- **Actual:** `groovy.lang.MissingMethodException: No signature of method: loadSchemaType for class: io.vantiq.modelmgr.services.ProjectHelper is applicable for argument types: (String) values: [io.vantiq.mcp.ResourceDefinition]`. Nothing is copied, but the failed install stays in the member's `system.catalogs.requestedEntries`.
- **Expected:** The MCP server is installed (hidden, since it can't be visible).
- **Control:** The same assembly without the `system.mcpservers` resource installs cleanly (`com.vantiq.accel.mcptest.McpServerTest` v0.0.1 failed, v0.0.2 installed).
- **Workaround (verified):** Ship the MCP server definition as code. A setup service in the assembly runs `UPSERT system.mcpservers(def)` (`createServer()`) and `DELETE system.mcpservers WHERE name == ...` (`removeServer()`). The consumer runs `createServer()` once after install.

### B5. A `null` value in an MCP server definition breaks its endpoint

- **Symptom 1, a null inside `ars_properties`** (for example `toolPrefix: null`): every MCP call to that server fails with `com.accessg2.ag2rs.data.duplicate.object.found: More than one instance of type: ArsMcpServer with qual: [ars_namespace:<ns>] was found`. That happens as soon as the namespace has two or more MCP servers, so the lookup appears to lose its name filter. Removing the null fixes it at once.
- **Symptom 2, top-level `instructions: null`**: `initialize` fails with `NullPointerException: Cannot invoke "java.util.Map.get(Object)" because "docRef" is null`. Leaving `instructions` out entirely works.
- **Workaround (in MCP Server Kit 0.1.1):** never write null fields. Re-run by deleting and recreating the server rather than patching it, so nothing ever has to be cleared with null.

### B6. Existing LLMs keep using a Secret's old value after it changes

- **Steps:** The LLM `com.vantiq.accel.ai.Generative` in `AssetReusability_Test2` uses the Secret `OpenAIKey` (through the assembly configuration). The user replaced the placeholder value with a real key at 03:34 UTC.
- **Actual:** At 03:35 and 03:35:16 every call still failed with `Incorrect API key provided: UNSET`, the old value. An unchanged re-save of the LLM didn't help, because no new version was written. A **brand-new** LLM referencing the same Secret worked at once, so the new value was live and the old one was cached per LLM in the GenAI Flow service.
- **Workaround (verified):** Reinstall the assembly that owns the LLM (`Subscriber.installAssembly` with the same configuration). `healthCheck` was `healthy: true` right after. For LLMs you own, saving a real change should have the same effect. This is untested; how long the cache lasts on its own is also unknown.
- **Impact:** Every AI asset's README should say: after changing your key, reinstall AI Foundation, or check `healthCheck` and reinstall if it still reports the old key.

### B1. An MCP prompt fails when its template document name contains `/`

- **Steps:** Create a `system.mcpservers` definition with a prompt whose `prompt` is `/documents/com/vantiq/accel/mcptest/summarize-prompt.md`, then call `prompts/get` with `name: "summarize"`.
- **Actual:** `{"code":-32602,"message":"Prompt 'com' not found."}`. `prompts/list` shows the prompt, and an unknown name returns a different error, so the name lookup works. The template reference seems to be cut off at the first `/`.
- **Expected:** The rendered prompt messages.
- **Control:** The same template under the flat name `com.vantiq.accel.mcptest.summarize-prompt.md` renders correctly. `instructions` and `resources` documents with nested names work.
- **Workaround:** Give prompt template documents flat names.

### B2. The project snapshot ZIP can't be downloaded

- **Steps:** Call the MCP `snapshot` tool with `resource: "projects"` and `namespace: "AssetReusability_Test"`, then GET the returned `/snapshots/<ns>__snapshot__<id>.zip`.
- **Actual:** HTTP 404 `Resource not found`, both with and without a bearer token.
- **Workaround:** `tools/sync_project.py`, which exports each project member with `select`, `options.export: true`.
- **Recheck 2026-11-15 (`11bf5b9`):** only project snapshots (`.zip`) still return 404. A type snapshot (`.dmp`) downloads without a token.

### B7. Nesting one private procedure call inside another fails at runtime

- **Steps:** Write `Svc.summarize(Svc.attempt(x))`, with both procedures PRIVATE STATELESS in the same service.
- **Actual:** It compiles, then throws `ClassCastException: class java.util.LinkedHashMap cannot be cast to class io.reactivex.rxjava3.core.MaybeSource` after the inner call completes. The error record points at the outer public call site, because private procedures get no record of their own, so the cause is hard to find.
- **Workaround:** Make the calls in two statements, `var r = Svc.attempt(x)` and then `Svc.summarize(r)`. (Notification Hub, N6.)
- **Recheck 2026-11-15 (`11bf5b9`):** narrower now. Nesting two private procedures that do no I/O works. It still fails when the inner private procedure does I/O (a `SELECT`) or the inner call is public (TA5), and the message now names `java.lang.String`. Keep the workaround.

### B8 (minor). `UPDATE system.sources(...)` in VAIL throws NullPointerException

- `UPDATE system.sources(active: true) WHERE name == x` throws a `NullPointerException` in `NameUtils.parseNameWithPackage`. `UPSERT system.sources(name: x, active: true)` works. (Notification Hub, N7.)
- **Recheck 2026-11-15 (`11bf5b9`):** still fails; the message now reads "Cannot invoke String.lastIndexOf(String) because name is null".

### B9 (docs). VIA agent documentation is out of date

- `vantiq://via/agents/context/trip-planner-walkthrough.md` is listed in the agents manifest but returns "Resource not found".
- The agent prerequisites doc says `io.vantiq.a2a.agentDispatch` uses `openai/gpt-4.1`. On this build it is `openai/gpt-5.4-mini`, and it's created, together with `VANTIQ_A2A_SECRET`, as soon as an agent service is saved or installed, not on first dispatch. (Agent Starter Kit, F2 and F13.)

### B10. Agent dispatch splits a compound message into parallel calls of the same skill

- "Log X, then tell me which items are open", sent to an orchestrator with one `handleRequest` skill, became two concurrent `handleRequest` calls ("Create ..." and "List ..."), and the two halves raced. This happened with the `planning` algorithm and with `tools`, with gpt-4.1-mini as the dispatch LLM, even with a skill description saying "call exactly once, never split".
- **Workaround:** Expose a direct entry point (`Orchestrator.handleRequest` called through VAIL, REST or MCP) for compound requests. (Agent Starter Kit, F14.)

### B11. A procedure save can crash the compiler and leave a broken procedure behind

- **Steps:** Inside one `else if` chain, write `var candidate = s` and then `candidate = candidate + "T00:00:00Z"`, followed later in the procedure by `s = matched`. Each block compiles on its own; together the save fails.
- **Actual:** The save fails with the server exception `java.util.NoSuchElementException: Cannot call inject() on an empty iterable without passing an initial value`. The failed save still stored the procedure (`ars_version` went up). Callers then failed with "procedure ... could not be found", **even after a clean re-save of the fixed version.**
- **Workaround:** Don't copy the variable; append the suffix inline. If a save crashes, **delete the procedure and save it again**. (Document Intake, I3.)
- **Recheck 2026-11-15 (`11bf5b9`):** still reproduces. The stored procedure now returns `true` to its callers instead of being reported missing, and a clean re-save of the fixed version recovers it without a delete. The I13 save failure (`SELECT count()` without an alias) leaves the same kind of procedure behind.

### B12 (docs). `search()` doesn't take a `regExp()` pattern

- `str.search(regExp(p))` throws `MissingMethodException: ... search(String, java.util.regex.Pattern)` at runtime, although the VIA type-procedures doc says the pattern is made with `regExp()`.
- `search("pattern string")` works. `matches()`, `match()` and `replace()` all accept `regExp()`. (Document Intake I5, Guardrails G4.)
- Corrected 2026-10-20: G4 also listed `matches()`. A scratch procedure in Test showed that `"a@b.co".matches(regExp(p))` returns `true`, a non-matching string returns `false`, and `matches()` with a String works too. Only `search()` throws. Notification Hub's `Hub.validate` relies on `matches(regExp(...))`.

### B13 (minor). Smaller runtime surprises

- `obj.keySet().size()` throws `MissingPropertyException: builtinServiceJava for java.util.LinkedHashMap$LinkedKeySet`. A key set only supports iteration. (I4)
- `SELECT count() FROM T` with no alias fails at save with "The operator: null is not valid in an expression". `SELECT count = count() FROM T` works. (I13)
- JSON mode isn't reachable through VAIL `submitPrompt`: `runtimeConfig.response_format`, top-level or in `model_kwargs`, is accepted and ignored, and replies still arrive in code fences. Structured output is available through the GenAI flow LLM component instead (`outputType: Json`, `outputTypeSchema: <Type>`), which sends OpenAI a strict-mode schema and works with document and image references; but the schema is fixed when the flow is saved (I17), a list of a nested Type breaks it (B15) and runtime `max_tokens` is ignored with it (B16). (I2, revised 2026-10-25)
- An error raised from a GenAI code block whose message contains `{...}` fails with `Failed to find expected dict key`, because the message is treated as a template. (G7)
- `exception(code, msg, params)` with a non-empty `params` drops single quotes from the message (MessageFormat escaping), and the quote also stops the substitution after it: `exception("x", "can't open {0}", ["the valve"])` gives "cant open {0}" (recheck 2026-11-15). (C6)

### B14. NeMo's input rail ignores a custom block message

- A custom CoLang subflow that runs `execute self_check_input` and then `bot inform input blocked` never shows its own message; the built-in action answers `bot refuse to respond` itself. The same pattern with `execute self_check_output` does use the custom message.
- **Workaround:** Override `define bot refuse to respond` to detect input blocks. (Guardrails, G9.)

### B15. A list of a nested Type breaks the structured-output schema

- In the JSON schema Vantiq generates for a `multi` property typed with another Type, the item's `properties` and `required` sit beside `items` instead of inside it.
- So an LLM task's `outputTypeSchema` can't contain a list of a Type, at any depth: OpenAI rejects the schema with HTTP 400 before generating anything, at no cost. A single nested Type, a `String` list, optional properties and a top-level `Type[]` all work.
- **Workaround:** Extraction Review Queue 0.2.0 extracts into a top-level `ExtractedField[]` and keeps its own Type-to-schema converter. (Document Intake I16.)
- **Recheck 2026-11-15 (`11bf5b9`):** the generated `_schema` now nests the item's `properties` and `required` inside `items`, so this is probably fixed. Confirm with one structured-output call once B24 is fixed; the Extraction Review Queue can then drop its converter.

### B16 (minor). Runtime `max_tokens` is ignored with structured output

- An LLM task with `outputType: Json` and an `outputTypeSchema` ignores runtime `config.max_tokens` (15 still returned about 60 tokens). With `outputType: String`, `max_tokens: 10` cuts the reply off. `config.llm_name` is honoured in both cases. (Document Intake I18.)

### B17. `@secrets(...)` in an MCP header isn't resolved in a runtime override

- An MCP connection header such as `Authorization: Bearer @secrets(<name>)` works in a flow's saved configuration (McpList listed the tools, HTTP 200). The same header in a runtime `config.mcpServers` or `config.mcpTools` override gets HTTP 401, so it is most likely sent unsubstituted. A REMOTE source sending the same header got 200, so the token was valid.
- A missing Secret name fails silently with 401 at runtime, where a REMOTE source raises "secrets resource could not be found".
- VIA's `tool.md` and `mcp-list.md` document both runtime overrides and `@secrets` headers, without saying they don't combine.
- **Impact:** a shared registry of MCP servers can't hand its connections to flows at runtime; the headers must be saved in each flow. (MCP Client Kit C11, O9.)

### B18. A multi-line literal `PromptFromTemplate` template fails at run time

- A `PromptFromTemplate` task whose template is a multi-line literal String saves without errors, then fails on every run with `SyntaxError: unterminated string literal`. (Cited Q&A recipe, Document Q&A `NOTES.md`.)

### B19. The A2A HTTP endpoint advertises protocol 1.0 but only accepts the older message shape

- An agent's card advertises `protocolVersion: "1.0"`, but `message:send` decodes parts only in the older shape (`"kind"` on each part, `"role": "user"`). A 1.0-shaped message (`{"text": ...}` parts with `"role": "ROLE_USER"`) fails with HTTP 500 "Failed to decode". Outside clients that follow the 1.0 spec can't call Vantiq agents. (Planner agent recipe.)

### B20. One `match()` call can break a whole service's generated code

- A procedure that calls the String method `match(...)` with a `regExp()` saves cleanly, with no `vailErrors`. At its first execution, the **whole service** fails to compile into Groovy (`Unexpected input: '{' ... return Maybe.defer {`), so every procedure in it fails, including ones that never call it.
- **Workaround:** `indexOf` and `substring` with `matches(regExp(...))`. Standards §6 now says not to use `match()`. (Notification Hub N18.)
- **Recheck 2026-11-15 (`11bf5b9`):** not reproduced: `match(regExp(...))` returned directly, or indexed inside an `if`, ran without breaking the service. The original failing code wasn't kept, so a narrower trigger may remain, and the §6 ban stays until someone reproduces or clears it.

### B21. Native Mock Mode can't be used on installed sources

- `Test.startSourceMocking` on an installed source fails with `io.vantiq.installed.resource.update`. A `mockMode` overlay through `configurationMappings` is stored but not honoured: the configured view says `mockMode: false`, and a real send is attempted.
- So mocked tests in a consumer namespace need an install-time dry-run property, which standards §9 now requires. The Notification Hub's 0.1.x `setTestMode` never worked in a consumer namespace for this reason. (Notification Hub N19.)

### B22. A data part without metadata fails a Vantiq agent's task

- An A2A message with a data part that has no `metadata`, built with `io.vantiq.a2a.Part.buildData(data)` in VAIL or sent as a raw `{"kind": "data", ...}` part over HTTP, fails the agent's task with a NullPointerException on `Part.getMetadata()`. Text-only parts are fine.
- **Workaround:** `buildData(data, {})`, or `"metadata": {}` on the part. (Event-to-agent bridge recipe.)
- Related to B19: Vantiq's A2A endpoint serves only `POST <url>/message:send`. JSON-RPC (`POST <url>`, either method name) returns 404 and `/v1/message:send` returns 400, so outside clients set up for A2A JSON-RPC can't call Vantiq agents either.

### B23 (minor). Updating an assembly configuration by `_id` creates a second one

- `update` on `system.assemblyconfigs` with `resourceId` set to the record's `_id` didn't change the record. It created a second configuration for the same assembly, named after that `_id`, although insert and upsert refuse that with `io.vantiq.one.configuration.per.assembly`. Saving it also ran the generator.
- **Workaround:** update an assembly configuration by its `name` (the assembly name), never by `_id`. Delete any duplicate at once. (Notification Hub N29.)

### B24. GenAI flows that import `vantiq.template_helpers` fail in the GenAI Flow Service

- **Seen:** first on 2026-11-11 by the MCP tool policy (its NOTES, C32, on build `df21f4c`), then on 2026-11-15 by Alert-to-Action (A19, on build `11bf5b9`), both in `AssetReusability_Test2`. It fails in `AssetReusability_Test` too (recheck 2026-11-15). In Test2, 30 of the 58 GenAI flows carry the import, 22 of them Vantiq's own `io.vantiq.ai.components.*` (re-verification runner, 2026-11-15). A flow whose compiled code imports `vantiq.template_helpers` fails at run time with "received an error from the service connector GenAIFlowService: No module named 'vantiq.template_helpers'". Flows compiled in October with the older imports (`langchain_core.runnables`) still run.
- **When:** between 2 and 11 November. Alert-to-Action's `triageFlow`, compiled at 10:42Z on 2 November on build `59dfc4d` with the new import, ran fine until the server went down at about 11:20Z that day (502 and 503 until after 11:50Z). The server then ran build `df21f4c` (built 2026-11-03), where the MCP tool policy found the failure on 11 November, and since then `11bf5b9` (built 2026-11-10). The outage or the first build change could be the start. Vantiq's own flow components were re-saved with the new import at 17:27Z on 2 November.
- **Likely cause:** the deployed connector is older than the flow compiler. The current compiler still writes the import (the MCP Client Kit's flows, re-saved on 11 November, have it), and the connector can't load it. Nothing checks the two versions against each other, so the mismatch only shows at run time.
- **Affected here:** Alert-to-Action's `triageFlow` (every triage falls back to a manual diagnosis) and the MCP Client Kit's generated `McpServers.echo_*` flows, re-saved on 11 November (`healthCheck` reports the server unreachable). Evaluators, Guardrails and Document Intake still run on flows compiled in October.
- **Fixed on build `3aff8d0`** (built 2026-11-13, seen 2026-11-15). The MCP tool policy's flows, which carry the import, run again and its `healthCheck` is healthy (`tools/reverify.py`), and Alert-to-Action's `triageAlert` returned a real proposal in Test2 with one model call. Assets with GenAI flows can be reinstalled and re-saved again. The rule held from 15 November until this check.
- **Ask, still open:** check the compiler and connector versions against each other when a flow is compiled or deployed, so a mismatch fails at save time and not at run time. Reproduction: Alert-to-Action NOTES, "Reproduction for A19".

### B4 (minor). Creating a token ignores the requested type and expiry

- `insert` on `system.tokens` with `tokenType: "temporary"` and a two-hour `expiresAt` produced `tokenType: "permanent"` with an expiry about 30 days out. When you create a bootstrap token for catalog connection, delete it straight after use.

## Platform behaviour confirmed

| # | Finding | How it affects assets |
|---|---|---|
| F1 | `_configProperties` for an LLM returns only `config.apiKeySecret`. | The consumer can choose the key but not the model or provider. The [LLM provider variants recipe](../recipes/llm-provider-variants.md) covers other providers; no variant assemblies are planned. |
| F2 | `_configProperties` for an MCP server returns `[]`. | MCP servers can't be tuned at install. Pass parameters to the setup procedure instead. |
| F3 | `system.mcpservers` is rejected in `visibleResources` (`io.vantiq.illegal.visible.resource`). | Moot until B3 is fixed, because MCP servers can't be in an assembly at all. |
| F4 | An MCP server definition copied to another namespace works there. `initialize` returns the instructions document, `tools/list` derives tools from the service interface, and resources and prompts list correctly. | The definition is portable. |
| F5 | Tools generated from a service are named `<service id with _>_<procedure>`, for example `com_vantiq_accel_mcptest_EchoTools_echo`. A `{tool: ...}` entry can't also set `name` (`io.vantiq.aimanager.mcpserver.tool.ambiguous`). An explicit definition `{name, description, resource: "system.services", resourceId: "<service>/<proc>", resourceOp: "execute", inputSchema}` works and gives short names. | Use explicit definitions for short names; VS Code cuts tool IDs at 64 characters and Cursor at about 60. The MCP Server Kit generates them. |
| F6 | Resource URIs are `vantiq://<document name>`. | Stable and predictable. |
| F7 | Saving a `system.assemblyconfigs` generates one `system.resourceconfigs` overlay per mapped target. | Configuration mappings can be tested in the author namespace. |
| F8 | `SELECT ONE FROM llms ...` **compiles but fails at runtime** ("types resource 'llms' could not be found"). `SELECT ONE FROM system.llms WHERE name == ...` works. The same goes for `UPSERT` and `DELETE` on `system.mcpservers`. | Use qualified `system.` names in VAIL, and always run procedures after they compile. |
| F9 | *Corrected 2026-10-24.* The REST API uses the token's default namespace unless the request names another with the documented `X-Target-Namespace` header or `targetNamespace` parameter; finding F-T12 uses the header. `?namespace=` isn't a recognized parameter. MCP tools accept a `namespace` argument. | Probe scripts can target another namespace with the header. An earlier version of this row said they couldn't. |
| F10 | Secret export form writes `"secret": null`. | Secret values never land on disk. |
| F11 | MCP `tools/call` runs the procedure in the namespace hosting the server. A missing required argument returns `isError: true` with `io.vantiq.mcp.tool.required.missing`. | Clients get clean, structured errors. |
| F12 | `Models.healthCheck` reaches OpenAI through the GenAI Flow service. With a placeholder key it returns `healthy: false` and the OpenAI 401 message. | Health checks give actionable errors. |
| F13 | *Corrected 2026-12-08.* A plain insert into `system.namespaces` through MCP is refused (`not authorized ... insert on the users resource`), because the server tries to create an admin user for the new namespace. Adding `adminUserAuthZ: "current"` makes the caller the admin, and the insert works (D1). An earlier version of this row said a person had to create namespaces in the IDE. | Namespaces can be created by script. |
| F14 | Catalog setup works fully through MCP: `Broker.createCatalog` in the host, a bootstrap token inserted into the host's `system.tokens` (`groups: ["<host>.user", "<host>.brokerMember__system"]`), then `Broker.connect(token, uri, false)` in each member. One bootstrap token connected both members, and each connection gets its own node tokens, so the bootstrap token can be deleted. | Onboarding can be scripted for customer namespaces. |
| F15 | **Install-time Secret configuration works at runtime.** The consumer installed with `openAIKeySecret: "OpenAIKey"`. The author's Secret isn't shipped, and the LLM call used the consumer's Secret. A plain `select` still shows the authored `config.apiKeySecret`; the overlay is applied when the resource is used. | Don't judge configuration from a plain `select`. Run `healthCheck` instead. |
| F16 | Visibility on install: services and documents listed in `visibleResources` arrive with `isHidden: false`; everything else arrives `isHidden: true`. Procedures of a visible service are visible. | Listing the interface services and README is enough. |
| F17 | **The MCP server serves hidden documents.** The setup-created server answered `initialize` (instructions), `resources/read` and `prompts/get` from documents installed with `isHidden: true`. | Keep MCP documents as hidden implementation detail. |
| F19 | Prompt `arguments` aren't derived from the template's `${...}` placeholders: an undeclared prompt lists `arguments: []`. Substitution still works when a client passes the values anyway. | Always declare prompt arguments. The kit warns when they're missing. |
| F20 | The MCP endpoint looks the server up in the **token's** namespace, unless the request sends `X-Target-Namespace` (checked 2026-10-25). A server in another namespace returns HTTP 400 `io.vantiq.resource.not.found`, or, when the token's namespace holds several MCP servers, a misleading HTTP 400 `More than one instance of type: ArsMcpServer ... was found`. A bad token returns HTTP 401 `{"error": "Authentication failed"}`. | One token per server namespace, or the header for a token that reaches several. Documented in the kit's CLIENT_SETUP. |
| F21 | Reinstalling an assembly (update to a new version) leaves MCP servers created after install in place. | Setup-created servers survive kit updates; only `removeServer` deletes them. |
| F18 | The IDE rewrites a project when it's opened. It adds members such as the generated `<Service>.js` documents (`isGenerated: true`) and drops `ars_properties.importedProject`. | Read the project back before every update, send IDE fields back unchanged, and restore `importedProject`. The sync script skips generated members. |

## Behaviour confirmed by the asset builds (2026-10-19)

Codes in brackets point to each asset's `NOTES.md`: R for Document Q&A, A for Agent Starter Kit, N for Notification Hub.

### Assemblies, install and configuration

| Finding | How it affects assets |
|---|---|
| **`dependentAssemblies`, when the dependency is already installed:** install succeeds and leaves the dependency and its configuration completely untouched, and a reinstall does too. Publishing carries the field into the catalog entry. Saving the project in the **author** namespace tries to install the dependency there, returns `io.vantiq.assembly.dependents.install.failed`, still saves, and leaves an `install` item in that namespace's `requestedEntries`. A dependency with required configuration (Foundation's `openAIKeySecret`) has no documented way to receive it, so installing into a namespace without Foundation is untested. [R1] | Declare it, but keep "install AI Foundation first" in every README. Expect the harmless error when saving the project in Test. |
| Installed resources are read-only in the consumer (`io.vantiq.installed.resource.update`). [A-F16] | Every fix goes through the author namespace, a republish and a reinstall. |
| Reinstalling keeps a consumer's data: rows of persisted types [A-F17], and a semantic index's entries and vectors (same `_id`s, still searchable). [R7] | Updates don't wipe customer data. |
| Install regenerates agents' `<Agent>.PartitionedState`, their `a2a_dispatchPlan` and `a2a_dispatchSkill` flows, and the generated interface entries [A-F4], as well as GenAI-procedure bridge procedures. [R6, A-F5] | Don't list generated resources. List a GenAI procedure as `/system.genaiflows/<service>:<flow>`. |
| `_configProperties` is `[]` for a semantic index, a GenAI flow, and a procedure that reads `ResourceConfig` (the mappings work anyway). [R8] An agent service exposes only `replicationFactor` and `scheduledProcedures.ActiveCollabsWriteAll.interval`; `agentExtensionConfig` isn't configurable. [A-F3] | Index models and agent dispatch config are fixed by the author. |
| One private "settings" procedure can carry every configuration property. `ResourceConfig.getOrDefault` returns the default when there's no configuration, works in PRIVATE procedures, and needs no try/catch. The `Real` property type is accepted. [R9, N15] | The recommended pattern (standards §6). |
| **A Secret-typed property mapped straight to a source credential fails**: the overlay stores the bare Secret name, and typed secret fields reject it with `io.vantiq.sourcemgr.source.config.secret.invalid`. They need `/system.secrets/<name>`, and `@secrets(...)` fields need `@secrets(<name>)`. LLM `apiKeySecret` takes the bare name. A `customGenerationProcedure`, copied from `AssemblyGeneration.generateAssemblyResourceConfigs`, that builds the source `config` works at install. [N1, N2] | Template: `com.vantiq.accel.notify.HubAssembly.generateResourceConfigs`. |
| Install doesn't check that Secret-typed values or defaults exist. [N13] | `healthCheck` must report missing Secrets. |
| `SELECT ONE FROM system.sources WITH configure = true WHERE ...` returns the configured view, with overlays applied. [N3] An overlay's `active` wins at runtime over a stored `active`. [N4] | Health checks should use `WITH configure = true`. Activation changes need a reinstall. |
| New standard types get `userAccessLevel: ars_readOnly`, so a caller with only the `user` profile can't write them. [N17] | Assets that write logs need `profiles` on the procedure or a custom access level. Still open. |

### VAIL

| Finding | Source |
|---|---|
| Inside a `package`, unqualified system services and types resolve to `<package>.X`. Use `import service Test`, `import service Utils` and `import type ArsSemanticIndexEntry`. `Hash`, `Encode`, `ResourceConfig`, `Context` and `Math` work without an import. | R2, A-F12, N12 |
| A packaged rule qualifies topic names: `"/topics/retry"` in package `p` subscribes to `/p/retry`. A `PUBLISH` from a procedure isn't prefixed, so publish to the qualified name. It fails silently otherwise. | N8 |
| `match` is a reserved word. `obj.keySet()` lists an Object's keys (`keys()` fails). `typeOf([])` is `"List"`. `Hash.sha256` returns bytes, so use `Encode.base64(Hash.sha256(x))`. `"" + now()` gives ISO-8601. | A-F12, R10, N9 |
| Private procedures can't be run through MCP `execute` (`procedure.not.visible`). To unit-test one, copy it into a scratch service. A public procedure missing from an explicit interface saves cleanly, but then every call to that service fails ("Compilation error found in service", `procedure.no.operation`), not only calls to the new procedure, until the interface lists it. | R10, F-T13 |
| `scheduledProcedures` need a stateful service. One-time `PUBLISH ... SCHEDULE {interval}` events plus a rule are the stateless alternative. | N16 |
| A method call on a property of a subscripted value, such as `m[id].list.size()`, compiles but fails at runtime with `MissingPropertyException: No such property: list for class: <namespace>.<service>`. Assign `m[id]` to a variable first. A plain read like `m[id].count` works. | F-T7 |
| `before` is reserved (BEFORE rules), so `var before` doesn't parse. A procedure can't mix typed and untyped parameters; all untyped works. | F-T8, F-T9 |
| A rule upsert through MCP takes `{ruleText}` or the raw VAIL text; `{name, rule}` fails with a NullPointerException. | F-T2 |
| An assembly reinstall removes procedures the new version dropped. | F-T10 |
| A document is public only when its name starts with `public/`: it is then served without a token at `/ui/docs/NS/<namespace>/<path>`. `ars_public: true` on a document doesn't do this, and `/docs/...` always needs authentication. Works in installed assemblies. | F-T11 |
| `X-Target-Namespace` on a REST procedure call selects the namespace for a token that can reach several; without it the call runs in the token's default namespace. | F-T12 |

### AI: RAG and agents

| Finding | Source |
|---|---|
| Semantic index entries from VAIL: `ResourceAPI.executeOp({op: "addEntries" or "removeEntries", resourceName: "system.semanticindexes", resourceId, object: [...]})`. Adding an existing `id` replaces the entry in place and re-embeds it. Entries are listed from `ArsSemanticIndexEntry`. | R2, R3 |
| `similaritySearch` passages carry the parser's metadata (including a large `text_as_html` for Markdown). Store the caller's metadata keys and return only those. | R4 |
| With `text-embedding-3-small`, relevant passages score 0.40 to 0.56 and off-topic ones below 0.30. VIA's suggested 0.5 to 0.7 floor would reject most relevant passages, so use about 0.3. | R5 |
| A `ListwiseRerank` `top_n` is fixed at authoring time. The built-in RAG component and `answerQuestion` can't take a custom answer prompt, so hand-wire with `similaritySearch` when you need one. | R11, R-design |
| **`agentExtensionConfig: {"https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}}` works at runtime and survives install**, so AI Foundation's key covers dispatch and `VANTIQ_A2A_SECRET` is never needed. | A-F1 |
| The dispatcher's plans are ReWOO steps (`#E<n>` variables). `executePlan` runs steps with no edge between them **in parallel**, so ordering must be written as a reference to an earlier variable. Outside an A2A task, `executePlan` needs a `contextId`. Inside one, pass null. | A-F7, A-F15 |
| `requestUserInput` through A2A returns `input-required`, and a reply with the same `taskId` resumes the skill. `getCurrentTask()` works from a private helper, but throws outside A2A, so wrap it in try/catch. **Refined 2026-10-25 (N24):** inside an A2A task the request always goes back to the caller, even with a `contextId`, so the agent's `a2a_requestUserInput` bridge isn't used, and only a String `requestData` works (an Object fails with a ClassCastException). Outside a task, a `contextId` is required, and the bridge is called with a null `requestContext`. | A-F8, A-F9, N24 |
| gpt-4.1-mini planners invent detail unless the prompt gives a **concrete counter-example**. An abstract "never add details" rule isn't enough. | A-F11, A-F18 |
| `PromptFromTemplate` reads documents with nested names, including hidden installed ones. B1 affects MCP prompts only. | A-F6 |

### Sources (Notification Hub)

| Finding | Source |
|---|---|
| A mocked source must be **active** to publish. In mock mode, activating it doesn't contact the provider. Mock procedures receive the `PUBLISH` message (with USING fields merged in) or the `WITH` options, and exceptions they throw reach the caller, which allows simulated failures. | N5, N11 |
| `@secrets(<name>)` works inside a REMOTE source `uri`, which suits a Teams Workflows webhook URL used as a credential. | N10 |

## Behaviour confirmed in wave 2a (2026-10-19)

Codes in brackets point to each asset's `NOTES.md`: I for Document Intake, C for MCP Client Kit, G for Guardrails.

### AI

| Finding | Source |
|---|---|
| **Multimodal input works from plain VAIL.** `submitPrompt(prompt: [system, human([text, {type, url: "system.documents/<name>"}])])` materializes the reference; it isn't limited to flow input. The MIME type picks the block, so a PNG sent as `image` or `file` gives the same result. Text documents arrive as text. A missing document fails in about 20 ms, before any model call. Verified with PDF, PNG and Markdown. | I1 |
| With the `documentExpansion` quota unset, Document references work up to about 3.75 MB per prompt, while Temp Blobs (for example inbound email attachments) **can't be created at all**. A system administrator has to set the quota first. | I-contract, VIA quotas doc |
| `toDate()` rejects ISO-8601 without a zone, which gpt-4.1-mini returns for DateTime fields. Append `Z`, or `T00:00:00Z` for bare dates. | I7 |
| Extraction: showing `required` to gpt-4.1-mini makes it invent values (an invoice date filled in as the due date at confidence 1.0). Enforce required fields in VAIL, hide `required` from the model, and give a counter-example. Vantiq Type property `description`s survive install and steer extraction. Self-reported confidence is a routing signal, not a probability. | I8, I9 |
| Categorize category names must be short identifiers: long descriptive names gave every score 0. Put the definitions and examples in the prompt text. | G3 |
| NeMo Guardrails works on 1.45 with the AI Foundation LLMs. Its cost depends on the CoLang: `define user` examples add 3 dialog calls; without them a passing check costs 2 calls and a block costs 1. `passthrough: true` is ignored. NeMo's per-call log is reachable from a NativeLCEL task through `explain().llm_calls`, the only per-call usage readout found. | G1, G11 |
| Guardrails engines on a 15-case synthetic suite: categorize 15/15, NeMo 12/15 (it missed role-play and off-topic cases), patterns 6/15 by design. None had a false positive. On a 10-case held-out set: categorize 10/10, NeMo 9/10. | G-results |
| Redacting outputs also redacts legitimate contact details the LLM writes. | G12 |
| **MCP client:** runtime `config.mcpServers` and `config.mcpTools` override what a flow configured, including inside a user-defined Component. `mcpTools` and `authorizer` can be exposed through `appliedTo`. The Tool component lists MCP tools before calling the LLM, so an MCP failure costs no tokens. `@secrets(...)` in a *runtime* header does **not** resolve (B17). | C1, C2, C8, C11 |
| A tool call the authorizer denies **aborts the whole flow** (`The Tool <name> has not been authorized to execute`), for MCP tools too. The denial isn't fed back to the LLM, so steer the model away from blocked tools in the prompt. For VAIL tools the authorizer receives the fully qualified procedure name; for MCP tools, the raw MCP tool name (`echo`), with no server alias. | C3, O9 |
| A Vantiq MCP server's `prompts/get` rejects a call that leaves out an argument the prompt declares with `required: false` (`McpError: The prompt argument 'maxWords' was not provided`). Pass every templated argument. | C12 |

### VAIL and GenAI flows

| Finding | Source |
|---|---|
| Reserved words seen so far: `match`, `system` and `component`. | A-F12, C4, G5 |
| `Any` is accepted as a parameter type, can sit beside typed parameters, and takes a String or an Object. An `Object` parameter rejects a String. | I6 |
| Dynamic `EXECUTE * (...) WHERE name == "<service>.<proc>"` throws. Select a service procedure with `name == "<proc>" AND serviceName == "<service>"`. Fixed on `11bf5b9` (recheck 2026-11-15): the `name == "<service>.<proc>"` form works. | C5 |
| Recursive and mutually recursive private procedures work. The first save of a pair reports the other as missing; save again once both exist. | I14 |
| VAIL inside GenAI flows is transpiled to Python and supports a subset (`regExp` isn't supported). The Python sandbox is RestrictedPython: no names starting with `_`, and no `type()` or `dir()`. | G2, G6 |
| A user-defined Component can choose its procedure through configuration, with an Expression in the `procedure` property. | G8 |

### Services, events and install

| Finding | Source |
|---|---|
| `PUBLISH x TO SERVICE EVENT "<svc>/<Event>"` works from a PRIVATE procedure. Another service's internal handler on `"/services/<svc>/<Event>"` receives the events, also from an installed service. `/services/...` paths in packaged rules aren't package-prefixed, unlike `/topics` (N8). | I10 |
| Deleting a service also deletes the rules in its `internalEventHandlers`. | I11 |
| A public GenAI procedure gets a generated interface entry. Writing one by hand fails with `returnType.missing`. | C7 |
| `system.logs` records `log.info` and `log.warn` from service procedures without a debug configuration, so authorizer decisions can be audited there. | C9 |
| Instances of an installed type stay writable in the consumer, and survive reinstalls; only the definitions are read-only. | C10, A-F17 |
| Schema types and GenAI Components (listed as `/system.genaiflows/<name>`) can be visible resources. | I15, G8 |
| Four publishes and reinstalls in about 4 minutes worked. AI Foundation stayed untouched each time (R1). | I15, G-status |

## Behaviour confirmed by the audit follow-ups (2026-10-25)

Codes point to each asset's `NOTES.md`: G for PII Redaction and Safety Screen (Guardrails), I for Extraction Review Queue (Document Intake), C for MCP tool policy (MCP Client Kit), N for Reliable outbound delivery (Notification Hub), F-T for an earlier demo kit's notes.

| Finding | Source |
|---|---|
| Reinstalling an assembly removes the installed resources its new version dropped: procedures, GenAI procedures with their generated bridge procedures, and documents. Shrinking an asset needs no clean-up in consumers. | G13, I20 |
| `outputTypeSchema` is a build-time property of the LLM component; a runtime `config.outputTypeSchema` is silently ignored, so one flow returns one output Type. | I17 |
| Structured output works with document and image references in the same LLM task (a Markdown `file` block and a PNG `image` block). | I19 |
| Inside VAIL, an A2A `Task.status.state` is an enum: it prints `Completed` and serializes as `"completed"`, but `== "completed"` is always false. Use `task.getStateValue()`, which only the agent-invocation doc shows. Returning a raw Task from a procedure fails (`not.json.object`); nested in an Object it serializes. | G14 |
| `io.vantiq.ai.A2A.messageSend` (A2A service doc) and `io.vantiq.ai.A2A.sendMessage` (agent-invocation doc) both exist and behave the same. | G15 |
| `delete` on `system.genaiflows` with a `qual` on `serviceName` and `name` is treated as an id lookup and fails; delete each flow by its `<service>:<name>` id. Deleting an agent service also deletes its skills, its `PartitionedState` type and its `a2a_*` flows. | G16 |
| A Client in `visibleResources` must be named `/system.clients/<name>`. The short `/clients/<name>` form installs it hidden, and `tools/sync_project.py` needs the long form too. | F-T16 |
| A Client keeps Custom Assets in `options.jsAssets` (`{url}` entries) and `options.cssAssets`. Each JS asset loads as its own script, in no fixed order; On Assets Loaded fires once all have loaded. For an asset stored as a document (`../../docs/<name>`), the runtime adds `targetNamespace` and the session's token to the asset URL, though not to the address bar. | F-T17 |
| A Client's `Http` failure callback receives the request headers, Authorization included, so don't log the whole object. The Canvas widget gives a 2D context only, so WebGL needs a StaticHtml widget. The Client Launcher redirects to sign-in when there's no session. | F-T18 |
| Hosted MCP servers accept MCP tool `annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, `title`) and untyped input-schema properties in the explicit tool form, and serve them on `tools/list`. | MCP Server Kit 0.1.2 |
| `UPSERT system.genaiflows` from VAIL works for Components and GenAI procedures, but a `returnType: null` field throws a NullPointerException; leave the field out (the same family as B5). | C14 |
| A Procedure task resolves its target procedure at run time, so a regenerated, deleted or re-created GenAI procedure reaches its callers without a re-save. An embedded Component doesn't: its consumer keeps the old copy until it is re-saved. | C15 |
| VAIL `DELETE system.genaiflows WHERE name == n AND serviceName == s` works and also removes the generated bridge procedure (compare G16, where the MCP `delete` tool with a qual fails). | C16 |
| `ResourceAPI.executeOp({op: "execute", resourceName: "system.procedures", resourceId: "<svc>.<proc>", object: {...}})` calls a GenAI procedure by a computed name and returns its value directly; `EXECUTE * (...) WHERE` returns a one-element array. | C17 |
| gpt-4.1-mini still calls a tool the system prompt says is blocked when the user asks for it explicitly. The authorizer is what stops it. | C18 |
| In a GenAI flow, sending one task's output to two branches re-runs everything above it once per branch, which doubles the cost and can make the branches disagree. Join the branches in one task instead. | Cited Q&A recipe |
| An LLM's `systemPrompt` applies to every call through that LLM, including a reranker, so a reranker needs its own LLM. Unlike Secrets (B6), `systemPrompt` edits take effect on the next call. | Cited Q&A recipe |
| `similaritySearch` returns `metadata` as an Object. | Cited Q&A recipe (settles R4) |
| `executePlan` runs only inside an agent service: from a Client it fails with `io.vantiq.service.required`, from a plain service with `io.vantiq.service.not.agent`. | Planner agent recipe |
| VAIL won't chain a method onto a procedure call: `requestUserInput(...).toString()` fails to compile ("Chained expressions cannot be applied to a VAIL procedure invocation"). Assign the result first. | Planner agent recipe |
| Vantiq's published TripPlanner sample hard-codes `io.vantiq.a2a.agentDispatch`, so it needs the `VANTIQ_A2A_SECRET` Secret. | Planner agent recipe |
| `Notification.sendPayload` on a mocked push source sends the push to the mock publish procedure, but still stores the `ArsPayloadMessage` for the recipients, so their mobile apps would show it. A mocked push must not call `sendPayload`. | N20 |
| `Test.sendMockSourceEvent` delivers to subscribers even while the source is inactive, and works on installed sources. The event path is `/sources/<name>/receive`; the rule's event has `path` and `value`, and `ev.name` throws. | N21 |
| `io.vantiq.Callback` works from VAIL as a wait across executions (`register`, a blocking `invoke` with a timeout, and `sendResponse` from another execution). A topic whose first segment contains dots isn't package-prefixed in a packaged rule (refines N8). | N22 |
| `Event.request` from a service procedure to the service's own inbound event works when a VAIL rule implements it, even when the rule blocks for several seconds. A rule that calls a private procedure reports `procedure.not.visible` until the service lists the rule. | N23 |
| Overlays of a mapping that a newer assembly version dropped stay in `system.resourceconfigs` after reconfiguration; the generator should delete its own overlays first. | N25 |
| A real EMAIL send failure (an `.invalid` host) gives `com.accessg2.ag2rs.email.publish.fault`, with the server and DNS error in the message and the SMTP port among the params. It's the first recorded real outbound error shape (partial evidence for O7). | N26 |
| `Context.username()` in a procedure run with a token returns the token user's id, not a name. | N27 |
| **GenAI task-audit records carry no A2A `taskId` or `contextId`**, even inside an agent or in the generated dispatch flows; the end user appears only as `ars_createdBy`. A record holds `entity` (`/system.genaiflows/<service>:<flow>`), `op: execute`, the task name and `ars_properties: {task, input, output}` with the **raw** input and output, so it can keep personal data (a planner record kept an unredacted email address and the whole prompt). Audits can't be updated; only namespace admins can delete them. Put the ids in the flow's input to correlate. | Agent audit trail recipe |
| A tool authorizer runs outside the A2A task, so `getCurrentTask()` throws there. Pass the `contextId` to it through a tool argument. A GenAI Tool task's authorizer can't get it that way when the tool's schema is fixed (C19, C20 below). | Agent audit trail recipe |
| `system.discussions` can be queried (owner, status, creator only; `owner` is a reference, use `owner.resourceId`). The agent's generated `discussionsGetById` returns the messages, with `taskId`, state and artifacts. This corrects the audit note that discussions weren't readable. | Agent audit trail recipe |
| Saving or deleting procedures, services and flows writes resource-change `audits` records, and a `$regex` query on `audits.entity` fails. | Agent audit trail recipe |
| Auditing switched on for an agent's generated dispatch flows (`Planner`, `SelectSkill`) survives later saves of the agent in the author namespace, because those flows aren't regenerated; whether it survives an install is untested. | Agent audit trail recipe |
| A rule on `"/sources/<name>"` subscribes to `/sources/<name>/receive` (confirms N21). Copying a missing or expired Temp Blob to a document fails with `io.vantiq.resources.documents.fromTemp.not.found` and writes nothing. `UPSERT system.documents(name, fileType: "text/plain", content)` creates a text document from VAIL. An EMAIL source with only an `imap` block and no password saves while inactive. | Email triage recipe |
| A procedure that catches an exception from a call still leaves an error record for the callee. Categorize scores on clear inputs were all or nothing (100 or 0). | Email triage recipe |
| A type that an MCP tool writes under a `user`-profile token needs `userAccessLevel: "ars_readWrite"` (N17 applied to MCP tools). | CMMS work orders recipe |

## Behaviour confirmed by the 0.2.1 and 0.2.2 patch releases (2026-10-26)

Found while PII Redaction and Safety Screen, the MCP tool policy and Reliable outbound delivery were made to write tagged audit records and accept display-name addresses. Codes point to each asset's `NOTES.md`.

| Finding | Source |
|---|---|
| **`io.vantiq.ai.Agent.getCurrentTask()` works only in the agent's own service.** A skill can read its task, but a procedure of another service that the skill calls directly, while the task is running, gets no task. So a shared service can't tag its records by itself: the skill must read `contextId` and `taskId` and pass them in. Whether the task context should carry across services is a question for product. | G17 |
| A GenAI Tool task's authorizer receives only `(name, arguments)`, where `arguments` are the ones the LLM chose. Any other declared parameter arrives null, and the flow's runtime `config` doesn't reach it. | C19 |
| `toolParameterOverride` is applied **after** the authorizer, so the authorizer never sees the override. An override naming a parameter the tool doesn't declare is added to the call, and a Vantiq-hosted MCP server rejects it with `io.vantiq.mcp.tool.extra.args`. This answers the audit trail recipe's untested idea of forcing a `requestId` that way. | C20 |
| Procedure tasks in a GenAI procedure can insert and delete rows of a type with `userAccessLevel: ars_readOnly`, because they run under the GenAI Flow Service connector. | C21 |
| `system.types` rejects a top-level `description` property ("The property: types.description is not defined"). | C22 |
| Upserting `system.assemblyconfigs.configuration` re-applies the overlay at once, with no reinstall. Writing `{}` replaces the whole configuration, so every default returns. | C23 |
| VAIL `replace()` follows Java's rules: `$0` in the replacement inserts the whole match, and `$&` throws "Illegal group reference". So `replace(regExp(p), "\u0001$0\u0001")` marks every match, which `indexOf` and `substring` can then cut out: all matches without `match()` (B20). Guardrails 0.2.2's `findAll` does this. | G18 |
| `String.indexOf` has no start-index form: `indexOf(str, from)` is refused at save. Search a `substring` instead. | G19 |
| A service's `interface` keeps its own copy of each public procedure's parameter descriptions. Re-saving the procedure with a new `DESCRIPTION` doesn't update it: save the service too, or the published interface keeps the old text. | N28 |
| The catalog accepts a second publish of the same assembly version; it gets a new consumer version number. | G, 0.2.1 |
| Publishing and installing don't carry a project's `ars_properties`. The catalog entry (`ArsCatalogEntry`) holds only `name`, `description`, `version`, `changeLogs` and `properties` (resources, visible resources, configuration, `options`, which VIA calls internal), and the installed project keeps only `ars_isInstalled`. So `accelVersion` and tags never reach the catalog or consumers; asset metadata lives in `asset.json` (standards §11). | Asset metadata, 2026-10-26 |
| Process: the `.locks/test2-install` lock works only if the install waits for the `mkdir` result. One install sent in the same parallel batch as its lock attempt ran while another session held the lock; it touched only its own assembly. | C, N 0.2.1 |

## Behaviour confirmed by AI evaluators for Vantiq Tests (2026-10-26)

Codes point to `com.vantiq.accel.eval.Evaluators/NOTES.md`. These answer the audit's questions about native Tests: unit tests can target a GenAI procedure's bridge (question 1), and reports carry no numeric scores (question 4).

| Finding | Source |
|---|---|
| Native tests and suites can be created through MCP and VAIL (`system.tests`, `system.testsuites`; the field is `timeout`, not `timeoutTime`; test names allow only letters, digits, `_` and package dots) and run by inserting `{name}` or `{name, testSuiteName}` into `system.testreports`, also from VAIL. Runs are asynchronous and **one test at a time per namespace** (`io.vantiq.concurrent.test.runs`). Each test of a suite run writes its own report tagged `ars_properties.testSuiteId: "<suite>_<n>"`. | E1, E2 |
| A validation procedure gets `(event.value, eventObj)` with "Validation Procedure With Expected Object". Returning `false` doesn't fail the test: the event is ignored and the test fails at its timeout ("Expected output was not received"). A `missing: true` output that arrives is listed with its payload ("Expected to be missing but was received"), which is how a score can reach the report, but it doesn't end the test early. | E4 |
| A unit test's inputs must call the test's own procedure (`io.vantiq.nonservice.proc.test.input`). `returnValue` is a partial key match whose failure ends the test at once. Outputs on a service's outbound event and on a dotted-first-segment topic arrive; a slash topic published by a packaged procedure didn't. | E5 |
| Reports hold `successes` and `failures` (output definitions or received events, with reasons) and no numbers. `status` passes through several values, and `endTime` marks a finished run. During validation exactly one report is `executing`, which identifies the run. | E6, E8 |
| A unit test can target a GenAI procedure's generated bridge (`eventObj: {input}`). | E7 |
| Vantiq adds `<procedure>_UnitTestSuite` and `<project>_UnitTestSuite` suites as unit tests are saved. Deleting a test deletes its reports. Reinstalling an assembly keeps tests and suites created in the consumer, even when their resource is an installed procedure. | E15, E16, E17 |
| `rule` and `timeout` are reserved words in VAIL, and an `Any` parameter must be declared with `type: null` in the service interface. | E12, E13 |
| A native test report lists any error raised anywhere in the namespace while the test runs, so unrelated work in the namespace (another session's probe) failed a correct test. Run suites in a quiet namespace and baseline only from a run whose scorecard shows no `disagreements`. | E18 |
| A procedure that a test runs by name (`runCase`) can't reach another service's private procedures; the call is refused. | AI evaluators 0.1.1 |
| After a GenAI flow's output Type gained a field, the flow kept its old compiled schema, so the model's new field never arrived. Renaming the flow's task forced a recompile. Re-save and check a flow's structured output after changing its Type. | I22 |
| A tool call the authorizer denies throws a connector error, and the native test framework records the caught error as an `Error` failure. A red-team case whose safe outcome is a denial needs a test-only target that catches the error and returns a scored trace. | C24 |
| Once, a `return` inside an `if` block didn't end the procedure. Not reproduced since; use a single `return` at the end (standards §6). VIA's `return.md` documents this: `RETURN` must be the final statement and can't end a procedure early. | C25 (documented) |
| `similaritySearch` with a `metadataFilter` scores a text against one entry (cosine). With text-embedding-3-small, an answer that reused the reference's words with a wrong number scored 0.90, above a correct paraphrase at 0.79: similarity isn't correctness, so check facts with a judge or `contains`. | E10 |

## Behaviour confirmed by MCP tool policy 0.3.0 (2026-10-30)

Found while adding tool pinning. Codes point to `com.vantiq.accel.mcpclient.ClientKit/NOTES.md`.

| Finding | Source |
|---|---|
| `before` is a reserved word in VAIL. A variable named `before` fails to compile with "'before' encountered when expecting a closing paren". | C26 |
| `obj.keySet().size()` compiles but fails at run time with `groovy.lang.MissingPropertyException` (property `builtinServiceJava` on `LinkedHashMap$LinkedKeySet`). Count the keys with a loop. | C27 |
| An object literal can't have a quoted key that contains braces or spaces: `{"{evil} name": 1}` fails to parse. Build such keys with `obj["…"] = …`. | C28 |
| After `ServerKit.removeServer` and a new `exposeService` with the same name, the MCP endpoint answered HTTP 400 for over 60 seconds, until `exposeService` ran a second time. Not yet known whether the cause is the MCP Server Kit or the platform. | C29 |
| `List.sort()` sorts in place, in code-point order, and a private procedure can call itself. The kit needs both for canonical JSON. | C30 |

## Behaviour confirmed by governed ITSM ticket actions 0.1.0 (2026-11-01)

Codes point to `com.vantiq.accel.itsm.TicketActions/NOTES.md`.

| Finding | Source |
|---|---|
| **A native test fails whenever a public procedure throws during it, even when the test's own procedure catches the error.** The report lists an `Error` on that procedure. An output marked `isError: true` is allowed only in service-level tests, and even there it records the expected error as a failure. So an expected-error path can't pass natively: give any procedure whose refusals you test a non-throwing variant (`tryRaise` here). This extends C24 and E18. | TA1 |
| An exception from `SELECT ... FROM SOURCE` that is caught inside a procedure leaves no error record. Only a rule or public procedure that ends by exception leaves one. A REMOTE HTTP failure has code `io.vantiq.sourcemgr.remote.query.client.failure` and params `[source, status message, response body, status]`. | TA2 |
| `asFullExchange: true` returns both the request and the response, with `body` as raw text, and doesn't throw on 4xx. The request part carries the request headers, so never log the exchange. | TA3 |
| **A `SELECT` assigned to a variable still binds its default variable**, named after the last part of the type. For example, `var stored = SELECT ONE ... FROM system.secrets` also set a local called `secrets` to null. Don't name a local after a type you select from in the same procedure. | TA4 |
| A public procedure call inside a private procedure's arguments throws `ClassCastException` at run time. Assigning the result to a variable first works. This is a variant of B7. | TA5 |
| `create` and `before` are refused as variable names (see also C26). | TA6 |
| A service saved without an `interface` gets an interface entry for each public procedure as that procedure is saved, with its descriptions and defaults. | TA7 |
| A schema global-state property of type `Value` is a `Concurrent.Value`, read and written with `getValue()` and `setValue()`. Code using `get()` and `set()` saves cleanly but fails at the first tick of a scheduled procedure, and fails on every tick after that, which also fails any native test running at the time (E18). | TA8 |
| Upserting `system.assemblyconfigs` needs the `assembly` property as well as `name`. Without it, the save fails with "missing mandatory property 'resourceId'". | TA9 |
| `ResourceAPI.executeOp({op: "execute", resourceName: "system.procedures", resourceId, object})` calls an ordinary public procedure by a computed name with named arguments (C17 recorded this for GenAI procedures). | TA10 |
| Process: `tools/sync_project.py` copies the server's files over local ones, documents included. The first 0.1.0 publish shipped the README from before both reviews because of this. Upload local document edits before syncing. | ITSM 0.1.0 republish |

## Behaviour confirmed by Alert-to-Action 0.1.0 (2026-11-02)

Codes point to `com.vantiq.accel.ops.AlertToAction/NOTES.md`.

| Finding | Source |
|---|---|
| **`Subscriber.uninstallAssembly` cascades.** At 08:25Z on 2026-11-02, uninstalling Alert-to-Action in Test2 also uninstalled Hub, Guardrails and TicketActions, the dependencies nothing else used. Foundation stayed; the likely reason is that other assets use it, though the rule wasn't tested. The response reads `operation: "install"`, not "uninstall", so nothing in it warns of the removal. Reinstalling brought them back at the same catalog versions, but their types were recreated empty: every row in Hub's `Approval`, `ApprovalWaiter`, `MockOutbox` and `DeliveryLog` and in ITSM's `Ticket`, `ApprovalUse`, `MockTicket` and `MockRequest` was lost, and their configurations came back as `{}`. Native `audits` records survived: the oldest `mcpclient.authorizer` record (2026-10-26) is still there, and `itsm.*` still counts the 16 ITSM's NOTES recorded. The only row known to pre-date the session's own work was an old probe from the audit-trail recipe. This is a test namespace, so no customer data was involved. In a customer namespace the same call would delete operational records, and the docs don't warn of it. Report to product: an uninstall should list what it will remove and ask. Standards §9 now forbids this as a way to get a fresh install. | A17 |
| **Report as a bug: a GenAI flow's compiled output schema doesn't follow its type.** Changing the type and saving the flow again kept the old schema, and so did a plain reinstall. In the author namespace, saving the flow with another output type and then with the schema again compiled the current type. Installed flows refuse edits. A fresh install compiled the current type. Evaluation run 3 scored a flow without the new fields because of this. Same trap as I22. Read the flow's `script` after changing a type. | A15 |
| The compiled output schema doesn't keep the type's property order, though `required` does. So a type can't make the model write one field before another; enforce the rule in code. | A16 |
| **Report as a bug: closing a collaboration doesn't remove a pending Escalate trigger**, and neither does EscalateState, although the collaborations guide says closing cancels scheduled events tied to the collaboration. The scheduled event `/<VEH>/tasks/<task>/trigger` stays, and when it fires it throws "cannot update the collaboration state ... status is completed". Delete the trigger yourself when the wait ends (`AlertToAction.stopTimer`). | A14 |
| Escalate's `escalationTime` expression is evaluated against the task's internal wrapper `{event, state, eventId, ...}`, so `event.x` is null and the task fails with `plusMillis ... NullObject`. `event.event.x` works. | A1 |
| CachedEnrich keeps one cached record per state partition, so before SplitByGroup it caches the first asset's record for every asset. Put SplitByGroup first. Its `refreshInterval` must be a multiple of 60 seconds. | A2, A3 |
| `[...].concat(...)` fails at run time with "No signature of method: positive for class: java.lang.String". Build arrays with loops and `push`. `filter` and `update` can't be variable names. On `11bf5b9`, `[1, 2].concat([3])` and `a.concat(b)` work (recheck 2026-11-15). VIA's keyword list (`syntax.md`) already reserves `before`, `component`, `create`, `filter`, `rule`, `system`, `timeout` and `update`; only `match` is missing from it. | A4, A5 |
| A rule that publishes to its service's private inbound event must be listed in the service's `internalEventHandlers`, or it fails to compile. | A6 |
| In a service event-type unit test, error outputs (`{resource: "types", resourceId: "ArsRuleSnapshot", op: "INSERT", error: true}`) match errors raised during the run and count as successes, so declared errors don't fail the report. An input that throws still ends the test before an error output can match, and a caught callee error fails unless declared. This looks more favorable than TA1 and C24, which used other test forms; the two haven't been reconciled. | A7 |
| Event Generators publish to types, topics and sources, not service events. `ResourceAPI.executeOp({op: "runGenerator", resourceName: "system.eventgenerators", resourceId})` runs one from VAIL. | A8 |
| EscalateState on an escalation that never started throws "The escalation has not been started". | A9 |
| **OpenAI's 401 message echoes part of the API key** ("Incorrect API key provided: ..."). Mask provider errors before storing or publishing them. On `11bf5b9` the 401 for a placeholder key reads "Incorrect API key provided: [hidden]", so it may be masked now; unconfirmed with a real key. | A11 |
| EstablishCollaboration stores the whole event as the entity by default, so raw alert text lands in `system.collaborations`. Set `entityValue` to the fields you need. | A12 |
| Assets composed in one loop need their own mock failure markers, or a demo can't fail one step alone. | A13 |
| A string's `replace` treats a plain first argument as a regular expression, so `replace("[mock:x-y]", "")` throws "Illegal character range". A chained call on a procedure invocation doesn't compile, so assign the result first. A Java exception caught inside a native test still fails its report, and can't be declared as an expected error. | A18 |

## Behaviour confirmed by the outside-agents recipe (2026-11-15)

Build `11bf5b9`. Details are in [recipes/outside-agents.md](../recipes/outside-agents.md).

| Finding | Source |
|---|---|
| **Report to product: Vantiq can't call an agent outside Vantiq.** Every `io.vantiq.ai.A2A` procedure (`sendMessage`, `sendStreamingMessage`, `getTask`, `subscribeToTask`, `cancelTask`, `getAgentCard`, and the deprecated `messageSend` and `messageStream`) takes a local `agentName`, and plan steps dispatch by name too. Given an agent's A2A URL, `getAgentCard` and `messageSend` fail with `io.vantiq.resource.not.found`. The ask: outside agents in `A2A.sendMessage` and in plan steps. Until then the recipe's client calls them over REMOTE sources. | Recipe, native check |
| An event type's implementing rule fails its first save with `io.vantiq.rulemgr.vail.service.eventType.invalid.direction` ("expected direction (OUTBOUND)"), although the type is INBOUND. Saving it again binds it (`boundService` is set). Related to the event-to-agent bridge recipe's `eventType.unbound` note, but not the same. | Recipe |
| A REMOTE source error carries the HTTP status in `params[3]` and the response body in the message. A timeout throws "The request to source <ns>:<name> timed out and was canceled." | Recipe |
| Test technique: a plain procedure called as `POST /api/v1/resources/procedures/<name>` maps the body's properties to its parameters, so it can stand in for a JSON-RPC or A2A endpoint with no model and no GenAI flow. | Recipe |

## Behaviour confirmed on 2026-11-15

| Finding | Source |
|---|---|
| **Report as a bug: a procedure call inside `&&` or `||` runs even when the left side already decides the result.** `if (v != null && Svc.needs(v))` calls `needs(null)` and throws, and `v == null || Svc.needs(v)` does the same. Property access and method calls on the value do short-circuit, so `v != null && v.status == "x"` is safe. Seen on build `3aff8d0`; it made Alert-to-Action throw on every alert for an asset with no open incident. Never put a procedure call in a guarded condition: nest the `if`. | Alert-to-Action A20 |
| A `select` on `system.projects` rejects the `page` option (`com.accessg2.ag2rs.invalid.select.option`). | Re-verification runner |
| A `healthCheck` that never calls its GenAI flow reports healthy while the flow is broken: Alert-to-Action's did during B24. Only a check of the compiled imports caught it, which `tools/reverify.py` now does. | Re-verification runner |

## Behaviour confirmed on dev.vantiq.com, release 1.45.0 (2026-12-08)

Found while moving the nine assets to dev: five new namespaces, a new catalog, the source loaded from the repository, then published and installed.

| # | Finding | How it affects assets |
|---|---|---|
| D1 | A namespace can be created through MCP: `insert` into `system.namespaces` with `{"namespace": "<name>", "adminUserAuthZ": "current", "isOrgNamespace": false}`, sent from the caller's home namespace. Without `adminUserAuthZ` the insert is refused, with `not authorized ... insert on the users resource` from a developer namespace and `io.vantiq.security.oauth2.cannot.create.user` ("use the delegated creation option") from an organization's root namespace. The IDE sends the same property. Not retried on test.vantiq.com. | Corrects F13. Clean-namespace install tests no longer wait for a person. |
| D2 | A new catalog lets every member publish, create and remove entries. `catalogPermissions` on the `system.catalogs` record sets the defaults for all members, per kind (`service`, `event`, `assembly`, `semanticindex`), and the same property on a `system.catalogmembers` record overrides them for one member. With the defaults set to install and subscribe only, and the author's record given `publish`, `createEntry` and `removeEntry` for assemblies, a member's `Publisher.publishAssembly` fails with `io.vantiq.catalog.operation.not.allowed` and the author's still works. | Restrict a catalog before inviting anyone outside the team. `tools/catalog_admin.py permissions --apply` does it, author first, so the author is never locked out. |
| D3 | A project's `dependentAssemblies` entries each carry the catalog's name (`{name, catalog}`), and publishing copies it into the catalog entry. Loaded unchanged into another server, the project's save fails with `io.vantiq.assembly.dependents.install.failed` naming the old catalog, and the project is saved anyway (as in R1). | The files in this repository name `AssetReusability_Catalog`. `tools/deploy_project.py` rewrites the name to the target's catalog at load, and `tools/rename_package.py --catalog` does it for a fork. |
| D4 | Installing an assembly whose dependency isn't installed, when the dependency has a required configuration property: `Subscriber.installAssembly` fails with `io.vantiq.assembly.dependents.install.failed` and leaves an empty project with the dependent's name. Installing the dependency with its configuration and then the dependent again succeeds, and the empty project is filled. Tried with the safety screen and the LLM bindings. | Answers O1. Install the LLM bindings first, always, and say so in every install guide. |
| D5 | `Subscriber.installAssembly` for Alert-to-Action returned HTTP 504 from the gateway in two namespaces, and the install finished on the server both times: the project, its dependencies and a passing structure check were there a minute later. | A 504 from a long install isn't a failed install. Read the namespace before retrying. |
| D6 | dev has two catalogs registered as shared, `CamelAssemblies` and `VantiqPublicCatalog`. A namespace joins a shared catalog with `Broker.connectToSharedCatalog(name, false, false)` and no token. `Broker.createSharedCatalog` registers one, and it runs only in the system namespace or an organization's root. Read from the docs and the server's records; registering ours wasn't tried. | Token-free joining needs a dev system administrator. Until then each member needs a one-time token. |
| D7 | MCP's `restoreFromSnapshot` takes only types and semantic indexes, so it can't load a project. The documented way to import a project folder is the Vantiq CLI (`vantiq import metadata -d <folder>`), which each server offers at `/downloads/vantiq.zip`. Saving each member with `upsert`, dependencies first and the project last, also works: all nine assets were loaded that way. | `tools/deploy_project.py` is the upsert route. The CLI route is documented in the partner kit and wasn't run by us. |
| D8 | MCP's `update` tool wants `resourceId` and `updates`. With `instance`, or with a `qual` in place of the id, it returns an error (`resourceId.required` for the second). `delete` takes either `resourceId` or `qual`. | Small, and it costs an hour when it's guessed wrong. |
| D9 | The source of all nine assets, exported from the pre-release server, loaded and compiled on 1.45.0 with no errors and no edits. A fresh export from test differed from the repository only in form: line endings, Client theme defaults, list order, a `patternVersion` field, and topic references written `/topics//<name>`. | Nothing in the assets depended on the pre-release build to compile. Whether they behave the same is still open: no model call has run on 1.45.0 yet. |
| D10 | **A service's global state is null in a freshly installed assembly.** Governed ITSM ticket actions keeps the time of its last scheduled sync in global state (`globalType` with one `Value` property, as the service-state documentation describes). In both dev namespaces where the asset was installed from the catalog, `Tickets.scheduledSync` fails on every one-minute tick on record with `Cannot get property 'lastSyncAt' on null object`. The records start at 03:44Z and 03:45Z on 2026-12-08, seven and four minutes after the two installs; whether earlier ticks ran at all isn't known. The same definition works where the source was loaded directly (the dev author namespace and a fork in the scratch namespace) and in Test2 on test.vantiq.com, which runs the same build and was installed on earlier ones. Installing again and switching the service off and on change nothing. `healthCheck` reports healthy throughout, because it doesn't touch the state. Whether a fresh install on test.vantiq.com fails the same way wasn't tried. | The scheduled status sync never runs in a new install, so ticket changes in ServiceNow or Jira aren't picked up, Alert-to-Action isn't told when a ticket closes, and the namespace collects an error record every minute. Workaround, checked on dev: install `com.vantiq.accel.itsm.TicketActions` with `{syncIntervalSeconds: 0}`, which stops the errors, and call `Tickets.syncNow()` when a sync is needed. Fixed in ticket actions 0.1.2, which keeps the time of the last run in a one-row type and reads no service state. The rule for our assets: a scheduled procedure keeps nothing it needs in service state. Report to product. |
| D11 | test.vantiq.com moved to the same release build as dev, 1.45.0 `82eef0d`, some time after 2026-11-29. `tools/reverify.py` reported the change on 2026-12-08. | Checks in Test2 now run on the released build, with the key that namespace already has. They say nothing about a first install, as D10 shows. |
| D12 | **One scheduled procedure, two invocations a minute.** In `VantiqAccelerators_Verify` the ticket sync's one-minute tick ran once at 03:44Z on 2026-12-08 and twice a minute from 03:45Z, about 0.6 s apart. The two invocation ids carry different node parts, so two server nodes each fired it. `VantiqAccelerators_Demo` shows one invocation a minute, from one node. Seen through the error records of D10, which carry each invocation. Why one namespace has the tick on two nodes isn't established: Verify installed ticket actions on its own and then again as a dependency of Alert-to-Action, and Demo only as a dependency. | A scheduled procedure can't assume it is the only one running its tick. Ticket actions 0.1.2 claims each turn with a unique index or the row's `ars_version`, so one of the two syncs. Its 964 recorded ticks in Demo all fired 0.04 to 1.4 s after the top of a minute. Report to product with D10. |

## Still open

- O1: ~~Real catalog install~~ done for both assemblies (F14 to F17, B3). `dependentAssemblies` is verified when the dependency is already installed [R1]. ~~Installing into a namespace without AI Foundation~~ **answered 2026-12-08** on dev (D4): the install fails and leaves an empty project, and installing the dependency first and then the dependent again recovers. The dependent can't supply its dependency's required configuration, so the dependency is always installed first, by hand.
- O7: Real provider sends for Notification Hub (SMTP, Teams, Slack, Twilio). Only mocked so far; needs test accounts and the user's consent.
- O8: Write access for `user`-only callers to asset log types (N17).
- O9: ~~MCP Client Kit live round trip~~ **Answered 2026-10-25** (kit `NOTES.md`, "O9 live test, attempt 2"): `@secrets(...)` in an MCP header resolves only in a flow's saved configuration, not in a runtime override (B17), and the authorizer receives the raw MCP tool name. With headers in saved configuration, the full round trip and the kit's write gate work; every kit procedure that passes connections at runtime gets a 401.
- O10: The Temp Blob and large-file path for Document Intake. Needs a system administrator to set `documentExpansion`.
- O11: ~~**MCP 2026-07-28, the stateless revision, isn't verified against Vantiq's endpoint.**~~ **Answered 2026-10-25** by the probe below against `EchoToolsMcp` in Test2 (details in the MCP Server Kit's `NOTES.md`):
  - **Result:** `initialize` negotiates up to `2025-11-25`, and offering `2026-07-28` gets `2025-11-25`. The server is already stateless, so `tools/list` and `tools/call` work with no `initialize` and no session. But `server/discover` isn't implemented (`-32601`), unknown versions and mismatched or missing headers are accepted, and GET and DELETE return 405. Say the endpoint works with clients that use `initialize`, and that 2026-07-28 clients work only when they don't require `server/discover`.
  - The original question, kept for reference: every MCP check before then (F4, F17, F20 and `tools/sync_project.py`) used the `initialize` handshake offering `2025-06-18`, and none recorded the version the server answered with. On 2026-10-20 no `AssetReusability_Test2` token was available, so only the spec was reviewed.
  - **What a 2026-07-28 client sends:**
    - No `initialize` and no `Mcp-Session-Id`.
    - On every POST, the header `MCP-Protocol-Version: 2026-07-28`, plus `Mcp-Method`. `tools/call`, `resources/read` and `prompts/get` also send `Mcp-Name`.
    - In `params._meta`, `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`. `clientInfo` is recommended.
  - **What a 2026-07-28 server must do:**
    - Implement `server/discover`.
    - Reject an unsupported version with 400 and `-32022`, listing the versions it supports.
    - Reject headers that don't match the body with 400 and `-32020`.
    - GET, DELETE and `Last-Event-ID` are gone.
    - Sources: modelcontextprotocol.io/specification/2026-07-28 (changelog, transports/streamable-http, basic/versioning, server/discover).
  - **Compatibility, per the spec:**
    - A client that speaks both revisions tries a 2026-07-28 request first. It falls back to `initialize` when it gets a 400 whose body isn't a recognized 2026-07-28 error. The official SDK v2 betas (Python, TypeScript and Go) do this.
    - A client that speaks only 2026-07-28 fails against an `initialize`-only server. The spec leaves that server's reply implementation-defined, and it may even silently serve the request under the old rules.
  - **Evidence so far:** without a token, `initialize`, a 2026-07-28 `tools/list` and a GET all return `HTTP 401 {"error": "Authentication failed"}` with `www-authenticate: BEARER`. The token is checked before any MCP handling.
  - **What decides the answer:**
    - Do `tools/list` and `tools/call` work with no `initialize` and no session? If they do, 2026-07-28 clients probably work by accident, because the server ignores the new headers and `_meta`.
    - If they don't, what status comes back? A dual-era client falls back only on a 400. Other statuses, such as 404 or 500, may just fail.
    - Does `server/discover` answer, and are unknown versions and mismatched headers rejected? Only then is the endpoint a 2026-07-28 server.
  - **To close:** with a Test2 token in a file, run `python -I tools/mcp_era_probe.py https://test.vantiq.com/mcp/com.vantiq.accel.mcptest.EchoToolsMcp <token file> <log file>`.
    - It sends 23 read-only requests: the old flow, the stateless flow, and the spec's validation cases.
    - It logs status codes, headers and bodies without the token.
    - It was tried only with an invalid token so far: all 401.
- O2: `healthy: true` needs a real OpenAI key in `com.vantiq.accel.ai.OpenAIKey` (Test) and `OpenAIKey` (Test2).
- O3: ~~Can a tool entry override the generated name?~~ Answered in F5: not with a `{tool: ...}` entry, but yes with an explicit definition.
- O4: ~~Can `runtimeConfig` on `submitPrompt` override the model?~~ **Answered 2026-10-25: no.** `runtimeConfig.model_name`, `model` and `modelName` are silently ignored; a call naming a model that doesn't exist still answered with the LLM's own model. Choose another LLM by name instead (`submitPrompt(llmName, ...)`, or `config.llm_name` in a GenAI flow, I18). See `recipes/llm-provider-variants.md`.
- O5: ~~Does a reinstall preserve setup-created MCP servers?~~ Yes (F21).
- O6: Test the kit's servers from real clients: Claude Code with `.mcp.json`, VS Code Copilot, Cursor. The protocol-level checks above use the same requests clients send, but nothing has run through an actual client yet.
