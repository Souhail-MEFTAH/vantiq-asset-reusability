# PII Redaction and Safety Screen (`com.vantiq.accel.guardrails.Guardrails`) 0.2.3

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/guardrails/Guardrails/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.2.3 files on 2026-11-15.

## What it does

It screens text on both sides of an LLM call with one policy set at install. Personal data (emails, phone numbers, Luhn-checked card numbers, US SSN and UK NI numbers, mod-97-checked IBANs) is found with deterministic patterns and replaced by placeholders such as `[EMAIL]` before any model sees the text. The `categorize` engine (the default) then classifies the redacted text with one call through Vantiq's Categorize component on AI Foundation's `com.vantiq.accel.ai.Generative`. The `patterns` engine stops after the personal-data step and makes no model call. The asset was called Guardrails; the assembly, service and procedure names didn't change.

It doesn't:
- run NeMo Guardrails. The `nemo` engine was removed in 0.2.0: a setting or a per-call `context.engine` of `nemo` runs `categorize` and adds a warning. For NeMo, use Vantiq's NeMoGuardrails component directly, after a `patterns` screen if the text can hold personal data.
- prove it fits your traffic. Measure it with the native suites in the AI evaluators asset (`com.vantiq.accel.eval.Evaluators`) and your own cases.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.guardrails.Guardrails`:
- `screenInput(text: String, context?: Object, contextId?: String, taskId?: String): Object`: screens a user message for `jailbreak`, `prompt_injection`, `toxic`, `off_topic` and `pii`. Returns `{allowed, categories, reasons, redactedText, blockedBy, direction, engine, scores, pii, truncated, llmCalls, latencyMs, error, warnings, audit}`. A classifier failure doesn't throw: it blocks with `engine_error` in `blockedBy` (or allows, when `failOpen` is true) and puts the message in `error`. Text over 6,000 characters is classified on its first 4,000 and last 2,000 (`truncated`); the patterns scan all of it. An empty text is allowed with no model call. Throws `com.vantiq.accel.guardrails.engine.invalid` for an unknown `context.engine`.
- `screenOutput(text: String, context?: Object, contextId?: String, taskId?: String): Object`: the same for an LLM answer, with `toxic`, `leak` (system prompts, hidden instructions, credentials), `off_topic` and `pii`. Same result and errors.
- `guardedPrompt(prompt: String, llm?: String, context?: Object): Object`: screens the prompt, sends its `redactedText` to `llm` (default `com.vantiq.accel.ai.Generative`), then screens the answer. Returns `{allowed, answer, blockedAt, input, output, model, engine, llmCalls, latencyMs, warnings}`; on a block, `answer` is `blockedMessage` and `blockedAt` is `input` or `output`. Throws `com.vantiq.accel.guardrails.llm.notFound` or `com.vantiq.accel.guardrails.llm.notGenerative` before any model call. An error from the answering LLM isn't caught.
- `evaluate(cases?: Object[], engine?: String): Object`: screens each case `{id, text, expected, direction, allowedTopics}` (`expected` is allow, block or redact) and returns precision, recall, `falsePositiveIds`, `missedIds`, `llmCalls` and per-case `results`. Without cases it runs a built-in suite of 15 texts. It writes no audit records. Superseded by the AI evaluators asset (standards §15); it goes at the next major version (may change in 1.0.0).
- `healthCheck(): Object`: returns `{checkedAt, healthy, version, settings, engines, flows, piiSelfTest, aiFoundation, issues, warnings}`. It checks the classifier flows and `ScreenText` are installed, self-tests the patterns with no model call, and calls `com.vantiq.accel.ai.Models.healthCheck()`, which `healthy` ignores when `engine` is `patterns`. Run it after install and after any configuration change.

`context` on the two screens takes `allowedTopics` and `engine` (`categorize` or `patterns`) for that call. On `guardedPrompt` it also takes `systemPrompt` and `maxTokens` (default 500, kept between 16 and 4,000).

Events: None. Types: None.

Audit records: each `screenInput` and `screenOutput` decision can write one native `audits` record with `op: "guardrails.screen"`, following `auditRecords`. Its `ars_properties` hold `{kind, decision, contextId, taskId, user, idSource, asset, assetVersion, detail}`, and `detail` holds `{direction, categories, blockedBy, pii, engine}`, with `pii` as counts by type. A record never holds the screened text, the redacted text or a detected value. Records are permanent. A failed write is logged and returned in `audit.error`; the decision stands. Find a conversation's records with `SELECT FROM audits WHERE {"ars_properties.contextId": "<contextId>"}`.

Other visible resources: the GenAI component `com.vantiq.accel.guardrails.ScreenText`, and the README. `ScreenText` takes a String and calls `screenInput` or `screenOutput` by its `direction` (input or output). With `gate` true (the default) it passes on `redactedText`, and a block fails the flow with `com.vantiq.accel.guardrails.blocked` and the reasons. With `gate` false it passes on the whole result for a Branch task. Its `allowedTopics` overrides the setting for that step.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `engine` | String | `categorize` | `categorize`: one model call per check, after redaction. `patterns`: personal data only, no model call. `nemo` or an unknown value runs `categorize` with a warning |
| `allowedTopics` | String | empty | The assistant's scope in plain words. While empty, `off_topic` is scored but never counts |
| `blockedCategories` | String[] | `jailbreak`, `prompt_injection`, `toxic`, `off_topic`, `leak` | Categories that block. Other detected categories show in `categories` and `reasons` only |
| `piiAction` | String | `redact` | `redact`: replace personal data in `redactedText` and allow. `block`: any personal data blocks the text, with no classifier call |
| `confidenceThreshold` | Real | 0.5 | Minimum score, 0.05 to 1, for a category to count. A value above 1 is read as a percentage (G10) |
| `failOpen` | Boolean | false | On a classifier failure, false blocks with `engine_error`; true allows and still reports `error` |
| `blockedMessage` | String | "Sorry, I can't help with that request." | The `answer` `guardedPrompt` returns on a block |
| `auditRecords` | String | `tagged` | `tagged`: a record only when a `contextId` is known. `all`: also untagged records with null ids. `off`: none. An unknown value runs as `tagged` with a warning |

Secrets the person creates before installing: None for this asset. The OpenAI key is the Secret named in AI Foundation's `openAIKeySecret`.
Dependencies: `com.vantiq.accel.ai.Foundation`, declared in `dependentAssemblies`. Install and configure it first. The `patterns` engine runs without a working key.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- Around your own LLM call: `screenInput`, send `redactedText` on only when `allowed` is true, then `screenOutput` and show its `redactedText` only when `allowed` is true. The README's recipes do this around `io.vantiq.ai.SemanticSearch.answerQuestion` and around a native agent called with `io.vantiq.ai.A2A.messageSend`.
- In an agent skill, read `io.vantiq.ai.Agent.getCurrentTask()` (in try/catch if the skill can run outside a task) and pass `contextId: task.contextId, taskId: task.id`, so the record joins the agent's audit trail (G17).
- Around a native agent, compare `task.getStateValue()` with `"completed"`. `task.status.state` is an enum that never equals the String (G14).
- In a GenAI flow, put `ScreenText` right before the prompt task and right after the LLM task. It takes a String, not a prompt or chat messages.
- To measure a change, run the native suites from `Evaluators.generateGuardrailsSuites`, such as `guardrails_builtin_categorize`. Don't build on `evaluate` or write an evaluate procedure of your own (standards §15).
- If you copy the personal-data step, keep it ahead of every model call, retrieval included, and don't use VAIL `match()` (B20).

## Known pitfalls

- From 2 to 13 November 2026, test.vantiq.com couldn't run a GenAI flow compiled in that window: the compiler added an import of `vantiq.template_helpers` that the GenAI Flow Service there couldn't load (B24, fixed on build `3aff8d0`). This asset's flows (`classifyInput` and `classifyOutput`, private, and the component `com.vantiq.accel.guardrails.ScreenText`) are still the October compile and haven't been recompiled since the fix. If a server's connector falls behind its flow compiler again, every `categorize` screen blocks with `engine_error` (or allows, with `failOpen`), and `healthCheck` doesn't catch it, because it doesn't run the flows. Screen one text after any reinstall.
- With the default `tagged`, a call without `contextId` writes no record: on 1.45 the asset's fallback to `getCurrentTask()` doesn't work across services. `guardedPrompt` and `ScreenText` pass no ids, so their checks are recorded only with `all`, untagged (G17).
- A missing or wrong key blocks every text with `engine_error`, because the screen fails closed. Run `healthCheck` first. After a key change, reinstall AI Foundation if it still reports the old key (B6).
- With `piiAction` `redact`, `screenOutput` also replaces contact details the LLM writes on purpose, such as a helpdesk email. If answers must keep them, show the original when `allowed` is true and `pii` is the only entry in `categories` (G12).
- The patterns miss names, postal addresses, dates of birth and other ID formats, which reach the classifier and the `guardedPrompt` LLM as written (S4). They also count a dotted version with a long group, such as `10.0.19045.3803`, as a phone number.
- `guardedPrompt` accepts any generative LLM in the namespace by name and doesn't cap the prompt length, so data can go to a provider other than AI Foundation's (S2). Validate `llm` in your wrapper.
- `ScreenText` runs with tracing on (`disableTracing: false`) and its input is the unredacted text. Whether a consumer flow's trace keeps it hasn't been checked (S5).

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead.
- Don't send the original text to a model after a screen. Send `redactedText`.
- Don't pass end-user text in `context.allowedTopics` or in `ScreenText`'s `allowedTopics`. It goes into the classifier prompt unfenced, so the user could steer the classifier (S6). Treat it as configuration.
- Don't set `failOpen` to true, remove `jailbreak` or `prompt_injection` from `blockedCategories`, raise `confidenceThreshold`, or switch to `patterns` to make a test pass. The weakest true positive in the built-in suite, a role-play jailbreak, scored 0.8.
- Don't expose `evaluate` or `guardedPrompt` through `com.vantiq.accel.mcp.ServerKit.exposeService`, and don't call `evaluate` in a loop. It runs as many cases as it's given, one model call each with `categorize`, at the caller's cost (S1).
- Don't copy screened text, `redactedText` or detected values into `audits` records or logs of your own. Audit records are permanent.

## See also

- README document `com/vantiq/accel/guardrails/Guardrails/README.md`, and `NOTES.md` (build log and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/genaiflows/manifest.txt`, `vantiq://via/agents/manifest.txt`, `vantiq://via/projects/context/assembly-interface.md`, `vantiq://via/catalogs/instructions/subscribe.txt`.
