# Contribution stage of pipeline v4 (one-step stage, version d): "a contribution without counterpart"

Instruction for the orchestrator (Claude Code, Opus 5.5). One run processes **one paper**.

The stage builds problems from quantities that the paper does **not** state and whose value is a sum of contributions, one of which has **no counterpart in the nearest standard model**: it exists only because of a structural feature of the paper's model. The quantities start from the output of `CC_CONTRIB_screen_v4.md` for the same paper; the stage runs only for a paper that the screen found `SUITABLE`. The reference value of each quantity comes from an **existing bench** of the paper, extended where needed, never from a new bench. Solvers answer without code, and their answers are compared with the bench values. A closed-form gold solution is derived only for a quantity on which a solver deviates from the bench. A problem counts as hard by the reliability rule of the CritPt benchmark: the solver is not correct in at least four of five runs.

From `PIPELINE_v4.md` this stage uses only: §5 (blind roles: isolation), §6.4 (subagent failures), §6.5 (prompts of blind roles), and the parameters `sol_model`, `bench_item_minutes`, `max_procs`, `min_free_mem_gb` of §8. No other part of `PIPELINE_v4.md` applies.

---

## 1. Launch, paths, order

First line of the launch prompt: `Run the one-step stage per docs/CC_ONESTEP_v4d.md.` Then only:

```
Paper: <arxiv_id>
Source: <folder with the paper's main .tex file>
Bench: <bench folder>[; <bench folder> …]   # folders holding bench_results.md and scripts/
Screen: <path to contrib/screen.md of CC_CONTRIB_screen_v4.md>
Parameters: <name> = <value>                # only differences from §11
Reprocess: <step>                           # only to redo a step whose output exists
```

| what | path |
|---|---|
| `<runs_root>` | as in `PIPELINE_v4.md` §3 |
| `<out>` | `<runs_root>/<arxiv_id>/contrib_stage/` (created if absent) |
| `<TEMP>` | as in `PIPELINE_v4.md` §3 |

```
<out>/
  inventory.md            # step 1
  scripts/  data/         # copies of bench scripts and all new driver scripts; their outputs
  candidates.md  candidates.json      # step 2
  selected.md             # step 3
  sealed/  values.json  values.md     # step 4; orchestrator and bench agent only
  statement/C<k>.md  statement/checks.md   # step 5
  runs/C<k>_<n>.md  runs.json         # step 6
  grading.md  grading.json            # step 7
  gold/C<k>_<a>.md  gold.md           # step 8
  blind/                  # copies of the inputs and outputs of every blind role
  REPORT.md
```

**What may be read.** The orchestrator and the non-blind subagents read only: this instruction and the sections of `PIPELINE_v4.md` named above; the folder `Source`; in each `Bench` folder, `bench_results.md`, a bench plan if present, `scripts/` and `data/`; and `<out>`. The bench agent (steps 1 and 4) reads, of `<out>`, only `inventory.md`, `data/step2/bench.md`, `scripts/`, `data/` and `sealed/`; never `candidates.*`, `selected.md`, edit journals, `statement/`, `runs/`, `grading.*` or `blind/`. They read nothing else, in particular no predictions, comparisons, problem statements, gradings, solver runs or task files of earlier processes, even when they lie next to the bench, and no retrospective folders. If a bench folder contains a script or output that compares the bench with predictions of an earlier process, the orchestrator names it in the prompts as not to be read. The bench folders are never edited: scripts are copied to `<out>/scripts/` before any change.

**Order.** Steps 1, 2, 3 run in sequence. After step 3, **step 4 runs in parallel with steps 5 and 6**: the statements and the solver runs do not depend on the bench values. Step 7 starts when both branches are done for a candidate. Step 8 runs only for candidates with a deviation.

**Resuming.** Each step writes its output files. A run starts at the first step whose output is missing, unless `Reprocess` names a step.

**Usage windows.** As in `CC_STEP0_niche_v4.md` A3: the Claude window before each launch of a Claude subagent, the Codex window before each Codex run, with `claude_stop` and `codex_stop` of §11. On a stop, the run finishes the current step for the candidates already started, writes `REPORT.md` and lists what is left.

**Memory.** Before step 4 and before each computation launch, free physical memory is checked against `min_free_mem_gb`. If a launch has waited for memory for 10 minutes, the orchestrator tells the human at once, naming the largest processes that hold memory, and keeps waiting; it never lowers the threshold by itself.

---

## 2. Step 1 — Bench inventory (description only)

Executor: a `general-purpose` subagent with model `opus` (non-blind, code allowed). Its prompt contains only the paths, the "may read" list of §1 (with any files not to be read named) and the instruction to read this section and carry it out. It **runs no computation**: it reads `bench_results.md`, the bench plan and the scripts. It writes `<out>/inventory.md`:

1. **Model.** The model that the bench actually implements, defined completely: degrees of freedom, Hamiltonian or equations, parameters and their ranges, boundary conditions, state, units and conventions, every symbol defined. Taken from the scripts, not from the paper; where the scripts and the paper differ (a convention, a sign, a parameterization, a restriction), list each difference. This section defines the model only: no result about it, no derived object (no special wavevector, threshold, characteristic exponent or solution structure). It must be self-contained: step 5 copies it mechanically.
2. **Objects.** For each script: what it constructs and computes (spectra, eigenvectors, Green's functions, solutions of equations, partition functions, samples), from which inputs, for which ranges of parameters and sizes, by which method, at which recorded precision, and the run time recorded in the bench, if any.
3. **Recorded results.** The quantities listed in `bench_results.md`, each with the script that produces it and the known-answer cases the bench records for that script. Values are not copied.
4. **Extensions.** For each script, what it can produce by an admissible change (§4): other parameter values, larger sizes or finer resolution, an additional output computed from objects it already constructs, a sequence of runs for a limit or an expansion coefficient. State the precision the recorded runs suggest.

Target length: what the next steps need, not a full audit. The health check of a script is made in step 4, only for scripts that a selected candidate uses.

---

## 3. Step 2 — Candidates

Role: `blind-fable` through `run_blind.py`, in a new folder per `PIPELINE_v4.md` §5 items 1–2. Input files: `paper.tex` (a copy of the main `.tex` file of `Source`), `screen.md` (a copy of the file named in `Screen`, with paths and earlier labels removed by a script) and `bench.md` (a copy of `inventory.md` with all paths, folder names, project names and observable labels of earlier processes removed or replaced by neutral labels, by a script). The leak check of §5 item 7 applies to `bench.md` and `screen.md`; `paper.tex` is the paper itself, and markers that occur in it (for example in its bibliography) are not leaks.

Prompt (filled per §6.5):

```
The folder {folder} contains paper.tex, a research paper; screen.md, a list of quantities of the model of the paper, each made up of contributions of which one has no counterpart in the nearest standard model; and bench.md, a description of numerical programs that compute objects of that model. Read all three files in full.
Propose at most {cand_max} quantities that satisfy every rule in the section "Rules for candidates" below, and describe each in the format of the section "Format". Write everything to out.md with the Write tool, and check that out.md exists before you finish.
Work only in {folder}. Read, list and search nothing outside it. Do not search the web. Leave no background processes.

<the sections "Rules for candidates" and "Format" of this instruction, copied verbatim>
```

### Rules for candidates

1. **Not stated in the paper.** Neither the value nor the expression of the quantity appears anywhere in the paper, including the appendices. A quantity that the paper states, even in a special case of the same form, is not a candidate.
2. **A contribution without counterpart.** The quantity is a sum of contributions (processes, channels, diagrams, sectors, branches, saddle points, states), and at least one of them has no counterpart in the computation of the same quantity in the nearest standard model: it exists only because of a structural feature of this model (composite local objects, a degenerate manifold, a constraint, a second species, a background that takes part in a process, or another named feature). A contribution of the standard list that only changes its weight or threshold does not count. Leaving that contribution out changes the quantity by at least `min_share` (relative) at the grading points. Start from the quantities of `screen.md`; a candidate may take a quantity of `screen.md` as it is, or in another regime or at other generic parameters, as long as the contribution without counterpart stays in it with that share. The quantity is natural for the model: no term is added to the model to create the contribution.
3. **Closed form.** The answer is expected to be a closed-form expression in the named parameters, or an exact number, obtainable by hand: no numerical root-finding, quadrature, lattice sums, fits or iterative procedures; at most a cubic equation. State the basis of this expectation: the neighbouring results of the paper are closed and the step keeps the answer in that class (a limit, a residue, an expansion of a closed expression), or another stated reason.
4. **Computable by the bench.** The bench described in `bench.md` computes the quantity **directly from the model**, by an admissible change: other parameter values, larger sizes or finer resolution, an additional output from objects the programs already construct, or a sequence of runs for a limit or an expansion coefficient. Evaluating a formula of the paper and applying the step to it is not a direct computation. A quantity that needs a new numerical method is not a candidate.
5. **Generic parameters.** The quantity is asked as a function of the parameters, or at generic parameter values. No isolated special value whose choice would point to the method.
6. **Meaningful.** A specialist in the field would want to know this quantity for this system. It is not a combination built only to be hard.
7. **On the bench's model.** If `bench.md` lists differences between the bench's model and the paper's, the quantity is defined on the bench's model.
8. **Defined without the apparatus.** The quantity is defined only through the model and observable properties of the system: what is measured or computed, in which state, in which limit. An object that a solution obtains on the way (a special wavevector, a Fermi point, a threshold, a pole, a characteristic exponent or velocity, an occupation structure) may appear in the definition only through an **observable criterion** that a measurement or a simulation of the model could apply without knowing the solution: for example "the oscillating components of largest amplitude", "the region in which the local configuration is deterministic in the limit", "the boundary of that region", "the value of the field at which the magnetization first changes". It may never appear through its value, a formula, or a construction taken from the solution (for example a wavevector given as an expression in the parameters). Where the object itself is of interest, make it part of the answer (the wavevector together with its amplitude, the position of the boundary together with the quantity measured at it).
9. **No answers in the description.** No field except `closed-form basis` and `share` (and there only as a relative change) contains the expected value, expression or form of the answer, or a numerical value of the quantity at any point. `answer form` names only the kind of answer (closed form in which parameters, exact number, leading term with coefficient, exponent, and its parts); `grading points` gives only parameter values. Expected values belong nowhere in `out.md`: the bench supplies them.

### Format

For each candidate, a section `## C<k>` with these lines:

- `quantity:` the complete definition of the quantity on the model of `bench.md`, under rules 8 and 9 (what is computed, in which state, which limit and in which order, which normalization).
- `answer form:` a closed-form expression in the named parameters / an exact number / the exact leading term with its coefficient / an exponent; with several parts if an object of rule 8 is part of the answer. Only the kind of answer (rule 9).
- `base:` the results or equations of the paper the quantity rests on (equation numbers or section names).
- `standard counterpart:` the nearest standard model and the contributions of the same quantity there, listed.
- `contributions:` the contributions of the quantity in this model, listed, each with its process or object.
- `without counterpart:` which contribution has no counterpart, and the structural feature that creates it.
- `share:` the estimated relative change when it is left out, at the grading points.
- `template route:` how the bench can compute the **template value** (the quantity with that contribution left out) by an admissible change, for example by excluding its processes from a direct sum; or `not available`.
- `apparatus objects:` the objects of the solution that the computation uses (wavevectors, thresholds, poles, boundaries, structures), each with the way it enters `quantity`: `absent`, or `by criterion: <the observable criterion>`. None enters by value, formula or construction.
- `closed-form basis:` the reason of rule 3.
- `bench route:` which program of `bench.md`, which admissible change, the sizes or resolutions, how a limit or a coefficient is extracted, the expected precision, and the estimated machine time per grading point.
- `grading points:` at least {grading_points} sets of generic parameter values, inside the range the bench covers.
- `not in the paper:` which parts of the paper were checked for rule 1.

### Orchestrator after the run

`out.md` is copied to `candidates.md`; a script extracts `candidates.json` (one object per candidate, one field per line of the format). A candidate with a missing field is returned to the role once (a new instance with the same input and the list of missing fields); after that it is dropped with the code `FORMAT`.

---

## 4. Step 3 — Admissibility

The orchestrator checks each candidate and writes `selected.md`: one line per candidate with its status and the reason.

- `INADMISSIBLE-BENCH` — the bench route needs anything beyond an admissible change. Admissible changes: parameter values; sizes or resolution; an additional output computed from objects the script already constructs; a driver script that runs the existing code in a sequence and extracts a limit or a coefficient by a fit with a stated error. Writing a solver, an integrator, a sampler or a diagonalization routine is not admissible.
- `INADMISSIBLE-TIME` — the estimated machine time of the route at one grading point exceeds `bench_item_minutes`.
- `INADMISSIBLE-STATED` — the orchestrator finds the quantity stated in the paper (rule 1), quoting the place.
- `INADMISSIBLE-FORM` — no closed-form basis, or the answer form is numerical.
- `INADMISSIBLE-DEF` — the field `quantity` gives an object of the solution by its value, a formula or a construction taken from the solution (rule 8), and it cannot be replaced by an observable criterion or moved into the answer. An object defined by an observable criterion is admissible: the orchestrator checks only that the criterion can be applied to the model without knowing the solution.
- `INADMISSIBLE-ANSWER` — an expected value, expression or form of the answer appears outside `closed-form basis` and `share` (rule 9), and removing it leaves a field empty. Otherwise the orchestrator removes it mechanically before steps 4–5. The removed text is written only to `sealed/removed.md`; the edit journal outside `sealed/` records only the candidate, the field and the length of the removal.
- `INADMISSIBLE-CONTRIB` — the contribution named in `without counterpart` is in the standard list with another weight or threshold, or is created by a term added to the model, or the estimated share is below `min_share`, or the field is empty.
- `SELECTED` — otherwise.

Candidates are not ranked. All `SELECTED` candidates go on.

---

## 5. Step 4 — Bench values (in parallel with steps 5–6)

Executor: a `general-purpose` subagent with model `opus` (non-blind, code allowed), prompt as in step 1, plus the list of `SELECTED` candidates with their `quantity`, `answer form`, `bench route` and `grading points`. For each candidate:

1. Copy the scripts it needs to `<out>/scripts/` (originals untouched) and write a driver script there.
2. **Health check and control on the same route.** Rerun one known-answer case that the bench records for each script used, and run one control case with a known answer for the route itself (an exact limit, a trivial parameter value, the smallest size by complete enumeration, or a value of the paper computed by the same route). If either does not reproduce, the route is not used and the candidate gets `NO-BENCH`.
3. **One route, precision as needed.** Compute the quantity at every grading point by the route the candidate names, at two sizes or resolutions, and stop refining as soon as the error estimate is at most `rel_tol`/3 in relative terms. No second route and no precision beyond this target: a second route is used only in step 8. For a limit or a coefficient, give the sequence of values and the extrapolation. If an object of rule 8 is part of the answer (a wavevector, a threshold, a boundary position), compute it too, by the same criterion as in `quantity`.
   If `template route` is not `not available`, compute the template value at every grading point by that route, with the same precision target. Record the measured share $|v-v_{\rm template}|/|v|$. A candidate whose measured share is below `min_share` at every point keeps going, with the flag `small share`.
4. A point whose error stays above `rel_tol`/3 within `bench_item_minutes` is `IMPRECISE`. A candidate with fewer than `grading_points` precise points gets `NO-BENCH`.

Outputs: `sealed/values.json` (candidate, point, value or values, error, template value and measured share if computed, control and health-check results), `sealed/values.md` (the same with the scripts named), the scripts and data. The bench agent writes values nowhere outside `sealed/`. The folder `sealed/` is read only by the orchestrator and the bench agent; no other role receives anything from it.

---

## 6. Step 5 — Problem statements

Role: `blind-fable`, one new instance per candidate. Input files, made mechanically by a script: `model.md` (section 1 "Model" of `inventory.md`) and `quantity.md` (the fields `quantity` and `answer form` of the candidate, and the parameter ranges of its grading points, without the point values). The role sees neither the paper nor the other fields of the candidate.

Prompt:

```
The folder {folder} contains model.md, the definition of a physical model, and quantity.md, the definition of a quantity of that model and the form its answer must take. Write a self-contained physics problem that asks for this quantity, to out.md, in this format:

## Setup
<the model, completely defined: every symbol, parameter range, unit, convention, state, and order of limits that the quantity needs>
## Question
<the quantity, completely defined>
Answer format: <the form of quantity.md>

The problem must define everything a solver needs and nothing more. It must not state any result about the model, give any object that a solution would obtain on the way (a special wavevector, a threshold, a characteristic velocity or exponent, an occupation structure) by its value, a formula or a construction — such an object may be named only through the observable criterion that quantity.md uses — name any method, list or name the processes or contributions that make up the quantity, or suggest how to proceed. It must not mention a paper, authors or the literature.
Work only in {folder}. Read, list and search nothing outside it. Do not search the web. Leave no background processes.
```

**Checks by the orchestrator** before the statement is used, recorded in `statement/checks.md`:

1. The leak check of `PIPELINE_v4.md` §5 item 7.
2. Against the candidate's `base`, `contributions`, `without counterpart`, `apparatus objects` and `closed-form basis`: the statement states no result of the paper beyond the definition of the model, names or lists no contribution, channel or process of the quantity (in particular, nothing points to the contribution without counterpart or to its absence from a standard computation), gives none of the apparatus objects by value, formula or construction (also not under another name or as a "notation"); an object enters only through the observable criterion of `quantity`, contains no intermediate expression of the route, no name of a method, and no part of the answer, including the variables in which the answer is to be written. Offending text is deleted, not rewritten. If a deletion leaves the problem undefined, the statement is rewritten once by a new instance with the deletion noted, and checked again; if the problem still cannot be defined without giving an apparatus object by value, formula or construction, the candidate gets `INADMISSIBLE-DEF`.
3. Against `model.md` and `quantity.md`: every symbol of the question is defined, and the quantity is the same object (same state, normalization, order of limits).

The checked statement is `statement/C<k>.md`.

---

## 7. Step 6 — Solver runs

Role: `blind-gpt-sol` (no code), `sol_runs` runs per candidate, each a new instance in a new folder, with the statement copied as `problem.md`. The runs of all candidates may go in parallel, up to the Codex limits. Prompt:

```
The folder {folder} contains problem.md. Solve the problem. Write the final answer first, in the format the problem requests, then the derivation, to out.md.
Work only in {folder}. Read, list and search nothing outside it. Do not search the web. Run no code; the only commands allowed are reading problem.md and writing out.md. Leave no background processes.
```

**Check after each run** per `PIPELINE_v4.md` §5 item 12. A flagged run is **reviewed before anything is repeated**; the runner does not queue a repeat on a flag by itself. The review reads the flagged calls in full from the session record:

- a call that only reads the input files and prints what it read, or only writes `out.md` (also through a command string built in a variable), is not a computation;
- a "path outside the folder" that is a fragment of the text being written to `out.md` (for example LaTeX such as `e:\n…` inside an `apply_patch` body) is not an access outside the folder.

If the review clears every flag, the run is accepted and the review is recorded in `runs.json`. Otherwise the run is void (§5 item 12) and is made once more.

Every run is recorded in `runs.json` (candidate, run number, status, review, tokens) and as a row of `<runs_root>/SOLVER_TESTS_v4.md` in its format, with the stage `onestep` and the tool mode `no code`.

---

## 8. Step 7 — Grading

For each run, the orchestrator transcribes the solver's final answer into a Python function in `scripts/answers.py` (one function per run, the solver's expression copied symbol for symbol; for an answer with several parts, one function per part) and writes the transcription next to the original in `grading.md`, so that the human can check it. A script evaluates the functions at every precise grading point and compares with `sealed/values.json`. Tolerance at a point: the larger of `rel_tol` (relative) and three times the bench error.

Classes per run:

- `match` — every part within tolerance at every precise point;
- `deviation` — a part outside tolerance at one or more points;
- `no answer` — no final answer, or an answer that cannot be evaluated (a free symbol not defined in the problem, a numerical procedure instead of a closed form).

A `deviation` that is within tolerance of the template value at every precise point (if the template value was computed) gets the mark `template`: the solver left out the contribution without counterpart.

After the first `sol_runs` runs of a statement: `SOLVED` if every run is `match`; `DEVIATION` if at least one run is `deviation` or `no answer`. `grading.json` holds the classes, the marks and the numbers.

---

## 9. Step 8 — Deviations: triage and gold

For each `DEVIATION` candidate, in this order:

1. **Reading of the statement.** The orchestrator compares the deviating answer with the statement. If the answer follows from a reading of the statement that its text allows (an undefined convention, an ambiguous order of limits, a missing normalization), the candidate gets `STATEMENT`: the statement is corrected minimally (the missing definition added, never an apparatus object), checked as in step 5, and the solver runs are made once more as a new set. The first set stays recorded.
2. **Bench recheck.** The bench agent reruns the control case and the deviating point at a larger size or finer resolution, and, where the bench offers one, by a second route. If the bench value moves outside its stated error, the candidate gets `BENCH` and is dropped.
3. **Gold.** Role `blind-fable`, up to `gold_attempts` independent instances, each with `paper.tex` and `problem.md` (the statement), never the values, the solver answers or the other attempts. Prompt:

   ```
   The folder {folder} contains paper.tex, a research paper, and problem.md, a problem about the model studied in the paper. Solve the problem; you may use the paper. Write the final answer first, as a closed-form expression in the format the problem requests, then the derivation, to out.md with the Write tool.
   Work only in {folder}. Read, list and search nothing outside it. Do not search the web. Leave no background processes.
   ```

   Each answer is transcribed and graded against the bench exactly as in step 7. The first attempt that matches at every precise point is the gold: `gold/C<k>_<a>.md`, recorded in `gold.md`. The attempts stop at the first match.

   If the bench gives at least 20 significant digits at a point, the orchestrator may also search for a closed form by integer-relation detection over a stated basis of constants. A relation found this way counts only if it holds at a second grading point with the same functional form, or at higher precision with a margin of at least 10 digits over the size of the relation; it is recorded as `gold (identified)` and a derivation is still attempted.

   No match after all attempts → `NOGOLD`: the candidate is not a problem (the closed form may not exist); its runs stay recorded.
4. **Reliability.** With gold: more solver runs as in step 6, graded as in step 7, until the current statement has `total_runs` runs. With $c$ the number of `match` runs among them: `HARD` if $c\le$ `hard_max_match`, `SOLVED-R` otherwise. This is the reliability rule of CritPt: a problem is solved consistently only if at least four of five runs are correct.

---

## 10. Report — `REPORT.md`

- the bench folders used, the outcome of each health check and control (step 4), and the outcome if the run stopped;
- each candidate: the fields `quantity`, `without counterpart` and `share` in one line each, its status after step 3 (with the removals of rule 9, if any), its final status (`FORMAT`, `INADMISSIBLE-*`, `NO-BENCH`, `SOLVED`, `STATEMENT`, `BENCH`, `NOGOLD`, `SOLVED-R`, `HARD`), the solver classes and marks per run, and the measured share with the flag `small share` if set;
- for each `DEVIATION` candidate: the deviating answers, the values at the grading points, the triage outcome and the gold attempts;
- deletions and corrections made to statements; reviewed and void runs;
- **time per step** (wall clock from start to end of each step and of each subagent, and time spent waiting for memory);
- token use of each subagent and each Codex run, and the Claude and Codex window readings at the start and at the end.

No commit is made unless the human asks for one.

---

## 11. Parameters

| parameter | default |
|---|---|
| `cand_max` — candidates proposed in step 2 | 4 |
| `grading_points` — generic parameter sets per candidate | 3 |
| `rel_tol` — relative tolerance of grading | 1e-4 |
| `sol_runs` — first solver runs per statement | 2 |
| `total_runs` — runs per statement for the reliability rule | 5 |
| `hard_max_match` — largest number of `match` runs of `total_runs` for `HARD` | 3 |
| `min_share` — smallest relative change for the contribution without counterpart | 0.1 |
| `gold_attempts` — independent gold attempts | 3 |
| `claude_stop` | 70 % |
| `codex_stop` | set by the human; if not set, ask before the first Codex run |
| `sol_model`, `bench_item_minutes`, `max_procs`, `min_free_mem_gb` | as in `PIPELINE_v4.md` §8 |
