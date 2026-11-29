# Reference architectures

Resource-level architectures for kinds of systems built on Vantiq 1.45, written from real builds in this program. They belong to the Playbooks class: people read and follow them, and nothing here installs.

Vantiq's [Developer Guides](https://community.vantiq.com/docs/category/developer-guides/) cover general design: services and clients, event storming, single-agent and multi-agent designs, orchestration. A reference architecture here starts where they stop. It names the Vantiq resources and the program's assets a system uses, how they're arranged, what each guarantees, and where 1.45 differs from its documentation, with the FINDINGS id.

| Architecture | Built from | Status |
|---|---|---|
| [Event-to-agent systems](event-to-agent.md) | Alert-to-Action (`com.vantiq.accel.ops.AlertToAction`) 0.3.1, released 2026-11-29 | Up to date with 0.3.0's operator screen, in-app approval and industry packs; every cited name checked on disk on 2026-11-23. Its section 18 lists what 0.3.0 ships unverified. |

Planned, each once a build exists to write it from: command centers, and edge AI once the program has an edge server.

How they're kept:
- Each one names the build and the asset versions it was written from, and says what isn't verified yet.
- A name in `code` must exist in the asset folders, the recipes or `docs/FINDINGS-1.45.md`. Placeholders are said to be placeholders.
- Re-check each one when its source asset ships a new minor version, and on every Vantiq release.
