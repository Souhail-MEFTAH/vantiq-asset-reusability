# Connecting your namespace to the asset catalog

For a field engineer who wants to install the assets. It takes about five minutes and needs two people: you and the program owner, Souhail Meftah.

## What you need

- An account on test.vantiq.com, and a namespace there where you are a developer or an admin.
- An OpenAI key, which you'll put in a Secret in that namespace. The assets call OpenAI for the AI steps, in demo mode too.

## Steps

1. **Ask Souhail for a bootstrap token.** He creates a one-time token in the catalog's namespace and sends it to you directly. Don't post it in a channel or a ticket.
2. **Connect.** In your namespace, run the procedure `Broker.connect("<the token>", "https://test.vantiq.com", false)`.
3. **Tell Souhail it worked.** He deletes the bootstrap token. Your connection keeps its own tokens, so nothing breaks.
4. **Install.** Follow "Setup" in the [Alert-to-Action field kit](../com.vantiq.accel.ops.AlertToAction/documents/com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md), with `AssetReusability_Catalog` as the catalog name. It installs five assets in order and ends with a health check.

## Good to know

- This is a pre-release server, and its build changes without notice. If something that worked yesterday fails today, tell us before you debug it: it may be the platform.
- You'd be among the first to install into a namespace that has never had the assets. We've only installed into our own, so tell us what happens.
- Don't uninstall an asset in a namespace whose data you care about. Uninstalling one also removes the assets it depends on, with their data. Reinstalling over the top is safe.

## For the program owner

The token and the connection steps are in the [authoring standards](../standards/ASSET_STANDARDS.md), section 1. In short: insert a token into `system.tokens` in `AssetReusability_Catalog` with the groups `AssetReusability_Catalog.user` and `AssetReusability_Catalog.brokerMember__system`, send it privately, and delete it once the member has connected. The server ignores the expiry you ask for and issues a 30-day token, so the delete matters.
