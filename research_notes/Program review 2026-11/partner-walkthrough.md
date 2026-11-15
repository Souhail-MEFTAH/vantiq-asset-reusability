# Partner walkthrough of the reusable-assets library

Written 2026-11-15 from the seat of a delivery lead at a Vantiq partner: six engineers with Vantiq basics, customers in industrial operations, smart buildings and the public sector in Japan and the Gulf, three-year support contracts, customer security teams, some customer-managed, edge and no-internet sites, and Azure OpenAI or a local model more often than OpenAI.

I read the root `README.md`, `standards/` (the standards, the schema and the templates), the README and `AGENTS.md` of the nine program assets and each `asset.json`, `recipes/`, `architectures/` and `docs/`. I opened source files only to check a claim. I didn't use the server, and I didn't read `reports/` or the older `research_notes/`. Paths are relative to the repository root, and line numbers are those of the files on this date.

## Verdict

I can't build a customer project on these assets today. I have no right to use them, no way to get them outside Vantiq's test server, nobody to call, and none of the nine has reached the stage the program itself calls fit for the field. What I would use straight away is the knowledge in them: the platform findings, the reference architecture and several designs are better than what my team would reach alone, and the documents are unusually honest about what wasn't tested.

## 1. Getting it

What exists: a catalog called `AssetReusability_Catalog`, hosted in a namespace of the same name on test.vantiq.com (`README.md:5`), and this folder.

What I'd have to do, as far as the documents say:

- Someone with access to the catalog's host namespace inserts a bootstrap token there for my namespace, and I run `Broker.connect(token, "https://test.vantiq.com", false)` (`standards/ASSET_STANDARDS.md:31-35`). There's no request form, no named person and no partner step. The README's first line says who the library is for: "Accelerator assemblies for the enablement team" (`README.md:3`).
- The field kit starts from "a namespace connected to the accelerator catalog" and installs from `"<catalog>"` (`com.vantiq.accel.ops.AlertToAction/documents/.../FIELD-KIT.md:9,12`). It never says how I get connected.

What's missing:

- A server I can use. test.vantiq.com runs SNAPSHOT builds that changed four times in a month (`docs/FINDINGS-1.45.md:3-5`), and the current one breaks GenAI flows: "don't reinstall, re-save or recompile any asset with GenAI flows" (`README.md:34`). So today I couldn't safely install the flagship even with access.
- A way to take the assets to my own or a customer's cluster. The standards mention `vantiq import metadata -d <assembly folder>` (`standards/ASSET_STANDARDS.md:206`) and nothing more. Project snapshot downloads return 404 (B2, `docs/FINDINGS-1.45.md:40`). Every dependent project hard-codes the catalog by name, for example `"catalog": "AssetReusability_Catalog"` at `com.vantiq.accel.ops.AlertToAction/projects/com.vantiq.accel.ops.AlertToAction.json:456-468`, and the same in the MCP tool policy, the Extraction Review Queue, the screening asset and the evaluators. To host them myself I'd have to name my catalog after Vantiq's test catalog or edit each project.
- A source repository. The folder has no `.git`; it's a directory on someone's OneDrive. There are no tags, no release archives and no history I can diff.
- A clean hand-over. The folder holds `.mcp.json` with a live bearer token for test.vantiq.com, which every tool reads (`tools/check_assets.py:13`, `tools/sync_project.py:22`). It must not go to a partner as it is.
- A stable picture of what's published. Alert-to-Action's README, `AGENTS.md` and project file describe 0.2.0, "not yet released" (`com.vantiq.accel.ops.AlertToAction/AGENTS.md:1`), while `asset.json:6` and the catalog are at 0.1.0. The field kit I'd follow documents `addStopCriteria`, which the installable version doesn't have (`architectures/event-to-agent.md:688-689`).

## 2. Rights

There is no license. No `LICENSE`, `NOTICE` or terms file exists anywhere in the folder, and the only mention is a plan: "The partner signs the accelerator license and contributor agreement. Until legal has drafted them, there are no partner listings" (`standards/ASSET_STANDARDS.md:408`).

So these are open, and each one stops a statement of work:

- May I install the assets at a customer, and may my customer keep running them after our contract ends?
- May I modify them? Who owns the modified copy, and the customer-specific parts (stop criteria, prompts, adapters)?
- May I redistribute a modified copy under my own name?
- Who is liable when the triage underrates a dangerous condition, which the README says it can (`.../AlertToAction/README.md:306-307`)?

Rebranding has no answer either. Every resource name carries `com.vantiq.accel`: I counted about 1,620 occurrences in 364 resource files across the nine assets (procedures, services, types, rules, sources, flows, projects). The name reaches the customer's operators through service names, error codes such as `com.vantiq.accel.ops.invalidRequest`, default Secret names such as `com.vantiq.accel.notify.EmailPassword`, audit records and the chatbot endpoint URL (`.../Hub/README.md:61`). Assets call each other by full name (`AlertToAction_notifyRepeat.vail:65`), so a rename means forking the whole dependency tree.

The documents contradict each other on naming. Partner assets must use the partner's own package root, "never `com.vantiq.accel`" (`standards/ASSET_STANDARDS.md:409`). The provider recipe tells me to build and publish my own copy "under the same assembly and LLM names", that is, an assembly called `com.vantiq.accel.ai.Foundation` in my catalog (`recipes/llm-provider-variants.md:46`).

## 3. Adapting

The platform fact: installed resources are read-only in my namespace (`io.vantiq.installed.resource.update`, `standards/ASSET_STANDARDS.md:193`). What install-time configuration can reach is narrow: for an LLM only the key Secret, for a GenAI flow nothing, for a semantic index nothing (`standards/ASSET_STANDARDS.md:75-80`).

What the documents tell me to do: every `AGENTS.md` opens its adapting section with the same sentence, "Change behaviour through the settings, or call the interface from a service of your own" (for example `com.vantiq.accel.notify.Hub/AGENTS.md:84`). Beyond that:

- Configuration and data rows. This works well where the author foresaw the need: `MonitoredAsset` rows, `addStopCriteria`, `addManual`, the ITSM custom adapter (`.../TicketActions/AGENTS.md:80`), a custom approval procedure (`:79`).
- Building my own. "Alert-to-Action's detectors, prompt, screening topics and summary are fixed in the installed assembly, so another domain means building your own loop on this arrangement, not configuring this one" (`architectures/event-to-agent.md:645`). Smart buildings and public-sector work are another domain. The flagship's detection covers temperature and vibration only (`.../AlertToAction/README.md:291`).
- Copying code. Several files say "if you copy..." and list what to keep (`.../Guardrails/AGENTS.md:58`, `.../DocumentIntake/AGENTS.md:62`), and one says what not to copy (`.../AlertToAction/AGENTS.md:73`).

What nobody tells me: how to fork. There's no guide to copying an assembly into my own author namespace, renaming it, publishing it to my catalog and keeping it in step with upstream. The field kit says the accelerator is "supplied as is, designed to be changed" (`FIELD-KIT.md:125`), and the Vantiq Validated label says "designed to be customized" (`standards/ASSET_STANDARDS.md:259`), but the only supported change is a setting.

What happens to my changes when the next version ships:

- Settings and type rows survive a reinstall (`standards/ASSET_STANDARDS.md:193`). I must pass my configuration again myself (`.../Hub/README.md:349`).
- Hand edits to generated overlays are rewritten on every install (`com.vantiq.accel.notify.Hub/AGENTS.md:86`).
- A fork gets nothing. No merge path, no upstream diff, and the one sentence on the subject, "Modified copies fall out of support", applies to a label no asset has (`standards/ASSET_STANDARDS.md:258`).

Things I'd need to change for my customers and can't through settings:

- Every message a person reads is English text built in private procedures: "Approval needed [APR-...]", "Reply to this email with APPROVE or REJECT", expiry shown in UTC (`com.vantiq.accel.notify.Hub/procedures/.../Hub_approvalText.vail:25-35`); "Approve a maintenance ticket for incident ..." (`AlertToAction_requestDecision.vail:27`). Accepted reply words are English (`Hub_matchDecision.vail:15`).
- The code-level safety check on operator notes assumes English: the denial list ("no", "not", "never", "watch for"...), the repaired list and the split on `.;!?,` are literals in `TriageAgent_stopCheck.vail:48-58`. A Japanese note that says there is no smoke would match a pattern for smoke, because nothing recognizes the denial (my reading of the code; I did not run it).
- Personal-data patterns cover US SSN and UK National Insurance numbers, not My Number, Emirates ID or other national formats, and names aren't detected (`.../Guardrails/README.md:113,326`). There's no setting for extra patterns (`:29-42`).
- Channels are email, Teams, Slack, Twilio SMS, the Azure Bot and Vantiq push (`.../Hub/README.md:55-62`). There's no custom channel adapter of the kind the ITSM asset has, so LINE WORKS or WhatsApp means a fork.
- Retention is fixed in the types: 30 days for the delivery log, 90 for approvals and incidents (`.../Hub/README.md:376`, `.../AlertToAction/README.md:119`); extraction records never expire (`.../DocumentIntake/README.md:302`).

## 4. Upgrades

What I'm promised: semver, with the interface as a contract; minor versions only add (`standards/ASSET_STANDARDS.md:173-174`). Re-verification on every GA release for Released assets (`:249`, `:273`). Two Vantiq releases' notice before removal, and installed copies keep working (`:396`, `:403`).

What that's worth today:

- Every asset is at 0.x and in Validation, and the notice rule has an exception that covers all nine: "An asset that never left Validation ... may retire at once" (`standards/ASSET_STANDARDS.md:396`). Two were retired that way on 2026-10-25 (`README.md:12,16`).
- The contract has already been broken in minor versions: the MCP tool policy 0.2.0 removed seven public procedures and a component (`.../ClientKit/README.md:348-356`), and the screening asset 0.2.0 removed an engine (`.../Guardrails/README.md:312`).
- No asset has been verified on a GA build. Every verification entry reads `1.45.0-SNAPSHOT` (each `asset.json`), so the Verified on GA badge has never been earned.
- A platform snapshot change broke the flagship's triage and the MCP tool policy's generated flows this month, and the instruction is to stop reinstalling (`README.md:34`; B24, `docs/FINDINGS-1.45.md:143-150`).
- Upgrading is not a plain reinstall for the assets I'd use most. A flow can keep its old compiled output schema across a reinstall (`.../AlertToAction/README.md:305`); the MCP tool policy needs `regenerate()` after each upgrade (`.../ClientKit/README.md:336`); a key rotation needs a reinstall of the LLM bindings (`.../Foundation/README.md:31`).
- The obvious recovery step destroys data: `Subscriber.uninstallAssembly` also removes unused dependencies and drops their rows and configuration, with a response that reads `operation: "install"` (`docs/FINDINGS-1.45.md:399`).
- 74 platform bugs and requests sit behind the workarounds, and "None of them has been filed yet" (`docs/PRODUCT-REPORTS.md:3`). Some assets exist only until product fixes them: the MCP short-name shim calls itself "a stopgap" (`com.vantiq.accel.mcp.ServerKit/AGENTS.md:7`), and "Ten product requests would retire or shrink kits further" (`README.md:32`).

Who re-tests when Vantiq ships a release: `tools/reverify.py`, run by the enablement team against their own consumer namespace (`README.md:51`). It can't run in mine: the namespace, the lock path and the token file are constants (`tools/reverify.py:59-62`). There is no compatibility table of asset version against platform release, no release notes outside each README's change list, and no way for me to learn that a version shipped other than reading the catalog.

## 5. Support

The labels (`standards/ASSET_STANDARDS.md:256-262`) promise less than their names suggest:

- Vantiq Supported is the only one with subscription support, and "Start with no Vantiq Supported assets" (`:264`).
- Vantiq Validated means tested on the current GA release, "supplied as-is".
- Community / Field means "As-is. An asset built by a Vantiq employee isn't supported for that reason."
- Partner Supported means me, under my terms.

None of that applies yet. All nine assets carry `"stage": "Validation"`, `"supportLabel": "Not listed"`, `"badges": []`, `"owner": null` and `"backup": null` (each `asset.json`, lines 8-13). Under the program's own table, Validation assets aren't in the field catalog at all; Preview is the first stage that is, and it says "may change, not for production" (`standards/ASSET_STANDARDS.md:247-248`). The root README still describes two of them as "Released" (`README.md:18,19`), which a partner will read as the stage.

Whom do I call: nobody. No owner is named, the asset council that would name one is still "pending" (`README.md:32`), and no document gives a mailbox, a tracker or a channel for defects. My customer gets no promise from Vantiq at any label below the one that doesn't exist.

## 6. Contributing

A new asset: the path is seven steps (`standards/ASSET_STANDARDS.md:406-419`) and stops at step 1, because the agreements aren't drafted. Step 3 needs a partner-contribution catalog that doesn't exist. Step 4 can't pass as written: Vantiq runs `check_assets.py`, whose schema only accepts names matching `^com\.vantiq\.accel\.` (`standards/asset.schema.json:35`) and which only scans `com.vantiq.accel.*` folders (`tools/check_assets.py:247`), while step 2 forbids me that package root.

A fix to a Vantiq asset: no path. Section 17 covers partner-owned assets only, and there's no repository to send a change to.

What meeting the standards would cost me, per asset:

- Six documents: README with a privilege sheet, `AGENTS.md` checked against the files, `NOTES.md` with a security review, `asset.json`, a Responsible AI note for agentic assets, a field kit for solution accelerators (`standards/ASSET_STANDARDS.md:51-63`, `:246`, `:277`, `:343`).
- A nine-step testing gate (`:179-189`), a security review by someone who didn't build it (`:350`), and for anything that calls a model a labelled set of at least 20 cases with a held-out split and a red-team set (`:354-361`), run through the evaluators asset, which itself is in Validation and tied to OpenAI through the LLM bindings.
- About 25 code rules that are really workarounds for platform bugs, cited by internal ids (`:127-154`). They're valuable, but learning them is a course in itself.
- An owner and a backup on different teams, defects fixed for 30 days, and re-verification every release (`:292`, `:419`). The text doesn't say whether Vantiq or I run that re-verification, or how fast Vantiq turns a review around.
- Tools I'd have to rewrite first: they default to Vantiq's namespaces and read Vantiq's token file (`tools/sync_project.py:110`, `tools/upsert_vail.py:34`).

For six engineers that is a serious investment to make before any right to list exists.

## 7. Customer security review

What I could hand over, and it's better than most vendors give me:

- A "Privileges and data" sheet in every README: who can install and call, Secrets, sources and outbound hosts, types written, audit records, model calls, what leaves the namespace (for example `.../AlertToAction/README.md:108-124`).
- An OWASP mapping and a findings table in each `NOTES.md`, summarized in `docs/SECURITY-REVIEWS.md`.
- Good design choices: approvals verified on the server and used once, tool pinning against changed MCP tools, audit records without raw text, a dry-run mode on everything that sends.

Why it wouldn't pass review as evidence:

- "Every review is ready for sign-off and unsigned" (`docs/SECURITY-REVIEWS.md:3`); the Reviewer and Decision columns are empty for all nine (`:13-21`).
- The reviews were prepared by the builder, which the notes identify as a Claude Code session (`com.vantiq.accel.guardrails.Guardrails/NOTES.md:9`), and the "independent" code reviews were done by "a fresh subagent" (`com.vantiq.accel.itsm.TicketActions/NOTES.md:223`, `com.vantiq.accel.mcpclient.ClientKit/NOTES.md:360`). The root README says "after two independent reviews" without saying so (`README.md:18`). A security team will ask who the human reviewer was.
- 12 medium and 46 low findings are open (`docs/SECURITY-REVIEWS.md:22`). Some matter to a buyer: any namespace user can run write tools with a server's shared token (`:47`); a custom ITSM adapter's `create` can be called directly, skipping the approval gate (`:52`); email approvals trust the From header and put the question into HTML unescaped (`:42-43`).
- Nothing was tested under a `user`-profile token (`:56`), so every least-privilege statement is unverified.
- The flagship's AI evaluation doesn't pass, and the miss is on stop-at-once cases (`README.md:19`, `docs/SECURITY-REVIEWS.md:24`).
- No penetration test, no load test (`architectures/event-to-agent.md:493`), no dependency or component list.
- By default "every prompt and every text to embed ... goes to OpenAI" (`.../Foundation/README.md:47`), which my public-sector customers won't accept, and the alternative isn't verified (section 8).

## 8. Models and deployment

Other providers. The provider and model are fixed in the LLM bindings assembly; install configuration sets only the key (`.../Foundation/README.md:52`). For Azure OpenAI I must build my own copy of that assembly with the endpoint and deployment written into it, one build per customer, since those values can't be set at install (`recipes/llm-provider-variants.md:10`, `:105-108`). The recipe's own list of what wasn't verified: live calls to any provider other than OpenAI, publishing and installing a variant, and whether dependent assets pick the variant up (`:152-155`). The field kit answers the customer question with a flat "Yes" (`FIELD-KIT.md:120`).

Every evaluation result belongs to gpt-4.1-mini and text-embedding-3-small (`.../AlertToAction/README.md:243`). On another model I'd rerun the suites, recalibrate `minSimilarity` (`:92`), and for an embedding change recreate each index (`recipes/llm-provider-variants.md:126`). The Extraction Review Queue fails outright on a model without structured output (`.../DocumentIntake/README.md:300`). A local model needs "a custom LangChain class" (`recipes/edge-packaging.md:30`), with no example and no run.

Edge. The edge recipe's "What was run" section reads "Nothing" (`recipes/edge-packaging.md:83`), and every asset's `edgeDocker` is `expected`, not `verified`. Assets that call a model need the 16 GB Docker package (`:26`). Three of the nine (the ITSM asset, the evaluators, Alert-to-Action) aren't in the recipe's table at all (`:28-35`).

No internet. The recipe's whole answer is one line: "A disconnected site needs local models, local MCP servers and local copies of any web assets" (`:93`). Getting the assemblies onto such a site without a reachable catalog isn't covered. Teams and Slack approvals need Azure to reach the server, so email over IMAP is the fallback (`:92`), and the email channel has no OAuth, which Microsoft 365 now requires for IMAP (`README.md:36`).

Several customers on one cluster. Everything is per namespace: one configuration for ticket targets (`.../TicketActions/README.md:323`), one shared review queue (`.../DocumentIntake/README.md:304`), one LLM bindings install. That's workable with a namespace per customer, but each namespace needs its own catalog connection made by someone in the host namespace (section 1), and there's nothing on organization-wide installs, per-customer cost reporting or isolation between tenants.

Live systems. "None has touched a real ServiceNow, Jira, mailbox, Slack, Teams, outside MCP server or outside MCP client. Until that changes, the first customer to connect one is the first to find out what breaks" (`docs/LIVE-TESTS.md:3`). That customer would be mine.

## 9. People

Training. There's none: no course, lab or walkthrough for engineers new to assemblies. The closest things are the field kit's ten-minute setup and section 17 of the architecture, both of which need catalog access first. The `AGENTS.md` files are a real help for engineers who work with coding assistants.

Estimating. Nothing gives effort for the work a statement of work is made of: fitting the flagship to a site, writing a custom ITSM adapter, building a provider variant, standing up channels. What is there: model cost per incident (`architectures/event-to-agent.md:478`) and set-up times for test accounts (`docs/LIVE-TESTS.md:21-33`). No sizing guidance and no load figures.

Japanese and Arabic. Nothing. Documents, prompts, messages and reply keywords are English; the injection scan is "English-only" (`.../DocumentIntake/README.md:294`); other languages are listed as untested (`.../AlertToAction/README.md:243`). Right-to-left text and Japanese tokenization appear nowhere.

## 10. What would make me choose them

Over building from scratch, today, I'd take the knowledge and not the installs:

- `docs/FINDINGS-1.45.md` and section 6 of the standards. My team would lose weeks finding those platform behaviours one by one.
- `architectures/event-to-agent.md`: which native parts carry which guarantee, and where 1.45 differs from its documentation.
- The designs worth copying: the key-bound, single-use approval check in the ITSM asset, the approver matching in the delivery asset, the checksum-validated redaction, tool pinning, and the evaluation method with held-out cases.
- The recipes, which suit a partner best because I end up owning the code. They still carry no license, and several were never run against the real system (`recipes/README.md:11-17`).

I'd install the assets, and put my name on the result, once these are true: a signed license that allows modification and redistribution; a catalog or export I can host; Preview or better on a GA build with a named owner; a human-signed security review; extension points for language, channels and model names; one live run each against ServiceNow, Microsoft 365, Azure OpenAI and a Docker edge; and a written upgrade promise.

Over ignoring them: even with none of that, reading them is a good use of two days.

## The ten biggest gaps, ranked

1. No license or rights statement, and the partner path is closed until legal drafts one (`standards/ASSET_STANDARDS.md:408`).
2. No way to get the assets outside Vantiq's test server: no partner access step, no export, no git, and the catalog name is hard-coded in dependents (`README.md:3,5`; `.../AlertToAction.json:456`).
3. Nothing is released or supported: nine of nine in Validation, "Not listed", no owner, no badge, never on a GA build (each `asset.json:8-13`).
4. No adaptation model beyond settings, and no fork guide; a new domain means "building your own loop" (`architectures/event-to-agent.md:645`).
5. No upgrade promise that holds: 0.x versions, retirement "at once" allowed, breaking changes in minors, a snapshot regression that froze reinstalls (`standards/ASSET_STANDARDS.md:396`; `README.md:34`).
6. OpenAI is built in; Azure OpenAI or a local model means my own build per customer, never run live (`recipes/llm-provider-variants.md:152-155`).
7. No live integration evidence (`docs/LIVE-TESTS.md:3`), and email approvals don't work with Microsoft 365 (`README.md:36`).
8. Security evidence is an unsigned self-assessment by the builder, with 12 medium findings open and `user` callers never tested (`docs/SECURITY-REVIEWS.md:3,22,56`); the flagship's AI evaluation fails (`README.md:19`).
9. Edge and no-internet deployment are untested: "What was run: Nothing" (`recipes/edge-packaging.md:83`).
10. English only, in text and in safety logic, with no training or effort guidance (`Hub_approvalText.vail:25-35`; `TriageAgent_stopCheck.vail:48`).

## The standards: what helps, what burdens

Helps me:

- The privilege sheet and the Responsible AI note (§14.7, §12.4). I can put them in front of a security team unchanged.
- A `healthCheck` on every asset and a dry-run mode on everything that sends (§3, §9.7).
- The interface as a contract with semver (§8), and a deprecation policy with notice (§16), once assets are far enough along for them to apply.
- The native check (§13). It stops me paying for something the platform already does, and it names what would make an asset obsolete.
- The code rules (§6) and FINDINGS ids: a ready list of platform traps.
- The rule that claims need evidence, and the habit of writing "not verified" where that's the truth.
- `AGENTS.md` with signatures checked against the files (§3, §9.9).

Burdens me:

- The contribution gate can't be passed with a partner package root (schema and checker).
- The tools assume Vantiq's namespaces, catalog and token file.
- The AI-evaluation gate depends on an unreleased asset tied to OpenAI.
- The document load per asset, the two-team ownership rule and re-verification every release are sized for a vendor team.
- The standards and every id they cite are English and internal; `docs/FINDINGS-1.45.md` isn't something I'm promised access to, yet `AGENTS.md` files refer to it throughout.
- Nothing in the standards covers the things I need most: licensing, forks, localization, catalog distribution, or a support channel.

## What I'd need before a customer project

1. A signed agreement covering use, modification, redistribution under my brand, ownership of derivatives and liability.
2. The assets from a source I control: an export or a catalog on a GA server, with the dependency catalog name configurable, and versioned releases.
3. Each asset I use at Preview or better, verified on the GA build my customer runs, with a named owner and a place to report defects.
4. A security review signed by a named person, the `user`-profile checks done, and the medium findings I care about closed or accepted in writing.
5. One recorded live run against ServiceNow or Jira, a Microsoft 365 mailbox with OAuth, Teams, Azure OpenAI and a Docker edge server.
6. A written fork and upgrade policy: what I may change, how I pick up fixes, how much notice I get.
7. Message text, reply words, personal-data patterns and note rules that can be set per install.
8. B24 fixed, and the uninstall cascade either fixed or guarded.

## The five additions I'd most want

1. A partner license and contributor agreement, with a plain statement on rebranding and derivatives.
2. A partner distribution kit: export bundles, a "host your own catalog" guide that covers customer-managed and no-internet sites, and a parameter for the dependency catalog.
3. Extension points and a fork guide: locale packs for messages and reply words, a custom channel adapter in the delivery asset, pattern packs for personal data, LLM names as settings, and a script that renames the package root.
4. A support and compatibility page: owner and contact per asset, a table of asset version against GA release, re-verification results, notice periods.
5. An evidence and enablement pack: signed security reviews, live-test and non-OpenAI evaluation results, an edge run, a hands-on lab, effort ranges for each customization point, and Japanese versions of the READMEs and the field kit (Arabic next).

## Smaller things I noticed

- `README.md:5` says every health check returns `healthy: true`; `README.md:11` says the MCP tool policy's is unhealthy.
- "Released" in `README.md:18,19` against `"stage": "Validation"` in the same assets' metadata.
- Asset titles have changed once already ("formerly ..." on six of nine), while assembly names kept the old words. A customer sees both.
- The whole program's model testing cost about $1.20 (`README.md:22`). That's thrifty, and it also tells me how small the AI test sets are: 15 and 10 synthetic cases behind the screening asset's "no false positives" (`README.md:14`; `.../Guardrails/README.md:108`).
- `standards/ASSET_STANDARDS.md:35` describes "a 30-day permanent token", which I can't interpret.
- A recipe sends me to "the program repository" for the source to copy (`recipes/llm-provider-variants.md:56`); I have no such access.
