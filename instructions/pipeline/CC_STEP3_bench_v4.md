# Stage 3 (v4): bench

The executor (the bench agent) computes gold for the active candidates and the needed controls in the agreed model `s2/model_spec.md`. Output — in `<paper_root>/pipe4/s3/`. Make no predictions and write no problems.

**Main requirement: every analytic reduction is checked by a literal computation, or proven exactly.** Bench errors that coincide with solver errors usually live in reductions. A reduction that is true for one part of an object may be false for another.

---

## 1. Inputs

- `s1/setup.md`, `s1/observables.md` (including observables added at stage 2): only active candidates (in neither `drops.md` nor `parked.md`) and the controls of setups that have active candidates (`PIPELINE_v4.md` §10);
- `s2/model_spec.md` and `s2/reconciliation.json` (`to-bench` items; classes and sensitivities are needed for §1.3 and §1.6), with the entries of `corrections.json` applied (`PIPELINE_v4.md` §6.8);
- the paper: it may be read for route P, route P-redone (§2) and for checking controls;
- `pipe4/paper_disputes.json` (`PIPELINE_v4.md` §6.9): gold that rests on the adopted branch of an unsettled dispute is marked with its id in `bench_results.md`.

The executor is the non-blind bench agent (`PIPELINE_v4.md` §2.1). Scripts — in `s3/scripts/`.

**`bench_plan.md`** is written before computing:

- routes for each observable;
- the list of reductions to be checked, including `to-bench` items and the choice of state (§3);
- the **verification path** of each observable (§1.1);
- **cost estimates**: of each `to-bench` item, each reduction check, each observable's own computation, and the marginal cost of each candidate (§1.4);
- **representatives** (§1.6);
- the **order of computing** (§1.2);
- **time estimates** of long computations (§1.4).

### 1.1. Verification path and drops by the plan

For each observable `bench_plan.md` gives one of the paths:

- **`L-direct`** — which object route L computes, and on which finite system or at which finite parameters it reaches the requested value;
- **`via reductions`** — the requested quantity is a limit out of reach for L. List the reductions gold will rest on, and for each, by which literal computation in a reachable regime it will be checked, or that it will be proven exactly (§3);
- **`none`** — neither. The reason is mandatory and concrete: which reduction or which limit admits neither a literal check nor an exact proof, and why. "Long", "expensive", "large system" are not reasons: they are a matter of size, not of principle.

**When in doubt, the path is not `none`.** If it is unclear whether the check will succeed, the observable is computed.

An observable with path `none` is not computed by the bench agent. After the agent finishes, the orchestrator moves such observables from `bench_plan.md` to `drops.md` by a script: stage `s3-plan`, code `X2`, reason from the plan. Its reductions on which no other observable rests are not entered into the register. Controls are not dropped by the plan.

If no active candidate remains after the plan, the bench agent stops before computing, and controls are not computed. The orchestrator closes the paper: writes `CLOSED.md` and the stage report and commits per `PIPELINE_v4.md` §4.

### 1.2. Order of computing

1. The `to-bench` items of stage 2 (§3) on which at least one active candidate, or a control of a setup with active candidates, depends. They are decided first, and only they. An item on which nothing active depends is not decided now; it is decided when a candidate depending on it is resumed (§1.5).
2. Deferral after the `to-bench` items (§1.3).
3. Selection of representatives (§1.6).
4. Computation, in this order:
   1. representatives affected by points of class `own-lost` (of stage 2 and of §3 of this stage);
   2. other representatives and candidates rescued at stage 2b;
   3. controls of setups with active candidates.
5. Classification of disagreements with the paper, with recomputations by the paper's method (§5.2).

Within step 4 the order does not cancel computing: every observable of step 4 whose verification path is not `none` and that is not parked for cost (§1.4) is computed. The order only makes sure that, if the work is cut off or the limit runs out, the most valuable ones are ready first.

### 1.3. Deferral after the `to-bench` items

Done by the bench agent mechanically, right after the `to-bench` items of step 1 of §1.2 are decided (§3), before anything else is computed. The classes of stage-2 points come from `s2/reconciliation.json` and `corrections.json`; the outcome of each `to-bench` item comes from §3:

- `own` — the check confirmed the blind constructor's branch;
- `own-lost` — the check confirmed the other branch, or both in part;
- `setup-revised` — as `own-lost`, for a point whose setup was revised at stage 2;
- `unresolved` — the check gave no diagnostic answer.

A candidate is **deferred** if, after this, it is affected by none of:

- a point of class `own-lost` (of stage 2 with relevance `yes` or `unknown`, or from §3);
- a point of class or outcome `setup-revised`;
- a `to-bench` item with outcome `unresolved` (an item unresolved for cost parks its candidates instead, §1.4).

Candidates rescued at stage 2b are never deferred here.

The agent records deferred candidates in `bench_plan.md`, section "Deferral after to-bench": Oid, the points and their outcomes. Deferred candidates are not computed. After the agent finishes:

1. the orchestrator moves them to `parked.md` by a script: stage `s3`, code `OWN-D`, basis from that section;
2. the orchestrator screens them by the procedure of `CC_STEP2B_screen_v4.md`, with the scope "stage `s3`";
3. rescued candidates are computed by a second bench run (§1.5) within this stage; dropped ones go to `drops.md` with stage `s3`, code `OWN` (`CC_STEP2B_screen_v4.md` §7).

If no active candidate remains after the deferral, the agent stops: other observables and controls are not computed; `reductions.md` with the decided `to-bench` items and `bench_plan.md` are written; `bench_results.md` contains one line about the stop. The orchestrator then screens the deferred candidates. If none is rescued, it closes the paper: writes `CLOSED.md` and the stage report and commits per `PIPELINE_v4.md` §4.

### 1.4. Cost and duration of computations

- **Cost estimates.** `bench_plan.md` gives rough machine-time estimates separately for each `to-bench` item, each reduction check, each observable's own computation and the controls. The **marginal cost** of a candidate is its own computation plus the `to-bench` items and reduction checks it needs that no candidate already selected needs. Benches are expensive mostly through checks of reductions, so the marginal cost, not the candidate's own computation, is what §1.6 compares.
- **Estimate before launch.** Before a computation that may run longer than 10 minutes, time a small part of the plan (a few realizations, small sizes) and extrapolate to the whole plan. Write the estimate into `bench_plan.md`, section "Time estimates". If the estimate for one **bench item** — an observable's own computation, a `to-bench` item, a reduction check or a recomputation by the paper's method (§5.2) — exceeds `bench_item_minutes` (`PIPELINE_v4.md` §8), reduce the plan of that item before launching (fewer realizations, sizes, points) and write down what precision the reduced plan gives. This applies to `to-bench` items and reduction checks as much as to observables: they are usually the expensive part of a bench.
- **Parked for cost.** If the precision of the reduced plan is not enough for gold — at that precision the competing branches of the points affecting the candidate could not be told apart, or the agent cannot name a tolerance it would defend — the candidate is not computed. The agent records it in `bench_plan.md`, section "Parked for cost": Oid, the estimate, the reachable precision. After the agent finishes, the orchestrator moves it to `parked.md`: stage `s3`, code `COST`.
- **A check that does not fit.** If the reduced plan of a `to-bench` item cannot give a diagnostic answer (`PIPELINE_v4.md` §6.7), the item is `unresolved` with the reason "cost"; if the reduced plan of a reduction check cannot, the reduction is `not-validatable` with the reason "cost". Candidates whose gold needs that item or reduction are neither deferred (§1.3) nor computed: they are parked `COST`, with the item named in the basis. A candidate resumed from `COST` (§1.5) is computed, together with the checks it needs, by the full plans, without the reduction.
- **Controls.** A control is computed to the precision needed for comparison with the printed result: the precision with which it is printed, or to 1–2% if only a law or formula is printed. A control takes no more machine time than a candidate of the same paper.
- **Incremental writing.** A computation longer than a few minutes writes its results in parts (per realization or per batch) to a data file, so that what has been computed survives an interruption and a rerun continues from where it stopped.
- **Resources.** At most `max_procs` computation processes run at a time, and at least `min_free_mem_gb` of memory stays free after a launch (`PIPELINE_v4.md` §8). For parallel pools (`multiprocessing`, `joblib`) the number of workers is set explicitly. If a computation by estimate does not fit into memory, the plan is reduced before launching.
- **Waiting.** While background computations run, the agent waits for them with a waiting tool (a monitor, a blocking command with a time limit). The turn does not end in text while computations run: a service message of the environment about an unfinished submission is not a request to hand in the stage early.
- **Background processes.** Every process started in the background (computations, `tail -f`, monitors) is recorded in `s3/data/processes.log`: PID and command. Before the agent finishes, all of them are stopped; the last line of `processes.log` is "all stopped" or the list of those that could not be stopped.

### 1.5. Second bench run

The orchestrator launches the bench agent again, with a list of Oid, in two cases:

- candidates rescued by the screen of §1.3 — within this stage, automatically;
- candidates whose gold rests on a dispute applied at this stage (§5.3) — within this stage, automatically, with the entry of `corrections.json` applied;
- candidates named in a `Candidates:` line for stage 3 (`PIPELINE_v4.md` §2.2): parked with `REP` or `COST`, or returned after `OWN`.

The agent reads the existing `s3/` files and adds a section "Second run <date>" to `bench_plan.md`: routes, verification paths, reductions, estimates for the listed candidates. First it decides the `to-bench` items the listed candidates depend on that were not decided before (§1.2 step 1), and appends their outcomes to `reductions.md` and `corrections.json`. Then it computes only the listed candidates, and the controls of their setups that have not been computed yet, and appends the results to `bench_results.md`, `reductions.md` and `anomalies.md`. §1.1 (path `none` → `X2`), §1.4 and §5.2 apply; §1.3 and §1.6 do not apply to the listed candidates.

A second run launched by a `Candidates:` line ends with a section "Second run <date>" appended to `REPORT_s3.md` and a commit per `PIPELINE_v4.md` §4; then stage 4 runs for the same candidates.

### 1.6. Representatives

After §1.3, the bench agent selects the candidates to compute. The **relevant points** of an active candidate are the points affecting it of these kinds:

- class `own-lost` (stage 2, with relevance `yes` or `unknown`) or a `to-bench` item decided `own-lost` in §3;
- class `setup-revised`, or a `to-bench` item decided `setup-revised` in §3;
- a `to-bench` item with outcome `unresolved`.

Points are taken in order of their ids. For each relevant point, its **representative** is the active candidate affected by it with the highest sensitivity (`strong` > `unknown` > `weak`, from `reconciliation.json`), then the lowest marginal cost (§1.4) given the representatives already selected, then the lowest Oid number. A candidate already selected for an earlier point represents every later point that affects it.

- Every representative is computed.
- **Replacement.** A point counts as represented only when its representative has usable gold: computed, class not `not-L`, confidence not `low`, and not parked for cost or dropped by the plan. Otherwise the next candidate for that point, in the same order, becomes its representative and is computed; this repeats until the point is represented or no candidate is left. The bench agent does this within its run.
- Candidates rescued at stage 2b are always computed: their divergence was observed on a solver, not at a point.
- Any other active candidate — one that represents no point — is not computed: all its relevant points are represented by others. It is parked: stage `s3`, code `REP`, basis "represented by O<i> (X<n>), …".

The selection is written to `bench_plan.md`, section "Representatives": for each relevant point — its representative, the reason and any replacement; then the `REP` candidates, each with its relevant points and its marginal cost given the computed representatives. After the agent finishes, the orchestrator moves the `REP` rows to `parked.md` by a script; a point left without any represented candidate is listed in the report.

---

## 2. Routes

| route | what it is |
|---|---|
| **P** | the model or formulas of the paper, if the paper covers the quantity and the corresponding decisions passed stage 2 |
| **D** | own derivation from `model_spec.md`, to closed form where possible |
| **L** | **literal computation of the defined object**: exact diagonalization, spectral decomposition, complete enumeration, direct numerical solution or integration of the definition on a finite system or at finite parameters. **No analytic reductions** |
| **P-redone** | **recomputation by the paper's method**: the paper's own model and method — its state, approximations and limits — computed in own code, without the paper's printed intermediate results. Used only to classify a disagreement with the paper (§5.2), never as a route of gold |

**Independence rule.** For every pair of routes used for one quantity, write out their **common assumptions**. Two routes that rest on the same reduction count as one route.

**Own code.** Route L is implemented anew at this stage, in own code. Scripts from `s2/scripts/` may be used only for cross-checking. Agreement with them does not count as an independent route, because the same scripts served as the check at stage 2.

---

## 3. Register of reductions — `reductions.md`

Every analytic simplification on which D or P rests is registered as `R1`, `R2`, … Examples of kinds: "the correction is suppressed by a small parameter", "this part of the system does not affect the quantity", "the contributions are independent and add up", "the integral is determined by the neighbourhood of a point", "the term vanishes in the limit".

**The choice of state is also a reduction.** If a quantity is defined in the ground or equilibrium state, and D or P computes it in a specific state (a particular phase, polarization, absence of pairing or order), then the statement "this is the state defined in `setup.md`" is registered as a separate reduction.

For each reduction:

- the exact statement: **for which object** it is claimed — which quantity or which part of it, not "in general";
- which observables rest on it;
- **the check**: a literal computation in a reachable regime (finite size, finite frequency, finite number of modes), comparing the full defined object with the reduced one, with the scaling of the discrepancy with size; or an exact proof (below);
- **scope of validation**: what exactly the literal check covered (sizes, parameters), and whether it is **diagnostic**: at those sizes, the competing forms — the known wrong branches of the points behind the reduction (`reconciliation.json`) and the expectations of `anomalies.md` — differ from the literal values by more than the numerical error;
- status:
  - `validated` — the literal check agrees, and it is diagnostic;
  - `validated-weak` — the literal check agrees, but it is not diagnostic: the competing forms also agree at reachable sizes. Say which ones;
  - `exact-validated` — the reduction holds by an exact identity, a proof or a rigorous bound, written out in `reductions.md` and checked symbolically by a script. No literal computation is needed. Claims about a limit that rest on numerics are not `exact-validated`;
  - `failed`;
  - `not-validatable` (reason).

If a reduction fails, correct D or P and record which observables are affected.

**`to-bench` items of stage 2** are checked here, in the same way and first (§1.2), by a diagnostic witness (`PIPELINE_v4.md` §6.7). The outcome of each item is written to `reductions.md`, in the item's row, and appended to `corrections.json` (kind `to-bench outcome`):

- `own` — the branch chosen by the blind constructor (`s2/own_model.md`) is confirmed;
- `own-lost` — the other branch is confirmed, or both in part; for a point with `setup_revised = true` the outcome is `setup-revised` instead (`CC_STEP2_model_v4.md` §4);
- `unresolved` — the check gave no answer: the item is `not-validatable`, or it was checked only by a non-diagnostic computation (`validated-weak`).

The outcomes go into §1.3, §1.6, the report and stage 5, which reads them from `corrections.json`. An outcome against the paper's branch — the confirmed branch is not the one `s1/paper_model.md` attributes to the paper — gives a dispute (§5.3).

---

## 4. Class of gold

Every computed observable gets a class:

- **`L-direct`** — route L itself reaches the requested value within tolerance;
- **`L-validated`** — the requested quantity is a limit out of reach for L; every reduction gold rests on is `validated`, `exact-validated` or `validated-weak`, and the trend of literal values converges to the analytic limit. If any reduction is `validated-weak`, the confidence is at most `medium`;
- **`not-L`** — at least one reduction is `not-validatable`, or `failed` without correction.

The class is set by the weakest link. If the row of an observable in `bench_results.md` (in caveats, confidence, comment) says that some part of gold has not been checked by a literal computation or an exact proof, the class is `not-L` until that part is registered as a reduction with status `validated` or `exact-validated`. Before fixing the classes, compare each class with the caveats of its row.

---

## 5. Disagreements with the paper

### 5.1. Error of the paper

- A claim of the paper counts as an **error of the paper** only if route L or a reduction with status `validated` or `exact-validated` refutes it.
- A refutation must be **narrow**: the specific wrong step of the paper is named. If the paper claims an effect and you refute its mechanism, **check separately, by a literal computation, whether an effect of the same order exists in another form**. If it does, this is not an error of the paper but `both-partial`. Record it and check which observables it affects.
- An error of the paper is a dispute (`PIPELINE_v4.md` §6.9). It counts as confirmed only after the outcome `slip-confirmed` or a human decision.

### 5.2. Classification (bench agent)

Every disagreement between the bench and a result of the paper — a control, or a printed result or route P on an active candidate — is classified:

- **at a decision point**: the bench's model and the paper's differ at a point that affects the result (decided `own` or `merged`, or a `to-bench` item decided against the paper's branch). Name the point;
- **otherwise** the two models agree at every affecting point. Recompute by the paper's method (route P-redone) to the precision needed to separate the printed value from the bench value, and compare the three:
  - recomputed = bench ≠ printed — `slip-confirmed`: a slip of the paper. Name the step;
  - recomputed = printed ≠ bench — **hidden point**: find the first decision at which the paper's route and the bench's route differ, as in `CC_STEP4_test_v4.md` §6.1 step 1. Record it as `H<n>`: the question in one sentence; the paper's branch and the bench's branch, each as the list of assumptions it makes, in the same form; the active candidates whose routes pass through this decision, with the difference it makes to their gold (computed, or `unknown`); and whether the bench's branch rests on a diagnostic witness that separates the two (`PIPELINE_v4.md` §6.7) — gold of class `L-direct`, or a reduction `validated` or `exact-validated` whose check separates them;
  - recomputed equals neither, the paper's method cannot be reproduced from its text, or the recomputation does not fit the plan (§1.4) — `open`, with the reason.

Recomputation is done only for disagreements on active candidates and on controls of setups with active candidates. The classification goes to `bench_results.md`, section "Disagreements with the paper".

### 5.3. Disputes (orchestrator, after the agent finishes)

The orchestrator records disputes in `paper_disputes.json` (`PIPELINE_v4.md` §6.9):

- a `to-bench` item decided against the paper's branch: kind `model` at its point; adopted: the bench's branch; the review of stage 2 for the point is copied into the dispute; outcome `human`;
- `slip-confirmed`: kind `slip`, outcome `slip-confirmed`;
- `open`: kind `slip`, outcome `human`;
- a hidden point: kind `model` at `H<n>`; adopted: the bench's branch. If it is material (`PIPELINE_v4.md` §6.9), it is arbitrated by the two reviewers of `CC_STEP2_model_v4.md` §3 (template T-R; `setup.md` and `decisions.md` with all material hidden points of the paper; one call per reviewer), with witnesses checked per §4 there and the outcome per `PIPELINE_v4.md` §6.9. Otherwise the outcome is `not-material`.

A disagreement at a point that a dispute already covers adds its Oid to that dispute; for a decision point of stage 2 this is the usual case.

A dispute with the outcome `paper-upheld` is applied at once (`PIPELINE_v4.md` §6.9): an entry in `corrections.json`, and a second bench run (§1.5) for the candidates whose gold rests on it, before the commit of §8.

---

## 6. `bench_results.md`

A table for each computed observable and control:

| field | content |
|---|---|
| Oid | as in `observables.md` |
| gold | value; closed form, if any |
| tolerance | from the precision of the routes |
| routes | which were used, their values |
| common assumptions | for each pair of routes |
| reductions | ids from `reductions.md` and their statuses |
| class | `L-direct` / `L-validated` / `not-L` |
| confidence | high / medium / low; for medium and low — which part is unchecked |

Below the table:

- controls: agreement with the paper;
- errors of the paper with status and witness;
- `both-partial` cases of §5.1;
- section "Disagreements with the paper" (§5.2);
- gold that rests on the adopted branch of an unsettled dispute, with its id.

---

## 7. `anomalies.md`

Places where the bench refuted a **natural expectation**: the standard treatment of a similar system, the paper's path, a first intuition. For each:

- what was expected;
- what came out;
- which route showed it;
- which observables are affected.

---

## 8. Commit

The orchestrator checks the outputs for completeness against §6–§9 and commits per `PIPELINE_v4.md` §4. Values change after the commit only per `CC_STEP4_test_v4.md` §6.3, `SETUP_GENERATION_v4.md` §8 or the application of a dispute (`PIPELINE_v4.md` §6.9).

---

## 9. Report

- what was computed;
- what was dropped by the plan (§1.1), with reasons;
- deferred after `to-bench` (§1.3) and the section "Screen of deferred candidates" (`CC_STEP2B_screen_v4.md` §10): rescued, dropped, undecided;
- representatives, replacements and `REP` candidates with their marginal costs (§1.6); points left without a represented candidate;
- `to-bench` items not decided because nothing active depends on them (§1.2);
- candidates parked for cost (§1.4);
- the distribution of classes `L-direct`, `L-validated`, `not-L`;
- the register of reductions: how many `validated`, `validated-weak`, `exact-validated`, `failed`, `not-validatable`;
- corrections after failed reductions;
- `to-bench` items and their outcomes (`own` / `own-lost` / `unresolved`);
- closing of the paper, if any;
- time estimates of long computations and actual times; plan reductions per §1.4;
- the content of the last line of `s3/data/processes.log`;
- the three main anomalies;
- errors of the paper and `both-partial`;
- disagreements with the paper by class (§5.2), recomputations, hidden points and their arbitration, disputes recorded (§5.3), second runs after `paper-upheld`;
- second runs (§1.5), if any.
