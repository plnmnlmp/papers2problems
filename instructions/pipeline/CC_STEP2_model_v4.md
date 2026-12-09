# Stage 2 (v4): own model, reconciliation with the paper model, reviewer, deferral

The orchestrator runs the stage and launches blind subagents:

- the constructor (Opus);
- two reviewers of different families: Fable and `blind-gpt-arbiter` (`arbiter_model`, `PIPELINE_v4.md` §8).

Output — in `<paper_root>/pipe4/s2/`.

**Goal.** An agreed model on which stage 3 will build the bench. The own model is built **before** any contact with the paper's treatment. Disagreements with the paper are resolved point by point, with witnesses.

Isolation of blind roles — per `PIPELINE_v4.md` §5. The constructor is the role `blind-opus`, the reviewers are `blind-fable` and `blind-gpt-arbiter`. Stage scripts (input preparation, branch order, combining the reviews, applying §5.2) — in `s2/scripts/`; witness-check scripts, their logs and the reviewers' outputs — in `s2/sealed/` (§4, "Sealed values"). At the end of the stage the orchestrator creates `<paper_root>/pipe4/corrections.json` as `{"corrections": []}` (`PIPELINE_v4.md` §6.8) and `<paper_root>/pipe4/paper_disputes.json` with the disputes of §4 (`PIPELINE_v4.md` §6.9) — `{"disputes": []}` if there are none — with `paper_disputes.md` generated from it.

For target observables (§5.1), §3 and §5 of `CC_STEP1_setup_v4.md` are needed; the other sections of stage 1 are not.

The stage works only with quantities that are not in `pipe4/drops.md`.

---

## 1. Blind constructor (Opus, template T-C)

Input in the constructor's folder:

- `setup.md` — an exact copy of `s1/setup.md`;
- `observables.md` — a copy of `s1/observables.md` from which a script has removed the lines of the fields "kind", "link to paper" and "printed in paper?" and the sections of quantities in `drops.md` (`PIPELINE_v4.md` §5 item 3). Oid are replaced by neutral `Q1…Qn`; the mapping is kept in `s2/blind/` and restored when the output is moved.

The constructor **does not see** `paper_model.md`.

Output — `own_model.md`:

- **decisions `D1`, `D2`, …**: the choice made, the competing options and a type label:
  - `def` — follows from the definition;
  - `L` — exact law or constraint;
  - `A` — approximation, with the small parameter and its value;
  - `E` — convention;

  and the list of quantities whose answers depend on the decision;
- **for each observable**: the route of calculation, i.e. which processes enter and which formula expresses the quantity. Without computing the value.

The orchestrator moves the result to `s2/own_model.md`.

---

## 2. Reconciliation (orchestrator)

Match the decisions `D*` (own model) with `P*`, `C*` (paper) at common **decision points**. A decision point is a question that both models answer in some way. For example: which state is the initial one; which degrees of freedom matter in the given regime; which boundary condition acts; what is negligible and why; in which order the limits are taken.

For each point record:

| field | content |
|---|---|
| id | `X1`, `X2`, … |
| question | one sentence |
| own model | the answer of `D*` |
| paper | the answer of `P*` or `C*` |
| status | `agree` / `diverge` / `one-sided` |
| affected observables | Oid, each with its sensitivity |

`one-sided` means that the question is decided in only one of the models. This includes effects `C*` that the own model does not consider or denies.

**Paper-silent points.** If at a `one-sided` point `paper_model.md` gives the paper no branch (the paper does not address the question), the second branch for review is the competing option the constructor listed at the corresponding `D*`; if it listed several, the one closest to a standard treatment. If it listed none, the orchestrator writes the alternative a specialist would most plausibly take, from `setup.md` alone. The source goes into `competitor`: `paper`, `constructor-alt` or `orchestrator-alt`. A decision `own` against a `constructor-alt` or `orchestrator-alt` branch confirms the constructor against an option it had already weighed, not against an independent treatment; the report counts such points separately.

**Special rule for claimed effects.** If the paper claims an effect and the own model denies it, the status is **always** `diverge`, even when the paper's mechanism looks plainly wrong. The question for the reviewers is put more broadly than the mechanism: does an effect of this order exist in any form.

**Sensitivity.** For every point and every observable it may affect, the orchestrator estimates from the two routes (own model, paper model), without computing values, how strongly the answer differs between the branches:

- `strong` — the branches give answers that differ in sign, exponent or functional form, or by much more than the precision a bench can reach and a tolerance would allow (for a quantity of order one, roughly a factor of 1.5 or more);
- `weak` — telling the branches apart would need high precision or isolating a small correction;
- `unknown` — this cannot be judged without computing;
- `none` — the choice does not change this answer. Then the observable is not listed as affected by the point, and the reason goes into the point's `independence` field (below).

Sensitivity is used by the representative rule of stage 3 (`CC_STEP3_bench_v4.md` §1.6) and recorded for the statistics of `SOLVER_TESTS_v4.md`. It does not drop anything.

**Points without affected observables.** A divergence point that affects no observable is not reviewed; it gets class `inert` (§4). Its field `independence` holds one line per observable whose route passes through the question, saying why the value is the same under both branches (for example "both branches give the same leading term", "the setup fixes this choice directly"), or one line saying why no observable of any setup bears on the question. A description of the divergence is not a reason. If no reason can be given, the sensitivity is `unknown`, not `none`, and the point is reviewed.

**Files.** `s2/reconciliation.json` is authoritative for the fields of every point:

```
{"points": [
  {"id": "X3",
   "question": "...",
   "status": "agree | diverge | one-sided",
   "decision": "own | paper | merged | to-bench | null",
   "class": "own | own-lost | setup-revised | open | setup-gap | inert | null",
   "setup_revised": false,
   "to_bench": false,
   "verification_path": "exact | small system | large simulation | none | null",
   "branch_order": "A=own, B=paper",
   "competitor": "paper | constructor-alt | orchestrator-alt | null",
   "independence": "one line per observable, or why none bears on the question | null",
   "reviews": [{"role": "blind-fable | blind-gpt-arbiter",
                "verdict": "A | B | both-partial | undetermined",
                "witness": "a | b | c | d | e | null", "accepted": true}],
   "reading_disagreement": false,
   "dispute": "PD1 | null",
   "affected": [{"oid": "O3", "sensitivity": "strong | weak | unknown",
                 "own_lost_relevant": "yes | no | unknown | n/a"}]}
]}
```

`null` stands for fields that do not apply (for example `decision` of an `agree` point). The table in `s2/reconciliation.md` is generated from the JSON by a script in `s2/scripts/`; below the table, `reconciliation.md` holds the narrative of every divergence point: the verdicts and witnesses of both reviewers, the results of the checks, how they were combined (§4), setup additions with their diffs. Results of checks are stated without values of candidates (§4, "Sealed values").

---

## 3. Reviewers (Fable and `blind-gpt-arbiter`, template T-R)

All points with status `diverge` and `one-sided` that affect at least one observable go to review, in a single call per reviewer. The two reviewers get the same input and are launched at the same time, each a new instance.

Input in each reviewer's folder:

- `setup.md`;
- `decisions.md`: for each point two branches A and B, in random order. Each branch is written as the list of assumptions it makes — what is included, which state, which approximations with which small parameter, which order of limits, which case or regime is taken — in the same form and detail for both. No arguments for either branch, no sources, no computed values, no mark of origin.

The reviewers do not know which branch comes from the paper. Both get the same order. The order of each point is drawn by a script (`s2/scripts/order.py`) from a random seed; the seed and the order are written to `s2/decisions_order.txt`, the order also to `branch_order` in `reconciliation.json`. The orchestrator does not choose the order.

Possible verdicts per point:

- `A` or `B` — that branch is correct, the other inadmissible;
- `both-partial` — each is right in part. State which part. Example: one branch's mechanism is wrong, but the effect it claims exists in another form, and the other branch wrongly denies it altogether;
- `undetermined` — neither `setup.md` nor a convention a specialist would apply decides the question: `setup.md` lacks a definition. What follows is decided by §4.

Every verdict except `undetermined` must come with a witness:

- **(a)** contradiction with a definition or the protocol in `setup.md` — a quote;
- **(b)** violation of an exact constraint — which one and where;
- **(c)** the small parameter of an approximation is not small in the given regime;
- **(d)** a dropped contribution of the same order as kept ones: which ones and their ratio;
- **(e)** expert default: the branch is what a specialist would read from `setup.md` by a convention or a standard result. The reviewer names the convention and a standard source, states whether authors in this subfield normally state this choice explicitly (if they do, it is not a default), and whether a specialist would regard the other branch as an error or a nonstandard reading (E1–E3 of `SETUP_GENERATION_v4.md` §6).

A verdict without a witness is not accepted. How the two verdicts give a decision — §4.

---

## 4. Checking witnesses (orchestrator)

| type | check |
|---|---|
| (a) | find the quote |
| (b), (c) | an explicit check, symbolic or by a short numerical computation |
| (d) | **a diagnostic witness** (`PIPELINE_v4.md` §6.7): a literal computation on a small system — direct computation of the defined object (exact diagonalization, Lehmann representation, complete enumeration) without the reductions discussed at this point, at a size where the two branches differ — or an exact identity, proof or bound. Compare with both branches |
| (e) | by web search (`PIPELINE_v4.md` §6.1): the named source exists and states the convention. A standard textbook with an explicit statement — accepted; otherwise not accepted |

**Every numerical check** (types (b)–(d)) includes at least one case with a known answer: an exactly solvable limit, a trivial parameter value, or complete enumeration at the smallest size. If that case does not reproduce, the script is wrong and its other results are not used; only the log of the corrected script is kept, and the report says that a version was discarded.

**Checks in a reduced model.** If a check computes not the system of `setup.md` but a reduced one (part of the system frozen, a sector truncated, a mapping to another model), the reduction is named and its error at the setup's parameters is bounded or estimated by a script. Without that, the check separates the branches only within the reduction: it is recorded as such and is not `separating` for a dispute (below).

If a short literal computation is not feasible here, the witness is not accepted at this stage; if the point then goes to `to-bench` (below), it becomes a mandatory check item of stage 3. The item is recorded in `reconciliation.json`, `reconciliation.md` and `model_spec.md`; the bench is not built at this stage.

**Combining the two reviews** (per point, by a script over the checked verdicts; the first matching row):

| case | result |
|---|---|
| both reviewers give the same verdict — the same branch, or `both-partial` with the same division into parts — each with an accepted witness | that verdict decides: `own`, `paper` or `merged` |
| both give `undetermined` | setup addition (below) |
| otherwise, and no witness of type (a) or (e) is given on either side | `to-bench` |
| otherwise | **reading disagreement**: if exactly one branch has an accepted witness (a), that branch is taken — an explicit statement of `setup.md` comes before a convention; otherwise the paper's branch (if `paper_model.md` gives the paper no branch at this point, `to-bench` instead). Decision `own` or `paper` accordingly, `reading_disagreement = true`, a dispute (below) |

A reading disagreement does not go to the bench: a computation decides between branches for the system as defined in `setup.md`, not how `setup.md` is to be read (`PIPELINE_v4.md` §6.7). On a question of reading the paper is the prior; the human settles it.

**Setup addition** (both reviewers `undetermined`):

1. the orchestrator adds to `s1/setup.md` a physical condition — a definition of the system or protocol — without indicating which branch is correct and without information about the paper's model;
2. the diff is recorded in `reconciliation.md` in the narrative of this point, and `setup_revised` is set to `true`;
3. both reviewers are called again for this point with the updated `setup.md`, each a new instance. The constructor is not rerun. Their verdicts are combined as above.

If both again give `undetermined`, the point gets status `to-bench` with the mark `setup-gap`, and this goes into the report.

**Verification path on the bench.** For every `to-bench` point the orchestrator records one of four values (`verification_path`):

- `exact` — an exact argument (an identity, a proof, a rigorous bound) that decides the point is visible; stage 3 writes it out and checks it (`PIPELINE_v4.md` §6.7);
- `small system` — the point is decided by a direct computation of the defined object on a finite system or a series of sizes (exact diagonalization, complete enumeration, numerical solution of the model's equations), feasible on a workstation within hours. It differs from the check of §4 only in size;
- `large simulation` — statistical simulations of large systems are needed, and reaching the required limit (size, closeness to a transition, weak disorder) is not guaranteed by itself;
- `none` — neither an exact argument nor a literal path is visible.

The value is set by the substance of the point, not by the time the bench has. If in doubt between `small system` and `large simulation`, write `large simulation` and one line on what exactly would have to be computed.

The outcome of each point is recorded: the verdicts and witnesses of both reviewers, the results of the checks, the row of the combination table applied and the decision taken (`own` / `paper` / `merged` / `to-bench`).

**Relevance of a refuted part.** For a point with decision `paper`, every affected observable has `own_lost_relevant = yes`. For a point with decision `merged`, the orchestrator records for each affected observable whether the refuted part of the constructor's branch changes its value: `yes`, `no` or `unknown`. For other decisions the field is `n/a`.

**`merged` with an unverified replacement.** If the own-model branch is refuted by a checked witness, but the replacing form (from a `both-partial` verdict or from the paper's branch) is not verified by a short computation, the point gets decision `merged` **and** a `to-bench` item to check the replacing form. The item is recorded identically in `reconciliation.json` and `model_spec.md`. For such a point stage 3 sets the outcome when it decides the item (`CC_STEP3_bench_v4.md` §3).

**Class of a point.** Every point with status `diverge` or `one-sided` gets exactly one class, by the first matching row:

| class | condition |
|---|---|
| `inert` | the point affects no observable (§2): not reviewed, no decision |
| `setup-gap` | `to-bench` with the mark `setup-gap` |
| `open` | `to-bench` without `setup-gap` |
| `setup-revised` | `setup_revised = true` and decision `paper` or `merged`: the constructor answered a different setup, so its choice is neither confirmed nor refuted |
| `own-lost` | decision `paper` or `merged`: the blind constructor took a decision that the check did not confirm (after a reading disagreement — provisionally, until its dispute is settled) |
| `own` | decision `own`: the own model is confirmed (also after a setup revision; after a reading disagreement — provisionally) |

Every `inert` point is appended to `<runs_root>/FORKS_v4.md` (`PIPELINE_v4.md` §10): arXiv id, point, question, the two branches in one line each, the `independence` reason. These points are material for building questions around divergence points later; nothing in the pipeline processes them.

The class is recorded in `reconciliation.json`. The mark `setup_revised` stays with the point: if stage 3 later decides its `to-bench` item against the constructor, the outcome is `setup-revised`, not `own-lost` (`CC_STEP3_bench_v4.md` §3).

**Disputes with the paper** (`PIPELINE_v4.md` §6.9). The orchestrator records a dispute `PD<n>`, kind `model`, stage `s2`, for:

- a point decided `own` that rejects a branch `paper_model.md` attributes to the paper (stated or implied, including a claimed effect `C*`); adopted: the constructor's branch;
- a point decided `merged` whose accepted form refutes part of the paper's branch; adopted: the merged form;
- a reading disagreement; adopted: the branch taken.

The affected observables are those of the point. The verdicts of both reviewers are the dispute's review. `pipeline_witness` is `separating` if the adopted pipeline branch rests on a check of type (d) that separated the two branches in the system of `setup.md` (or in a reduction with a bounded error, above), or on an exact argument checked by a script; otherwise `none`. `witness_model` is `setup`, or `reduced: <reduction>, bound <estimate>`. The point records the dispute id in `reconciliation.json`.

**Paper's regime.** For every dispute the orchestrator checks in `src/` whether the paper applies its branch at the setup's parameters, and records `paper_regime`:

- `excludes: <quote, line>` — the paper's text restricts its branch to a regime that does not contain the setup's point (for example "valid for a ≫ Λ" when the setup has a = 2Λ). The paper makes no claim at the setup's point: outcome `out-of-regime`, settled without the human (`PIPELINE_v4.md` §6.9). The quote is checked to occur verbatim in the main `.tex` file;
- `includes: <quote, line>` — the paper applies its branch at the setup's point or in a range that contains it: outcome `human`;
- `unstated` — the paper states no regime: outcome `human`.

A dispute changes nothing in §5: the decision is used as taken.

**Sealed values** (`PIPELINE_v4.md` §6.10). Values that this stage obtains for candidates are kept from the bench agent, so that the bench computes them independently and the two can be compared afterwards:

- the reviewers' outputs go to `s2/sealed/blind/` (their input copies stay in `s2/blind/`);
- witness-check scripts go to `s2/sealed/scripts/`, their logs to `s2/sealed/check_witnesses.log`;
- `s2/sealed/values.md` lists every numerical value or closed form of a candidate obtained at this stage, beyond what its route in `model_spec.md` states: Oid, branch, value, source (script-checked / reviewer claim), the script and the log line;
- `own_model.md`, `reconciliation.json`, `reconciliation.md`, `decisions.md`, `model_spec.md` and `paper_disputes.json` contain no such value and no quantity from which one follows directly. A check result there is stated as: which branch it supports, the separation relative to the numerical error, and a pointer to `s2/sealed/`.

Before the report, the orchestrator greps these files for the entries of `values.md` (numbers to their printed precision, closed forms) and removes matches. The human may settle a dispute at any time; the decision is applied at the start of the next stage run (`PIPELINE_v4.md` §6.9).

---

## 5. Target observables and deferral (orchestrator)

Done after §4, before `model_spec.md` is written: first §5.1, then §5.2.

### 5.1. Target observables

If a point of class `own-lost`, `open` or `setup-revised` affects no candidate or too few, and the answers of its branches differ strongly, add to `s1/observables.md` 1–2 observables sensitive to this point. They are appended at the end of `s1/observables.md` in the format of stage 1 §5, with the field `- **added:** s2, X<n>` after the field "answer", and they must meet the requirements of stage 1 §3 and §5. If no literal computation is visible that could check the value of a quantity, it is not added. The rest of `s1/observables.md` does not change.

For every added observable:

- its Oid with its sensitivity is added to the `affected` list of the point `X<n>` and of every other point whose question bears on it;
- its route is written into `model_spec.md` (§6) by the orchestrator, marked `route: orchestrator` — the constructor never saw it.

For points of classes `own` and `setup-gap` no target observables are added.

### 5.2. Deferral and drops

The rules are applied mechanically, by a script over `reconciliation.json`. The orchestrator adds no judgements of substance here. A candidate is **affected** by a point if its Oid is in the point's `affected` list. Points with status `agree` are not considered.

- **X1 — the setup does not define the quantity.** A candidate affected by a point of class `setup-gap` is dropped.
- **Deferral (`OWN-D`).** A candidate not dropped by X1 is deferred if it is affected by none of:
  - a point of class `open` or `setup-revised`;
  - a point of class `own-lost` with `own_lost_relevant` = `yes` or `unknown` for this candidate.

  This covers candidates affected by no divergence point at all and candidates whose affecting points are all of class `own` (or `own-lost` with relevance `no`). A deferred candidate is written to `parked.md`: stage `s2`, code `OWN-D`, basis — the affecting points and their classes (for example "X5 own, X10 own") or "no divergence points". It is screened at stage 2b.
- **Controls.** A control is dropped with code `setup` if its setup has neither active nor deferred candidates. Other controls are not dropped.

Drops are written to `drops.md`, stage `s2`:

- for X1 — the point `X*`;
- for `setup` — the setup.

**Closing the paper.** If neither active nor deferred candidates remain, the paper is closed (`PIPELINE_v4.md` §2.2, §4): the orchestrator writes `CLOSED.md`, `model_spec.md` (§6) and the stage report. If only deferred candidates remain, the paper stays open: stage 2b decides.

---

## 6. `model_spec.md` — the agreed model for the bench

An internal document; it is not shown to solvers. It contains:

- the definition of the system and protocol (from `setup.md`);
- all decisions in their accepted form, with their source (`D*`, `P*`, `merged`) and status (`verified` / `to-bench`); a decision under a dispute carries its id;
- for every observable not dropped before stage 2 — the route of calculation in the agreed model. Deferred candidates are included: stage 2b and the bench use these routes; so are candidates dropped here, so that a paper can be returned to stage 3 (`PIPELINE_v4.md` §2.2);
- the **list of divergence points** with their outcome and class (§4); for `to-bench` points — the verification path on the bench. Stage 5 needs it for priorities;
- active and deferred candidates and the points of classes `own-lost`, `open` and `setup-revised` that affect them;
- candidates dropped at this stage, with codes.

---

## 7. Report

- the number of decision points: `agree`, `diverge`, `one-sided`;
- the verdicts of both reviewers, the results of witness checks, and how they combined: agreements, `to-bench` from disagreements, reading disagreements;
- disputes with the paper (§4), each with `paper_regime`, `witness_model` and outcome (`human` or `out-of-regime`); disputes with outcome `human` may be settled by the human before stage 6 (`PIPELINE_v4.md` §6.9);
- `to-bench` items with the verification path of each;
- setup additions (§3) and the points they concern;
- added observables;
- the number of `diverge` and `one-sided` points by class: `own` / `own-lost` / `setup-revised` / `open` / `setup-gap` / `inert` (all but `setup-gap` go into the `SCREEN_v4.md` row); `own` split by `competitor` (`paper` / `constructor-alt` / `orchestrator-alt`);
- `inert` points with their `independence` reasons;
- the number of entries in `s2/sealed/values.md` and the result of the grep for them;
- discarded versions of witness-check scripts (known-answer case failed), if any;
- the points of classes `own-lost`, `open`, `setup-revised` and the candidates they affect, with sensitivities;
- deferred candidates (`OWN-D`) with their basis; `s2` rows in `drops.md` by code; remaining active candidates; closing of the paper, if any;
- **paper type after the stage** — one value, by the first matching rule:
  - `closed` — no active or deferred candidates remain;
  - `deferred only` — only deferred candidates remain;
  - `own-lost` — at least one active candidate is affected by a point of class `own-lost`;
  - `open: small system` — active candidates rest only on points of classes `open` and `setup-revised`, and at least one `open` point has the path `exact` or `small system`;
  - `open: large simulation` — active candidates rest only on points of classes `open` and `setup-revised`, and all `open` points have the path `large simulation` or `none`.

---

## 8. Templates

### T-C. Blind constructor (Opus)

```
Your current folder is {folder}. Work only inside it. Do not read, list or search
anything outside it. Do not use web search. Write your answer to out.md in this folder.
Leave no background processes.

setup.md defines a physical system and protocol; observables.md lists quantities to be
computed in it. Write the model specification needed to compute every listed quantity.
Do NOT compute values.

Output:
1. Modeling decisions D1, D2, ...: every decision the model requires (states, ensembles,
   which processes or channels contribute, what is neglected, approximations with their
   small parameter and its value, order of limits, how each quantity is defined
   operationally). For each: the choice; the competing options; a type label - def
   (fixed by the definitions), L (exact law or constraint), A (approximation; give the
   small parameter), E (convention; name it); the listed quantities whose values depend
   on it.
2. For each quantity: the route of calculation - the contributions that enter and the
   formula that expresses it in this model.
Everything the model neglects "in the thermodynamic limit" or "at leading order" is
listed as a decision.
```

### T-R. Reviewer (Fable and `blind-gpt-arbiter`)

```
Your current folder is {folder}. Work only inside it. Do not read, list or search
anything outside it. Do not use web search. Write your answer to out.md in this folder.
Leave no background processes.

setup.md defines a physical system. decisions.md lists decision points, each with two
branches A and B, each given as the assumptions it makes. Neither is privileged; the
order is random.

For each decision point give one verdict:
- A: A is correct and B is inadmissible;
- B: B is correct and A is inadmissible;
- both-partial: each is right in part - state which part of each holds (e.g. a mechanism
  is wrong but the effect it claims exists in another form);
- undetermined: neither setup.md nor a convention a specialist would apply decides the
  question - name the missing physical information.

Every verdict except undetermined needs a witness of one of these types:
(a) contradiction with an explicit statement of setup.md - quote it;
(b) violation of an exact constraint (conservation law, symmetry, sum rule, exact
    identity) - state it and show where it is violated;
(c) an approximation whose small parameter is not small in the stated regime - give the
    parameter and its value or order;
(d) a dropped contribution of the same order as kept ones - identify both, estimate
    their ratio, and name a direct small-system computation that would distinguish them;
(e) expert default - the branch is what a specialist would read from setup.md by a
    convention or standard result. Name the convention and a standard source; state
    whether authors in this subfield normally state this choice explicitly (if they do,
    it is not a default); state whether a specialist would regard the other branch as an
    error or a nonstandard reading.
A verdict without a witness does not count.
```
