# Accelerator LLM bindings (formerly AI Foundation) - com.vantiq.accel.ai.Foundation v0.1.2

The two named LLMs every `com.vantiq.accel` AI asset references, so one API key Secret covers them all. Install it once per namespace, before any asset that declares it as a dependency: PII Redaction and Safety Screen, the Extraction Review Queue, the MCP tool policy, AI evaluators for Vantiq Tests and Alert-to-Action. It's a prerequisite, not an accelerator: Vantiq's own LLM resources do the work, and this assembly fixes their names and settings.

For AI coding assistants, the document `com/vantiq/accel/ai/Foundation/AGENTS.md` sums up the interface, the configuration and the pitfalls.

## What you get

| Resource | Kind | Purpose |
|---|---|---|
| `com.vantiq.accel.ai.Generative` | LLM (generative) | `openai/gpt-4.1-mini`, temperature 0.2 |
| `com.vantiq.accel.ai.Embedding` | LLM (embedding) | `openai/text-embedding-3-small`, 1536 dimensions, cosine |
| `com.vantiq.accel.ai.Models` | Service | `healthCheck()` checks the key and model end to end |

## Before you install

Create a Secret in your namespace that holds your OpenAI API key, for example `OpenAIKey`. You can reuse `VANTIQ_A2A_SECRET` if you already filled it in for agents, so one key covers generative calls, embeddings and agent dispatch.

## Configuration

| Property | Type | Required | Description |
|---|---|---|---|
| `openAIKeySecret` | Secret | yes | The Secret holding your OpenAI API key. Applied to both LLMs. |

## Verify

Run `com.vantiq.accel.ai.Models.healthCheck()`. `healthy: true` means the key works. If `generative.error` mentions authentication, the Secret is empty or wrong.

## Changing your key

After you change the key in the Secret, reinstall this assembly with `Subscriber.installAssembly` and the same configuration, then run `healthCheck`. The reinstall is required: existing LLMs keep using the Secret's old value after it changes (FINDINGS B6), so until you reinstall, every asset that uses these LLMs still sends the old key.

## Privileges and data

What this asset needs, what it stores and where data goes. Checked on 1.45.0-SNAPSHOT (commit 59dfc4d), 2026-10-26.

| Area | This asset |
|---|---|
| To install | A namespace developer or administrator. It has no dependencies. |
| To call | `healthCheck` is the only procedure. It reads `system.llms` and calls the generative LLM. A caller who can't read `system.llms` gets `lookupError` in the result, but the model call still runs. |
| Secrets it reads | The one named by `openAIKeySecret`, which holds your OpenAI API key. You create and set it in the IDE. |
| Sources and outbound hosts | No sources. The GenAI Flow Service calls the OpenAI API whenever any asset or flow uses these LLMs. |
| Inbound endpoints | None |
| Types it writes | None |
| Audit records and logs | None of its own. Vantiq's LLM activity metrics count the calls. |
| Model calls | `healthCheck` sends "Reply with the single word OK." with `max_tokens: 5`. Every other call comes from the assets and flows that use these LLM names, with their own text. |
| Data leaving the namespace | Every prompt and every text to embed sent through these LLMs goes to OpenAI, under your OpenAI account's terms. |
| Runs as | The calling user. Model calls go through the GenAI Flow Service. |

## Limits

- **Provider and model are fixed in this assembly.** Install-time configuration can only set an LLM's `config.apiKeySecret` (FINDINGS F1). To use Anthropic, Azure OpenAI, Bedrock or a local model, follow the LLM provider variants recipe (`recipes/llm-provider-variants.md`): build your own copy under the same LLM names, or add LLMs beside these.
- **No per-call model switch.** A call's `runtimeConfig` can't change the model of an existing LLM (O4). Use another LLM name.
- **Embedding models aren't called directly.** They are exercised the first time a semantic index ingests content.
- **No spending cap here.** Set usage limits on the OpenAI key itself.
- **Errors can reveal part of the key.** `healthCheck` returns the provider's error text, and some providers include a masked fragment of the key in it.

## Changes

- **0.1.2 (2026-11-15):** documentation only, no change in behaviour.
  - Ships `com/vantiq/accel/ai/Foundation/AGENTS.md`, context for AI coding assistants, as a visible document.
  - The introduction now lists Alert-to-Action among the assets that depend on this one.
  - "Changing your key" now says a reinstall is required after every key change (B6).
- **0.1.1 (2026-10-27):** documentation only.
  - Added the key-rotation note and a "Privileges and data" section.
  - Pointed the Limits section to the LLM provider variants recipe; it used to promise per-provider variants.
  - Corrected the generative LLM's description: only the key is chosen at install.
- **0.1.0 (2026-10-19):** first release.
