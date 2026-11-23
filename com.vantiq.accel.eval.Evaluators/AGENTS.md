# AI evaluators for Vantiq Tests (`com.vantiq.accel.eval.Evaluators`) 0.1.1

Context for AI assistants that build with or adapt this asset. The full guide is the README document `com/vantiq/accel/eval/Evaluators/README.md`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the 0.1.1 files on 2026-11-15.

## What it does

It adds AI scoring to Vantiq's native Testing framework, whose reports carry pass or fail only. It ships six validation procedures that score an output from 0 to 1 against a threshold and record the score per test run, golden datasets, a generator that turns a dataset into native unit tests and a suite, and scorecards with regression baselines. Generated tests are ordinary native tests. Its first evaluator set reproduces PII Redaction and Safety Screen's evaluation as native suites and supersedes `Guardrails.evaluate`. It depends on AI Foundation for the `judge` and `similarity` model calls.

It doesn't:
- replace native Tests or run tests in parallel. Native Tests runs every generated test, one at a time per namespace (E2). Schedule runs with native run policies (hourly at most).
- cap model calls. A judged suite costs one LLM call per case plus the target's own calls (F5); `scorecard` reports them under `calls`.

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `com.vantiq.accel.eval.Evaluators`. The six evaluators are validation procedures: set one as a test output's `validationProcedure`, with `validationMethod` "Validation Procedure With Expected Object", and put its settings in that output's `eventObj`. Each scores the value at `expected.field` (a dotted path, inside `output` for a `CaseResult`), passes when the score reaches `expected.threshold` (default: the setting for `judge` and `similarity`, 1.0 for the others), writes a `Score` row during a test run, and publishes `CaseRejected` on a fail. They never throw: a target or evaluator error returns false.
- `judge(event?: Object, expected?: Object): Boolean`: LLM rubric scorer, one call. Takes `rubric`, `reference` (its facts count as correct) and `question`; 1 to 5 points become (points - 1) / 4.
- `similarity(event?: Object, expected?: Object): Boolean`: cosine similarity to `reference`, one embedding call. A reference that isn't embedded yet fails the check with a note to run again (E11).
- `regex(event?: Object, expected?: Object): Boolean`: `pattern` or `patterns`, `mode` (`find` or `full`), `shouldMatch`, `caseInsensitive`.
- `schema(event?: Object, expected?: Object): Boolean`: `typeName` (a Vantiq Type) or `jsonSchema`; a JSON String is parsed first.
- `contains(event?: Object, expected?: Object): Boolean`: every `contains` phrase and no `excludes` phrase, `caseSensitive`.
- `label(event?: Object, expected?: Object): Boolean`: `labelRules` derive a label that's compared with `label`; `defaultLabel`, `positiveLabels`, `match` (`exact` or `positive`). Feeds the scorecard's precision and recall.

Datasets, generation and results:
- `score(evaluator: String, actual?: Any, expected?: Object): Object`: runs one evaluator on one value outside a test and records nothing. Throws `com.vantiq.accel.eval.evaluator.unknown` for an unknown evaluator.
- `loadDataset(dataset: String, cases: Object[], replace?: Boolean): Object`: upserts `Case` rows `{caseId, input, expected, labels, description}` and queues each `expected.reference` for embedding. `replace` true deletes the dataset's other cases. A String `input` becomes `{text}`. Throws `com.vantiq.accel.eval.dataset.name`, `com.vantiq.accel.eval.case.id` or `com.vantiq.accel.eval.case.duplicate`.
- `listDatasets(): Object[]` returns each dataset with its case count, labels and generated suites. `listCases(dataset: String): Object[]` returns its cases. `deleteDataset(dataset: String): Object` deletes the cases only; tests, reports, scores, baselines and references stay.
- `generateTests(suite: String, dataset: String, target: String, evaluator: String, options?: Object): Object`: one native unit test of `runCase` per case, and one suite. `options`: `fixedArgs`, `targetByLabel`, `evaluatorConfig`, `field`, `threshold`, `timeout`, `labels`. Deletes the suite's tests whose case left the dataset, with their reports (E16). Throws `com.vantiq.accel.eval.evaluator.unknown` or `com.vantiq.accel.eval.dataset.empty`.
- `runSuite(suite: String): Object`: starts a suite run in the background and returns `{suite, suiteRunId, tests, firstReport, status}`. Throws `com.vantiq.accel.eval.suite.missing`, `com.vantiq.accel.eval.suite.empty` or `com.vantiq.accel.eval.suite.busy` (E2).
- `scorecard(suite: String, suiteRunId?: String): Object`: joins the native reports with the `Score` rows: `complete`, `passRate`, `meanScore`, `minScore`, `classification`, `byTag`, `calls`, `disagreements`, `unscored`, `cases`. Defaults to the latest run. Throws `com.vantiq.accel.eval.scorecard.norun`.
- `setBaseline(baseline: String, suite: String, suiteRunId?: String, note?: String): Object`: saves a run's scorecard as a `Baseline`. Throws `com.vantiq.accel.eval.baseline.incomplete` while tests are pending.
- `compareToBaseline(baseline: String, suite?: String, suiteRunId?: String, tolerance?: Real): Object`: returns `regressed`, `regressions`, `newFailures`, `fixed`, `missingTests`, matching cases by `caseId`. Throws `com.vantiq.accel.eval.baseline.missing`.
- `deleteTests(suite: String): Object`: deletes a generated suite and the tests this asset generated for it, and with them their reports (E16). Other tests are left alone.
- `loadGuardrailsDatasets(): Object` loads `guardrails.builtin` and `guardrails.heldout`. `generateGuardrailsSuites(engines?: String[]): Object` also generates `guardrails_builtin_<engine>` and `guardrails_heldout_<engine>`; it throws `com.vantiq.accel.eval.guardrails.missing` without PII Redaction and Safety Screen, and `com.vantiq.accel.eval.guardrails.engine` for an engine other than `categorize` or `patterns`.
- `runCase(testName?: String, dataset?: String, caseId?: String, target: String, args?: Object): Object`: the procedure every generated test calls. It runs `target` with `args` by name, catches its error into `error`, and publishes `CaseResult`. Don't call it yourself (F1).
- `healthCheck(): Object`: returns `{healthy, version, settings, selfTest, nativeTests, aiFoundation, embedding, datasets, guardrailsInstalled, issues, warnings}`, at the cost of one five-token prompt and one embedding. Run it after install and after any configuration change.

Generated at run time: suites `com.vantiq.accel.eval.tests.<suite>` and tests `com.vantiq.accel.eval.tests.<suite>__<caseId>`, with any character other than a letter, a digit or `_` replaced by `_`. Both are tagged `ars_properties.generatedBy`. A suite run id is `<suite>_<n>`, the reports' `ars_properties.testSuiteId`.

Events (outbound on the service). Neither is reliable: they're plain service events that feed the generated tests. Read results from `Score` and `scorecard`.
- `CaseResult`: published by `runCase` for each case. Payload `{kind, testName, runId, suiteRunId, dataset, caseId, target, input, output, error, latencyMs}`.
- `CaseRejected`: published by an evaluator when a check fails during a test run. Payload `{testName, caseId, evaluator, score, threshold, reason}`.

Types: `com.vantiq.accel.eval.Case`: one dataset case, kept until `deleteDataset`. `com.vantiq.accel.eval.Score`: one row per evaluated test run, keyed by `runId` (the report id), with the score, verdict, reason and a 300-character output preview in `detail`; never expires. `com.vantiq.accel.eval.Baseline`: one saved scorecard per `name`. All three are read-only for `user`-profile callers, so run evaluations as a developer.

Other visible resources: the README document.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `judgeThreshold` | Real | 0.75 | Default pass threshold of `judge`; 0.75 asks for 4 of 5 |
| `similarityThreshold` | Real | 0.75 | Default pass threshold of `similarity` (cosine, 0 to 1) |
| `testTimeout` | String | "30 seconds" | Timeout of generated tests. A failing case waits for all of it (E4), so keep it just above the slowest target call |

A test's `expected.threshold` overrides the thresholds. Values above 1 are read as percentages; invalid values fall back to the default and show in `healthCheck` `warnings`.

Secrets the person creates before installing: None. Model calls use AI Foundation's key Secret.
Dependencies: `com.vantiq.accel.ai.Foundation` (declared): `com.vantiq.accel.ai.Generative` for `judge`, `com.vantiq.accel.ai.Embedding` for `similarity`. Called by name only: `com.vantiq.accel.guardrails.Guardrails`, for the Guardrails suites.

## Evaluation workflow

`com.vantiq.accel` assets run their AI-evaluation suites this way (standards §15). Follow it for a new asset.
1. Keep each split as JSON in the asset folder's `eval/` directory, `eval/<dataset>.json`, shaped `{dataset, split, description, suite: {name, target, evaluator, options}, cases}`. Synthetic text only (F2). Don't ship these files or the suite in the assembly, and don't write an evaluate procedure of your own.
2. Call `loadDataset(dataset, cases, true)` per file, then `generateTests(suite.name, dataset, suite.target, suite.evaluator, suite.options)`. Generated tests copy the cases, so regenerate after editing a dataset.
3. Call `runSuite`, then call `scorecard` until it returns `complete` true. Start the next suite only after that (E2).
4. Call `setBaseline` only on a run whose `disagreements` is empty, apart from `expected-error` cases (below). After any change to a model, prompt, flow or threshold, rerun and call `compareToBaseline`.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- In your own native test, use an evaluator by its full name, for example `com.vantiq.accel.eval.Evaluators.judge`. To see a failed case's score and reason in the report, add a second output on `com.vantiq.accel.eval.Evaluators/CaseRejected` with `missing: true`, `validationMethod` "Event Object" and an `eventObj` holding your test's `testName`. `scorecard` then works on your suite.
- Any public procedure can be a target. A case's `input` holds its parameters by name; a GenAI procedure takes `{input, config}`. A target that returns `llmCalls` in its output has them counted in the scorecard's `calls`.
- For a classifier, use `label` with `positiveLabels` to get precision, recall and false positives, and `targetByLabel` to route some cases to another procedure.

## Known pitfalls

- One native test runs at a time per namespace. `runSuite` throws `com.vantiq.accel.eval.suite.busy`, and a direct insert into `system.testreports` fails with `io.vantiq.concurrent.test.runs` (E2).
- A validation procedure's `false` doesn't fail a native test: the event is ignored and the test fails only at its timeout, "Expected output was not received". Each failing case costs the full timeout (E4).
- Deleting a native test deletes its reports. `deleteTests`, and `generateTests` dropping a case, empty those runs' scorecards; `Score` rows and baselines stay, so set a baseline first (E16).
- A reinstall keeps generated tests, suites, reports and the `Case`, `Score` and `Baseline` rows (E17). It isn't a reset; clean up with `deleteTests` and `deleteDataset`.
- A report fails on any error raised anywhere in the namespace during the test, even by unrelated work (E18). The scorecard lists such a test under `disagreements`, and `compareToBaseline` shows it as a new failure. Rerun in a quiet namespace before trusting it.
- A safe denial throws, and the report records the error as a failure even when the target catches it (C24, TA1). If the target itself throws, every evaluator fails the case. For a refusal case, target a test-only procedure that catches the error and returns a scored trace, and give the case the label `expected-error` in its dataset. A run can still be baselined when every `disagreements` entry has that label, its score passed, and its only native failures are `Error` records for the denied call.
- Similarity isn't correctness. An answer reusing the reference's words with a wrong number scored 0.90, above a correct paraphrase at 0.79 (E10). Use `similarity` for drift and off-topic answers, and `judge` with a `reference`, or `contains`, for facts.
- Vantiq files generated tests under its own suites `com.vantiq.accel.eval.Evaluators.runCase_UnitTestSuite` and `com.vantiq.accel.eval.Evaluators_UnitTestSuite` too; running either runs every generated test (E15). Run the generated suites.
- In your own tests, an output on a slash topic published by a packaged procedure never arrived. Use a service event (E5).
- A passing case's report keeps the whole `CaseResult`, input and output in clear, until the test is deleted, and `Score` keeps a 300-character preview (F2). Reference texts stay in the asset's index after `deleteDataset` (F3).
- `judge` runs on the GenAI flow `judgeFlow`, still the October compile. From 2 to 13 November 2026, test.vantiq.com couldn't run a GenAI flow compiled in that window: the compiler added an import of `vantiq.template_helpers` that the GenAI Flow Service there couldn't load (B24, fixed on build `3aff8d0`). The flow hasn't been recompiled since the fix. If a server's connector falls behind its flow compiler again, every `judge` check fails, so run one judged case after any reinstall.

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead.
- Don't expose `com.vantiq.accel.eval.Evaluators` through the MCP Server Kit or to end users. `runCase` runs whatever procedure `target` names, with the caller's rights (F1).
- Don't put real personal data in a dataset (F2). If you must, delete the generated tests, the `Score` rows and the references afterwards.
- Don't build a `rubric` from the target's output or from end-user text. The rubric isn't fenced or length-capped (F4).
- Don't lower `judgeThreshold`, `similarityThreshold` or a case's `threshold` to make a suite pass, and don't baseline a run with unexplained `disagreements` or `unscored` entries.

## See also

- README document `com/vantiq/accel/eval/Evaluators/README.md`, and `NOTES.md` (build log and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: `vantiq://via/projects/context/assembly-interface.md`, `vantiq://via/services/context/event-types.txt`, `vantiq://via/genaiflows/manifest.txt`, `vantiq://via/catalogs/instructions/subscribe.txt`.
