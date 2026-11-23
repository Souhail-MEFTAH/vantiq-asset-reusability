# AI-assistant context files (AGENTS.md): review and hand-over, 2026-11-15

## What exists

- Template: `standards/templates/assistant-context.md` (writer rules plus a copy-from block).
- One `AGENTS.md` at the root of each asset folder: Foundation, ServerKit, ClientKit, DocumentIntake, Guardrails, Hub, Evaluators, TicketActions, AlertToAction. 62 to 111 lines each (660 to 2,400 words; the long ones carry full settings tables).
- No other file in the repo was touched. Nothing was published or installed.
- Checker (since merged into `tools/check_agents_md.py`): `python -I extract_iface.py <repo> <outdir>` dumps every asset's interface from the project, service, type and flow files; `python -I verify_names.py <repo> <outdir> <assembly>` checks that asset's AGENTS.md. Every `name(p: T, q?: T): R` signature must equal the service interface (name, parameter names, order, optional marks, types, return type). Every other backticked token must exist in the asset folder, FINDINGS or ASSET_STANDARDS, and every `vantiq://via/` URI must be one the server lists. It also reports public procedures, settings and events the file never mentions. Final run: all nine pass, with 0 errors and no unmentioned names. The only unknown token is the placeholder `com.vantiq.accel.ops.<code>`.
- Known checker gap: `extract_iface.py` treats `PRIVATE GLOBAL PROCEDURE` as public in its private list (TicketActions `scheduledSync`). The interface itself is read from the service JSON, so signatures aren't affected.

## Native check

- The `vantiq` MCP server lists 20 VIA resources: 18 manifests (procedures, services, types, rules, sources, semantic indexes, agents, GenAI flows, LLMs, clients, design models, collaborations, collaboration types, projects, catalogs, documents, errors, debug configs) plus `core-rules.txt` and `namespaces.md`. `getting-started.md` is linked from the server instructions.
- They cover platform authoring completely, assemblies included (`projects/context/assemblies.md`, `assembly-interface.md`, `catalogs/instructions/subscribe.txt`). Nothing is about any one assembly, the accelerator catalog, or how an assembly should ship context for assistants.
- VIA says its context docs are authoritative and must not be overridden from other sources. So the AGENTS.md files hold only asset facts, and a few platform behaviours VIA lacks or gets wrong, each with its FINDINGS id:
  - `uninstallAssembly` cascades to unused dependencies (A17). `subscribe.txt` says only "deleting it and all of its resources".
  - The flow compiler and connector version mismatch (B24).
  - Compiled output schemas that don't follow their type (I22, A15).
  - `@secrets` in runtime MCP overrides isn't resolved (B17).
- The second configured VIA server, `vantiqVia`, failed to connect with HTTP 401 (token rejected). The `vantiq` server served everything needed.

## Convention

`AGENTS.md` at the asset folder root. It's the cross-tool convention that Copilot, Cursor, Codex and others read, and Vantiq's own `vantiq-extension-sources` repo already uses it. Claude Code users add `@AGENTS.md` to their CLAUDE.md. llms.txt is a website index, not instructions, and CLAUDE.md alone serves one tool.

The template file is deliberately not named AGENTS.md, so assistants working in `standards/templates/` don't load its placeholders as instructions.

## Proposed standards text (ASSET_STANDARDS.md)

§3 Assembly anatomy, new item 7:
> 7. An **AI-assistant context** document, `AGENTS.md`, in `visibleResources` at `com/vantiq/accel/<domain>/<AssetName>/AGENTS.md`, written from [templates/assistant-context.md](../standards/templates/assistant-context.md). It covers only the asset: what it does and doesn't, its public interface, configuration, how to adapt it safely, known pitfalls with FINDINGS ids, and what an assistant must not do. Platform guidance stays in VIA. The source copy is `AGENTS.md` at the root of the asset folder, where assistants working in the repository load it.

§8 Versioning, new bullet:
> - Update `AGENTS.md` in the same release as any change to the interface, the settings or the known pitfalls.

§9 Testing gate, new item 9:
> 9. `AGENTS.md` matches the files: every signature equals the service `interface`, every setting and event is listed, and every other name exists in the asset folder (`python -I tools/check_agents_md.py <assembly>`). Its document copy equals the root copy byte for byte.

§10 Source control, new bullet:
> - `AGENTS.md` at the asset folder root is the source. Upload it with `tools/upsert_document.py` before running `sync_project.py`, which otherwise overwrites `documents/.../AGENTS.md` with the server's older copy.

§11 `asset.json`: add an optional `assistantContext` field (path, normally `AGENTS.md`) to `asset.schema.json`, and have `check_assets.py` require it from Development on.

§12.1, Development exit gate: change "AI-assistant context" to "AI-assistant context (`AGENTS.md`, §3)".

Tools: adopt `assistant-context-check/` as `tools/check_agents_md.py`, merging the two scripts into one, and call it from `check_assets.py`.

**Adopted 2026-11-15 as standards v1.0.2.** The two scripts are now one tool, `tools/check_agents_md.py`, which gives the same counts on all nine files and is called from `check_assets.py` when `asset.json` sets `assistantContext`.

## How each asset should ship its file

The same steps for every asset, at its next release:
1. Upload the root `AGENTS.md` as the document `com/vantiq/accel/<domain>/<Asset>/AGENTS.md` (`tools/upsert_document.py`).
2. Add it to the project's `resources` and `visibleResources`, with the description "Context for AI coding assistants: interface, configuration, pitfalls."
3. Add one line in the README's first section pointing to it, and mention it in the `changeLog`.
4. Reinstall with a plain `Subscriber.installAssembly`.

In a consumer namespace, an assistant connected to the Vantiq MCP server can then read it with `readDocument("com/vantiq/accel/<domain>/<Asset>/AGENTS.md")`, and an export puts it on disk next to the README.

Timing:
- **No GenAI flows, so a docs-only patch can ship any time** (under the usual Test2 lock): AI Foundation (0.1.2), MCP short-name shim (0.1.4), Reliable outbound delivery (0.2.4), governed ITSM ticket actions (0.1.1).
- **GenAI flows, so wait until B24 is fixed on test.vantiq.com:** PII Redaction and Safety Screen, Extraction Review Queue, AI evaluators and MCP tool policy. Each ships the file in its next patch after the fix. MCP tool policy must also not run `regenerate()` until then.
- **Alert-to-Action:** add the document to 0.2.0 before it is published. When 0.2.0 ships, drop "not yet released" from the title line and remove or resolve each "(may change in 0.2.0)" mark.

Where this stands on 2026-11-23: B24 was fixed on build `3aff8d0`, and Alert-to-Action ships the file in 0.2.0 and 0.3.0. The four flow assets in the second bullet still ship theirs in their next release.

I don't recommend pointing to the file from each interface service's `description`: that means re-saving the service (N28), and for flow assets it collides with B24.

## Errors found in the assets' docs (no asset file was changed)

Accelerator LLM bindings (Foundation):
- README line 3 lists the assets that depend on it but leaves out Alert-to-Action, which declares it.

MCP short-name shim (ServerKit):
- `asset.json` titles it "MCP short-name shim". README line 1, the project and service descriptions, and the NOTES heading still say "MCP Server Kit".
- `asset.json`'s 0.1.3 verification cites a reinstall and `healthCheck` that NOTES doesn't record.
- README dates 0.1.3 to 2026-10-26; NOTES and `asset.json` give 2026-10-27.
- `CLIENT_SETUP.md` line 188 says only the `initialize` flow was tested. The O11 probe also ran `tools/list` and `tools/call` without it.
- The project description's prefix example `com.acme.public` has no trailing dot. The check is a plain `startsWith`, so `com.acme.publicity` would pass; the README has the dot.
- README line 23 gives the `allowedServicePrefixes` default as "none (any service)", but platform services are always blocked.
- A code issue for the owner: `ServerKit_toJsonSchema.vail` tests `type == "Any"`, but interfaces store `Any` as `type: null` (E13). The branch never runs, so `Any` parameters are advertised as `object`, as I6 observed. AGENTS.md describes the actual behaviour.

MCP tool policy (ClientKit):
- `ToolDrift`'s description and README line 211 leave out `decision`, `changes` and the per-tool `effect`, which `announceDrift.vail` sends.
- `onToolDrift`'s setting description doesn't say to run `regenerate()` afterwards; the README does, and the code bakes the setting into the prompt.
- README line 410 says 0.3.0 set no new baseline. NOTES and `asset.json` record `mcppolicy-builtin-0.3.0` and `mcppolicy-heldout-0.3.0`.
- README line 252's audit example shows `assetVersion: "0.2.1"`; the code sets 0.3.1.
- `asset.json` and NOTES call the flow failure C32 (dated 11 Nov); FINDINGS files it as B24 (dated 15 Nov).
- README "What you get" describes `McpServerConnection` and `McpAskRun` as if visible; both install hidden.
- The README's post-upgrade `regenerate()` step re-saves the flows, which breaks them on test.vantiq.com while B24 is open, and the README doesn't warn about it.

Extraction Review Queue (DocumentIntake):
- The project description's `extract(documentRef, schema, instructions?)` leaves out `trustedSource?`.
- The `extract` interface description leaves out the returned `trustedSource`, `fieldNotes`, `model`, `latencyMs` and `unknownFields`.
- README line 141 and the `documentRef` description say images must be https. The code also accepts `http://`, which is open finding S7.
- NOTES S6 points at `runExtraction.vail` line 37; the unfenced instructions are at lines 60 to 61.
- Security review item 5 counts 27 resources and 19 procedures; there are now 28 and 20.
- `maxOutputTokens` says "No effect in 0.2.0". It still has none in 0.2.3 (B16).

PII Redaction and Safety Screen (Guardrails):
- NOTES lines 70 and 82 say `asset.json` still says 0.2.2; it says 0.2.3.
- On `evaluate`: `Guardrails_evaluate.vail` line 5, the interface and the project description say "planned to move to the AI evaluators asset". The README and standards §15 say it's superseded and goes at the next major version.
- README line 95's quick-start shows `idSource: "getCurrentTask"` with `written: true`. README line 279 and G17 say that fallback never works on 1.45.
- README line 231 gives AI evaluators as 0.1.0; it's 0.1.1.
- `ScreenText`'s description still says "Guardrails screening step".

Reliable outbound delivery (Hub):
- `ApprovalDecided`'s payload in the service JSON and README line 259 leaves out `decidedByName`, which 0.2.3 sends.
- README line 149 says the unknown-code log line holds the sender's "address or chat name". Since 0.2.3 it logs the chat id.
- The interface descriptions of `HubAssembly.generateResourceConfigs` and `HubMock` still say "Notification Hub" (N28 drift).
- `getApproval`'s description lists six reply outcomes; the README and `acknowledge.vail` also have `unknownCode`.

AI evaluators (Evaluators):
- NOTES line 105 says `asset.json` still says 0.1.0; it says 0.1.1.
- `runSuite`'s description leaves out the returned `status`, and `score`'s leaves out `positiveLabels`.

Governed ITSM ticket actions (TicketActions):
- NOTES line 123 (security review) says the other 32 procedures are private. On disk 36 are private and 15 public.
- NOTES line 37 (Design) says an approval is released when the ticket already exists in the target. The code and README keep it used (review finding 3).
- NOTES line 36 says Hub approvals have no expiry of their own. `verifyApproval` checks `expiresAt`, and README line 193 says they expire.
- README line 244's `setStatus` list leaves out `new`.

Alert-to-Action, as it stands mid-0.2.0:
- `asset.json` says 0.1.0 (the release); the project description and README say 0.2.0, the candidate. That's expected until 0.2.0 ships.
- The NOTES title says v0.1.0, and its Status section is behind its own 0.2.0 section. Status says finding 12 and "Written first" are not fixed; the 0.2.0 section says both are.
- README Limits still lists "Conflicting steps: prompt rules 3 and 7" as open; the NOTES 0.2.0 section says rule 3 now orders them.
- The README's Evaluation section describes 21 built-in and 13 held-out cases and run 4. The eval files on disk hold 23 and 29 cases, and run 6 is pending.
- README "What you get" and the service's `visibleResources` description leave out the public `addStopCriteria`, `demoStopCriteria` and `compose`. The `StopCriteria` type description even says "Set it with addStopCriteria".
- README "Before you install" says "`emailActive` with IMAP". The hub's setting is `imapHost`, which the field kit names correctly.
- The Privileges "no side effects" list leaves out `stopCheck`, `noteFlags`, `sensorDoubt` and `finishTriage`.
- Needs checking: the README and FIELD-KIT extension point says to add detector tasks to "a copy of `IncidentLoop` ... ending in the `toAlert` procedure". `toAlert` is PRIVATE and the installed service can't be edited, so a copy outside the service can't call it.

Shared docs (coordinator):
- FINDINGS F1's action column still says "Ship a variant assembly per provider"; the LLM provider variants recipe superseded that.
- ASSET_STANDARDS §15 (line 352) calls AI evaluators 0.1.0; it's 0.1.1.

## Reading of the brief

"Never put credentials in Secrets" in the task's example was taken to mean "never write credential values yourself, Secrets included", per standards §5 and §14. Every file says: "Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only."
