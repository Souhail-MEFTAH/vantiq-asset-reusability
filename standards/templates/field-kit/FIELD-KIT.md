# <Asset title> field kit

*For SEs and partners who demo <Asset title> or adapt it for a customer. One paragraph: who it's for and how it relates to the README.*

The story in one sentence: *<what happens, from the trigger to the outcome, in the customer's words>.* *<One sentence on which native Vantiq parts carry it.>*

## Setup

*How long it took you, in a namespace connected to the catalog, and what the presenter must bring (a Secret, an account).*

1. **<Secret or prerequisite>.** *Where to create it in the IDE. Never ask for a key anywhere else.*
2. **<Dependency 1>.** `Subscriber.installAssembly("<assembly>", "<catalog>", {<settings>})`. Check: *<its healthCheck>*.
3. **<Dependency in its test mode>.** *Install it so nothing leaves the namespace, and say where captured output goes.*
4. **<The asset, in demo mode>.** `Subscriber.installAssembly("<assembly>", "<catalog>", {demoMode: true})`.
5. **Check.** *`healthCheck()` result that proves the demo will work, and what to read when it doesn't.*
6. **Dry run.** *The shortest run of the demo, its expected result, and how to reset.*

*One sentence: what leaves the namespace in demo mode (ideally only model calls) and what the demo does when a dependency could send for real.*

## Demo script

*Total time for the main path, plus optional scenes. What to have open in the IDE.*

### 1. <Scene> (<minutes>)

*The call to run.*

> "*What to say: two or three sentences in the customer's terms.*"

*What to point at on screen, naming the native Vantiq part.*

### 2. <Scene> (<minutes>)

*Repeat per scene. Include the moment where a person decides, and show the record it leaves.*

### Optional: <failure or edge case worth showing> (<minutes>)

*Timeouts, a repeated event, an injection attempt: show that the safeguards hold.*

### Questions customers ask

| Question | Answer |
|---|---|
| *Can the AI act on its own?* | *What needs a person, and what checks it.* |
| *What data goes to the model provider?* | *Exactly what, from the README's Privileges and data.* |
| *What if a dependency is down?* | *The behaviour you tested.* |
| *Is it a product?* | *An accelerator built from product features: supplied as is, designed to be changed.* |

### Reset between demos

*The calls that return the namespace to the start of the script.*

## Customization points

### <Data model>

*The type to fill, with a concrete snippet.*

### <Thresholds, rules or triggers>

*Where they live, how fast changes apply, how real data gets in.*

### <Knowledge: manuals, indexes, prompts>

*How to load the customer's content and check it loaded. Remove demo content for customer work.*

### <People and channels>

*Approvers, recipients, escalation, per channel.*

### <System of record>

*How to point the asset at the customer's system, and its pilot mode.*

### Going live

*The settings to change from the demo install, and the check that lists what's still missing.*

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| *<healthCheck issue or symptom>* | *<cause found while building or testing>* | *<the fix, as a call or a setting>* |

## Extension points

- **<Not built: feature>.** *What it would do, what it needs (quota, product, permission), where it would plug in.*
