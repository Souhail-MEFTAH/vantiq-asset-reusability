# Connecting MCP clients to a Vantiq MCP server

How to connect Claude, GitHub Copilot and Cursor to a server created with `com.vantiq.accel.mcp.ServerKit.exposeService`. Every client needs the same two things:

| You need | Where to get it |
|---|---|
| **Endpoint** | The `endpoint` returned by `exposeService` or `describeServer`, in the form `https://<vantiq host>/mcp/<server name>`, for example `https://test.vantiq.com/mcp/com.acme.OrdersMcp`. |
| **Access token** | A Vantiq access token **for the namespace that holds the server**, sent as `Authorization: Bearer <token>`. |

The transport is Streamable HTTP. The server authenticates with a static bearer token; it doesn't use OAuth.

## 1. Create the access token

- The endpoint looks the server up in the **token's namespace**, so use a token for the namespace that holds the server. A token that can reach several namespaces can pick one with the header `X-Target-Namespace: <namespace>` instead. A server that isn't in that namespace gets an HTTP 400: `system.mcpservers resource could not be found`, or, when the namespace holds several MCP servers, a misleading `More than one instance of type: ArsMcpServer ... was found`.
- It needs at least the **user** profile in the namespace and **expandedUser** in `system`, plus any profile the exposed procedures need.
- Create one token per person or client so you can revoke them one at a time. Use the namespace's access-token page in the Vantiq IDE, or the CLI's `setupToken` command (Vantiq 1.44 and later).
- Treat the token like a password. Keep it in an environment variable or a secret prompt, as the examples below do, and never commit it.

## 2. Check the server before configuring a client

```bash
export VANTIQ_TOKEN="<your token>"
curl -s -X POST "https://test.vantiq.com/mcp/com.acme.OrdersMcp" \
  -H "Authorization: Bearer $VANTIQ_TOKEN" \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"check","version":"1"}}}'
```

A working server returns `serverInfo` and your instructions document. For an interactive check, the MCP Inspector (`npx @modelcontextprotocol/inspector`) can connect to the same URL with the same header.

In the examples below, replace `com.acme.OrdersMcp` with your server name and give each client a **short server key** such as `orders`. Some clients count the key toward a tool-name length limit (see [Tool names](#tool-names)).

## 3. Claude Code (CLI, and the Code tab in Claude Desktop)

Add the server with the token kept in an environment variable. The single quotes stop the shell expanding it, so the config stores the reference rather than the token:

```bash
claude mcp add --transport http orders https://test.vantiq.com/mcp/com.acme.OrdersMcp \
  --scope user --header 'Authorization: Bearer ${VANTIQ_TOKEN}'
```

Or share it with a project through `.mcp.json` at the repository root:

```json
{
  "mcpServers": {
    "orders": {
      "type": "http",
      "url": "https://test.vantiq.com/mcp/com.acme.OrdersMcp",
      "headers": { "Authorization": "Bearer ${VANTIQ_TOKEN}" }
    }
  }
}
```

- `--scope local` (the default) is just you in this project; `project` writes `.mcp.json` for everyone; `user` is just you, in every project.
- `"type": "http"` is required. Claude Code rejects an entry that has a `url` but no type.
- If `VANTIQ_TOKEN` isn't set, the server loads with the literal text `${VANTIQ_TOKEN}` and shows a warning in `claude mcp list`. Set the variable and restart.
- Check the connection with `/mcp` inside Claude Code.

Source: code.claude.com/docs/en/mcp

## 4. Claude Desktop and claude.ai

Custom connectors run from Anthropic's cloud, so the Vantiq server must be reachable from the internet.

**Option A: custom connector with a request header (beta).** Go to Settings > Connectors > Add custom connector. If the form has a **Request headers** section, set Authentication to **No sign-in** and add the header `authorization` with the value `Bearer <token>`. Claude doesn't add the `Bearer ` prefix for you. Request headers are a beta offered to a limited set of organizations. On Team and Enterprise plans, Owners add the connector under Organization settings > Connectors, and every member then shares that one token. Header values can't be edited later; remove the connector and add it again.

**Option B: the `mcp-remote` bridge (Claude Desktop only).** If there's no Request headers section, run the community `mcp-remote` npm package as a local bridge. It needs Node 18 or later and connects from the user's own machine. Open Settings > Developer > Edit Config and add the server to `claude_desktop_config.json`.

macOS or Linux:

```json
{
  "mcpServers": {
    "orders": {
      "command": "npx",
      "args": ["-y", "mcp-remote@latest", "https://test.vantiq.com/mcp/com.acme.OrdersMcp",
               "--transport", "http-only", "--header", "Authorization: Bearer ${VANTIQ_TOKEN}"],
      "env": { "VANTIQ_TOKEN": "<token>" }
    }
  }
}
```

Windows: spaces inside `args` get mangled, so put the space in an environment value instead:

```json
{
  "mcpServers": {
    "orders": {
      "command": "npx",
      "args": ["-y", "mcp-remote@latest", "https://test.vantiq.com/mcp/com.acme.OrdersMcp",
               "--transport", "http-only", "--header", "Authorization:${AUTH_HEADER}"],
      "env": { "AUTH_HEADER": "Bearer <token>" }
    }
  }
}
```

Fully restart Claude Desktop after editing. Option B stores the token in plain text in the config file. `mcp-remote --header-file` keeps it in a separate file instead.

Without either option there's no way to send a static token from claude.ai on the web, and putting the token in the URL isn't supported.

Sources: claude.com/docs/connectors/custom/add-unlisted, claude.com/docs/connectors/building/authentication, github.com/geelen/mcp-remote

## 5. GitHub Copilot

**VS Code: `.vscode/mcp.json`.** Note that the top-level key is `servers`. VS Code prompts for the token once and keeps it in its secret store, so it never appears in the file:

```json
{
  "inputs": [
    { "type": "promptString", "id": "vantiq-token", "description": "Vantiq access token", "password": true }
  ],
  "servers": {
    "orders": {
      "type": "http",
      "url": "https://test.vantiq.com/mcp/com.acme.OrdersMcp",
      "headers": { "Authorization": "Bearer ${input:vantiq-token}" }
    }
  }
}
```

- Start the server from the **Start** link above the entry, or run **MCP: List Servers**. The workspace must be trusted.
- Recent VS Code builds default to a "Copilot harness" that doesn't forward `${input:...}` servers. That harness reads a workspace-root `.mcp.json` (top-level key `mcpServers`, plus `"tools": ["*"]`) with `"Authorization": "Bearer ${VANTIQ_TOKEN}"` instead. Vendor docs don't confirm that VS Code itself expands the variable in that file, so test it in your build. The `inputs` form above works in the Local harness.
- **Copilot Business or Enterprise:** an org or enterprise admin must turn on the **MCP servers in Copilot** policy, which is off by default. If the org uses an MCP allowlist, it must include the Vantiq URL.
- A chat request can use at most 128 tools.

**JetBrains IDEs:** in Copilot Chat agent mode, open the tools icon, then **Add MCP Tools**. Headers go under `requestInit`:

```json
{
  "servers": {
    "orders": {
      "url": "https://test.vantiq.com/mcp/com.acme.OrdersMcp",
      "requestInit": { "headers": { "Authorization": "Bearer <token>" } }
    }
  }
}
```

The documented example hard-codes the token. Whether JetBrains supports a secret prompt or environment variables isn't documented.

**Visual Studio 2022 17.14 or later:** reads `%USERPROFILE%\.mcp.json` or `<solution>\.mcp.json` in the same `servers` format. Microsoft's docs only show URL plus OAuth, so check that `headers` works in your version before relying on it.

Sources: code.visualstudio.com/docs/agents/reference/mcp-configuration, docs.github.com/en/copilot/how-tos/context/model-context-protocol/extending-copilot-chat-with-mcp, learn.microsoft.com/en-us/visualstudio/ide/mcp-servers

## 6. Cursor

Use `.cursor/mcp.json` in the project, or `~/.cursor/mcp.json` for all projects. Cursor's variable syntax is `${env:NAME}`, not Claude Code's `${NAME}`:

```json
{
  "mcpServers": {
    "orders": {
      "url": "https://test.vantiq.com/mcp/com.acme.OrdersMcp",
      "headers": { "Authorization": "Bearer ${env:VANTIQ_TOKEN}" }
    }
  }
}
```

- Set `VANTIQ_TOKEN` where the Cursor process can see it, then restart Cursor.
- Turn the server on under Customize > MCPs. Tool calls ask for approval by default.
- Team admins can restrict servers with an MCP allowlist under Team Settings > MCP Configuration.

Source: cursor.com/docs/mcp

## Tool names

| Client | Limit |
|---|---|
| Claude (API, Desktop, claude.ai) | Tool names must be 1 to 128 characters from `a-z A-Z 0-9 _ -`. |
| Claude Code | `mcp__<server key>__<tool>` must be 128 characters or fewer. Longer tools are silently left out. |
| VS Code Copilot | IDs are cut to 64 characters, including a prefix of up to 18 characters, so long names can be cut short or collide. This comes from VS Code's source code, not its docs. |
| Cursor | Server key plus tool name should be 60 characters or fewer, or tools may be filtered out. This comes from Cursor forum staff, not the docs. |

The kit's default `short` tool naming (`getOrder`) stays well inside every limit. With `qualified` naming, names like `com_acme_Orders_getOrder` can pass 45 characters for long package names. Use a short server key, or switch back to `short`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `HTTP 401 {"error": "Authentication failed"}` | The token is wrong, expired or revoked. Create a new one. |
| `HTTP 400 ... system.mcpservers resource could not be found`, or `More than one instance of type: ArsMcpServer ... was found` | The token belongs to a different namespace than the server, or the server name in the URL is wrong. Check it with `ServerKit.listServers()` in the server's namespace. A token that reaches several namespaces can add the header `X-Target-Namespace: <namespace>`. |
| The `curl` check works, but the client can't connect or reports a protocol-version or handshake error | The `curl` check uses the `initialize` handshake of the 2025 MCP revisions. MCP 2026-07-28 drops `initialize`. A protocol probe of a kit server (FINDINGS O11) also sent `tools/list` and `tools/call` without `initialize`, and both worked, but `server/discover` isn't implemented, so a client that requires it fails. No client built only for 2026-07-28 has been tried against Vantiq 1.45. Use a client that supports both revisions (the official MCP SDK v2 clients fall back to `initialize`), or set the client to an earlier protocol version if it lets you. |
| A tool is missing or out of date | The service's interface changed after `exposeService` ran. Run `describeServer`; it lists the drift. Then run `exposeService` again. |
| Tool call returns `io.vantiq.mcp.tool.required.missing` | The client left out a required argument. The tool's `inputSchema` lists the required ones. |
| Tool call returns an authorization error | The token can reach the server, but not the data the procedure uses. Add the needed profile to the token, or give the procedure explicit `profiles`. |
| Prompt fails with `Prompt '...' not found` | The prompt template document name contains `/`. Copy the template to a flat name and run `exposeService` again. |
