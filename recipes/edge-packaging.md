# Edge packaging

Run the accelerator assets on a Vantiq Edge server: which edge package each one needs, and how to install them there.

## Replaces

The planned "Edge packaging variants", separate builds of each asset for Vantiq Edge. The out-of-the-box audit (2026-10-24) found them to be native parts wired together.
- The same assemblies install on an edge server through a catalog or the Deployment Tool, so nothing needs repackaging.
- Product already defines the two edge packages.
- What was missing is a note on which asset needs which package. This recipe supplies it.

## What you need

- A Vantiq Edge server, 1.45 or later. Choose the package by what the assets need:

  | Package | Hardware | AI services |
  |---|---|---|
  | Docker | x86-64, 16 GB RAM, 64 GB storage | GenAI Flow Service, Qdrant, Unstructured API and AI Assistant included |
  | Executable JAR | ARM or x86, 8 GB RAM | **None:** server and MongoDB only |

- A catalog that allows edge connections, and a token for it.
- The Secrets each asset needs, created on the edge server by you.

## Which package each asset needs

LLM calls go through the GenAI Flow Service (FINDINGS F12), so any asset that calls a model needs the Docker package.

| Asset | Docker (16 GB) | JAR (8 GB) | Disconnected site |
|---|---|---|---|
| Accelerator LLM bindings (AI Foundation) | Yes | No: no GenAI Flow Service | Needs a local model. See the [LLM provider variants](llm-provider-variants.md) recipe (a custom LangChain class, such as an OpenAI-compatible local server) |
| MCP short-name shim (MCP Server Kit) | Yes | Probably; it uses no AI, but MCP servers on an edge are untested | Clients must reach the edge's `/mcp/` endpoint |
| MCP tool policy (MCP Client Kit) | Yes | No: its generated procedures are GenAI flows | Only MCP servers on the local network |
| Extraction Review Queue (Document Intake) | Yes | No | Needs a local model that reads documents and images |
| PII Redaction and Safety Screen (Guardrails) | Yes | No as installed: the assembly holds GenAI procedures. The `patterns` engine itself makes no LLM call. | `patterns` works offline; `categorize` needs a local model |
| Reliable outbound delivery (Notification Hub) | Yes | Should; it uses only sources | Outbound email, Teams, Slack, SMS and push need internet. Approval replies over Teams and Slack also need the Azure Bot to reach the edge's messaging endpoint, which a firewall usually blocks. |

"Should" means it matches what the package contains, but hasn't been run on an edge server.

## Steps

### 1. Let the catalog accept edge servers

In the namespace that hosts the catalog, create the catalog with edge connections allowed. The Catalog Reference Guide covers this under "Enabling Edge Connections":

```
Broker.createCatalog(name: "AcmeAccelerators", allowEdge: true)
```

### 2. Connect the edge server to the catalog

On the edge server, connect over VQS, as the guide's "Connecting From an Edge Installation" section describes:

```
Broker.connect(token: <a catalog token you created in the IDE>, uri: "https://<cloud server>", useVQS: true)
```

Create the token by hand and delete it once the connection exists. Creating a token through the API ignores the requested type and expiry (bug B4).

### 3. Install the assets as usual

```
Subscriber.installAssembly(assemblyName: "com.vantiq.accel.ai.Foundation", catalogName: "AcmeAccelerators", configuration: {openAIKeySecret: "OpenAIKey"})
```

- Install the LLM bindings first, then the assets that depend on them.
- On a single edge server, set any `replicationFactor` configuration property to 1, as the Server Development Standards recommend. The assets that offer one take it at install.
- To push a whole set to many nodes, use the Deployment Tool instead. Tick "deploy as an assembly" and use "Edit Assembly Configuration". Since 1.45 it deploys dependent projects automatically.

### 4. Check each asset

Run each asset's `healthCheck()` on the edge server. Each reports what it can't reach, such as the GenAI Flow Service, an LLM or a source.

## Verify

What to check on an edge server:
1. The catalog connects over VQS, and `Subscriber.installAssembly` installs AI Foundation.
2. On Docker, `com.vantiq.accel.ai.Models.healthCheck()` is healthy with your model.
3. On the JAR, Reliable outbound delivery installs and passes `healthCheck()` with `testMode` on.
4. An MCP client reaches a server created by the MCP short-name shim at `https://<edge>/mcp/<server>`.

### What was run

**Nothing.** No edge server was available on 2026-10-25. The package contents and steps come from Vantiq's documentation and the audit. Every row marked "Should" or "untested" above needs a run on a real edge server before you promise it to a customer.

## Migrating

There was no edge variant to migrate from.

## Limits on 1.45

- The JAR edge package has no AI services, so no asset that calls a model runs on it.
- Approval replies over Teams and Slack need the Azure Bot to reach the edge server, which is unusual behind a site firewall. Use email replies over IMAP there.
- A disconnected site needs local models, local MCP servers and local copies of any web assets.

## Sources

- [Vantiq Edge Reference Guide](https://dev.vantiq.com/docs/system/vantiqedge/index.html): the packages and what they contain.
- [Catalog Reference Guide](https://dev.vantiq.com/docs/system/broker/index.html): "Enabling Edge Connections" and "Connecting From an Edge Installation".
- [Deployment Tool User's Guide](https://dev.vantiq.com/docs/system/deploymentuser/index.html).
- [Server Development Standards](https://community.vantiq.com/docs/vantiq-developers-guide-series-server-development-standards/): replication factor 1 at the edge.
- [Release notes](https://test.vantiq.com/docs/system/releasenotes/index.html): edge connections (1.37), and the Deployment Tool deploying dependent projects (1.45).
- `research_notes/OOTB audit/blueprints_twin_existing.md`, section 3, and `docs/FINDINGS-1.45.md` (F12, B4).
