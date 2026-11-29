# Alert-to-Action 0.3.0: presentation run

A live demo on the operator screen in `AssetReusability_Test2` on test.vantiq.com. Test2 has the real OpenAI key; the author namespace doesn't, so every triage there falls back. Present in a browser, signed in as a developer in Test2: you can approve because you press Start demo. The screen was tried in desktop Chrome on 2026-11-24, with the pumps and distribution packs, through Approve and closing the ticket. Nobody has tried it on a phone, so present from a desktop browser and rehearse once on that machine.

## Before the audience (5 minutes)

Test2 is no longer in demo mode. Its configuration was restored on 2026-11-29, after the presentation; see NOTES, "Test2 configuration restored (2026-11-29)". To present again:
- Take the Test2 lock in its own step.
- Set Alert-to-Action's configuration to `{"demoMode": true}` by name.
- Run `healthCheck`, and run `loadPack(name)` for any pack it reports as differing from its shipped version.
- Release the lock.

1. Open `https://test.vantiq.com/ui/rtc/index.html?run=com.vantiq.accel.ops.OperatorScreen&targetNS=AssetReusability_Test2` and sign in.
2. Check the start page: the title "Pump station", your name and id under it, the pack list next to Start demo, "Waiting for your decision: 0", and no open incidents. If an incident is open, reset (below).
3. Assets lists P-101 and T-14 only; S-3 appears once the machining demo has run. If release-test assets ("Release test pump…") are back, a release window has run since 2026-11-24: remove them as NOTES describes, under "Release-test assets removed from Test2 (2026-11-24)".

Since catalog version 17 (2026-11-24), the screen works like this:
- The text is left-aligned, and the AI's steps show one per line.
- The title follows the pack you pick.
- Start demo says an incident opens within a minute.
- "Decided by" shows your name with "(you)".

If the text shows centred again, the runtime has renamed the class the screen's style rule uses. It's cosmetic: carry on.

In catalog version 17 (released 0.3.0), an approval you leave for two minutes doesn't ask you again: the incident closes as `expired` (found 2026-11-29). `healthCheck`'s warning that no escalationApprover is set is accurate there. The next patch, 0.3.1, asks you again at level 2.

## The run (about 3 minutes)

| Time | You do | The screen shows |
|---|---|---|
| 0:00 | Choose **Pump station**, press **Start demo** | "Readings are flowing…" Close the dialog. P-101 appears under Assets |
| about 0:35 to 0:55 | Wait | P-101's incident under Open incidents, then, once the AI has proposed, "Waiting for your decision: 1". That took 47 s in the rehearsal, 54 s in the browser run and 43 s after the screen fixes |
| about 0:55 | Tap the incident | The incident page: severity (3 of 5 in the rehearsal, lubrication), readings against their limits, the proposal marked "Proposed by AI. Check it before acting.", the manual sections, what the safety screen removed, Repeated alarms with vibrationHigh (the second alarm, already joined), Approve and Reject |
| before 2:00 | Type a comment, tap **Approve**, then **Yes** | "Decision: recorded", then status ticketRaised with the mock ticket's number |
| then | Tap **Close the mock ticket (demo)** | Status closed; the history lists every step. The rehearsal ended 73 s after the start |

Approve within two minutes of the incident. In version 17 an unanswered approval closes the incident as `expired`. From 0.3.1 it asks you again at level 2, which can be a scene of its own.

The other packs, both marked "not evaluated" on the screen; say so. The title changes to the pack you pick.
- **Distribution network:** transformer T-14 on a summer peak with a cooling fan down. The incident appears at about 0:45 and waits for you 5 to 15 seconds later, with no second alarm.
- **Machining cell:** spindle S-3. Vibration opens the incident at about 0:35, high temperature joins it at about 0:40, and it waits for you about 10 to 15 seconds after it opens.

## Reset between runs

- A run that ends with the mock ticket closed needs no reset. Wait one minute before starting the same pack again: its generator runs for a minute.
- If an incident is still open (not approved, rejected or closed), Start demo says so. In the IDE, run `com.vantiq.accel.ops.AlertToAction.closeIncident("P-101", "demo reset")`, with `T-14` or `S-3` for the other packs.
- After the presentation, the coordinator restored Test2's earlier configuration on 2026-11-29, from the record in NOTES under "Release (Test2, 2026-11-23, build `55f6b15`, catalog version 15)".

## If a triage falls back

The proposal reads "The AI gave no usable diagnosis. Diagnose this by hand." and the severity is 3, or 5 if the code found a stop criterion. The model call failed, but the approval is still asked. Say so: "this is what happens when the AI service is down: the alert isn't lost and a person still decides." Then reset, run `com.vantiq.accel.ai.Models.healthCheck()` in the IDE, and start again. If it falls back twice, carry on with the approval and the ticket, which don't need the model.

## What a run costs

Per incident: one screening call on the operator's note, one embedding for the manual search, one triage call (gpt-4.1-mini) and one screening call on the summary. The repeated alarm's message is screened with patterns, without a model call. So a run is three model calls and one embedding, well under one cent. `healthCheck` adds one five-token call.
