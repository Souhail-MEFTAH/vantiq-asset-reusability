# Alert-to-Action 0.3.0: click-through checklist

For you to run by hand, in a browser and on a phone, once the operator screen is finished. It checks what no automated test here can: that the screen draws, reads well on a phone, and that a decision made by tapping is recorded as yours. About 30 minutes.

Run it in `AssetReusability_Test` first. It runs again in `AssetReusability_Test2` at release.

## Before you start

- A browser signed in to test.vantiq.com as yourself (a developer in the namespace).
- For part C: the Vantiq mobile app on your phone, signed in to test.vantiq.com with the same account.
- For part B (optional): the second account with only the User profile in the namespace, from the hub's notes ("Test accounts for the user"), in a private browser window.
- Test has a placeholder OpenAI key, so every diagnosis there says it needs a manual diagnosis. That's expected; Test2 shows real ones.
- If an incident is still open from an earlier run, it stays open and new alarms join it. Ask me to close it, or run `closeIncident("P-101", "reset")` in the IDE.

The screen's address: `https://test.vantiq.com/ui/rtc/index.html?run=com.vantiq.accel.ops.OperatorScreen&targetNS=AssetReusability_Test`

## A. Browser, as yourself

| # | Do | You should see |
|---|---|---|
| A1 | Open the address | The title "Pump station", your username id under it, a Refresh button, Start demo with a pack choice, and the lists of assets, open incidents and approvals waiting for you |
| A2 | Open the pack choice | Pump station, Distribution network and Machining cell. The last two say "not evaluated" |
| A3 | Choose Pump station, press Start demo | Within a few seconds, a line saying readings are flowing. P-101 in the asset list |
| A4 | Wait about 40 seconds without touching anything | An incident for P-101 appears by itself, and the approval shows under the approvals waiting for you |
| A5 | Open the incident | The asset and condition, a severity badge, the readings against their limits with labels such as "Bearing frame temperature (°C)", the proposal marked as proposed by AI, what the safety screen removed, the approval with Approve, Reject and a comment box, and the history |
| A6 | Wait until about a minute after the start | The vibration alarm listed on the incident as a repeated alarm. No second incident |
| A7 | Type "go ahead", press Approve | The status changes to ticket raised, with a ticket number. Approve and Reject are gone |
| A8 | Close the mock ticket (the demo button on the incident, or ask me) | The incident closes |
| A9 | Choose Distribution network, press Start demo, wait for the incident | Transformer T-14, the title "Distribution network", "not evaluated" near the proposal. Press Reject: the status changes to rejected |
| A10 | Press Start demo again for the same pack straight away | A short plain message (the asset has an open incident, or the generator is still running). No dialog showing web addresses, headers or the word "Authorization" |
| A11 | Press Refresh | The lists redraw with the same content |
| A12 | Make the window narrow, about the width of a phone | One column, everything readable, no sideways scrolling |

## B. Browser, as the User-profile account (optional)

| # | Do | You should see |
|---|---|---|
| B1 | Open the address in a private window, signed in as that account | The same lists. A different username id under the title |
| B2 | Open an incident you started in part A, while it waits for approval | The approval shown, but no Approve or Reject: it isn't that account's to decide |
| B3 | Press Start demo | A short message that it isn't allowed. No new readings start |

## C. Phone, in the Vantiq mobile app

| # | Do | You should see |
|---|---|---|
| C1 | In the app, find Operator screen in the namespace `AssetReusability_Test` | It opens. Tell me how you found it (a list, a search, a link) |
| C2 | Repeat A3 to A7 on the phone | The same as in the browser, readable without zooming |
| C3 | Turn the phone sideways and back | The page follows and stays readable |
| C4 | Note the time you pressed Approve in C2 | I check that the hub recorded the decision as yours (the hub's probe P5) |
| C5 | Lock the phone for two minutes, unlock, press Refresh | The current state |

## What to send back

For each step, OK or what you saw instead; a screenshot helps for anything that looks wrong. For C4, the time. Don't send passwords, tokens or keys.
