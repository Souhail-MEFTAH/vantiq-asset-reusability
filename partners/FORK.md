# Fork an asset and host your own catalog

Use this when you need to change an asset for a customer and own the result. You end up with a copy under your package name, in your namespace, published to a catalog you control, on whichever Vantiq 1.45 server the project runs on.

The steps below were run on dev.vantiq.com (1.45.0) on 8 December 2026 with the ITSM ticket actions asset: the copy loaded, compiled with no errors and reported healthy. Hosting a second catalog and publishing the copy to it weren't part of that run.

## What you need

- The kit folder, and Python 3.9 or later for the scripts in `tools/`.
- A namespace to build in (your author namespace) and one to install into (a consumer). Don't build in the namespace that hosts the catalog.
- One way to load a project folder into Vantiq: the Vantiq CLI, or the kit's loader if you already connect to Vantiq through its MCP endpoint.

## 1. Copy the asset under your package

```
python -I tools/rename_package.py --to com.acme.accel --out ../acme-assets com.vantiq.accel.itsm.TicketActions
```

This writes `../acme-assets/com.acme.accel.itsm.TicketActions/`, with the package renamed in every file and path. It leaves out our build notes and test history and starts an empty `NOTES.md` for yours. In `asset.json` it clears the verification record, the owner and the badges, sets the stage back to Development, and records which version you forked from.

Rename under your own root. `com.vantiq.accel` and `io.vantiq` are Vantiq's, and the script refuses them.

**Dependencies.** Only the folders you name are renamed. A forked Alert-to-Action still depends on Vantiq's safety screen, outbound delivery, ticket actions and LLM bindings by their original names, and expects to install them from the catalog named in its project file. You have two choices:

- Keep depending on ours. Your consumers join both catalogs: yours for your fork, ours for the dependencies. The kit's project files already name our catalog on dev.vantiq.com, `VantiqAccelerators_Catalog`, and a dependency you don't fork keeps that name. This only works on a server where our catalog is hosted.
- Fork the dependencies in the same run and name your catalog, so nothing points back at us:

```
python -I tools/rename_package.py --to com.acme.accel --catalog Acme_Catalog --out ../acme-assets com.vantiq.accel.ops.AlertToAction com.vantiq.accel.guardrails.Guardrails com.vantiq.accel.notify.Hub com.vantiq.accel.itsm.TicketActions com.vantiq.accel.ai.Foundation
```

A catalog's name is the name of the namespace that hosts it, so decide that name before you fork.

## 2. Load the copy into your author namespace

With the Vantiq CLI, which every server offers at `/downloads/vantiq.zip`:

```
vantiq -b https://<your server> -t <your token> -n <author namespace> import metadata -d ../acme-assets/com.acme.accel.itsm.TicketActions
```

Or with the kit's loader. It uses the MCP connection described in `tools/targets.json`: add an entry for your server and namespaces there, and a connection of that name to `.mcp.json`.

```
python -I tools/deploy_project.py ../acme-assets/com.acme.accel.itsm.TicketActions --target <your target> --namespace <author namespace>
```

The loader points every dependency at the catalog in your target, or at `--catalog`. If you kept some dependencies on our catalog, add `--keep-catalogs` so it leaves the names alone.

Neither deletes anything. When a project depends on another assembly, saving it in the author namespace can report `io.vantiq.assembly.dependents.install.failed` and save anyway; the loader checks the project is there and says so.

Then run the asset's `healthCheck()` in the author namespace before you change anything, so you know your starting point works.

## 3. Host a catalog

In the namespace that will host it:

```
Broker.createCatalog("<that namespace's name>", false)
```

A new catalog lets every member publish and remove entries. Restrict it before you invite anyone: set the catalog's `catalogPermissions` so members can install and subscribe only, and give your author namespace publish rights on its member record. `tools/catalog_admin.py permissions --apply` does both for the catalog in your target.

Connect your author and consumer namespaces. `tools/catalog_admin.py join-token <label>` issues a one-time token and prints the `Broker.connect` line to run in the member. Revoke each token once it has been used: the server keeps a token for about 30 days whatever expiry you ask for.

## 4. Publish and install

From the author namespace:

```
Publisher.publishAssembly("com.acme.accel.itsm.TicketActions", "<catalog>", "<what changed>")
```

From a consumer:

```
Subscriber.installAssembly("com.acme.accel.itsm.TicketActions", "<catalog>", {})
```

Install into a namespace that has never held the asset before you tell a customer it installs. To ship an update, publish again and have consumers install again.

## Before you ship your fork

- Run `python -I tools/check_assets.py ../acme-assets/com.acme.accel.itsm.TicketActions`. On a fresh fork it passes with two warnings, no owner and no verifications, and both are yours to fill in. Give it the folder: run with no folder inside the kit, it checks our nine and reports each one's build notes as missing, because the kit leaves them out.
- Run the asset's own tests. Outbound delivery, ticket actions, the MCP tool policy and Alert-to-Action each carry a `tests/` folder with their release suite. The suites were written against our namespaces, so expect to change names before they run in yours.
- If the asset calls a model and has an `eval/` folder, run that evaluation set after any change to a prompt, a model or a pack. A prompt change that looks harmless can move the results.
- Read the "Privileges and data" section of the asset's README and check it still describes your version.
- Keep `AGENTS.md` current. It's what an AI coding assistant reads before it touches the asset, and a stale one produces confident wrong changes.

The [authoring standards](../standards/ASSET_STANDARDS.md) hold the rules we build to. Sections 2 to 9 are the technical ones.
