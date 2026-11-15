# Agent Starter Kit: build notes

> **2026-10-25: retired.** Removed from the catalog and uninstalled from Test2 at the user's request; see [RETIRED.md](RETIRED.md) and the recipe [`recipes/planner-agent-starter.md`](../recipes/planner-agent-starter.md).

Assembly `com.vantiq.accel.agents.StarterKit` v0.1.0, package `com.vantiq.accel.agents`. Built 2026-10-19 (UTC) on test.vantiq.com 1.45.0-SNAPSHOT. These notes are for the coordinator to merge into the shared docs.

## Status

| Item | Status |
|---|---|
| All resources compile (no `vailErrors`) | Done in Test |
| Every procedure run | Done. The work-item skills, `listAgents` and `healthCheck` were run directly in Test. `planRequest` and `handleRequest` ran in Test2, where the key is set (the Test key is still the `UNSET` placeholder). The private helpers `taskContext` and `normalizePriority` run inside the skills. |
| Configuration (`system.assemblyconfigs` in Test) | Done. Two overlays (`handleRequest`, `healthCheck`). A probe value `accel-probe` showed up in `healthCheck.discovery.tag`, then I restored `accel-agent`. |
| Published to `AssetReusability_Catalog`, installed in Test2 (under the lock) | Done. First install at 03:47 (lock 03:46:51 to 03:48). Fixes were republished and reinstalled at 03:56:32 to 04:02:50 under the lock. Final catalog entry: version 7. |
| `StarterKit.healthCheck()` in Test2 | `healthy: true`, LLM included, on the final install (04:02:45) |
| A2A end to end in Test2 | Done. TemplateAgent: create with priority; create without priority, then `input-required`, then the reply "Low"; close by title (dispatch chained list and complete). Orchestrator: 5 requests, all `completed`; the last one on the final version. `handleRequest` called directly: one plan, chained steps. Test work items deleted afterwards. |
| ServerKit exposure | Done in Test2: `exposeService` with `procedures`, then `tools/list`, `tools/call`, `removeServer` |
| Folder synced with `tools/sync_project.py` | Done (re-synced after the last change) |

## Decisions

- **Dispatch LLM:** both agents set `agentExtensionConfig: {"https://vantiq.com/agents/requestDispatch": {"llm": "com.vantiq.accel.ai.Generative"}}`. With it, AI Foundation's single key covers dispatch, planning and the final answer, and `VANTIQ_A2A_SECRET` is never used. Proof is under F1.
- **Tagging scheme:** delegate agents are tagged `accel-agent` (the `agentTag` default) and the orchestrator is tagged `accel-orchestrator`, so it never discovers itself. Tags are an array on the service (`ars_properties.tags`), unlike the project's newline-separated `#tag` string.
- **Domain state:** a persisted type (`WorkItem`) uses the A2A `contextId` (the discussion id) as a foreign key. This is the "discussion id as a foreign key" pattern from the VIA agent-state doc. I chose it over in-memory collaboration state because it survives restarts and is the easiest pattern to copy.
- **No `dependentAssemblies`.** Standards §5 asks for it, but installing an assembly that declares it may reinstall AI Foundation in Test2 without its configuration, and I'm not allowed to modify other assemblies there. O1 stays open. Suggestion: the coordinator tests `dependentAssemblies` in a scratch consumer namespace, or with Foundation's owner present, then adds it in 0.1.x.
- **Orchestrator dispatch:** `algorithm: "tools"` as well as the Foundation LLM. Its single skill does its own planning, so the default planner adds nothing but cost.
- **Direct `handleRequest`:** outside an A2A task it passes a fresh `contextId` to `executePlan` (F15). This is the deterministic path for compound requests (F14), and the one to expose as an MCP tool.
- **Version:** I kept 0.1.0 and republished it six times while fixing things found in testing (catalog entry version 7, each publish with a changeLog). Only Test2 has installed it.

## Findings for FINDINGS-1.45.md

| # | Finding | Evidence |
|---|---|---|
| F1 | **`agentExtensionConfig.requestDispatch.llm` works at runtime and survives install.** The generated `a2a_dispatchPlan` and `a2a_dispatchSkill` flows still name `io.vantiq.a2a.agentDispatch` in their static config; the override is applied when the agent runs. | Control test in Test (no key set): with the override, dispatch failed with OpenAI 401 "Incorrect API key provided: UNSET" (the Foundation Secret's placeholder). With the block cleared to `{}`, the same message failed with "Missing credentials ..." (the empty `VANTIQ_A2A_SECRET`). In Test2 the installed agents keep the block and dispatch successfully on the Foundation key. |
| F2 | **`io.vantiq.a2a.agentDispatch` is `openai/gpt-5.4-mini`, not `openai/gpt-4.1`** as the VIA prerequisites doc and standards §5 say. It and `VANTIQ_A2A_SECRET` are created as soon as an agent service is **saved** (or installed), not on first dispatch. | `system.llms` in Test: created 03:38:09, the moment the first agent service was saved. The same LLM appeared in Test2 after install. |
| F3 | The agent service's install-time configurable properties are only `replicationFactor` and `scheduledProcedures.ActiveCollabsWriteAll.interval`. `agentExtensionConfig` can't be configured at install. | `GET .../services/<agent>/_configProperties` in Test2 |
| F4 | On install, the server **regenerates** each agent's `<Agent>.PartitionedState` type, its `a2a_dispatchPlan` and `a2a_dispatchSkill` flows, and the generated interface entries (`discussions*`, `ActiveCollabs*`). Don't list them in the assembly. The export form of the service already omits the generated interface entries. | Test2 inventory after install |
| F5 | **GenAI procedures in assemblies:** list only `/system.genaiflows/<service>:<name>`. The bridge procedure is regenerated on install (`Orchestrator.planRequest` ran in Test2). A genaiflow upsert fails with `io.vantiq.aimanager.component.service.not.found` until its service exists, so save the service shell first. `sync_project.py` handles `<service>:<name>` refs. | |
| F6 | `PromptFromTemplate` reads a document with a nested name (`com/vantiq/accel/agents/StarterKit/planner-prompt.md`). B1 affects MCP prompts only. The installed copy is hidden and the flow still reads it. | `planRequest` in Test2 |
| F7 | The default dispatcher's plan format is a ReWOO JSON array `[{plan, evidence: {name: "#E1", tool, input}}]`, turned into `networkx.node_link_data` (`nodes` with `id/desc/tool/input`, plus `edges`). Plan variables are `#E<n>`. `executePlan` runs nodes with no edge between them **in parallel**, so ordering must be encoded by mentioning an earlier variable. | `a2a_dispatchPlan` flow source, and the orchestrator test |
| F8 | `requestUserInput` through `a2aSendMessage`: the task returns `input-required` with the question as `status.message`. A reply with the same `taskId` resumes the skill, and `requestUserInput` returns the reply (its `toString()` contains the user's text). `contextId` carries across turns without the discussion extension. | Template agent turns 2 and 3 |
| F9 | `getCurrentTask()` works from a PRIVATE helper procedure called by the skill (`TemplateAgent.taskContext`). It throws outside A2A (direct `execute`, MCP `tools/call`), so it must be wrapped in try/catch. | |
| F10 | The default `planning` dispatcher chains skills inside one agent. "The TLS certificate one is done, please close it" ran `listWorkItems` and then `completeWorkItem`. | Template agent turn 4 |
| F11 | Invented `details` values came from the orchestrator's dispatcher (test 1: "...with a clear description to ensure security compliance") and once from the planner (see F18). Mitigations: "never make details up" in the parameter description and a concrete example in the planner prompt. The final runs were clean. | `system.logs` plan entries |
| F12 | VAIL: `match` is a reserved word (`illegal variable name 'match'`). Inside a `package`, an unqualified system service such as `Utils.stripSystemProperties` resolves to `<package>.Utils` and fails to compile. | |
| F13 | VIA resource `vantiq://via/agents/context/trip-planner-walkthrough.md` is listed in the agents manifest but returns "Resource not found". | |
| F14 | **An agent's own dispatcher splits a compound message into parallel calls of the same skill.** "Log X, then tell me which items are open" became two concurrent `Orchestrator.handleRequest` calls ("Create ..." and "List ..."). It happened with the default `planning` algorithm, with `tools`, and with a skill description saying "call exactly once, never split". The parts race (one run's list missed the new item). Model: gpt-4.1-mini. gpt-5.4-mini (the default dispatcher) is untested because `VANTIQ_A2A_SECRET` is empty. | `system.logs` entries `Orchestrator: plan for ...` at 03:57:26, 03:58:33 and 03:59:32 |
| F15 | `io.vantiq.ai.Agent.executePlan` called outside an A2A task (a direct `execute`) fails with `io.vantiq.validation.value.required ... executePlan.contextId`. Passing a `contextId` works. Inside a task pass null, because per the docs a non-null `contextId` routes user input through the legacy `<Agent>.a2a_requestUserInput` bridge. | `handleRequest` executed directly in Test2, before and after the fix |
| F16 | Installed resources are read-only in the consumer: an upsert fails with `io.vantiq.installed.resource.update`. Every fix must go through the author namespace, a republish and a reinstall. | Test2 |
| F17 | Reinstalling an assembly keeps the rows of its persisted types (`WorkItem` rows survived 6 reinstalls). | Test2 |
| F18 | gpt-4.1-mini planners add made-up detail ("with a description to ensure compliance") unless the prompt gives a concrete counter-example. An abstract "never add details" rule wasn't enough; adding a concrete example gave 3 clean plans out of 3. | `planRequest` runs at 04:01 |

## Suggested doc and standards changes

- Standards §5: change the agentDispatch model to `openai/gpt-5.4-mini` (F2) and add: "Agents in assets set `agentExtensionConfig.requestDispatch.llm` to `com.vantiq.accel.ai.Generative` so one key covers everything (F1). Tell consumers to fill in `VANTIQ_A2A_SECRET` only for agents that keep the default dispatcher."
- Standards §3 or §5: "Agent services: list the service and its skill procedures. Don't list generated `PartitionedState` types, `a2a_*` flows or generated procedures (F4). GenAI procedures: list the genaiflow, not the bridge procedure (F5)."
- Standards §2: agent discovery tags are an array in the service's `ars_properties.tags`. Suggested convention: `accel-agent` for delegates and `accel-orchestrator` for orchestrators.
- Standards §6: avoid naming variables `match`. Inside a package, qualify system services or avoid them (F12).
- Standards §5 (agents): an orchestrator should offer a direct entry point for compound requests (F14). Prompts for gpt-4.1-mini need concrete examples, not only rules (F18).
- Standards §9: fixes can't be applied to an installed copy (F16), so iterate in the author namespace and budget a republish and reinstall per fix.
- README index row: Agent Starter Kit v0.1.0, published and installed in Test2. `healthCheck` is healthy, and A2A was tested end to end for both agents.

## LLM usage (all `openai/gpt-4.1-mini` through `com.vantiq.accel.ai.Generative`, in Test2)

Calls in Test failed with 401 before reaching the model, so they cost nothing: 2 A2A sends (the override test and its control), 4 `healthCheck` runs and 1 `planRequest`.

| Time (UTC) | Test | Approx. LLM calls |
|---|---|---|
| 03:47:41 | `StarterKit.healthCheck` (through `Models.healthCheck`, `max_tokens` 5) | 1 |
| 03:48:15 | A2A TemplateAgent: create with high priority | 2 |
| 03:48:28 | A2A TemplateAgent: create without priority, `input-required` | 1 to 2 |
| 03:48:33 | A2A TemplateAgent: reply "Low", completed | 1 to 2 |
| 03:48:43 | A2A TemplateAgent: "close the TLS one" (list, then complete) | 2 to 3 |
| 03:49:00 | A2A Orchestrator: create and list (dispatch, plan, 2 delegate dispatches, solvers) | about 8 |
| 03:49:30 | `Orchestrator.planRequest` direct | 1 |

| 03:57:05 | `healthCheck` after the first reinstall | 1 |
| 03:57:20 | `planRequest` direct (checking the ordering edge) | 1 |
| 03:57:31 | A2A Orchestrator, compound request (split by its dispatcher) | about 9 |
| 03:58:38 | A2A Orchestrator with `tools` dispatch, compound request (still split) | about 8 |
| 03:59:38 | A2A Orchestrator with the stronger skill contract (still split) | about 8 |
| 04:00:44 | `Orchestrator.handleRequest` direct, compound request (one plan, chained) | about 6 |
| 04:01:10 | A2A Orchestrator, single request (regression check) | about 5 |
| 04:01:45 | `planRequest` direct, 3 runs (prompt example check) | 3 |
| 04:02:07 | A2A Orchestrator, single request, final version | about 5 |
| 04:02:45 | `healthCheck` on the final install | 1 |

Total is about 70 gpt-4.1-mini calls, an estimated $0.10 at most against the $1.50 budget. No calls used `io.vantiq.a2a.agentDispatch` (gpt-5.4-mini).

## Replacement recipe (2026-10-25)

The 2026-10-24 out-of-the-box audit found this kit already covered by native 1.45: the TripPlanner sample, VIA's MinimalAgent, and the Service Builder's agent test messages. Its replacement is the recipe [`recipes/planner-agent-starter.md`](../recipes/planner-agent-starter.md), "Planner agent starter on native agents". The kit itself is unchanged and still installed in Test2; retiring it is a separate decision.

- **What the recipe covers:**
  - A template agent with skills, Tasks, `requestUserInput` and domain state.
  - A TripPlanner-style planner with a GenAI procedure and `executePlan`.
  - A2A calls from VAIL, HTTP and MCP.
  - 1.45 test messages.
  - Every gotcha from this kit.
  - A migration table from the kit's agents and procedures.
- **Verification:** every step ran in Test2 on scratch copies (`com.vantiq.scratch.plannerrecipe`) with the real key. Everything was deleted afterwards and nothing was left behind. Spend was about 19 gpt-4.1-mini calls, roughly $0.03.
- **New findings,** for FINDINGS-1.45.md:
  - VAIL can't chain a method onto a procedure call: `requestUserInput(...).toString()` fails with "Chained expressions cannot be applied to a VAIL procedure invocation".
  - `executePlan` runs only inside an agent service. From a client it fails with `io.vantiq.service.required`; from a plain service, with `io.vantiq.service.not.agent`.
  - The A2A HTTP endpoint (`POST <card url>/message:send`) works from outside Vantiq. It needs `"kind"` on parts and `"role": "user"` even though the card advertises protocol 1.0. 1.0-style parts fail with HTTP 500 "Failed to decode".
