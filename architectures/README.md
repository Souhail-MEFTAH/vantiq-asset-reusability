# Reference architectures

Resource-level architectures for kinds of systems built on Vantiq 1.45, written from real builds in this program. They belong to the Playbooks class: people read and follow them, and nothing here installs.

Vantiq's [Developer Guides](https://community.vantiq.com/docs/category/developer-guides/) cover general design: services and clients, event storming, single-agent and multi-agent designs, orchestration. A reference architecture here starts where they stop. It names the Vantiq resources and the program's assets a system uses, how they're arranged, what each guarantees, and where 1.45 differs from its documentation, with the FINDINGS id.

| Architecture | Built from | Status |
|---|---|---|
| [Event-to-agent systems](event-to-agent.md) | Alert-to-Action (`com.vantiq.accel.ops.AlertToAction`) 0.2.0, a release candidate | Written 2026-11-15 from the asset's files, and updated that day for its ticket and closure changes, which aren't compiled on the server yet; every cited name checked on disk. Its evaluation figures are from run 5 and change when run 6 runs. |

Planned, each once a build exists to write it from: command centers, and edge AI once the program has an edge server.

How they're kept:
- Each one names the build and the asset versions it was written from, and marks what may still change.
- A name in `code` must exist in the asset folders, the recipes or `docs/FINDINGS-1.45.md`. Placeholders are said to be placeholders.
- Re-check each one when its source asset ships a new minor version, and on every Vantiq release.
