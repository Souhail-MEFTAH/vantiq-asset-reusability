# Responsible AI note template (README section, agentic assets)

Required in the README of any asset with `agentic: true` in `asset.json`. Standards §12.4. Write it for the person deciding whether to let the asset act in their system. Every claim about behaviour points to a test, a finding code or a README section.

```markdown
## Responsible AI

**What the model may do on its own, and what needs a person.** <which decisions or actions the model takes without review; which ones need an approval, a write policy or a human answer; the default for each>

**What it can reach.** <the tools, procedures or systems a model call can invoke, and how each is limited: authorizer, allow-list, write list, approval, rate or timeout>

**What it sees and keeps.** <the data sent to the model and to which provider; what is stored (audit records, logs, run records), for how long and who can read it>

**How it fails, and what limits the damage.** One row per failure mode the builds found.

| Failure mode | Seen in | Mitigation |
|---|---|---|

**How it is evaluated.** <the evaluation suite: dataset, metrics, thresholds, red-team cases, last result and where it is recorded>

**Limits of this note.** <what wasn't tested, such as other models, concurrency or real customer data>
```
