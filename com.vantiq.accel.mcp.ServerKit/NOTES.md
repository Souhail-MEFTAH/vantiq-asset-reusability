# MCP short-name shim, formerly MCP Server Kit (com.vantiq.accel.mcp.ServerKit): release notes

Earlier versions (0.1.0 and 0.1.1) were built in the coordinator session; their findings are F4, F5, F17, F19 to F21 and B1, B3 and B5 in `docs/FINDINGS-1.45.md`.

## 0.1.4 (2026-11-15 UTC): AGENTS.md shipped, documentation only

- **AGENTS.md:** the root `AGENTS.md`, context for AI coding assistants, now ships as the visible document `com/vantiq/accel/mcp/ServerKit/AGENTS.md` ("Context for AI coding assistants: interface, configuration, pitfalls."). The README points to it, and its own list of visible resources now includes it.
- **Title:** "MCP short-name shim", the `asset.json` title, replaces "MCP Server Kit" in the README title, the project description, the service description, the `listServers` and `removeServer` interface descriptions, and the heading of this file.
- **Doc errors fixed** (`docs/ASSISTANT-CONTEXT-REVIEW.md`):
  - README: the `allowedServicePrefixes` default said "none (any service)". It now says platform services (`io.vantiq.*`, `system.*`) and the kit itself are always blocked.
  - The setting's description in the project now gives the prefix example with its trailing dot, `"com.acme.public."`, and says it's a plain prefix match.
  - The README dated 0.1.3 to 2026-10-26. It's 2026-10-27, the UTC date of the publish (03:39:05Z in the catalog) used here and in `asset.json`.
  - `CLIENT_SETUP.md`, the troubleshooting row on protocol errors: it said only the `initialize` flow was tested. The O11 probe also ran `tools/list` and `tools/call` without `initialize`, and it now says so.
  - README, Tool naming: it said an `Any` parameter gets no `type`. It gets `object` (see the open issue below), and the README now says so, as AGENTS.md does.
  - `asset.json`'s 0.1.3 verification cited a reinstall and a `healthCheck` that this file didn't record. It now lists only the install, which the security review's checks of the installed service in Test2 show. Test2's copy of the project was rewritten at 03:39:20Z on 2026-10-27, 15 seconds after the publish.
- **Left for the next code release** (this release changes no code):
  - **Open:** `Any` parameters are advertised as `object`. `ServerKit_toJsonSchema.vail` tests `type == "Any"`, but a service interface stores an `Any` parameter with no `type` (E13; every untyped parameter in this repo's service files has none), so the branch never runs and the parameter falls through to `object`, or an array of `object`. A client may then refuse to send a String for it (I6). The 0.1.2 test above saw no `type`, but didn't record how that scratch interface stored the parameter. Fix: treat a missing `type` as `Any`, then recheck with a scratch service. It changes the tool schemas existing servers get on their next `exposeService`, so it needs a release note.
  - `kitVersion` in `exposeService` and `healthCheck` still reads 0.1.3.
  - The procedure comments of `listServers` and `removeServer`, and three messages in `exposeService` and `removeServer`, still say "MCP Server Kit".
- No behaviour, setting or interface changes. Saving the service in Test didn't touch its procedures: none was modified after 2026-10-27, and none has `vailErrors`.

| Check | Result |
|---|---|
| `tools/check_agents_md.py`, and the older `assistant-context-check` scripts | No errors and no warnings |
| Publish from Test | `Publisher.publishAssembly` at 20:28:16Z with a change log: catalog revision 5, description ends "Version 0.1.4." |
| GenAI flow imports in Test2 | All 58 flows had the same `imports`, script, `ars_version` and modified time just before the install and after it |
| Install in Test2 | Plain `Subscriber.installAssembly` with `{}` at 20:28:29Z, under the Test2 lock. The installed project reads 0.1.4 with AGENTS.md visible and the corrected setting description; the installed README, CLIENT_SETUP.md and AGENTS.md match the repository |
| Configuration | One `system.assemblyconfigs` record, read by name: `{}` before and after, same `_id`. The overlays on `exposeService` and `healthCheck` still hold `defaultToolNaming: short` and `allowedServicePrefixes: []` |
| `healthCheck` | Healthy; `EchoToolsMcp` kept, healthy with 2 tools; `kitVersion` 0.1.3, as expected |

## 0.1.3 (2026-10-27 UTC): v1.0 gate preparation, documentation only

- README: a "Privileges and data" section and three Security notes:
  - annotations are hints, not enforcement;
  - set `allowedServicePrefixes` at install;
  - tool text is published content.
- `kitVersion` is 0.1.3 in `exposeService` and `healthCheck`.
- There are no behaviour changes. The kit makes no model calls, so the AI-evaluation gate doesn't apply.

## Security review (standards v1.0 §14)

- Asset: com.vantiq.accel.mcp.ServerKit 0.1.3
- Build checked: 1.45.0-SNAPSHOT commit 59dfc4d (built 2026-10-22), on 2026-10-27 UTC, in AssetReusability_Test2
- Prepared by: the coordinator session, which built the asset
- Status: Ready for sign-off
- Reviewer: ____________ (not the builder)
- Decision: pass / pass with findings / fail
- Date: ____________

| # | Item | Answer | Evidence |
|---|---|---|---|
| 1 | Credentials only in Secrets, no literal key anywhere | Yes | The kit holds no credentials. A grep of the folder for `sk-`, `apiKey`, `password` and literal `Bearer` values finds only `CLIENT_SETUP.md`'s guidance to keep tokens in environment variables or secret prompts. MCP clients authenticate with their own Vantiq token. |
| 2 | Least privilege | Yes, with finding 1 | Test2's service interface lists exactly `exposeService`, `describeServer`, `listServers`, `removeServer` and `healthCheck`. Those five are public, and the helpers `documentName` and `toJsonSchema` are `PRIVATE`. There are no types, `profiles` or `asOrgAdmin`. `exposeService` refuses platform services and the kit itself; in Test2 it refused `io.vantiq.ai.LLM`, `system.users` and `com.vantiq.accel.mcp.ServerKit` with `invalidRequest`, creating nothing. |
| 3 | Data handling | Yes | The kit stores no data and writes no audit records or logs of its own. What reaches clients is listed in the README's "Privileges and data" section. |
| 4 | Model inputs | Yes, with finding 2 | The kit makes no model calls. The text it publishes to clients' models is limited to what the developer chose: the procedures named (or the public interface), their comments, and the documents named explicitly. |
| 5 | Outbound | Yes | There are no sources and no sends. The only traffic is inbound MCP requests, which need a token, and each tool runs as the caller. |
| 6 | Dependencies | Yes | No `dependentAssemblies` and no scripts. |
| 7 | Privilege sheet | Yes | README, "Privileges and data". |
| 8 | OWASP mapping | Yes | See below. |

### OWASP mapping

| Risk | Control in this asset |
|---|---|
| LLM01 Prompt injection | The kit doesn't prompt a model. Resources and prompts come only from documents the developer names, so untrusted text reaches clients only if the developer publishes it (finding 2). |
| LLM02 Sensitive information disclosure | Tools run as the caller's token, so a client sees only what that token may read. The README tells you to give each client its own least-privilege token. |
| LLM05 Improper output handling | n/a in the kit; the client handles outputs. |
| LLM06 Excessive agency | Run `procedures` to expose a subset, use annotations, and leave state-changing procedures out by default. Annotations are hints only (finding 3). |
| LLM07 System prompt leakage | The `instructions` document is meant for clients, so don't put secrets in it. |
| LLM10 Unbounded consumption | Each call is an ordinary procedure execution under the caller's token and the platform's limits. The kit adds no rate limit. |

### Findings

| # | Severity | Finding | Proposed fix |
|---|---|---|---|
| 1 | Medium | `allowedServicePrefixes` defaults to empty, so a developer can expose any non-platform service in the namespace. | The README now tells installers to set it. A later version could make an explicit choice required at install, which needs a minor version and consumer action. |
| 2 | Low | Tool descriptions and the published documents become text in clients' model context. A developer who exposes documents built from untrusted content would pass that content on. | Documented in the README's Security section. |
| 3 | Low | `readOnlyHint` and `destructiveHint` are advisory. A mislabeled state-changing procedure could be run without confirmation by clients that trust the hint. | Documented in the README. The kit can't verify what a procedure does. |
| 4 | Low | Not verified: whether a `user`-profile caller is refused when calling `exposeService` and `removeServer`. VAIL runs with the caller's privileges, so they should fail on `system.mcpservers` writes. | Check with a `user`-profile token at re-verification. |

### Method

- In Test2, with the coordinator's token, I ran:
  - the service interface and the procedure list;
  - `exposeService` on three refused service names (validation only);
  - `listServers`.
- I grepped the folder.
- Not checked: calls with a `user`-profile token (finding 4) and real MCP clients (FINDINGS O6).

## 0.1.2 (2026-10-25 UTC)

From the out-of-the-box audit (2026-10-24): the kit stays as a stopgap "MCP short-name shim", and kit-created servers should match the native tool form, which Vantiq's own MCP server uses with annotations.

| Change | Detail |
|---|---|
| Tool annotations | `exposeService` takes `annotations`, by procedure name, with the MCP keys `title`, `readOnlyHint`, `destructiveHint`, `idempotentHint` and `openWorldHint`. It refuses unknown procedures and keys, non-boolean hints, a non-String `title` and a non-object entry, and ignores annotations with a warning under `qualified` naming. The result reports `annotatedTools`. The service interface gained the parameter. |
| Untyped parameters | `toJsonSchema` gives an `Any` parameter no `type` (`Any ARRAY` becomes `{type: array, items: {}}`), so it no longer claims to be an object (Intake I6). |
| Docs | README: version, the parameter schema mapping, a Tool annotations section, and Limits for `outputSchema` and the MCP revisions. CLIENT_SETUP: the `X-Target-Namespace` header and the misleading duplicate-object 400. |
| Version | `kitVersion` in `exposeService` and `healthCheck`, the README title and `accelVersion` are 0.1.2. |

### Tests

| Test | Result |
|---|---|
| A scratch service in Test with `take(value Any, values Any ARRAY, count Integer)` and `drop()`, exposed with annotations | `value` has no `type`, `values` is `{type: array, items: {}}`, `count` is `integer`; `take` carries `{readOnlyHint, idempotentHint, title}`, `drop` `{destructiveHint}`; `describeServer` healthy |
| The same over MCP (`initialize` then `tools/list`, with `X-Target-Namespace: AssetReusability_Test`) | Schemas and annotations served as written |
| Four bad `annotations` values | Each refused with its own message |
| `qualified` naming with annotations | Warning, annotations ignored |
| Scratch service, procedures and server | Deleted |
| Published, reinstalled in Test2 with configuration `{}` under the Test2 lock (05:38Z) | `healthCheck()`: healthy, `kitVersion` 0.1.2, `EchoToolsMcp` healthy |
| `EchoToolsMcp` in Test2 re-exposed with `echo` and `namespaceInfo` marked read-only | `tools/list` over MCP returns the annotations. **Mistake:** that call passed only the tool options, and `exposeService` replaces the whole definition, so the server lost its instructions, its `guide.md` resource and its `summarize` prompt, which the MCP Client Kit's O9 steps 2 and 3 use. Restored the same day from the matching server in Test, with the annotations kept; `describeServer` is healthy with 2 tools, 1 resource and 1 prompt. Re-running `exposeService` needs every original argument. |

### MCP 2026-07-28 check (closes FINDINGS O11)

`tools/mcp_era_probe.py` against `EchoToolsMcp` in Test2, with the `.mcp.json` token served from memory (never written to a file); 19 read-only exchanges logged without the Authorization header.

- `initialize` answers with the client's version up to `2025-11-25`; a client offering `2026-07-28` gets `2025-11-25`.
- The server is stateless: `tools/list` and `tools/call` work with no `initialize` and no session, with or without the new headers and `_meta`.
- `server/discover` isn't implemented (`-32601`, HTTP 200). An unknown version, mismatched headers and missing `Mcp-Method` or `Mcp-Name` are all accepted. An unknown method is `-32601` with HTTP 200.
- GET and DELETE return 405 "not supported by stateless server".
- So 2026-07-28 clients that fall back to `initialize`, or simply send requests, work by accident; a strict 2026-07-28-only client that requires `server/discover` fails.

### Found on the way

- Without `X-Target-Namespace`, a server that isn't in the token's namespace returned HTTP 400 `More than one instance of type: ArsMcpServer with qual: [ars_namespace:AssetReusability_Test2] was found` (Test2 holds three MCP servers) instead of the not-found error F20 recorded. With the header, the server in the other namespace answered.
