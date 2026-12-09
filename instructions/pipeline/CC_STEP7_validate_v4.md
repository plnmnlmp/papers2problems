# Stage 7 (v4): validation of final statements

A READY status of stage 6 rests on errors made on the stage-4 greedy statement, not on the final text: rewriting can shift the solver's attention, the order in which quantities appear, or the associations with familiar models. Stage 7 tests the final text itself on the target models. The pipeline's yield is measured by validated tasks, not by READY.

The executor is the orchestrator. Blind role — `blind-gpt-sol`, without code (and the roles of other models in `final_models`, if listed; also without code). With `solver_code = on`: `blind-gpt-sol-code` and template T-S-code. Isolation — per `PIPELINE_v4.md` §5. A batch stage.

**Input:** the task files in `<tasks_root>/grouped/ready/` of the batch's papers and their meta files; with `validate_low = on`, also `grouped/low/`.
**Output:** `<tasks_root>/grouped/validation/<name>/`, a column of `INDEX.md`, a section of each meta file.

---

## 1. Runs

For each task file and each model of `final_models` (`PIPELINE_v4.md` §8): `final_runs` runs, each a new instance. The folder contains only `problem.md` — the content of the task file (`SETUP_GENERATION_v4.md` §10). Template T-S (`CC_STEP4_test_v4.md` §11). Outputs — `validation/<name>/runs/<model>_<n>.md`.

After each run of a Codex role, `.claude/agents/post_codex.py` checks the commands (no-code check); a run in which the solver executed code is void (status `void: code`) and is made once more with a new instance (`PIPELINE_v4.md` §5 item 12).

A model of `final_models` needs a role file with that model and without code tools (`PIPELINE_v4.md` §5). If there is none, the model is skipped and the report says so. If the target model (the first of `final_models`) is skipped, or none of its runs gives a final answer, the task gets `NOT-TESTED` (§4).

---

## 2. Grading

Per `CC_STEP4_test_v4.md` §5, against the gold in the task's meta file, question by question. The branch of a `MISMATCH` is a fork of the meta file (`Sk.Fn`) or `new` with a description. Outputs — `validation/<name>/grading.json` (schema of `CC_STEP4_test_v4.md` §5) and `grading.md` generated from it.

---

## 3. Analysis

An analysis is done in the same three cases as at stage 4 (`CC_STEP4_test_v4.md` §6), for runs of **every** model of `final_models`: for every provisional counted error (counted per run); when two or more runs gave the same answer different from gold, whatever its type — this is a check of gold, not of difficulty; for every `ambiguity-suspect`. Errors are analyzed per §6.1 there, by a diagnostic witness (`PIPELINE_v4.md` §6.7); runs on a disputed branch — per §6.4 there.

- **`bench-confirmed`:** the error counts.
- **`bench-error`:** the bench is corrected per `CC_STEP4_test_v4.md` §6.3 (with its entry in `corrections.json` and a separate commit), the gold in the meta file is updated, all runs of the task are regraded, and the task gets the status `REVISION`. Other tasks affected by the correction are handled per `PIPELINE_v4.md` §6.8.
- **`ambiguity`** (check of `CC_STEP4_test_v4.md` §6.2, without a fix cycle): the task gets `REVISION`; the sentence that admits the other reading goes into the meta file. A reading at a fork that stage 6 recorded as TRAP-E is not an ambiguity: it is an error against the expert default and is counted. A new `expert-default-suspect` — a reading against a default that stage 6 did not verify — is not counted: the task gets `REVISION` with the reason "unverified expert default", and the fork goes to the next arbitration of stage 6 for this setup.
- **`open`:** the task gets `REVISION`; the item goes to `HUMAN_REVIEW.md`.

---

## 4. Status

Per task file, set by the first model of `final_models` (the target model):

| status | condition |
|---|---|
| VALIDATED | counted errors (in any question) in at least `final_min_errors` of its `final_runs` runs, and no `REVISION` condition |
| VALIDATED-LOW | fewer runs with counted errors, and no `REVISION` condition |
| REVISION | an `ambiguity`, a `bench-error`, an `open` analysis outcome or an unverified expert default — in runs of any model, not only the target |
| NOT-TESTED | the target model was not run, or none of its runs gave a final answer |

For difficulty, results of other models are recorded but do not set the status; for correctness (`REVISION`) they count like the target's. Besides the status of the task, the meta file and `INDEX.md` keep the rate per question: in how many runs each question had a counted error.

The status goes into the column "validation status" of `INDEX.md`, with `k/n` per model. The meta file gets a section "Validation": runs, grading, analyses, status, and for each counted error — whether it fell on a trap recorded in the meta file (`SETUP_GENERATION_v4.md` §10.1). Task files stay in `ready/` (or `low/`).

---

## 5. Register

Every run is appended to `<runs_root>/SOLVER_TESTS_v4.md` per `CC_STEP4_test_v4.md` §8, with stage `s7`, selection role `final`, reference `gold` and tool mode (`no code`, or `code` with `solver_code = on`). Stage-7 runs are fresh runs on the final text, not selected by earlier results: they are the main measure of the pipeline's yield.

---

## 6. Commit

Files of stage 7 and `SOLVER_TESTS_v4.md` are committed at the end of the batch (`PIPELINE_v4.md` §4).

---

## 7. Report `REPORT_s7_<YYYY-MM-DD>.md`

In `<tasks_root>/`:

- a table per task file: status, `k/n` per model for the task and for each question, counted errors with their branches;
- `REVISION` items and their reasons;
- the number of VALIDATED, VALIDATED-LOW, REVISION, NOT-TESTED;
- errors by trap: how many counted errors fell on traps recorded at stage 6 (`SETUP_GENERATION_v4.md` §10.1), by trap type, and how many fell elsewhere;
- the general items of `PIPELINE_v4.md` §6.6.
