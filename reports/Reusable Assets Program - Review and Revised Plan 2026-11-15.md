# Reusable assets program: review and revised plan

Souhail Meftah, 15 November 2026. Internal.

## Bottom line

Four weeks in, the program has produced careful engineering that no field engineer or partner can use yet. We have nine assets, nine recipes and a reference architecture. Nobody outside the program has installed one, seen one, or been asked what they need. The portfolio covers one of about a dozen solution patterns Vantiq sells. A field engineer would need about a week, and our help getting in, to reach a customer-ready demo. A partner couldn't build a customer project on it at all.

The engineering is sound and most of it stays. What changes is the order of work. First we make one thing a field engineer can show and a partner can adapt, and put it in their hands. After that, what they ask for decides what gets built. This plan does that in 90 days. At day 90 there is a checkpoint: if no asset has been used in a customer engagement by then, we stop building and rethink.

## How the review was done

I had the program reviewed from three angles, each by a reviewer who hadn't built it and worked from the repository alone:

1. A field engineer with a utility demo due in three days and a four-week manufacturing proof of concept starting Monday.
2. A partner delivery lead who has to obtain, adapt, rebrand and support the assets for years, in Japan and the Gulf.
3. A demand map: what Vantiq's field and partners sell, from our October research and Vantiq's public material this month, set against what we built.

These are desk reviews. They stand in for the field and partner interviews, which are the first step of the plan. The full notes, with file references and links, are in `research_notes/Program review 2026-11/`.

## What the review found

### A field engineer can't demo it without us

Alert-to-Action and its field kit are the one thing a field engineer would use, and the kit is good. Four other assets would be used only as parts of it. For two weeks the demo couldn't run at all, because a fault on the test server broke the AI step. That was fixed on 15 November.

- **Nothing to look at.** None of the nine assets has a screen. The demo is Execute dialogs and JSON in the IDE.
- **No way in.** The kit assumes a namespace already connected to our catalog, which sits on the test server. No asset has a named owner to ask.
- **One industry.** Below the data layer the flagship knows only pumps: its prompt examples and fault categories are in code. Re-skinning it for a utility takes about three days, or five with a screen and a real phone approval.
- **Nothing has run against a real system.** The first live ServiceNow call and the first live approval would happen in front of the customer.
- **Written for builders.** The root README runs to 2,900 words and opens with "for the enablement team". Most asset READMEs run 4,000 to 7,000 words.

### A partner can't build on it

- **No license** and no statement of who owns what a partner derives.
- **No way to get the assets** outside Vantiq's test server: no repository, no export, and dependent assets name our catalog in their project files.
- **Nothing is released.** All nine sit in Validation with no owner, no support label and no badge, verified only on pre-release builds.
- **No way to adapt beyond settings.** An installed assembly is read-only. Rebranding means renaming about 1,600 references in 360 files, and there is no fork or upgrade guide.
- **English, OpenAI and cloud are built in.** Approval text, reply words and parts of the safety check are fixed in code. PII patterns cover US and UK identifiers only. Azure OpenAI, local models and edge servers are documented but untested.
- **Our own contribution rule can't be met.** The metadata schema accepts only `com.vantiq.accel` names, and the standards forbid partners from using that root.

The partner reviewer did find the know-how usable today: the platform findings, the reference architecture and several of the designs.

### It covers one demand pattern out of about a dozen

The main patterns, from the demand map:

| What Vantiq sells | Evidence | Our coverage |
|---|---|---|
| Disaster response and multi-agency coordination | D-Resilio with NTT Data in Japan, in production; Aegis with Radenta in the Philippines | None |
| City safety with video-led command centers | KAFD with NEC | None |
| Industrial anomaly to maintenance action | LS Thira-UTech in Korea, a prototype that writes work orders into an MES | Direct: Alert-to-Action |
| Field and crew dispatch | Mitsuiwa in Japan | None |
| Hospital workflow and patient monitoring | TransformativeMed, NeuroSync, Carebell | None |
| Readiness and worker safety | Trackable Health for the US Air Force | None |
| Defense command and control, drones at the edge | C4i; a third of Vantiq's 2026 events | None |
| Agentic back-office and documents | NTT ExC's HR agent, in production | Partial: Extraction Review Queue and the cited Q&A recipe |
| Solutions embedded under a partner's brand | Daol, Pilipinas AI, Aegis | None: the assets can't be rebranded or adapted |

Vantiq now leads with orchestration of physical AI, systems and people, edge-first, with people approving. The strongest demand we don't touch is the command center: many feeds, one picture of the situation, tasks sent to responders.

Three of our bets have no public evidence behind them:

- **Tickets in ServiceNow or Jira.** No public case names either as the customer's target system. The one industrial case writes a work order into an MES.
- **Approvals in Teams, Slack or email.** The public cases approve on mobile apps and operator screens.
- **MCP.** No public case shows a customer asking for it. We built two assets around it.

That doesn't prove the bets are wrong. It means nobody has checked, and the interviews check each one.

### How we got here

- We started from the 1.45 feature list, not from deals. The October audit took 13 of 24 planned components off the build list, most of them because Vantiq already did the job. That was the same mistake, caught late.
- We built eight building blocks before a second accelerator, although our own strategy says accelerators are what shorten a proof of concept.
- We put the heaviest process first. The standards reached v1.0.3 and 6,600 words, with security reviews, evaluation gates and badges, before the program had a single user.
- Nobody outside was involved. There was no design partner and no field review, and I'm the only owner.

### What is worth keeping

- Alert-to-Action's loop and its field kit.
- The governed way of acting: approval before any write, an audit record, and evaluation of the AI step. It matches Vantiq's own message that people stay in control.
- The know-how: 74 platform findings ready to file, nine recipes, the reference architecture and a context file for AI assistants in every asset.
- The discipline that kept us from rebuilding the platform: the native check and the re-verification runner.

## What changes

| Today | From now on |
|---|---|
| Ideas come from the platform's feature list | No new asset without a field or partner sponsor and a named opportunity |
| Done means published and through the gates | Done means someone who didn't build it used it with a customer |
| Eight building blocks, one accelerator | One accelerator made ready to demo, then a second chosen by the field. No new building block unless an accelerator needs it |
| The demo is Execute dialogs and JSON | Every accelerator ships an operator screen, an approval a person can tap, and a recorded walkthrough |
| Prompts, categories, manuals and thresholds sit in code | Packs: industry, language and model settings are data that a field engineer or partner swaps |
| Assets are closed assemblies | Building blocks stay installable. Accelerators also ship as source that a partner imports, renames and owns |
| The catalog is on the test server and the repository is a OneDrive folder | A Git repository, export bundles, and a catalog on an environment the field and partners can reach |
| Gates come before use | Gates follow use: light checks to reach design partners, the full review before general release |
| READMEs of 4,000 to 7,000 words | One page to start, with the reference below it, and a front door organized by the job in hand |
| English, OpenAI, cloud | Japanese first, then Korean. Azure OpenAI verified. One run on an edge server |

## Portfolio decisions

| Asset | Decision | Why |
|---|---|---|
| Alert-to-Action | Invest | The one thing the field would use, on a pattern Vantiq sells |
| Accelerator LLM bindings | Invest, small | Make it provider-neutral. Azure OpenAI is the first thing a customer's security team asks for |
| Reliable outbound delivery | Keep, and make in-app approval the default | Real deployments approve on operator screens and mobile. Chat and email stay as options |
| Governed ITSM ticket actions | Keep; the interviews choose the next target system | The governed write is the point. The target may be a CMMS or an MES rather than ServiceNow |
| PII Redaction and Safety Screen | Keep; patterns move into language packs | Part of the flagship, and US and UK only today |
| AI evaluators | Keep as our own quality tool | Also the week-three scorecard in a proof of concept |
| Extraction Review Queue | Freeze | No accelerator uses it. It comes back if the second accelerator handles documents |
| MCP short-name shim | Freeze | A workaround for a platform gap that product should absorb |
| MCP tool policy | Freeze | No demand evidence yet |
| Recipes and the reference architecture | Keep; no new ones without a sponsor | Cheap to keep current, and the part a partner can use today |

A frozen asset stays in the catalog and is re-verified on each build. It gets no new features and no further gate work until someone asks for it.

## The 90-day plan

### Days 1 to 14: reachable and showable

| Work | Who |
|---|---|
| Interview field engineers and partners: one hour each, ten questions, nothing to prepare | Me |
| Read Vantiq's Anonymized Use Cases (October 2026) against the demand map | Program team |
| Name a backup owner and three design partners: two field engineers and one partner | Me, with field leadership |
| Ship Alert-to-Action 0.2.0, which is in release now | Program team |
| Build the demo layer: an operator screen, in-app approval, utility and discrete-manufacturing packs, a standing demo namespace and a three-minute recording | Program team |
| Rewrite the root README as a front door: a demo in three days, a proof of concept starting, a delivery under way | Program team |
| One live pass against a ServiceNow developer instance and a test mailbox. The accounts take about an hour, and the kit is in `docs/LIVE-TESTS.md` | I create the accounts; the team runs the tests |
| Move the repository to Git and produce an export bundle | Program team; I choose the host |
| Send product the ten reports that cost us most | Me |

### Days 15 to 45: first use

| Work | Who |
|---|---|
| Each design partner runs the demo with a real prospect, with a 20-minute debrief afterwards | Design partners, me |
| Rank demand from the interviews and pick the second accelerator with a field sponsor | Me |
| Partner kit: a fork guide with a package-rename script, a guide to hosting your own catalog, a Japanese pack for Alert-to-Action, and a contribution rule a partner can meet | Program team |
| License terms for partner use, modification, rebranding and derivatives | Legal |
| Proof-of-concept kit: an MQTT and OPC UA ingestion starter, a verified Azure OpenAI variant, and a security pack a customer can read, signed by a reviewer outside the program | Program team, a named reviewer |
| Trial an assistant pack: the recipes, architecture and context files packaged for AI coding assistants that work through Vantiq's MCP server. Measure the time to re-skin Alert-to-Action for a new industry with and without it | Program team |

The leading candidate for the second accelerator is incident coordination: many feeds, one picture of the situation, tasks sent to crews. A utility restoring power after a storm is the first version, and a city's disaster response is the second. It is the strongest demand we don't cover, it is what partners such as NTT Data and NEC deliver, and it reuses most of our building blocks. The interviews confirm it or replace it.

### Days 46 to 90: second pattern, partners, GA

| Work | Who |
|---|---|
| Build the second accelerator with its sponsor, on the same approval, audit and evaluation parts, with its own operator screen | Program team, sponsor |
| Re-verify every active asset on the 1.45 GA build when it ships, and award the first badges | Program team |
| One partner installs from its own environment and adapts a pack. One run on a Docker edge server | Partner, program team |
| Day-90 review | Me, with the CGO |

### What stops now

- New building blocks, and new recipes without a sponsor.
- Gate work, documentation patches and new features on the three frozen assets.
- Additions to the standards. They stay at v1.0.3, apart from fixes that remove friction, such as the contribution rule.

## What I need from others

| Ask | From | By |
|---|---|---|
| Three design partners and time for ten interviews | Field leadership | Day 7 |
| A backup owner for the program | My manager | Day 14 |
| An environment the field and partners can reach, and notice of build changes on the test server | Product | Day 14 |
| An Azure OpenAI key for testing | IT | Day 14 |
| License terms for partners | Legal | Day 30 |
| A date for 1.45 GA | Product | When known |

## How we'll know

| Measure | Today | Day 90 |
|---|---|---|
| Customer engagements (demo, proof of concept or delivery) where an asset was used | 0 | 3 |
| People outside the program who have installed an asset | 0 | 5 |
| Time for a first-timer to reach a customer-ready demo | About five days, and only once we connect them | One day as shipped, two days re-skinned for another industry |
| Demand patterns with a runnable demo | 1 | 2, with a third started |
| Partners that have installed from their own environment | 0 | 1 |
| Active assets verified on a GA build | 0 | All, if GA has shipped |

**Checkpoint.** If by day 90 nobody outside the program has used an asset in a customer engagement, we stop building and I take the question back to the CGO.

## Risks

- **The field has no time for us.** We ask for one hour each, and the design partners get a demo they need anyway. Field leadership names them, so it isn't a favor.
- **The platform moves under us.** One connector fault on the test server cost two weeks this month. The runner now checks every asset on each build, and I'm asking product for notice of build changes.
- **GA slips.** Design-partner use doesn't wait for GA. Only the badges do.
- **Legal takes longer than 30 days.** We start with a partner already under agreement and hold general partner release until the terms exist.
- **The interviews contradict this plan.** Then the plan changes. Days 15 to 90 are left for them to decide.
- **One person owns everything.** The backup owner is the fix, and it is the second ask on the list.
