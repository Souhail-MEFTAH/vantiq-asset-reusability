# How-to recipes

Short guides for jobs that native Vantiq 1.45 already does once it's configured. Each replaces a component the out-of-the-box audit (2026-10-24) found didn't need to be an asset, or fills a gap the strategy names with native parts. A recipe is copied and adapted, not installed, so it carries no support label and isn't re-verified automatically; each one says what was run and when.

Every recipe has the same sections: Replaces, What you need, Steps, Verify, Migrating, Limits on 1.45 and Sources.

| Recipe | Replaces | Status |
|---|---|---|
| [Cited Q&A over a semantic index](cited-document-qa.md) | Document Q&A (`com.vantiq.accel.rag.DocumentQA`) | Written and run in Test2, 2026-10-25 |
| [Planner agent starter on native agents](planner-agent-starter.md) | Agent Starter Kit (`com.vantiq.accel.agents.StarterKit`) | Written and run in Test2, 2026-10-25 |
| [LLM provider variants](llm-provider-variants.md) | AI Foundation variants | Written 2026-10-25; provider definitions and the per-call override checked in Test and Test2, other providers not called live |
| [Event-to-agent bridge](event-to-agent-bridge.md) | Event-to-agent bridge idea | Written and run in Test2, 2026-10-25; a real non-Vantiq agent and the A2A 1.0 and JSON-RPC shapes unverified |
| [Agent audit trail](agent-audit-trail.md) | Agent audit trail idea | Written and run in Test2, 2026-10-25. Updated 2026-10-26: PII Redaction and Safety Screen and the MCP tool policy 0.2.1 write their own tagged records. A decided Hub approval and separate requester and approver identities unverified |
| [Email triage](email-triage.md) | Email Triage Agent | Routing run in Test2 on mock mail, 2026-10-25; a real mailbox, OAuth and attachments unverified |
| [CMMS work orders](cmms-work-orders.md) | CMMS action packs | MCP route run in Test2 against a mock CMMS, 2026-10-25; REST mappings compiled and run, live Maximo and SAP calls unverified |
| [Edge packaging](edge-packaging.md) | Edge packaging variants | Written 2026-10-25 from the docs; not run, for want of an edge server |
| [Calling outside agents](outside-agents.md) | The strategy's "Calling outside agents" gap | Written and run in Test2 against a stand-in agent, 2026-11-15, with no model calls; the A2A JSON-RPC 0.3, A2A 1.0 and Agent API shapes ran. Real ServiceNow, Agentforce and Copilot Studio, OAuth and Direct Line unverified |

Reference architectures, which show how assets and native features fit together for one kind of system, are in [../architectures/](../architectures/README.md).
