# Vantiq accelerators: partner kit

Nine installable building blocks for agentic applications on Vantiq 1.45, the source behind them, and the guides we wrote while building them. This page says what you get, how to get it running, and what we have and haven't checked.

Souhail Meftah owns the program at Vantiq. Ask Souhail, or your Vantiq contact, for catalog access and for anything that's missing here.

## What's in the kit

**Nine building blocks.** Each installs on its own:

| Building block | What it adds to native Vantiq |
|---|---|
| Accelerator LLM bindings | One shared pair of model names and one API key for every AI asset |
| PII Redaction and Safety Screen | Removes personal data before a model call, and screens what goes in and out |
| Reliable outbound delivery | Approvals a person taps on a screen, in Teams, Slack or email, and outbound messages with retries |
| Governed ITSM ticket actions | Opens one ticket in ServiceNow or Jira, only after a verified approval |
| AI evaluators for Vantiq Tests | Scores AI output inside Vantiq's own test framework |
| Extraction Review Queue | Structured data from documents, with doubtful results sent to a person |
| MCP short-name shim | Publishes a Vantiq service as an MCP server for AI assistants |
| MCP tool policy | Controls which outside tools an AI may call |
| Alert-to-Action | The whole loop from an equipment alarm to a closed ticket |

Alert-to-Action is the block to start with. It is built from the first four and runs as a complete application: it takes an equipment alarm, opens an incident, has an AI agent propose a diagnosis from the equipment manuals, waits for a person to approve on an operator screen, then raises a ticket and follows it to closure. It ships with three equipment packs (a pump, a distribution transformer, a CNC spindle) and a field kit with a talk track.

**Know-how.** A reference architecture for the event-to-agent loop, nine how-to recipes for jobs Vantiq already does once configured, the platform findings from the build, and the authoring standards. Every asset folder has an `AGENTS.md` written for AI coding assistants: point yours at it before you ask it to adapt an asset.

## Three ways to use it

1. **Install from our catalog.** Connect a namespace on dev.vantiq.com to the catalog `VantiqAccelerators_Catalog` and install what you need. This is the quickest route to a demo. See [INSTALL.md](INSTALL.md).
2. **Fork the source.** Copy an asset under your own package name, change it, and publish it to a catalog you host, on any Vantiq 1.45 server. Do this when a customer project needs changes you'll own. See [FORK.md](FORK.md).
3. **Use the guides only.** The architecture, the recipes and the findings stand on their own. Start with `architectures/event-to-agent.md` and `recipes/README.md`.

If you build something others could use, [CONTRIBUTE.md](CONTRIBUTE.md) says how it gets listed.

## What's checked and what isn't

Read this before you put a date in front of a customer.

Checked on dev.vantiq.com, release 1.45.0 (build `82eef0d`), on 8 December 2026:

- All nine assets install from the catalog into an empty namespace. Installing Alert-to-Action brings in the three blocks it depends on.
- Reliable outbound delivery, ITSM ticket actions, the MCP shim and the MCP tool policy report healthy after install.
- The release tests of two blocks ran there with nothing sent outside Vantiq: Reliable outbound delivery's in-app approval checks (43 of 43) and ITSM ticket actions 0.1.2 against its built-in mock (22 of 22 tests and 9 of 9 error-path checks).
- A namespace that had never seen the assets joined the catalog with a one-time token, installed, and was refused when it tried to publish into our catalog. A fork of the ITSM asset under another package name loaded, compiled and reported healthy there.
- The source of all nine compiles on 1.45.0 with no errors.

Found and fixed on 8 December: **the scheduled ticket sync didn't run in a new install.** In ITSM ticket actions 0.1.1 the once-a-minute sync job failed on every run in a namespace that had just installed the asset, so status changes made in ServiceNow or Jira were never picked up and Alert-to-Action wasn't told when a ticket closed. The catalog now has 0.1.2, which fixes it; we watched the errors stop in the namespace that showed them. It's the kind of fault only a first install on the released build shows, and there may be others.

Not checked on dev.vantiq.com yet:

- **Anything that calls a model.** We keep no OpenAI key on dev.vantiq.com: every namespace uses its owner's key, and ours there have none. So the five assets that use OpenAI are installed in our namespaces on dev and have never run there. Their tests and the Alert-to-Action demo passed on a 1.45 pre-release server, and on 8 December Alert-to-Action 0.3.1 passed its release tests again (87 of 87) on our build server, which now runs the same 1.45.0 build as dev. That namespace has had the assets for weeks, though, so it doesn't prove a first install. Yours may be the first new install to make a model call, so run the health checks before anything else and tell us what they say.
- The operator screen in a browser on dev, in the Vantiq mobile app, or at phone width anywhere.
- Any real integration: ServiceNow, Jira, SMTP, Teams, Slack and Twilio have only run against mocks.
- Callers with the `user` profile. Everything was run as a namespace developer.

Also true: only the pump pack has been through an AI evaluation, and it missed its pass mark by one case. The security reviews are our own and no outside reviewer has signed them. Nobody outside the build team has installed these yet, so you'd be among the first. Tell us what breaks.

## Terms

No license terms are attached yet. Until they are, the kit is shared so you can evaluate it and work with Vantiq on an opportunity. Talk to us before you build a customer project on it or pass it to anyone else. Nothing here is supported.

## What the kit folder holds

| Folder | Contents |
|---|---|
| `partners/` | This page and the three guides |
| `com.vantiq.accel.*/` | One folder per asset: the source in Vantiq's project format, its `README.md`, `AGENTS.md` and `asset.json` |
| `architectures/`, `recipes/` | The reference architecture and the how-to recipes |
| `standards/` | The authoring standards, the metadata schema and the templates. Section 1 names our own namespaces on the server we built on; yours will differ. |
| `docs/FINDINGS-1.45.md` | Platform behaviour we hit, with workarounds. Most of it was found on pre-release builds, so check a finding on your server before you rely on it. |
| `tools/` | The scripts the guides use: fork, load, and check an asset |
