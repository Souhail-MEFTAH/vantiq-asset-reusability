# Privilege sheet template (README section)

Copy this section into the asset's README, after "Configuration". It is for the buyer's security team, so state facts, not reassurances. Write "None" rather than leaving a row out. Standards §14, item 7.

```markdown
## Privileges and data

What this asset needs, what it stores and where data goes. Checked on <build>, <date>.

| Area | This asset |
|---|---|
| To install | <the profile that installs it, for example a namespace developer; the dependencies it installs or expects> |
| To call | <for each public procedure or group: the lowest profile that can call it, and what a `user`-profile caller can't do> |
| Secrets it reads | <each Secret name and what it holds; set by you in the IDE; "None"> |
| Sources and outbound hosts | <each source, its type, the host it reaches, and whether it's active after install; "None"> |
| Inbound endpoints | <MCP server URLs, REST or webhook paths, Client URLs it creates; "None"> |
| Types it writes | <each type, what one row holds, who can read it (`userAccessLevel`), and when rows expire> |
| Audit records and logs | <what goes to `audits` and `system.logs`, and confirmation that no raw user text or argument values are stored> |
| Model calls | <the LLM names it calls, what text is sent, and to which provider; "None"> |
| Data leaving the namespace | <every external party that receives data: model provider, email or chat provider, MCP servers; "None"> |
| Runs as | <whether any part runs under another identity, for example the GenAI Flow Service connector> |
```
