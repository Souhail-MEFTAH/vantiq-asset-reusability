# Contributing an asset

Two kinds of contribution, and they're handled differently.

## A fix or an improvement to one of ours

Send it to Souhail Meftah or your Vantiq contact: what you changed, why, and how you checked it. A diff against the kit's source is the easiest thing for us to take. We decide whether it goes into the next version, and it ships under our package name with our tests run again.

Bug reports count. Say which server you were on, what you did and what came back, and include the asset's `healthCheck()` output.

## An asset of your own

This is the path in section 17 of the [authoring standards](../standards/ASSET_STANDARDS.md). In short:

1. **Agreement first.** The accelerator license and contributor agreement don't exist yet. Until legal has written them there are no partner listings, and we'd sooner say so than take your work without terms.
2. **Your package, your catalog.** Build under `com.<your company>.accel.<domain>`, never `com.vantiq.accel`, and publish to a catalog you host. [FORK.md](FORK.md) covers both.
3. **The same bar as ours.** For a listing we run what we run on our own assets:
   - `python -I tools/check_assets.py <the asset's folder>` passes, which means it has a valid `asset.json`, a README with a "Privileges and data" section, an `AGENTS.md` that matches the code, and a `NOTES.md` with its security review.
   - It installs into a namespace that has never held it.
   - Its `healthCheck()` reports healthy and its release tests pass.
   - It has been through the security review in section 14, and the AI evaluation in section 15 if it calls a model.
4. **A short demo** that shows the asset doing what its listing says.
5. **Listed as Partner Supported.** Your organization and support contact go in `asset.json`. You support it; Vantiq doesn't.
6. **Re-checked each release.** An asset that fails for more than one release is deprecated.

Before you build, check that Vantiq doesn't already do the job. Section 13 of the standards has the check we run on our own ideas, and it has retired two of our assets: what they did turned out to be a few lines of configuration, and they're now recipes.

## What makes an asset worth listing

From what we've learned building these:

- It does one job that several projects need, and it says plainly what it doesn't do.
- It installs with defaults that can't send anything outside the namespace. Real channels and real systems are switched on by configuration.
- Its `healthCheck()` tells a stranger what to fix.
- A person approves anything an AI proposes that changes another system.
- Nobody has to read the source to install it.
