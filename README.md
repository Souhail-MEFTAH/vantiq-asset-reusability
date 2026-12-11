# Vantiq Accelerators

Reusable assets for agentic, event-driven applications on [Vantiq](https://vantiq.com) 1.45: nine building blocks, and the guides written while building them.

> **Status: early and unsupported.** Every asset is at the validation stage. One team built and tested them, no customer project has used them yet, and none of this is a supported Vantiq product. [What has been verified](#what-has-been-verified) lists what was checked and what wasn't.

## What's included

### Building blocks

Each block is a Vantiq assembly that installs on its own.

| Building block | What it adds to native Vantiq | Version |
|---|---|---|
| [Accelerator LLM bindings](com.vantiq.accel.ai.Foundation/documents/com/vantiq/accel/ai/Foundation/README.md) | One shared pair of model names and one API key for every AI asset | 0.1.2 |
| [PII Redaction and Safety Screen](com.vantiq.accel.guardrails.Guardrails/documents/com/vantiq/accel/guardrails/Guardrails/README.md) | Removes personal data before a model call, and screens what goes in and out | 0.2.3 |
| [Reliable outbound delivery](com.vantiq.accel.notify.Hub/documents/com/vantiq/accel/notify/Hub/README.md) | Approvals a person gives on a screen, in Teams, Slack or email, and outbound messages with retries and a delivery log | 0.3.0 |
| [Governed ITSM ticket actions](com.vantiq.accel.itsm.TicketActions/documents/com/vantiq/accel/itsm/TicketActions/README.md) | Opens one ticket in ServiceNow or Jira, only after a verified approval, and follows its status | 0.1.2 |
| [AI evaluators for Vantiq Tests](com.vantiq.accel.eval.Evaluators/documents/com/vantiq/accel/eval/Evaluators/README.md) | Scores AI output inside Vantiq's own test framework | 0.1.1 |
| [Extraction Review Queue](com.vantiq.accel.intake.DocumentIntake/documents/com/vantiq/accel/intake/DocumentIntake/README.md) | Structured data from documents, with doubtful results sent to a person | 0.2.3 |
| [MCP short-name shim](com.vantiq.accel.mcp.ServerKit/documents/com/vantiq/accel/mcp/ServerKit/README.md) | Publishes a Vantiq service as an MCP server for AI assistants | 0.1.4 |
| [MCP tool policy](com.vantiq.accel.mcpclient.ClientKit/documents/com/vantiq/accel/mcpclient/ClientKit/README.md) | Controls which outside tools an AI may call | 0.3.1 |
| [Alert-to-Action](com.vantiq.accel.ops.AlertToAction/documents/com/vantiq/accel/ops/AlertToAction/README.md) | The whole loop from an equipment alarm to a closed ticket, with an AI diagnosis and a person's approval in between | 0.3.1 |

The Extraction Review Queue and the two MCP blocks are frozen: they stay installed and are re-checked on each build, but get no new work until someone asks for it.

**Alert-to-Action is the block to start with.** It is built from the first four and runs as a complete application. An equipment alarm opens an incident. An AI agent reads the equipment manual and proposes a diagnosis. A person approves or rejects it on an operator screen, in Teams, Slack or email. An approved incident raises a ticket in ServiceNow, Jira or a built-in mock, and the incident closes when the ticket does.

It ships with three equipment packs (a pump, a distribution transformer and a CNC spindle) and a demo mode in which nothing leaves Vantiq except the model calls. The [field kit](com.vantiq.accel.ops.AlertToAction/documents/com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md) has the setup steps, a demo script and the points to change for another industry.

### Guides

- **[Event-to-agent reference architecture](architectures/event-to-agent.md).** How the alarm-to-ticket loop maps onto Vantiq resources, with failure handling and the platform traps to avoid.
- **[How-to recipes](recipes/README.md).** Nine short guides for jobs Vantiq already does once configured: cited document Q&A, a planner agent, other model providers, an event-to-agent bridge, an agent audit trail, email triage, work orders in Maximo or SAP, edge packaging, and calling outside agents.
- **[Platform findings](docs/FINDINGS-1.45.md).** Vantiq 1.45 behaviour we ran into, each with a workaround. Most were found on pre-release builds, so check a finding on your server before you rely on it.
- **[Authoring standards](standards/ASSET_STANDARDS.md).** The rules these assets are built to, with the metadata schema and templates.

## Getting started

### What you need

- A Vantiq 1.45 server and a namespace where you are a developer or an administrator.
- Your own OpenAI API key for anything that calls a model, Alert-to-Action included. Reliable outbound delivery, Governed ITSM ticket actions and the MCP short-name shim work without one. No key is stored in this repository or in the catalog.
- Python 3.9 or later, only if you use the scripts in `tools/`.

### Option 1: install from the catalog

The nine blocks are published in the catalog `VantiqAccelerators_Catalog` on dev.vantiq.com (release 1.45.0). You need an account on that server and a one-time join token, which you get by [asking](#feedback-and-contributions).

```
Broker.connect("<join token>", "https://dev.vantiq.com", false)
Subscriber.installAssembly("com.vantiq.accel.ai.Foundation", "VantiqAccelerators_Catalog", {openAIKeySecret: "OpenAIKey"})
Subscriber.installAssembly("com.vantiq.accel.ops.AlertToAction", "VantiqAccelerators_Catalog", {demoMode: true})
```

Run each line as a procedure call in your namespace, after you have stored your key in a Secret named `OpenAIKey`. Installing Alert-to-Action brings in the three blocks it depends on besides the LLM bindings. The [install guide](partners/INSTALL.md) has every step, the checks to run afterwards and the pitfalls.

### Option 2: load the source on your own server

Every asset folder holds its full source in Vantiq's project export format. To change an asset and own the result, copy it under your own package name and load it into your namespace:

```
python -I tools/rename_package.py --to com.acme.accel --out ../acme-assets com.vantiq.accel.itsm.TicketActions
vantiq -b https://<your server> -t <your token> -n <your namespace> import metadata -d ../acme-assets/com.acme.accel.itsm.TicketActions
```

The [fork guide](partners/FORK.md) covers dependencies, hosting your own catalog, and what to check before you ship.

### Option 3: use the guides only

The architecture, the recipes and the findings stand on their own. Start with the [reference architecture](architectures/event-to-agent.md).

## What has been verified

As of 8 December 2026, on Vantiq release 1.45.0.

**Checked**

- All nine blocks install from the catalog into an empty namespace, and their source compiles with no errors.
- Alert-to-Action passes its release tests with real model calls (87 of 87), in a namespace that has held the assets since the pre-release builds.
- On dev.vantiq.com, in a namespace installed from the catalog, Governed ITSM ticket actions passes its release tests (22 of 22) and Reliable outbound delivery passes its in-app approval tests (43 of 43).
- The operator screen ran the pump and transformer demos end to end in desktop Chrome, on a 1.45 pre-release build.
- A copy of an asset under another package name loads, compiles and reports healthy.

**Not checked yet**

- A first install of the assets that call a model. Our namespaces on dev.vantiq.com hold no model key, so those assets have never run there.
- Any real integration. ServiceNow, Jira, SMTP, Teams, Slack and Twilio have only run against mocks and emulators.
- The operator screen in the Vantiq mobile app or at phone width.
- Callers with the `user` profile. Everything was run as a namespace developer.
- AI evaluation beyond the pump pack, which missed its pass mark by one case.
- An outside security review. The [security reviews](docs/SECURITY-REVIEWS.md) are our own assessment.

Nobody outside the build team has installed these yet. If you do, please tell us what happened.

## Repository layout

| Path | Contents |
|---|---|
| `com.vantiq.accel.*/` | One folder per asset: the source, its `README.md` (under `documents/`), `AGENTS.md`, the metadata in `asset.json`, the build log in `NOTES.md`, and its tests. Two folders are retired assets kept for reference, each with a `RETIRED.md` that names the recipe replacing it, and `com.vantiq.accel.mcptest.McpServerTest` is a test fixture. |
| `architectures/` | The reference architecture |
| `recipes/` | The how-to recipes |
| `partners/` | Guides for installing from the catalog, forking an asset, and contributing one |
| `standards/` | The authoring standards, the metadata schema and the templates |
| `docs/` | Platform findings, security reviews, the live-test plan and the program's status |
| `tools/` | Scripts to load, fork, check and re-verify assets |
| `secrets/` | Definitions of the Secrets the assets expect. They name each Secret and hold no values. |
| `reports/`, `research_notes/` | The program's planning documents and the research behind them |

## Working with AI coding assistants

Every asset has an `AGENTS.md`: its interface, settings, pitfalls and what not to do, written for an AI coding assistant. Point your assistant at that file before you ask it to use or adapt the asset.

## Feedback and contributions

Open an issue in this repository to report a problem, ask for catalog access, or say what's missing. A useful bug report names the server and build, what you did and what came back, and includes the asset's `healthCheck()` output.

To contribute a fix, or an asset of your own, read [partners/CONTRIBUTE.md](partners/CONTRIBUTE.md) first.

## License and support

No license has been published for this repository yet. Until one is, the material is shared for evaluation: please get in touch before you build a customer project on it or redistribute it.

Nothing here is supported. The program is maintained by Souhail Meftah at Vantiq, and [docs/PROGRAM-STATUS.md](docs/PROGRAM-STATUS.md) records versions, verification and the backlog.
