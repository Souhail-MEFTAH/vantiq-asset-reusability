# Vantiq reusable assets

A working accelerator, the building blocks behind it, and how-to guides for agentic applications on Vantiq 1.45.

Everything here is pre-release. It runs on a 1.45 pre-release build on test.vantiq.com, it hasn't been used with a customer yet, and nothing is supported. Souhail Meftah owns the program: ask him for access, and tell him what you need that isn't here.

## Pick your situation

### I have a demo coming up

Use **Alert-to-Action**. An equipment alarm opens an incident, an AI agent proposes a diagnosis from the equipment manuals, a person approves on an operator screen, and a ticket is raised and followed to closure. In demo mode nothing leaves Vantiq except the model calls, so the only account you need is an OpenAI key.

- Start with the [field kit](com.vantiq.accel.ops.AlertToAction/documents/com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md): setup, a talk track, and what to change for a customer.
- You need a namespace on test.vantiq.com connected to our catalog. [Connecting one](docs/CONNECT-A-NAMESPACE.md) takes about five minutes with Souhail.
- What to expect today: release 0.3.0 (23 November) runs the demo on an operator screen, where you press Start demo and approve the ticket yourself. It ships three equipment packs: a pump, a distribution transformer and a CNC spindle. Re-skinning for another industry means copying a pack and changing its text.
- What's checked and what isn't: the screen ran the pump and transformer demos end to end in desktop Chrome on 24 November. It hasn't been tried in the mobile app or at phone width, so rehearse once on the device you'll present from. Only the pump pack has been evaluated. The field kit puts setup at about ten minutes in a connected namespace, and nobody outside the build has timed it.

### I'm starting a proof of concept

- **Design:** the [event-to-agent reference architecture](architectures/event-to-agent.md) maps the loop onto Vantiq resources, with failure handling and the platform traps to avoid.
- **Integrations:** nothing has run against a real ServiceNow, Jira, mailbox, Teams or Slack yet. The [live-test kit](docs/LIVE-TESTS.md) says what each needs.
- **The customer's security team:** the [security reviews](docs/SECURITY-REVIEWS.md) are our own assessment and aren't signed by an outside reviewer yet.
- **Azure OpenAI or another model:** the [LLM provider variants recipe](recipes/llm-provider-variants.md).
- **Work orders in Maximo or SAP:** the [CMMS work orders recipe](recipes/cmms-work-orders.md).
- **Edge servers:** the [edge packaging recipe](recipes/edge-packaging.md), written from the docs and not yet run.
- **Platform bugs we've already hit:** [1.45 findings](docs/FINDINGS-1.45.md).

### I'm building or delivering

| Building block | What it adds to native Vantiq | State |
|---|---|---|
| [Accelerator LLM bindings](com.vantiq.accel.ai.Foundation/) | One shared pair of model names and one API key for every AI asset | Active |
| [PII Redaction and Safety Screen](com.vantiq.accel.guardrails.Guardrails/) | Removes personal data before a model call, and screens what goes in and out | Active |
| [Reliable outbound delivery](com.vantiq.accel.notify.Hub/) | Approvals a person taps on a screen, in Teams, Slack or email, and outbound messages with retries | Active |
| [Governed ITSM ticket actions](com.vantiq.accel.itsm.TicketActions/) | Opens one ticket in ServiceNow or Jira, only after a verified approval | Active |
| [AI evaluators for Vantiq Tests](com.vantiq.accel.eval.Evaluators/) | Scores AI output inside Vantiq's own test framework | Active |
| [Extraction Review Queue](com.vantiq.accel.intake.DocumentIntake/) | Structured data from documents, with doubtful results sent to a person | Frozen |
| [MCP short-name shim](com.vantiq.accel.mcp.ServerKit/) | Publishes a Vantiq service as an MCP server for AI assistants | Frozen |
| [MCP tool policy](com.vantiq.accel.mcpclient.ClientKit/) | Controls which outside tools an AI may call | Frozen |

A frozen block stays installed and is re-checked on every build, but gets no new work until someone asks for it.

- [How-to recipes](recipes/README.md) for jobs Vantiq already does once configured.
- Each asset folder has an `AGENTS.md` that tells an AI coding assistant how to use and adapt the asset.
- [Authoring standards](standards/ASSET_STANDARDS.md), if you're building an asset.

### I'm a partner

You can use the know-how today: the reference architecture, the recipes and the platform findings. The installable assets aren't licensed for partner use yet. License terms, a source kit you can rename and own, and Japanese material are in the [plan](reports/Reusable%20Assets%20Program%20-%20Review%20and%20Revised%20Plan%202026-11-15.md). Talk to us before you build a customer project on them.

## Where things stand

- [Program status](docs/PROGRAM-STATUS.md): versions, what was verified, the backlog and the tools.
- [Program review and plan](reports/Reusable%20Assets%20Program%20-%20Review%20and%20Revised%20Plan%202026-11-15.md), 15 November 2026.
- [Product reports](docs/PRODUCT-REPORTS.md): the platform bugs and requests we've prepared for product.
