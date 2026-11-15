# OOTB audit: GenAI foundation group

Audited 2026-10-24 against Vantiq 1.45 (test.vantiq.com, build `1.45.0-SNAPSHOT`). Scope: AI Foundation, AI Foundation provider variants, Document Q&A, Document Intake, Guardrails, Evaluation harness and Cost and ROI meter.

The question for each asset: does Vantiq already do this out of the box? The audit looked for overlaps and was not trying to defend the assets.

## Method and evidence keys

**VIA platform docs.** These were read through the `vantiq` MCP endpoint with `resources/read`, using the repo's `tools/sync_project.py` client. ReadMcpResourceTool wasn't available in this session, and the separate `vantiqVia` server failed authentication (HTTP 401). The URIs are cited inline. Prefixes used below:

- `BIS/` = `vantiq://via/procedures/context/vail-built-in-services-and-procedures/built-in-services/`
- `GC/` = `vantiq://via/genaiflows/context/components/`

**Live checks.** All were read-only and ran in `AssetReusability_Test` unless a check says otherwise.

| Key | Check | Result |
|---|---|---|
| L1 | `select system.genaiflows {isComponent: true, ars_namespace: "system"}` | 43 shipped GenAI components. They include `RAG`, `Categorize`, `NeMoGuardrails`, **`GuardrailsAI`, `GuardrailsAIServer`**, `LLM`, `SemanticIndexWithCompression`, `compressors.ListwiseRerank`, `CohereRerank`, `loaders.UnstructuredContent`, `UnstructuredURL`, `Reflection`, `Consensus` and `Conversation`. |
| L2 | Configuration schemas of those components | **`RAG`** takes `semanticIndex`, `qaLLM` and `useConversation`, plus runtime `llm_name`, `minSimilarity` and sampling parameters. It has no prompt property.<br>**`LLM`** has an `outputType` enum (`Json`, `String`, `Boolean`, `DateTime`, `CSV`, `Numbered List`, `Markdown List`, `Token Count`, `None`) and `outputTypeSchema` (`typesWithArray`).<br>**`Categorize`** takes `categorizerLLM` and `categories`.<br>**`NeMoGuardrails`** takes `generativeLlm`, `embeddingsLlm`, `colang`, `yamlConfig`, `inputRails`, `outputRails`, `customModels` and `actionsServer`.<br>**`GuardrailsAI`** takes `validators` (an Object array of validator name and parameters). **`GuardrailsAIServer`** takes `name`, `url` and `apiKey`. Both were created 2026-05-29 and both are still on the server.<br>**`UnstructuredContent`** has `strategy` (`auto`, `fast`, `hi_res`, `ocr_only`) and chunking options. |
| L3 | System types matching usage, token, cost, trace or audit | `io.vantiq.ai.ChatMessage` has no usage or token fields; its properties are `type`, `name`, `tool_calls`, `tool_call_id`, `additional_kwargs` and similar. `ArsLLM` has no usage fields. No usage or cost type exists. `ArsGenAIFlowOperations` (`requestId`, `status`, `flowName`, `result`, `caller`) has no token fields, and selecting it was denied. |
| L4 | `select system.tests`, `system.testsuites`, `system.testreports`; `ArsTest` schema | All three resources exist; Test has none. `ArsTest` has `inputs`, `outputs`, `setup`, `cleanup`, `runPolicies`, `timeout` and `unitReference`. `ArsTestReport` has `successes`, `failures`, `status` and `isUnitTest`. |
| L5 | Test2: `system.semanticindexes` `com.vantiq.accel.rag.KnowledgeBase`, and `ArsSemanticIndexEntry` | `defaultQAModel: com.vantiq.accel.ai.Generative`; `config: {rephraseQuestion: true, returnSourceDocuments: true}`. Three entries, all `loaded`. |
| L6 | Test2: `execute io.vantiq.ai.SemanticSearch.answerQuestion` on that index, question "What is the nightly hotel limit for business travel?", `minSimilarity: 0.3`, no conversation | In 6.1 s it returned `{answer, metadata}`. The answer was "180 EUR per night in Europe and 250 USD per night in North America". `metadata[0]` was `{sourceId: "acme-travel-policy", title: "Acme travel policy", ...}`. This is the same answer Document Q&A's `ask` gave in its NOTES. The call made one gpt-4.1-mini call and one embedding, under US$0.001. |
| L7 | `select system.llms` | Next to the two AI Foundation LLMs, the platform's own `io.vantiq.a2a.agentDispatch` (`openai/gpt-5.4-mini`) exists. |
| L8 | `select system.serviceconnectors` | Empty from the namespace. The GenAI Flow Service connector and its metrics configuration can't be seen from a developer namespace. |

Side effects:
- The denied `ArsGenAIFlowOperations` select wrote two `authorizationFailure` records to `system.audits` in each namespace.
- L6 made one LLM call.
- Nothing was created, changed or deleted.

**Public sources**

| Key | Source and content |
|---|---|
| P1 | Release notes 1.44 ([test.vantiq.com/docs/system/releasenotes](https://test.vantiq.com/docs/system/releasenotes/index.html)): <ul><li>Guardrails-AI support and the `GuardrailsAI` component were removed (library issues), with NeMoGuardrails named as the alternative.</li><li>The GenAI Flow Service connector can collect LLM metrics centred on token usage, shown in an **"LLM Activity"** Grafana dashboard.</li><li>Anthropic was added as a generative provider, and the `openai/` and `huggingface/` prefixes for embeddings.</li></ul> |
| P2 | Release notes 1.43: `GuardrailsAIServer` removed; JSON Schema generation for any Vantiq Type; semantic indexes in catalogs; user-partitioned indexes. |
| P3 | Release notes 1.42: GuardrailsAI, GuardrailsAIServer and NeMoGuardrails components added; ConversationMemory events; `retrieveChunks`; the Conversation widget can call GenAI procedures. |
| P4 | Release notes 1.41: LLM default system prompts; the LLM component can take a schema Type for JSON output; contextual-compression retrieval (reranking); semantic-index ingestion through a GenAI Flow procedure. |
| P5 | Release notes 1.40: GenAI Flow tracing and per-task auditing; content-ingestion components. |
| P6 | Release notes 1.45: <ul><li>A PDF or other file can be a prompt reference.</li><li>A new **Prompt Templates** pane creates, versions and **tests** prompt documents.</li><li>The Semantic Index editor can create an LLM inline.</li><li>Agent services can be sent a test message.</li></ul> |
| P7 | Namespaces guide, "Deploying the GenAI Flow Service Connector" ([test.vantiq.com/docs/system/namespaces](https://test.vantiq.com/docs/system/namespaces/index.html)): LLM metric collection is enabled with the metric configuration `{"enabled": true}`. The guide doesn't describe dimensions. |
| P8 | Testing Reference Guide ([dev.vantiq.com/docs/system/tests](https://dev.vantiq.com/docs/system/tests/index.html)): <ul><li>Unit tests for procedures, rules and inbound service event types; integration tests per project.</li><li>Outputs are validated by partial event-object match or by a custom validation procedure.</li><li>Test suites, reports, and run policies (scheduled, at least hourly, one test at a time).</li><li>Runs are triggered by an insert into `system.testreports`.</li><li>The guide says nothing about GenAI or non-deterministic output.</li></ul> |
| P9 | GenAI Builder Guide ([dev.vantiq.com/docs/system/genaibuilder](https://dev.vantiq.com/docs/system/genaibuilder/index.html)): <ul><li>Tracing is transient and meant for development.</li><li>Task auditing writes inputs and outputs to Vantiq audits.</li><li>`UnstructuredURL` and `UnstructuredContent` parse Markdown, HTML, DOCX, PDF and images (with OCR).</li><li>Structured output into a schema Type.</li></ul> |
| P10 | [Vantiq/Contributions](https://github.com/Vantiq/Contributions): `PumpAITroubleshooting` (a semantic index plus LLM sample, "not intended to be used as is"), and `ComponentAssemblies/GenAIComponents/GenAIBasics` (one component, `analyzeConversation`). |
| P11 | Grafana guide ([dev.vantiq.com/docs/system/grafana](https://dev.vantiq.com/docs/system/grafana/index.html)): developers see namespace dashboards, and Organization Administrators see all namespaces. Grafana isn't available on Edge servers. The guide doesn't list "LLM Activity" yet. |

**Repo evidence.** Each asset's `README.md` and `NOTES.md`, and `docs/FINDINGS-1.45.md` (F*, B*, R*, I*, G* codes).

---

## 1. AI Foundation (built): `com.vantiq.accel.ai.Foundation`

**Verdict: Already OOTB**

### What Vantiq does natively

- **The `system.llms` resource type is the product feature.** A named generative or embedding LLM holds the provider and model, Secret-referenced credentials (`apiKeySecret`), default parameters and an optional `systemPrompt`. Every GenAI flow, `submitPrompt`, `answerQuestion` and semantic index references it by name.
  - `vantiq://via/llms/manifest.txt` (intro).
  - `vantiq://via/llms/context/format.md` (Top-level properties; Secret references).
  - The asset is two such JSON objects, `llms/com/vantiq/accel/ai/Generative.json` and `Embedding.json`.
- **Install-time Secret binding is generic assembly configuration**, not something this asset adds. `configurationMappings` maps one property to `config.apiKeySecret` (FINDINGS F1, F15).
- **The platform already provisions a shared LLM for AI work.** `io.vantiq.a2a.agentDispatch` (`openai/gpt-5.4-mini`) is created with `VANTIQ_A2A_SECRET` as soon as an agent service is saved or installed (FINDINGS B9; live L7).
  - The asset's own README suggests reusing `VANTIQ_A2A_SECRET`.
- **The health check is trivial VAIL:** one `io.vantiq.ai.LLM.submitPrompt` call (`BIS/llm.md`).
  - Interactive key testing already exists in the IDE: the LLM Playground (1.39, and conversation export in 1.41, P4), and inline LLM creation from the Semantic Index editor in 1.45 (P6).

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| **A fixed naming contract** (`com.vantiq.accel.ai.Generative`, `com.vantiq.accel.ai.Embedding`) that sibling assemblies reference. It is needed because an assembly can't configure an LLM's model (F1) or a semantic index's `embeddingModel` (R8) at install, so shipped indexes must point at a fixed LLM name. | Real, but it is packaging glue for this asset family. A customer gets no new capability from it. |
| `Models.healthCheck()` with readable error output. | Negligible: about 40 lines of VAIL. |

### Recommendation

**Keep, narrowed to the delta.** Reframe it as a prerequisite, "Accelerator LLM bindings", not as an accelerator.
- Take it off the customer-facing asset list.
- Present it as "two named LLMs that the other assets expect", with the health check folded into each dependent asset's `healthCheck`.

**Confidence:** high.

### Questions for Vantiq product management

1. Will an assembly configuration property be able to take an LLM *name* (a resource-typed property) and map it to a semantic index's `embeddingModel` or `defaultQAModel`? Dependent assets would then not need fixed LLM names.
2. Is `io.vantiq.a2a.agentDispatch` intended to become a supported namespace-default LLM that other resources can reference?
3. Can a `dependentAssemblies` entry be satisfied by same-named resources the customer created, rather than by an install?

---

## 2. AI Foundation variants for other providers (idea)

**Verdict: Already OOTB**

### What Vantiq does natively

- **Built-in providers** are selected by the `modelName` prefix.
  - Generative: `openai/`, `anthropic/`, `bedrock/`, `azure-openai`, `google-genai/`, `nvidia-nim/`.
  - Embedding: `openai/`, `bedrock/`, `azure-openai-embedding`, `google-genai/`, `nvidia-nim/`, `huggingface/`. HuggingFace embeddings run locally with no credentials.
  - Any other model works through a custom LangChain `config.class_name`, for example Ollama.
  - Source: `vantiq://via/llms/context/provider-list.md` (Built-in providers; Custom definition). Anthropic and HuggingFace embeddings were added in 1.44 (P1).
- **The credential shape for each provider is documented:**
  - `vantiq://via/llms/context/providers/bedrock.md`: `awsAccessKeyIdSecret`, `awsSecretAccessKeySecret`, `aws_region`.
  - `vantiq://via/llms/context/providers/azure-openai.md`: `apiKeySecret`, `azure_deployment`, `azure_endpoint`, `openai_api_version`.
  - `anthropic.md`: `apiKeySecret`.
- **Seven normalized parameters** work across providers: `vantiq://via/llms/context/config-parameters.md`.

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| A variant is the same two JSON objects with a different `modelName` and `config`. | None. |

The idea is also hard to ship as a generic assembly, so even the packaging delta fails:
- An assembly can override only `config.apiKeySecret` (FINDINGS F1). An Azure variant would bake in the author's `azure_deployment` and `azure_endpoint`, and a Bedrock variant the author's `aws_region`. Both are customer-specific.
- Anthropic has no embedding model (provider-list.md), so an "Anthropic variant" would have to pair two providers.
- `embeddingModel` is immutable on an index (`vantiq://via/semanticindexes/context/common.txt`, Immutability constraints). Swapping variants under installed RAG assets means recreating every index.

### Recommendation

**Drop and replace with a short how-to recipe:** "Bind the accelerator LLM names to your provider".
- For each provider, give the `system.llms` JSON for `com.vantiq.accel.ai.Generative` and `Embedding`, linking the VIA provider docs.
- Add two warnings: create the LLMs before installing assets with semantic indexes, and changing the embedding model means re-ingesting.

**Confidence:** high on the overlap; medium on how the recipe interacts with `dependentAssemblies` (Q3 of asset 1).

### Questions for Vantiq product management

1. Is there a plan for assembly configuration to map `modelName` and arbitrary `config.*` keys of an LLM?
2. Can `runtimeConfig` override the model per call? This is FINDINGS O4, still open.
3. What is the supported way to point an *installed*, read-only LLM at another provider?

---

## 3. Document Q&A (built): `com.vantiq.accel.rag.DocumentQA`

**Verdict: Assembled from OOTB parts.** The core, cited answers with conversation memory over ingested text, URLs and documents, is Already OOTB. The extras are native parts wired together.

### What Vantiq does natively

**Ingesting text, URLs and documents**
- Semantic index entries support four methods: embedded content, remote URL (with `httpHeaders`), Vantiq document reference, and file upload.
- The server parses, chunks and embeds asynchronously, with a `uploadPending`, `loading`, `loaded`, `empty`, `failed` status lifecycle (`vantiq://via/semanticindexes/context/entries.txt`, Four ingestion methods; Entry status lifecycle).
- The parser handles PDF, DOCX, HTML, Markdown and images with OCR (P9).
- Re-adding an id replaces the entry and re-embeds it (R3). The asset's ingest procedures are thin wrappers over `addEntries` (`DocumentQA_addSource.vail`, line 44).

**`ask` with cited answers and memory**
- `io.vantiq.ai.SemanticSearch.answerQuestion(indexName, question, qaLLM, conversationId, minSimilarity, contextPrompt, answerProperties, runtimeConfig)` returns `answer` plus a `metadata` array of the source entries used (`BIS/semanticsearch.md`).
- The index config has `returnSourceDocuments` (default true) and `rephraseQuestion` (default true), which rewrites follow-ups using the conversation (`vantiq://via/semanticindexes/context/common.txt`, config).
- With no passage above `minSimilarity`, the answer is "I don't know." and nothing else is synthesized. `defaultQAModel` and `defaultMinSimilarity` sit on the index.
- **Live L6:** this native call on the asset's own installed index returned the same answer as the asset, attributed to `acme-travel-policy`.

**Conversation memory**
- `io.vantiq.ai.ConversationMemory` (start, get, add and end, 30-minute expiry, events) is native (`BIS/conversationmemory.md`).
- So are the RAG component's `useConversation` and the `Conversation` component (`GC/ai-patterns/rag.md`; `GC/resources/conversation.md`).

**`search`**
- `SemanticSearch.similaritySearch(indexName, query, minSimilarity, metadataFilter, limit)` returns `content`, `metadata` and `score` (`BIS/semanticsearch.md`).

**Optional LLM reranking**
- `SemanticIndexWithCompression` with `ListwiseRerank` or `CohereRerank` (`GC/catalog.md`, Document compressors; `GC/document-compressors.md`).
- The asset's `retrieveReranked` is exactly this native component with one stage (NOTES, "What's in the assembly").

**A prebuilt RAG and a chat front end**
- `io.vantiq.ai.components.RAG` (L2) and the `AnswerQuestion` VEH activity pattern (`vantiq://via/collaborationtypes/context/activity-pattern-list.txt`, GenAI).
- The Conversation widget can call a GenAI or standard procedure with streaming (P3).

**A custom answer prompt (the asset's main reason for hand-coding)**
- An LLM's `systemPrompt` is prepended to every invocation, *including `answerQuestion`* (`vantiq://via/llms/context/format.md`, System prompt).
- For full control, VIA documents hand-wiring `SemanticIndex` → `PromptFromTemplate` → `LLM` (`GC/catalog.md`, Common compositions; `rag.md`, Authoring guidelines).
- So the NOTES claim that neither path accepts a custom answer prompt only holds for the RAG component's own configuration.

**Remove, list and share**
- Remove with `removeEntries`, and list through `ArsSemanticIndexEntry` (entries.txt).
- An index can be published to a catalog so other namespaces share it (common.txt, Sharing a semantic index across a catalog; P2).

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| Inline numbered `[n]` citations, deduplicated per source, with the best score and a snippet. Native returns a source list without scores or inline markers. | Moderate convenience. About 80 lines of VAIL (`buildContext`), or one PromptFromTemplate task. |
| `answerInstructions` configurable at install. Natively this is `systemPrompt` on a QA LLM, but an installed LLM is read-only. | Minor. |
| Citations return only the caller's metadata keys, not the parser's metadata noise (R4). | Minor. |
| An `allowedUrlPrefixes` allow-list on URL ingestion. The native `uri` entry has none. | Minor, but a real security point when MCP clients can ingest. |
| `healthCheck` and `listSources` wrappers; a fixed service interface for MCP exposure. | Minor. Any service can be exposed. |
| Tuning knowledge: a `minSimilarity` of about 0.3 suits text-embedding-3-small, against VIA's suggested 0.5 to 0.7 (R5). | Documentation value only. |

In total this is under a day of wiring for a Vantiq developer.

### Recommendation

**Drop and replace with a short how-to recipe:** "Cited Q&A over a semantic index".
1. Create an index with `defaultQAModel`, keeping `returnSourceDocuments` and `rephraseQuestion` at their defaults.
2. Load entries by URL, document or upload.
3. Call `answerQuestion(indexName, question, conversationId, minSimilarity: 0.3)` and render `metadata` as the sources.
4. When you need your own prompt or numbered citations, use a GenAI procedure `SemanticIndex` → `PromptFromTemplate` → `LLM`, or `SemanticIndexWithCompression` for reranking.
5. For untrusted ingestion, validate URLs against an allow-list before calling `addEntries`.

If field teams insist on a drop-in piece, the most that's justified is a small **"numbered-citation RAG" GenAI Component**, not a service plus an index plus 13 procedures.

**Confidence:** high. The native path was exercised live (L6).

### Questions for Vantiq product management

1. Will `answerQuestion` or the `RAG` component accept a custom QA prompt? Today `qaProcedure` is only for external or remote indexes (`vantiq://via/semanticindexes/context/common.txt`, qaProcedure).
2. Are similarity scores and numbered citations in `answerQuestion` and `RAG` results on the roadmap?
3. Is a VAIL binding for `addEntries` and `removeEntries` planned? Today it takes `ResourceAPI.executeOp` (R2).
4. Is VIA's 0.5 to 0.7 similarity guidance meant to hold for `text-embedding-3-small`?

---

## 4. Document Intake (built): `com.vantiq.accel.intake.DocumentIntake`

**Verdict: Partly OOTB**

### What Vantiq does natively

**Reading PDFs, images and text into a prompt**
- A Document or Temp Blob reference in a human message is materialized by MIME type, in GenAI flows, in `submitPrompt` and in the SubmitPrompt VEH: images as `image` blocks, PDFs and Office files as `file` blocks, and text as text (`vantiq://via/llms/context/content.md`, Content-block forms; What the model receives; Quota and size).
- This arrived in 1.44 and 1.45 (P1, P6). The asset's NOTES I1 confirm this is the mechanism it uses.

**Structured extraction into a Vantiq Type**
- The GenAI Flow **LLM component** with `outputType: "Json"` and `outputTypeSchema: <Type FQN>` (or `Type[]`) sends the schema to the provider's structured-output API.
- OpenAI and Azure use strict mode, Gemini a response schema. Fields outside the schema are dropped, and Type property descriptions reach the model (`GC/resources/llm.md`, Output parsing; outputTypeSchema notes).
- The live schema confirms `outputType` and `outputTypeSchema` (L2). This came in 1.41, and JSON Schema generation from any Type in 1.43 (P4, P2).
- **The asset's design premise is therefore wrong.** NOTES design decision 1 says a flow adds nothing, and I2/B13 say JSON mode isn't reachable. That is true only for VAIL `submitPrompt`. A GenAI procedure gets schema-conformant JSON into a Vantiq Type natively, which would make the asset's `schemaFromType`, `normalizeProperty` and `parseReply` (defensive parsing of fenced JSON) largely unnecessary.

**Text and OCR extraction without an LLM**
- `UnstructuredURL` and `UnstructuredContent` loaders with `strategy` set to `hi_res` or `ocr_only` (L2, P9).
- They cover DOCX, which the asset refuses.

**Classifying a document before extraction**
- `Categorize` (`GC/ai-patterns/categorize.md`).

**Storing records and enforcing required fields**
- The `SaveToType` activity pattern, and Types with `required` properties (`vantiq://via/collaborationtypes/context/activity-pattern-list.txt`, Data Operations; `vantiq://via/types/context/common.txt`).

**Human review**
- The building blocks are native: Collaboration patterns (`EstablishCollaboration`, `Assign`, `Escalate`, `CloseCollaboration`), `Notify` to mobile users with a response event (activity-pattern-list.txt, Collaboration; User Interaction), and `io.vantiq.ai.Agent.requestUserInput` for agent flows (`vantiq://via/agents/manifest.txt`, agent-user-input).

**Events**
- Service event types and `PUBLISH ... TO SERVICE EVENT` are standard (FINDINGS I10).

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| **A review-queue lifecycle:** an `IntakeRecord` type; `submit`, `listPending`, `approve` with corrections that are validated again, and `reject`; optimistic-concurrency conflict detection; `Extracted` and `ReviewRequired` events with a versioned payload. | **Significant.** Nothing shipped does this as a unit. Collaboration plus Notify could, at roughly 1 to 3 days. |
| Per-field self-reported confidence and a `reviewThreshold` routing rule. | Moderate. The asset's own NOTES (I9) say the confidence isn't reliable; required-field and validation checks do the real gating. |
| Validation beyond type conformance: `pattern`, `minimum`, `maximum`, enum spelling, currency strings to numbers, date normalization, required-field paths such as `lineItems[0].description`, missing versus empty. | Moderate. Strict structured output covers types, enums and shape, but not post-extraction business rules. |
| Three schema forms: Type, JSON schema, field map. Native `outputTypeSchema` takes a Type FQN only. | Minor convenience. |
| Pre-call size, content-type and quota checks (`documentExpansion`). | Minor. |

### Recommendation

**Keep, narrowed to the delta.** Rename and reframe it as **"Extraction Review Queue"**, a human-in-the-loop record, validation and events for AI extraction.
- Replace its own extraction call with a GenAI procedure using the LLM component's native `outputTypeSchema`, so OpenAI strict mode enforces the shape.
- Accept results from any extractor, whether a native flow or a VEH.
- Drop the hand-written Type-to-JSON-schema conversion and the defensive JSON parsing.
- Keep the field-map form only as a thin helper, if at all.

**Confidence:** medium-high. The structured-output path is confirmed by VIA and the live component schema, but it wasn't executed in this audit.

### Questions for Vantiq product management

1. Is `outputTypeSchema` combined with a `file` or `image` content block in the same LLM task supported and tested, for example for an invoice PDF into a Type?
2. Will `io.vantiq.ai.LLM.submitPrompt` get a structured-output option, so VAIL callers aren't forced into a flow?
3. Is a native review or approval inbox, beyond Collaboration plus `Notify` in the mobile app, on the roadmap?
4. Is exposing logprobs or per-field confidence planned?

---

## 5. Guardrails (built): `com.vantiq.accel.guardrails.Guardrails`

**Verdict: Partly OOTB**

### What Vantiq does natively

**`NeMoGuardrails` component**
- Input, output and dialog rails from CoLang v1 and YAML documents, including NeMo's built-in self-check input and self-check output rails, with per-flow model overrides (`GC/guardrails/nemo-guardrails.md`; live schema L2).
- The asset's `nemo` engine *is* this component with the asset's own CoLang and YAML (Guardrails NOTES, "What's in the assembly").

**`Categorize` component**
- LLM classification into fixed categories, with 0 to 100 scores for each category.
- VIA documents the classify-then-route composition with `Branch` (`GC/ai-patterns/categorize.md`; `GC/catalog.md`, Common compositions).
- The asset's default `categorize` engine is one `Categorize` task per direction (NOTES).

**Guardrail scope**
- VIA's component catalog groups input and output validation, content filtering, PII redaction and dialog control under Guardrails, delivered through NeMo (`GC/catalog.md`, Guardrails).
- Whether NeMo's sensitive-data rails are available in Vantiq's GenAI Flow service wasn't verified.

**Other native guardrails**
- **Tool-call gating:** the tool authorizer (`vantiq://via/llms/context/tools.md`; FINDINGS C3).
- **Policy instructions:** the LLM `systemPrompt` (format.md).
- **Gemini safety filters:** `safety_settings` (LLM Reference Guide, Google section).

**Guardrails-AI**
- `GuardrailsAI` and `GuardrailsAIServer` were added in 1.42 and removed in 1.43 and 1.44, with NeMoGuardrails named as Vantiq's alternative (P1, P2, P3).
- **But both component definitions are still on the 1.45 server** (L1, L2). VIA's NeMo doc still tells authors to pick `<aicomp_guardrails_ai>` for validator-shaped checks, a tag the catalog no longer defines (`GC/guardrails/nemo-guardrails.md`, Authoring guidelines).
- The asset README says it replaces the Guardrails-AI integration that 1.44 removed. Vantiq's own replacement is NeMoGuardrails, so the claim overstates the gap.

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| **Deterministic personal-data detection and redaction** with checksum validation (Luhn cards, IBAN mod-97, SSN, UK NI, phone numbers, email), run before any LLM sees the text, at zero LLM cost. No native equivalent was found. The closest native one, Guardrails-AI's validators, was removed. | **Significant.** |
| One `screenInput` and `screenOutput` API whose policy (`blockedCategories`, `confidenceThreshold`, `allowedTopics`, `piiAction`, `failOpen`) is set at install. Native components are configured when the flow is authored, and installed resources are read-only. | Moderate. |
| Prompt engineering for the categories (definitions, examples, fencing of untrusted text), with measured results (G3, the test suites). | Moderate (know-how). |
| The `evaluate()` test runner. | Belongs to asset 6. |
| The `ScreenText` component for flow authors. | Minor. |
| The `nemo` engine. | Negligible: a wrapper over the native component. |

### Recommendation

**Keep, narrowed to the delta.** Rename it **"PII Redaction and Safety Screen"**.
- Keep the deterministic PII layer and the install-configurable categorize policy.
- Drop the `nemo` engine. Replace it with a recipe, "NeMo self-check rails with your own LLMs", that carries findings G9, G11 and B14.
- Move `evaluate` into asset 6.
- Remove the "replaces Guardrails-AI" line from the README.

**Confidence:** medium-high. Whether NeMo in Vantiq covers PII natively is unverified.

### Questions for Vantiq product management

1. Are the `GuardrailsAI` and `GuardrailsAIServer` definitions still on 1.45 servers functional and supported, or leftovers that will be deleted?
2. Does Vantiq's GenAI Flow service ship NeMo's sensitive-data detection (Presidio), jailbreak heuristics or content-safety rails? If it does, the PII delta shrinks.
3. Is a deterministic PII redaction primitive, as a VAIL procedure or a component, planned?
4. Please fix the dangling `<aicomp_guardrails_ai>` reference in VIA's NeMo doc.

---

## 6. Evaluation harness (idea)

**Verdict: Partly OOTB**

### What Vantiq does natively

**Test runner, suites, reports and scheduling**
- The Vantiq Testing framework: unit tests for procedures, rules and service event types; integration tests per project.
- Outputs are validated by partial match or by a custom **validation procedure** that returns true or false.
- Test suites, `system.testreports`, and run policies for scheduled runs (P8).
- Live L4 confirms that `system.tests`, `system.testsuites` and `system.testreports` exist on 1.45.
- A GenAI procedure gets a generated bridge procedure (FINDINGS R6), so it can be unit-tested like any procedure.

**Inspecting AI runs**
- GenAI Flow tracing for development, and per-task `enableAuditing` that writes inputs and outputs to `system.audits` (`vantiq://via/genaiflows/context/flows/format.md`, `disableTracing` and `enableAuditing`; P5, P9).

**Interactive prompt testing**
- The 1.45 Prompt Templates pane creates, versions and tests prompt documents (P6).
- The LLM Playground.
- The Execute button for embedded flows (1.43, P2), and agent test messages (1.45).

**LLM-as-judge building blocks**
- `Reflection` (a generator plus a judging reflector), `Categorize` (scored labels) and `Consensus` (`GC/catalog.md`, AI patterns).

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| **AI-specific scoring:** aggregate metrics over a labelled dataset (accuracy, precision, recall, false positives), LLM-judge rubrics, semantic-similarity scoring, and comparisons across models and prompts with regression baselines. Native tests are pass/fail per output. | **Significant.** |
| Golden-dataset management. | Moderate. |

The native framework has limits for this job. Its guidance stresses deterministic inputs, and run policies run at most hourly, one test at a time (P8).

### Recommendation

**Keep, narrowed to the delta.** Build it *on* the native test framework, not beside it. Call it **"AI evaluators for Vantiq Tests"**:
- Validation procedures for an LLM judge (through `Categorize` or a scored prompt), semantic similarity, regex and schema checks.
- A scorecard procedure that aggregates `system.testreports` into metrics.
- Merge Guardrails' `evaluate` and its suites into it as the first evaluator set.
- Don't build a parallel test runner.

**Confidence:** medium. No native test was run against a GenAI procedure.

### Questions for Vantiq product management

1. Can unit tests target GenAI procedures and components directly, without the bridge procedure?
2. Is evaluation (datasets, judges, metrics) on the GenAI Builder roadmap?
3. Does the Prompt Templates pane's testing cover batch evaluation, or only single runs?
4. Can a test report carry numeric scores, not just successes and failures?

---

## 7. Cost and ROI meter (idea)

**Verdict: Partly OOTB**

### What Vantiq does natively

**Token metering**
- The GenAI Flow Service connector collects LLM metrics centred on token usage once its metric configuration is `{"enabled": true}`. They are shown in the **"LLM Activity"** Grafana dashboard (P1, P7).
- Every LLM call, flows and VAIL `submitPrompt` alike, goes through that connector (FINDINGS F12), so it is the natural point to meter.
- Grafana scopes access by role: developers see namespace dashboards, and Organization Administrators see all namespaces (P11).

**Pre-call token counting**
- The LLM component's `outputType: "Token Count"` returns the rendered prompt's token count without calling the model (`GC/resources/llm.md`, Output parsing; live L2).

### What the asset adds beyond that

| Delta | Significance |
|---|---|
| **Currency cost** (price tables per model) and **attribution** to an asset, use case or business transaction, rolled up into ROI (value per outcome). | **Significant** for business reporting. Not native, as far as the docs show. |
| Metering on **Edge** servers, which have no Grafana (P11). | Moderate, and only if Edge customers need it. |
| **Per-call capture "around AI Foundation"** | **Not feasible as designed, and it duplicates native metering with worse data.** `submitPrompt` returns a String. `io.vantiq.ai.ChatMessage` and `ArsLLM` carry no usage fields (L3). Assets call LLMs by name, so AI Foundation is no interception point. The repo already records that Vantiq reports no usage per call; the only per-call readout found is NeMo's `explain()` inside a NativeLCEL task (FINDINGS G1). A VAIL wrapper could only *estimate* tokens. |

### Recommendation

**Keep, narrowed to the delta.** Make it an **"LLM ROI report"** that reads the native LLM Activity metrics and applies price tables and business-outcome counts.
- Drop the per-call capture layer.
- If PM confirms the native metrics are labelled per LLM resource and namespace, replace even this with a recipe: enable connector metrics, then add a Grafana panel of tokens times price.

**Confidence:** medium-low. The native metrics couldn't be observed from a developer namespace (L8), and their dimensions aren't documented.

### Questions for Vantiq product management

1. Which labels do the LLM Activity metrics carry: namespace, LLM resource name, model, flow or procedure, caller? Do they separate prompt, completion and embedding tokens?
2. Is metric collection enabled on test.vantiq.com and on customer clusters by default?
3. Can the underlying series be queried from VAIL or REST, not only seen in Grafana?
4. Is cost (price per model) or budget alerting planned?
5. Is anything available on Edge?

---

## Summary table

| # | Asset | Verdict | Main native overlap | Real delta | Recommendation | Confidence |
|---|---|---|---|---|---|---|
| 1 | AI Foundation | **Already OOTB** | `system.llms` with Secret references; the platform-provisioned `io.vantiq.a2a.agentDispatch` | Fixed LLM-name contract for sibling assemblies (packaging glue) | Keep, narrowed: reframe as the prerequisite "Accelerator LLM bindings" and take it off the accelerator list | High |
| 2 | AI Foundation variants | **Already OOTB** | Built-in providers (OpenAI, Anthropic, Bedrock, Azure, Gemini, NIM, HuggingFace) plus custom LangChain classes | None; Azure and Bedrock can't even be configured at install (F1) | Drop; replace with a per-provider recipe | High |
| 3 | Document Q&A | **Assembled from OOTB parts** (core Already OOTB) | `answerQuestion` with source metadata, `rephraseQuestion` and `conversationId`; four entry ingestion methods; `similaritySearch`; `SemanticIndexWithCompression` and `ListwiseRerank`; `RAG` component; `systemPrompt` | Numbered `[n]` citations with scores, URL allow-list, metadata hygiene | Drop; replace with a "cited Q&A" recipe (optionally one small citation component) | High |
| 4 | Document Intake | **Partly OOTB** | Multimodal Document references; LLM component strict structured output into a Vantiq Type; Unstructured OCR loaders; Collaboration and Notify | Review-queue lifecycle, business-rule validation, routing, events | Keep, narrowed: "Extraction Review Queue" on native structured output | Medium-high |
| 5 | Guardrails | **Partly OOTB** | `NeMoGuardrails` (the nemo engine); `Categorize` (the default engine); tool authorizer | Deterministic checksum-validated PII redaction; install-time policy API | Keep, narrowed: "PII Redaction and Safety Screen"; drop the nemo engine; move `evaluate` to asset 6 | Medium-high |
| 6 | Evaluation harness | **Partly OOTB** | Vantiq Testing (tests, suites, validation procedures, reports, run policies); tracing and auditing; Prompt Templates testing; `Reflection` and `Categorize` as judges | Dataset-level AI metrics, judges, model and prompt comparison | Keep, narrowed: evaluators and scorecards on native Tests, absorbing Guardrails' `evaluate` | Medium |
| 7 | Cost and ROI meter | **Partly OOTB** | GenAI Flow Service connector token metrics and the "LLM Activity" Grafana dashboard (1.44); `Token Count` | Price conversion, business attribution, ROI; Edge | Keep, narrowed: an ROI report on native metrics; drop per-call capture | Medium-low |

## Cross-cutting findings

1. **Two built assets rest on premises that native features contradict.**
   - Document Intake hand-parses JSON because JSON mode is unreachable. That is true only for VAIL `submitPrompt`; the GenAI Flow LLM component has strict structured output into a Vantiq Type (since 1.41).
   - Document Q&A hand-codes RAG because no custom prompt is possible. Yet LLM `systemPrompt` applies to `answerQuestion`, and VIA documents the hand-wired flow.
2. **Native token metering has existed since 1.44**, through the GenAI Flow Service connector metrics and the "LLM Activity" Grafana dashboard. The Cost meter's capture layer duplicates it, and it can't be built from VAIL anyway.
3. **Both of Guardrails' LLM engines are thin wrappers over shipped components** (`Categorize`, `NeMoGuardrails`). Only the PII patterns and the install-time policy layer are new.
4. **There are Guardrails-AI inconsistencies to report.** The component definitions are still on 1.45 although the release notes say they were removed, and VIA's NeMo doc still points to them.
5. **Every built asset in this group is mostly wiring of native parts.** The defensible deltas are the human review lifecycle (Intake), deterministic PII redaction (Guardrails), AI scoring on top of native Tests (Evaluation) and cost and ROI attribution (Cost meter).
