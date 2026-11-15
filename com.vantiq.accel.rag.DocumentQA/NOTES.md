# Document Q&A (com.vantiq.accel.rag.DocumentQA) v0.1.0 — session notes

> **2026-10-25: retired.** Removed from the catalog and uninstalled from Test2 at the user's request; see [RETIRED.md](RETIRED.md) and the recipe [`recipes/cited-document-qa.md`](../recipes/cited-document-qa.md).

> **2026-10-25: a native recipe replaces this asset.** See [`recipes/cited-document-qa.md`](../recipes/cited-document-qa.md), "Cited Q&A over a semantic index". The 2026-10-24 out-of-the-box audit found Document Q&A to be native parts wired together. The recipe was run end to end in Test2 with scratch resources, which were then deleted; spend was about $0.005. Two things are covered there:
> - Numbered `[n]` citations come from the answering LLM's `systemPrompt`, matched to `answerQuestion`'s `metadata` order.
> - The URL allow-list is a small VAIL wrapper.
>
> The recipe maps every public procedure and setting of this asset to its native call. Retiring the asset is the user's decision; nothing here was changed.
>
> New findings from the recipe run, for FINDINGS:
> - A multi-line literal-String `PromptFromTemplate` template saves cleanly but fails every run with `SyntaxError: unterminated string literal`.
> - Fanning out from a GenAI flow task re-runs its upstream chain once per branch, so a retrieval and rerank ran twice.
> - `systemPrompt` edits apply on the next call; unlike B6, they aren't cached.
> - `similaritySearch` `metadata` is an Object, which settles the open point in R4.

Built 2026-10-19 (UTC) on test.vantiq.com 1.45.0-SNAPSHOT. These notes are for the coordinator to merge into `README.md`, `standards/` and `docs/`. Nothing outside this folder was edited.

## Status

| Item | State |
|---|---|
| Compiles | Every resource saves with no `vailErrors`: the service, 13 VAIL procedures, the GenAI procedure `retrieveReranked` and the semantic index. |
| Published | `Publisher.publishAssembly` from Test, twice. Catalog entry version 2 is the current one (0.1.0 revision 2). |
| Installed in Test2 | Yes, with configuration `{maxChunks: 5}`, while holding the Test2 lock (03:49:13Z to 03:56:29Z). Installed, then reinstalled once to pick up revision 2. |
| `healthCheck()` in Test2 | `healthy: true`, 3 sources loaded, no issues, `settings.maxChunks: 5` (from the install configuration). |
| Folder | Synced with `python -I tools/sync_project.py com.vantiq.accel.rag.DocumentQA`: 20 files, nothing missing. |
| OpenAI key | The Test2 key started working between 03:34Z (`UNSET`) and 03:50Z (`healthy: true`). The coordinator confirmed it went live at 03:36Z, after reinstalling AI Foundation in Test2 to clear stale cached Secret values in its LLMs (B6). That reinstall explains the 03:35:58Z timestamps in the dependency baseline below, so the baseline was taken after the fix. The Test (author) key was still `UNSET` at 03:48Z. LLM success paths were therefore tested in Test2 only. Document Q&A creates no LLMs of its own and never reported `UNSET` in Test2, so B6 doesn't affect it and no reinstall is needed. |

## What's in the assembly

| Resource | Notes |
|---|---|
| `com.vantiq.accel.rag.KnowledgeBase` (semantic index) | `embeddingModel: com.vantiq.accel.ai.Embedding`, `defaultQAModel: com.vantiq.accel.ai.Generative`. Installs hidden. |
| `com.vantiq.accel.rag.DocumentQA` (service, visible) | Public: `ingestText`, `ingestUrl`, `ingestDocument`, `ask`, `search`, `listSources`, `removeSource`, `healthCheck`. Private: `settings`, `addSource`, `retrieve`, `buildContext`, `condenseQuestion`. |
| `DocumentQA.retrieveReranked` (GenAI procedure, private) | `SemanticIndexWithCompression` with one `ListwiseRerank` stage (`top_n: 10`, LLM `com.vantiq.accel.ai.Generative`). Used only when `rerankChunks` is true. |
| `com/vantiq/accel/rag/DocumentQA/README.md` (visible) | Follows standards §3.4 and points to `ServerKit.exposeService` for Claude, Copilot and Cursor. |
| Configuration | `answerInstructions`, `noAnswerText`, `maxChunks`, `minSimilarity`, `maxAnswerTokens`, `rerankChunks`, `allowedUrlPrefixes`. All are optional with defaults, and all are mapped to the single private procedure `DocumentQA.settings`. |
| `dependentAssemblies` | `[{name: "com.vantiq.accel.ai.Foundation", catalog: "AssetReusability_Catalog"}]` |

## Design decisions

- **`ask` is VAIL, not the RAG component.** I compared it with `io.vantiq.ai.components.RAG` (read with `selectOne`) and with `SemanticSearch.answerQuestion`.
  - Neither accepts a custom answer prompt, so the `answerInstructions` setting could not be honoured. The VIA RAG doc itself says to hand-wire when you need "different prompt template".
  - `answerQuestion` also has no passage `limit`.
  - The VAIL path does the following:
    - It uses `similaritySearch`, which returns scores for the citations.
    - With conversation memory, it uses `ConversationMemory` and stores only the question and answer, not the passages.
    - It rewrites follow-ups into standalone questions with one short LLM call, `condenseQuestion` (`max_tokens: 100`).
    - It skips the generative call when nothing passes `minSimilarity`.
- **A GenAI flow is used where it adds something VAIL doesn't have.** That place is LLM reranking (`ListwiseRerank`). It is opt-in (`rerankChunks: false` by default) because it costs one extra LLM call per question. It also exercises GenAI-procedure packaging for the coordinator: see findings R6 and R7.
- **One settings helper.** Every configuration property is mapped to `DocumentQA.settings()`, which reads `ResourceConfig.getOrDefault`, clamps the values and returns them. Other procedures call the helper. This works both in the author namespace through `system.assemblyconfigs` and after install (R9).
- **Citations are per source.** Passages from one source share one number `[n]`, matching `sources[n-1]`. Each source keeps its best score and snippet, plus only the metadata the caller supplied (R4).
- **Re-ingesting replaces.** `sourceId` defaults to the URL or document name (a generated id for text). Ingesting with the same id replaces the entry (R3), which keeps a knowledge base current.

## Verification

| Procedure | Test (author, placeholder key) | Test2 (installed, real key) |
|---|---|---|
| `healthCheck` | Runs. Reports `healthy: false` with the 401, the index details, entry counts by status and the issues. | **`healthy: true`**, before and after the test corpus was loaded. |
| `listSources` | Runs. Empty, then 4 failed entries with errors. The `status` filter and `limit` work. Newest first. | Lists 5 `loaded` sources with their metadata. |
| `ingestText` | Runs. Accepted (`loading`, then `failed` with the 401). Replacing by `sourceId` works (`replaced: true`), and the title falls back to `metadata.title`. Empty text gives `com.vantiq.accel.rag.text.empty`. | **Loaded** (plain text and Markdown). |
| `ingestUrl` | Runs. Accepted. `ftp://` gives `url.invalid`, and the `allowedUrlPrefixes` block works (`url.notAllowed`). | **Loaded** (`https://example.com/`). |
| `ingestDocument` | Runs. Accepted, and accepts a leading `/documents/`. A missing document gives `document.notFound`. | **Loaded** the installed README, which split into about 11 passages. |
| `search` | 401 from the connector (clean error). | **Works.** The relevant passage scored 0.48, and an off-topic query returned 0 results above 0.3. |
| `ask` | 401 from the connector (clean error). | **Works.** Cited answers for text, Markdown and document sources. A 3-turn conversation rewrote follow-ups correctly ("they" became "passwords"). The off-topic question returned `noAnswerText`, `grounded: false`, with no generative call. |
| `removeSource` | Runs. An existing id gives `removed: true`, an unknown id gives `removed: false`. | Removed 2 sources. |
| `settings` (private) | Runs through every public procedure. The overlay test with `system.assemblyconfigs` passed (R9). | The install configuration `maxChunks: 5` shows in `healthCheck`. |
| `addSource` (private) | Runs through the ingest procedures. | Same. |
| `buildContext` (private) | Unit-tested through an identical copy in a scratch service with synthetic passages: deduplication by source, best score and snippet, null safety, and both metadata paths. | Runs through `ask`. |
| `retrieve` (private) | Runs through `search` and `ask` (fails at embedding, as expected). | Both branches: plain similarity search, and the rerank branch through `retrieveReranked`. |
| `condenseQuestion` (private) | Not reachable without the key. | Runs on every follow-up (2 runs, both correct). |
| `retrieveReranked` (GenAI) | Compiles. | **Works** with `rerankChunks: true`, set temporarily in Test2's configuration for this assembly and then reverted: `reranked: true`, score null. |

Not verified:
- Exposing the service through `ServerKit.exposeService`. The README documents it, but I didn't create an MCP server, to keep within scope.
- Uninstalling.
- Installing into a namespace that doesn't have AI Foundation (see R1).

## dependentAssemblies: what it actually does (first test of the mechanism)

1. **Saving the project in the author namespace already triggers the dependency install, in that namespace.**
   - `upsert` of the project in Test returned `io.vantiq.assembly.dependents.install.failed: Failed to install the following dependent assemblies: {AssetReusability_Catalog=[com.vantiq.accel.ai.Foundation]}`.
   - The project was saved anyway: `ars_version` 1, with `dependentAssemblies`.
   - No `ArsRuleSnapshot` error record was written, so the cause isn't visible. Likely causes: AI Foundation is an authored local project in Test, or its required `openAIKeySecret` isn't supplied.
   - The failed attempt left `{name: com.vantiq.accel.ai.Foundation, operation: install, type: assembly}` in Test's `system.catalogs` `requestedEntries` (same symptom as B3). I left it alone, since the catalog bookkeeping isn't mine to edit.
   - AI Foundation's project in Test was not modified (`ars_version` 4, `ars_modifiedAt` 02:52:21Z, unchanged).
   - Expect the same error on every later save of this project in Test.
2. **Publishing carries the dependency.** The catalog entry's `properties.dependentAssemblies` equals the project's.
3. **Installing into Test2, where AI Foundation is already installed, succeeds and leaves AI Foundation completely untouched.** Before and after are identical:
   - project `ars_version` 2, `ars_modifiedAt` 03:35:58.851Z
   - `assemblyconfigs` v4, `{openAIKeySecret: "OpenAIKey"}`
   - both `resourceconfigs` v4
   - `ArsCatalogConsumer` v2, `version` 1
   - both LLMs v1
   - `com.vantiq.accel.ai.Models` v2

   Only a Document Q&A install was added to Test2's `requestedEntries`. The installed Document Q&A project keeps `dependentAssemblies`. A reinstall also left AI Foundation untouched.
4. **Untested:** the install into a namespace without AI Foundation. It would need a third consumer namespace (F13 says a person has to create it). The open question is how AI Foundation's required `openAIKeySecret` would be supplied. Install configuration is per assembly, and nothing documented passes it to a dependency. That's why the README says "Install AI Foundation first".

Suggested text for standards §5: "`dependentAssemblies` is verified when the dependency is already installed: install leaves it and its configuration untouched. Saving the project in the author namespace tries to install the dependency there and returns `io.vantiq.assembly.dependents.install.failed`; the save still applies. READMEs should still say to install AI Foundation first."

## Findings for the coordinator (R = this asset; candidates for FINDINGS-1.45.md)

- **R1.** dependentAssemblies behaviour: see the section above.
- **R2. Semantic index entries from VAIL** (no VAIL binding is documented):
  - Add with `ResourceAPI.executeOp({op: "addEntries", resourceName: "system.semanticindexes", resourceId: <index>, object: [<entry>, ...]})`. It returns the saved entries.
  - Remove with the same message, `op: "removeEntries"` and `object: [<id>, ...]`. Unknown ids are silently ignored.
  - List with `SELECT ... FROM ArsSemanticIndexEntry WHERE indexName == <index>`. Inside a `package` this needs `import type ArsSemanticIndexEntry`. Without it the compiler looks for `<package>.ArsSemanticIndexEntry`.
- **R3.** Adding an entry with an existing `id` replaces it in place: same `_id`, `ars_createdAt` kept, status back to `loading`, metadata replaced, and it is re-embedded.
- **R4. Metadata the platform adds:**
  - On every entry: `id` and `indexKey`. URL entries also get `uri`.
  - On every passage returned by `similaritySearch` and `retrieveChunks`: the entry metadata plus Unstructured parser metadata, such as `languages`, `filetype`, `filename`, `category`, `category_depth`, `element_id`, `parent_id`, `_id` and `_collection_name`. Markdown documents also get `text_as_html` (a large HTML table repeated on every passage) and `emphasized_text_*`. Document passages also get `url`, the document's download URL.
  - The VIA docs type `similaritySearch` metadata as "Object Array". `retrieve` accepts both an Object and a List, so I didn't record which shape arrived.
  - Fix used here: ingest stores the caller's key names in `metadataKeys`, and citations return only those keys.
- **R5. Scores** (text-embedding-3-small, cosine, short policy texts): relevant passages scored 0.40 to 0.56, and an off-topic query scored below 0.30. VIA suggests a floor of 0.5 to 0.7, which would reject most relevant passages with this model. The default here is 0.3.
- **R6.** GenAI procedures in an assembly:
  - List the flow as `/system.genaiflows/<service>:<flow>` and don't list the generated bridge procedure. The sibling StarterKit project uses the same convention.
  - The flow installs with `ars_isInstalled` and the bridge is regenerated in the consumer (`isGenerated: true`).
  - `tools/sync_project.py` exports the flow correctly with its current `{name: rid}` qual.
- **R7.** A semantic index in an assembly installs hidden and works: entries can be added and searched in the consumer. **Reinstalling keeps the consumer's entries and vectors**: same index `_id`, same entry `_id`s, still searchable afterwards. That's important for updating RAG assets.
- **R8.** `GET .../_configProperties` returns `[]` for a semantic index, a GenAI flow and a procedure that reads `ResourceConfig`. Nothing about an index (models, defaults) can be configured at install, and `_configProperties` doesn't list `ResourceConfig` keys even though the mappings work.
- **R9.** Mapping every configuration property to one private helper procedure works. `system.assemblyconfigs` produced one `system.resourceconfigs` overlay on `/procedures/...DocumentQA.settings` with all seven properties (defaults filled in), and the values took effect in other procedures that call the helper. Deleting the assemblyconfig removed the overlay.
  - `ResourceConfig.getOrDefault` (documented in VIA's assembly-configurable-properties) works, and returns the default when no configuration exists, so no try/catch is needed.
  - The configuration property type `Real` is accepted.
- **R10. VAIL details worth adding to the standards:**
  - Private procedures can't be run through MCP `execute` (`io.vantiq.rulemgr.vail.procedure.not.visible`).
  - A public procedure that's missing from an explicit interface saves without errors, but calling it fails with `io.vantiq.rulemgr.vail.compilation.error` plus `io.vantiq.service.procedure.no.operation` for the service.
  - To unit-test a private helper, copy it into a scratch service.
  - `obj.keySet()` lists an Object's keys (undocumented; `keys()` fails). `for (e in obj)` yields single-entry objects.
  - `typeOf([])` is `"List"`.
  - `"" + now()` gives ISO-8601, while `format("{0}", now())` gives a locale format.
  - `ConversationMemory.getConversation` throws `io.vantiq.aiMemory.conversation.id.unknown` for unknown or expired ids.
- **R11.** A `ListwiseRerank` `top_n` is fixed at authoring time and can't be set at runtime. This asset reranks to at most 10 and truncates to `maxChunks` in VAIL.

## Doc suggestions

- `README.md` asset index row: "Document Q&A (RAG) | com.vantiq.accel.rag.DocumentQA | 0.1.0 | Published and installed in Test2 (dependency on AI Foundation verified with AI Foundation pre-installed). `healthCheck` healthy; ingest (text, URL, document), cited `ask` with conversation memory, `search` and optional rerank verified with the real key. MCP exposure through ServerKit documented, not yet tried."
- Standards §3: add GenAI procedures to the `resources` rules (R6). Standards §4 table: add "Semantic index: nothing" and "GenAI flow: nothing" (R8).
- Standards §6: the settings-helper pattern (R9) and how to test private helpers (R10).
- FINDINGS F8 could mention R2's `import type ArsSemanticIndexEntry`.

## OpenAI usage log (budget $1.50)

All successful calls were in Test2 between 03:50Z and 03:56Z. Calls in Test, and in Test2 before the key was set, failed with 401 and cost nothing. Token counts are estimates from prompt sizes. Vantiq doesn't report usage per call.

| Time (UTC) | Call | Generative calls | Embedded tokens (approx.) |
|---|---|---|---|
| 03:50:35 | `healthCheck` (AI Foundation 5-token prompt) | 1 | 0 |
| 03:50:36 | `ingestText` smoke-test2 | 0 | 15 |
| 03:50:57–03:51:02 | ingest: 2 texts, the README, example.com | 0 | 2,300 |
| 03:51 | `search` ×2 | 0 | 25 |
| 03:51 | `ask` (single question) | 1 | 20 |
| 03:52 | `ask` conversation, 3 turns | 5 (2 rewrites + 3 answers) | 40 |
| 03:52 | `ask` off-topic (no-answer path) | 0 | 10 |
| 03:52:50 | `ask` with `rerankChunks: true` | 2 (rerank + answer) | 10 |
| 03:55 | re-ingest of the travel policy; `ask` about the README (about 1,500 input tokens); `ask` about the hotel limit | 2 | 100 |
| 03:56:23 | final `healthCheck` | 1 | 0 |

Total: 12 gpt-4.1-mini calls (about 4,000 input and 400 output tokens) and about 2,500 embedded tokens. **Estimated cost under $0.01 (about $0.003).**

## Left in place

- **Test2:**
  - The installed assembly with configuration `{maxChunks: 5}`.
  - A demo corpus of three synthetic sources: `acme-travel-policy`, `acme-it-security` and the installed README. Remove them with `removeSource` if they get in the way.
  - Conversation `com.vantiq.accel.rag.test2-conv-1`, which expires on its own after 30 minutes.
- **Test:**
  - The authored resources. The index is empty, and the test `assemblyconfigs` was deleted.
  - The scratch probe service `com.vantiq.accel.rag.scratch.Probe` was deleted.
  - The stray `requestedEntries` install item from R1 is still there.
  - Conversation `com.vantiq.accel.rag.test-conv-1` (empty, expires on its own).
