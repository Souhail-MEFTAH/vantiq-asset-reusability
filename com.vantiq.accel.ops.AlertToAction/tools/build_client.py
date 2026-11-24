"""Writes the operator screen, the Client com.vantiq.accel.ops.OperatorScreen, from this script.
The Client is kept as generated JSON, so it can be reviewed and rebuilt without the IDE.

Usage: python -I tools/build_client.py <asset folder> [--schema client-schema.json]

With --schema, the definition is validated against VIA's client schema (vantiq://via/clients/context/
client-schema.json) before it is written. Widget UUIDs are derived from their names, so rebuilding gives
the same file.

Two pages:
- Start: the assets, the open incidents and the approvals waiting for the signed-in person; in demo mode,
  Start demo with a choice of pack, and the title of the pack chosen. Tapping an incident opens it.
- Incident: one incident's readings, the AI's proposal with one step per line, what the safety screen
  removed, the approval with Approve and Reject for the person asked, the ticket and the history. A
  decision by the person signed in shows their name; anyone else's shows the id the hub recorded.

The runtime centres the lines inside every StaticText, and the schema has no alignment setting. While the
screen's pages run, the code adds one style rule, `.vantiqStaticText { text-align: left !important; }`, and
removes it when the screen ends. That's the only change it makes to the page's document. The rule depends on
the runtime's class name, seen on build 55f6b15.

Safety rules the code follows (FINDINGS F-T17 to F-T19):
- No document Custom Assets. The code lives in the Client's own custom code, so no asset URL carries the
  session token.
- Every handler is wrapped. An error shows only its message, never the runtime's abort dialog with its
  script URLs.
- A failed call shows the server's first error message, never the failure object, which holds the
  Authorization header.
- Launch parameters are never read, and no call carries an identity: the hub's decideApproval takes the
  decider from the server.
- Text from alerts goes into StaticText widgets, which show it as text, never as HTML.
"""
import json
import pathlib
import sys
import uuid

NAME = "com.vantiq.accel.ops.OperatorScreen"
NS_UUID = uuid.UUID("6f0b3c1e-2b7a-4d8e-9a51-0c5d2f7e8a10")
SVC = "com.vantiq.accel.ops.AlertToAction"
HUB = "com.vantiq.accel.notify.Hub"


def uid(name):
    return str(uuid.uuid5(NS_UUID, name))


def widget(kind, name, **props):
    w = {"type": kind, "name": name, "uuid": uid(name), "v": 19, "borderColor": "Default",
         "heightPolicy": "naturalSize", "widthPolicy": "naturalSize", "vertGravity": "center", "horzGravity": "left",
         "row": -1, "column": -1}
    w.update(props)
    return w


def text(name, initial, size=14, weight="normal"):
    return widget("StaticText", name, text=initial, fontSize=size, fontWeight=weight, isMultiline=True,
                  widthPolicy="sizeToCell", backgroundColor="transparent")


def button(name, label, **props):
    return widget("Button", name, buttonLabel=label, submitValue=100, **props)


def table(name, stream, columns, rows_per_page):
    return widget("DataTable", name, widthPolicy="sizeToCell", dataStreamUUID=uid(stream), dataType=None, operation="insert",
                  dataStreamGroupedByFiltersString="", clearOnDataArrive=True, rowsPerPage=rows_per_page,
                  showPaging=True, columnSort=True,
                  columnDescriptors=[{"propertyName": p, "title": t, "dataType": "String", "colorRules": None} for p, t in columns])


def vertical(name, children, **props):
    base = dict(widthPolicy="sizeToCell", horzGravity="left", innerMargin=8, packTight=True, children=children)
    base.update(props)
    return widget("VerticalLayout", name, **base)


def horizontal(name, children):
    return widget("HorizontalLayout", name, widthPolicy="sizeToCell", innerMargin=8, packTight=True, children=children)


def scrolled(name, body):
    return widget("ScrolledLayout", name, widthPolicy="sizeToCell", heightPolicy="sizeToCell",
                  allowVerticalScrolling=True, allowHorizontalScrolling=False, children=[body])


CODE = r"""
var ATA = {labels: {}, readingLabels: {}, scenarios: [], demoMode: false, approvalChannel: "", me: null, pending: false,
           lastMessage: "", lastShownAt: 0, page: "Start", incidentId: null, approvalId: null, busy: false,
           running: {Start: false, Incident: false}};

function ataStyle(on) {
    // The runtime centres the lines inside each StaticText (its span has the class vantiqStaticText and
    // text-align: center, seen on build 55f6b15), and the Client schema has no alignment setting. So while
    // the screen's pages run, one style rule sets the text to the left. Where there's no document, this does
    // nothing and the text stays centred.
    try {
        if (typeof document === "undefined" || !document || !document.head) {
            return;
        }
        var id = "ataOperatorScreenText";
        var found = document.getElementById(id);
        if (on && !found) {
            var style = document.createElement("style");
            style.id = id;
            style.textContent = ".vantiqStaticText { text-align: left !important; }";
            document.head.appendChild(style);
        } else if (!on && found && found.parentNode) {
            found.parentNode.removeChild(found);
        }
    } catch (ignored) {
    }
}

function ataPageStarted(page) {
    ATA.running[page] = true;
    ataStyle(true);
}

function ataPageEnded(page) {
    // A page switch ends one page and starts the next, in either order, so the rule goes only if neither
    // page is running a moment later: when the screen itself ends.
    ATA.running[page] = false;
    var check = function () {
        if (!ATA.running.Start && !ATA.running.Incident) {
            ataStyle(false);
        }
    };
    try {
        setTimeout(check, 1000);
    } catch (e) {
        check();
    }
}

function ataShowError(client, message) {
    // Several calls can fail together, for example after the session ends: show each message once.
    var now = new Date().getTime();
    if (message === ATA.lastMessage && now - ATA.lastShownAt < 5000) {
        return;
    }
    ATA.lastMessage = message;
    ATA.lastShownAt = now;
    client.errorDialog(message);
}

function ataMessage(error) {
    if (error && error.message) {
        return String(error.message);
    }
    return String(error);
}

function ataLabel(key, fallback) {
    var value = ATA.labels[key];
    if (value === undefined || value === null) {
        return fallback;
    }
    return String(value);
}

function ataShown(value) {
    if (value === undefined || value === null) {
        return "";
    }
    return String(value);
}

function ataText(client, name, value) {
    var w = client.getWidget(name);
    if (w) {
        w.text = ataShown(value);
    }
}

function ataVisible(client, name, visible) {
    var w = client.getWidget(name);
    if (w) {
        w.isVisible = visible === true;
    }
}

function ataButton(client, name, label) {
    var w = client.getWidget(name);
    if (w) {
        w.buttonLabel = label;
    }
}

function ataFailure(client, errors) {
    var message = ataLabel("requestFailed", "The server refused the request.");
    try {
        var list = errors;
        if (errors && errors.data) {
            list = errors.data;
        }
        if (errors && errors.status === 401) {
            message = ataLabel("signedOut", "You're signed out of Vantiq. Sign in again.");
        } else if (Array.isArray(list) && list.length > 0 && list[0] && list[0].message) {
            message = String(list[0].message);
        }
    } catch (ignored) {
    }
    ataShowError(client, message);
}

function ataCall(client, procedure, args, done, failed) {
    try {
        client.execute(args, procedure, function (response) {
            try {
                done(response);
            } catch (e) {
                ataShowError(client, ataMessage(e));
            }
        }, function (errors) {
            try {
                if (failed) {
                    failed();
                }
            } catch (ignored) {
            }
            ataFailure(client, errors);
        });
    } catch (e) {
        try {
            if (failed) {
                failed();
            }
        } catch (ignored) {
        }
        client.errorDialog(ataMessage(e));
    }
}

function ataColumns(client, tableName, pairs) {
    var w = client.getWidget(tableName);
    if (!w || !w.columnDescriptors) {
        return;
    }
    var columns = w.columnDescriptors;
    for (var i = 0; i < columns.length; i++) {
        for (var j = 0; j < pairs.length; j++) {
            if (columns[i].propertyName === pairs[j][0]) {
                columns[i].title = ataLabel(pairs[j][1], columns[i].title);
            }
        }
    }
    w.columnDescriptors = columns;
}

function ataApplyLabels(client) {
    ataTitle(client);
    ataText(client, "assetsHeading", ataLabel("assets", "Assets"));
    ataText(client, "incidentsHeading", ataLabel("openIncidents", "Open incidents"));
    ataText(client, "tapHint", ataLabel("tapIncident", "Tap an incident to open it."));
    ataButton(client, "refreshButton", ataLabel("refresh", "Refresh"));
    ataButton(client, "demoButton", ataLabel("startDemo", "Start demo"));
    ataVisible(client, "demoRow", ATA.demoMode);
    ataColumns(client, "assetsTable", [["name", "colName"], ["assetClass", "colClass"], ["state", "colState"], ["severity", "colSeverity"], ["condition", "colCondition"]]);
    ataColumns(client, "incidentsTable", [["assetId", "colAsset"], ["condition", "colCondition"], ["severity", "colSeverity"], ["stop", "colStop"], ["status", "colStatus"], ["updated", "colUpdated"]]);
}

function ataPacks(client, scenarios, current) {
    var picker = client.getWidget("packPicker");
    if (!picker) {
        return;
    }
    var choices = [];
    for (var i = 0; i < scenarios.length; i++) {
        var s = scenarios[i];
        var label = ataShown(s.title || s.name);
        if (s.evaluated !== true) {
            label = label + " (" + ataLabel("notEvaluated", "Not evaluated").toLowerCase() + ")";
        }
        choices.push({value: ataShown(s.name), label: label});
    }
    picker.enumeratedList = choices;
    picker.boundValue = ataShown(current);
}

function ataTitle(client) {
    // The configured industry pack's title. In demo mode, the title of the pack chosen for Start demo, so
    // the screen is named after the demo being shown.
    var title = ataLabel("appTitle", "Alert-to-Action");
    var picker = client.getWidget("packPicker");
    if (ATA.demoMode && picker && picker.boundValue) {
        for (var i = 0; i < ATA.scenarios.length; i++) {
            var s = ATA.scenarios[i];
            if (s && String(s.name) === String(picker.boundValue) && (s.appTitle || s.title)) {
                title = ataShown(s.appTitle || s.title);
            }
        }
    }
    ataText(client, "titleText", title);
}

function ataRows(client, stream, tableName, rows) {
    // A Client Event stream replaces the table's rows with each array it carries.
    try {
        client.sendClientEvent(stream, rows);
    } catch (e) {
        client.getWidget(tableName).dataArray = rows;
    }
}

function ataSoon(client) {
    // IncidentChanged arrives once per step, so refreshes within two seconds are coalesced.
    if (ATA.pending) {
        return;
    }
    ATA.pending = true;
    client.setTimeout(function () {
        ATA.pending = false;
        try {
            if (ATA.page === "Incident") {
                ataShowIncident(client);
            } else {
                ataRefresh(client);
            }
        } catch (e) {
            client.errorDialog(ataMessage(e));
        }
    }, 2000);
}

function ataRefresh(client) {
    ataCall(client, "com.vantiq.accel.ops.AlertToAction.listAssets", {limit: 200}, function (assets) {
        var rows = [];
        for (var i = 0; i < assets.length; i++) {
            var a = assets[i];
            var state = a.state === "normal" ? ataLabel("stateNormal", "normal") : ataShown(a.state);
            rows.push({name: ataShown(a.name || a.assetId), assetClass: ataShown(a.assetClass), state: state, severity: ataShown(a.severity), condition: ataShown(a.condition)});
        }
        ataRows(client, "assetsStream", "assetsTable", rows);
    });
    ataCall(client, "com.vantiq.accel.ops.AlertToAction.listIncidents", {status: "open", limit: 100}, function (incidents) {
        var rows = [];
        for (var i = 0; i < incidents.length; i++) {
            var n = incidents[i];
            var stop = n.stopCriterionMet === true || n.severity === 5 ? ataLabel("yes", "Yes") : ataLabel("no", "No");
            var updated = n.updatedAt ? new Date(n.updatedAt).toLocaleString() : "";
            rows.push({incidentId: ataShown(n.incidentId), assetId: ataShown(n.assetId), condition: ataShown(n.condition), severity: ataShown(n.severity), stop: stop, status: ataShown(n.status), updated: updated});
        }
        ataRows(client, "incidentsStream", "incidentsTable", rows);
    });
    ataCall(client, "com.vantiq.accel.notify.Hub.listMyApprovals", {limit: 200}, function (mine) {
        var count = mine ? mine.length : 0;
        var assets = [];
        for (var i = 0; mine && i < mine.length; i++) {
            if (mine[i].context && mine[i].context.incidentId) {
                assets.push(ataShown(mine[i].context.incidentId));
            }
        }
        var line = ataLabel("waitingForYou", "Waiting for your decision") + ": " + count;
        if (assets.length > 0) {
            line = line + " (" + assets.join(", ") + ")";
        }
        ataText(client, "waitingText", line);
    });
}

function ataStart(client) {
    ATA.page = "Start";
    ataCall(client, "com.vantiq.accel.ops.AlertToAction.screenState", {}, function (state) {
        ATA.labels = state.labels || {};
        ATA.readingLabels = state.readingLabels || {};
        ATA.scenarios = state.scenarios || [];
        ATA.demoMode = state.demoMode === true;
        ATA.approvalChannel = ataShown(state.approvalChannel);
        ataPacks(client, ATA.scenarios, state.pack);
        ataApplyLabels(client);
        ataRefresh(client);
    });
    ataCall(client, "com.vantiq.accel.notify.Hub.whoAmI", {}, function (me) {
        // Approvers are named by this id, which never changes; the sign-in name can.
        ATA.me = me || null;
        ataText(client, "whoText", ataLabel("signedInAs", "Signed in as") + " " + ataShown(me.preferredUsername) + " (" + ataLabel("signedInId", "your id") + ": " + ataShown(me.username) + ")");
    });
}

function ataStartDemo(client) {
    if (ATA.busy) {
        return;
    }
    ATA.busy = true;
    var args = {};
    var picker = client.getWidget("packPicker");
    if (picker && picker.boundValue) {
        args.pack = String(picker.boundValue);
    }
    ataCall(client, "com.vantiq.accel.ops.AlertToAction.startDemo", args, function (result) {
        ATA.busy = false;
        // startDemo's own text is written for the IDE; a fresh start gets the screen's wording.
        var said = ataShown(result.next);
        if (result.running === true && !result.openIncident) {
            said = ataLabel("demoStarted", "Readings are flowing. An incident opens within a minute.");
            if (ATA.approvalChannel === "app") {
                said = said + " " + ataLabel("demoApproveHere", "Open it here once it's waiting for your decision.");
            }
        }
        client.infoDialog(said);
        ataTitle(client);
        ataRefresh(client);
    }, function () {
        ATA.busy = false;
    });
}

function ataOpenIncident(client, row) {
    if (!row || !row.incidentId) {
        return;
    }
    ATA.incidentId = String(row.incidentId);
    client.goToPage("Incident");
}

function ataNumber(value) {
    if (typeof value === "number") {
        return String(Math.round(value * 100) / 100);
    }
    return ataShown(value);
}

function ataReadings(incident) {
    var labels = ATA.readingLabels[incident.assetClass] || {};
    var lines = [];
    var readings = incident.readings || {};
    var limits = incident.limits || {};
    for (var name in readings) {
        if (Object.prototype.hasOwnProperty.call(readings, name)) {
            var line = ataShown(labels[name] || name) + ": " + ataNumber(readings[name]);
            if (limits[name + "Max"] !== undefined && limits[name + "Max"] !== null) {
                line = line + " (" + ataLabel("alarmLimit", "alarm limit") + " " + ataNumber(limits[name + "Max"]);
                if (limits[name + "Stop"] !== undefined && limits[name + "Stop"] !== null) {
                    line = line + ", " + ataLabel("stopLimit", "stop limit") + " " + ataNumber(limits[name + "Stop"]);
                }
                line = line + ")";
            }
            lines.push(line);
        }
    }
    var triage = incident.triage || {};
    if (triage.limitCheck) {
        lines.push("");
        lines.push(ataShown(triage.limitCheck));
    }
    return lines.join("\n");
}

function ataStepLines(text) {
    // The steps arrive as one paragraph, "1. ... 2. ... 3. ...", sometimes after a lead-in such as "Stop the
    // asset and lock it out first: ... Then:". Each numbered step goes on its own line. Only the next number
    // in sequence, after a space, starts a line, so a number inside a step is never taken for one.
    var s = ataShown(text);
    var cuts = [];
    var from = 0;
    for (var n = 1; n <= 20; n++) {
        var mark = n + ". ";
        var at = s.indexOf(mark, from);
        while (at > 0 && !/\s/.test(s.charAt(at - 1))) {
            at = s.indexOf(mark, at + 1);
        }
        if (at < 0) {
            break;
        }
        cuts.push(at);
        from = at + mark.length;
    }
    if (cuts.length < 2) {
        return s;
    }
    var lines = [];
    if (cuts[0] > 0) {
        lines.push(s.substring(0, cuts[0]).trim());
    }
    for (var k = 0; k < cuts.length; k++) {
        lines.push(s.substring(cuts[k], k + 1 < cuts.length ? cuts[k + 1] : s.length).trim());
    }
    // Triage ends steps that don't start with a lockout with this reminder. It applies to every step, so it
    // gets a line of its own.
    var reminder = "Any hands-on work on the equipment needs it stopped and locked out first.";
    var last = lines[lines.length - 1];
    var at2 = last.lastIndexOf(" " + reminder);
    if (at2 > 0 && at2 + 1 + reminder.length === last.length) {
        lines[lines.length - 1] = last.substring(0, at2);
        lines.push(reminder);
    }
    return lines.join("\n");
}

function ataProposal(triage) {
    var lines = [];
    if (triage.fallback === true) {
        lines.push(ataLabel("fallback", "The AI gave no usable diagnosis. Diagnose this by hand."));
    }
    lines.push(ataLabel("diagnosis", "Diagnosis") + ": " + ataShown(triage.diagnosis));
    lines.push("");
    lines.push(ataLabel("steps", "Steps") + ":");
    lines.push(ataStepLines(triage.recommendedAction));
    lines.push("");
    lines.push(ataLabel("category", "Category") + ": " + ataShown(triage.category));
    lines.push(ataLabel("confidence", "Confidence, a routing signal only") + ": " + ataNumber(triage.confidence));
    var refs = triage.manualRefs || [];
    if (refs.length > 0) {
        lines.push(ataLabel("manualRefs", "Manual sections") + ":");
        for (var i = 0; i < refs.length; i++) {
            lines.push("- " + ataShown(refs[i]));
        }
    }
    return lines.join("\n");
}

function ataScreened(incident) {
    var triage = incident.triage || {};
    var screening = incident.screening || {};
    var lines = [];
    var note = screening.note || {};
    if (note.provided === true && note.used !== true) {
        lines.push(ataLabel("noteWithheld", "The operator's note was withheld."));
    }
    if (triage.injectionSuspected === true) {
        lines.push(ataLabel("injectionFlagged", "Instructions in the alert were flagged and ignored."));
    }
    var pii = note.pii || {};
    var counts = [];
    for (var kind in pii) {
        if (Object.prototype.hasOwnProperty.call(pii, kind) && pii[kind]) {
            counts.push(ataShown(kind) + " " + ataShown(pii[kind]));
        }
    }
    if (counts.length > 0) {
        lines.push(ataLabel("personalData", "Personal data removed") + ": " + counts.join(", "));
    }
    var removed = triage.dataRemoved || [];
    if (removed.length > 0) {
        lines.push(ataLabel("leftOut", "Left out") + ": " + removed.join(", "));
    }
    if (lines.length === 0) {
        lines.push(ataLabel("nothingRemoved", "Nothing was removed."));
    }
    return lines.join("\n");
}

function ataApproval(incident) {
    var a = incident.approval;
    if (!a) {
        return ataLabel("none", "None");
    }
    var lines = [ataLabel("status", "Status") + ": " + ataShown(a.status) + ", " + ataLabel("level", "Level") + " " + ataShown(a.level)];
    if (a.decision) {
        lines.push(ataLabel("decision", "Decision") + ": " + ataShown(a.decision));
    }
    if (a.decidedBy) {
        // The hub records the decider's id. When that's the person signed in, their name says more.
        var by = ataShown(a.decidedBy);
        if (ATA.me && ATA.me.username && a.decidedBy === ATA.me.username) {
            by = ataShown(ATA.me.preferredUsername || ATA.me.username) + " (" + ataLabel("you", "you") + ")";
        }
        lines.push(ataLabel("decidedBy", "Decided by") + ": " + by);
    }
    if (a.comment) {
        lines.push(ataLabel("comment", "Comment") + ": " + ataShown(a.comment));
    }
    return lines.join("\n");
}

function ataTicket(incident) {
    var t = incident.ticket;
    if (!t || !t.number) {
        return ataLabel("noTicket", "No ticket yet.");
    }
    var lines = [ataShown(t.number) + ", " + ataShown(t.status)];
    if (t.url) {
        lines.push(ataShown(t.url));
    }
    return lines.join("\n");
}

function ataHistory(incident) {
    var lines = [];
    var history = incident.history || [];
    for (var i = 0; i < history.length; i++) {
        var h = history[i];
        var at = h.at ? new Date(h.at).toLocaleTimeString() : "";
        lines.push(at + "  " + ataShown(h.step) + " (" + ataShown(h.status) + ")");
    }
    return lines.join("\n");
}

function ataRepeats(incident) {
    var r = incident.repeatAlerts;
    if (!r || !r.conditions || r.conditions.length === 0) {
        return ataLabel("none", "None");
    }
    var line = r.conditions.join(", ");
    if (r.stopCrossed && r.stopCrossed.length > 0) {
        line = line + "\n" + ataLabel("stopMet", "Stop criteria met") + ": " + r.stopCrossed.join(", ");
    }
    return line;
}

function ataIncidentLabels(client) {
    ataButton(client, "backButton", ataLabel("back", "Back"));
    ataText(client, "readingsHeading", ataLabel("readings", "Readings and limits"));
    ataText(client, "proposalHeading", ataLabel("proposal", "Proposed by AI. Check it before acting."));
    ataText(client, "screenedHeading", ataLabel("screened", "What the safety screen removed"));
    ataText(client, "repeatsHeading", ataLabel("repeats", "Repeated alarms"));
    ataText(client, "approvalHeading", ataLabel("approval", "Approval"));
    ataText(client, "commentLabel", ataLabel("comment", "Comment (optional)"));
    ataButton(client, "approveButton", ataLabel("approve", "Approve"));
    ataButton(client, "rejectButton", ataLabel("reject", "Reject"));
    ataText(client, "ticketHeading", ataLabel("ticket", "Ticket"));
    ataButton(client, "closeTicketButton", ataLabel("closeTicketDemo", "Close the mock ticket (demo)"));
    ataText(client, "historyHeading", ataLabel("history", "History"));
}

function ataShowIncident(client) {
    ATA.page = "Incident";
    ataIncidentLabels(client);
    // Hidden until the incident shows they apply, and the last incident's text cleared, so nothing from
    // another incident shows while this one loads or if it can't be read.
    ATA.approvalId = null;
    ataVisible(client, "decisionBox", false);
    ataVisible(client, "closeTicketButton", false);
    var fields = ["incidentTitle", "severityText", "statusText", "readingsText", "proposalText", "screenedText", "repeatsText", "approvalText", "notYoursText", "ticketText", "historyText"];
    for (var i = 0; i < fields.length; i++) {
        ataText(client, fields[i], "");
    }
    if (!ATA.incidentId) {
        client.goToPage("Start");
        return;
    }
    var asked = ATA.incidentId;
    ataCall(client, "com.vantiq.accel.ops.AlertToAction.getIncident", {incident: asked}, function (incident) {
        if (asked !== ATA.incidentId) {
            return;
        }
        var triage = incident.triage || {};
        ataText(client, "incidentTitle", ataShown(incident.assetName || incident.assetId) + ": " + ataShown(incident.condition));
        var severity = ataLabel("severity", "Severity") + " " + ataShown(triage.severity) + " / 5";
        if (triage.stopCriterionMet === true || triage.severity === 5) {
            severity = severity + "  " + ataLabel("stopNow", "Stop the asset now");
        }
        ataText(client, "severityText", severity);
        var sev = client.getWidget("severityText");
        if (sev) {
            sev.fontColor = triage.severity === 5 ? "#B00020" : "#000000";
        }
        ataText(client, "statusText", ataLabel("status", "Status") + ": " + ataShown(incident.status) + "   " + ataShown(incident.incidentId));
        ataText(client, "readingsText", ataReadings(incident));
        ataText(client, "proposalText", ataProposal(triage));
        ataText(client, "screenedText", ataScreened(incident));
        ataText(client, "repeatsText", ataRepeats(incident));
        ataText(client, "approvalText", ataApproval(incident));
        ataText(client, "ticketText", ataTicket(incident));
        ataText(client, "historyText", ataHistory(incident));
        var ticketOpen = incident.demo === true && ATA.demoMode && incident.ticket && incident.ticket.number && incident.status === "ticketRaised";
        ataVisible(client, "closeTicketButton", ticketOpen === true);
        ataMine(client, incident);
    });
}

function ataMine(client, incident) {
    // Approve and Reject show only when this approval is in the caller's own pending list; the hub
    // checks again when the decision arrives.
    ATA.approvalId = null;
    ataVisible(client, "decisionBox", false);
    ataText(client, "notYoursText", "");
    if (!incident.approvalId || !incident.approval || incident.approval.status !== "pending") {
        return;
    }
    var wanted = incident.approvalId;
    ataCall(client, "com.vantiq.accel.notify.Hub.listMyApprovals", {limit: 200}, function (mine) {
        if (ATA.incidentId !== incident.incidentId) {
            return;
        }
        for (var i = 0; mine && i < mine.length; i++) {
            if (mine[i].approvalId === wanted) {
                ATA.approvalId = wanted;
            }
        }
        ataVisible(client, "decisionBox", ATA.approvalId !== null);
        if (ATA.approvalId === null) {
            ataText(client, "notYoursText", ataLabel("notYours", "Only the person asked can decide this."));
        }
    });
}

function ataDecide(client, decision) {
    if (!ATA.approvalId || ATA.busy) {
        return;
    }
    var question = decision === "approve" ? ataLabel("confirmApprove", "Approve this ticket?") : ataLabel("confirmReject", "Reject this ticket?");
    var yes = ataLabel("yes", "Yes");
    // Busy from the first tap, so a second tap can't open a second dialog and send a second decision.
    ATA.busy = true;
    try {
        ataConfirm(client, question, yes, decision);
    } catch (e) {
        ATA.busy = false;
        client.errorDialog(ataMessage(e));
    }
}

function ataConfirm(client, question, yes, decision) {
    client.confirmCustom(question, yes, null, function (clicked) {
        try {
            if (clicked !== yes || !ATA.approvalId) {
                ATA.busy = false;
                return;
            }
            var input = client.getWidget("commentInput");
            var args = {approvalId: ATA.approvalId, decision: decision};
            if (input && input.boundValue) {
                args.comment = String(input.boundValue).substring(0, 500);
            }
            ataCall(client, "com.vantiq.accel.notify.Hub.decideApproval", args, function (result) {
                ATA.busy = false;
                if (input) {
                    input.boundValue = "";
                }
                client.infoDialog(ataLabel("decision", "Decision") + ": " + ataShown(result.outcome));
                ataShowIncident(client);
            }, function () {
                ATA.busy = false;
            });
        } catch (e) {
            ATA.busy = false;
            client.errorDialog(ataMessage(e));
        }
    });
}

function ataCloseTicket(client) {
    if (!ATA.incidentId || ATA.busy) {
        return;
    }
    ATA.busy = true;
    ataCall(client, "com.vantiq.accel.ops.AlertToAction.demoCloseTicket", {incident: ATA.incidentId}, function () {
        ATA.busy = false;
        ataShowIncident(client);
    }, function () {
        ATA.busy = false;
    });
}
""".strip() + "\n"


def row_object(label, fields):
    return {"type": "TypedObject", "defaultLabel": label, "isArray": True, "defaultValue": [],
            "typedObject": {"properties": {f: {"type": "String", "defaultLabel": f} for f in fields}}}


def guarded(call):
    return "try {\n    " + call + "\n} catch (e) {\n    client.errorDialog(ataMessage(e));\n}"


def start_page():
    body = vertical("mainColumn", [
        horizontal("headerRow", [
            text("titleText", "Alert-to-Action", size=20, weight="bold"),
            button("refreshButton", "Refresh"),
        ]),
        text("whoText", "", size=12),
        horizontal("demoRow", [
            widget("Droplist", "packPicker", widthPolicy="sizeToCell"),
            button("demoButton", "Start demo"),
        ]),
        text("waitingText", "", size=14, weight="bold"),
        text("assetsHeading", "Assets", size=16, weight="bold"),
        table("assetsTable", "assetsStream", [("name", "Name"), ("assetClass", "Equipment class"), ("state", "State"),
                              ("severity", "Severity"), ("condition", "Condition")], 8),
        text("incidentsHeading", "Open incidents", size=16, weight="bold"),
        text("tapHint", "", size=12),
        table("incidentsTable", "incidentsStream", [("assetId", "Asset"), ("condition", "Condition"), ("severity", "Severity"),
                                 ("stop", "Stop now"), ("status", "Status"), ("updated", "Updated")], 8),
    ])
    return scrolled("pageScroller", body)


def incident_page():
    def heading(name):
        return text(name, "", size=16, weight="bold")
    body = vertical("incidentColumn", [
        button("backButton", "Back"),
        text("incidentTitle", "", size=18, weight="bold"),
        text("severityText", "", size=16, weight="bold"),
        text("statusText", "", size=12),
        heading("readingsHeading"), text("readingsText", ""),
        heading("proposalHeading"), text("proposalText", ""),
        heading("screenedHeading"), text("screenedText", ""),
        heading("repeatsHeading"), text("repeatsText", ""),
        heading("approvalHeading"), text("approvalText", ""),
        text("notYoursText", "", size=12),
        vertical("decisionBox", [
            text("commentLabel", "", size=12),
            widget("MultilineInput", "commentInput", widthPolicy="sizeToCell", rows=3, optional=True,
                   placeholder="", defaultValue=""),
            horizontal("decisionRow", [button("approveButton", "Approve"), button("rejectButton", "Reject")]),
        ]),
        heading("ticketHeading"), text("ticketText", ""),
        button("closeTicketButton", "Close the mock ticket (demo)"),
        heading("historyHeading"), text("historyText", "", size=12),
    ])
    return scrolled("incidentScroller", body)


def build():
    return {
        "name": NAME,
        "controllers": {
            "client": {"customCode": CODE},
            "dataStream": {"incidentChanges": {"onDataArrived": guarded("ataSoon(client);")}},
            "page": {
                "Start": {
                    "onClientStart": guarded("ataPageStarted(\"Start\");\n    ataStart(client);"),
                    "onStart": guarded("ataPageStarted(\"Start\");\n    if (ATA.page !== \"Start\") { ataStart(client); }"),
                    "onEnd": guarded("ataPageEnded(\"Start\");"),
                    "widgets": {
                        "refreshButton": {"onClick": guarded("ataRefresh(client);")},
                        "demoButton": {"onClick": guarded("ataStartDemo(client);")},
                        "packPicker": {"onChange": guarded("ataTitle(client);")},
                        "incidentsTable": {"onSelect": guarded("ataOpenIncident(client, extra);")},
                    },
                },
                "Incident": {
                    "onStart": guarded("ataPageStarted(\"Incident\");\n    ataShowIncident(client);"),
                    "onEnd": guarded("ataPageEnded(\"Incident\");"),
                    "widgets": {
                        "backButton": {"onClick": guarded("client.goToPage(\"Start\");")},
                        "approveButton": {"onClick": guarded("ataDecide(client, \"approve\");")},
                        "rejectButton": {"onClick": guarded("ataDecide(client, \"reject\");")},
                        "closeTicketButton": {"onClick": guarded("ataCloseTicket(client);")},
                    },
                },
            },
        },
        "models": {"dataObjects": {"__GLOBAL__": {"properties": {
                        "assetRow": row_object("Asset row", ["name", "assetClass", "state", "severity", "condition"]),
                        "incidentRow": row_object("Incident row", ["incidentId", "assetId", "condition", "severity", "stop", "status", "updated"]),
                    }}, "__PARAMETERS__": {"properties": {}}},
                   "dataStreams": [
                       {"v": 1, "uuid": uid("assetsStream"), "name": "assetsStream", "type": 5, "dataObjectName": "assetRow"},
                       {"v": 1, "uuid": uid("incidentsStream"), "name": "incidentsStream", "type": 5, "dataObjectName": "incidentRow"},
                       {"v": 1, "uuid": uid("incidentChanges"), "name": "incidentChanges", "type": 8,
                        "service": SVC, "serviceEventName": "IncidentChanged"},
                   ]},
        "options": {"v": 5, "productV": "7.18", "showGridWhileEditing": False,
                    "description": "Alert-to-Action's operator screen: assets and their state, open incidents, an incident's readings, AI proposal and screening, Approve and Reject for the person asked, the ticket and the history. Calls public procedures only, and no call carries an identity.",
                    "badgeCount": 0, "themeName": "light", "docAssets": [],
                    "componentConfiguration": {"configurationProperties": []}},
        "resourceBinding": {"requiredResources": []},
        "targetDevice": "all",
        "isLaunchable": True,
        "isComponent": False,
        "userList": [],
        "views": {
            "Start": {"layoutType": "single", "bodyChildren": [start_page()], "footerChildren": [], "hasFooter": False,
                      "data": {"properties": {}}},
            "Incident": {"layoutType": "single", "bodyChildren": [incident_page()], "footerChildren": [], "hasFooter": False,
                         "data": {"properties": {}}},
        },
        "ars_properties": {"viaPrompt": "Alert-to-Action operator screen: a start page with assets, open incidents and the approvals waiting for the signed-in person, and an incident page with Approve and Reject.",
                           "viaIsModified": False},
    }


def main():
    folder = pathlib.Path(sys.argv[1])
    client = build()
    if "--schema" in sys.argv:
        import jsonschema
        schema = json.loads(pathlib.Path(sys.argv[sys.argv.index("--schema") + 1]).read_text(encoding="utf-8"))
        errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(client), key=lambda e: list(e.path))
        for e in errors[:20]:
            print("schema:", "/".join(str(p) for p in e.path), e.message[:200])
        if errors:
            sys.exit(f"{len(errors)} schema errors")
        print("valid against the client schema")
    out = folder / "clients/com/vantiq/accel/ops/OperatorScreen.json"
    if "--out" in sys.argv:
        out = pathlib.Path(sys.argv[sys.argv.index("--out") + 1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(client, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
