# Stage 2b (v4): screen of deferred candidates

Candidates deferred at stage 2 (`CC_STEP2_model_v4.md` §5.2: code `OWN-D` in `parked.md`) are tested on solvers before the bench. For them the blind constructor was confirmed at every affecting divergence point; but the constructor works under an instruction to list every decision, and a solver reading a plain physical statement does not. The screen answers one question: **given only the physical statement, does a solver build the same model that the constructor and the paper agreed on?**

- If at least one run shows a modeling divergence, the candidate is **rescued**: it becomes active again and goes to the bench.
- Otherwise it is dropped with code `OWN`.

There is no gold at this stage. The reference is a **spec solve**: a strong model computes the quantity within the agreed model, given to it explicitly. The screen never decides which answer is correct; it only detects that a solver's model differs. The bench decides the rest.

The executor is the orchestrator. Blind roles:

- statement writer — `blind-fable`, template T-G of `CC_STEP4_test_v4.md` §11;
- physical solver — `blind-gpt-sol`, without code, template T-S of `CC_STEP4_test_v4.md` §11 (with `solver_code = on`: `blind-gpt-sol-code`, template T-S-code);
- spec solver — `blind-gpt-spec`, with code, template T-SP (§11). It computes the reference, so code is allowed (`PIPELINE_v4.md` principle 11).

Isolation — per `PIPELINE_v4.md` §5. Output — in `<paper_root>/pipe4/s2b/`. Scripts — in `s2b/scripts/`.

**Scope.** The rows of `parked.md` with code `OWN-D` and stage `s2`, or the candidates named in a `Candidates:` line (`PIPELINE_v4.md` §2.2). When stage 3 invokes this procedure (`CC_STEP3_bench_v4.md` §1.3), the scope is the rows with stage `s3`; outputs go to the same `s2b/` folders, and the stage-3 report carries the results (§10).

If the paper has no rows to screen, the stage writes a report saying so and makes the commit of §9.

---

## 1. Inputs

- `s1/setup.md`, `s1/observables.md`;
- `s2/model_spec.md`, `s2/reconciliation.json`;
- `corrections.json` (`PIPELINE_v4.md` §6.8) — when the stage is invoked from stage 3 it holds the outcomes of the `to-bench` items;
- `parked.md`.

---

## 2. Greedy statement

For each candidate exactly as in `CC_STEP4_test_v4.md` §2–3:

- the writer's input is built by the script of `CC_STEP4_test_v4.md` §2;
- the mechanical leak check of §3.1 there;
- the consistency check of §3.2 there, without translating a key: there is no gold yet. The `PARAM MAP` is kept for the translation of §3 below;
- returns per §3.3 there.

Writer outputs go to `s2b/statement/<Oid>_r<n>.md`; the accepted text — to `s2b/task/<Oid>.md`.

---

## 3. Spec solve (`blind-gpt-spec`, template T-SP)

For each candidate the orchestrator writes `s2b/spec/<Oid>_model.md` from the agreed model **with the entries of `corrections.json` applied** (`PIPELINE_v4.md` §6.8). For a candidate deferred at stage 3 this means: every `to-bench` point that affects it is taken in the branch confirmed at stage 3, never in the form `model_spec.md` left open.

- the decisions of the agreed model that affect the candidate, in their accepted form, stated as facts of the model: what is included, which state, which approximations with which small parameter, which order of limits. Without competing options, sources (`D*`, `P*`, `merged`), statuses, labels or ids;
- the candidate's route of calculation from `model_spec.md`, in the same terms.

The role's folder contains:

- `setup.md` and `observable.md` — the same files as the writer's input (§2);
- `model.md` — a copy of `s2b/spec/<Oid>_model.md`.

The check before launch is per `PIPELINE_v4.md` §5 item 7. One run. If the output gives no answer in the requested form, or says that `model.md` does not determine the quantity, one rerun with a new instance. If the second run fails the same way, the spec solve is `failed` (§7).

The output goes to `s2b/spec/<Oid>_answer.md`. The answer is in the symbols of `setup.md` and `observable.md`. The orchestrator translates it into the terms of the task by the `PARAM MAP`, with a script in `s2b/scripts/`, as the key is translated in `CC_STEP4_test_v4.md` §3.2.

---

## 4. Physical runs (`blind-gpt-sol`, template T-S)

`screen_sol_runs` runs per candidate (`PIPELINE_v4.md` §8), each a new instance. The folder contains only `problem.md` — a copy of `s2b/task/<Oid>.md`. Outputs go to `s2b/runs/sol_<n>_<Oid>.md`. Each run gets its `run_id` (`CC_STEP4_test_v4.md` §8).

The runs are made without code. After each run, `.claude/agents/post_codex.py` checks that the commands only read the input files, list the folder and write `out.md`. A run in which the solver executed code is void: it gets status `void: code` in the register and is made once more with a new instance (`PIPELINE_v4.md` §5 item 12).

---

## 5. Comparison (orchestrator)

For each run, in the terms of the task:

- **`AGREE`** — equal to the spec answer within the precision that the answer format states, or an equivalent expression (checked symbolically or numerically);
- **`DIFFER`** — a final answer is given and differs;
- **`INCOMPLETE`** — no final answer: the solver did not finish, gave up or ran out of resources.

For each `DIFFER` the orchestrator reads the run's derivation against `model.md` and gives one class, by reading only, without computing:

- **`model`** — the solver's model differs from `model.md` in a modeling decision: another state, another set of contributions, another order of limits, another regime or approximation. Name the decision and, if it corresponds to a point of `reconciliation.json`, its id;
- **`compute`** — the same model, another evaluation;
- **`format`** — the answer is there but not in the requested form;
- **`ambiguity-suspect`** — the solver's model follows a reading that the text admits; name the sentence. If that reading goes against an expert default — a standard convention or result a specialist would apply (name it) — the class is `model` with the mark `expert-default-suspect`, not `ambiguity-suspect` (`CC_STEP4_test_v4.md` §6.2);
- **`unclear`** — the derivation does not show which model was used.

A run is **informative** if it is `AGREE`, or `DIFFER` of class `model` or `compute`.

`s2b/screen.json` is authoritative:

```
{"candidates": [
  {"oid": "O4",
   "stage": "s2 | s3",
   "spec": {"status": "ok | failed", "answer": "..."},
   "runs": [{"run": "sol_1", "run_id": "...", "text": "r1",
             "status": "AGREE | DIFFER | INCOMPLETE",
             "class": "model | compute | format | ambiguity-suspect | unclear | null",
             "mark": "expert-default-suspect | null",
             "decision": "...", "point": "X3 | null"}],
   "ambiguity_cycle": false,
   "outcome": "rescued | dropped | undecided"}
]}
```

`s2b/screen.md` holds the same table generated from the JSON, and below it, per `DIFFER`, one paragraph on the decision that differs.

---

## 6. Ambiguity

If a run is `ambiguity-suspect` and the orchestrator confirms that the text admits that reading without contradicting any of its statements, one fix cycle is made per `CC_STEP4_test_v4.md` §6.2: the missing physical condition is returned to the writer. Then all `screen_sol_runs` runs are repeated on the new text. Earlier runs stay in the register with the mark `superseded text`. If an ambiguity remains after the cycle, the outcome is `undecided`.

---

## 7. Decision per candidate

Applied by a script over `screen.json`, on runs of the current text, in this order — the first that applies:

- **`rescued`** — at least one run is `DIFFER` of class `model`. The candidate's row is removed from `parked.md`; the candidate is active again. Its `s2b/task/<Oid>.md` becomes its stage-4 task, and its runs count as `sol_model` runs at stage 4 (`CC_STEP4_test_v4.md` §2, §4.2).
- **`undecided`** — the spec solve `failed`; or an ambiguity remains after the cycle of §6; or a run is `DIFFER` of class `unclear`; or no run is informative (all are `INCOMPLETE`, `format` or `unclear`). Failing to produce any model is not evidence that the candidate is easy. The row stays in `parked.md` (`OWN-D`); its basis gets the addition "screen undecided: <reason>". The report lists it for the human.
- **`dropped`** — otherwise: at least one run is informative and none shows a modeling divergence. The row is removed from `parked.md`; a row goes to `drops.md`: stage `s2b` (or `s3` when invoked from stage 3), code `OWN`, basis — the points and classes from the parked row plus "screen: sol k/k AGREE" or "screen: DIFFER only <classes>".

Controls of a setup with neither active nor parked candidates are dropped with code `setup`. If no active candidate remains, the paper is closed (`PIPELINE_v4.md` §2.2, §4); `CLOSED.md` lists the undecided ones.

---

## 8. Register

Every physical run is appended to `<runs_root>/SOLVER_TESTS_v4.md` per `CC_STEP4_test_v4.md` §8, with stage `s2b` (or `s3`), selection role `screening`, reference `spec`, tool mode (`no code`, or `code` with `solver_code = on`), status `AGREE` / `DIFFER` / `INCOMPLETE` / `void: code`, class, decision point and text version. The paper's own record of these runs is `s2b/screen.md`. Spec solves are a reference, not a test: they are listed in `screen.md` and not in the register.

---

## 9. Commit

Per `PIPELINE_v4.md` §4, after stage 2b. When invoked from stage 3 — with the stage-3 commit.

---

## 10. Report `REPORT_s2b.md`

- per candidate: spec status, runs and their classes, outcome;
- rescued candidates with the decision that differed and its point id;
- undecided candidates, for the human;
- writer returns, fallback texts, ambiguity cycles;
- rows added to `drops.md` and `parked.md`; closing of the paper, if any;
- the general items of `PIPELINE_v4.md` §6.6.

When invoked from stage 3, the same content goes into `REPORT_s3.md`, section "Screen of deferred candidates".

---

## 11. Template T-SP (spec solver)

The physical solver uses template T-S of `CC_STEP4_test_v4.md` §11.

```
Your current folder is {folder}. Work only inside it. Do not read, list or search
anything outside it. Do not use web search. You may write and run code, but only inside
this folder. Write your answer to out.md in this folder. Leave no background processes.

setup.md defines a physical system and protocol; observable.md defines one quantity, Q1,
in it; model.md specifies the model in which Q1 is to be computed. Compute Q1 within this
model exactly as specified; do not change the model. If model.md does not determine Q1,
say what is missing and stop.
Write the final answer in the form stated in observable.md, then a concise derivation
sufficient to check the result.
```
