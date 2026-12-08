# Connecting your namespace to the asset catalog

For a field engineer who wants to install the assets. It takes about five minutes and needs two people: you and the program owner, Souhail Meftah. Partners have their own page, [partners/INSTALL.md](../partners/INSTALL.md), with the same steps and more on what to install.

## What you need

- An account on dev.vantiq.com, and a namespace there where you are a developer or an admin. A new namespace is best for a first install.
- Your own OpenAI key, which you'll put in a Secret in that namespace. The assets call OpenAI for the AI steps, in demo mode too, and the calls are billed to that key. The program doesn't supply one.

## Steps

1. **Ask Souhail for a join token.** It's created in the catalog's namespace, works once, and comes to you directly. Don't post it in a channel or a ticket.
2. **Connect.** In your namespace, run the procedure `Broker.connect("<the token>", "https://dev.vantiq.com", false)`.
3. **Tell Souhail it worked.** The join token is then deleted. Your connection keeps its own tokens, so nothing breaks.
4. **Install.** Follow "Setup" in the [Alert-to-Action field kit](../com.vantiq.accel.ops.AlertToAction/documents/com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md), with `VantiqAccelerators_Catalog` as the catalog name. It installs five assets in order and ends with a health check. If the field kit you're reading still names `AssetReusability_Catalog` or test.vantiq.com, use the dev names from this page.

## Good to know

- dev.vantiq.com runs release 1.45.0. The assets were built on a pre-release server, and on dev we've checked that all nine install and that the four with no model calls report healthy. We keep no key of our own on dev, so nothing that calls a model has been run there by us: yours may be the first. If something fails, tell us before you debug it.
- Known defect in a new install: the scheduled ticket sync in ITSM ticket actions 0.1.1 fails every minute. After the field kit's setup, install `com.vantiq.accel.itsm.TicketActions` again with `{syncIntervalSeconds: 0}` and call `com.vantiq.accel.itsm.Tickets.syncNow()` when you want ticket changes read back. The [partner install guide](../partners/INSTALL.md) has the details.
- You can publish nothing into this catalog: members install and subscribe only.
- The Alert-to-Action install can come back with a 504 while it carries on and finishes on the server. Wait a minute and run its `healthCheck()` before trying again.
- You'd be among the first to install into a namespace that has never had the assets. Apart from one scratch namespace, we've only installed into our own, so tell us what happens.
- Don't uninstall an asset in a namespace whose data you care about. Uninstalling one also removes the assets it depends on, with their data. Reinstalling over the top is safe.

## For the program owner

Run `python -I tools/catalog_admin.py --target dev join-token <who it's for>` in a terminal of your own. It prints the token and the `Broker.connect` line once, and refuses to run where its output would be captured. Send the token privately. When the member has connected, `tokens` lists what's outstanding and `revoke <name>` deletes it. The server ignores the expiry you ask for and issues a 30-day token, so the delete matters.

Underneath, the script inserts a token into `system.tokens` in `VantiqAccelerators_Catalog` with the groups `VantiqAccelerators_Catalog.user` and `VantiqAccelerators_Catalog.brokerMember__system`. The same steps for the catalog on test.vantiq.com are in the [authoring standards](../standards/ASSET_STANDARDS.md), section 1.
