# Install from the catalog on dev.vantiq.com

About fifteen minutes for the Alert-to-Action demo, less for a single building block. Nobody outside the build team has timed it yet.

## What you need

- An account on dev.vantiq.com and a namespace there where you are a developer or an admin. Use a new namespace for your first install.
- Your own OpenAI API key, for any asset that calls a model. Five of the nine do, and so does the demo. Nothing in the catalog carries a key, and we don't supply one.
- A join token for the catalog. Ask Souhail Meftah or your Vantiq contact. It works once and is sent to you privately.

## 1. Join the catalog

In your namespace, run this procedure once:

```
Broker.connect("<the token>", "https://dev.vantiq.com", false)
```

The IDE's catalog list (Show > Catalogs) should now show `VantiqAccelerators_Catalog` with nine assemblies. Tell us you're connected so we can delete the token. Your connection has its own credentials from then on.

Members can install and subscribe. Publishing into this catalog is reserved for the program's author namespace, so a publish from yours is refused. To publish your own work, host your own catalog: see [FORK.md](FORK.md).

## 2. Store your OpenAI key

In the IDE, go to Administer > Advanced > Secrets and create a Secret named `OpenAIKey` holding your key. Don't put the key anywhere else: not in a procedure, a document or a chat.

The key stays in your namespace. We never see it, and every model call the assets make there is billed to your OpenAI account. Anyone who can run procedures in the namespace spends on it, so use a key with a spending limit. For scale, building and testing all nine assets cost us about $2.25 in OpenAI calls.

Skip this step if you only want the blocks that don't call a model: Reliable outbound delivery, Governed ITSM ticket actions and the MCP short-name shim.

## 3. Install

Every install is one procedure call in your namespace:

```
Subscriber.installAssembly("<assembly name>", "VantiqAccelerators_Catalog", <configuration>)
```

**Install the LLM bindings first** if you want any asset that calls a model:

```
Subscriber.installAssembly("com.vantiq.accel.ai.Foundation", "VantiqAccelerators_Catalog", {openAIKeySecret: "OpenAIKey"})
```

Then run `com.vantiq.accel.ai.Models.healthCheck()`. It makes one small model call and should return `healthy: true`.

Then install what you came for:

| You want | Assembly | Configuration to start with |
|---|---|---|
| The Alert-to-Action demo | `com.vantiq.accel.ops.AlertToAction` | `{demoMode: true}` |
| PII Redaction and Safety Screen | `com.vantiq.accel.guardrails.Guardrails` | `{}` |
| Reliable outbound delivery | `com.vantiq.accel.notify.Hub` | `{}` |
| Governed ITSM ticket actions | `com.vantiq.accel.itsm.TicketActions` | `{syncIntervalSeconds: 0}` while 0.1.1 is the published version; see the first item under "Things that will trip you up" |
| AI evaluators for Vantiq Tests | `com.vantiq.accel.eval.Evaluators` | `{}` |
| Extraction Review Queue | `com.vantiq.accel.intake.DocumentIntake` | `{}` |
| MCP short-name shim | `com.vantiq.accel.mcp.ServerKit` | `{}` |
| MCP tool policy | `com.vantiq.accel.mcpclient.ClientKit` | `{}` |

Installing Alert-to-Action also installs the safety screen, outbound delivery and ticket actions on their defaults: no message channel switched on, and tickets kept in a mock inside Vantiq. In demo mode nothing leaves your namespace except the calls to OpenAI.

Each asset installs a `README.md` you can open in the IDE's document list. It lists every setting, what the asset stores, and what it needs permission to do. Each also has a `healthCheck()` that names what's wrong in plain words.

## 4. Check, then run the demo

Run `com.vantiq.accel.ops.AlertToAction.healthCheck()`. For the demo it must return `healthy: true` with `demo.offline: true`.

Then follow "Setup" from step 5 in the field kit, which is installed as the document `com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md`. The operator screen opens at:

```
https://dev.vantiq.com/ui/rtc/index.html?run=com.vantiq.accel.ops.OperatorScreen&targetNS=<your namespace>
```

Press Start demo yourself, signed in as a developer of the namespace. Only the person who started the demo can approve its ticket.

## Things that will trip you up

- **The ticket sync fails every minute in a new install (ticket actions 0.1.1).** You'll see `Cannot get property 'lastSyncAt' on null object` from `com.vantiq.accel.itsm.Tickets.scheduledSync` in the namespace's errors, once a minute. Until the fixed version is in the catalog, install `com.vantiq.accel.itsm.TicketActions` with `{syncIntervalSeconds: 0}`, also after Alert-to-Action has installed it for you: installing it again with that setting is safe and stops the errors. Then call `com.vantiq.accel.itsm.Tickets.syncNow()` whenever you want ticket changes read back. We checked both on 8 December.
- **Installing a dependent asset before the LLM bindings.** The install fails with `io.vantiq.assembly.dependents.install.failed`, and it leaves an empty project of that name behind. Install `com.vantiq.accel.ai.Foundation` with its Secret, then run the same install again. We checked that recovery on 8 December.
- **A 504 from the Alert-to-Action install.** That install takes longer than the server's gateway waits. The install carries on and finishes. Wait a minute and run `healthCheck()` before you try again.
- **A health check that can't find the Secret.** With no key in the namespace, the checks of the five model-calling assets return `healthy: false` and an error saying the `secrets` resource `OpenAIKey` could not be found. Create the Secret, then install `com.vantiq.accel.ai.Foundation` again, in case the model definitions read the Secret before it existed.
- **Changing the OpenAI key later.** The model definitions keep the value they first read. After you change the Secret, install `com.vantiq.accel.ai.Foundation` again.
- **Uninstalling.** Uninstalling an asset also removes the assets it depends on if nothing else uses them, with their data and settings. Installing over the top is safe; uninstalling in a namespace you care about isn't.
- **Updates.** When we publish a new version, install the asset again with the same configuration.

## Joining without a token

Vantiq can register a catalog as shared for a whole server, and then any namespace joins with:

```
Broker.connectToSharedCatalog("VantiqAccelerators_Catalog", false, false)
```

This catalog isn't registered that way yet. It takes a system administrator of dev.vantiq.com, and until that's done the token is the only way in.
