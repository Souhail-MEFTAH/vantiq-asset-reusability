# LLM provider variants

Run the accelerator assets on Anthropic, Azure OpenAI, AWS Bedrock, Google Gemini, NVIDIA NIM or a local model instead of OpenAI.

## Replaces

The planned "AI Foundation variants", one assembly per provider. The out-of-the-box audit (2026-10-24) found them already built in:
- Vantiq's LLM resource (`system.llms`) chooses the provider from its `modelName`.
- A variant would differ from AI Foundation only in two LLM definitions.
- A variant can't be generic anyway. Install-time configuration can set only an LLM's `config.apiKeySecret` (FINDINGS F1), while Azure's endpoint and deployment and Bedrock's region are specific to each customer.

So each customer or partner makes their own variant, or adds LLMs beside it, as described here.

## What you need

- Vantiq 1.45, and an account with the provider.
- The provider's credentials, stored as Secrets **by you** in the IDE. Never paste keys into a resource definition.
- The two LLM names the assets expect, which AI Foundation (`com.vantiq.accel.ai.Foundation`) defines:

  | Name | Type | AI Foundation default |
  |---|---|---|
  | `com.vantiq.accel.ai.Generative` | generative | `openai/gpt-4.1-mini`, temperature 0.2 |
  | `com.vantiq.accel.ai.Embedding` | embedding | `openai/text-embedding-3-small`, 1536 dimensions, cosine |

- For route A: an author namespace and a catalog of your own.

## Pick a provider

| Provider | Generative `modelName` | Embedding `modelName` | Credentials and settings in `config` |
|---|---|---|---|
| OpenAI (the default) | `openai/<model>` | `openai/<model>` | `apiKeySecret` |
| Anthropic | `anthropic/<model>` | **None.** Pair it with another embedding provider. | `apiKeySecret` |
| Azure OpenAI | `azure-openai` (bare name; the deployment picks the model) | `azure-openai-embedding` | `apiKeySecret`, `azure_deployment`, `openai_api_version`, `azure_endpoint` |
| AWS Bedrock | `bedrock/<model id>` | `bedrock/<model id>` | `awsAccessKeyIdSecret`, `awsSecretAccessKeySecret`, optional `awsRoleARNSecret`, `aws_region` |
| Google Gemini | `google-genai/<model>` | `google-genai/<model>` | See `vantiq://via/llms/context/providers/` for the provider's keys |
| NVIDIA NIM | `nvidia-nim/<model>` | `nvidia-nim/<model>` | See `vantiq://via/llms/context/providers/` for the provider's keys |
| HuggingFace | None | `huggingface/<model>` (runs locally, no credentials) | None |
| Anything else, such as Ollama | Custom: `config.class_name` names a LangChain chat class | Custom: a LangChain `Embeddings` class | Whatever that class takes |

For a variable-dimension embedding model, set `vectorSize`, plus `dimensions` (Azure) or `model_kwargs.dimensions` (Bedrock) in `config` to the same value.

## Steps

### 1. Choose a route

- **Route A: your own AI Foundation.** Use it when a whole customer or partner standardizes on one provider. Installed LLMs are read-only, and install-time configuration can set only the key, so the provider is fixed when the assembly is built. You build a copy with your provider, under the same assembly and LLM names, and publish it to your own catalog.
- **Route B: extra LLMs beside AI Foundation.** Use it when only some calls need another model. Keep AI Foundation as installed, add LLMs under new names, and choose one per call:
  - in VAIL, by passing its name to `io.vantiq.ai.LLM.submitPrompt(llmName, ...)`;
  - in a GenAI flow, with the runtime `config.llm_name` (verified, Extraction Review Queue finding I18).

A call's `runtimeConfig` **can't** switch the model of an existing LLM. See Verify.

### 2. Route A: build your own AI Foundation

1. Create your Secrets in the author namespace, by hand in the IDE.
2. Copy the AI Foundation project (`com.vantiq.accel.ai.Foundation` in the program repository) into your author namespace.
3. Edit the two LLM definitions, keeping their names. For example, Azure OpenAI:

   ```json
   {
     "name": "com.vantiq.accel.ai.Generative",
     "type": "generative",
     "modelName": "azure-openai",
     "config": {
       "apiKeySecret": "com.acme.ai.AzureKey",
       "azure_deployment": "gpt-4o-dep",
       "openai_api_version": "2024-10-21",
       "azure_endpoint": "https://acme-ai.openai.azure.com/",
       "temperature": 0.2
     }
   }
   ```

   ```json
   {
     "name": "com.vantiq.accel.ai.Embedding",
     "type": "embedding",
     "modelName": "azure-openai-embedding",
     "vectorSize": 1536,
     "distanceFunction": "Cosine",
     "config": {
       "apiKeySecret": "com.acme.ai.AzureKey",
       "azure_deployment": "ada-embed-dep",
       "openai_api_version": "2024-10-21",
       "azure_endpoint": "https://acme-ai.openai.azure.com/"
     }
   }
   ```

   Or AWS Bedrock (generative):

   ```json
   {
     "name": "com.vantiq.accel.ai.Generative",
     "type": "generative",
     "modelName": "bedrock/anthropic.claude-3-haiku-20240307-v1:0",
     "config": {
       "awsAccessKeyIdSecret": "com.acme.ai.AwsKeyId",
       "awsSecretAccessKeySecret": "com.acme.ai.AwsSecret",
       "aws_region": "us-east-1"
     }
   }
   ```

4. Fix the install-time configuration.
   - Rename `openAIKeySecret` to something provider-neutral, such as `apiKeySecret`, and keep its mapping to `config.apiKeySecret` on both LLMs.
   - Bedrock's two Secret fields **can't** be mapped at install (F1). The Secret names in the definition are fixed, and every consumer must create Secrets with exactly those names. Say so in your README.
   - The same goes for Azure's endpoint and deployment, and Bedrock's region: they are fixed in your copy.
5. Keep `com.vantiq.accel.ai.Models.healthCheck`. It calls the generative LLM by name, so it works with any provider.
6. Publish to your catalog with `Publisher.publishAssembly`. In each consumer namespace, install it **before** any asset that declares AI Foundation as a dependency (PII Redaction and Safety Screen, Extraction Review Queue, MCP tool policy).

### 3. Route B: add an LLM for some calls

1. Create the LLM in the consumer namespace under your own name, for example `com.acme.ai.ClaudeGen` with `modelName: "anthropic/claude-haiku-4-5"` and `config.apiKeySecret`.
2. Use it per call:

   ```
   // VAIL
   var answer = io.vantiq.ai.LLM.submitPrompt("com.acme.ai.ClaudeGen", prompt, null, null, null, {max_tokens: 400})
   ```

   In a GenAI flow, pass `config: {llm_name: "com.acme.ai.ClaudeGen"}` at run time.

### 4. If you change the embedding model

- A semantic index's `embeddingModel` can't be changed. Switching the embedding provider means recreating each index and loading its content again, for example the index in the cited Q&A recipe.
- `vectorSize` must match the new model's dimensions.
- Anthropic has no embedding model, so with Anthropic for generation, keep OpenAI, HuggingFace or Bedrock for embeddings.

## Gotchas

- **Runtime overrides don't switch models.** `runtimeConfig.model_name`, `model` and `modelName` are silently ignored. A call naming a model that doesn't exist still answered with the LLM's own model (2026-10-25, Test2). Use another LLM name instead.
- **Changed Secrets are cached.** An existing LLM keeps a Secret's old value after the Secret changes (bug B6). For installed LLMs, reinstall. For LLMs you created, re-save the LLM (not verified).
- **Azure errors are vague.** An unreachable `azure_endpoint` returns only "Connection error." from the GenAI Flow Service, so check the endpoint and deployment first.
- **A wrong key fails at the first call.** Saving an LLM doesn't test its credentials. Anthropic returns 401 `authentication_error: invalid x-api-key`. Run `Models.healthCheck()` after every change.

## Verify

1. `com.vantiq.accel.ai.Models.healthCheck()` returns `healthy: true` with the generative LLM's reply, after the Secrets are set.
2. Run any asset's `healthCheck`. Each checks the LLMs it uses.

### What was run (2026-10-25)

| Check | Result |
|---|---|
| Saved LLM definitions in AssetReusability_Test: `anthropic/claude-haiku-4-5`, `azure-openai`, `azure-openai-embedding` (1536), a Bedrock model, and `huggingface/sentence-transformers/all-MiniLM-L6-v2` (384) | All five accepted |
| A call to the Anthropic LLM with a placeholder key | `io.vantiq.service.connector.error`: 401 `authentication_error`, `invalid x-api-key` |
| A call to the Azure LLM with an unreachable endpoint | `io.vantiq.service.connector.error`: "Connection error." |
| `submitPrompt` on `com.vantiq.accel.ai.Generative` in Test2 with `runtimeConfig` `model_name`, `model` or `modelName` set to `gpt-4.1-nano` or to a model that doesn't exist | Every call answered "OK" with the LLM's own model: the override is ignored (answers FINDINGS O4) |
| Clean-up | Every scratch LLM, procedure and service deleted in both namespaces |

Spend: six calls of at most 5 tokens, under $0.001. **Not verified:**
- live calls to providers other than OpenAI, for want of credentials;
- publishing and installing a route A variant, which would replace the program's AI Foundation in the test catalog and so needs a catalog of its own;
- whether assets that declare AI Foundation as a dependency pick up a variant from the consumer's catalog (FINDINGS O1).

## Migrating

There was no variant asset to migrate from. If you have already installed AI Foundation with OpenAI, either:
- add route B LLMs for the calls that need another model; or
- uninstall AI Foundation and install your route A variant **before** reinstalling the dependent assets, then recreate any semantic index whose embedding model changed. Uninstalling removes dependencies nothing else uses, with their type rows and configuration (FINDINGS A17), so record those first.

## Limits on 1.45

- Install-time configuration can set only an LLM's `config.apiKeySecret` (F1), so the provider and any other settings are fixed when the assembly is built.
- No per-call model switch on an existing LLM (O4); use another LLM name.
- A semantic index's embedding model can't be changed.

## Sources

- Vantiq LLM docs: `vantiq://via/llms/context/provider-list.md`, `providers/azure-openai.md` and `providers/bedrock.md`.
- The `submitPrompt` signature and `runtimeConfig`: `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/llm.md`.
- `research_notes/OOTB audit/genai_foundation.md`, sections 1 and 2.
- `docs/FINDINGS-1.45.md`: F1, B6, I18, O1 and O4.
