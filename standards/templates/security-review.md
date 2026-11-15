# Security review evidence template (NOTES.md section)

Copy this section into the asset's NOTES.md. The builder fills in every row with evidence: a command run, a file and line, a test result, or a query. Then a reviewer who did not build the asset signs it off, and the coordinator records a `security review` verification in `asset.json`. Standards §14.

Rules for the evidence:
- Every "Yes" names its evidence. A row without evidence is "Not checked", never "Yes".
- A gap is reported as a finding with a severity (high, medium or low) and a proposed fix. Don't hide it.
- Checks that run code use sample values in the consumer namespace and send nothing external.

```markdown
## Security review (standards v1.0 §14)

- Asset: <name> <version>
- Build checked: <Vantiq build and commit>, <date>
- Prepared by: <session or person>, the builder
- Status: Ready for sign-off
- Reviewer: ____________ (not the builder)
- Decision: pass / pass with findings / fail
- Date: ____________

| # | Item | Answer | Evidence |
|---|---|---|---|
| 1 | Credentials only in Secrets, referenced by name; no literal key in any resource, document, test or log; literal credential headers refused where the asset takes headers; export form writes `"secret": null` | Yes / No / n/a | <for example: grep of the folder for key patterns, 0 hits; the Secrets list> |
| 2 | Least privilege: public procedures are exactly the documented interface; helpers `PRIVATE`; `profiles` only where `user` callers must write; narrowest `userAccessLevel`; nothing runs `asOrgAdmin` | | <the interface compared with the public procedure list; each type's access level> |
| 3 | Data handling: personal data minimized; audit records and logs hold decisions, counts and names, never raw text or argument values; retention stated in the README | | <a sample audit or log record; the README section> |
| 4 | Model inputs: untrusted text fenced in prompts; user text screened and tool calls authorized where relevant; state-changing tools behind a write policy or approval | | <the prompt templates; the authorizer; the red-team results> |
| 5 | Outbound: nothing sent until the consumer activates a channel; an install-time dry run; no endpoint the consumer didn't configure | | <the default configuration; a dry-run test> |
| 6 | Dependencies: only catalog assemblies in `dependentAssemblies`; outside scripts pinned and hosted in the namespace | | <`dependentAssemblies`; script tags> |
| 7 | Privilege sheet in the README (template `standards/templates/privilege-sheet.md`), matching what was found above | | <README section> |
| 8 | OWASP mapping (table below) | | |

### OWASP mapping

Name the control that covers each risk, or say why it doesn't apply.

| Risk | Control in this asset |
|---|---|
| LLM01 Prompt injection | |
| LLM02 Sensitive information disclosure | |
| LLM05 Improper output handling | |
| LLM06 Excessive agency | |
| LLM07 System prompt leakage | |
| LLM10 Unbounded consumption | |

Agentic assets also map each item of the OWASP Top 10 for Agentic Applications (December 2025, genai.owasp.org), using the list's own item names.

### Findings

| # | Severity | Finding | Proposed fix |
|---|---|---|---|

### Method

<What was run, in which namespace, and what was not checked.>
```
