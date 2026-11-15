# Accelerator LLM bindings (`com.vantiq.accel.ai.Foundation`) 0.1.2

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/ai/Foundation/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.1.2 files on 2026-11-15.

## What it does

It ships the two named LLMs that every `com.vantiq.accel` AI asset references, so one API key Secret covers them all, plus a health check. Vantiq's own LLM resources do the work; this assembly fixes their names and settings. Install it once per namespace, before any asset that declares it as a dependency.

It doesn't:
- let the consumer choose the provider or model. Install-time configuration can only set the key (F1). For another provider, follow `recipes/llm-provider-variants.md`: keep these LLM names and change the provider behind them.
- switch models per call. `runtimeConfig` can't change an LLM's model (O4); call another LLM by name.
- cap spending. Set usage limits on the OpenAI key itself.

## Interface

Call only what's listed here.

Service `com.vantiq.accel.ai.Models`:
- `healthCheck(): Object`: sends "Reply with the single word OK." with `max_tokens: 5` and returns `{checkedAt, healthy, generative: {llm, modelName, ok, latencyMs, error, reply}, embedding: {llm, modelName, vectorSize, ok, note}}`. The embedding LLM is reported but not called. Run it after install and after any key change.

LLMs:
- `com.vantiq.accel.ai.Generative`: `openai/gpt-4.1-mini`, temperature 0.2. Use it from GenAI flows, procedures (`io.vantiq.ai.LLM.submitPrompt`) and agents.
- `com.vantiq.accel.ai.Embedding`: `openai/text-embedding-3-small`, 1536 dimensions, cosine. Use it from semantic indexes.

Events: None. Types: None.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `openAIKeySecret` | Secret | required | The Secret holding the OpenAI API key, applied to both LLMs |

Secrets the person creates before installing: one holding the OpenAI key, for example `OpenAIKey`. `VANTIQ_A2A_SECRET` can be reused if it already holds the key.
Dependencies: None.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Reference the LLMs by name; don't copy them.
- In a new AI asset, reference these two names, declare this assembly in `dependentAssemblies`, and don't ship LLMs of your own.
- On an agent service, set `agentExtensionConfig` `https://vantiq.com/agents/requestDispatch` to `{"llm": "com.vantiq.accel.ai.Generative"}`, so this key also covers agent dispatch and `io.vantiq.a2a.agentDispatch` isn't used (A-F1).

## Known pitfalls

- After a key change, existing LLMs keep the old value (B6). Reinstall this assembly with `Subscriber.installAssembly` and the same configuration, then run `healthCheck`.
- A plain `select` of an installed LLM shows the authored Secret name `com.vantiq.accel.ai.OpenAIKey`, not the configured one. The configured value is applied at run time (F15). Judge the configuration by `healthCheck`.
- `healthCheck` returns the provider's error text, and OpenAI's 401 message echoes part of the key (A11). Don't log or publish that text.
- A caller that can't read `system.llms` gets `generative.lookupError`, but the model call still runs.
- Installing an asset that depends on this one into a namespace without it is untested (O1). Install and configure this assembly first.

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Uninstalling this assembly also removes the LLMs every AI asset in the namespace calls.
- Don't test with a real key you typed in. Real model calls run in the namespace where the person has set the key.

## See also

- README document `com/vantiq/accel/ai/Foundation/README.md`, and `NOTES.md` (security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/llms/manifest.txt`, `vantiq://via/projects/context/assembly-interface.md`, `vantiq://via/catalogs/instructions/subscribe.txt`.
