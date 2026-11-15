# Field kit template

Every solution accelerator ships a field kit before it leaves Development (standards §12.1): the document an SE or partner opens to get a demo running, give it, adapt it for a customer and get unstuck. `FIELD-KIT.md` in this folder is the outline. The first kit built from it is Alert-to-Action's (`com.vantiq.accel.ops.AlertToAction`, document `com/vantiq/accel/ops/AlertToAction/FIELD-KIT.md`).

## How to use it

1. Copy `FIELD-KIT.md` into the asset's documents as `com/vantiq/accel/<domain>/<AssetName>/FIELD-KIT.md`, list it in the project's `resources` and `visibleResources`, and point to it from the README's introduction.
2. Replace every `<...>` and delete the guidance lines in italics.
3. Run the setup and the demo script yourself, in a clean namespace, timing each step. Write the times you measured, not estimates.
4. Do the final pass for language (no stock phrases, no bold lead-in on every bullet) before release.

## What makes a kit usable

- **Setup in minutes.** The kit's setup ends with a check that proves the demo will work (`healthCheck` plus a dry run). If setup needs more than one Secret or one person's credentials, say so at the top.
- **A demo that can't misfire in front of a customer.** The demo runs offline by default: test modes on every outbound dependency, and a demo setting that refuses to run when one is off. Anything the presenter does on behalf of a person (an approval, a closed ticket) is an explicit call, logged, and impossible outside demo mode.
- **Talk track tied to what's on screen.** Each scene names the call to run, what appears, and two or three sentences to say. Point at the native Vantiq parts by name, because that's what the customer is buying.
- **Customization points a partner can follow without the builder.** One subsection per point, each with a concrete snippet: data model, thresholds or rules, knowledge (manuals, indexes), people and channels, the system of record.
- **Troubleshooting from symptoms.** A table of "what you see, why, what to do", written from the failures met while building and testing, not from imagination.
- **Honest extension points.** What isn't built, what it would need (quotas, products, permissions), and where it would plug in.
