# Extraction Review Queue (`com.vantiq.accel.intake.DocumentIntake`) 0.2.3

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/intake/DocumentIntake/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.2.3 files on 2026-11-15.

## What it does

It extracts fields from a PDF, an image or text into a schema the caller passes, then validates, normalizes and scores the values in VAIL. A submitted result that passes every check publishes `Extracted`; the rest wait in a review queue until someone approves or rejects them. Vantiq 1.45 does the extraction (document references in prompts, structured output from the GenAI flow LLM component); this asset adds the validation, prompt-injection screening, the review lifecycle and the events. It calls AI Foundation's LLM `com.vantiq.accel.ai.Generative`.

It doesn't:
- write into your Type. The model answers in a fixed entry shape that the asset converts (I17, B15); read `data` from the result.
- read Word, Excel or ZIP files (`contentType.unsupported`). Convert them to PDF first.
- store or route `extract` and `extractText` results. Only `submit` writes a record and publishes events, and there's no `submitText`, so text bodies can't enter the queue.
- expire or purge records (S2). Delete old `com.vantiq.accel.intake.IntakeRecord` rows under your own retention policy.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.intake.DocumentIntake` (all error codes start with `com.vantiq.accel.intake.`):
- `extract(documentRef: String, schema: Any, instructions?: String, trustedSource?: Boolean): Object`: extracts and stores nothing. `documentRef` is `system.documents/<name>` (also `/documents/<name>` or the bare name), `system.tempblobs/<id>`, or an image URL ending in .png, .jpg, .jpeg, .gif or .webp. `schema` is a Type name, a JSON schema or a field map. Returns `{data, missingFields, validationErrors, confidence, needsReview, reviewReasons, injectionSuspected, injectionSignals, trustedSource, fieldConfidence, fieldNotes, emptyFields, notes, schemaName, documentRef, contentType, model, latencyMs}`, plus `unknownFields` when the model names fields outside the schema. An empty or unreadable reply comes back as `needsReview`. Throws `reference.missing`, `reference.unsupported`, `document.notFound`, `document.tooLarge`, `contentType.unsupported`, `schema.missing`, `schema.invalid`, `schema.typeNotFound`, `schema.tooDeep`, `quota.exceeded` or `llm.failed`, all before the model call except the last two.
- `extractText(text: String, schema: Any, instructions?: String): Object`: the same for text you hold, such as an email body, with `documentRef` null. Throws `text.empty`, or `document.tooLarge` above `maxDocumentBytes` characters.
- `submit(documentRef: String, schema: Any, instructions?: String, metadata?: Object, trustedSource?: Boolean): Object`: extracts like `extract`, inserts an `IntakeRecord` with status `extracted` (publishes `Extracted`) or `needsReview` (publishes `ReviewRequired`), and returns the record without `schema` and `extractedData`, plus `eventPublished`. Throws what `extract` throws; nothing is stored on an error.
- `listPending(limit?: Integer, schemaName?: String): Object[]`: `needsReview` records, oldest first, without `schema` and `extractedData`. `limit` defaults to 50 and is clamped to 1 to 500.
- `getRecord(recordId: String): Object`: the full record, with `schema`, `extractedData` (the model's original values) and `corrections`. Throws `record.notFound`.
- `approve(recordId: String, corrections?: Object, reviewer?: String): Object`: sets status `approved` and publishes `Extracted` with `reviewed: true`. `corrections` replace whole top-level fields and are validated again; required fields may stay empty. Throws `record.notFound`, `record.notPending` (only `needsReview` records), `corrections.invalid` (unknown key or a still-invalid value) or `record.conflict` (a concurrent review).
- `reject(recordId: String, reason: String, reviewer?: String): Object`: sets status `rejected`, keeps the data and publishes nothing. Throws `reason.missing`, `record.notFound`, `record.notPending` or `record.conflict`.
- `healthCheck(): Object`: returns `{checkedAt, healthy, version, recordType, extractor, records, aiFoundation, settings, limits, issues}`. `healthy` needs the record type, the extraction flow and a healthy `com.vantiq.accel.ai.Models.healthCheck` (one five-token call). Run it after install and after any configuration change.

Events (subscribe with an internal handler on `/services/com.vantiq.accel.intake.DocumentIntake/Extracted` or `/services/com.vantiq.accel.intake.DocumentIntake/ReviewRequired`):
- `Extracted`: from `submit` for a record that passed every check (`reviewed: false`) and from `approve` (`reviewed: true`). Payload `{recordId, schemaName, status, reviewed, data, confidence, missingFields, trustedSource, documentRef, metadata, occurredAt}`.
- `ReviewRequired`: from `submit` for a `needsReview` record. Payload `{recordId, schemaName, confidence, missingFields, validationErrors, reviewReasons, injectionSuspected, trustedSource, documentRef, metadata, occurredAt}`.
- Neither is reliable: a subscriber that's down misses them. Reconcile by selecting `com.vantiq.accel.intake.IntakeRecord` by `status` and `updatedAt`. Put your correlation ids in `metadata`.

Types:
- `com.vantiq.accel.intake.IntakeRecord`: one row per `submit`, keyed by `recordId`, changed only by `approve` and `reject`. It holds the data, `extractedData`, `corrections`, `metadata`, the schema, the caller's `instructions`, `injectionSuspected`, `injectionSignals`, `trustedSource` and `trustedBy`. `ars_readOnly` for the `user` profile. Never expires; one shared queue per namespace.
- `com.vantiq.accel.intake.Invoice` and `com.vantiq.accel.intake.InvoiceLine`: example schema types that store nothing. Copy them as a template for your own.

Other visible resources: the README and the synthetic invoice `com/vantiq/accel/intake/DocumentIntake/sample-invoice.md` (expect `INV-1042` and three `lineItems`).

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `reviewThreshold` | Real | 0.8 | Confidence below which a submitted record goes to review, clamped to 0 to 1. Invalid, incomplete and flagged results go to review whatever it is |
| `defaultInstructions` | String | "Copy names, numbers and identifiers exactly as printed in the document." | Guidance used when a call passes no `instructions`. Added to the system message unfenced (S6) |
| `maxDocumentBytes` | Integer | 3500000 | Largest document in bytes, and largest `extractText` text in characters, clamped to 1000 to 100000000. Raise it only after the `documentExpansion` quota is raised |
| `maxOutputTokens` | Integer | 2000 | No effect on 1.45 (B16). Kept for configuration compatibility |
| `reviewUntrustedFiles` | Boolean | true | Sends every PDF or image result to review unless the call passes `trustedSource: true`. Only an explicit false turns it off. Text isn't affected |

Secrets the person creates before installing: None. The OpenAI key is AI Foundation's, named by its `openAIKeySecret`.
Dependencies: `com.vantiq.accel.ai.Foundation`, declared in `dependentAssemblies`; install and configure it first. This asset uses its `com.vantiq.accel.ai.Generative` LLM and calls `com.vantiq.accel.ai.Models.healthCheck` by name.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- Pass your own schema. On a Type, write property `description`s that say what a field is and isn't, for example "Shipping and other fees are not tax"; they steer the model (I8). Put guidance for one document type in `instructions`.
- Subscribe to `Extracted` for data you may act on, and to `ReviewRequired` to alert reviewers, for example with `com.vantiq.accel.notify.Hub.notify`. Filter by `schemaName`.
- In a review UI, show `reviewReasons` and `injectionSignals`, and show `data` and `notes` as plain text, never HTML: a note can quote injected text.
- To expose it over MCP with `com.vantiq.accel.mcp.ServerKit` (`exposeService`), start with `extract`, `extractText`, `listPending`, `getRecord` and `healthCheck`. The kit advertises the untyped `schema` as an object (I6), so clients pass a JSON schema or a field map, not a Type name.
- If you copy the extraction into your own code, keep `required` out of the prompt and check it in VAIL (I8), keep the data-only rules, the per-call fence and the text scan, and publish nothing as trusted before the review rules have run.

## Known pitfalls

- With the default `reviewUntrustedFiles`, every PDF and image `submit` ends in `needsReview` and `ReviewRequired`, never `Extracted` (S8). `trustedSource: true` skips only that rule and moves the risk of an injected file to the caller; the record keeps `trustedBy`.
- A document that holds instructions to an AI, found by the text scan or reported by the model, gets `injectionSuspected: true`, confidence at most 0.5 and always goes to review (S1). Legitimate documents that address an AI also go to review. The scan is English-only, and PDFs and images rely on the model's report alone.
- `extract` and `extractText` report `needsReview` and `injectionSuspected` but enforce nothing. Code that uses their `data` must check both itself.
- `instructions` and `defaultInstructions` reach the system message unfenced (S6). Never put untrusted text there, such as an email subject.
- While the org's `documentExpansion` quota is unset, one prompt carries about 3.75 MB of file, concurrent extractions share that budget, and Temp Blobs can't be created, so email attachments arrive with `contentRef: null`. Only a system administrator can set `limits.documentExpansion`. Until then, save files as documents and pass `system.documents/<name>`.
- Confidence is the model's own estimate, a routing signal (I9). The required-field and validation checks are the dependable gates.
- Structured output fixes only the entry shape. Types, `enum`, `pattern` and `required` are checked in VAIL afterwards; invalid JSON for an object or list field becomes a validation error, and entries for unknown fields go to `unknownFields`.
- A flow's `outputTypeSchema` is fixed when it's saved, and runtime `config` doesn't change it (I17). A list of a nested Type, such as `Invoice.lineItems`, makes OpenAI reject the schema with HTTP 400 (B15). Don't build a per-Type extraction flow on `com.vantiq.accel.intake.Invoice`.
- A flow's compiled output schema doesn't follow later changes to its Type (I22). In a copied flow, rename its LLM task to force a recompile and read the flow's `script` to check.
- From 2 to 13 November 2026, test.vantiq.com couldn't run a GenAI flow compiled in that window: the compiler added an import of `vantiq.template_helpers` that the GenAI Flow Service there couldn't load (B24, fixed on build `3aff8d0`). This asset's flow `extractFields` is still the October compile and hasn't been recompiled since the fix. If a server's connector falls behind its flow compiler again, every extraction fails with `llm.failed`, so extract one document after any reinstall.
- `reviewer` is free text that replaces the username in `reviewedBy`, and anyone who can call `approve` can approve a record they submitted (S3). The real caller is in `ars_modifiedBy`.
- No procedure sets `profiles`, and `IntakeRecord` is read-only for the `user` profile, so `submit`, `approve` and `reject` should fail for `user`-profile callers; this hasn't been tested (S4). Call them from a procedure of yours with suitable `profiles`.
- `http://` image URLs are accepted although the docs say https, and OpenAI fetches any image URL passed, not Vantiq (S7).

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead. If you exposed the service over MCP, run `ServerKit.removeServer("com.vantiq.accel.intake.DocumentIntakeMcp")` first.
- Don't pass `trustedSource: true`, or set `reviewUntrustedFiles` to false, for files you don't control, such as email attachments or uploads, or to make a test pass.
- Don't call `approve` to clear the queue or in a test: it publishes `Extracted`, and downstream rules may act on it without a person. Test with `extract`, which stores and publishes nothing, and clear test records with `reject`.
- Don't act on a result with `injectionSuspected: true` before a person has checked its values against the document.

## See also

- README document `com/vantiq/accel/intake/DocumentIntake/README.md`, and `NOTES.md` (build log and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/genaiflows/manifest.txt`, `vantiq://via/services/context/event-types.txt`, `vantiq://via/documents/manifest.txt`, `vantiq://via/projects/context/assembly-interface.md`.
