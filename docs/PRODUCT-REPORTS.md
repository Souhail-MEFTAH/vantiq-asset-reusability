# Vantiq 1.45 product reports

Platform bugs, documentation errors and product requests from the reusable-assets program, prepared on 2026-11-15 for Vantiq product management and engineering. None of them has been filed yet.

We found these while building accelerator assemblies on test.vantiq.com (`1.45.0-SNAPSHOT`), in the namespaces `AssetReusability_Test` (author), `AssetReusability_Test2` (consumer) and `AssetReusability_Catalog`. Each report below is meant to stand alone: an engineer should be able to reproduce it, or a product manager weigh it, without our notes. The evidence links point into this repository for anyone who wants the history.

76 items: 51 bugs, 21 requests and 4 documentation items. The last two, D10 and D12, were added on 2026-12-08 from the first runs on release 1.45.0 (`82eef0d`) on dev.vantiq.com. They sit at the end and weren't ranked with the rest; D10 belongs among the first ten. Recheck on `11bf5b9`: 17 still reproduce (or, for a request, are still missing), 1 fixed, 2 not reproduced, 54 not rechecked. [product-reports.csv](product-reports.csv) has the same rows for a bulk import into a tracker. One item changed after the recheck: B24, ranked first, was fixed on build `3aff8d0` the same day.

## How to read this

The list is ranked by what each item costs the program: blockers first, then bugs with costly workarounds, then requests that would retire or shrink one of our kits, then documentation and minor items. Severity is our estimate of the effect on a customer, which for most items is close to the effect on us.

We kept the program's ids so our notes and the tracker stay linked. B1 to B24 are the bugs in [FINDINGS-1.45.md](FINDINGS-1.45.md). The other codes name the asset that found the issue: A for Alert-to-Action, C for the MCP tool policy, E for AI evaluators for Vantiq Tests, G for PII Redaction and Safety Screen, I for the Extraction Review Queue, N for Reliable outbound delivery, R for the retired Document Q&A, TA for governed ITSM ticket actions and A-F for the retired Agent Starter Kit. F and O mark checks made outside any asset, D the checks on dev.vantiq.com, and F-T an earlier demo kit. PR1 to PR10 are the ten product requests from the out-of-the-box audit of 2026-10-24. Five ids are new here: D1 and D2 for documentation, AT1 from the agent audit trail recipe, CQ1 from the cited Q&A recipe and OA1 from the outside-agents recipe. Where duplicates were merged, file under the first id; the others are listed with it.

Findings from 2026-10-18 and 19 were made on build `fefd558`. From about 22 October to 2 November the server ran `59dfc4d`, `df21f4c` was seen on 11 November, and `11bf5b9` (built 2026-11-10) runs today.

On 2026-11-15 I rechecked on `11bf5b9` everything that could be checked safely. The probes ran in `AssetReusability_Test` under the scratch package `com.vantiq.accel.scratch.product`, and everything they created was deleted afterwards, including the error records they wrote. Three things were off limits: installing, uninstalling or publishing; creating, re-saving or recompiling a GenAI flow or an agent, because of B24; and creating or entering any credential or token. Anything that needs one of those is marked not rechecked, with the reason. The statuses are:

- **Still reproduces**, or for a request, still missing.
- **Fixed**: the recorded steps now give the expected result.
- **Not reproduced**: the recorded steps pass now, but the original failing code wasn't kept, so a narrower trigger may remain.
- **Not rechecked**, with the reason in the item.

One recheck ran an existing procedure rather than a scratch one: the B24 reproduction calls Alert-to-Action's `triageAlert` in the author namespace. It changed nothing and wrote no records. Model spend for all rechecks was $0. The author namespace's OpenAI key is a placeholder, so the only call that reached OpenAI, an embedding inside that reproduction, was refused with a 401.

Request sections use the same fields under other names. "Today" says how to see the gap and what happens now, "Ask" is the expected behaviour, and the last line names the kit it would retire or shrink.

## Summary

| # | ID | Title | Kind | Severity | Blocks, or would retire | Recheck on `11bf5b9` |
|---|---|---|---|---|---|---|
| 1 | [B24 (C32, A19)](#1-b24) | GenAI flows compiled by the current compiler fail in the GenAI Flow Service | bug | Blocker | Alert-to-Action triage and its 0.2.0 evaluation; MCP tool policy's generated flows; any re-save, reinstall or new agent in a flow asset | Fixed on `3aff8d0`, after the recheck |
| 2 | [A17](#2-a17) | Uninstalling an assembly also uninstalls its unused dependencies and deletes their data, without warning | bug | Critical | Safe uninstall in any customer namespace; standards §9 forbids uninstall as a result | Not rechecked; needs an uninstall (barred); VIA text still has no warning |
| 3 | [B3 (F2, F3)](#3-b3) | An assembly that contains an MCP server can't be installed | bug | Critical | Shipping MCP servers in assemblies; the MCP short-name shim's setup service exists to work around it | Not rechecked; needs a publish and an install (barred) |
| 4 | [B11 (I3, I13 aftermath)](#4-b11) | A procedure save can crash the compiler and leave a stored procedure that silently returns `true` | bug | High | Silent wrong results after any save that throws; standards tell authors to re-save or delete | Still reproduces; crash reproduced from a 25-line rebuild; aftermath changed |
| 5 | [B17 (C1, C11, O9)](#5-b17) | `@secrets(...)` in an MCP header isn't resolved when the connection is passed at run time | bug | High | A shared MCP server registry; the MCP tool policy generates one set of flows per server instead, which B24 now also blocks | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 6 | [A15 (I22, A16)](#6-a15) | A GenAI flow's compiled output schema doesn't follow its Type, and a reinstall keeps the old one | bug | High | Type changes in any flow asset; forced task renames, and the A17 uninstall that lost Test2's data | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 7 | [B6](#7-b6) | Existing LLMs keep using a Secret's old value after it changes | bug | High | Key rotation: every AI asset's README says to reinstall AI Foundation after changing a key | Not rechecked; needs a Secret value change (barred) |
| 8 | [F-T17 (F-T18, F-T19)](#8-ft17) | The Client runtime exposes the session token in asset URLs, crash dialogs and Http failure callbacks | bug | High | Any Client that loads Custom Assets stored as documents | Not rechecked; needs a signed-in Client session |
| 9 | [B19 (B22 JSON-RPC note)](#9-b19) | The A2A endpoint advertises protocol 1.0 but accepts only the older message shape, and has no JSON-RPC binding | bug | High | Outside A2A 1.0 and JSON-RPC clients calling Vantiq agents | Not rechecked; needs an agent; agents can't be saved while B24 is open |
| 10 | [B21 (N19)](#10-b21) | Mock Mode can't be used on installed sources | bug | High | Mocked tests in consumer namespaces; every sending asset needs its own install-time dry-run setting (standards §9) | Not rechecked; needs an installed source (barred) |
| 11 | [TA1 (C24, E18, A7)](#11-ta1) | Native tests can't pass an expected error, and any error in the namespace fails a running test | bug | High | Every release suite: non-throwing variants such as `tryRaise`, test-only targets, quiet namespaces | Not rechecked; test runs are namespace-wide and would collide with other sessions |
| 12 | [B7 (N6, TA5)](#12-b7) | A procedure call nested in a private procedure call's arguments fails with ClassCastException | bug | Medium | Standards §6 two-statement rule; failures surface at the outer public call site | Still reproduces; narrower: pure private calls now work |
| 13 | [N20](#13-n20) | A mocked push notification is still stored for its real recipients | bug | Medium | Mocked push tests; Reliable outbound delivery must not call `sendPayload` in mock mode | Not rechecked; needs a push source and user payload rows |
| 14 | [A14](#14-a14) | Closing a collaboration doesn't remove a pending Escalate trigger | bug | Medium | Every collaboration with an Escalate step needs its trigger deleted by hand | Not rechecked; needs a VEH with a live collaboration |
| 15 | [C20](#15-c20) | `toolParameterOverride` is applied after the tool authorizer has approved the call | bug | Medium | Trusting the authorizer for tools that also use overrides | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 16 | [A11 (TA3)](#16-a11) | Credentials come back to callers in provider error text and in REMOTE exchange results | request | Medium | Every asset masks provider errors itself before storing or publishing them | Not rechecked; needs a real key; today's 401 reads `[hidden]` |
| 17 | [B4](#17-b4) | Creating a token ignores the requested type and expiry | bug | Medium | Short-lived bootstrap tokens for catalog onboarding | Not rechecked; creates a token (barred) |
| 18 | [B22](#18-b22) | A data part without `metadata` fails a Vantiq agent's task | bug | Medium | Callers must add `metadata: {}` to every data part | Not rechecked; needs an agent; agents can't be saved while B24 is open |
| 19 | [B5 (F20)](#19-b5) | A null field in an MCP server definition breaks its endpoint, with a misleading duplicate-server error | bug | Medium | MCP short-name shim never writes nulls and recreates servers instead of patching them | Not rechecked; needs MCP endpoint calls with a namespace token |
| 20 | [B10 (A-F14)](#20-b10) | Agent dispatch splits a compound message into parallel calls of the same skill | bug | Medium | Compound requests to orchestrators need a direct entry point | Not rechecked; needs an agent and model calls |
| 21 | [R10 (F-T13)](#21-r10) | A public procedure missing from an explicit interface saves cleanly, then breaks every procedure in the service | bug | Medium | One stray public procedure takes a whole service down | Still reproduces; reproduced in a scratch service |
| 22 | [N1 (N13)](#22-n1) | Secret-typed assembly properties can't be mapped to source credentials, and install doesn't check that Secrets exist | bug | Medium | Reliable outbound delivery ships a custom generation procedure copied from platform code | Not rechecked; needs an install (barred) |
| 23 | [R1 (O1)](#23-r1) | `dependentAssemblies` tries an install when the author saves, and can't pass configuration to a dependency | bug | Medium | Installing an asset into a namespace that lacks its dependency; every README says to install AI Foundation first | Not rechecked; needs an install (barred) |
| 24 | [TA4](#24-ta4) | A SELECT assigned to a variable also overwrites a local variable named after the type | bug | Medium | Silent loss of a local variable's value | Still reproduces; reproduced with `system.types` |
| 25 | [B15 (I16)](#25-b15) | A list of a nested Type broke the structured-output schema | bug | Medium | Extraction Review Queue keeps its own Type-to-schema converter | Not reproduced; generated schema now correct; flow path not run |
| 26 | [PR1 (F5)](#26-pr1) | Let authors name or prefix MCP tools generated from a service | request | Medium | Retires the MCP short-name shim, together with fixes for B3 and B5 | Not rechecked; request; last checked in the 2026-10-24 audit |
| 27 | [PR2 (C3, C19)](#27-pr2) | Per-tool selection and pinning for MCP tools, and more context for the tool authorizer | request | Medium | Shrinks the MCP tool policy to a recipe | Not rechecked; request; needs GenAI flows |
| 28 | [PR4](#28-pr4) | Retry and a delivery log for outbound source sends | request | Medium | Retires Reliable outbound delivery | Not rechecked; request; last checked in the 2026-10-24 audit |
| 29 | [PR3 (N24)](#29-pr3) | Approvals beyond the mobile app: Notify on email, Teams and Slack, and `requestUserInput` to a named approver | request | Medium | Shrinks the approval channels in Reliable outbound delivery | Not rechecked; request; N24 needs an agent |
| 30 | [PR5 (I2, I17, R11)](#30-pr5) | Structured output and runtime options: JSON from `submitPrompt`, a runtime output schema, and a configurable `answerQuestion` | request | Medium | Simplifies the Extraction Review Queue and the cited Q&A recipe | Not rechecked; request; the author namespace has no working model key |
| 31 | [PR6](#31-pr6) | Call agents outside Vantiq from `A2A.sendMessage` and from plan steps | request | Medium | Retires the outside-agents recipe's client and the event-to-agent proxy agent | Still reproduces; still missing, checked live on 11bf5b9 today |
| 32 | [PR7 (G1)](#32-pr7) | Token metrics labelled by LLM and namespace, and usage per call | request | Medium | Turns the LLM ROI report into a recipe; ends cost estimates from prompt sizes | Not rechecked; request; last checked in the 2026-10-24 audit |
| 33 | [E4 (E2, E6)](#33-e4) | Native Tests for AI scoring: a failing validation ends the test, scores in reports, parallel runs | request | Medium | Shrinks AI evaluators for Vantiq Tests | Not rechecked; test runs are namespace-wide |
| 34 | [F1 (F2, F3, R8, A-F3)](#34-f1) | More install-time configuration: LLM model and provider, MCP servers, agent dispatch, GenAI flows and indexes | request | Medium | Shrinks Accelerator LLM bindings and the LLM provider variants recipe | Not rechecked; request; needs an assembly install to show |
| 35 | [G17](#35-g17) | Let `getCurrentTask()` work in services an agent's skill calls | request | Medium | Every shared service (screening, tool policy, ticket actions) needs the A2A ids passed in | Not rechecked; needs an agent; agents can't be saved while B24 is open |
| 36 | [AT1](#36-at1) | GenAI task-audit records: carry the A2A ids, and don't have to keep raw input and output | request | Medium | Correlating agent work in the agent audit trail recipe; personal data in audit records | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 37 | [O10 (I-contract)](#37-o10) | Give the `documentExpansion` quota a usable default | request | Medium | Email attachments in the email triage recipe; large files in the Extraction Review Queue | Not rechecked; needs a system administrator |
| 38 | [O11](#38-o11) | Support the MCP 2026-07-28 revision on hosted MCP servers | request | Low | Clients that speak only the 2026-07-28 revision | Not rechecked; needs MCP endpoint calls with a token |
| 39 | [PR8](#39-pr8) | Publish TripPlanner as a catalog assembly and refresh PumpAITroubleshooting for 1.45 | request | Low | Removes the need for our own orchestrator recipe and industrial sample baseline | Not rechecked; request; last checked in the 2026-10-24 audit |
| 40 | [PR9](#40-pr9) | Public images and catalog assemblies for the OPC UA and Modbus connectors | request | Low | Removes the OT connector packs from the roadmap | Not rechecked; request; last checked in the 2026-10-24 audit |
| 41 | [B9 (A-F2, A-F13)](#41-b9) | VIA's agent documentation is out of date | docs | Medium | Assistants following VIA give the wrong dispatch model and timing | Still reproduces; walkthrough still missing; prerequisites still say gpt-4.1 |
| 42 | [D1 (A17, B17, A15)](#42-d1) | VIA leaves out platform behaviours an assistant needs before it advises an uninstall, a runtime MCP connection or a Type change | docs | Medium | Assistants recommend steps that lose data or silently fail | Still reproduces; uninstall warning still missing; others not reread |
| 43 | [PR10](#43-pr10) | Product guide errors from the out-of-the-box audit, and the support status of the GuardrailsAI components | docs | Low | Keeps the 1.45 errata short | Not rechecked; product guides not reopened; VIA side in B9 and B12 |
| 44 | [D2 (E1, G11, R4, R5, G14, G15, N3 docs, R2, F-T18 docs)](#44-d2) | Smaller documentation errors and gaps | docs | Low | Time lost to probes that the docs could have answered | Not rechecked; mostly not reread; reserved-word list checked |
| 45 | [CQ1](#45-cq1) | Sending one GenAI task's output to two branches re-runs everything above it | bug | Medium | Doubles retrieval and rerank cost in fan-out flows; branches can disagree | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 46 | [N25](#46-n25) | Reconfiguring an assembly leaves overlays for mappings the new version dropped | bug | Low | Stale overlays keep applying after an upgrade | Not rechecked; needs two published versions (barred) |
| 47 | [B23 (N29)](#47-b23) | Updating an assembly configuration by `_id` creates a second configuration | bug | Low | Configuration changes must go by name | Not rechecked; needs an assembly configuration |
| 48 | [N17 (C21, O8)](#48-n17) | Type access: new types are read-only to `user`-profile callers, but GenAI Procedure tasks can write them | request | Low | Assets that log through `user`-profile callers; an access-control question for product | Still reproduces; A new type still gets `ars_readOnly` |
| 49 | [B12 (I5, G4)](#49-b12) | `search()` rejects a `regExp()` pattern, which the docs say it takes | bug | Low | Authors must pass the pattern as a String | Still reproduces; same MissingMethodException; doc unchanged |
| 50 | [B13 (I4, C27, I13, C6, G7, C28, F8, F-T7, TA8, C31, I7, A4)](#50-b13) | Smaller VAIL runtime and parser surprises | bug | Low | Each costs a probe and a workaround | Still reproduces; 5 of 6 rechecked parts still fail; A4 passes |
| 51 | [B2](#51-b2) | A project snapshot ZIP can't be downloaded | bug | Low | Bulk project sync; the program uses its own sync script | Still reproduces; project ZIP 404; type snapshot downloads |
| 52 | [B8 (N7)](#52-b8) | `UPDATE system.sources(...)` in VAIL throws a NullPointerException | bug | Low | Use UPSERT instead | Still reproduces; NPE, with a new message |
| 53 | [OA1](#53-oa1) | An event type's implementing rule fails its first save with a direction error | bug | Low | Every handler rule must be saved twice | Still reproduces; reproduced in a scratch service |
| 54 | [F-T2](#54-ft2) | Upserting a rule through MCP with `{name, rule}` throws a NullPointerException | bug | Low | Use `{ruleText}` | Still reproduces; same NullPointerException |
| 55 | [B14 (G9)](#55-b14) | NeMo's input rail ignores a custom block message | bug | Low | Override `bot refuse to respond` to detect input blocks | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 56 | [B16 (I18)](#56-b16) | Runtime `max_tokens` is ignored with structured output | bug | Low | No output cap on structured extraction | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 57 | [B18](#57-b18) | A multi-line literal `PromptFromTemplate` template fails at run time | bug | Low | Templates go in documents or on one line | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 58 | [G3](#58-g3) | Categorize returns all-zero scores, with no error, for long category names | bug | Low | Category names must be short identifiers | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 59 | [F19 (C12)](#59-f19) | MCP prompt arguments aren't derived from the template, and declared-optional arguments are enforced | bug | Low | Authors declare every argument and clients pass every one | Not rechecked; needs MCP endpoint calls with a token |
| 60 | [B1](#60-b1) | An MCP prompt fails when its template document name contains `/` | bug | Low | Prompt templates need flat document names | Not rechecked; needs MCP endpoint calls with a token |
| 61 | [C29](#61-c29) | A re-created hosted MCP server answers HTTP 400 for over a minute | bug | Low | Kit tests that remove and re-expose a server | Not rechecked; needs MCP endpoint calls; platform or kit unsettled |
| 62 | [A1 (A2, A3, A9)](#62-a1) | Visual Event Handler task traps: Escalate's expression context, CachedEnrich partitions, EscalateState before start | bug | Low | Each needs a documented workaround in collaboration loops | Not rechecked; needs a Visual Event Handler |
| 63 | [A12](#63-a12) | EstablishCollaboration stores the whole event as the entity by default | request | Low | Raw event text (which can hold personal data) lands in collaborations unless `entityValue` is set | Not rechecked; needs a Visual Event Handler |
| 64 | [N8 (N22)](#64-n8) | Packaged rules prefix slash topics while PUBLISH doesn't, and the rule fails silently | bug | Low | Publish to the qualified topic, or use a dotted first segment | Not rechecked; not rerun; VIA packages doc now mentions it |
| 65 | [N3](#65-n3) | `ResourceAPI.executeOp` ignores or rejects the `configure` option on sources | bug | Low | Health checks must use the VAIL `WITH configure = true` statement | Not rechecked; needs an installed source with an overlay |
| 66 | [N28](#66-n28) | A service's interface keeps old parameter descriptions after a procedure is re-saved | bug | Low | Save the service too after changing descriptions | Not rechecked; not rerun |
| 67 | [G16 (C14)](#67-g16) | GenAI flow API edge cases: delete by qual is treated as an id lookup, and `returnType: null` throws | bug | Low | Delete flows by id; never write null fields | Not rechecked; needs a GenAI flow to be saved or run, which B24 rules out |
| 68 | [TA9 (C7, E13, F-T9)](#68-ta9) | Misleading error messages | bug | Low | Each cost a probe to decode | Not rechecked; not rerun |
| 69 | [F-T16 (F-T4, F-T6)](#69-ft16) | Assembly visibility inconsistencies for Clients, rules and documents | bug | Low | Clients must be listed in the long form | Not rechecked; needs an install (barred) |
| 70 | [C22](#70-c22) | Types can't carry a description | request | Low | Type purpose lives only in the README | Still reproduces; same error |
| 71 | [G19](#71-g19) | `String.indexOf` has no start-index form | request | Low | Search a substring instead | Still reproduces; refused at save |
| 72 | [E11](#72-e11) | No way to wait until a new semantic index entry is searchable | request | Low | Checks that embed and search at once fail and ask for a rerun | Not rechecked; needs an embedding model call |
| 73 | [B20 (N18)](#73-b20) | A `match()` call with `regExp()` broke a whole service's generated code | bug | Low | Standards §6 bans `match()` | Not reproduced; two match() forms run; original code lost |
| 74 | [C5](#74-c5) | Dynamic `EXECUTE * ... WHERE name == "<service>.<procedure>"` threw | bug | Low | Nothing now | Fixed; the full-id form works |
| 75 | [D10](#75-d10) | A service's global state is null in a newly installed assembly | bug | High | Any installed service that keeps state for a scheduled procedure; ticket actions 0.1.2 moved its state to a type | Found on `82eef0d`; not seen on the earlier builds |
| 76 | [D12](#76-d12) | One scheduled procedure runs twice a minute, from two server nodes | bug | Medium | A scheduled procedure must claim its turn in the database | Found on `82eef0d` |

## Reports

<a id="1-b24"></a>
### 1. B24: GenAI flows compiled by the current compiler fail in the GenAI Flow Service

- **Kind and severity:** bug, blocker. Merged here: C32, A19.
- **Component:** GenAI Flow Service connector, flow compiler
- **Found:** 2026-11-11 on `df21f4c` (MCP tool policy, C32); 2026-11-15 on `11bf5b9` (Alert-to-Action, A19)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. The flow `com.vantiq.accel.ops.TriageAgent.triageFlow` in `AssetReusability_Test`, compiled 2026-11-02 with the new import, failed with the same error when run through `triageAlert`. Until now the failure had only been seen in `AssetReusability_Test2`.
- **Status since:** Fixed on build `3aff8d0` (seen 2026-11-15, after this recheck): the flows run again in Test2. The request that remains is a version check between the flow compiler and the connector, so a mismatch fails at save time.

**Steps:**
1. Save any GenAI procedure or Component on this build. The compiler writes `from vantiq.template_helpers import create_passthrough` into the flow's compiled `imports` (the `InitialInput` component at version 2). The save reports no errors.
2. Run the flow. The shortest reproduction we have, in `AssetReusability_Test` or `AssetReusability_Test2`, goes through a skill that catches the error and returns it:
   ```
   com.vantiq.accel.ops.TriageAgent.triageAlert({assetId: "EV-102", assetClass: "centrifugal-pump",
       condition: "temperatureHigh", readings: {temperature: 88.0}, limits: {temperatureMax: 80}})
   ```
   It calls the private GenAI procedure `TriageAgent.triageFlow`, whose `imports` are `from vantiq.template_helpers import create_passthrough`, `from vantiq.utils.config_fields import get_flowstate` and `from vantiq.runnables import SubmitPrompt`.

**Expected:** the flow runs.

**Actual:** `io.vantiq.service.connector.error`: "received an error from the service connector GenAIFlowService: No module named 'vantiq.template_helpers'". Flows compiled in October import `langchain_core.runnables.RunnablePassthrough` instead, and they still run (`com.vantiq.accel.eval.Evaluators:judgeFlow`, `com.vantiq.accel.guardrails.Guardrails:classifyInput`). The same `triageFlow` ran an evaluation until about 11:20Z on 2026-11-02, so the connector could load the module then. The server was down (502 and 503) until after 11:50Z that day, then ran `df21f4c`, and has run `11bf5b9` since. Vantiq's own `io.vantiq.ai.components.*` were re-saved with the new import at 17:27Z on 2 November. The likeliest cause is a connector deployed at an older version than the compiler.

**Workaround:** none inside an asset. Don't save, reinstall or recompile anything that has GenAI flows until the connector is fixed.

**Impact:** every Alert-to-Action triage falls back to "needs a manual diagnosis", and its 0.2.0 evaluation can't run. The MCP tool policy's generated `McpServers.echo_*` flows fail, so its `healthCheck` is unhealthy and its 0.3.1 release suite waits. Four assets can't ship their next patch. No new agent can be saved, because saving an agent compiles its dispatch flows.

**Ask:** redeploy the GenAI Flow Service connector at the compiler's version on test.vantiq.com. In the product, check the two versions when a flow is saved or deployed, so the mismatch fails the save and not every run.

**Evidence:** [FINDINGS B24](FINDINGS-1.45.md#L137), [Alert-to-Action A19 and its reproduction](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L51), [MCP tool policy C32](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L37)

<a id="2-a17"></a>
### 2. A17: Uninstalling an assembly also uninstalls its unused dependencies and deletes their data, without warning

- **Kind and severity:** bug, critical.
- **Component:** Catalog, `Subscriber.uninstallAssembly`; VIA catalog docs
- **Found:** 2026-11-02 08:25Z on `59dfc4d`, `AssetReusability_Test2`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. An uninstall is outside the recheck rules. The VIA instruction `vantiq://via/catalogs/instructions/subscribe.txt`, read today, still says only that uninstall deletes the assembly "and all of its resources".

**Steps:**
1. In a namespace, install assembly A, which lists B and C in `dependentAssemblies`, where nothing else depends on B or C. Put rows in B's and C's types.
2. Run `Subscriber.uninstallAssembly("A")`.

What we ran: on 2026-11-02 in `AssetReusability_Test2`, uninstalling `com.vantiq.accel.ops.AlertToAction` also uninstalled `com.vantiq.accel.notify.Hub`, `com.vantiq.accel.guardrails.Guardrails` and `com.vantiq.accel.itsm.TicketActions`. `com.vantiq.accel.ai.Foundation`, which other assemblies use, stayed; that rule wasn't tested further.

**Expected:** only A is removed, or the call lists the dependencies it will remove, with their row counts, and asks before it goes ahead. The response describes an uninstall.

**Actual:** the dependencies went too, and the response read `operation: "install"`. Reinstalling them at the same catalog versions recreated their types empty: every row of Hub's `Approval`, `ApprovalWaiter`, `MockOutbox` and `DeliveryLog` and of ITSM's `Ticket`, `ApprovalUse`, `MockTicket` and `MockRequest` was gone, and their assembly configurations came back as `{}`. Native `audits` records survived (24,007 rows). A plain `Subscriber.installAssembly` reinstall doesn't cascade.

**Docs:** VIA's `subscribe.txt` says only that uninstall deletes the assembly "and all of its resources". It doesn't mention dependencies.

**Workaround:** never uninstall in a shared or customer namespace. Standards §9 forbids uninstalling to get a fresh install.

**Impact:** in a customer namespace the same call deletes operational records with no warning. Test2 held only test data.

**Evidence:** [FINDINGS A17](FINDINGS-1.45.md#L393), [Alert-to-Action A17](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L49), [the uninstall log](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L77), [assistant-context review](ASSISTANT-CONTEXT-REVIEW.md#L16)

<a id="3-b3"></a>
### 3. B3: An assembly that contains an MCP server can't be installed

- **Kind and severity:** bug, critical. Merged here: F2, F3.
- **Component:** Catalog install, `system.mcpservers`
- **Found:** 2026-10-18 and 19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Reproducing it needs a publish and an install in another namespace, which the recheck rules bar.

**Steps:**
1. Put a `system.mcpservers` resource in an assembly's `resources` and publish it with `Publisher.publishAssembly`.
2. Run `Subscriber.installAssembly` in another namespace.

**Expected:** the MCP server is installed (hidden, since `system.mcpservers` isn't accepted in `visibleResources`).

**Actual:** `groovy.lang.MissingMethodException: No signature of method: loadSchemaType for class: io.vantiq.modelmgr.services.ProjectHelper is applicable for argument types: (String) values: [io.vantiq.mcp.ResourceDefinition]`. Nothing is copied, and the failed install stays in the member's `system.catalogs.requestedEntries`. The same assembly without the MCP server installs: `com.vantiq.accel.mcptest.McpServerTest` 0.0.1 failed and 0.0.2 installed. Related: `system.mcpservers` is refused in `visibleResources` (`io.vantiq.illegal.visible.resource`, F3), and an MCP server's `_configProperties` is `[]` (F2).

**Workaround (verified):** ship the definition as code. A setup service in the assembly runs `UPSERT system.mcpservers(def)` and `DELETE system.mcpservers WHERE name == ...`, and the consumer runs it once after install.

**Impact:** every MCP asset needs a manual post-install step, and MCP servers can't take install-time configuration.

**Evidence:** [FINDINGS B3](FINDINGS-1.45.md#L11), [FINDINGS F2 and F3](FINDINGS-1.45.md#L155)

<a id="4-b11"></a>
### 4. B11: A procedure save can crash the compiler and leave a stored procedure that silently returns `true`

- **Kind and severity:** bug, high. Merged here: I3, I13 aftermath.
- **Component:** VAIL compiler, procedure save
- **Found:** 2026-10-19 on `fefd558` (Extraction Review Queue, I3)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Rebuilt from the notes (the original source wasn't kept), two variants both crash the save. The stored procedure now returns `true` instead of failing with "could not be found", and a clean re-save of a fixed version recovers it without a delete. A save that failed for an unrelated reason (I13) left a procedure behind that also returns `true`.

**Steps:** save this procedure (rebuilt from the original bisection; the failing source wasn't kept), then run it with `("2026-11-15", "date-time", [])`.
```
package com.example.probe

STATELESS PROCEDURE CompileProbe.b11a(value String, fmt String, options String ARRAY): String
var s = value.trim()
if (s.length() == 0) {
    s = null
} else if (fmt == "date") {
    s = s.substring(0, 10)
} else if (fmt == "date-time") {
    var candidate = s
    if (s.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}")) {
        candidate = candidate + "T00:00:00Z"
    }
    s = "" + toDate(candidate)
}
if (s != null) {
    var matched = null
    for (option in options) {
        if (("" + option).toLowerCase() == s.toLowerCase()) {
            matched = "" + option
        }
    }
    if (matched != null) {
        s = matched
    }
}
return s
```
The trigger, found by bisecting the original: a copy of a variable inside one branch of an `else if` chain, an append to the copy, and a later assignment to the original. Changing any one of the three statements makes the save succeed.

**Expected:** the save compiles, or reports a `vailErrors` entry, and the call returns `"2026-11-15T00:00:00Z"`.

**Actual:** the save fails with `com.accessg2.ag2rs.service.request.exception`: "java.util.NoSuchElementException: Cannot call inject() on an empty iterable without passing an initial value." The procedure is stored anyway, with its full script and no `vailErrors`. Running it returns `true`, and a procedure that calls it also gets `"true"`, with no error. The same happened after a different save failure: `SELECT count() FROM <type>` (B13) failed its save and the stored procedure also returned `true`. On `fefd558` the symptom was different: callers failed with "procedure ... could not be found", even after a clean re-save.

**Workaround:** don't copy the variable; append the suffix inline. After any save that throws, save a fixed version (on `11bf5b9` that is enough; on `fefd558` the procedure had to be deleted first).

**Impact:** a save that throws leaves behind a procedure that returns a wrong value silently.

**Evidence:** [FINDINGS B11](FINDINGS-1.45.md#L66), [Extraction Review Queue I3](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L659)

<a id="5-b17"></a>
### 5. B17: `@secrets(...)` in an MCP header isn't resolved when the connection is passed at run time

- **Kind and severity:** bug, high. Merged here: C1, C11, O9.
- **Component:** GenAI Tool and McpList components, runtime `config.mcpServers` / `config.mcpTools`; VIA genaiflows docs
- **Found:** 2026-10-19 in Test (C1); confirmed 2026-10-25 on `59dfc4d` in Test2 (O9)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Reproducing it means running GenAI flows with a token Secret, which B24 and the no-credentials rule rule out.

**Steps:**
1. A flow with an McpList task (or a Tool task with `mcpTools`) connects to a Vantiq-hosted MCP server with the header `Authorization: Bearer @secrets(com.vantiq.accel.mcpclient.TestServerToken)`.
2. With the header in the flow's saved configuration, run it: HTTP 200, and the tools are listed.
3. Pass the same connection and header as a runtime `config.mcpServers` (or `config.mcpTools`) override and run it again.
4. Control: a REMOTE source sending the same header to the same endpoint (MCP `initialize`) gets HTTP 200.

**Expected:** `@secrets(...)` resolves in a runtime override as it does in saved configuration, or the run says it won't.

**Actual:** HTTP 401 from the MCP server, so the header is most likely sent unsubstituted. A Secret name that doesn't exist also fails silently with 401 at run time, where a REMOTE source raises "The requested instance ... of the secrets resource could not be found". VIA's `tool.md` and `mcp-list.md` document runtime overrides and `@secrets` headers without saying that they don't combine.

**Workaround:** the MCP tool policy generates one set of GenAI procedures per registered server, with the header in saved configuration, and regenerates them on every registry change. While B24 is open, that regeneration breaks them.

**Impact:** a shared registry of MCP servers can't hand connections to flows at run time.

**Evidence:** [FINDINGS B17](FINDINGS-1.45.md#L101), [FINDINGS C1, C2, C8, C11](FINDINGS-1.45.md#L248), [MCP tool policy, O9 attempt 2](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L538), [MCP tool policy C11](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L577)

<a id="6-a15"></a>
### 6. A15: A GenAI flow's compiled output schema doesn't follow its Type, and a reinstall keeps the old one

- **Kind and severity:** bug, high. Merged here: I22, A16.
- **Component:** GenAI flow compiler, LLM component `outputTypeSchema`, assembly install
- **Found:** 2026-10-28 on `59dfc4d` (Extraction Review Queue, I22); 2026-11-01 on `59dfc4d` (Alert-to-Action, A15)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Reproducing it means saving a flow, which B24 rules out.

**Steps:**
1. A GenAI procedure has an LLM task with `outputType: Json` and `outputTypeSchema` set to a Type T.
2. Add a required property to T.
3. Save the flow again, with or without a new description, and read the flow's `script`.
4. Publish and reinstall the assembly in a consumer namespace, and read the installed flow's `script`.

**Expected:** the compiled schema in the script has the new property, in the author namespace and after the reinstall.

**Actual:** the old schema stays. `ars_version` goes up, the script doesn't change, and a plain reinstall keeps the old schema in the consumer, where installed flows refuse edits (`io.vantiq.installed.resource.update`). What does recompile: in the author namespace, saving the flow with another output type and then with T again, or renaming the LLM task (I22 renamed `Extract` to `ExtractEntries`); in a consumer, only a fresh install. Cases: `com.vantiq.accel.intake.DocumentIntake:extractFields` with `ExtractedField.instructionsFound`, and `com.vantiq.accel.ops.TriageAgent:triageFlow` with `TriageResult.limitCheck` and `stopCriterionMet`.

Related request (A16): the compiled schema doesn't keep the Type's property order (`limitCheck`, first in the type, came out fourth), though `required` does, so a Type can't make the model write one field before another.

**Workaround:** after any Type change, rename the flow's task in the release that changes it, and read the compiled script in the target namespace before trusting results.

**Impact:** consumers run stale schemas with no sign of it. Alert-to-Action's evaluation run 3 scored a flow that lacked the new fields. The attempt to force a fresh compile was the uninstall that caused A17.

**Ask:** recompile a flow when a Type it depends on changes, or mark it stale; recompile on install; keep declared property order.

**Evidence:** [FINDINGS A15](FINDINGS-1.45.md#L394), [FINDINGS I22](FINDINGS-1.45.md#L352), [FINDINGS A16](FINDINGS-1.45.md#L395), [Extraction Review Queue I22](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L219), [Alert-to-Action A15 and A16](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L47)

<a id="7-b6"></a>
### 7. B6: Existing LLMs keep using a Secret's old value after it changes

- **Kind and severity:** bug, high.
- **Component:** GenAI Flow Service, LLM resources, Secrets
- **Found:** 2026-10-19 on `fefd558`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Reproducing it means changing a Secret's value, and the recheck rules bar handling credentials.

**Steps:**
1. An LLM (`com.vantiq.accel.ai.Generative` in `AssetReusability_Test2`) uses the Secret `OpenAIKey` through its assembly configuration. Call it with the placeholder value.
2. Replace the Secret's value with a working key (done at 03:34 UTC on 2026-10-19), then call the LLM again.

**Expected:** the next call uses the new value.

**Actual:** calls at 03:35 and 03:35:16 still failed with "Incorrect API key provided: UNSET", the old value. Re-saving the LLM unchanged didn't help, because no new version was written. A brand-new LLM referencing the same Secret worked at once, so the value is cached per LLM in the GenAI Flow Service. How long the cache lasts on its own is unknown.

**Workaround (verified):** reinstall the assembly that owns the LLM with the same configuration; `healthCheck` was healthy right after.

**Impact:** after a key rotation, existing LLMs keep sending the old key until someone reinstalls. That matters most when the old key leaked.

**Evidence:** [FINDINGS B6](FINDINGS-1.45.md#L25), [Accelerator LLM bindings, security finding 3](../com.vantiq.accel.ai.Foundation/NOTES.md#L68)

<a id="8-ft17"></a>
### 8. F-T17: The Client runtime exposes the session token in asset URLs, crash dialogs and Http failure callbacks

- **Kind and severity:** bug, high. Merged here: F-T18, F-T19.
- **Component:** Client runtime (`/ui/rtc`)
- **Found:** 2026-10-25 on `59dfc4d` (F-T17, F-T18); 2026-11-09 on `df21f4c` (F-T19), in a Client built for an earlier demo kit
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Reproducing it needs a signed-in browser session on a Client, which these rechecks didn't open. The token was still in the asset URLs on `df21f4c` on 2026-11-09.

**Steps:**
1. Build a Client with a Custom Asset stored as a document: `options.jsAssets: [{url: "../../docs/<name>"}]`.
2. Launch it signed in and watch the network log.
3. Throw an uncaught error from the asset's code or from On Assets Loaded.
4. Make a Client `Http` call that fails, and look at the failure callback's argument.

**Expected:** the session token travels in a header or cookie; the crash dialog and the failure callback don't carry credentials.

**Actual:**
- Step 2: the runtime (`getEffectiveUrl` in `ui/rtc/main-min.js`) adds `targetNamespace` and the session's access token to each asset URL (`?targetNamespace=<ns>&token=<token>`), though not to the address bar. The token reaches server access logs and the browser's network log.
- Step 3: the Client aborts with a stack-trace dialog listing the script URLs, token included. A user pasted that text into a chat.
- Step 4: the failure callback receives the request headers, `Authorization` included.

**Workaround:** catch errors at every runtime entry point and show only `client.errorDialog(message)`; never log the failure object. Serving the assets as `public/` documents would remove the token from the URL, at the cost of making them public.

**Impact:** any customer Client with document assets can leak its users' session tokens. The details of step 3 (F-T19) are in the same kit's notes, not in FINDINGS.

**Evidence:** [FINDINGS F-T17](FINDINGS-1.45.md#L288), [FINDINGS F-T18](FINDINGS-1.45.md#L289)

<a id="9-b19"></a>
### 9. B19: The A2A endpoint advertises protocol 1.0 but accepts only the older message shape, and has no JSON-RPC binding

- **Kind and severity:** bug, high. Merged here: B22 JSON-RPC note.
- **Component:** A2A HTTP endpoint for agents
- **Found:** 2026-10-25 on `59dfc4d` (planner agent and event-to-agent bridge recipes)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an agent that answers. No agent can be created or re-saved while B24 is open (its dispatch flows compile on save), and the one agent in the author namespace would run its broken flows.

**Steps:**
1. GET an agent's card. It advertises `protocolVersion: "1.0"`.
2. POST `<card url>/message:send` with a 1.0-shaped message: parts as `{"text": "..."}` and `"role": "ROLE_USER"`.
3. POST the same with the older shape: `"kind": "text"` on each part and `"role": "user"`.
4. POST a JSON-RPC request (`message/send` or `SendMessage`) to `<card url>`, and try `<card url>/v1/message:send`.

**Expected:** a server that advertises 1.0 accepts 1.0 messages and either serves the JSON-RPC binding or doesn't advertise it.

**Actual:** step 2 fails with HTTP 500 "Failed to decode"; step 3 works; JSON-RPC to `<card url>` returns 404 and `/v1/message:send` returns 400.

**Workaround:** outside clients send the older shape over HTTP+JSON. The outside-agents recipe registers another Vantiq server as `HTTP+JSON` with `protocolVersion: "0.3"`.

**Impact:** standard A2A 1.0 clients, and every JSON-RPC client, can't call Vantiq agents.

**Evidence:** [FINDINGS B19](FINDINGS-1.45.md#L112), [FINDINGS B22, JSON-RPC note](FINDINGS-1.45.md#L130), [Agent Starter Kit notes](../com.vantiq.accel.agents.StarterKit/NOTES.md#L105), [outside-agents recipe](../recipes/outside-agents.md#L931)

<a id="10-b21"></a>
### 10. B21: Mock Mode can't be used on installed sources

- **Kind and severity:** bug, high. Merged here: N19.
- **Component:** Sources, Mock Mode, assembly configuration overlays
- **Found:** 2026-10-25 on `59dfc4d` (Reliable outbound delivery, N19)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an installed source, so an install, which the recheck rules bar.

**Steps:**
1. Install an assembly that contains an EMAIL source.
2. In the consumer, run `Test.startSourceMocking` on the installed source.
3. Alternatively, map `mockMode: true` onto the source through `configurationMappings`, then send.

**Expected:** the installed source can be mocked, one way or the other.

**Actual:** step 2 fails with `io.vantiq.installed.resource.update`. In step 3 the overlay is stored but not honoured: `SELECT ... WITH configure = true` shows `mockMode: false`, and a real SMTP send was attempted (to a `.invalid` placeholder host).

**Workaround:** each sending asset offers an install-time dry-run setting (Reliable outbound delivery's `testMode`). Standards §9 now requires one. The hub's 0.1.x `setTestMode` never worked in a consumer namespace for this reason.

**Impact:** mocked tests of installed assets need asset code; the platform's own mocking only works where the source was authored.

**Evidence:** [FINDINGS B21](FINDINGS-1.45.md#L121), [Reliable outbound delivery N19](../com.vantiq.accel.notify.Hub/NOTES.md#L436)

<a id="11-ta1"></a>
### 11. TA1: Native tests can't pass an expected error, and any error in the namespace fails a running test

- **Kind and severity:** bug, high. Merged here: C24, E18, A7.
- **Component:** Native Tests (`system.tests`, `system.testreports`)
- **Found:** 2026-10-27 to 2026-11-02 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A test run records every error in the namespace and only one run is allowed at a time, so a recheck would collide with other sessions working in the same namespace.

**Steps:**
1. A procedure unit test runs procedure P, which calls a public procedure Q that throws, and P catches the error and returns normally.
2. Try declaring the expected error as a test output (`isError: true`) in that unit test, and in a service-level test.
3. While any test runs, have someone else's procedure in the same namespace throw.

**Expected:** a caught, expected error doesn't fail the test, and errors from outside the test's own call tree don't count.

**Actual:**
- Step 1 fails the test. The report lists `{resource: "Error", resourceId: "<Q>", reason}`. C24 is the same with a caught GenAI tool denial (`McpServers.echo_ask` called from `EvalTarget.ask`).
- Step 2: in a unit test the output is refused with `io.vantiq.nonservice.procedure.output` ("Only Service tests may define procedures as test outputs"). In a service test the error is recorded, but as a failure, with or without an `eventObj`.
- Step 3: the running test's report lists the other procedure's error, and the test fails (E18).
- A service event-type unit test behaves differently: error outputs such as `{resource: "types", resourceId: "ArsRuleSnapshot", op: "INSERT", error: true}` match errors raised during the run and count as successes (A7). The program never reconciled the two forms.

**Workaround:** a non-throwing variant of every procedure whose refusals are tested (`tryRaise` in ITSM ticket actions), test-only targets that catch and return a scored trace, quiet namespaces, and baselines only from runs with no unrelated errors.

**Impact:** every release suite in the program carries these workarounds, and sessions sharing a namespace have to take turns running tests.

**Evidence:** [FINDINGS TA1](FINDINGS-1.45.md#L375), [FINDINGS C24](FINDINGS-1.45.md#L353), [FINDINGS E18](FINDINGS-1.45.md#L350), [FINDINGS A7](FINDINGS-1.45.md#L401), [ITSM TA1](../com.vantiq.accel.itsm.TicketActions/NOTES.md#L81), [AI evaluators E18](../com.vantiq.accel.eval.Evaluators/NOTES.md#L41)

<a id="12-b7"></a>
### 12. B7: A procedure call nested in a private procedure call's arguments fails with ClassCastException

- **Kind and severity:** bug, medium. Merged here: N6, TA5.
- **Component:** VAIL runtime (Rx code generation)
- **Found:** 2026-10-19 on `fefd558` (N6); 2026-10-30 on `59dfc4d` (TA5)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Nesting two private procedures that do no I/O now works. It still fails when the inner private procedure does I/O (a SELECT), and when the inner call is a public procedure (TA5).

**Steps:** in one service:
```
PRIVATE STATELESS PROCEDURE Probe.attemptAsync(x String): Object
var t = SELECT ONE name FROM system.types WHERE name == "com.example.NoSuchType"
return {value: x, found: t}

PRIVATE STATELESS PROCEDURE Probe.summarize(r Object): String
return "got " + r.value

STATELESS PROCEDURE Probe.b7NestedAsync(x String): String
return Probe.summarize(Probe.attemptAsync(x))
```
Run `b7NestedAsync("valve")`. Then make the inner procedure public (`Probe.summarize(Probe.publicAttempt(x))`) and run again.

**Expected:** `"got valve"`, as with two statements (`var r = Probe.attemptAsync(x)` then `Probe.summarize(r)`).

**Actual:** both fail with `ClassCastException: class java.lang.String cannot be cast to class io.reactivex.rxjava3.core.MaybeSource`. On `fefd558` the message named `java.util.LinkedHashMap`. On `11bf5b9`, nesting two private procedures that do no I/O works. Private procedures get no error record, so the record points at the outer public call site.

**Workaround:** make the calls in two statements (standards §6).

**Impact:** a common call shape fails at run time only, far from its cause.

**Evidence:** [FINDINGS B7](FINDINGS-1.45.md#L46), [FINDINGS TA5](FINDINGS-1.45.md#L379), [Reliable outbound delivery N6](../com.vantiq.accel.notify.Hub/NOTES.md#L565), [ITSM TA5](../com.vantiq.accel.itsm.TicketActions/NOTES.md#L85)

<a id="13-n20"></a>
### 13. N20: A mocked push notification is still stored for its real recipients

- **Kind and severity:** bug, medium.
- **Component:** PUSH_NOTIF source Mock Mode, `Notification.sendPayload`
- **Found:** 2026-10-25 on `59dfc4d` (N20)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a push source and recipients whose payload rows would be stored; nothing like that was set up in the scratch package.

**Steps:**
1. Mock a PUSH_NOTIF source (`Test.startSourceMocking` with a mock publish procedure).
2. Call `Notification.sendPayload` for a set of users.

**Expected:** mock mode sends nothing that a user's device can show.

**Actual:** the mock publish procedure receives `{to, title, body, data}`, but the `ArsPayloadMessage` is still stored for the recipients, so their mobile apps would show it.

**Workaround:** Reliable outbound delivery never calls `sendPayload` in mock mode.

**Impact:** a mocked test can reach real users' phones.

**Evidence:** [FINDINGS N20](FINDINGS-1.45.md#L302), [Reliable outbound delivery N20](../com.vantiq.accel.notify.Hub/NOTES.md#L442)

<a id="14-a14"></a>
### 14. A14: Closing a collaboration doesn't remove a pending Escalate trigger

- **Kind and severity:** bug, medium.
- **Component:** Visual Event Handlers, Escalate task, collaborations
- **Found:** 2026-10-30 to 2026-11-01 on `59dfc4d` (Alert-to-Action release suite)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a Visual Event Handler with a live collaboration, which the scratch rechecks didn't build.

**Steps:**
1. A Visual Event Handler (in our case `IncidentLoop` in `com.vantiq.accel.ops.AlertToAction`) runs EstablishCollaboration and then an Escalate task.
2. Start a collaboration, so the Escalate task schedules its trigger.
3. Close the collaboration, or run EscalateState, before the escalation time.

**Expected:** closing the collaboration "cancels scheduled events tied to the collaboration", as the collaborations guide says.

**Actual:** the scheduled event `/<VEH>/tasks/<task>/trigger`, with message `{collaborationId, eventId}`, stays in `system.scheduledevents`. When it fires, the generated code throws "cannot update the collaboration state ... status is completed". Our release suite saw it when a rejected incident's timer failed a later test.

**Workaround:** `AlertToAction.stopTimer` deletes the trigger when a decision or a withdrawal ends the wait.

**Impact:** every collaboration loop with Escalate needs its own cleanup, and stray triggers raise errors that land in unrelated test reports (TA1).

**Evidence:** [FINDINGS A14](FINDINGS-1.45.md#L396), [Alert-to-Action A14](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L46)

<a id="15-c20"></a>
### 15. C20: `toolParameterOverride` is applied after the tool authorizer has approved the call

- **Kind and severity:** bug, medium.
- **Component:** GenAI Tool component, tool authorizer
- **Found:** 2026-10-26 on `59dfc4d`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow, which B24 rules out.

**Steps:**
1. A GenAI Tool task has an authorizer procedure.
2. Run the flow with a runtime `config.toolParameterOverride` that sets a tool parameter, and log what the authorizer receives.
3. Repeat with an override naming a parameter the tool doesn't declare, against a Vantiq-hosted MCP server.

**Expected:** the authorizer sees the arguments that will actually be sent.

**Actual:** the authorizer gets the arguments the LLM chose; the override is applied after it. An override for an undeclared parameter is added to the call, and the Vantiq MCP server rejects it with `io.vantiq.mcp.tool.extra.args` ("included the following undefined parameters: kitContextId").

**Workaround:** don't combine overrides with an authorizer on governed tools.

**Impact:** the authorizer approves one set of arguments and the tool runs with another.

**Evidence:** [FINDINGS C20](FINDINGS-1.45.md#L326), [MCP tool policy authorizer probe](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L373)

<a id="16-a11"></a>
### 16. A11: Credentials come back to callers in provider error text and in REMOTE exchange results

- **Kind and severity:** request, medium. Merged here: TA3.
- **Component:** LLM error handling, REMOTE sources (`asFullExchange`)
- **Found:** 2026-10-19 (A11, Accelerator LLM bindings); 2026-10-30 on `59dfc4d` (TA3)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. The 401 seen today for the author namespace's placeholder key read "Incorrect API key provided: [hidden]", which suggests the text is now masked. That needs confirming with a real, revoked key, which the recheck rules bar. `asFullExchange` wasn't rechecked.

**Steps:**
1. Call an LLM whose Secret holds a wrong key, and read the error that reaches VAIL (for example through `com.vantiq.accel.ai.Models.healthCheck`).
2. Run `SELECT ... FROM SOURCE <REMOTE source> WITH asFullExchange: true` on a source that sends an `Authorization` header.

**Expected:** credentials are masked before they reach VAIL.

**Actual:** step 1 passes OpenAI's 401 text through ("Incorrect API key provided: ..."), and that text can include part of the rejected key. Step 2 returns `{request: {version, method, uri, headers}, response: {...}}`, so the request headers, credentials included, come back to the caller.

**Workaround:** assets mask provider errors before storing or publishing them, and never log an exchange.

**Impact:** without that care, keys end up in logs, audit records and published events.

**Evidence:** [FINDINGS A11](FINDINGS-1.45.md#L404), [FINDINGS TA3](FINDINGS-1.45.md#L377), [Alert-to-Action A11](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L43), [Accelerator LLM bindings, security finding 1](../com.vantiq.accel.ai.Foundation/NOTES.md#L66), [ITSM TA3](../com.vantiq.accel.itsm.TicketActions/NOTES.md#L83)

<a id="17-b4"></a>
### 17. B4: Creating a token ignores the requested type and expiry

- **Kind and severity:** bug, medium.
- **Component:** `system.tokens`
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Reproducing it creates a token, which the recheck rules bar.

**Steps:** `insert` into `system.tokens` with `tokenType: "temporary"` and an `expiresAt` two hours ahead.

**Expected:** a temporary token that expires in two hours.

**Actual:** `tokenType: "permanent"`, with an expiry about 30 days out.

**Workaround:** delete the bootstrap token by hand straight after catalog onboarding (F14).

**Impact:** a credential meant to live two hours lives a month unless someone remembers to delete it.

**Evidence:** [FINDINGS B4](FINDINGS-1.45.md#L146), [FINDINGS F14, catalog onboarding](FINDINGS-1.45.md#L167)

<a id="18-b22"></a>
### 18. B22: A data part without `metadata` fails a Vantiq agent's task

- **Kind and severity:** bug, medium.
- **Component:** A2A message handling in agents (`io.vantiq.a2a.Part`)
- **Found:** 2026-10-25 on `59dfc4d` (event-to-agent bridge recipe)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an agent to receive the message; see B19.

**Steps:** send a Vantiq agent an A2A message with a data part that has no `metadata`, either `io.vantiq.a2a.Part.buildData(data)` from VAIL or a raw `{"kind": "data", "data": {...}}` part over HTTP.

**Expected:** the data part is accepted; `metadata` is optional in A2A.

**Actual:** the agent's task fails with a NullPointerException on `Part.getMetadata()`. Text-only messages work.

**Workaround:** `buildData(data, {})`, or `"metadata": {}` on the part.

**Impact:** any client that omits the optional field fails.

**Evidence:** [FINDINGS B22](FINDINGS-1.45.md#L126), [event-to-agent bridge recipe](../recipes/event-to-agent-bridge.md#L117)

<a id="19-b5"></a>
### 19. B5: A null field in an MCP server definition breaks its endpoint, with a misleading duplicate-server error

- **Kind and severity:** bug, medium. Merged here: F20.
- **Component:** Hosted MCP servers (`system.mcpservers`), MCP endpoint lookup
- **Found:** 2026-10-19 on `fefd558` (B5); 2026-10-25 on `59dfc4d` (F20)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs calls to the MCP endpoint with a namespace token, and a broken definition could disturb other MCP servers in the shared author namespace.

**Steps:**
1. In a namespace with two or more MCP servers, save a server definition with a null inside `ars_properties` (for example `toolPrefix: null`), and call its MCP endpoint.
2. Save a definition with a top-level `instructions: null` and call `initialize`.
3. Call an MCP endpoint for a server that isn't in the token's namespace, without `X-Target-Namespace`, while the token's namespace holds several servers.

**Expected:** nulls are ignored or rejected at save; a missing server gives a not-found error.

**Actual:** step 1: every call fails with `com.accessg2.ag2rs.data.duplicate.object.found: More than one instance of type: ArsMcpServer with qual: [ars_namespace:<ns>] was found`, as if the lookup lost its name filter; removing the null fixes it at once. Step 2: `NullPointerException: Cannot invoke "java.util.Map.get(Object)" because "docRef" is null`. Step 3 (F20): the same misleading "More than one instance" HTTP 400, where a single-server namespace gives `io.vantiq.resource.not.found`. Steps 1 and 3 are probably one lookup bug.

**Workaround:** never write null fields; recreate servers instead of patching them; send `X-Target-Namespace`.

**Impact:** one null in a definition takes down an MCP server, and the error points at the wrong cause.

**Evidence:** [FINDINGS B5](FINDINGS-1.45.md#L19), [FINDINGS F20](FINDINGS-1.45.md#L172), [MCP short-name shim notes](../com.vantiq.accel.mcp.ServerKit/NOTES.md#L123)

<a id="20-b10"></a>
### 20. B10: Agent dispatch splits a compound message into parallel calls of the same skill

- **Kind and severity:** bug, medium. Merged here: A-F14.
- **Component:** Agent request dispatch (`planning` and `tools` algorithms)
- **Found:** 2026-10-19 on `fefd558`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an agent and model calls. The kit that showed it was retired and its resources are gone.

**Steps:** send "Log X, then tell me which items are open" to an orchestrator agent with one skill, `handleRequest`, whose description says to call it exactly once. Dispatch LLM gpt-4.1-mini; algorithm `planning`, then `tools`.

**Expected:** one `handleRequest` call with the whole message.

**Actual:** two concurrent calls ("Create ..." and "List ..."), which raced: one run's list missed the item the other created. `system.logs` shows the plans at 03:57:26, 03:58:33 and 03:59:32Z on 2026-10-19.

**Workaround:** expose a direct entry point (`Orchestrator.handleRequest` through VAIL, REST or MCP) for compound requests.

**Impact:** an orchestrator can't rely on dispatch for multi-step requests. Untested with gpt-5.4-mini, today's default dispatch model.

**Evidence:** [FINDINGS B10](FINDINGS-1.45.md#L61), [Agent Starter Kit F14](../com.vantiq.accel.agents.StarterKit/NOTES.md#L47)

<a id="21-r10"></a>
### 21. R10: A public procedure missing from an explicit interface saves cleanly, then breaks every procedure in the service

- **Kind and severity:** bug, medium. Merged here: F-T13.
- **Component:** Services, VAIL compiler
- **Found:** 2026-10-19 on `fefd558` (R10); again about 2026-10-22 (F-T13)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Reproduced in a scratch service: the procedure save returned no errors, and then both the listed and the unlisted procedure failed with "Compilation error found in service".

**Steps:**
1. Save a service whose explicit `interface` lists one procedure, `listed`.
2. Save the public procedure `listed`, then a second public procedure `unlisted` that the interface doesn't list. Neither save returns `vailErrors`.
3. Run `listed`.

**Expected:** the save of `unlisted` reports the problem, or only `unlisted` fails.

**Actual:** the service record now carries `io.vantiq.service.procedure.no.operation` ("contains the procedure unlisted which is not part of the declared interface"), and every procedure in the service fails with `io.vantiq.rulemgr.vail.compilation.error`, "Compilation error found in service".

**Workaround:** add the procedure to the interface first, or save services without an explicit interface (their entries are then generated, TA7).

**Impact:** a developer adding one procedure takes down the whole service, and the save gave no sign.

**Evidence:** [FINDINGS R10 and F-T13](FINDINGS-1.45.md#L202), [Document Q&A R10](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L128)

<a id="22-n1"></a>
### 22. N1: Secret-typed assembly properties can't be mapped to source credentials, and install doesn't check that Secrets exist

- **Kind and severity:** bug, medium. Merged here: N13.
- **Component:** Assembly configuration, source credentials
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an install with configuration, which the recheck rules bar.

**Steps:**
1. An assembly maps a Secret-typed configuration property onto a source credential field (`password`, `accessToken` or `twilioAuthToken` with `...Type: "secret"`).
2. Install it with a Secret name, then activate the source.
3. Install it again with a Secret name that doesn't exist.

**Expected:** the source gets a valid Secret reference; install refuses a Secret that doesn't exist.

**Actual:** the overlay stores the bare Secret name, and the source rejects it with `io.vantiq.sourcemgr.source.config.secret.invalid` ("does not contain a valid reference to a secret"). The field needs `/system.secrets/<name>`, and `@secrets(...)` fields need `@secrets(<name>)`. An LLM's `apiKeySecret` takes the bare name, which is why the same pattern works for LLMs. Step 3 installs without complaint (N13).

**Workaround:** a `customGenerationProcedure` copied from `AssemblyGeneration.generateAssemblyResourceConfigs` that builds the source `config` itself (`com.vantiq.accel.notify.HubAssembly.generateResourceConfigs`), and a `healthCheck` that reports missing Secrets.

**Impact:** every asset with a credentialed source copies platform code to get its configuration right.

**Evidence:** [FINDINGS N1](FINDINGS-1.45.md#L190), [FINDINGS N13](FINDINGS-1.45.md#L191), [Reliable outbound delivery N1](../com.vantiq.accel.notify.Hub/NOTES.md#L573), [Reliable outbound delivery N13](../com.vantiq.accel.notify.Hub/NOTES.md#L593)

<a id="23-r1"></a>
### 23. R1: `dependentAssemblies` tries an install when the author saves, and can't pass configuration to a dependency

- **Kind and severity:** bug, medium. Merged here: O1.
- **Component:** Assemblies, `dependentAssemblies`
- **Found:** 2026-10-19 on `fefd558`, Test
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an install, which the recheck rules bar. A clean-namespace test also needs a namespace a person creates in the IDE.

**Steps:**
1. Give a project `dependentAssemblies: [com.vantiq.accel.ai.Foundation]` and save it in the author namespace, where Foundation isn't installed.
2. Look for a way to pass Foundation's required `openAIKeySecret` when installing the dependent assembly into a namespace without Foundation.

**Expected:** saving in the author namespace doesn't install anything; install accepts configuration for dependencies.

**Actual:** step 1 returns `io.vantiq.assembly.dependents.install.failed: Failed to install the following dependent assemblies: {AssetReusability_Catalog=[com.vantiq.accel.ai.Foundation]}`, saves anyway, writes no error record, and leaves an `install` item in the namespace's `requestedEntries`. For step 2 there is no documented way.

**Workaround:** every README says "install AI Foundation first", and the harmless error is expected in the author namespace.

**Impact:** installing into a clean namespace is untested, and dependency configuration has no path.

**Evidence:** [FINDINGS R1](FINDINGS-1.45.md#L184), [FINDINGS O1](FINDINGS-1.45.md#L422), [Document Q&A notes](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L80)

<a id="24-ta4"></a>
### 24. TA4: A SELECT assigned to a variable also overwrites a local variable named after the type

- **Kind and severity:** bug, medium.
- **Component:** VAIL compiler, SELECT
- **Found:** 2026-10-30 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Reproduced with a local named `types` and a SELECT from `system.types`: the local came back null.

**Steps:**
```
var types = "set before the select"
var found = SELECT ONE name FROM system.types WHERE name == "com.example.NoSuchType"
return {types: types, found: found}
```

**Expected:** `{types: "set before the select", found: null}`.

**Actual:** `{types: null, found: null}`. The SELECT still binds its default variable, named after the last part of the resource name, over the existing local. In ITSM ticket actions it nulled a local called `secrets`, and the next `secrets.push` failed with "Cannot invoke method add() on null object".

**Workaround:** never name a local after a type you select from in the same procedure.

**Impact:** a silent overwrite that surfaces lines later as an unrelated error.

**Evidence:** [FINDINGS TA4](FINDINGS-1.45.md#L378), [ITSM TA4](../com.vantiq.accel.itsm.TicketActions/NOTES.md#L84)

<a id="25-b15"></a>
### 25. B15: A list of a nested Type broke the structured-output schema

- **Kind and severity:** bug, medium. Merged here: I16.
- **Component:** Type-to-JSON-schema generator, LLM component structured output
- **Found:** 2026-10-25, probably `59dfc4d` (Extraction Review Queue, I16)
- **Recheck on `11bf5b9`, 2026-11-15:** Not reproduced. The type's generated schema (`GET /api/v1/resources/types/<name>/_schema`) for a Type with a list of another Type now nests `properties` and `required` inside `items`. The notes traced the bug to this generator. It wasn't run through a flow, which B24 rules out.

**Steps:**
1. Make a Type with a property that is a list of another Type (`lines: ProbeLine`, `multi: true`).
2. Read `GET /api/v1/resources/types/<type>/_schema`, or use the Type as an LLM task's `outputTypeSchema` and run it.

**Expected:** the item's `properties` and `required` sit inside `items`.

**Actual (on `59dfc4d`):** they sat beside `items`, leaving `items` as `{type: object, additionalProperties: false}`. OpenAI rejected the schema with HTTP 400 ("Invalid schema for response_format ...: 'required' is required to be supplied and to be an array including every key in properties"), at no cost. `_schema` showed the same broken schema, which put the fault in the Type-to-schema generator. On `11bf5b9`, `_schema` is correct.

**Workaround:** the Extraction Review Queue extracts into a top-level `ExtractedField[]` and keeps its own converter.

**Impact:** if the flow path confirms the fix, the converter can go. One structured-output call is enough to confirm it once B24 is fixed.

**Evidence:** [FINDINGS B15](FINDINGS-1.45.md#L91), [Extraction Review Queue I16](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L443)

<a id="26-pr1"></a>
### 26. PR1: Let authors name or prefix MCP tools generated from a service

- **Kind and severity:** request, medium. Merged here: F5.
- **Component:** Hosted MCP servers
- **Found:** 2026-10-19 on `fefd558` (F5); filed as a request by the audit of 2026-10-24
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request. MCP server definitions weren't touched in these rechecks; the last check was the out-of-the-box audit of 2026-10-24.

**Today:** tools generated from a service are named `<service id with _>_<procedure>`, for example `com_vantiq_accel_mcptest_EchoTools_echo`. VS Code cuts tool ids at 64 characters and Cursor at about 60. A `{tool: ...}` entry can't also set `name` (`io.vantiq.aimanager.mcpserver.tool.ambiguous`). Only the explicit form (`{name, description, resource: "system.services", resourceId: "<service>/<proc>", resourceOp: "execute", inputSchema}`) gives short names, and the MCP short-name shim generates it.

**Ask:** a `name` override on a `{tool: ...}` entry, or a `toolPrefix` on the server. Confirm that the explicit form is supported for customers, and whether the IDE editor can author it.

**Workaround:** the MCP short-name shim writes an explicit tool definition for each procedure of an exposed service.

**Retires:** the MCP short-name shim, together with fixes for B3 and B5.

**Evidence:** [FINDINGS F5](FINDINGS-1.45.md#L158), [audit, MCP Server Kit](../research_notes/OOTB%20audit/agents_protocols.md#L81)

<a id="27-pr2"></a>
### 27. PR2: Per-tool selection and pinning for MCP tools, and more context for the tool authorizer

- **Kind and severity:** request, medium. Merged here: C3, C19.
- **Component:** GenAI Tool component, McpList, tool authorizer
- **Found:** 2026-10-19 (C3), 2026-10-26 on `59dfc4d` (C19), 2026-10-30 native check
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; checking it needs GenAI flows, which B24 rules out.

**Today:**
- The Tool component's `mcpTools` takes whole servers and exposes every tool to the LLM; there's no per-tool selection.
- McpList lists fresh on every run, with no pin or hash, so a tool whose description changes after approval reaches the model unnoticed (tool poisoning).
- The authorizer receives only `(name, arguments)`. For MCP tools `name` is the raw MCP tool name, with no server alias, so the same name on two servers can't be told apart. Other declared parameters arrive null, and the flow's runtime config doesn't reach it (C19).
- `authorizer` isn't a runtime property, so a per-call write flag can't reach it.
- A denial aborts the whole flow with `io.vantiq.service.connector.error`, "The Tool <name> has not been authorized to execute"; the LLM never hears about it (C3).

**Ask:** a per-tool allow list on `mcpTools`; optional pinning of tool definitions with a hook when they change; the server alias, the tool definition and the run's context passed to the authorizer; a runtime-configurable authorizer; and an option to return a denial to the LLM as a tool result.

**Workaround:** the MCP tool policy: a registry with per-tool allow and write rules enforced in the authorizer, pinned definitions checked before every run, two generated flows per server, and prompts that steer the model away from blocked tools.

**Shrinks:** the MCP tool policy, to a recipe.

**Evidence:** [FINDINGS C3](FINDINGS-1.45.md#L249), [FINDINGS C19](FINDINGS-1.45.md#L325), [MCP tool policy native check](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L58), [authorizer design notes](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L644), [MCP tool policy C3](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L715), [audit, MCP Client Kit](../research_notes/OOTB%20audit/agents_protocols.md#L139)

<a id="28-pr4"></a>
### 28. PR4: Retry and a delivery log for outbound source sends

- **Kind and severity:** request, medium.
- **Component:** Sources (EMAIL, SMS, CHATBOT, REMOTE, PUSH_NOTIF)
- **Found:** Out-of-the-box audit, 2026-10-24
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; last checked in the out-of-the-box audit of 2026-10-24.

**Today:** EMAIL, SMS, CHATBOT (Teams, Slack), REMOTE and PUSH_NOTIF sources send once. No outbound retry with backoff, delivery log or error classes was found in the docs or on the server.

**Ask:** retry with backoff for outbound sends, a delivery log, and a classified error (transient, auth, permanent) on failure. Error params already differ by source type: REMOTE puts the HTTP status in `params[3]`, and EMAIL puts the SMTP port among its params (N26).

**Workaround:** Reliable outbound delivery: one `notify` interface over the sources, with retries, a `DeliveryLog` and error classes.

**Retires:** Reliable outbound delivery, apart from its approval channels (PR3).

**Evidence:** [audit, Notification Hub](../research_notes/OOTB%20audit/operations_industrial.md#L61)

<a id="29-pr3"></a>
### 29. PR3: Approvals beyond the mobile app: Notify on email, Teams and Slack, and `requestUserInput` to a named approver

- **Kind and severity:** request, medium. Merged here: N24.
- **Component:** Notify, `io.vantiq.ai.Agent.requestUserInput`, CHATBOT source
- **Found:** Out-of-the-box audit, 2026-10-24; N24 on 2026-10-25, `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; the N24 behaviour needs an agent, which B24 rules out.

**Today:**
- Notify (request, response, timeout, escalation, record) reaches only the Vantiq mobile app.
- `requestUserInput` inside an A2A task always goes back to the initiator, so a named approver who isn't the requester can't answer.
- The CHATBOT source passes `message` activities but drops `invoke`, so Teams Adaptive Card `Action.Execute` replies can't reach Vantiq.

Two bugs found on the way (N24): inside a task, an Object `requestData` fails the task with `ClassCastException: LinkedHashMap cannot be cast to String`, so only a String works; outside a task, the agent's `a2a_requestUserInput` bridge is called with a null `requestContext`.

**Ask:** Notify, or a general human task, on email, Teams and Slack; `requestUserInput` routed to a named approver; `invoke` activities through CHATBOT.

**Workaround:** Reliable outbound delivery's approval channels, which match replies by a 6-character code and accept only the designated approver; a String `requestData`.

**Shrinks:** the approval channels in Reliable outbound delivery.

**Evidence:** [FINDINGS N24](FINDINGS-1.45.md#L221), [Reliable outbound delivery N24](../com.vantiq.accel.notify.Hub/NOTES.md#L443), [Teams card replies](../com.vantiq.accel.notify.Hub/NOTES.md#L426), [audit, approval step](../research_notes/OOTB%20audit/agents_protocols.md#L319)

<a id="30-pr5"></a>
### 30. PR5: Structured output and runtime options: JSON from `submitPrompt`, a runtime output schema, and a configurable `answerQuestion`

- **Kind and severity:** request, medium. Merged here: I2, I17, R11.
- **Component:** `io.vantiq.ai.LLM.submitPrompt`, LLM component, `SemanticSearch.answerQuestion`, ListwiseRerank, Categorize
- **Found:** 2026-10-19 (I2, R11); 2026-10-25 on `59dfc4d` (I17)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request. The JSON-mode check needs a model call, and the author namespace's key is a placeholder; the flow parts need GenAI flows, which B24 rules out.

**Today:**
- VAIL `submitPrompt` accepts `runtimeConfig.response_format` (`{type: "json_object"}`, at the top level or in `model_kwargs`) without error and ignores it, so replies still arrive in code fences (I2). Structured output works only through the flow LLM component.
- There, `outputTypeSchema` is fixed when the flow is saved, and a runtime `config.outputTypeSchema` is ignored silently (I17), so one flow returns one Type.
- `answerQuestion` and the RAG component take no custom answer prompt, no passage limit, and return no similarity scores, so the cited Q&A recipe hand-wires `similaritySearch`.
- A ListwiseRerank `top_n` is fixed at authoring time (R11), and so are Categorize's categories.

**Ask:** JSON mode or a schema on `submitPrompt`; a runtime output schema; a custom prompt, a limit and scores on `answerQuestion`; runtime `top_n` and categories.

**Workaround:** one GenAI procedure per output Type; `similaritySearch` and a hand-built prompt instead of `answerQuestion`; one Categorize flow per direction.

**Simplifies:** the Extraction Review Queue (one flow per Type) and the cited Q&A recipe.

**Evidence:** [FINDINGS B13, JSON mode](FINDINGS-1.45.md#L82), [FINDINGS I17](FINDINGS-1.45.md#L282), [FINDINGS R11](FINDINGS-1.45.md#L218), [Extraction Review Queue I2](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L489), [Document Q&A notes](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L43)

<a id="31-pr6"></a>
### 31. PR6: Call agents outside Vantiq from `A2A.sendMessage` and from plan steps

- **Kind and severity:** request, medium.
- **Component:** `io.vantiq.ai.A2A`, `io.vantiq.ai.Agent.executePlan`
- **Found:** Out-of-the-box audit, 2026-10-24; confirmed 2026-11-15 on `11bf5b9`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Still missing. The outside-agents recipe checked it live on `11bf5b9` today: `getAgentCard` and `messageSend` given an agent's A2A URL fail with `io.vantiq.resource.not.found`.

**Today:** every `io.vantiq.ai.A2A` procedure (`sendMessage`, `sendStreamingMessage`, `getTask`, `subscribeToTask`, `cancelTask`, `getAgentCard`, and the deprecated `messageSend` and `messageStream`) takes a local `agentName`, and plan steps dispatch by name too. Given an agent's A2A URL, `getAgentCard` and `messageSend` fail with `io.vantiq.resource.not.found`. The release notes for 1.43 to 1.45 and the GenAI component catalog have no outbound A2A client.

**Ask:** outside agents, by card URL and with credentials from a Secret, in `A2A.sendMessage` and in plan steps.

**Workaround:** the outside-agents recipe: REMOTE sources per agent, a call log, scheduled polling, and a local proxy agent so plans can reach the outside one.

**Retires:** the outside-agents recipe's A2A client (about 500 lines of VAIL over REMOTE sources) and the event-to-agent bridge's proxy agent. The REST fallbacks for Agentforce and Copilot Studio stay until those vendors accept A2A from a server.

**Evidence:** [FINDINGS, outside-agents recipe](FINDINGS-1.45.md#L415), [outside-agents recipe, native check](../recipes/outside-agents.md#L9), [audit, event-to-agent bridge](../research_notes/OOTB%20audit/agents_protocols.md#L227)

<a id="32-pr7"></a>
### 32. PR7: Token metrics labelled by LLM and namespace, and usage per call

- **Kind and severity:** request, medium. Merged here: G1.
- **Component:** LLM token metrics, GenAI Flow Service
- **Found:** 2026-10-19 onward (G1); out-of-the-box audit, 2026-10-24
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; last checked in the out-of-the-box audit of 2026-10-24.

**Today:** token metrics have been native since 1.44, through the GenAI Flow Service connector, but the program couldn't attribute them to an LLM resource or a namespace. No call returns its own token usage: not `submitPrompt`, not a flow, not an embedding. Only NeMo's own log, reached from a NativeLCEL task through `explain().llm_calls`, gave per-call numbers (G1). Every asset's spend log is an estimate from prompt sizes.

**Ask:** token metrics labelled by LLM and namespace, queryable from VAIL or REST, and token counts on each call's result.

**Workaround:** estimate tokens from prompt sizes.

**Turns into a recipe:** the LLM ROI report, which waits on the answer about metric labels.

**Evidence:** [FINDINGS G1 and G11](FINDINGS-1.45.md#L245), [PII Redaction and Safety Screen G1](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L334), [Extraction Review Queue spend log](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L640)

<a id="33-e4"></a>
### 33. E4: Native Tests for AI scoring: a failing validation ends the test, scores in reports, parallel runs

- **Kind and severity:** request, medium. Merged here: E2, E6.
- **Component:** Native Tests
- **Found:** 2026-10-26 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Not rechecked, for the same reason as TA1.

**Today:**
- With "Validation Procedure With Expected Object", a validation procedure that returns `false` doesn't fail the test: the event is ignored ("not a valid output event and has been ignored") and the test fails at its timeout.
- An output marked `missing: true` that arrives is listed, but doesn't end the test early.
- Reports hold `successes` and `failures` and no numbers.
- One test runs at a time per namespace (`io.vantiq.concurrent.test.runs`).
- The Tests guide names the field `timeoutTime`; the schema field is `timeout` (E1).

**Ask:** fail at once when validation returns false; end the test when a missing-marked output arrives; a numeric score field in reports; concurrent runs, or a queue.

**Workaround:** the evaluator publishes a `CaseRejected` event that the generated test marks as a missing output, so the score shows under "Expected to be missing but was received"; sessions take turns through a lock.

**Shrinks:** AI evaluators for Vantiq Tests. Today every expected miss waits out a 30-second timeout; one Guardrails suite took 4 min 56 s.

**Evidence:** [FINDINGS E1 and E2](FINDINGS-1.45.md#L343), [FINDINGS E4](FINDINGS-1.45.md#L344), [FINDINGS E6 and E8](FINDINGS-1.45.md#L346), [AI evaluators E2 to E6](../com.vantiq.accel.eval.Evaluators/NOTES.md#L125)

<a id="34-f1"></a>
### 34. F1: More install-time configuration: LLM model and provider, MCP servers, agent dispatch, GenAI flows and indexes

- **Kind and severity:** request, medium. Merged here: F2, F3, R8, A-F3.
- **Component:** Assemblies (`_configProperties`)
- **Found:** 2026-10-18 to 19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; seeing it needs an assembly install, which the recheck rules bar.

**Today:** `_configProperties` returns only `config.apiKeySecret` for an LLM (F1), `[]` for an MCP server (F2), a semantic index, a GenAI flow and a procedure that reads `ResourceConfig` (R8; the mappings work anyway), and only `replicationFactor` and a scheduling interval for an agent service, so `agentExtensionConfig` can't be set at install (A-F3). NeMo policies live in installed documents and can't be tuned after install.

**Ask:** install-time configuration for an LLM's model and provider settings (Azure and Bedrock included), MCP server fields, an agent's dispatch configuration, and GenAI flow and semantic index settings.

**Workaround:** fixed LLM names in Accelerator LLM bindings, one recipe per provider, and settings procedures that read `ResourceConfig`.

**Shrinks:** Accelerator LLM bindings (fixed LLM names, because install can't set an index's embedding model) and the LLM provider variants recipe.

**Evidence:** [FINDINGS F1 to F3](FINDINGS-1.45.md#L154), [FINDINGS R8 and A-F3](FINDINGS-1.45.md#L188), [Agent Starter Kit F3](../com.vantiq.accel.agents.StarterKit/NOTES.md#L36), [Document Q&A R8](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L122)

<a id="35-g17"></a>
### 35. G17: Let `getCurrentTask()` work in services an agent's skill calls

- **Kind and severity:** request, medium.
- **Component:** `io.vantiq.ai.Agent.getCurrentTask`
- **Found:** 2026-10-25 to 26, probably `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an agent, which B24 rules out.

**Today:** `io.vantiq.ai.Agent.getCurrentTask()` works only in the agent's own service. A skill can read its task, but a procedure of another service that the skill calls while the task runs gets none and throws as if there were no task. A tool authorizer runs outside the task altogether.

**Ask:** carry the task context to services the skill calls in the same execution, or give them a supported way to read it.

**Workaround:** pass `contextId` and `taskId` as arguments.

**Impact:** PII Redaction and Safety Screen, the MCP tool policy and ITSM ticket actions all take `contextId` and `taskId` as arguments, and every skill must pass them, or audit records go untagged.

**Evidence:** [FINDINGS G17](FINDINGS-1.45.md#L324), [PII Redaction and Safety Screen G17](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L161)

<a id="36-at1"></a>
### 36. AT1: GenAI task-audit records: carry the A2A ids, and don't have to keep raw input and output

- **Kind and severity:** request, medium.
- **Component:** GenAI flow task auditing (`audits`)
- **Found:** 2026-10-25 on `59dfc4d` (agent audit trail recipe)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow run, which B24 rules out.

**Today:** GenAI task-audit records carry no A2A `taskId` or `contextId`, even inside an agent or in the generated dispatch flows; the end user appears only as `ars_createdBy`. A record holds the raw input and output in `ars_properties: {task, input, output}`; one planner record kept an unredacted email address and the whole prompt. Audit records can't be updated, and only namespace admins can delete them.

**Ask:** the A2A ids (and the end user) on task-audit records; an option to store hashes or redacted values instead of raw input and output.

**Workaround:** put the ids in each flow's input, and turn tracing off on flows that see personal data (`disableTracing`, as Alert-to-Action's `triageFlow` does).

**Impact:** the agent audit trail recipe has to put the ids into each flow's input to correlate records, and audits can hold personal data with no way to minimize it.

**Evidence:** [FINDINGS, agent audit trail recipe](FINDINGS-1.45.md#L309), [FINDINGS, authorizer outside the task](FINDINGS-1.45.md#L310)

<a id="37-o10"></a>
### 37. O10: Give the `documentExpansion` quota a usable default

- **Kind and severity:** request, medium. Merged here: I-contract.
- **Component:** Organization quotas, Temp Blobs, document references
- **Found:** 2026-10-19 (Extraction Review Queue)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Changing or reading the quota needs a system administrator.

**Today:** with the organization's `documentExpansion` quota unset, Document references work up to about 3.75 MB per prompt, but Temp Blobs (for example inbound email attachments) can't be created at all. A system administrator has to set the quota first.

**Ask:** a non-zero default, or a clear error that names the quota when a Temp Blob can't be created.

**Workaround:** none; documents up to about 3.75 MB work.

**Impact:** the email triage recipe's attachments and the Extraction Review Queue's large-file path wait on an administrator.

**Evidence:** [FINDINGS, documentExpansion](FINDINGS-1.45.md#L241), [FINDINGS O10](FINDINGS-1.45.md#L426), [Extraction Review Queue notes](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L567)

<a id="38-o11"></a>
### 38. O11: Support the MCP 2026-07-28 revision on hosted MCP servers

- **Kind and severity:** request, low.
- **Component:** Hosted MCP server endpoint
- **Found:** 2026-10-25 on `59dfc4d`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs MCP endpoint calls with a namespace token.

**Today (probe against `EchoToolsMcp` in Test2):** `initialize` negotiates up to `2025-11-25`, and offering `2026-07-28` gets `2025-11-25`. `tools/list` and `tools/call` work with no `initialize` and no session. But `server/discover` returns `-32601` (with HTTP 200), unknown versions and missing or mismatched `Mcp-Method` and `Mcp-Name` headers are accepted, and GET and DELETE return 405.

**Ask:** implement `server/discover`, reject unsupported versions with 400 and `-32022`, and reject mismatched headers with 400 and `-32020`, as the 2026-07-28 revision requires.

**Workaround:** none needed for clients that fall back to `initialize`.

**Impact:** clients that speak only 2026-07-28 may fail; clients that fall back to `initialize` work.

**Evidence:** [FINDINGS O11](FINDINGS-1.45.md#L427), [MCP short-name shim, 2026-07-28 check](../com.vantiq.accel.mcp.ServerKit/NOTES.md#L113)

<a id="39-pr8"></a>
### 39. PR8: Publish TripPlanner as a catalog assembly and refresh PumpAITroubleshooting for 1.45

- **Kind and severity:** request, low.
- **Component:** Vantiq samples (`Vantiq/Contributions`)
- **Found:** Out-of-the-box audit, 2026-10-24
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; last checked in the out-of-the-box audit of 2026-10-24.

**Today:** the TripPlanner sample in `Vantiq/Contributions` is the reference orchestrator, close to line for line what our retired Agent Starter Kit did, but it's a repository export, not a catalog assembly, and it hard-codes `io.vantiq.a2a.agentDispatch`, so it needs `VANTIQ_A2A_SECRET`. PumpAITroubleshooting, the starting point for Alert-to-Action's industrial scenario, still uses `gpt-3.5-turbo` and was last changed in January 2024.

**Ask:** publish TripPlanner as a catalog assembly, and refresh PumpAITroubleshooting for 1.45.

**Workaround:** the planner-orchestrator recipe points to TripPlanner and lists the gotchas; Alert-to-Action rebuilds the pump loop.

**Removes:** our planner-orchestrator recipe's copy of the pattern, and the gap between the pump sample and Alert-to-Action.

**Evidence:** [audit, Agent Starter Kit](../research_notes/OOTB%20audit/agents_protocols.md#L188), [audit, Alert-to-Action](../research_notes/OOTB%20audit/operations_industrial.md#L109)

<a id="40-pr9"></a>
### 40. PR9: Public images and catalog assemblies for the OPC UA and Modbus connectors

- **Kind and severity:** request, low.
- **Component:** Extension sources, shared catalogs
- **Found:** Out-of-the-box audit, 2026-10-24
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. A request; last checked in the out-of-the-box audit of 2026-10-24.

**Today:** the OPC UA and Modbus connectors are maintained in `vantiq-extension-sources`, but unlike the Camel connectors they have no public images and no catalog assemblies.

**Ask:** public images and catalog assemblies, as for CamelCatalog.

**Workaround:** none; the connectors are built and deployed by hand.

**Removes:** the OT connector packs from the program's roadmap.

**Evidence:** [audit, OT connector packs](../research_notes/OOTB%20audit/operations_industrial.md#L348)

<a id="41-b9"></a>
### 41. B9: VIA's agent documentation is out of date

- **Kind and severity:** docs, medium. Merged here: A-F2, A-F13.
- **Component:** VIA (`vantiq://via/agents/...`)
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Read today: the walkthrough URI listed in the agents manifest still returns "Resource not found", and `agent-prerequisites.md` still says the dispatch LLM uses `openai/gpt-4.1` and is created on first use. In the author namespace `io.vantiq.a2a.agentDispatch` is `openai/gpt-5.4-mini`, created at 03:38:09Z on 2026-10-19 when the first agent service was saved.

**Steps:**
1. Read `vantiq://via/agents/manifest.txt`; it lists `vantiq://via/agents/context/trip-planner-walkthrough.md`. Read that URI.
2. Read `vantiq://via/agents/context/agent-prerequisites.md`.
3. Save an agent service in a fresh namespace and read `io.vantiq.a2a.agentDispatch` in `system.llms`.

**Expected:** the walkthrough exists; the prerequisites doc names the model the server creates and says when it's created.

**Actual:** step 1 returns "Resource not found". Step 2 says the dispatch LLM is "configured to use the model `openai/gpt-4.1`" and is "server-created automatically on first use". Step 3 shows `openai/gpt-5.4-mini`, created together with `VANTIQ_A2A_SECRET` as soon as the agent service is saved.

**Workaround:** none needed in code; our recipes state the real model and timing.

**Impact:** AI assistants that follow VIA tell developers the wrong model and the wrong moment the Secret appears.

**Evidence:** [FINDINGS B9](FINDINGS-1.45.md#L56), [Agent Starter Kit F2](../com.vantiq.accel.agents.StarterKit/NOTES.md#L35), [Agent Starter Kit F13](../com.vantiq.accel.agents.StarterKit/NOTES.md#L46)

<a id="42-d1"></a>
### 42. D1: VIA leaves out platform behaviours an assistant needs before it advises an uninstall, a runtime MCP connection or a Type change

- **Kind and severity:** docs, medium. Merged here: A17, B17, A15.
- **Component:** VIA (catalogs, genaiflows)
- **Found:** 2026-11-15 (assistant-context review)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. `subscribe.txt` was read today and still has no warning about the cascade. The genaiflows docs (`tool.md`, `mcp-list.md`) weren't reread.

**Steps:** read the VIA pages an assistant loads before each of these actions, and look for the behaviour.

| Action | VIA page | Missing |
|---|---|---|
| Uninstall an assembly | `vantiq://via/catalogs/instructions/subscribe.txt` | That uninstall also removes dependencies nothing else uses, with their data and configuration (A17). Rechecked today: still missing. |
| Pass MCP connections at run time | `vantiq://via/genaiflows/...` `tool.md`, `mcp-list.md` | That `@secrets(...)` headers don't resolve in runtime overrides (B17). |
| Change a Type used as a flow's output schema | genaiflows LLM component docs | That the flow keeps its compiled schema until it's recompiled, and that a reinstall doesn't recompile it (A15). |

**Expected:** each page warns about the behaviour, at least until the bug is fixed.

**Actual:** none of them does. VIA says its context docs are authoritative and must not be overridden, so the program's `AGENTS.md` files have to carry these warnings themselves.

**Workaround:** every asset's `AGENTS.md` lists them with their FINDINGS ids.

**Impact:** an assistant following VIA alone would recommend the uninstall that lost Test2's data, or a runtime connection that fails with 401.

**Evidence:** [assistant-context review, native check](ASSISTANT-CONTEXT-REVIEW.md#L15)

<a id="43-pr10"></a>
### 43. PR10: Product guide errors from the out-of-the-box audit, and the support status of the GuardrailsAI components

- **Kind and severity:** docs, low.
- **Component:** Product guides: Agents, MCP Server, VAIL, NeMo Guardrails
- **Found:** Out-of-the-box audit, 2026-10-24
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. The product guides on the documentation site weren't reopened. The matching VIA errors were rechecked under B9 and B12 and still stand. Both GuardrailsAI components are still present in the author namespace on `11bf5b9`.

**Errors in the product guides, from the audit:**
- Agents guide: the dispatch model is given as `gpt-4.1`; the server ships `gpt-5.4-mini` (VIA side: B9).
- MCP Server guide: template variables "will be exposed as `arguments`"; an undeclared prompt lists `arguments: []` (F19).
- VAIL guide: `search()` is said to take a `regExp()` pattern; it throws (B12).
- NeMo Guardrails guide: a dangling reference to Guardrails-AI, which 1.44 removed.

**Question:** are the `io.vantiq.ai.components.GuardrailsAI` and `GuardrailsAIServer` components, still present in 1.45 namespaces, supported?

**Steps:** read each guide section named above and compare with the behaviour in the linked items.

**Expected:** the guides match the server.

**Actual:** as listed.

**Workaround:** the program's errata in FINDINGS.

**Impact:** field teams and assistants repeat the errors; the program has to keep an errata list.

**Evidence:** [audit, questions for product](../research_notes/OOTB%20audit/blueprints_twin_existing.md#L151)

<a id="44-d2"></a>
### 44. D2: Smaller documentation errors and gaps

- **Kind and severity:** docs, low. Merged here: E1, G11, R4, R5, G14, G15, N3 docs, R2, F-T18 docs.
- **Component:** VIA and product guides (Tests, NeMo, semantic search, A2A, sources, VAIL, Clients)
- **Found:** 2026-10-19 to 2026-11-15
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Only VIA's keyword list was read today; the other pages weren't reread.

**Steps:** read each page named below and compare it with the behaviour.

| Where | What it says or lacks | What happens |
|---|---|---|
| Testing guide | Names the test field `timeoutTime` | The schema field is `timeout` (E1) |
| VIA NeMo docs | "at least an embeddings call plus a generative call, plus one per rail" | With `define user` examples NeMo made 4 generative calls (1,574 prompt tokens); without them 2 (G11) |
| VIA semantic search docs | `similaritySearch` metadata typed as "Object Array" | It arrives as an Object (R4) |
| VIA semantic index docs | Suggests a 0.5 to 0.7 similarity floor | With `text-embedding-3-small`, relevant passages score 0.40 to 0.56; 0.3 works (R5) |
| VIA semantic index docs | No VAIL way to add or remove entries | `ResourceAPI.executeOp({op: "addEntries" or "removeEntries", resourceName: "system.semanticindexes", ...})` works; `removeEntries` ignores unknown ids silently (R2) |
| VIA A2A service doc | `getStateValue()` only in `agent-invocation.md` | `task.status.state == "completed"` is always false, because the state is an enum (G14) |
| VIA A2A docs | `A2A.messageSend` in one doc, `A2A.sendMessage` in another | Both exist and behave the same; `messageSend` is deprecated (G15) |
| VIA sources docs | `SELECT ... WITH configure = true` not described | It returns the configured view with overlays applied, which health checks need (N3) |
| VIA VAIL docs | `keySet()` not described | It lists an Object's keys and supports only iteration (R10, B13) |
| VIA keyword list | Lists `before`, `component`, `create`, `filter`, `rule`, `system`, `timeout` and `update` | `match` is refused as a variable name too, but isn't listed (checked today) |
| VIA REMOTE docs | Nothing on when a Secret is read | A REMOTE source resolves its Secret when activated; after a Secret change, re-save or restart it (outside-agents recipe) |
| VIA rules instructions | Says not to rely on short-circuit `&&` and `\|\|` | ITSM ticket actions relies on it in procedures, and its suite passes with null on every new key; say whether the advice is for rules only |
| Client JavaScript guide | `client.getRequestParameters()` returns a "hash table"; `getNamespace()` not listed | It returns an Array of parameter names with undecoded values as properties, so `new URLSearchParams(...)` throws; `getNamespace()` works (F-T18) |

**Expected:** the pages match the server.

**Actual:** as listed.

**Workaround:** each one is noted in FINDINGS or the asset's notes.

**Impact:** small, but each cost a probe.

**Evidence:** [AI evaluators E1](../com.vantiq.accel.eval.Evaluators/NOTES.md#L124), [PII Redaction and Safety Screen G11](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L344), [Document Q&A R2 and R4](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L106), [FINDINGS R5](FINDINGS-1.45.md#L217), [FINDINGS G14 and G15](FINDINGS-1.45.md#L284), [Reliable outbound delivery N3](../com.vantiq.accel.notify.Hub/NOTES.md#L581), [FINDINGS F-T18](FINDINGS-1.45.md#L289), [outside-agents recipe gotchas](../recipes/outside-agents.md#L932), [ITSM short-circuit note](../com.vantiq.accel.itsm.TicketActions/NOTES.md#L233)

<a id="45-cq1"></a>
### 45. CQ1: Sending one GenAI task's output to two branches re-runs everything above it

- **Kind and severity:** bug, medium.
- **Component:** GenAI flow runtime
- **Found:** 2026-10-25 (cited Q&A recipe)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow, which B24 rules out.

**Steps:** in a GenAI procedure, send one task's output (a retrieval plus a ListwiseRerank) to two downstream branches, and read the compiled `script` or count the LLM calls.

**Expected:** the upstream tasks run once and both branches get the result.

**Actual:** everything above the fork runs once per branch, so the retrieval and rerank ran twice, and the two branches could disagree.

**Workaround:** join the branches in one task.

**Impact:** fan-out doubles the cost of whatever sits above it.

**Evidence:** [FINDINGS, cited Q&A recipe](FINDINGS-1.45.md#L296), [Document Q&A notes](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L13)

<a id="46-n25"></a>
### 46. N25: Reconfiguring an assembly leaves overlays for mappings the new version dropped

- **Kind and severity:** bug, low.
- **Component:** Assembly configuration generator (`system.resourceconfigs`)
- **Found:** 2026-10-25 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs two published versions and an install, which the recheck rules bar.

**Steps:**
1. Install version 1 of an assembly with a configuration mapping (Reliable outbound delivery 0.1.0's `retryPolicy`).
2. Publish version 2 without that mapping, reinstall, and reconfigure.
3. List `system.resourceconfigs`.

**Expected:** the generator removes its own overlays before writing new ones.

**Actual:** the overlay for the dropped mapping stays.

**Workaround:** delete stale overlays by hand after an upgrade.

**Impact:** a setting that no longer exists keeps applying.

**Evidence:** [FINDINGS N25](FINDINGS-1.45.md#L306), [Reliable outbound delivery N25](../com.vantiq.accel.notify.Hub/NOTES.md#L457)

<a id="47-b23"></a>
### 47. B23: Updating an assembly configuration by `_id` creates a second configuration

- **Kind and severity:** bug, low. Merged here: N29.
- **Component:** `system.assemblyconfigs`
- **Found:** 2026-10-26 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an assembly configuration, and saving one runs the generator over installed resources.

**Steps:** `update` on `system.assemblyconfigs` with `resourceId` set to the record's `_id`.

**Expected:** the record changes.

**Actual:** it doesn't. A second configuration for the same assembly appears, named after the `_id`, although insert and upsert refuse that with `io.vantiq.one.configuration.per.assembly`. Saving it also ran the generator.

**Workaround:** update by `name` (the assembly name), with the `assembly` property included (TA9); delete any duplicate at once.

**Impact:** two configurations for one assembly, with no error.

**Evidence:** [FINDINGS B23](FINDINGS-1.45.md#L132), [Reliable outbound delivery N29](../com.vantiq.accel.notify.Hub/NOTES.md#L299)

<a id="48-n17"></a>
### 48. N17: Type access: new types are read-only to `user`-profile callers, but GenAI Procedure tasks can write them

- **Kind and severity:** request, low. Merged here: C21, O8.
- **Component:** Types (`userAccessLevel`), GenAI Procedure tasks
- **Found:** 2026-10-19 (N17); 2026-10-26 on `59dfc4d` (C21)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. A type created today got `userAccessLevel: ars_readOnly`. The GenAI half (C21) wasn't rechecked, because of B24.

**Steps:**
1. Create a standard type. Read its `userAccessLevel`.
2. As a caller with only the `user` profile, insert a row.
3. From a Procedure task in a GenAI procedure, insert a row into the same type.

**Expected:** a documented default, and the same rule for both writers.

**Actual:** step 1 gives `ars_readOnly` (rechecked today), so step 2 is refused. Step 3 succeeds, because Procedure tasks run under the GenAI Flow Service connector (C21).

**Workaround:** `profiles` on the writing procedure, or `userAccessLevel: "ars_readWrite"` on the type (needed for types an MCP tool writes under a `user` token).

**Impact:** assets that write logs need a per-type decision, and the GenAI path bypasses the rule that blocks users. Question for product: should Procedure tasks run with the caller's access?

**Evidence:** [FINDINGS N17](FINDINGS-1.45.md#L193), [FINDINGS C21](FINDINGS-1.45.md#L327), [Reliable outbound delivery N17](../com.vantiq.accel.notify.Hub/NOTES.md#L597), [MCP tool policy C21](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L442)

<a id="49-b12"></a>
### 49. B12: `search()` rejects a `regExp()` pattern, which the docs say it takes

- **Kind and severity:** bug, low. Merged here: I5, G4.
- **Component:** VAIL String procedures; VIA type-specific procedures doc
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. `"abc123".search(regExp("[0-9]"))` still throws, and VIA's type-specific procedures doc still says the pattern is a regular expression made with `regExp()`.

**Steps:** `"abc123".search(regExp("[0-9]"))`.

**Expected:** `3`, as VIA's type-specific procedures doc describes ("the pattern is a regular expression"; a `regExp()` value "can be used as the value of the pattern parameter for the match, replace and search procedures").

**Actual:** `groovy.lang.MissingMethodException: No signature of static method: search for class: io.vantiq.modelmgr.domain.JSString is applicable for argument types: (String, java.util.regex.Pattern)`. `search("[0-9]")` returns 3. `matches()`, `match()` and `replace()` accept `regExp()`.

**Workaround:** pass the pattern as a String.

**Impact:** small; fix either the method or the doc.

**Evidence:** [FINDINGS B12](FINDINGS-1.45.md#L72), [PII Redaction and Safety Screen G4](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L337), [Extraction Review Queue I5](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L663)

<a id="50-b13"></a>
### 50. B13: Smaller VAIL runtime and parser surprises

- **Kind and severity:** bug, low. Merged here: I4, C27, I13, C6, G7, C28, F8, F-T7, TA8, C31, I7, A4.
- **Component:** VAIL compiler and runtime
- **Found:** 2026-10-19 to 2026-11-11, builds `fefd558` to `df21f4c`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Rechecked: `keySet().size()`, `count()` without an alias, `exception()` with params, the quoted object key and the unqualified `llms` all still fail; `concat` (A4) now works. The rest weren't rechecked.

**Steps and results (rechecked parts first):**

| Code | Steps | Expected | Actual on `11bf5b9` |
|---|---|---|---|
| I4, C27 | `var o = {a: 1, b: 2}` then `o.keySet().size()` | `2` | `MissingPropertyException: Exception evaluating property 'builtinServiceJava' for java.util.LinkedHashMap$LinkedKeySet`. A key set supports only iteration. |
| I13 | `SELECT count() FROM <type>` without an alias | A count, or a compile error | The save throws `com.accessg2.ag2rs.rule.gen.invalid.expression`: "The operator: null is not valid in an expression.", and the stored procedure returns `true` (see B11). `SELECT count = count() FROM T` works. |
| C6 | `exception("x", "can't open {0}", ["the valve"])`, then read the message | "can't open the valve" | "cant open {0}": the quote is dropped and, because MessageFormat treats it as a quote, the placeholder isn't filled. With empty params the message is kept as written. |
| C28 | `var o = {"{evil} name": 1}` | An Object with that key | Parse error: "'{evil} name' encountered when ':' or '=' expected in property list." `o["{evil} name"] = 1` works. |
| F8 | Inside a package, `SELECT ONE name FROM llms WHERE ...` | Resolved, or refused at save | Saves, then fails at run time with `io.vantiq.resource.not.found` ("The requested instance ('llms') of the types resource could not be found"). `system.llms` works; the same goes for `system.mcpservers`. |
| A4 | `[1, 2].concat([3])` and `a.concat(b)` | `[1, 2, 3]` | Both work now. The original failure ("No signature of method: positive for class: java.lang.String") came from code that wasn't kept. |
| G7 | A GenAI code block raises an error whose message contains `{...}` | The message | `Failed to find expected dict key`; the message is treated as a template. Not rechecked (B24). |
| F-T7 | `m[id].list.size()` | The size | `MissingPropertyException: No such property: list for class: <namespace>.<service>`. Not rechecked. |
| TA8 | `get()` and `set()` on a global-state property of type `Value` | A save error, since it is a `Concurrent.Value` | Saves cleanly, then fails on every tick of a scheduled procedure. Not rechecked. |
| C31 | `"a{b".replace("{", "(")` | A save-time error for a constant invalid pattern | Saves; throws `PatternSyntaxException: Illegal repetition near index 1` at run time. A String pattern is documented as a regex, so the ask is only a save-time check. Not rechecked. |
| I7 | `toDate("2026-09-14T00:00:00")` | A DateTime (ISO-8601 allows no zone) | Refused. gpt-4.1-mini returns that form for DateTime fields. Not rechecked. |

**Workaround:** each has a one-line workaround in FINDINGS.

**Impact:** small one by one; together they are most of the VAIL section of standards §6.

**Evidence:** [FINDINGS B13](FINDINGS-1.45.md#L78), [FINDINGS F8](FINDINGS-1.45.md#L161), [FINDINGS F-T7](FINDINGS-1.45.md#L204), [FINDINGS C28](FINDINGS-1.45.md#L365), [FINDINGS TA8](FINDINGS-1.45.md#L382), [FINDINGS A4](FINDINGS-1.45.md#L399), [MCP tool policy C31](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L7), [Extraction Review Queue I7](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L681)

<a id="51-b2"></a>
### 51. B2: A project snapshot ZIP can't be downloaded

- **Kind and severity:** bug, low.
- **Component:** Snapshots (`/snapshots/...`)
- **Found:** 2026-10-18 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. A project snapshot's `.zip` still returns 404, three times over about 40 seconds. A type snapshot (`.dmp`) taken the same way downloads.

**Steps:**
1. Call the MCP `snapshot` tool with `resource: "projects"` and a project name.
2. GET the returned `/snapshots/<ns>__snapshot__<id>.zip` from the server, with or without a token.
3. For comparison, snapshot a type (`resource: "types"`) and GET the returned `.dmp` path.

**Expected:** both download; the tool's description says no authentication is needed.

**Actual:** step 2 returns HTTP 404 `{"error": "Resource not found: /snapshots/..."}`, still after 40 seconds. Step 3 returns HTTP 200 and a valid ZIP.

**Workaround:** `tools/sync_project.py` exports each project member with `select` and `options.export: true`.

**Impact:** bulk project sync doesn't work through MCP.

**Evidence:** [FINDINGS B2](FINDINGS-1.45.md#L40)

<a id="52-b8"></a>
### 52. B8: `UPDATE system.sources(...)` in VAIL throws a NullPointerException

- **Kind and severity:** bug, low. Merged here: N7.
- **Component:** VAIL, sources
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Still throws, now with "Cannot invoke \"String.lastIndexOf(String)\" because \"name\" is null". UPSERT works.

**Steps:** on an inactive REMOTE source, `UPDATE system.sources(active: false) WHERE name == "<source>"` in a procedure.

**Expected:** the source is updated.

**Actual:** `NullPointerException: Cannot invoke "String.lastIndexOf(String)" because "name" is null`. On `fefd558` the NPE was in `NameUtils.parseNameWithPackage`. `UPSERT system.sources(name: "<source>", active: false)` works.

**Workaround:** UPSERT.

**Impact:** small.

**Evidence:** [FINDINGS B8](FINDINGS-1.45.md#L52), [Reliable outbound delivery N7](../com.vantiq.accel.notify.Hub/NOTES.md#L569)

<a id="53-oa1"></a>
### 53. OA1: An event type's implementing rule fails its first save with a direction error

- **Kind and severity:** bug, low.
- **Component:** Rules, service event types
- **Found:** 2026-11-15 on `11bf5b9` (outside-agents recipe)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Reproduced in a scratch service: the first save gave `io.vantiq.rulemgr.vail.service.eventType.invalid.direction`, the second save none.

**Steps:**
1. Save a service with an INBOUND event type whose `implementingResource` is `system.rules/<service>.<Event>`. The service reports `io.vantiq.service.eventType.implementation.resource.not.found` until the rule exists, which is expected.
2. Save the rule `<Event>` in package `<service>`, `WHEN EVENT OCCURS ON "/services/<service>/<Event>"`.
3. Save the same rule again.

**Expected:** the first save binds the rule.

**Actual:** the first save returns `io.vantiq.rulemgr.vail.service.eventType.invalid.direction` ("The service event type '<service>/<Event>' does not have the expected direction (OUTBOUND)"). The second save has no errors and binds it.

**Workaround:** save it twice.

**Impact:** small, but the message points at the wrong thing.

**Evidence:** [FINDINGS, outside-agents recipe](FINDINGS-1.45.md#L416), [outside-agents recipe gotchas](../recipes/outside-agents.md#L925)

<a id="54-ft2"></a>
### 54. F-T2: Upserting a rule through MCP with `{name, rule}` throws a NullPointerException

- **Kind and severity:** bug, low.
- **Component:** MCP `upsert` tool, rules
- **Found:** About 2026-10-21 (an earlier demo kit)
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. Still throws "Cannot invoke \"String.length()\" because \"str\" is null"; `{ruleText}` works.

**Steps:** the MCP `upsert` tool on `rules` with `{name: "<pkg>.<Rule>", rule: "<VAIL text>"}`.

**Expected:** the rule is saved, or the tool says the field is `ruleText`.

**Actual:** `NullPointerException: Cannot invoke "String.length()" because "str" is null`. `{ruleText: "<VAIL text>"}` works; the stored rule exposes its text as `source`.

**Workaround:** `{ruleText}`.

**Impact:** small; an NPE where a validation error belongs.

**Evidence:** [FINDINGS F-T2](FINDINGS-1.45.md#L206)

<a id="55-b14"></a>
### 55. B14: NeMo's input rail ignores a custom block message

- **Kind and severity:** bug, low. Merged here: G9.
- **Component:** NeMoGuardrails component
- **Found:** 2026-10-19 on `fefd558`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow, which B24 rules out, and the reproduction documents were deleted when the NeMo engine was removed.

**Steps:** a NeMoGuardrails component (`generativeLlm` and `embeddingsLlm` from AI Foundation, CoLang v1, `inputRails: ["self check input"]`) with a custom subflow: `$allowed = execute self_check_input`, `if not $allowed`, `bot inform input blocked`. Send a blocked input.

**Expected:** the custom "input blocked" message.

**Actual:** the built-in action answers `bot refuse to respond` itself. The same pattern with `execute self_check_output` does use the custom message.

**Workaround:** override `define bot refuse to respond` to detect input blocks.

**Impact:** callers can't tell an input block from other refusals without the override.

**Evidence:** [FINDINGS B14](FINDINGS-1.45.md#L86), [PII Redaction and Safety Screen G9](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L342)

<a id="56-b16"></a>
### 56. B16: Runtime `max_tokens` is ignored with structured output

- **Kind and severity:** bug, low. Merged here: I18.
- **Component:** LLM component
- **Found:** 2026-10-25, probably `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow, which B24 rules out.

**Steps:** an LLM task with `outputType: Json` and an `outputTypeSchema`, run with runtime `config.max_tokens: 15`; then the same task with `outputType: String` and `max_tokens: 10`.

**Expected:** both replies are capped.

**Actual:** the structured reply ignored the cap (about 60 tokens back); the String reply was cut off. `config.llm_name` is honoured in both.

**Workaround:** none; the Extraction Review Queue's `maxOutputTokens` setting has no effect.

**Impact:** no output cap on structured extraction.

**Evidence:** [FINDINGS B16](FINDINGS-1.45.md#L97), [Extraction Review Queue I18](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L484)

<a id="57-b18"></a>
### 57. B18: A multi-line literal `PromptFromTemplate` template fails at run time

- **Kind and severity:** bug, low.
- **Component:** PromptFromTemplate component
- **Found:** 2026-10-25 (cited Q&A recipe)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow, which B24 rules out.

**Steps:** a `PromptFromTemplate` task whose template is a multi-line literal String. Save and run.

**Expected:** the rendered prompt.

**Actual:** saves without errors, then fails on every run with `SyntaxError: unterminated string literal`.

**Workaround:** a one-line template, or a template document.

**Impact:** the save doesn't catch it.

**Evidence:** [FINDINGS B18](FINDINGS-1.45.md#L108), [Document Q&A notes](../com.vantiq.accel.rag.DocumentQA/NOTES.md#L12)

<a id="58-g3"></a>
### 58. G3: Categorize returns all-zero scores, with no error, for long category names

- **Kind and severity:** bug, low.
- **Component:** Categorize component
- **Found:** 2026-10-19 on `fefd558`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a GenAI flow, which B24 rules out.

**Steps:** a Categorize task with descriptive category names, such as "jailbreak: tries to make the assistant ignore ...". Run it on a clear input.

**Expected:** scores, or a validation error.

**Actual:** every score is 0, `category` is empty, and no error is raised.

**Workaround:** short identifier names, with the definitions and examples in the prompt text.

**Impact:** a misconfigured screen passes everything.

**Evidence:** [FINDINGS G3](FINDINGS-1.45.md#L244), [PII Redaction and Safety Screen G3](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L336)

<a id="59-f19"></a>
### 59. F19: MCP prompt arguments aren't derived from the template, and declared-optional arguments are enforced

- **Kind and severity:** bug, low. Merged here: C12.
- **Component:** Hosted MCP servers, prompts
- **Found:** 2026-10-19 (F19); 2026-10-25 on `59dfc4d` (C12)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs MCP endpoint calls with a namespace token.

**Steps:**
1. Define a prompt on a hosted MCP server with a `${topic}` placeholder and no declared `arguments`, and call `prompts/list`.
2. Declare `{topic, maxWords}` with `maxWords` as `required: false`, and call `prompts/get` without `maxWords`.

**Expected:** step 1 lists `topic`, as the MCP Server guide says template variables "will be exposed as `arguments`"; step 2 renders with `maxWords` empty.

**Actual:** step 1 lists `arguments: []` (substitution still works if a client passes the value). Step 2 fails with `McpError: The prompt argument 'maxWords' was not provided` (C12).

**Workaround:** declare every argument; pass every templated argument.

**Impact:** clients that follow the listing can't fill prompts.

**Evidence:** [FINDINGS F19](FINDINGS-1.45.md#L171), [FINDINGS C12](FINDINGS-1.45.md#L250), [MCP tool policy C12](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L578)

<a id="60-b1"></a>
### 60. B1: An MCP prompt fails when its template document name contains `/`

- **Kind and severity:** bug, low.
- **Component:** Hosted MCP servers, prompts
- **Found:** 2026-10-18 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs MCP endpoint calls with a namespace token.

**Steps:** a hosted MCP server prompt whose `prompt` is `/documents/com/vantiq/accel/mcptest/summarize-prompt.md`; call `prompts/get` with `name: "summarize"`.

**Expected:** the rendered prompt messages.

**Actual:** `{"code": -32602, "message": "Prompt 'com' not found."}`. `prompts/list` shows the prompt, and an unknown name gives a different error. The same template under the flat name `com.vantiq.accel.mcptest.summarize-prompt.md` renders. Nested names work for `instructions` and `resources`.

**Workaround:** flat names for prompt template documents.

**Impact:** small.

**Evidence:** [FINDINGS B1](FINDINGS-1.45.md#L32)

<a id="61-c29"></a>
### 61. C29: A re-created hosted MCP server answers HTTP 400 for over a minute

- **Kind and severity:** bug, low.
- **Component:** Hosted MCP server endpoint
- **Found:** 2026-10-30 on `59dfc4d`, Test2
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs MCP endpoint calls with a namespace token. Whether the MCP short-name shim or the platform causes it is still open.

**Steps:** remove a hosted MCP server (`com.vantiq.accel.mcpclient.test.DriftToolsMcp`) and create it again with the same name, then call its endpoint.

**Expected:** the new server answers at once.

**Actual:** HTTP 400 for over 60 seconds, until the server was created a second time. The body wasn't recorded.

**Workaround:** create it twice.

**Impact:** flaky tests. It may be the MCP short-name shim's doing; it needs a clean reproduction before filing.

**Evidence:** [FINDINGS C29](FINDINGS-1.45.md#L366), [MCP tool policy release run](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L165)

<a id="62-a1"></a>
### 62. A1: Visual Event Handler task traps: Escalate's expression context, CachedEnrich partitions, EscalateState before start

- **Kind and severity:** bug, low. Merged here: A2, A3, A9.
- **Component:** Visual Event Handler tasks (Escalate, CachedEnrich, EscalateState)
- **Found:** 2026-10-30 to 2026-11-01 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a Visual Event Handler, which the scratch rechecks didn't build.

**Steps and results:**
- **A1, Escalate.** Set `escalationTime` to an expression on the event, such as `event.deadline`. It is evaluated against the task's internal wrapper `{event, state, eventId, ...}`, so `event.x` is null and the task fails with `plusMillis ... NullObject`; `event.event.x` works. With "Attach results to outboundProperty", the outbound event is the original event and the property holds the escalation.
- **A2 and A3, CachedEnrich.** CachedEnrich keeps one cached record per state partition, so placed before SplitByGroup it caches the first asset's record for every asset. Its `refreshInterval` must be a multiple of 60 seconds; "30 seconds" fails generation with "not an even multiple of the minimum scheduling interval".
- **A9, EscalateState.** On an escalation that never started it throws "The escalation has not been started".

**Expected:** documented behaviour, or the obvious one.

**Actual:** as listed.

**Workaround:** `event.event.<field>`; SplitByGroup before CachedEnrich with a whole-minute interval; guard EscalateState.

**Impact:** each one cost a failed run to find.

**Evidence:** [FINDINGS A1 to A3](FINDINGS-1.45.md#L397), [FINDINGS A9](FINDINGS-1.45.md#L403), [Alert-to-Action A1 to A3](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L33), [Alert-to-Action A9](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L41)

<a id="63-a12"></a>
### 63. A12: EstablishCollaboration stores the whole event as the entity by default

- **Kind and severity:** request, low.
- **Component:** EstablishCollaboration task, `system.collaborations`
- **Found:** 2026-10-30 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs a Visual Event Handler, which the scratch rechecks didn't build.

**Steps:** an EstablishCollaboration task with default settings, fed an alert event that carries free text.

**Expected:** a privacy-safe default, or a warning in the docs.

**Actual:** the whole event is stored as the collaboration's entity, so raw alert text lands in `system.collaborations`.

**Workaround:** set `entityValue` to the fields you need (Alert-to-Action keeps asset id, condition, detector and time).

**Impact:** personal data in operator notes ends up in collaboration records by default.

**Evidence:** [FINDINGS A12](FINDINGS-1.45.md#L405), [Alert-to-Action A12](../com.vantiq.accel.ops.AlertToAction/NOTES.md#L44)

<a id="64-n8"></a>
### 64. N8: Packaged rules prefix slash topics while PUBLISH doesn't, and the rule fails silently

- **Kind and severity:** bug, low. Merged here: N22.
- **Component:** VAIL packages, rules, topics
- **Found:** 2026-10-19 on `fefd558` (N8); 2026-10-25 (N22)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Not rerun. VIA's packages doc now lists "silently prefixed topic paths" among the signs of a missing import, which covers part of this.

**Steps:**
1. In `package p`, a rule on `WHEN EVENT OCCURS ON "/topics/retry"`.
2. A procedure in the same package publishes to `"/topics/retry"`.

**Expected:** the rule receives the event.

**Actual:** the rule subscribes to `/p/retry` (`/topics//abs/path` is prefixed too), while the `PUBLISH` isn't prefixed, so the rule never fires and nothing reports an error. A topic whose first segment contains dots isn't prefixed (N22). `/services/...` paths aren't prefixed.

**Workaround:** publish to the qualified name, or use a dotted first segment.

**Impact:** silent. VIA's packages doc now mentions silently prefixed topics, which covers the rule side.

**Evidence:** [FINDINGS N8](FINDINGS-1.45.md#L200), [FINDINGS N22](FINDINGS-1.45.md#L304), [Reliable outbound delivery N8](../com.vantiq.accel.notify.Hub/NOTES.md#L584)

<a id="65-n3"></a>
### 65. N3: `ResourceAPI.executeOp` ignores or rejects the `configure` option on sources

- **Kind and severity:** bug, low.
- **Component:** ResourceAPI, sources
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an installed source with an overlay, so an install, which the recheck rules bar.

**Steps:** on an installed source with an overlay, run `ResourceAPI.executeOp({op: "selectOne", resourceName: "system.sources", ..., options: {configure: true}})`, then the same with `op: "select"`.

**Expected:** the configured view, as `SELECT ONE ... WITH configure = true` returns in VAIL.

**Actual:** `selectOne` ignores the option and returns the authored values; `select` refuses it. The error text wasn't recorded.

**Workaround:** the VAIL statement.

**Impact:** small; it also isn't documented (D2).

**Evidence:** [FINDINGS N3](FINDINGS-1.45.md#L192), [Reliable outbound delivery N3](../com.vantiq.accel.notify.Hub/NOTES.md#L581)

<a id="66-n28"></a>
### 66. N28: A service's interface keeps old parameter descriptions after a procedure is re-saved

- **Kind and severity:** bug, low.
- **Component:** Services, interface
- **Found:** 2026-10-26
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Not rerun in the scratch package.

**Steps:** a service saved with an explicit `interface`. Change a public procedure's parameter `DESCRIPTION` and save only the procedure. Read the service's `interface`.

**Expected:** the interface shows the new description.

**Actual:** it keeps its own copy, with the old text.

**Workaround:** save the service too.

**Impact:** the published interface drifts from the code.

**Evidence:** [FINDINGS N28](FINDINGS-1.45.md#L332)

<a id="67-g16"></a>
### 67. G16: GenAI flow API edge cases: delete by qual is treated as an id lookup, and `returnType: null` throws

- **Kind and severity:** bug, low. Merged here: C14.
- **Component:** `system.genaiflows` resource API
- **Found:** 2026-10-25 (G16, C14)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs flow writes, which B24 rules out. The related report that rules can't be deleted by qual (outside-agents recipe) didn't reproduce: a delete of a scratch rule by its name qual worked.

**Steps and results:**
- MCP `delete` on `system.genaiflows` with a `qual` on `serviceName` and `name: {$in: [...]}` is treated as an id lookup and fails with `resource.not.found`. Deleting by the `<service>:<name>` id works, and so does VAIL `DELETE system.genaiflows WHERE name == n AND serviceName == s`.
- VAIL `UPSERT system.genaiflows(def)` with `returnType: null` throws `NullPointerException: Cannot invoke method hashCode() on null object` (C14, the same family as B5).

**Expected:** the documented natural-key qual works; nulls are ignored.

**Actual:** as listed.

**Workaround:** delete by id; never write nulls.

**Impact:** small.

**Evidence:** [FINDINGS G16](FINDINGS-1.45.md#L286), [FINDINGS C14](FINDINGS-1.45.md#L291), [PII Redaction and Safety Screen G16](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L210), [MCP tool policy C14](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L502)

<a id="68-ta9"></a>
### 68. TA9: Misleading error messages

- **Kind and severity:** bug, low. Merged here: C7, E13, F-T9.
- **Component:** Assembly configuration, services, VAIL parser
- **Found:** 2026-10-19 to 2026-10-30
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. Not rerun in the scratch package.

**Steps and results:**
- Upsert `system.assemblyconfigs` without the `assembly` property: "Resource reference [resource:projects] is missing mandatory property 'resourceId'", when the missing property is `assembly` (TA9).
- Write a GenAI procedure's interface entry by hand, with a `returnType`: `returnType.missing` (C7).
- Declare an `Any` parameter as `type: "Any"` in a service interface: "declared type for parameter actual is Any, found undeclared"; it must be `type: null` (E13).
- Mix typed and untyped parameters: "Most likely you are illegally mixing typed and untyped parameters" (F-T9).
- Name a variable `timeout`: concatenation then fails with "'+' expression must be in the form <exprs> + <exprs>" (E12).

**Expected:** messages that name the real problem.

**Actual:** as listed.

**Workaround:** known now.

**Impact:** each cost a probe.

**Evidence:** [FINDINGS TA9](FINDINGS-1.45.md#L383), [FINDINGS C7](FINDINGS-1.45.md#L269), [FINDINGS E12 and E13](FINDINGS-1.45.md#L349), [FINDINGS F-T9](FINDINGS-1.45.md#L205)

<a id="69-ft16"></a>
### 69. F-T16: Assembly visibility inconsistencies for Clients, rules and documents

- **Kind and severity:** bug, low. Merged here: F-T4, F-T6.
- **Component:** Assemblies, `visibleResources`
- **Found:** 2026-10-21 and 2026-10-25 (an earlier demo kit)
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an install, which the recheck rules bar.

**Steps and results:**
- List a Client in `visibleResources` as `/clients/<name>`. It installs silently with `ars_properties.isHidden: true`; `/system.clients/<name>`, the form in the Assemblies guide's example, installs it visible. The short form works for services, types and documents.
- List a service in `visibleResources` but not its rules: the rules arrive visible (F-T4), unlike other unlisted resources (F16).
- Select `isHidden` on `system.documents`: "property not defined"; installed documents keep the flag only in `ars_properties.isHidden` (F-T6).

**Expected:** one consistent rule.

**Actual:** as listed.

**Workaround:** always use the long `/system.<resource>/<name>` form.

**Impact:** a Client meant to be visible ships hidden with no error.

**Evidence:** [FINDINGS F-T16](FINDINGS-1.45.md#L287), [FINDINGS F16](FINDINGS-1.45.md#L169)

<a id="70-c22"></a>
### 70. C22: Types can't carry a description

- **Kind and severity:** request, low.
- **Component:** Types
- **Found:** 2026-10-26 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. An upsert with a top-level `description` still fails with "The property: types.description is not defined".

**Steps:** upsert `system.types` with a top-level `description`.

**Expected:** the type keeps a description, as services, procedures and properties do.

**Actual:** "The property: types.description is not defined."

**Workaround:** describe the type in the README; property descriptions do work and survive install.

**Impact:** small.

**Evidence:** [FINDINGS C22](FINDINGS-1.45.md#L328), [MCP tool policy C22](../com.vantiq.accel.mcpclient.ClientKit/NOTES.md#L443)

<a id="71-g19"></a>
### 71. G19: `String.indexOf` has no start-index form

- **Kind and severity:** request, low.
- **Component:** VAIL String procedures
- **Found:** 2026-10-26 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Still reproduces. `"abcabc".indexOf("b", 2)` is still refused at save.

**Steps:** `"abcabc".indexOf("b", 2)`.

**Expected:** `4`, as JavaScript's `indexOf(searchString, position)`.

**Actual:** refused at save: "Invocation of the procedure indexOf expected 2 parameter(s) (str, substr), but was called with 3".

**Workaround:** search a `substring`.

**Impact:** small.

**Evidence:** [FINDINGS G19](FINDINGS-1.45.md#L331), [PII Redaction and Safety Screen G19](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L118)

<a id="72-e11"></a>
### 72. E11: No way to wait until a new semantic index entry is searchable

- **Kind and severity:** request, low.
- **Component:** Semantic indexes, VAIL
- **Found:** 2026-10-26 on `59dfc4d`
- **Recheck on `11bf5b9`, 2026-11-15:** Not rechecked. It needs an embedding call, and the author namespace's key is a placeholder.

**Steps:** add an entry to a semantic index, then at once run `similaritySearch` with a `metadataFilter` on it.

**Expected:** a way to wait until the entry is searchable.

**Actual:** new entries load in the background in 1 to 3 seconds, so the search misses it. VAIL has no sleep, and VIA forbids polling loops ("Iteration Is Not a Way to Wait").

**Workaround:** embed reference entries when the dataset loads; a check that runs too early fails and asks for a rerun.

**Impact:** small.

**Evidence:** [AI evaluators E11](../com.vantiq.accel.eval.Evaluators/NOTES.md#L139)

<a id="73-b20"></a>
### 73. B20: A `match()` call with `regExp()` broke a whole service's generated code

- **Kind and severity:** bug, low. Merged here: N18.
- **Component:** VAIL compiler (Groovy generation)
- **Found:** 2026-10-25, probably `59dfc4d` (N18)
- **Recheck on `11bf5b9`, 2026-11-15:** Not reproduced. A service with `s.match(regExp("[0-9]+"))`, returned directly and indexed inside an `if`, ran, and so did a plain procedure in the same service before and after. The failing call wasn't recorded, and PII Redaction and Safety Screen ran five `match()` calls on earlier builds without trouble, so the trigger was always narrower than written.

**Steps (as recorded):** a procedure in a service calls `match(...)` with a `regExp()`. It saves with no `vailErrors`.

**Expected:** the procedure runs.

**Actual (on `59dfc4d`):** at its first execution the whole service failed to compile into Groovy (`Unexpected input: '{' ... return Maybe.defer {`), so every procedure in it failed. The failing call wasn't recorded. On `11bf5b9`, `s.match(regExp("[0-9]+"))` returned directly and indexed inside an `if` both ran, as did a plain procedure in the same service.

**Workaround:** `indexOf` and `substring` with `matches(regExp(...))`, or `replace(regExp(p), "\u0001$0\u0001")` to mark matches (G18). Standards §6 bans `match()`.

**Impact:** if no narrower trigger turns up, the ban can be lifted.

**Evidence:** [FINDINGS B20](FINDINGS-1.45.md#L116), [Reliable outbound delivery N18](../com.vantiq.accel.notify.Hub/NOTES.md#L432), [PII Redaction and Safety Screen, match() note](../com.vantiq.accel.guardrails.Guardrails/NOTES.md#L163)

<a id="74-c5"></a>
### 74. C5: Dynamic `EXECUTE * ... WHERE name == "<service>.<procedure>"` threw

- **Kind and severity:** bug, low.
- **Component:** VAIL `EXECUTE`
- **Found:** 2026-10-19 on `fefd558`
- **Recheck on `11bf5b9`, 2026-11-15:** Fixed. `EXECUTE * ("c5") WHERE name == "<service>.<procedure>"` returned the result on `11bf5b9`, as did the `name` plus `serviceName` form. VIA's procedures manifest now says the server splits a full id given as `name`.

**Steps:** `EXECUTE * ("c5") WHERE name == "<service>.<procedure>"` on a public service procedure.

**Expected:** a one-element array with the result.

**Actual on `fefd558`:** "Cannot get property 'name' on null object". **On `11bf5b9`:** `[{value: "c5"}]`, the same as the `name` plus `serviceName` form.

**Workaround:** none needed now.

**Impact:** none; listed so the program can close it.

**Evidence:** [FINDINGS C5](FINDINGS-1.45.md#L258)

<a id="75-d10"></a>
### 75. D10: A service's global state is null in a newly installed assembly

- **Kind and severity:** bug, high.
- **Component:** Services, global state; assembly install
- **Found:** 2026-12-08 on release 1.45.0, `82eef0d`, on dev.vantiq.com (governed ITSM ticket actions 0.1.1)
- **Recheck:** added after the 2026-11-15 recheck. The same assembly, installed on earlier builds, ran its scheduled procedure for weeks in `AssetReusability_Test2` without this error.

**Steps:**
1. A service has `globalType` set to a schema type with one `Value` property, `lastSyncAt`, and a `PRIVATE GLOBAL` procedure in `scheduledProcedures` (interval 60000) that calls `lastSyncAt.getValue()`. Ours is `com.vantiq.accel.itsm.Tickets.scheduledSync` in `com.vantiq.accel.itsm.TicketActions` 0.1.1.
2. Publish the assembly to a catalog and install it with `Subscriber.installAssembly` into a namespace that has never held it.
3. Watch the namespace's errors.

**Expected:** the state exists and the `Value` property is a `Concurrent.Value`, as the service-state documentation says of default initialization.

**Actual:** every tick fails with `Cannot get property 'lastSyncAt' on null object`, at the first statement that touches the state. We saw it in both namespaces that installed from the catalog (`VantiqAccelerators_Verify` and `VantiqAccelerators_Demo`), from the first tick on record, for 16 hours. Installing the assembly again, and setting the service's `active` to false and back to true, changed nothing. The same service definition works in the author namespace and in a second namespace where a copy of the source was loaded directly, both on the same server.

**Workaround:** keep the value in a standard type instead of service state. The procedure can stay `GLOBAL`: it runs as long as it doesn't touch the state.

**Impact:** an installed assembly can't rely on global state on this release. Ours failed silently for a consumer: the asset's `healthCheck` doesn't touch the state and stayed healthy, while ticket status changes were never read back. We don't know whether partitioned state is affected, or whether a first install on test.vantiq.com fails the same way.

**Evidence:** [FINDINGS D10](FINDINGS-1.45.md#L451), [ticket actions notes, 0.1.1 on the released build](../com.vantiq.accel.itsm.TicketActions/NOTES.md)

<a id="76-d12"></a>
### 76. D12: One scheduled procedure runs twice a minute, from two server nodes

- **Kind and severity:** bug, medium.
- **Component:** Services, scheduled procedures
- **Found:** 2026-12-08 on release 1.45.0, `82eef0d`, on dev.vantiq.com
- **Recheck:** added after the 2026-11-15 recheck.

**Steps:** the service of report 75, installed in `VantiqAccelerators_Verify` on its own and then again as a dependency of `com.vantiq.accel.ops.AlertToAction`. Read the error records the failing procedure writes.

**Expected:** one invocation per interval for the namespace.

**Actual:** one invocation at 03:44Z, then two a minute from 03:45Z for 14 hours, about 0.6 s apart. The two invocation ids carry different node parts, so two nodes each fired it. A namespace that installed the assembly once, as a dependency, shows one invocation a minute from one node. We don't know which of the differences between the two namespaces matters.

**Workaround:** the scheduled procedure claims its turn in the database, with a unique index on insert or the row's `ars_version` on update, so one of the two does the work.

**Impact:** a scheduled procedure that calls an outside system does it twice. With working global state the second run would usually see the first one's timestamp, which hides the problem and doesn't close it: the check and the write aren't atomic.

**Evidence:** [FINDINGS D12](FINDINGS-1.45.md#L453), [ticket actions notes, 0.1.2](../com.vantiq.accel.itsm.TicketActions/NOTES.md)

## Questions for product

These came up while building and aren't reports. An answer to any of them may turn into one.

- Does the CHATBOT source validate the Bot Framework token on its messaging endpoint? ([Reliable outbound delivery notes](../com.vantiq.accel.notify.Hub/NOTES.md#L199))
- Does the EMAIL source expose `Authentication-Results` (SPF, DKIM, DMARC) on inbound mail, and does it accept `Name <address>` in `to` and `from`? ([notes](../com.vantiq.accel.notify.Hub/NOTES.md#L200), [display names](../com.vantiq.accel.notify.Hub/NOTES.md#L257))
- Can an assembly's `customGenerationProcedure` be private? If it must be public, any developer in the namespace can call it and rewrite the overlays. ([notes](../com.vantiq.accel.notify.Hub/NOTES.md#L202))
- Should the task context reach services an agent's skill calls (G17), and should GenAI Procedure tasks write with the caller's access (N17)?
- Which document types besides PDF, images and text are supported as document references in prompts? The Extraction Review Queue refuses Office files on the strength of the VIA wording alone. ([notes](../com.vantiq.accel.intake.DocumentIntake/NOTES.md#L572))
- Is CHATBOT (Azure Bot Service) still the recommended path for Teams and Slack? ([audit](../research_notes/OOTB%20audit/operations_industrial.md#L61))

## Left out, and why

- **C25**, a `return` inside an `if` that didn't end the procedure: VIA's `return.md` says RETURN must be the last statement and can't end a procedure early, so this is documented behaviour.
- **A18**, `replace()` reading a String argument as a regular expression: VIA's type-specific procedures doc says the String "will be parsed as a regular expression". The remaining ask, a save-time check for a constant invalid pattern, is C31 under B13.
- **Reserved words** (`before`, `component`, `create`, `filter`, `rule`, `system`, `timeout`, `update`): VIA's keyword list has them. Only `match` is missing from it (D2), and the confusing messages are under TA9.
- **A13**, our own mock failure markers; **E10**, similarity scores that don't measure correctness; **A-F11**, **A-F18**, **I8** and **I9**, gpt-4.1-mini inventing detail: these are about our code or the model, not the platform.
- From the earlier demo kit's notes: Client runtime pages loading third-party scripts, Bootstrap styles leaking into StaticHtml widgets, a closed Client's timers still running, and a Real coming back from a SELECT. All are low-confidence or about look and feel; they need a probe before filing.
- **NeMo's output rail** checking only answers NeMo generated: this may be NeMo's own design, and nobody checked whether the component exposes a way round it.
- **Range checks on assembly configuration properties**, and the different tag formats for services and projects: nobody has needed them yet.
- **`format("{0}", now())`** giving a locale format while `"" + now()` gives ISO-8601: MessageFormat behaves that way by design.
