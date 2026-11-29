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
VERSION = "0.3.1"
SVC = NAME
AGENT = "com.vantiq.accel.ops.TriageAgent"

procs = sorted(p.stem for p in (folder / "procedures/com/vantiq/accel/ops").glob("*.vail"))
resources = [{"resourceReference": "/services/" + SVC}, {"resourceReference": "/services/" + AGENT}]
for stem in procs:
    service, proc = stem.split("_", 1)
    resources.append({"resourceReference": f"/procedures/com.vantiq.accel.ops.{service}.{proc}"})
resources.append({"resourceReference": f"/system.genaiflows/{AGENT}:triageFlow"})
resources.append({"resourceReference": f"/system.genaiflows/{AGENT}:triageFlowPack"})
for t in ["Reading", "Alert", "MonitoredAsset", "StopCriteria", "Pack", "Incident", "TriageResult", "PackTriageResult", "Decision", "TicketUpdate"]:
    resources.append({"resourceReference": "/types/com.vantiq.accel.ops." + t})
resources.append({"resourceReference": f"/collaborationtypes/{SVC}.IncidentLoop"})
for r in ["ApprovalDecided", "TicketChanged", "SimulatedReading"]:
    resources.append({"resourceReference": f"/rules/{SVC}.{r}"})
resources.append({"resourceReference": "/topics/com.vantiq.accel.ops.AlertToAction/simulatedReadings"})
for g in ["PumpSimulation", "TransformerSimulation", "SpindleSimulation"]:
    resources.append({"resourceReference": "/eventgenerators/com.vantiq.accel.ops." + g})
resources.append({"resourceReference": "/system.clients/com.vantiq.accel.ops.OperatorScreen"})
resources.append({"resourceReference": "/semanticindexes/com.vantiq.accel.ops.EquipmentManuals"})
PACKS = ["en", "pumps", "utility-distribution", "discrete-manufacturing"]
docs = ["com/vantiq/accel/ops/AlertToAction/manuals/" + m for m in ["centrifugal-pump.md", "pad-mounted-transformer.md", "cnc-spindle.md"]]
docs += ["com/vantiq/accel/ops/AlertToAction/packs/" + n + ".json" for n in PACKS]
if with_docs:
    docs = ["com/vantiq/accel/ops/AlertToAction/README.md", "com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md",
            "com/vantiq/accel/ops/AlertToAction/AGENTS.md"] + docs
for d in docs:
    resources.append({"resourceReference": "/documents/" + d})

visible = [
    {"resourceReference": "/services/" + SVC,
     "description": "Interface: healthCheck, getIncident, listIncidents, closeIncident, retryTicket, addManual, addStopCriteria, demoStopCriteria, compose, the operator screen's screenState and listAssets, the packs' listPacks, getPack, loadPack and savePack, and in demo mode startDemo, demoDecide and demoCloseTicket. Events: Telemetry and Alert (inbound), IncidentChanged (outbound)."},
    {"resourceReference": "/services/" + AGENT,
     "description": "Native agent with one skill, triageAlert: a diagnosis, a recommended action and a severity for an equipment alert, from the equipment manuals and the industry pack for its class. It proposes only."},
    {"resourceReference": "/types/com.vantiq.accel.ops.MonitoredAsset",
     "description": "The asset model: one row per monitored asset with its limits, dwell time, equipment class, and optional approver, technicians and assignment group."},
    {"resourceReference": "/types/com.vantiq.accel.ops.StopCriteria",
     "description": "One row per equipment class: what its manual says means stop at once, in a form the code can check. Set it with addStopCriteria."},
    {"resourceReference": "/types/com.vantiq.accel.ops.Pack",
     "description": "One row per loaded industry or language pack. Read-only for the user profile; write packs with AlertToAction.loadPack and savePack, which validate them and write an audit record."},
    {"resourceReference": "/system.clients/com.vantiq.accel.ops.OperatorScreen",
     "description": "The operator screen: assets and their state, open incidents, an incident's readings, AI proposal and screening, Approve and Reject for the person asked, the ticket and the history. Works in a browser and in the Vantiq mobile app."},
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
visible += [{"resourceReference": "/documents/com/vantiq/accel/ops/AlertToAction/packs/" + n + ".json",
             "description": d} for n, d in [
    ("en", "The English language pack: the phrases the safety checks read in an operator's note, and the screen's labels."),
    ("pumps", "The pumps industry pack: the centrifugal pump class, its stop criteria, categories, prompt examples and demo scenario. Evaluated."),
    ("utility-distribution", "The utility distribution pack: a pad-mounted distribution transformer, with its own manual and demo scenario. A demo pack, not evaluated."),
    ("discrete-manufacturing", "The discrete manufacturing pack: a CNC machining centre spindle, with its own manual and demo scenario. A demo pack, not evaluated."),
]]


def prop(type_, default, description, multi=False):
    p = {"type": type_, "required": False, "default": default, "description": description}
    if multi:
        p["multi"] = True
    return p


config = {
    "demoMode": prop("Boolean", False, "Runs the whole loop offline for demos: startDemo plays an industry pack's simulated readings and escalation comes after 120 seconds. With demoApprovalChannel app (the default) the presenter who pressed Start demo approves on the operator screen; with email, demoDecide and demoCloseTicket stand in for approver@example.com and the technician. It refuses to send anything unless the ITSM asset uses its mock target, or ServiceNow or Jira in testMode, and Reliable outbound delivery is in testMode or, in an app demo, has no outbound channel active."),
    "approvalChannel": prop("String", "email", "Where approvals are asked: app (the operator screen, with approvers as Vantiq username ids), email, teams or slack (Reliable outbound delivery's approval channels). app needs Reliable outbound delivery 0.3.0 or later."),
    "demoApprovalChannel": prop("String", "app", "How a demo asks: app (default), where the presenter who pressed Start demo approves on the operator screen, or email, the 0.2.0 demo with example.com approvers and demoDecide."),
    "pack": prop("String", "pumps", "The industry pack for an asset class no pack lists, and the default demo scenario: pumps, utility-distribution, discrete-manufacturing, or a pack of your own."),
    "language": prop("String", "en", "The language pack: the phrases the safety checks read in operator notes and the screen's labels. Only en ships."),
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
for shared in ("pack", "language"):
    mappings[shared].append({"resource": "procedures", "resourceId": AGENT + ".settings", "property": shared})

description = (
    "**Alert-to-Action**: an equipment alert becomes an approved ITSM ticket, on Vantiq's own patterns. "
    "It supersedes the PumpAITroubleshooting sample: native Dwell and Threshold detection on `Telemetry` (or an `Alert` from another system) "
    "opens one collaboration per asset; the native agent `TriageAgent` proposes a diagnosis from the equipment manuals with AI Foundation's model; "
    "PII Redaction and Safety Screen screens every outbound text; Reliable outbound delivery asks the approver on the operator screen (`OperatorScreen`), "
    "in Teams, Slack or email, with native Escalate on timeout; on approval the ITSM ticket actions raise the ticket, and its resolution closes the incident. "
    "Industry packs (pumps, utility distribution, discrete manufacturing) carry what is specific to the equipment, as data. "
    "Set `approver` (and optionally `escalationApprover`, `technicians`) at install, or `demoMode: true` for an offline demo started from the operator screen. "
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
