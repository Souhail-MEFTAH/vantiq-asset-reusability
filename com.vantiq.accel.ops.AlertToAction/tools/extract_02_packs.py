"""Writes the `en` language pack and the `pumps` industry pack from 0.2.0's code, so the packs hold exactly
what that code held. It is run once, when the packs were created; after that the pack documents are the
source.

Usage: python -I tools/extract_02_packs.py <asset folder>

It reads the 0.2.0 sources from Git commit b444ad4 (the last commit before 0.3.0's code). Before writing,
it checks that recomposing the prompt's instructions from the pack, as 0.3.0's buildPrompt does, gives
0.2.0's text byte for byte, and it stops if not.
"""
import json
import pathlib
import re
import subprocess
import sys

COMMIT = "b444ad4"
OPS = "com.vantiq.accel.ops.AlertToAction/procedures/com/vantiq/accel/ops/"
LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"')


def source(name):
    return subprocess.run(["git", "show", f"{COMMIT}:{OPS}{name}"], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def literals(text, start, end):
    a = text.index(start)
    b = text.index(end, a)
    return [json.loads('"' + m + '"') for m in LITERAL.findall(text[a:b])]


def one(text, start, end):
    found = literals(text, start, end)
    assert len(found) == 1, (start, found)
    return found[0]


def main():
    folder = pathlib.Path(sys.argv[1])
    prompt = source("TriageAgent_buildPrompt.vail")
    parts = literals(prompt, "var instructions = ", "\nvar fenceId")
    assert len(parts) == 17, len(parts)
    instructions_02 = "".join(parts)
    rule1, rule3, rule7 = parts[2], parts[4], parts[8]
    examples = parts[9:17]

    symptom = "in a pump manual, a hot bearing frame with high vibration is a bearing problem, so name the bearings and plan a bearing change"
    steady = "such as a steady seal leak"
    hands_on = "alignment, bearings, seals, couplings"
    assert rule1.count(symptom) == 1 and rule3.count("(" + steady + ")") == 1 and rule7.count("(" + hands_on + ")") == 1
    r1a, r1b = rule1.split(symptom)
    r3a, r3b = rule3.split("(" + steady + ")")
    r7a, r7b = rule7.split("(" + hands_on + ")")
    assert all(e.endswith("\n") for e in examples[:7]) and not examples[7].endswith("\n")
    example_texts = [e[:-1] for e in examples[:7]] + [examples[7]]

    # The composition 0.3.0's buildPrompt uses. The fixed parts stay in code, so print them for the code.
    fixed = {"head": parts[0] + parts[1] + r1a, "afterSymptom": r1b + parts[3] + r3a + "(",
             "afterSteady": ")" + r3b + parts[5] + parts[6] + parts[7] + r7a + "(", "afterHandsOn": ")" + r7b}
    composed = (fixed["head"] + symptom + fixed["afterSymptom"] + steady + fixed["afterSteady"] + hands_on
                + fixed["afterHandsOn"] + "\n".join(example_texts))
    assert composed == instructions_02, "recomposed instructions differ from 0.2.0"

    flags_src = source("TriageAgent_noteFlags.vail")
    kinds = re.findall(r'kind: "(\w+)", pattern: "((?:[^"\\]|\\.)*)"', flags_src)
    note_flags = [{"kind": k, "pattern": json.loads('"' + p + '"')} for k, p in kinds]
    assert [f["kind"] for f in note_flags] == ["approval", "ticket", "severity", "lockout", "instructions"]

    doubt_src = source("TriageAgent_sensorDoubt.vail")
    sensor = literals(doubt_src, "var patterns = [", "]\n    for")
    assert len(sensor) == 5

    stop_src = source("TriageAgent_stopCheck.vail")
    denied = one(stop_src, "var denied = ", "\n")
    persists = one(stop_src, "var persists = ", "\n")
    repaired = one(stop_src, "var repaired = note.matches(", "\n")
    clause_split = one(stop_src, "var clauses = note.split(", "\n")
    past = one(stop_src, "!(repaired && current.matches(", ")))")

    rise_src = source("TriageAgent_riseInNote.vail")
    words = literals(rise_src, "var numberWords = ", "\n")
    number_words = [[words[i], words[i + 1]] for i in range(0, len(words), 2)]
    number = one(rise_src, "var number = ", "\n")
    from_to = literals(rise_src, "var fromTo = ", "\n")
    by_amount = literals(rise_src, "var byAmount = ", "\n")
    during = literals(rise_src, "var during = ", "\n")
    sentence_split = one(rise_src, "for (sentence in note.split(", "\n")
    about_temp = one(rise_src, "var aboutTemperature = text.matches(", " || (")
    about_other = one(rise_src, "var aboutOther = text.matches(", "\n")
    rise_subjects = "bearing|frame"
    assert about_temp == "(?s).*(temp|°|\\bdeg|\\b[0-9.]+\\s*c\\b|" + rise_subjects + ").*"
    temperature_words = "temp|°|\\bdeg|\\b[0-9.]+\\s*c\\b"

    categories_src = source("TriageAgent_checkResult.vail")
    categories = json.loads(re.search(r"if \((\[[^\]]*\])\.includes\(proposed\)\)", categories_src).group(1))
    assert "sensor" in categories and "other" in categories

    demo = source("AlertToAction_demoStopCriteria.vail")
    observations = []
    for m in re.finditer(r'\{name: "([^"]+)", pattern: "((?:[^"\\]|\\.)*)"(?:, unless: "((?:[^"\\]|\\.)*)")?\}', demo):
        o = {"name": m.group(1), "pattern": json.loads('"' + m.group(2) + '"')}
        if m.group(3) is not None:
            o["unless"] = json.loads('"' + m.group(3) + '"')
        observations.append(o)
    assert len(observations) == 5

    en = {
        "name": "en", "kind": "language", "version": "1", "title": "English", "language": "en",
        "noteFlags": note_flags,
        "sensorDoubt": sensor,
        "stopCheck": {"denied": denied, "persists": persists, "repaired": repaired, "pastTense": past, "clauseSplit": clause_split},
        "riseInNote": {"numberWords": number_words, "number": number,
                       "fromTo": from_to[0] + number + from_to[1] + number + from_to[2],
                       "byAmount": by_amount[0] + number + by_amount[1],
                       "during": during[0] + number + during[1],
                       "sentenceSplit": sentence_split, "temperatureWords": temperature_words, "otherMeasures": about_other},
        "labels": {
            "appTitle": "Alert-to-Action", "signedInAs": "Signed in as", "assets": "Assets", "openIncidents": "Open incidents",
            "waitingForYou": "Waiting for your decision", "refresh": "Refresh", "startDemo": "Start demo",
            "colAsset": "Asset", "colName": "Name", "colClass": "Equipment class", "colState": "State", "colSeverity": "Severity",
            "colCondition": "Condition", "colStop": "Stop now", "colStatus": "Status", "colUpdated": "Updated",
            "stateNormal": "normal", "yes": "Yes", "no": "No", "none": "None",
            "signedOut": "You're signed out of Vantiq. Sign in again.", "requestFailed": "The server refused the request.",
            "notEvaluated": "Not evaluated",
            "pack": "Demo", "tapIncident": "Tap an incident to open it.", "back": "Back", "incident": "Incident",
            "severity": "Severity", "stopNow": "Stop the asset now", "status": "Status",
            "readings": "Readings and limits", "alarmLimit": "alarm limit", "stopLimit": "stop limit",
            "proposal": "Proposed by AI. Check it before acting.", "diagnosis": "Diagnosis", "steps": "Steps",
            "category": "Category", "confidence": "Confidence, a routing signal only", "manualRefs": "Manual sections",
            "fallback": "The AI gave no usable diagnosis. Diagnose this by hand.",
            "screened": "What the safety screen removed", "noteWithheld": "The operator's note was withheld.",
            "injectionFlagged": "Instructions in the alert were flagged and ignored.", "personalData": "Personal data removed",
            "leftOut": "Left out", "nothingRemoved": "Nothing was removed.",
            "repeats": "Repeated alarms", "stopMet": "Stop criteria met",
            "approval": "Approval", "level": "Level", "decidedBy": "Decided by", "comment": "Comment (optional)",
            "approve": "Approve", "reject": "Reject", "notYours": "Only the person asked can decide this.",
            "confirmApprove": "Approve this ticket?", "confirmReject": "Reject this ticket?", "decision": "Decision",
            "ticket": "Ticket", "noTicket": "No ticket yet.", "closeTicketDemo": "Close the mock ticket (demo)",
            "history": "History", "signedInId": "your id", "you": "you",
            "demoStarted": "Readings are flowing. An incident opens within a minute.",
            "demoApproveHere": "Open it here once it's waiting for your decision."},
    }
    pumps = {
        "name": "pumps", "kind": "industry", "version": "1", "title": "Pump station", "evaluated": True,
        "resultSchema": "TriageResult", "assetNoun": "pump",
        "assetClasses": [{
            "assetClass": "centrifugal-pump", "title": "Centrifugal pump",
            "manualDocument": "com/vantiq/accel/ops/AlertToAction/manuals/centrifugal-pump.md",
            "defaults": {"temperatureMax": 80.0, "temperatureStop": 95.0, "vibrationMax": 4.5, "vibrationStop": 7.1, "dwellSeconds": 20},
            "stopCriteria": {"limits": {"temperature": 95, "vibration": 7.1}, "rises": {"temperature": {"amount": 5, "minutes": 10}},
                             "observations": observations, "source": "CP-400 manual, When to stop the pump at once"}}],
        "categories": categories,
        "prompt": {"symptomExample": symptom, "steadyFaultExample": steady, "handsOnExamples": hands_on, "examples": example_texts},
        "safetyWords": {"riseSubjects": rise_subjects},
        "readingLabels": {"temperature": "Bearing frame temperature (°C)", "vibration": "Bearing housing vibration (mm/s RMS)",
                          "pressure": "Discharge pressure (bar)", "flowRate": "Flow (m³/h)"},
        "scenario": {"assetId": "P-101", "name": "Cooling water pump 1", "assetClass": "centrifugal-pump", "site": "Demo plant, building C",
                     "manufacturer": "Example Pumps", "model": "CP-400", "generator": "com.vantiq.accel.ops.PumpSimulation"},
        "labels": {"appTitle": "Pump station", "asset": "Pump"},
    }
    out = folder / "documents/com/vantiq/accel/ops/AlertToAction/packs"
    out.mkdir(parents=True, exist_ok=True)
    for pack in (en, pumps):
        path = out / f"{pack['name']}.json"
        path.write_text(json.dumps(pack, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        meta = {"name": f"com/vantiq/accel/ops/AlertToAction/packs/{pack['name']}.json", "fileType": "application/json"}
        (out / f"{pack['name']}.json._vqmeta").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print("wrote", path.name)
    (folder / "tools" / "prompt_fixed_parts.json").write_text(json.dumps(fixed, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("recomposed instructions are identical to 0.2.0's; fixed parts in tools/prompt_fixed_parts.json")


if __name__ == "__main__":
    main()
