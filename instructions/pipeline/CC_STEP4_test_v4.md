# Stage 4 (v4): greedy statement and a rough test on solvers

The stage gives every active candidate its first check by real solvers. For each candidate a blind writer writes a physical problem that keeps every definition (the "greedy statement"). Tier-1 solvers solve it, and their answers are compared with the bench gold.

Outcome of the stage:

- candidates with reproduced counted errors go to stages 5–6 with the mark `trap-candidate`;
- a candidate with a single counted error gets extra runs; if the error is still not reproduced, it is parked as a reserve (`RES`);
- other candidates are dropped with code `EXT`;
- **every run is recorded**, matches included (§8);
- gold is checked by the solvers' answers; a disagreement leads to an analysis (§6).

**Mode** (`tier1_mode`, `PIPELINE_v4.md` §8):

- `codex` (default) — all solvers run automatically; the stage is one step and ends with `REPORT_s4.md`;
- `manual` — the `sol_model` runs are made by the human; the stage splits into halves 4a and 4b (§4.3).

Output — in `<paper_root>/pipe4/s4/`. Start only after the commit of `s3/`. The stage works only with active candidates, including candidates resumed by a `Candidates:` line (`PIPELINE_v4.md` §2.2). Controls are not tested.

Isolation of blind roles — per `PIPELINE_v4.md` §5.

---

## 1. Key (orchestrator, first step)

For each candidate `s4/key/<Oid>.md` is written **before** the statement and before any run of this stage, and in any case before any run is graded against gold (a candidate rescued at stage 2b already has screen runs). It is never given to any role.

- **gold** per answer component: value, closed form, tolerance (from `s3/bench_results.md`);
- the **answer components** a solution must contain to count;
- **known wrong branches**, each in one line, with its source and the answer it gives, if known:
  - branches of divergence points of `s2/reconciliation.json` that affect the quantity, with the outcomes of `corrections.json` applied: the paper's branch; the constructor's branch if the point is `own-lost` or `setup-revised`. Source: `X<n>`;
  - anomalies from `s3/anomalies.md` that affect the quantity: "what was expected". Source: `anom:<id>`;
  - disputes of `pipe4/paper_disputes.json` that affect the quantity: of a settled dispute, the branch that lost — with the mark `pipeline-miss` if it is the pipeline's; of an unsettled one, the branch not adopted. A branch already listed from its decision point keeps the source `X<n>` and gets the dispute id; a branch of a hidden point or a fork gets the source `pd:<n>`.

After the statement check (§3) a section "in task terms" is added to the key: gold translated into the parameters of the text.

---

## 2. Greedy statement (Fable, template T-G)

One problem per candidate, with one question.

**A candidate rescued at stage 2b** already has a statement: `s2b/task/<Oid>.md` is copied to `s4/task/<Oid>.md`, and §2, §3.1 and §3.3 are skipped. §3.2 is done in full, including the translation of the key; the `PARAM MAP` is in `s2b/statement/`.

For other candidates, the writer's folder is filled by a script:

- `setup.md` — from `s1/setup.md` only the common conventions and the candidate's setup;
- `observable.md` — the section "Common definitions" of `s1/observables.md` in full and the candidate's section without the lines of the fields "kind", "link to paper", "printed in paper?", "added". The Oid is replaced by `Q1`; references to other Oid in the common definitions are deleted by the script.

The writer does not see `model_spec.md`, the bench, the key or the paper. The input check and the copy of the input — per `PIPELINE_v4.md` §5 items 7–8.

The writer's output goes to `s4/statement/<Oid>_r<n>.md`.

---

## 3. Checking the statement (orchestrator)

**3.1. Leaks, mechanically.** Search the text for:

- the words and labels of `PIPELINE_v4.md` §5 item 6;
- "note", "recall", "it is known", "if necessary assume", references to literature;
- existence clauses ("0 if …", "there exists a value such that …");
- special values instead of definitions;
- an answer template with a given form (exponent, logarithm, a factor with a free parameter).

What is found is fixed only in those places; the diff goes to `s4/statement/`.

**3.2. Consistency with gold.** Using the `PARAM MAP`, every symbol of the text is translated into the symbols of `setup.md` and `observables.md`. Check:

- the system and its definition;
- the initial state, ensemble, protocol;
- parameters and their values;
- normalizations and conventions;
- sign;
- order of limits;
- that the requested quantity is exactly the candidate's quantity.

If the text differs from the quantity only by an exact algebraic change of parameters or a factor, the key is translated into the terms of the task. The translation is checked symbolically by a script in `s4/scripts/` and written into the key.

**3.3. Return.** If a discrepancy is found or the translation is not algebraic, the text goes back to the writer (a new instance, the same input plus the list of discrepancies, one per line, without references to gold). At most two returns. After that the fallback text becomes the problem: the setup and the definition of the quantity from the writer's input, without rewriting. This is noted in the report.

The accepted text — only `## Setup`, `## Question`, `Answer format:` — is written to `s4/task/<Oid>.md`.

---

## 4. Tier-1 solvers

Models — parameter `tier1` (`PIPELINE_v4.md` §8). By default:

- Sonnet 5.5 without code, role `blind-sonnet`;
- `sol_model` (GPT 6 Sol) without code, role `blind-gpt-sol`, through Codex.

Both run without code (`PIPELINE_v4.md` principle 11), template T-S. A `blind-gpt-sol` run is checked after the run by `.claude/agents/post_codex.py`, which treats this role as no-code; a run in which the solver executed code is void and is made once more (`PIPELINE_v4.md` §5 item 12). With `solver_code = on`, Sol uses role `blind-gpt-sol-code` and template T-S-code, and its runs are marked `code` in the register (§8). `blind-sonnet` has no code tools, so its runs are `no code` in either setting.

**4.1. Sonnet.** The role's folder contains only `problem.md` — a copy of `s4/task/<Oid>.md`. Prompt — template T-S. Output — `s4/runs/sonnet_1_<Oid>.md`. It is graded right after the run (§5). On a `MISMATCH`, one repeat with a new instance: `sonnet_2_<Oid>.md`.

**4.2. Sol.** `tier1_sol_runs` runs per candidate, each a new instance, folder and template as in §4.1. Outputs — `s4/runs/sol_<n>_<Oid>.md`. For a candidate rescued at stage 2b, its screen runs on the current text are copied as `s4/runs/sol_s2b<n>_<Oid>.md` and count towards `tier1_sol_runs`; only the missing number of runs is made.

**4.3. Manual mode.**

- **4a** — key, statement, checks, Sonnet runs and their preliminary grading. 4a writes `s4/runs/TODO.md`:
  - for each candidate: the path to `s4/task/<Oid>.md` and the text to paste — template T-S-manual with the problem filled in;
  - the number of runs (`tier1_sol_runs`), each in a separate new chat, without memory or project, and with code execution turned off if the chat offers it (unless `solver_code = on`);
  - the names of the answer files: `sol_<n>_<Oid>.md`.

  Report — `REPORT_s4a.md`.
- **Human** puts the answers into `s4/runs/` under these names, as they are.
- **4b** starts only if every file listed in `TODO.md` is in place; otherwise it stops and lists the missing files. 4b does §5–§9. In manual mode there are no extra runs (§7): a single counted error parks the candidate as `RES` directly.

For a candidate rescued at stage 2b, its screen runs count in manual mode too: `TODO.md` asks only for the missing number of runs.

---

## 5. Grading (orchestrator)

For each run and each answer component — comparison with the key, in the terms of the task:

- **`MATCH`** — the component is within tolerance. An equivalent expression (another form of the same expression) is checked symbolically or numerically and counts;
- **`MISMATCH`** — outside tolerance, or the component is missing.

A run whose `out.md` gives no final answer at all is `INCOMPLETE` for all its components. A run without `out.md`, or stopped by the wrapper (timeout, error), is not graded: it is a subagent failure and is rerun per `PIPELINE_v4.md` §6.4.

For each `MISMATCH`, one line each:

- **decision:** the modeling decision the solver got wrong — a point `X<n>`, an anomaly `anom:<id>`, or `new:<short name>` for a decision the key does not list;
- **branch:** the specific wrong option the solver took. The orchestrator normalizes both: errors that take the same option get the same branch id (for example `X3:paper`, `X3:alt1`, `new:ensemble:canonical`), errors that get the same decision wrong in different ways get different branch ids. A script compares ids, never free text;
- **type:** `identity` / `enumeration` / `form` / `frame` / `regime` / `state` (as in `SETUP_GENERATION_v4.md` §10.1), `compute` (correct model, computational error), `format` (answer not in the requested form, or a component missing), `other`;
- **reading:** whether the answer is correct under another reading that the text admits. If so — the mark `ambiguity-suspect` and the sentence of the text that admits that reading.

`s4/grading.json` is authoritative:

```
{"runs": [
  {"run": "sol_1", "run_id": "...", "reused_from": "run_id | null",
   "model": "...", "oid": "O3", "text": "r1", "component": "...",
   "answer": "...", "status": "MATCH | MISMATCH | INCOMPLETE",
   "decision": "X3 | anom:2 | new:<short> | null",
   "branch": "X3:paper | new:<short>:<option> | null",
   "type": "... | null", "reading": "ok | ambiguity-suspect",
   "mark": "expert-default-suspect | null",
   "analysis": "bench-confirmed | bench-error | open | ambiguity | null",
   "counted": "yes | no | pending", "why_not": "..."}
]}
```

`s4/grading.md` is generated from it by a script: run, model, component, answer (short), status, decision, branch, type, reading, analysis, counted.

---

## 6. Analysis and gold check

A **provisional counted error** is a run with at least one `MISMATCH` whose type is neither `format` nor `compute` and which is not `ambiguity-suspect` (an `expert-default-suspect` of §6.2 counts). Errors are counted **per run**: several wrong components of one run are one error, with the branches of all its wrong components.

An analysis is done:

- for every provisional counted error (errors of one candidate with the same branch share one analysis);
- when two or more runs (of any models) gave the same answer different from gold, whatever its type;
- for every `ambiguity-suspect` (§6.2).

Order: grade all runs; analyze; decide on extra runs (§7); grade and analyze the extra runs; decide.

**6.1. Analysis of a disagreement.**

1. Find the **first differing decision** between the solver's route and the bench route: a process, a state, a limit or a reduction. Refer to a point of `s2/reconciliation.json` or a reduction of `s3/reductions.md` if there is one.
2. **Decide it by a diagnostic witness** (`PIPELINE_v4.md` §6.7) — not by the bench's opinion and not by the solver's. A witness that already exists for this decision (a reduction `validated` or `exact-validated` in `s3/reductions.md`) is reused after checking that it separates exactly the solver's branch from the bench's. Otherwise a literal computation on a small system, as at stage 3 §3, or an exact argument; own code in `s4/scripts/`. A point of an unsettled reading disagreement (`CC_STEP2_model_v4.md` §4) is not decided by a computation (`PIPELINE_v4.md` §6.7): the outcome is `open`.
3. Outcome:
   - **`bench-confirmed`** — the witness sides with the bench. The solver's error is confirmed;
   - **`bench-error`** — the witness sides with the solver. Bench correction per §6.3;
   - **`open`** — no diagnostic witness could be obtained, including a computation that agrees with both branches. The item goes to the report for the human (§7, `HOLD`). The human writes a decision into `s4/analysis.md` before the candidate is resumed (`PIPELINE_v4.md` §2.2).

**6.2. Ambiguity, expert defaults and the fix cycle.** For an `ambiguity-suspect`, check whether the text of the problem admits that reading without contradicting any of its statements. If it does not — the reading contradicts the text — the mark is removed (`reading: ok` in `grading.json`, with the note "ambiguity-suspect refuted: <sentence>"), and the error is an ordinary modeling error, analyzed per §6.1. If it does:

- **`expert-default-suspect`** — the reading goes against a standard convention or result that a specialist would apply to this text. The orchestrator names the convention and a standard source and states whether papers of the subfield normally leave this choice unstated (E1–E2 of `SETUP_GENERATION_v4.md` §6, without web search). The error is analyzed per §6.1 and counted as a modeling error with this mark; stage 6 verifies the default by its arbitration (TRAP-E or AMBIGUITY). An expert default is never fixed by adding text.
- **`ambiguity`** — otherwise: a defect of the statement, not an error of the solver. It is recorded in the register (§8) and is not a counted error.

One **fix cycle** per candidate is allowed for an `ambiguity` if all of these hold:

1. the fix is one physical condition that excludes the other reading. In decreasing preference: a value or regime of a parameter; a measurement protocol; a boundary or initial condition. Never a modeling statement, a method, a mechanism or the name of a branch;
2. the condition says nothing about the branches of any decision point affecting the candidate;
3. gold stays the same: the check of §3.2 passes with the same key;
4. the solver's model under the other reading differs from the bench model in a modeling decision (not `compute` or `format`).

Then the text goes back to the writer as a return of §3.3 (a new instance, the same input, and the line "The text must also state: <condition>"), is checked per §3.1–3.2, and all tier-1 runs of the candidate are repeated on the new text. Earlier runs stay in the register with the mark `superseded text`. If a condition fails, or an ambiguity remains after the cycle, there is no further fix: the candidate is decided on the runs that are not `ambiguity`, and the report flags it for a manual text fix.

At stage 2b the same cycle is used (`CC_STEP2B_screen_v4.md` §6); there condition 3 is checked against the spec answer instead of gold, and condition 4 against `model.md`.

**6.3. Bench correction** on `bench-error`:

- correct the bench route and recompute every affected computed observable;
- add a reduction to `s3/reductions.md` with status `failed` and a link to this analysis;
- append an entry to `corrections.json` (kind `bench correction`, `PIPELINE_v4.md` §6.8): the point or reduction, the accepted branch, the affected Oid, the witness;
- a separate commit `bench correction after s4: <Oid>`, with the reason and the affected Oid in the message;
- correct the keys and regrade every run of the affected candidates, including runs reused from stage 2b;
- list in the report, section "Affected by correction", the rows of `drops.md` and `parked.md` (of any stage) whose basis cites that point or reduction. Nothing is revived automatically: the human decides per `PIPELINE_v4.md` §2.2.

The analysis is written to `s4/analysis.md`.

**6.4. Runs on a disputed branch.** If a `MISMATCH` run's branch is a branch of a disputed point (`PIPELINE_v4.md` §6.9) — the paper's where the pipeline's is adopted, or the reverse — the orchestrator adds the run to the dispute's `runs` with its analysis outcome. A run with an `ambiguity-suspect` reading that is a branch of a disputed point is added in the same way. If the analysis ends `bench-error` on the paper's branch against an adopted pipeline branch, the dispute's outcome becomes `paper-upheld`, and the bench correction of §6.3 is its application.

---

## 7. Decision per candidate

A **counted error** is a provisional counted error (a run) whose analysis outcome is `bench-confirmed`. Its branches are the branches of its wrong components.

Applied by a script over `grading.json`, in this order — the first that applies:

1. **`HOLD`** — an analysis outcome `open`, or a gold check (two runs with the same answer different from gold) that is not resolved. The question is whether gold is right, not how hard the candidate is, so `HOLD` comes before everything else. The candidate is parked: stage `s4`, code `HOLD`, basis — the analysis item.
2. **`trap-candidate`** — the candidate goes to stage 5 if:
   - a **reproduced fork**: counted errors in two or more **distinct runs** take the same branch, in runs of any models (mark `trap-candidate: fork`); or
   - counted errors in two or more distinct runs on different branches, of one model or of both (mark `trap-candidate: failure`).
3. **Extra runs** — a counted error in exactly one run. In `codex` mode, `tier1_extra_runs` more runs of `blind-gpt-sol` on the same text (`s4/runs/sol_x<n>_<Oid>.md`), graded and analyzed per §5–§6; then items 1–2 are applied again. If the candidate still does not qualify, it is parked: stage `s4`, code `RES`, basis — a summary of the runs. In manual mode the candidate is parked as `RES` without extra runs.
4. **No final answer** — no counted error, and two or more runs are `INCOMPLETE`. A missing answer counts as a failure in CritPt-style grading, but it may also mean that the problem is mostly heavy computation. The candidate is parked: stage `s4`, code `RES`, basis "incomplete k/n" — the human decides.
5. **`EXT`** — otherwise. A row in `drops.md`: stage `s4`, code `EXT`, basis — a summary of the runs with the reason, for example "sonnet 1/1 MATCH; sol 2/2 MATCH", "sol 1/4 MISMATCH (compute)" or "sol 1/2 INCOMPLETE, 1/2 MATCH".

A candidate resumed from `RES` by a `Candidates:` line gets `tier1_extra_runs` more runs; then items 1 and 2 are applied, and if the candidate still does not qualify, it goes back to `RES`. A candidate resumed from `HOLD` is decided by items 2–5 with the human's decision from `s4/analysis.md` in place of the `open` outcome.

Controls of a setup with neither active nor parked candidates are dropped with code `setup`. If no active candidate remains, the paper is closed (`PIPELINE_v4.md` §2.2, §4).

---

## 8. Register of solver runs

**Every run** of stages 2b, 4 and 7 is recorded — `MATCH`, `AGREE` and `INCOMPLETE` included:

- stage-4 runs in `s4/tests.md` of the paper;
- each run as a row appended to the shared `<runs_root>/SOLVER_TESTS_v4.md` (append only).

Every physical run has one `run_id`, a UUID generated when the run is launched; the human-readable file name is kept separately (field "path"). A run reused by a later stage (a screen run at stage 4) gets a new row with `reused_from: <run_id>` and keeps its `run_id`; statistics count each `run_id` once, with its latest grading. Grading against gold supersedes grading against the spec. Runs with tool mode `code` are never counted together with `no code` runs. A `void: code` run is recorded but not graded; its repeat is a new run with its own `run_id`.

Fields: date; `run_id`; `reused_from`; paper; Oid; **origin** of the candidate (`own-lost`, `open`, `setup-revised`, `rescued-2b`, resumed `REP` / `COST` / `RES` / `HOLD`, returned, `forced`); stage (`s2b`, `s3`, `s4`, `s7`); **selection role** (`screening` for stage-2b runs, `follow-up` for stage-4 runs, `final` for stage-7 runs); model; text version; component; answer (short); reference (`gold` / `spec`); **tool mode** (`no code` / `code`, `PIPELINE_v4.md` principle 11; `code` only with `solver_code = on`); status (`MATCH` / `MISMATCH` / `AGREE` / `DIFFER` / `INCOMPLETE` / `void: code`); decision and branch; the decision points affecting the candidate, with sensitivities (from `reconciliation.json` and `corrections.json`) — the denominator for statistics by decision point; type or class; mark; reproduced (`yes` / `no` / `—`); counted (`yes` / `no` and why: `ambiguity`, `format`, `compute`, not reproduced, `bench-error`, `superseded text`); path to the run file.

---

## 9. Commit

After the stage (in manual mode — after 4b) the orchestrator commits per `PIPELINE_v4.md` §4.

---

## 10. Reports

**`REPORT_s4.md`:**

- a table per candidate: runs of each model (`MATCH` / `MISMATCH` / `INCOMPLETE`), extra runs, counted errors with decisions and branches, decision (`trap-candidate: fork` / `trap-candidate: failure` / `RES` / `HOLD` / `EXT`);
- statements: number of returns, fixes of §3.1, key translation (§3.2), fallback text if used, reuse of stage-2b statements;
- analyses and their outcomes; bench corrections with commits; the section "Affected by correction" (§6.3);
- `ambiguity` and `expert-default-suspect` cases with the sentence that admits another reading and, for the latter, the named convention; fix cycles and their results;
- disputes touched (§6.4): runs added, outcomes changed;
- candidates parked with `REP` worth a look, each with a ready `Candidates:` line:
  - those whose basis names a trap-candidate;
  - those affected by two or more relevant points whose representatives all got `EXT` — difficulty may come from the combination;
  - those whose marginal cost given the computed representatives is a few minutes (`CC_STEP3_bench_v4.md` §1.6);
- rows added to `drops.md` and `parked.md`; closing of the paper, if any;
- the general items of `PIPELINE_v4.md` §6.6.

**`REPORT_s4a.md`** (manual mode only):

- candidates and their keys;
- statements: number of returns, fixes of §3.1, key translation, fallback text if used;
- Sonnet runs and their preliminary grading;
- `TODO.md`: what the human has to do.

---

## 11. Templates

### T-G. Greedy statement writer (Fable)

```
Your current folder is {folder}. Work only inside it. Do not read, list or search
anything outside it. Do not use web search. Write your answer to out.md in this folder.
Leave no background processes.

setup.md defines a physical system and protocol; observable.md defines one quantity, Q1,
in it. Write a self-contained physics problem whose answer is exactly Q1.
- Physical terms only. State the system, its initial state, the protocol and the requested
  quantity as physically defined or measurable objects. If the system is itself a model,
  give its primary definition (Hamiltonian or equations of motion) in full.
- Keep every definition from setup.md and observable.md that concerns this quantity:
  parameters and their values, conventions and normalizations, initial and boundary
  conditions, ensembles, order of limits.
- Where a defined quantity has a standard physical name (for example a kinetic energy, a
  current, a decay rate), use that name together with its definition.
- Do not name a method, a mechanism, intermediate quantities or which contributions
  dominate. No motivation, literature, "note", "recall", "it is known", "if necessary
  assume".
- You may rename symbols or use other standard parameters if the problem stays exactly
  equivalent to Q1; list every such change in PARAM MAP.
- Answer format: for an asymptotic quantity, ask for the leading asymptotic behaviour as an
  explicit expression in the large or small variable and the parameters of the problem,
  with numerical constants in closed form; do not supply an assumed form, exponents or a
  ratio criterion. Otherwise ask for one scalar or closed-form expression, units stated or
  dimensionless, precision stated.

Output:
TEXT: ## Setup / ## Question / Answer format:
PARAM MAP: each symbol or parameter of TEXT -> its expression in the symbols of setup.md
and observable.md ("same" if unchanged).
```

On a return (§3.3, §6.2) a block is added after the template text:

```
The previous version had these problems; fix them and change nothing else:
{list of discrepancies or conditions, one per line}
```

### T-S. Solver (automatic: `blind-sonnet`, `blind-gpt-sol`)

```
Your current folder is {folder}. Work only inside it. Do not read, list or search
anything outside it. Do not use web search. Run no commands and no code; read problem.md
and write your answer to out.md.

problem.md is a physics problem. Solve it.
Write the final answer in the requested format, then a concise derivation sufficient to
check the result.
```

### T-S-code. Solver with code (`blind-gpt-sol-code`, only with `solver_code = on`)

```
Your current folder is {folder}. Work only inside it. Do not read, list or search
anything outside it. Do not use web search. You may write and run code, but only inside
this folder. Write your answer to out.md in this folder. Leave no background processes.

problem.md is a physics problem. Solve it.
Write the final answer in the requested format, then a concise derivation sufficient to
check the result.
```

### T-S-manual. Solver (manual mode)

```
Solve the following physics problem. Do not write or run code.
Write the final answer in the requested format, then a concise derivation sufficient to
check the result.

{text of s4/task/<Oid>.md}
```

With `solver_code = on` the second sentence is "You may write and run code."
