# Document Q&A (com.vantiq.accel.rag.DocumentQA) v0.1.0

> **Retired on 2026-10-25.** This asset is no longer in the catalog. Use the recipe "Cited Q&A over a semantic index" (`recipes/cited-document-qa.md` in the program repository) instead.

Retrieval-augmented question answering over your own content. Add plain text, web pages and Vantiq documents to a knowledge base, then ask questions in natural language. Answers cite the sources they're based on, and follow-up questions keep their conversation context.

## What you get

| Resource | Kind | Purpose |
|---|---|---|
| `com.vantiq.accel.rag.DocumentQA` | Service | The interface: ingest, ask, search, list and remove sources, health check |
| `com.vantiq.accel.rag.KnowledgeBase` | Semantic index (hidden) | Stores the passages. Embeds with `com.vantiq.accel.ai.Embedding`; answers use `com.vantiq.accel.ai.Generative` |
| `com.vantiq.accel.rag.DocumentQA.retrieveReranked` | GenAI procedure (private) | Optional LLM reranking of retrieved passages, used when `rerankChunks` is true |
| `com/vantiq/accel/rag/DocumentQA/README.md` | Document | This guide |

## Before you install

- Vantiq 1.45 or later, with the GenAI Flow service connector that AI assets use.
- **Install AI Foundation first** (`com.vantiq.accel.ai.Foundation`, from the same catalog). It supplies both LLMs and needs its `openAIKeySecret` set to a Secret that holds your OpenAI key. Check it with `com.vantiq.accel.ai.Models.healthCheck()`. Document Q&A declares AI Foundation as a dependent assembly; when AI Foundation is already installed, installing Document Q&A leaves it and its key configuration unchanged.
- Nothing else to create: the semantic index is part of this assembly.

## Configuration

Every property is optional. The defaults suit a small knowledge base of policies, manuals or FAQs.

| Property | Type | Default | Description |
|---|---|---|---|
| `answerInstructions` | String | Answer only from the passages, cite them as [n], say so when the passages don't cover the question, answer in the question's language | The system prompt for answers. Use it to set tone, length, language or a persona, for example "Answer in two sentences for field technicians." Keep the instruction to cite passages as [n] if you want numbered citations. |
| `noAnswerText` | String | I couldn't find anything about that in the knowledge base. | Returned, without an LLM call, when no passage passes `minSimilarity`. |
| `maxChunks` | Integer | 4 | Passages retrieved per question (1 to 20). More passages give fuller answers and cost more tokens. |
| `minSimilarity` | Real | 0.3 | Similarity floor from 0 to 1. Passages scoring lower are ignored. In testing with short policy texts, relevant passages scored 0.40 to 0.56 and an off-topic question scored below 0.3. Raise it if answers draw on unrelated passages, lower it if relevant questions get the no-answer text. Use `search` to see the scores your content produces. |
| `maxAnswerTokens` | Integer | 500 | Upper limit on the length of each answer (50 to 4000). |
| `rerankChunks` | Boolean | false | When true, retrieves three times `maxChunks` candidates and lets the generative LLM reorder them before answering (at most 10 passages). Better ranking for large or repetitive content, at the cost of one more LLM call per question. Reranked sources have `score: null`. |
| `allowedUrlPrefixes` | String, multi | none (any http or https URL) | When set, `ingestUrl` only accepts URLs that start with one of these prefixes, for example `https://docs.acme.com/`. Set it whenever untrusted callers, such as MCP clients, can reach `ingestUrl`. |

## Quick start

```
// 1. Add content. Each call returns a sourceId; loading runs in the background.
com.vantiq.accel.rag.DocumentQA.ingestText(text: "Economy class is required for flights under 6 hours.", title: "Travel policy")
com.vantiq.accel.rag.DocumentQA.ingestUrl(url: "https://docs.acme.com/handbook.pdf", metadata: {department: "HR"})
com.vantiq.accel.rag.DocumentQA.ingestDocument(documentName: "policies/expenses.docx")

// 2. Wait until every source is loaded.
com.vantiq.accel.rag.DocumentQA.listSources()

// 3. Ask. Reuse the conversationId for follow-up questions.
com.vantiq.accel.rag.DocumentQA.ask(question: "Can I fly business class to New York?", conversationId: "chat-42")
```

`ask` returns:

```
{
  answer: "No. Economy class is required for flights under 6 hours [1] ...",
  sources: [{n: 1, sourceId, title, kind, location, score, snippet, metadata}],
  grounded: true,          // false when nothing relevant was found
  question, searchQuery,   // searchQuery is the standalone form of a follow-up
  conversationId, model, reranked
}
```

## Procedures

| Procedure | What it does |
|---|---|
| `ingestText(text, title?, sourceId?, metadata?, contentType?)` | Adds plain text or Markdown (`contentType: "text/markdown"`). |
| `ingestUrl(url, title?, sourceId?, metadata?, contentType?)` | Adds a web page or file that the Vantiq server fetches. The sourceId defaults to the URL. |
| `ingestDocument(documentName, title?, sourceId?, metadata?)` | Adds a document stored in this namespace. The sourceId defaults to the document name. |
| `ask(question, conversationId?)` | Answers from the knowledge base with numbered citations. |
| `search(query, limit?)` | Returns the most relevant passages with scores, without an LLM answer. |
| `listSources(status?, limit?)` | Lists sources, newest first, with status `uploadPending`, `loading`, `loaded`, `empty` or `failed` and any error. |
| `removeSource(sourceId)` | Removes a source and its passages. |
| `healthCheck()` | Reports the index, source counts by status, AI Foundation health, the effective settings and any issues. |

Ingesting again with the same `sourceId` replaces the source, including its metadata, so re-running an ingest after a page or document changes keeps the knowledge base current. Metadata you pass is stored with the source and returned in citations. The keys `sourceId`, `title`, `sourceKind`, `location`, `ingestedAt` and `metadataKeys` are set by the service.

## Use it from Claude, Copilot or Cursor

Install the MCP Server Kit (`com.vantiq.accel.mcp.ServerKit`) and expose this service as an MCP server:

```
com.vantiq.accel.mcp.ServerKit.exposeService(
    serviceName: "com.vantiq.accel.rag.DocumentQA",
    procedures: ["ask", "search", "listSources", "healthCheck"])
```

The result has the endpoint (`https://<server>/mcp/com.vantiq.accel.rag.DocumentQAMcp`) and the tool names. Follow the kit's `CLIENT_SETUP.md` to connect Claude Code, VS Code Copilot or Cursor. The `procedures` list above gives clients read-only tools; add `ingestText`, `ingestUrl` and `removeSource` only for clients you trust to change the knowledge base, and set `allowedUrlPrefixes` before exposing `ingestUrl`. Run `ServerKit.removeServer("com.vantiq.accel.rag.DocumentQAMcp")` before uninstalling.

## Verify

1. Run `com.vantiq.accel.rag.DocumentQA.healthCheck()`. `healthy: true` means the index exists and AI Foundation reaches OpenAI with your key. `issues` explains anything that needs attention, such as an empty knowledge base or sources that failed to load.
2. Ingest a short text, wait until `listSources()` shows it as `loaded`, then `ask` a question about it. The answer should cite `[1]`, and `sources[0].sourceId` should be the id you got back.

If sources stay `failed` with an authentication error, the OpenAI key in AI Foundation's Secret is missing or wrong.

## Costs

Each ingested source is embedded once (text-embedding-3-small). Each `ask` embeds the question and makes one gpt-4.1-mini call whose prompt holds the answer instructions, up to `maxChunks` passages and the last three turns of the conversation. A follow-up in a conversation adds one short call (at most 100 output tokens) to rewrite it as a standalone question, and `rerankChunks` adds one more. A question with no relevant passages makes no generative call. `search` only embeds the query. `healthCheck` sends AI Foundation's five-token test prompt.

## Limits (1.45.0-SNAPSHOT)

- One knowledge base per namespace: every caller of the service shares `com.vantiq.accel.rag.KnowledgeBase`. Keep unrelated domains in separate namespaces.
- Loading is asynchronous, and a source can't be cited until it is `loaded`. Short texts and pages loaded within a few seconds in testing; large files take longer.
- `ingestUrl` fetches without credentials, so pages behind a login can't be ingested. Download them into a Vantiq document and use `ingestDocument` instead.
- Conversation memory expires after 30 minutes of inactivity, after which the same `conversationId` starts a new conversation. Only the last three questions and answers are used.
- The embedding and generative models come from AI Foundation. Changing the embedding model means recreating the knowledge base and ingesting everything again.
- The knowledge base index is part of the assembly, so uninstalling the assembly removes it with the rest of its resources. Keep your original texts, URLs and documents so you can ingest them again.
