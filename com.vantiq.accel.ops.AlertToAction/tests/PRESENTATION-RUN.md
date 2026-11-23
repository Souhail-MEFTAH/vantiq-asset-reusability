# Alert-to-Action 0.3.0: presentation run

A live demo on the operator screen in `AssetReusability_Test2` on test.vantiq.com. Test2 has the real OpenAI key; the author namespace doesn't, so every triage there falls back. Present in a browser, signed in as a developer in Test2: you can approve because you press Start demo. Nobody has opened the screen in a browser or the mobile app yet, so rehearse once first, on the device you'll present from.

## Before the audience (5 minutes)

1. Open `https://test.vantiq.com/ui/rtc/index.html?run=com.vantiq.accel.ops.OperatorScreen&targetNS=AssetReusability_Test2` and sign in.
2. Check the start page: the title "Pump station", your name and id under it, the pack list next to Start demo, "Waiting for your decision: 0", and no open incidents. If an incident is open, reset (below).

If you run `healthCheck` in the IDE: in an `app` demo, `healthCheck` warns that no escalationApprover is set. Ignore it there: the escalation asks the person who pressed Start demo again.

## The run (about 3 minutes)

| Time | You do | The screen shows |
|---|---|---|
| 0:00 | Choose **Pump station**, press **Start demo** | "Readings are flowing…" Close the dialog. P-101 appears under Assets |
| about 0:35 to 0:50 | Wait | P-101's incident under Open incidents, then, once the AI has proposed, "Waiting for your decision: 1". In the rehearsal that took 47 s |
| about 0:50 | Tap the incident | The incident page: severity (3 of 5 in the rehearsal, lubrication), readings against their limits, the proposal marked "Proposed by AI. Check it before acting.", the manual sections, what the safety screen removed, Repeated alarms with vibrationHigh (the second alarm, already joined), Approve and Reject |
| before 2:00 | Type a comment, tap **Approve**, then **Yes** | "Decision: recorded", then status ticketRaised with the mock ticket's number |
| then | Tap **Close the mock ticket (demo)** | Status closed; the history lists every step. The rehearsal ended 73 s after the start |

Approve within two minutes of the incident, or it escalates and asks you again at level 2. That can be a scene of its own.

The other packs, both marked "not evaluated" on the screen; say so. The title stays "Pump station", the default pack's.
- **Distribution network:** transformer T-14 on a summer peak with a cooling fan down. The incident appears at about 0:45 and waits for you about 10 to 15 seconds later, with no second alarm.
- **Machining cell:** spindle S-3. Vibration opens the incident at about 0:35, high temperature joins it at about 0:40, and it waits for you about 10 to 15 seconds after it opens.

## Reset between runs

- A run that ends with the mock ticket closed needs no reset. Wait one minute before starting the same pack again: its generator runs for a minute.
- If an incident is still open (not approved, rejected or closed), Start demo says so. In the IDE, run `com.vantiq.accel.ops.AlertToAction.closeIncident("P-101", "demo reset")`, with `T-14` or `S-3` for the other packs.
- After the presentation, Test2's earlier configuration is restored from the record in NOTES, under "Release (Test2, 2026-11-23, build `55f6b15`, catalog version 15)".

## If a triage falls back

The proposal reads "The AI gave no usable diagnosis. Diagnose this by hand." and the severity is 3, or 5 if the code found a stop criterion. The model call failed, but the approval is still asked. Say so: "this is what happens when the AI service is down: the alert isn't lost and a person still decides." Then reset, run `com.vantiq.accel.ai.Models.healthCheck()` in the IDE, and start again. If it falls back twice, carry on with the approval and the ticket, which don't need the model.

## What a run costs

Per incident: one screening call on the operator's note, one embedding for the manual search, one triage call (gpt-4.1-mini) and one screening call on the summary. The repeated alarm's message is screened with patterns, without a model call. So a run is three model calls and one embedding, well under one cent. `healthCheck` adds one five-token call.
