"""Writes the com.vantiq.accel.ops.AlertToAction project (assembly) definition from the asset folder.

Usage: python -I build_project.py <asset folder> <out.json> [--with-docs]
Procedures are listed from the folder's .vail files, so the project always matches the source.
"""
import json
import pathlib
import sys

folder = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
with_docs = "--with-docs" in sys.argv
NAME = "com.vantiq.accel.ops.AlertToAction"
VERSION = "0.2.0"
SVC = NAME
AGENT = "com.vantiq.accel.ops.TriageAgent"

procs = sorted(p.stem for p in (folder / "procedures/com/vantiq/accel/ops").glob("*.vail"))
resources = [{"resourceReference": "/services/" + SVC}, {"resourceReference": "/services/" + AGENT}]
for stem in procs:
    service, proc = stem.split("_", 1)
    resources.append({"resourceReference": f"/procedures/com.vantiq.accel.ops.{service}.{proc}"})
resources.append({"resourceReference": f"/system.genaiflows/{AGENT}:triageFlow"})
for t in ["Reading", "Alert", "MonitoredAsset", "StopCriteria", "Incident", "TriageResult", "Decision", "TicketUpdate"]:
    resources.append({"resourceReference": "/types/com.vantiq.accel.ops." + t})
resources.append({"resourceReference": f"/collaborationtypes/{SVC}.IncidentLoop"})
for r in ["ApprovalDecided", "TicketChanged", "SimulatedReading"]:
    resources.append({"resourceReference": f"/rules/{SVC}.{r}"})
resources.append({"resourceReference": "/topics/com.vantiq.accel.ops.AlertToAction/simulatedReadings"})
resources.append({"resourceReference": "/eventgenerators/com.vantiq.accel.ops.PumpSimulation"})
resources.append({"resourceReference": "/semanticindexes/com.vantiq.accel.ops.EquipmentManuals"})
docs = ["com/vantiq/accel/ops/AlertToAction/manuals/centrifugal-pump.md"]
if with_docs:
    docs = ["com/vantiq/accel/ops/AlertToAction/README.md", "com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md",
            "com/vantiq/accel/ops/AlertToAction/AGENTS.md"] + docs
for d in docs:
    resources.append({"resourceReference": "/documents/" + d})

visible = [
    {"resourceReference": "/services/" + SVC,
     "description": "Interface: healthCheck, getIncident, listIncidents, closeIncident, retryTicket, addManual, addStopCriteria, demoStopCriteria, compose, and in demo mode startDemo, demoDecide and demoCloseTicket. Events: Telemetry and Alert (inbound), IncidentChanged (outbound)."},
    {"resourceReference": "/services/" + AGENT,
     "description": "Native agent with one skill, triageAlert: a diagnosis, a recommended action and a severity for an equipment alert, from the equipment manuals. It proposes only."},
    {"resourceReference": "/types/com.vantiq.accel.ops.MonitoredAsset",
     "description": "The asset model: one row per monitored asset with its limits, dwell time, equipment class, and optional approver, technicians and assignment group."},
    {"resourceReference": "/types/com.vantiq.accel.ops.StopCriteria",
     "description": "One row per equipment class: what its manual says means stop at once, in a form the code can check. Set it with addStopCriteria."},
    {"resourceReference": "/types/com.vantiq.accel.ops.Incident",
     "description": "One record per incident: triage, screening decisions, the summary sent, the approval, the ticket and the history. Expires after 90 days."},
    {"resourceReference": "/types/com.vantiq.accel.ops.Reading", "description": "The Telemetry event's schema."},
    {"resourceReference": "/types/com.vantiq.accel.ops.Alert", "description": "The Alert event's schema."},
]
if with_docs:
    visible += [
        {"resourceReference": "/documents/com/vantiq/accel/ops/AlertToAction/README.md",
         "description": "What Alert-to-Action adds to Vantiq's own patterns, how to install and configure it, privileges and data, Responsible AI, evaluation and limits."},
        {"resourceReference": "/documents/com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md",
         "description": "Field kit: setup in minutes, the demo script with its talk track, customization points and troubleshooting."},
        {"resourceReference": "/documents/com/vantiq/accel/ops/AlertToAction/AGENTS.md",
         "description": "Context for AI coding assistants: interface, configuration, pitfalls."},
    ]


def prop(type_, default, description, multi=False):
    p = {"type": type_, "required": False, "default": default, "description": description}
    if multi:
        p["multi"] = True
    return p


config = {
    "demoMode": prop("Boolean", False, "Runs the whole loop offline for demos: startDemo plays simulated pump readings, demoDecide and demoCloseTicket stand in for the example.com approver and the technician, approvals go by email to approver@example.com and escalate to supervisor@example.com after 120 seconds. It refuses to send anything unless Reliable outbound delivery is in testMode and the ITSM asset uses its mock target, or ServiceNow or Jira in testMode."),
    "approvalChannel": prop("String", "email", "Where approvals are asked: email, teams or slack (Reliable outbound delivery's approval channels)."),
    "approver": prop("String", "", "Who approves tickets: an email address, or a Teams or Slack user id for those channels. MonitoredAsset.approver overrides it per asset. Required outside demo mode."),
    "approvalTarget": prop("String", "", "For teams and slack: the channel or conversation the bot posts approval requests in."),
    "escalationApprover": prop("String", "", "Who is asked when the approver gives no decision within escalateAfterSeconds. Empty: the incident closes as expired instead."),
    "escalateAfterSeconds": prop("Integer", 900, "Seconds to wait for the approver before escalating, 60 to 86400. Demo mode uses 120."),
    "technicianChannel": prop("String", "email", "How technicians hear about a raised ticket: email, teams, slack, sms, chatbot or push."),
    "technicians": prop("String", [], "Who hears about a raised ticket, in the channel's format. MonitoredAsset.technicians overrides it per asset.", multi=True),
    "assignmentGroup": prop("String", "", "The ITSM assignment group for tickets. MonitoredAsset.assignmentGroup overrides it per asset."),
    "auditRecords": prop("String", "tagged", "Native audit records for triage, approval, escalation, ticket and demo decisions: tagged (default) or all write them, each tagged with its incident id; off writes none except the records of simulated demo actions, which are always written."),
    "acceptUnknownAssets": prop("Boolean", False, "Whether Alert events for assets that have no MonitoredAsset row open incidents. Off by default, so the asset model bounds how many incidents, model calls and approval requests another system can cause."),
    "minSimilarity": prop("Real", 0.3, "The lowest similarity a manual passage needs to reach the triage model, 0 to 0.95. About 0.3 suits text-embedding-3-small."),
}
mappings = {k: [{"resource": "procedures", "resourceId": SVC + ".settings", "property": k}] for k in config if k != "minSimilarity"}
mappings["minSimilarity"] = [{"resource": "procedures", "resourceId": AGENT + ".settings", "property": "minSimilarity"}]

description = (
    "**Alert-to-Action**: an equipment alert becomes an approved ITSM ticket, on Vantiq's own patterns. "
    "It supersedes the PumpAITroubleshooting sample: native Dwell and Threshold detection on `Telemetry` (or an `Alert` from another system) "
    "opens one collaboration per asset; the native agent `TriageAgent` proposes a diagnosis from the equipment manuals with AI Foundation's model; "
    "PII Redaction and Safety Screen screens every outbound text; Reliable outbound delivery asks the approver in Teams, Slack or email, "
    "with native Escalate on timeout; on approval the ITSM ticket actions raise the ticket, whose closure closes the incident. "
    "Set `approver` (and optionally `escalationApprover`, `technicians`) at install, or `demoMode: true` for an offline demo with `startDemo()`. "
    "Depends on AI Foundation, PII Redaction and Safety Screen, Reliable outbound delivery and ITSM ticket actions. "
    f"`healthCheck()` reports what is missing. See `com/vantiq/accel/ops/AlertToAction/README.md`. Version {VERSION}."
)
project = {
    "name": NAME,
    "type": "dev",
    "isAssembly": True,
    "options": {"description": description, "layoutStyle": "flex"},
    "ars_properties": {"importedProject": True, "accelVersion": VERSION,
                       "tags": "#accelerator\n#solution-accelerator\n#alert-to-action\n#field-kit\n#agents\n#approvals\n#itsm\n#collaboration"},
    "resources": resources,
    "visibleResources": visible,
    "configurationProperties": config,
    "configurationMappings": mappings,
    "dependentAssemblies": [{"name": n, "catalog": "AssetReusability_Catalog"} for n in [
        "com.vantiq.accel.ai.Foundation", "com.vantiq.accel.guardrails.Guardrails",
        "com.vantiq.accel.notify.Hub", "com.vantiq.accel.itsm.TicketActions"]],
}
out.write_text(json.dumps(project, indent=1), encoding="utf-8")
print(len(resources), "resources,", len(procs), "procedures")
