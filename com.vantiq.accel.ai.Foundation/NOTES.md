# Accelerator LLM bindings (com.vantiq.accel.ai.Foundation): notes

The newest entry comes first. Version 0.1.0 was built on 2026-10-19 with the first asset builds. Its findings (F1 to F21, B6) are in `docs/FINDINGS-1.45.md`, which served as this asset's build log until this file existed.

## 0.1.2 (2026-11-15 UTC): AGENTS.md shipped, documentation only

- **AGENTS.md:** the root `AGENTS.md`, context for AI coding assistants, now ships as the visible document `com/vantiq/accel/ai/Foundation/AGENTS.md` ("Context for AI coding assistants: interface, configuration, pitfalls."). Its key-change pitfall now says to reinstall, as the README does.
- **README:** the introduction points to AGENTS.md, and lists Alert-to-Action among the assets that declare this one as a dependency; it was left out (`docs/ASSISTANT-CONTEXT-REVIEW.md`). "Changing your key" now says a reinstall is required after every key change, not only when `healthCheck` still shows the old key (B6). The README now dates 0.1.1 to 2026-10-27, the UTC publish date used here and in `asset.json`.
- No code, setting or interface changes.

| Check | Result |
|---|---|
| `tools/check_agents_md.py`, and the older `assistant-context-check` scripts | No errors and no warnings |
| Publish from Test | `Publisher.publishAssembly` at 20:23:29Z with a change log: catalog revision 3, description ends "Version 0.1.2." |
| GenAI flow imports in Test2 | All 58 flows (14 asset flows, 44 components) had the same `imports`, script, `ars_version` and modified time before the install, after it, and after the health checks below |
| Install in Test2 | Plain `Subscriber.installAssembly` with `{openAIKeySecret: "OpenAIKey"}` at 20:23:44Z, under the Test2 lock. The installed project reads 0.1.2 with AGENTS.md visible, and the installed README and AGENTS.md match the repository |
| Configuration | One `system.assemblyconfigs` record, read by name: `{openAIKeySecret: "OpenAIKey"}` before and after, same `_id`. Both LLM overlays still set `config.apiKeySecret` to `OpenAIKey` |
| `healthCheck` | Healthy, reply "OK" in 1,459 ms |
| Health checks of the assets that depend on this one | PII Redaction and Safety Screen 0.2.3, Extraction Review Queue 0.2.3, AI evaluators 0.1.1 and Alert-to-Action (installed copy reports 0.2.0) are healthy. MCP tool policy 0.3.1 is unhealthy, as it was before: its `echo` server fails with "No module named 'vantiq.template_helpers'" (B24) |
| Model calls | Five five-token prompts and one embedding search, well under a cent |

## 0.1.1 (2026-10-27 UTC): v1.0 gate preparation, documentation only

- **README:** added the key-rotation note (B6) required by standards §5, and a "Privileges and data" section.
- **Limits:** they now point to the LLM provider variants recipe. The old text promised per-provider variants, which the 2026-10-24 audit replaced with that recipe.
- **LLM description:** the generative LLM's description said the model is chosen at install. Only the key is (F1); it now says so.
- **Evaluation:** this asset is exempt from the AI-evaluation gate (`evaluationExempt` in `asset.json`, standards §15). It has no prompt of its own; its `healthCheck` is the check.

## Security review (standards v1.0 §14)

- Asset: com.vantiq.accel.ai.Foundation 0.1.1
- Build checked: 1.45.0-SNAPSHOT commit 59dfc4d (built 2026-10-22), on 2026-10-27 UTC, in AssetReusability_Test2
- Prepared by: the coordinator session, which built the asset
- Status: Ready for sign-off
- Reviewer: ____________ (not the builder)
- Decision: pass / pass with findings / fail
- Date: ____________

| # | Item | Answer | Evidence |
|---|---|---|---|
| 1 | Credentials only in Secrets, no literal key anywhere, export form writes `"secret": null` | Yes | The LLMs reference a Secret by name (`config.apiKeySecret`). In Test2, the configuration overlays in `system.resourceconfigs` set it to `OpenAIKey`, the only key Secret present. A grep of the folder for `sk-`, `apiKey`, `password` and literal `Bearer` values finds none. The 7 Secret files in `secrets/` all hold `"secret": null`. Note for reviewers: `select` on an installed LLM shows the authored default (`com.vantiq.accel.ai.OpenAIKey`), not the configured value. The configured value lives in the overlay. |
| 2 | Least privilege | Yes | The service interface lists exactly `healthCheck`, and `healthCheck` is the only procedure; it is public (checked in Test2). There are no types, no `profiles` and no `asOrgAdmin`. |
| 3 | Data handling | Yes | The asset stores nothing and writes no audit records or logs of its own. The README's "Privileges and data" section states that every prompt sent through these LLMs goes to OpenAI. |
| 4 | Model inputs | n/a | There are no prompts of its own beyond the fixed `healthCheck` ping, "Reply with the single word OK." Screening and authorization belong to the assets that call these LLMs. |
| 5 | Outbound | Yes, with finding 2 | No sources and no sends. The OpenAI API is called only when something uses the LLMs, and `healthCheck` caps its call at 5 tokens. There is no spending cap (finding 2). |
| 6 | Dependencies | Yes | No `dependentAssemblies` and no scripts. |
| 7 | Privilege sheet | Yes | README, "Privileges and data", matching the rows above. |
| 8 | OWASP mapping | Yes | See below. |

### OWASP mapping

| Risk | Control in this asset |
|---|---|
| LLM01 Prompt injection | n/a here. The asset carries no prompts; the calling assets screen and fence input (PII Redaction and Safety Screen, the MCP tool policy). |
| LLM02 Sensitive information disclosure | The README states that all prompts and embedded text go to OpenAI under the consumer's account. Data minimization belongs to the callers. See finding 1 for `healthCheck` errors. |
| LLM03 Supply chain | The provider and model are fixed in the assembly and named in the README. Consumers who need another provider use the LLM provider variants recipe. |
| LLM05 Improper output handling | n/a; callers handle the outputs. |
| LLM06 Excessive agency | n/a; no tools. |
| LLM07 System prompt leakage | n/a; no system prompt is set on either LLM. |
| LLM10 Unbounded consumption | Not controlled here (finding 2). Vantiq's LLM activity metrics show usage. |

### Findings

| # | Severity | Finding | Proposed fix |
|---|---|---|---|
| 1 | Low | `healthCheck` returns the provider's error text. For a wrong key, some providers include a masked fragment of it. Anyone who can call `healthCheck` sees it. | Accept, as the README now says. Alternatively, a later version could return only the error code. |
| 2 | Low | There's no spending cap in the asset. A runaway caller spends against the consumer's OpenAI key. | Accept, and keep the README advice to set usage limits on the key. Rate limits belong to the calling assets. |
| 3 | Low | Existing LLMs keep a changed Secret's old value until reinstall (B6). Rotating a leaked key therefore needs a reinstall. | Documented in the README's "Changing your key". It's a platform fix (B6). |

### Method

- Ran the queries above in Test2 with the coordinator's token: LLM definitions, `system.resourceconfigs`, `system.secrets` names (values aren't readable), the service interface and the procedure list.
- Ran a grep over the folder and `secrets/`.
- Not checked: calling `healthCheck` with a `user`-profile token, for want of one.
