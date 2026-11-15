# Cited Q&A over a semantic index

Answer questions from your own documents with Vantiq's built-in `answerQuestion`. Answers carry numbered `[n]` citations that point at the returned sources, and follow-up questions keep their conversation. Everything here is native to Vantiq 1.45: no assembly to install.

## Replaces

**Document Q&A** (`com.vantiq.accel.rag.DocumentQA`, v0.1.0). Native Vantiq already provides every part the asset wrapped:

- `io.vantiq.ai.SemanticSearch.answerQuestion` answers from an index and returns the source entries it used.
- It can be given a `conversationId` and rewrites follow-up questions (`rephraseQuestion`).
- Semantic index entries load from inline text, a URL, a Vantiq document or a file upload.
- `SemanticIndexWithCompression` with `ListwiseRerank` reranks passages.
- An LLM's `systemPrompt` is prepended to every call made through that LLM, `answerQuestion` included. That's enough to get numbered citations, which was the asset's main reason for hand-coding the answer step.

The 2026-10-24 out-of-the-box audit found that a native `answerQuestion` on the asset's own index gave the same answer and source as the asset's `ask`. What the asset added was numbered citations and a URL allow-list. This recipe gets both with configuration plus two short VAIL procedures (about 50 lines), and about 20 more lines for optional reranking.

## What you need

- **Vantiq 1.45** with the GenAI Flow service connector that LLMs and semantic indexes use.
- **A Secret holding your OpenAI key**, for example `OpenAIKey`. Create it in the IDE and set its value there; never put a key in code or files. The examples use OpenAI; any provider Vantiq supports works the same way.
- **Two LLMs you own** (created in step 1):
  - an embedding LLM for the index;
  - a generative LLM whose `systemPrompt` asks for citations.

  Installed LLMs, such as AI Foundation's, are read-only, so you can't add a system prompt to them. The optional reranking (step 7) needs a third LLM: a generative one *without* the citation prompt.
- **Profiles:** a developer in the namespace (to create LLMs, the index, a service and procedures). Callers only need to execute the service's procedures.

## Steps

The examples use the package `com.example.kb`; replace it with your own.

### 1. Create the LLMs

Create them in the IDE, or `upsert` them on `system.llms`.

```json
{
  "name": "com.example.kb.Embedder",
  "type": "embedding",
  "modelName": "openai/text-embedding-3-small",
  "vectorSize": 1536,
  "distanceFunction": "Cosine",
  "config": { "apiKeySecret": "OpenAIKey" }
}
```

```json
{
  "name": "com.example.kb.Answerer",
  "type": "generative",
  "modelName": "openai/gpt-4.1-mini",
  "config": { "apiKeySecret": "OpenAIKey", "temperature": 0, "max_tokens": 300 },
  "systemPrompt": {
    "type": "system",
    "content": "Answer only from the context passages you are given. The passages are numbered 1, 2, 3 and so on in the order they appear. Write one sentence per fact and end each sentence with the number of the passage that supports it, in square brackets. Example: Hotels are capped at 180 EUR per night [1]. Meals are reimbursed up to 60 EUR per day [2]. Never group numbers at the end of the answer. If the passages don't contain the answer, say you don't know."
  }
}
```

Only for the optional reranking in step 7, add a plain generative LLM with no `systemPrompt`:

```json
{
  "name": "com.example.kb.Reranker",
  "type": "generative",
  "modelName": "openai/gpt-4.1-mini",
  "config": { "apiKeySecret": "OpenAIKey", "temperature": 0 }
}
```

The system prompt is where you set tone, length, language or persona; it replaces Document Q&A's `answerInstructions`. Keep the citation sentences, because the numbering in step 6 depends on them. `max_tokens` replaces `maxAnswerTokens`. A weaker prompt ("cite the passage after each sentence as [1], [2]") also produced correct numbers in testing, but sometimes bundled them as `[1][2]` at the end of the answer. The prompt above fixed that.

### 2. Create the semantic index

```json
{
  "name": "com.example.kb.Docs",
  "embeddingModel": "com.example.kb.Embedder",
  "defaultQAModel": "com.example.kb.Answerer",
  "defaultMinSimilarity": 0.3,
  "config": { "rephraseQuestion": true, "returnSourceDocuments": true, "returnGeneratedQuestion": true }
}
```

- `defaultQAModel` makes `answerQuestion` use the citing LLM without a `qaLLM` argument.
- `returnGeneratedQuestion: true` returns the rewritten follow-up question as `rephrasedQuestion`.
- `defaultMinSimilarity: 0.3` suits `text-embedding-3-small`. In testing, relevant passages scored 0.40 to 0.56, a loosely related one 0.34, and off-topic questions below 0.3. VIA's suggested 0.5 to 0.7 would drop many relevant passages with this model. Check your own content with `similaritySearch` (step 9).
- `embeddingModel` can't be changed later; changing it means a new index and ingesting everything again.

### 3. Load content

Each entry uses one ingestion method. Loading is asynchronous: entries go `uploadPending` > `loading` > `loaded` (or `empty` / `failed`, with `error`). The VAIL binding is `ResourceAPI.executeOp`, because `addEntries` has no VAIL statement of its own.

```js
var entries = [
    // Inline text (or Markdown with contentType "text/markdown")
    {id: "travel-policy", contentType: "text/plain",
     content: "Economy class is required for flights shorter than 6 hours. Hotels are capped at 180 EUR per night in Europe.",
     metadata: {title: "Travel policy", department: "Finance"}},
    // A URL the Vantiq server fetches, parses and splits (HTML, PDF, text...)
    {id: "handbook", uri: "https://docs.acme.com/handbook.pdf", metadata: {title: "Employee handbook"}},
    // A document already stored in the namespace
    {id: "expenses-policy", resource: "/documents/policies/expenses.md", metadata: {title: "Expenses policy"}}
]
ResourceAPI.executeOp({op: "addEntries", resourceName: "system.semanticindexes",
    resourceId: "com.example.kb.Docs", object: entries})
```

- Give every entry a stable `id` and a `metadata.title`. The title is what step 4 shows as the source. Re-adding an `id` replaces the entry, including its metadata, and embeds it again.
- `uri` entries can carry `httpHeaders` for protected sites. See step 8 before letting untrusted callers add URLs.
- **Other ways to load:**
  - In the IDE, open the index and use **+ New** under Semantic Index Entries: Upload, Remote, Resource or Embedded.
  - From the CLI: `vantiq load semanticindexentries com.example.kb.Docs <file, directory or URL>`.
  - Over REST: `POST /api/v1/resources/semanticindexes/com.example.kb.Docs` with `{"op": "addEntries", "data": [...]}`.
  - With the `addEntries` tool of Vantiq's MCP server.
  - Inside a GenAI flow: loaders and splitters feeding `SemanticIndexStore`.
- **Check progress:**

  ```js
  import type ArsSemanticIndexEntry   // needed when your code has a package statement
  var rows = SELECT id, status, error FROM ArsSemanticIndexEntry WHERE indexName == "com.example.kb.Docs"
  ```

### 4. Ask with `answerQuestion`

Put this in a service (here `com.example.kb.CitedQA`, with an interface entry for `ask`), so callers, clients and MCP get one procedure.

```js
// Answers a question from the knowledge base. The answer cites passages as [1], [2] ...;
// sources[n-1] is the passage cited as [n]. Pass any conversationId to keep a conversation.
package com.example.kb

STATELESS PROCEDURE CitedQA.ask(question String REQUIRED, conversationId String): Object

// answerQuestion needs an existing conversation, so start one under the caller's id if needed.
if (conversationId != null) {
    try {
        io.vantiq.ai.ConversationMemory.getConversation(conversationId)
    } catch (unknownConversation) {
        io.vantiq.ai.ConversationMemory.startConversation(conversationId: conversationId)
    }
}

var reply = io.vantiq.ai.SemanticSearch.answerQuestion(indexName: "com.example.kb.Docs",
    question: question, conversationId: conversationId, minSimilarity: 0.3)

// metadata has one element per passage, in the order the passages were given to the LLM.
var sources = []
for (m in reply.metadata) {
    sources.push({n: sources.size() + 1, id: m.id, title: m.title, url: m.uri})
}
var result = {answer: reply.answer, sources: sources, rephrasedQuestion: reply.rephrasedQuestion}
return result
```

- `answerQuestion` also takes `qaLLM` (instead of the index's `defaultQAModel`), `contextPrompt` (guidance for rewriting follow-ups) and `runtimeConfig` (LLM settings for this call, such as `max_tokens`).
- When no passage reaches `minSimilarity`, `answerQuestion` returns the literal answer `"I don't know."` with an empty `metadata` and makes no generative call.

### 5. Keep a conversation going

- Pass the same `conversationId` to every question in a chat. `answerQuestion` records each question and answer in `io.vantiq.ai.ConversationMemory`. With `rephraseQuestion` on, it rewrites a follow-up such as "and is MFA needed for them on VPN?" into a standalone question before searching.
- Callers can use their own ids (a chat session id, for example); the `try`/`catch` in step 4 starts the conversation the first time. Without it, an unknown id fails with `io.vantiq.aiMemory.conversation.id.unknown`.
- Alternatively, start one explicitly and hand out the generated id: `var id = io.vantiq.ai.ConversationMemory.startConversation()`.
- Conversations expire after 30 minutes of inactivity. End one early with `io.vantiq.ai.ConversationMemory.endConversation(conversationId)`.

### 6. Numbered citations

This comes from steps 1 and 4 together:

- The `systemPrompt` on `com.example.kb.Answerer` makes the model end each fact with the number of its passage, counting passages in the order it received them.
- `answerQuestion` returns `metadata` in that same order, so `ask` numbers `sources` by position: `[2]` in the answer is `sources[1]`.
- Don't deduplicate `sources` before display, or the numbers stop matching. A source split into several passages appears once per passage it contributed (its `id` repeats).
- `metadata` also carries the parser's own keys (`element_id`, `languages`, `_collection_name` and similar) next to yours. Copy only the keys you need, as `ask` does.

### 7. Optional: rerank passages with an LLM

`answerQuestion` and the `RAG` component don't rerank. To rerank, retrieve through a GenAI procedure with `SemanticIndexWithCompression` and `ListwiseRerank`, then answer in VAIL. Doing it this way retrieves and reranks once per question. Create the GenAI procedure on the same service (GenAI Builder, or `upsert` on `system.genaiflows`):

```json
{
  "name": "rerankedPassages",
  "serviceName": "com.example.kb.CitedQA",
  "isPrivate": true,
  "returnType": null,
  "assembly": {
    "question": {"component": "io.vantiq.ai.components.InitialInput", "configuration": {}, "children": ["context"]},
    "context": {
      "component": "io.vantiq.ai.components.SemanticIndexWithCompression",
      "configuration": {
        "semanticIndex": {"type": "semanticindexes", "value": "com.example.kb.Docs"},
        "documentCompressorCount": 1, "contentOnly": false, "minSimilarity": 0.3
      },
      "children": [],
      "subassemblies": [{
        "Init": {"component": "io.vantiq.ai.components.InitialInput", "configuration": {}, "children": ["rerank"]},
        "rerank": {"component": "io.vantiq.ai.components.compressors.ListwiseRerank",
                   "configuration": {"llm": "com.example.kb.Reranker", "top_n": 3}, "children": []}
      }]
    }
  }
}
```

```js
// Answers from LLM-reranked passages, numbering them so the answer's [n] citations match sources.
package com.example.kb

STATELESS PROCEDURE CitedQA.askReranked(question String REQUIRED): Object

var docs = CitedQA.rerankedPassages(input: question)
var sources = []
var blocks = []
for (d in docs) {
    var n = sources.size() + 1
    sources.push({n: n, id: d.metadata.id, title: d.metadata.title})
    blocks.push("[" + n + "] " + d.page_content)
}
var answer = "I don't know."
if (sources.size() > 0) {
    answer = io.vantiq.ai.LLM.submitPrompt(llmName: "com.example.kb.Answerer",
        prompt: "Context passages:\n\n" + blocks.join("\n\n") + "\n\nQuestion: " + question)
}
var result = {answer: answer, sources: sources}
return result
```

- **Use a reranker LLM without the citation prompt.** `systemPrompt` is prepended to *every* call through an LLM, the reranker's call included.
- `top_n` (passages kept after reranking) is fixed in the flow. The runtime `config` can pass `limit` (candidates retrieved) and `minSimilarity`, for example `CitedQA.rerankedPassages(input: question, config: {limit: 12})`.
- Reranking costs one extra LLM call per question, and reranked passages have no similarity score.
- **Don't fan out from the retrieval task inside one flow.** For example, don't send `context` to both a "format passages" branch and a "list sources" branch. The compiled flow runs the retrieval and rerank once per branch: double the cost, and the two branches can disagree on the order.
- **Keep literal-String prompt templates on one line.** A `PromptFromTemplate` String template that contains line breaks saves without errors, but every run fails with `SyntaxError: unterminated string literal`. Use a one-line template or a Document template.

### 8. A URL allow-list for untrusted callers

A native `uri` entry fetches whatever URL it's given, from inside your Vantiq server. When MCP clients or other callers you don't fully trust can add content, give them a procedure like this instead of `addEntries`:

```js
// Adds a URL to the index only if it starts with an allowed prefix.
package com.example.kb

STATELESS PROCEDURE CitedQA.addUrl(url String REQUIRED, id String, metadata Object): Object

var allowed = ["https://docs.acme.com/", "https://intranet.acme.com/policies/"]
var ok = false
for (prefix in allowed) {
    if (url.toLowerCase().startsWith(prefix)) {
        ok = true
    }
}
if (!ok) {
    exception("com.example.kb.url.notAllowed", "{0} is not on the URL allow-list.", [url])
}
var entry = {uri: url}
if (id != null) {
    entry.id = id
}
if (metadata != null) {
    entry.metadata = metadata
}
var saved = ResourceAPI.executeOp({op: "addEntries", resourceName: "system.semanticindexes",
    resourceId: "com.example.kb.Docs", object: [entry]})
return saved[0]
```

End each prefix with `/` so `https://docs.acme.com.evil.example/` can't pass.

### 9. Search, list and remove

| Task | Native call |
|---|---|
| Passages with scores, no LLM answer | `io.vantiq.ai.SemanticSearch.similaritySearch(indexName: "com.example.kb.Docs", query: q, minSimilarity: 0.3, limit: 5)` returns `[{content, metadata, score}]`. It also takes `metadataFilter`, for example `{department: "Finance"}`. |
| List sources and their status | `SELECT id, status, error, metadata, uri, resource FROM ArsSemanticIndexEntry WHERE indexName == "com.example.kb.Docs"` (with `import type ArsSemanticIndexEntry`) |
| Remove a source | `ResourceAPI.executeOp({op: "removeEntries", resourceName: "system.semanticindexes", resourceId: "com.example.kb.Docs", object: [id]})`. Unknown ids are ignored. |
| Read a source's passages | `io.vantiq.ai.SemanticSearch.retrieveChunks(indexName: "com.example.kb.Docs", entryId: id)` |

To call the service from Claude, Copilot or Cursor, expose `com.example.kb.CitedQA` as a Vantiq-hosted MCP server. Expose `ask` and `askReranked` to everyone, and `addUrl` only to trusted clients.

## Verify

1. **LLMs:** `io.vantiq.ai.LLM.submitPrompt(llmName: "com.example.kb.Answerer", prompt: "Reply OK")` returns text. An "Incorrect API key" error means the Secret is empty or wrong. If the Secret was set *after* the LLM was created, delete and recreate the LLM, or reinstall it if it came from an assembly. Existing LLMs keep the old Secret value (bug B6); a newly created LLM picks up the current value.
2. **Content:** the `ArsSemanticIndexEntry` select in step 3 shows every entry as `loaded`.
3. **Answer with citations:** `CitedQA.ask(question: "<a question two of your sources answer>")` returns an answer with `[1]` and `[2]` after the facts, and `sources[0]`, `sources[1]` are the matching entries.
4. **No answer:** an off-topic question returns `"I don't know."` with `sources: []`.
5. **Conversation:** ask a question, then a follow-up that only makes sense in context, with the same `conversationId`. `rephrasedQuestion` shows the standalone question it searched for.
6. **Allow-list:** `CitedQA.addUrl(url: "http://169.254.169.254/")` fails with `com.example.kb.url.notAllowed`.

### What was run (2026-10-25, AssetReusability_Test2, real OpenAI key)

Each step ran with scratch resources in the package `com.vantiq.accel.recipe.citedqa`, which were deleted afterwards. The code in this recipe is that code with the package renamed.

| Step | Result |
|---|---|
| 1–2 | Created the embedding LLM, the citing LLM and the index as above. A new LLM picked up the existing `OpenAIKey` Secret at once. |
| 3 | One `addEntries` call loaded a text entry, a Markdown entry, `https://example.com/` and a Vantiq Markdown document. All four were `loaded` within a few seconds. |
| 4, 6 | "What is the hotel cap in Europe, and how long must passwords be?" returned "The hotel cap in Europe is 180 EUR per night [1]. Passwords must be at least 14 characters long [2]", with sources 1 = travel policy and 2 = IT security, which is correct. With the first, weaker prompt, a two-source question got "...[1][2]" at the end. With the prompt in step 1 it got "The daily meal allowance is up to 60 EUR per day [2]. You have to fly economy ... [1]", and both numbers matched `sources`. Asked how many passages it saw, the model listed two, in `metadata` order. |
| 5 | `startConversation`, then "What are the password rules?" and "And is MFA needed for them on VPN?". The follow-up was rewritten (`rephrasedQuestion`: "...is multi-factor authentication (MFA) mandatory when using these passwords to access the VPN?...") and answered with `[1]` = IT security. A caller-chosen id (`chat-42-recipe-test`) worked through the start-if-missing step. An unknown id without that step failed with `io.vantiq.aiMemory.conversation.id.unknown`. |
| 4 (no answer) | "What is the recipe for chocolate cake?" returned `"I don't know."` with `metadata: []`. |
| 7 | The reranker was AI Foundation's `com.vantiq.accel.ai.Generative`, the same model with no system prompt, in place of `com.example.kb.Reranker`. `askReranked` returned "Meals are reimbursed up to 60 EUR per day [1]. Economy class is required for flights shorter than 6 hours [2]", with sources 1 = expenses and 2 = travel; the reranker had reversed the retrieval order. A flow version that fanned out from `context` also worked, but its compiled script ran the retrieval and rerank twice. A version with a multi-line String prompt template failed at run time with `SyntaxError: unterminated string literal`. |
| 8 | `http://169.254.169.254/latest/meta-data/` was rejected. `https://example.com/` was accepted and replaced the existing entry with the same id. |
| 9 | `similaritySearch` returned travel (0.51) and expenses (0.34) for "hotel limit in Europe". `removeEntries` removed an entry. |
| Edits | Each `systemPrompt` change showed in the very next answer (temperature 0), with nothing else re-saved. Unlike a Secret change (B6), it isn't cached. |

Spend: about 16 gpt-4.1-mini calls and a few hundred embedded tokens, roughly US$0.005.

## Migrating from Document Q&A

| Document Q&A | Native replacement | What a caller changes |
|---|---|---|
| `ask(question, conversationId?)` | `CitedQA.ask` (step 4), over `answerQuestion` | Response: `answer` is unchanged. `sources[]` items are `{n, id, title, url}` instead of `{n, sourceId, title, kind, location, score, snippet, metadata}`; `sourceId` is now `id`, and there's no `score` or `snippet`. `grounded` becomes `sources.size() > 0`, and `searchQuery` becomes `rephrasedQuestion`. The same caller-chosen `conversationId` keeps working. A source split into several passages can appear more than once. |
| `search(query, limit?)` | `similaritySearch` (step 9) | Results are `{content, metadata, score}`; read the title from `metadata.title` and the id from `metadata.id`. |
| `ingestText(text, title?, sourceId?, metadata?, contentType?)` | `addEntries` with `{id, content, contentType, metadata: {title, ...}}` (step 3) | Pass `id` yourself; nothing is generated. |
| `ingestUrl(url, title?, sourceId?, metadata?, contentType?)` | `CitedQA.addUrl` (step 8) or `addEntries` with `{id, uri, metadata}` | Put your allowed prefixes in `addUrl`; they replace the `allowedUrlPrefixes` setting. |
| `ingestDocument(documentName, title?, sourceId?, metadata?)` | `addEntries` with `{id, resource: "/documents/<name>", metadata}` | The document name needs the `/documents/` prefix. |
| `listSources(status?, limit?)` | `SELECT ... FROM ArsSemanticIndexEntry` (step 9) | The fields are the entry's own: `id`, `status`, `error`, `metadata`, `uri`, `resource`. |
| `removeSource(sourceId)` | `removeEntries` (step 9) | Returns nothing; check with the select if you need confirmation. |
| `healthCheck()` | Verify steps 1 and 2 | Wrap them in your own procedure if monitoring needs one call. |

| Document Q&A setting | Native equivalent |
|---|---|
| `answerInstructions` | The answering LLM's `systemPrompt` (step 1) |
| `noAnswerText` | None: `answerQuestion` always returns `"I don't know."`. Replace it in `ask` if you need other text. |
| `maxChunks` | None for `answerQuestion`. `limit` on `similaritySearch` and in the rerank flow's runtime `config`. |
| `minSimilarity` | `minSimilarity` on each call, or `defaultMinSimilarity` on the index |
| `maxAnswerTokens` | `max_tokens` in the LLM's `config`, or `runtimeConfig` on the call |
| `rerankChunks` | Step 7 |
| `allowedUrlPrefixes` | Step 8 |

**Moving the content.**
- Uninstalling Document Q&A deletes its index, `com.vantiq.accel.rag.KnowledgeBase`, so copy the entries into your own index first.
- Entries keep their inputs, so each can be added again unchanged. Inline text keeps `content` and `contentType`, URLs keep `uri`, and documents keep `resource`. This was checked on the installed index.
- The asset's metadata already includes `title`.

```js
import type ArsSemanticIndexEntry
var old = SELECT id, content, contentType, uri, resource, metadata FROM ArsSemanticIndexEntry
    WHERE indexName == "com.vantiq.accel.rag.KnowledgeBase"
var copies = []
for (e in old) {
    var c = {id: e.id, metadata: e.metadata}
    if (e.content != null) {
        c.content = e.content
        c.contentType = e.contentType
    } else if (e.uri != null) {
        c.uri = e.uri
    } else {
        c.resource = e.resource
    }
    copies.push(c)
}
ResourceAPI.executeOp({op: "addEntries", resourceName: "system.semanticindexes",
    resourceId: "com.example.kb.Docs", object: copies})
```

This copy loop wasn't run live; the fields it reads were checked. Documents referenced by `resource` must still exist; the asset's own README goes away with the asset. Until you switch, `answerQuestion` also works directly on the installed index: pass `indexName: "com.vantiq.accel.rag.KnowledgeBase"` and `qaLLM: "com.example.kb.Answerer"`.

## Limits on 1.45

- **No passage count for `answerQuestion`.** Its signature has no `limit`. Use `similaritySearch` or the rerank flow when you need to control it.
- **No scores in `answerQuestion` results.** Only `similaritySearch` returns scores.
- **Citation numbering is done by the model.** It counts passages in the order it receives them, and that order matches `metadata`. It worked in every test with the prompt in step 1, but it isn't enforced by the platform. Re-check a few answers on your own content, especially when passages are long or contain blank lines.
- **`metadata` is per passage**, mixes in parser keys, and repeats a source that contributed several passages.
- **A `systemPrompt` applies to every call through its LLM**, including a reranker or any other flow that reuses it. Keep the citing LLM for answering only.
- **The no-answer text is fixed** at `"I don't know."`.
- **The rewritten follow-up question can be long and wordy.** `contextPrompt` can steer it (not tested here).
- **`answerQuestion` fails on an unknown `conversationId`**, and conversations expire after 30 minutes of inactivity.
- **GenAI flows:**
  - fanning out from a task re-runs everything above it once per branch;
  - multi-line literal-String prompt templates fail at run time;
  - `ListwiseRerank`'s `top_n` is fixed at authoring time.
- **URL entries have no native allow-list.** The `uri` is fetched from inside your network, so keep raw `addEntries` away from untrusted callers.
- **`addEntries` and `removeEntries` have no VAIL statement**; use `ResourceAPI.executeOp` as shown.
- **Installed LLMs are read-only**, so the citation prompt needs an LLM you own.
- **Changing a Secret's value doesn't reach existing LLMs** until they're recreated or reinstalled (bug B6).

## Sources

- **Vantiq docs** (read through the Vantiq MCP server, `vantiq://via/...`):
  - `procedures/context/vail-built-in-services-and-procedures/built-in-services/semanticsearch.md`: `answerQuestion`, `similaritySearch`, `retrieveChunks`.
  - `.../built-in-services/conversationmemory.md` and `.../llm.md`.
  - `llms/context/format.md`, System prompt: "prepended to every invocation ... VAIL `submitPrompt` and `answerQuestion`".
  - `semanticindexes/context/common.txt` (index properties and config) and `semanticindexes/context/entries.txt` (ingestion methods, status lifecycle, CLI and REST).
  - `genaiflows/context/components/resources/semantic-index.md`, `.../document-compressors.md`, `.../ai-patterns/rag.md`, `.../primitives/transform.md`.
- **Release notes:**
  - 1.41: LLM default system prompts, contextual-compression retrieval.
  - 1.42: `retrieveChunks`, ConversationMemory events.
  - 1.43: semantic indexes in catalogs.
  - 1.45: Prompt Templates pane.
- **Audit:** `research_notes/OOTB audit/genai_foundation.md`, section 3 (Document Q&A) and live check L6.
- **Asset findings:** `com.vantiq.accel.rag.DocumentQA/NOTES.md`, R2 (`executeOp` binding), R3 (re-adding replaces), R4 (parser metadata) and R5 (similarity scores).
- **Live checks:** the "What was run" table above.
