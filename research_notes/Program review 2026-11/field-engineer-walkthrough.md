# Field engineer walkthrough of the reusable assets library

Reviewed 2026-11-15, read-only. I played a Vantiq sales engineer who knows the platform, has never seen this repository and is short on time. I started from the root `README.md` and followed two situations: a utility demo due in three working days, and a paid four-week proof of concept with a discrete manufacturer that starts Monday.

Paths are relative to the repository root. Server facts come from `select` calls against `AssetReusability_Test2` on test.vantiq.com; nothing was run, saved or installed, and no model was called. Times are my estimates for a first-timer, not measurements.

## Verdict

The library has one thing a field engineer can use, Alert-to-Action with its field kit, and that kit is good. But today I can't give a customer-ready demo from it: the only server it runs on breaks the AI step (B24), there is no user interface of any kind, and nothing in the repository tells me how to get a namespace onto the catalog or who to ask. For the proof of concept it gives me a sound design and honest notes on the limits, and leaves the first live ServiceNow call, the first live approval, the data ingestion and the security sign-off for me to do in front of the customer.

## What I found on the server

- `whoami` reports build `1.45.0-SNAPSHOT`, commit `3aff8d0`, built 2026-11-13. The repository never mentions that commit. Its newest references are `11bf5b9` (`docs/FINDINGS-1.45.md:5`) and `df21f4c` (`README.md:11`). So the platform has moved again since anything here was checked, and whether B24 is still open on it isn't recorded.
- All nine assets are installed in Test2. The Alert-to-Action project description there ends "Version 0.2.0", while `README.md:19` and `asset.json:6` say 0.1.0.
- Test2 is not a demo namespace. Alert-to-Action's configuration is `{approver: "approver@example.com", escalationApprover: ..., technicians: [...]}` with no `demoMode`; the hub's is four channels inactive with no `testMode`; ITSM ticket actions is `{}`. `startDemo()` would throw `demoModeOff` there (`AlertToAction_startDemo.vail:14`).
- `com.vantiq.accel.ops.MonitoredAsset` is empty. The eight newest `Incident` rows are all from the release suite on 2026-11-02 (`RT-*` assets). There is nothing to show a customer by opening the namespace.
- `system.clients` in Test2 holds no Client that belongs to any of the nine assets.

## Situation 1: utility demo in three working days

The operations director wants faster response to equipment alarms and outages, with their own people in control. I need 30 minutes that look like their world.

| # | What I open or do | What happens | Time |
|---|---|---|---|
| 1 | Root `README.md` | 61 lines, 2,882 words. Line 3 says it's "for the enablement team". The asset table's Status cells are build logs: line 11 is 255 words, line 19 is 208. I search for "demo", "utility", "start here". "Demo" appears twice (lines 19 and 33). No industry is named anywhere in the three index files. Line 19 calls Alert-to-Action "the flagship solution accelerator and the first field kit" but doesn't link the kit. | 10 to 15 min |
| 2 | Click the folder link `com.vantiq.accel.ops.AlertToAction/` | No README at the folder root. I see `AGENTS.md` (for AI assistants, titled "0.2.0, not yet released"), `NOTES.md` (412 lines, 10,458 words of build log) and `asset.json`. The documents I need are six folders down, in `documents/com/vantiq/accel/ops/AlertToAction/`. | 5 min |
| 3 | Read `FIELD-KIT.md` (210 lines) | The best document in the repository: setup, an 8-minute script with a talk track per scene, customer questions, customization points with snippets, a symptom table. This is what I'd want every asset to have. | 15 to 20 min |
| 4 | Work out what the customer will see | `FIELD-KIT.md:24`: "Every call below can be run from the procedure's Execute dialog", and the event handler "installs hidden ... so the IDE doesn't list it". The approval request is a row in `MockOutbox` (`:54`). The approval is me running `demoDecide("P-101", "approve", "go ahead")` (`:66`). An operations director watches me type procedure arguments and read JSON. | 5 min to realize |
| 5 | Find somewhere to run it | The kit says "a namespace connected to the accelerator catalog" (`:9`) and nothing more. Test2 can't be used (above), and the README doesn't say so. Connecting my own namespace is in `standards/ASSET_STANDARDS.md:31-35`: someone inserts a bootstrap token into the catalog host's `system.tokens`. I don't have that right, and every `asset.json` has `"owner": null`. No contact appears anywhere. | 30 min to find out, then an hour to a day waiting on a person |
| 6 | OpenAI key | I bring my own (`FIELD-KIT.md:11`). No shared demo key, no word on who pays. | 10 min if I have one |
| 7 | Five installs in order, `healthCheck`, dry run (`FIELD-KIT.md:12-18`) | The kit says about 10 minutes. The field-kit template says to time it in a clean namespace (`standards/templates/field-kit/README.md:9`), but a clean-namespace install has never been done (`README.md:31`, `FINDINGS-1.45.md:435`). | 30 to 45 min |
| 8 | Run `startDemo()` | On today's server a fresh install compiles the GenAI flows with the import B24 breaks (`FINDINGS-1.45.md:149`). Every triage falls back to "needs a manual diagnosis", severity 3 (`AGENTS.md:77`). The kit doesn't mention B24 at all, and its symptom table sends me to the wrong place: "`triage.fallback: true` ... The model call failed ... check AI Foundation" (`FIELD-KIT.md:196`). `healthCheck` said healthy while the flow was broken (`FINDINGS-1.45.md:431`). My inference, not tested: the screen's classifier flows would break the same way in a fresh install, and with `failOpen: false` (`Guardrails README:40`) the approver's text would read "The AI triage and the operator note were withheld". | 1 to 2 hours lost before I find B24 in the root README's backlog (`:34`) |
| 9 | Make it look like a utility | Possible in data: `MonitoredAsset` rows for a transformer, my own manual through `addManual`, stop criteria through `addStopCriteria` (`FIELD-KIT.md:131-168`). Not possible: the prompt and its eight pump examples (`TriageAgent_buildPrompt.vail:16-32`), the category list `lubrication, bearing, cavitation, misalignment, seal ...` (`TriageAgent_checkResult.vail:93`), the reading fields `temperature, vibration, pressure, flowRate`, and `startDemo()`, which is hard-wired to pump P-101 in "Demo plant, building C" (`AlertToAction_startDemo.vail:20`). I'd write my own Event Generator and skip `startDemo`. Outages come in as an `Alert` from another system. The storm-restoration example is "An illustration, not a build" (`architectures/event-to-agent.md:536`), and the same file says another domain "means building your own loop" (`:645`). | 1 to 1.5 days |
| 10 | Show "their own people in control" | The real thing would be an approval on a phone in Teams or email. No live channel has ever been used (`README.md:17`). Teams needs an Azure Bot, which needs IT approval "and an answer from product first" (`docs/LIVE-TESTS.md:28`). Microsoft 365 mail doesn't work as shipped (`README.md:36`). And demo mode refuses to run unless the hub is in `testMode` (`FIELD-KIT.md:189`), so a real approval means leaving demo mode and losing `startDemo`, `demoDecide` and `demoCloseTicket`. | 0.5 to 1 day, on an untested path |
| 11 | Build a screen | Nothing to start from. A Client with asset tiles, an incident list and an approve button is 1.5 to 2 days from scratch. It doesn't fit beside steps 9 and 10. | 1.5 to 2 days |
| 12 | Rehearse | | 2 hours |

Where that leaves me after three days: if B24 is fixed and someone connects my namespace on day one, I have a relabelled pump or transformer demo driven from the IDE, with the approval simulated. If B24 isn't fixed, the agent says "needs a manual diagnosis" every time, and I'd demo something else.

## Situation 2: paid proof of concept, discrete manufacturer, starts Monday

Historian data over MQTT or OPC UA, ServiceNow, and a security team that reviews anything that calls a model.

| # | What I open or do | What happens | Time |
|---|---|---|---|
| 1 | Root `README.md`, looking for ServiceNow, MQTT, OPC UA, security | ServiceNow: line 18, "Not yet run against a live ServiceNow or Jira". Security: line 43, and `docs/SECURITY-REVIEWS.md`. MQTT and OPC UA: not in the README; line 32 says "OT and SAP connectors go to the connector maintainers". | 15 min |
| 2 | Ask where the proof of concept runs and who backs it | Every verification in every `asset.json` is on a `1.45.0-SNAPSHOT` build of test.vantiq.com. No asset has the "Verified on GA" badge (`badges: []`; the rule is `ASSET_STANDARDS.md:269`). All nine are at stage Validation with the label "Not listed", one stage before the "field catalog" (`ASSET_STANDARDS.md:247-248`). Owner and backup are null on all nine. Nothing says how to get the assets onto a customer's server. | 1 to 2 hours to learn the repository has no answer |
| 3 | Ingestion | Two sentences: build a VEH with an EventStream and a PublishToService task (`FIELD-KIT.md:163-164`). No template handler, no tag-to-reading mapping, no OPC UA setup. Detection covers temperature and vibration only (`AlertToAction README:291`); spindle load, cycle time, torque or reject rate mean my own detectors publishing `Alert`. | 2 to 4 days of the four weeks |
| 4 | ServiceNow | The ITSM asset's README is clear: field mapping (`:208-225`), an install example (`:102-108`), a `testMode` emulator. But `docs/LIVE-TESTS.md:3` says it plainly: "None has touched a real ServiceNow, Jira, mailbox, Slack, Teams ... the first customer to connect one is the first to find out what breaks." The emulator "doesn't check credentials, ServiceNow ACLs and business rules" (`TicketActions README:286`). `LIVE-TESTS.md` sections 4.1, 6.1 and 6.5 tell me how to try it on a developer instance, so I'd do that before Monday. | 0.5 day this week |
| 5 | The approval channel | A manufacturer on Microsoft 365 can't use email approvals as shipped (`README.md:36`: password IMAP is no longer accepted and the generator has no OAuth). Teams approvals need an Azure Bot in the customer's tenant, and the approver types `approve K7Q2XM`; card buttons with `Action.Execute` "never" reach Vantiq (`Hub README:245`, `:371`). Vantiq mobile approvals: "Use Vantiq's own Notify pattern" (`FIELD-KIT.md:124`), but the installed loop can't be edited, so that means my own loop. | Open risk in week 1 |
| 6 | The security team | Good raw material: "Privileges and data" and "Responsible AI" in the READMEs (`AlertToAction README:108-124`, `:221-243`), native audit records, redaction before the model. What I'd have to explain: every review is "ready for sign-off and unsigned" (`SECURITY-REVIEWS.md:3`); 12 medium findings are open; nothing was checked under a `user`-profile token (`:56`); Alert-to-Action's review describes 0.1.0 while the catalog holds a 0.2.0 candidate (`NOTES.md:405`, `:411`); names and postal addresses aren't redacted (`Guardrails README:326`); anyone who can execute procedures can close incidents and add manuals (`AGENTS.md:95`); the model is OpenAI unless I build my own copy of the LLM bindings with my own author namespace and catalog (`Foundation README:52`, `recipes/llm-provider-variants.md`). There is no single document I can hand over. | 1 day to assemble a pack |
| 7 | The evaluation | "Its AI evaluation does not pass" (`README.md:19`). Run 5 missed three of four thresholds (`AlertToAction README:270-277`), and it was tested only "on synthetic alerts and one synthetic manual" (`:243`). The method is solid and I'd reuse it with the customer's alarms, through the evaluators asset, in week 3. | Planning only |
| 8 | Fit to their equipment | Same fixed prompt, categories and summary as in situation 1. Changing them means forking the assembly, and nothing explains how. | Unknown |

## What a customer can see

Nothing but the IDE.

- No in-scope asset has a `clients` folder. The nine folders hold services, procedures, types, rules, sources, GenAI flows, documents and one collaboration type.
- `AlertToAction README:118`: "No REST paths, Clients or MCP servers."
- The demo is procedure Execute dialogs and JSON results (`FIELD-KIT.md:24`). The handler diagram can't be shown either, because it installs hidden, so the presenter keeps a text diagram from the README open beside the IDE.
- The approval request is a `text` field in `MockOutbox` (`FIELD-KIT.md:54`). The approval is a procedure call by the presenter (`:66`).
- No dashboard, no mobile view, no screenshots, no recording, no slides. The only images and PDFs in scope are four sample documents under the extraction asset.
- The field-kit template (`standards/templates/field-kit/`) doesn't ask for a screen, so the next kit will have the same gap.

## The fastest demo path

| Need | Detail | Evidence |
|---|---|---|
| Account | A login on test.vantiq.com and a namespace of my own. Not stated. | `FIELD-KIT.md:9` |
| Catalog connection | A bootstrap token inserted in the host namespace by someone with rights there, then `Broker.connect`. Not in the kit. | `ASSET_STANDARDS.md:31-35` |
| Key | One OpenAI API key, mine, in a Secret named `OpenAIKey` | `FIELD-KIT.md:11` |
| Installs, in order | LLM bindings with `{openAIKeySecret}`, the screen with `{}`, the hub with `{testMode: true}`, ITSM ticket actions with `{}`, Alert-to-Action with `{demoMode: true}` | `FIELD-KIT.md:12-16` |
| Check | `healthCheck()` with `demo.offline: true`, then `startDemo()`, 40 seconds, `listIncidents("open")` | `:17-18` |
| Model calls | Two to five per incident, about $0.003 | `architectures/event-to-agent.md:478` |
| Demo | `startDemo`, `getIncident`, query `MockOutbox`, `listIncidents`, `demoDecide`, `demoCloseTicket`, query `audits` | `FIELD-KIT.md:26-78` |

The kit says 10 minutes of setup and 8 of demo. For a first-timer with access handed over and a working platform, I'd plan 2 to 3 hours to the first clean dry run and a day to be ready to present the stock pump story.

## Making it look like another customer

| What | Can I change it? | How |
|---|---|---|
| Asset ids, names, sites, limits, dwell time | Yes | `MonitoredAsset` rows (`FIELD-KIT.md:135-143`) |
| Manuals | Yes | Upload a document, `addManual(name, class)` (`:168`). PDF, Markdown or text. |
| Stop rules | Yes | `addStopCriteria` with limits and regex patterns (`:147-158`) |
| Approver, technicians, escalation time | Yes, at install or per asset | `:170-175` |
| Simulated readings | Only by building my own generator | The shipped one is fixed to P-101 (`PumpSimulation.json`), and `startDemo()` writes the pump row itself |
| Reading fields | No | `temperature, vibration, pressure, flowRate` |
| Detected conditions | No: temperature and vibration | `AlertToAction README:291` |
| Triage prompt and examples | No | Eight pump examples (`TriageAgent_buildPrompt.vail:25-32`) |
| Diagnosis categories | No | `TriageAgent_checkResult.vail:93` |
| The "locked out" line on every recommendation | No | `TriageAgent_checkResult.vail:70` |
| Wording of the approver's message | No | `AlertToAction_compose.vail` |

So a customer's own pump, fan or motor is an afternoon. A transformer works if I treat top-oil temperature as `temperature`. A feeder outage, a CNC machine or a robot cell is an `Alert` from my own detection, triaged by a prompt that thinks in bearings and seals.

## Finding the right thing

- The README is a status report for the builders. It has no section for field engineers, no "start here", no use cases, and the kit isn't linked from it.
- Every asset has three names. The table says "Accelerator LLM bindings (formerly AI Foundation)" in folder `com.vantiq.accel.ai.Foundation`; "Reliable outbound delivery (formerly Notification Hub)" in `notify.Hub`; "MCP short-name shim (formerly MCP Server Kit)" in `mcp.ServerKit`. The other documents use old and new names about half and half: across the recipes, the architecture and the kit I counted 59 uses of the old titles and 63 of the new, and "formerly" appears once to link them. The kit says "AI Foundation" six times and "Accelerator LLM bindings" never. The renames are "pending council confirmation" (`README.md:32`).
- Three versions of Alert-to-Action are in play. The README and `asset.json` say 0.1.0, released. The catalog holds 0.2.0 candidate 3 (`NOTES.md:405`), unreviewed and unevaluated, and as far as I know a catalog serves only its latest publish, so the released version can no longer be installed. The documents on disk describe further changes "not yet compiled on the server" (`architectures/event-to-agent.md:685`).
- The README contradicts itself on health: line 5 says all health checks return `healthy: true`; line 11 says the MCP tool policy's is unhealthy.
- The main table mixes two retired assets and a test fixture in with the nine.
- Volume: the in-scope Markdown outside the asset folders (README, recipes, architectures, docs, standards) is about 99,000 words. Asset READMEs run to 7,000 words and NOTES files to 14,000. The reference architecture is 11,238 words.
- Recipes are text to retype. Each says "Save in the order given" and uses `com.example.*` names; none comes with an importable project. The longest is 992 lines.

## What I need on day one that isn't here

Situation 1:
- A screen: a Client or dashboard that shows the alarm, the diagnosis, the approval and the ticket.
- A demo namespace that is already installed in demo mode, or a one-page way to get my own onto the catalog, with a name to ask.
- A utility scenario: a transformer or feeder asset class, a synthetic manual, a readings generator, stop criteria.
- A way to show a real approval on a phone without leaving demo mode.
- A recording to fall back on when the platform is down, and three slides.
- A line in the kit about B24.

Situation 2:
- An ingestion starter: MQTT and OPC UA sources, a handler that maps tags to `Telemetry`, and a second one that publishes an `Alert`.
- One live run against ServiceNow, and one live approval in Teams or by Microsoft 365 mail.
- A security pack for a customer: data flows, what reaches the model, sub-processors, open findings and their status, signed by someone who didn't build the asset.
- An Azure OpenAI variant of the LLM bindings that I can install, not build.
- A statement of support: stage, who owns it, what happens when it breaks in week 2.
- A verification on a GA build, and instructions for a customer's server.
- A proof-of-concept plan: weeks, success criteria, what the customer provides (manuals, alarm history, a ServiceNow integration user, an approver).
- How to fork Alert-to-Action when the prompt or the categories don't fit.

## What would embarrass me in front of a customer

1. The agent answering "needs a manual diagnosis" on every alarm, because of B24, with `healthCheck` green.
2. "Its AI evaluation does not pass" in the flagship's own README row, with "the model can still underrate a dangerous condition" (`README.md:19`). An operations director at a utility will ask exactly that question.
3. Being asked "has this run against a real ServiceNow?" and "has anyone approved from Teams?" The answer to both is no.
4. Being asked "who reviewed the security?" The answer is nobody independent yet.
5. Typing procedure arguments in an IDE for a business audience.
6. A pump manual marked "Synthetic demo manual ... not a manufacturer's document" on screen at a power utility.
7. The Microsoft 365 email example in the hub's README that Microsoft no longer accepts (`README.md:36`).
8. An uninstall that silently removes three other assets and their data (`FINDINGS-1.45.md:399`). If I tidy up a shared namespace the wrong way, I lose everyone's rows.
9. After a key change, every asset keeps sending the old key until the LLM bindings are reinstalled (B6, `Foundation README`, "Changing your key").

## The ten biggest frictions, ranked

1. The AI step is broken on the only server the assets run on. `AGENTS.md:77`: "Every triage falls back to 'needs a manual diagnosis'".
2. No user interface. `AlertToAction README:118`: "No REST paths, Clients or MCP servers."
3. No stated way onto the catalog, and no owner. `FIELD-KIT.md:9` assumes a connected namespace; `asset.json` has `"owner": null` nine times.
4. Nothing has touched a real outside system. `docs/LIVE-TESTS.md:3`.
5. The flagship's evaluation fails, and the catalog serves an unreleased candidate of it. `README.md:19`, `NOTES.md:405`.
6. The README is written for the builders, and every asset has three names. Line 3 says "for the enablement team"; 2,882 words; the kit isn't linked; `README.md:9-17` against `FIELD-KIT.md:12-16` for the names.
7. The demo is a pump and only a pump below the data layer. `TriageAgent_buildPrompt.vail:16-32`, `architectures/event-to-agent.md:645`.
8. No ingestion starter for MQTT or OPC UA. `FIELD-KIT.md:163` is the whole of it.
9. The approval channels a customer would use don't work as shipped or aren't verified. `README.md:36`, `LIVE-TESTS.md:28`.
10. The security evidence isn't ready for a customer's reviewers. `docs/SECURITY-REVIEWS.md:3`: every review is "ready for sign-off and unsigned", with 12 medium findings open, and all nine assets sit at stage Validation, label "Not listed".

## Every asset, recipe and architecture

| Item | Demo (utility) | Proof of concept (manufacturer) | Why |
|---|---|---|---|
| Alert-to-Action | Would use | Would use | The only thing with a story and a kit. Blocked by B24 today; evaluation fails; pump-shaped. |
| Accelerator LLM bindings (`ai.Foundation`) | Would use | Would use | Required by everything. OpenAI only; a security team may want Azure. |
| PII Redaction and Safety Screen (`guardrails.Guardrails`) | Would use | Would use | Comes with the loop, and "redacted before the model" is a good line. Misses names and addresses. |
| Reliable outbound delivery (`notify.Hub`) | Would use, in `testMode` | Would use, with risk | Required. No live send or reply has ever happened; Microsoft 365 mail fails. |
| Governed ITSM ticket actions (`itsm.TicketActions`) | Would use, on the mock | Would use | Exactly the ServiceNow need, with a clear README. Never run live. |
| AI evaluators (`eval.Evaluators`) | Wouldn't | Might | No place in a demo. In week 3, a scorecard on the customer's alarms would help the security review. One test at a time per namespace. |
| MCP short-name shim (`mcp.ServerKit`) | Might | Wouldn't | "Ask Copilot which incidents are open" would be a nice closing scene, but it has never been tried from a real client (`README.md:10`). |
| MCP tool policy (`mcpclient.ClientKit`) | Wouldn't | Wouldn't | Unhealthy in Test2 under B24 (`README.md:11`); the proof of concept reaches ServiceNow through the ITSM asset, not MCP. |
| Extraction Review Queue (`intake.DocumentIntake`) | Wouldn't | Wouldn't | Documents aren't part of either story. |
| Recipe: cited Q&A | Might | Might | A "ask the manual a follow-up question" scene; the kit names it as an extension point (`FIELD-KIT.md:210`). An hour of retyping. |
| Recipe: LLM provider variants | Wouldn't | Would use | The security team will ask for Azure OpenAI. Needs my own author namespace and catalog. |
| Recipe: agent audit trail | Wouldn't | Might | Alert-to-Action already writes the records; I'd borrow the query for the security team. |
| Recipe: CMMS work orders | Might mention | Wouldn't | Utilities often run Maximo, but "live Maximo and SAP calls unverified" (`recipes/README.md`). The manufacturer has ServiceNow. |
| Recipe: edge packaging | Wouldn't | Might | The historian is on site. The recipe was "not run, for want of an edge server". |
| Recipe: event-to-agent bridge | Wouldn't | Wouldn't | No second agent to hand to. |
| Recipe: planner agent starter | Wouldn't | Wouldn't | Too much to build in either time frame. |
| Recipe: email triage | Wouldn't | Wouldn't | Off topic. |
| Recipe: calling outside agents | Wouldn't | Wouldn't | Needs a licensed ServiceNow Now Assist instance; real vendors unverified. |
| Architecture: event-to-agent systems | Would use, sections 3, 15 and 17 | Would use, sections 4 to 8, 13 and 14 | Section 15 is my whiteboard story for the utility, as long as I say it isn't built. For the proof of concept it's the design reference. Too long to read whole. |
| `docs/LIVE-TESTS.md` | Wouldn't | Would use | The closest thing to a preparation checklist: which accounts, which Secrets, which tests. |
| `docs/SECURITY-REVIEWS.md` | Wouldn't | Would use, as input | Honest and useful, but internal and unsigned. I'd rewrite it before a customer saw it. |
| `docs/FINDINGS-1.45.md` | Would search by id | Would search by id | Where the kit's symptom table stops. Not a document to read. |
| `docs/PRODUCT-REPORTS.md`, `docs/ASSISTANT-CONTEXT-REVIEW.md` | Wouldn't | Wouldn't | For the program and product, not the field. |
| `standards/` | Would read section 1 only | Would read sections 1 and 12 | Section 1 is the only place the catalog connection is written down. Section 12 tells me nothing here has reached the field stage. |

## Realistic time to a first customer-ready demo

Today, on test.vantiq.com: not reachable. The diagnosis step returns a fallback on every alarm until the platform fault is fixed, and the repository doesn't know the state of the build the server is now running.

Once that's fixed, and with someone connecting my namespace within the hour:
- the stock pump demo, IDE only: about one working day for a first-timer, including a rehearsal;
- a utility-flavoured version, IDE only, simulated approval: two and a half to three days;
- with a minimal screen and a real approval on a phone: about five days.

The three-day slot buys the middle option at best.

## The five things I'd most want added

1. A screen. One Vantiq Client shipped with Alert-to-Action: assets with live readings, the open incident with its diagnosis and manual references, an approve and reject button for demo mode, the ticket. And a two-minute recording of it.
2. A standing demo namespace, installed in demo mode and re-checked on every server build, plus a page-one "start here for the field" in the root README: what to demo, where, the five installs, who connects you to the catalog, and what is broken this week.
3. Industry packs as data, not code: for utilities and for discrete manufacturing, an asset class, a synthetic manual, stop criteria and a readings generator. And the prompt's examples and categories moved out of code so a pack can carry them.
4. One live pass through the real systems before a customer does it: a ServiceNow developer instance, a Microsoft 365 or Gmail approval, a Teams approval, written up with screenshots. `docs/LIVE-TESTS.md` already has the plan.
5. A proof-of-concept kit: an MQTT and OPC UA ingestion starter, an installable Azure OpenAI variant of the LLM bindings, a customer-ready security pack with a signed review, and a statement of who supports the assets and on which GA build.
