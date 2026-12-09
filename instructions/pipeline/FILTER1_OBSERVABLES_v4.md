# Stage 5 (v4): observable filter and fork table

The executor is the orchestrator (Opus 5.5), without subagents. Input — `<paper_root>/pipe4/s1/` … `s4/`, `pipe4/drops.md`, `pipe4/parked.md`, `pipe4/corrections.json` and `pipe4/paper_disputes.json`. Only candidates marked `trap-candidate` at stage 4 reach this stage — tier-1 solvers erred on them reproducibly — plus observables named in a `force:` line. Output — `<tasks_root>/filter1/<arxiv_id>.md` and `SUMMARY.md`. Stage 6 (`SETUP_GENERATION_v4.md`) works only from these files and the files of `pipe4/`.

**What the stage does not do:**

- it does not drop a quantity because it can be computed literally (see §3);
- it does not carry over decisions from filters of other pipeline versions;
- it does not revise early screening: rows of `drops.md` and `parked.md` are carried into the output file as they are (§3.1);
- it does not process closed papers (`PIPELINE_v4.md` §2.2), except for a row in `SUMMARY.md` (§5).

---

## 0. Batch mode

- The list of papers is given in the launch prompt.
- An existing paper file is not overwritten, except when the paper is named in the prompt for reprocessing. If trap-candidates or forced observables have appeared since it was written (resumed candidates, `PIPELINE_v4.md` §2.2), they are processed now: the row of such a candidate (left as `PARKED` or as an early-screening `DROP`) is **replaced** by a row with its current verdict; a fork that already exists and also affects it gets the Oid added to "affected observables" — no duplicate fork is created; new forks get the next free ids. All other rows and forks stay unchanged.
- A `force:` line in the prompt acts per `PIPELINE_v4.md` §7. A candidate returned after `EXT` (`PIPELINE_v4.md` §2.2) enters this stage only through `force:`; a candidate parked as `RES` enters it either as a trap-candidate after more runs or through `force:`.

---

## 1. Setups

Setups are taken from `s1/setup.md` with the same ids. The output file needs, for each setup, a description in one or two sentences in physical terms and the list of its observables.

---

## 2. Fork table for each setup

Forks are built from the decisions of `s2/model_spec.md` with the entries of `corrections.json` applied (`PIPELINE_v4.md` §6.8): these are the decisions the solver has to take on its own when reading the physical statement. Ids: `S1.F1`, `S1.F2`, …

| field | content |
|---|---|
| id | `Sk.Fn` |
| reference choice | the decision accepted in `model_spec.md` |
| alternative | what a solver may choose: the paper's branch, the own-model branch, a stage-4 solver's branch, or the standard treatment of a similar system |
| in text? | `yes` — the choice will be fixed in the statement by a physical condition; `no` — it will not |
| level | only if "in text? = yes": `setup` (system, initial state, protocol, ensemble) or `question` (parameters, regime, order of limits, definition of the quantity) |
| justification of reference | only if "in text? = no": L / A (small parameter) / E (convention) |
| source | where it is known that the alternative is real: `X<n>` (divergence point of stage 2), `R<n>` (failed or narrow reduction of stage 3), `anom:<id>`, `s4:<Oid>` (a stage-4 solver's branch in `s4/grading.json`), `p1` (standard treatment of a similar system), `p4` (an unstressed detail), `pd:<n>` (the branch that lost a dispute with the paper; with the mark `pipeline-miss` — the pipeline's branch, refuted in favour of the paper's, `PIPELINE_v4.md` §6.9) |
| affected observables | Oid |
| loaded | `yes` if: "in text? = no", the reference is justified, and a source is given |

If a choice that affects the answer has no L/A/E justification, it must be fixed in the text ("in text? = yes").

If the reference choice is the adopted branch of an unsettled dispute (`PIPELINE_v4.md` §6.9), the cell gets `(PD<n>, unsettled)`.

A stage-4 error marked `expert-default-suspect` (`CC_STEP4_test_v4.md` §6.2) gives a fork with "in text? = no", justification E (the convention named at stage 4) and source `s4:<Oid>`. Stage 6 verifies the default by its arbitration.

**Tie-break fork.** A fork for which both conditions hold:

- the answer is discontinuous in a continuous parameter (momentum, energy, coupling) exactly at the point of the observable;
- the branches differ only in which side of the discontinuity the protocol's regulators assign this point to.

Such a fork always gets "in text? = yes" at level `setup`: the state at this point is named directly in the statement. It is never loaded. To check the discontinuity it is enough to compare gold with the bench answer at a neighbouring point on either side; if the bench did not compute that, compare the branches from `s4/analysis.md` and `s2/reconciliation.md`.

---

## 3. Verdict per observable

**Drop codes:**

| code | basis |
|---|---|
| X1 | The quantity cannot be defined physically (should not happen after stage 1; if it does — drop) |
| X2 | Gold is unreliable: class `not-L` in `bench_results.md`, or the bench's confidence is low |
| X3 | No modeling decision affects the answer: all forks of this observable are definitions (`def`) or fixed by the text. The answer follows by a mechanical computation from the definition, without a choice |
| X4 | Guessable answer: 0, 1/2, a small integer, a value fixed by symmetry |
| X5 | A non-universal number without a mechanism (a fit) that cannot be given in the text as data |
| X7 | The answer is printed in the paper or obtained by substitution into a printed formula. Stage 1 §3 excludes such candidates; if one gets here, it is dropped |

**Not grounds for dropping:**

- **the availability of a literal computation**. Class `L-direct` is a merit of gold, not a flaw of the problem;
- a small number of loaded forks.

Controls get the verdict `CONTROL` and do not become problems.

**Priority of kept observables** (marks from `s4/grading.json`, `CC_STEP4_test_v4.md` §7):

| priority | condition |
|---|---|
| P0 | `trap-candidate: fork`, with runs of both tier-1 models taking the same branch; the differing decision is not a tie-break fork (§2) |
| P1 | `trap-candidate: fork` within runs of one model; not a tie-break fork |
| P2 | `trap-candidate: failure` — counted errors in two or more runs on different branches; none of them a tie-break fork |
| P3 | the differing decision is a tie-break fork: the observable is marked `tie-break: Sk.Fn` |

Within one priority, the one with more runs with counted errors ranks higher. An observable with `KEEP forced` and no stage-4 mark gets no priority; stage 6 takes it first anyway.

### 3.1. Early screening

Quantities in `drops.md` get the verdict `DROP <code>` with the stage, for example `DROP X2 (s3-plan)` or `DROP OWN (s2b)`. Quantities in `parked.md` get the verdict `PARKED <code>` with the stage, for example `PARKED REP (s3)`. The basis is taken from the register. No forks are built for them. Controls with code `setup` get the verdict `CONTROL (setup dropped)`.

**`force:` takes precedence** over a drop or a parking if the observable has usable gold (`PIPELINE_v4.md` §7): it gets `KEEP forced`, forks and a full row; the drop or parking code goes into the basis. `force:` does not act on `X2` or `HOLD`. A forced observable without usable gold keeps its verdict and is listed in the report.

---

## 4. Output file `<arxiv_id>.md`

The structure is fixed; do not change the headings. The file must be readable without the context of the session. If the human has edited it, stage 6 trusts the edited version.

```
# <arxiv_id> — filter 1 (v4)

## Inputs
- setup: <paper_root>/pipe4/s1/setup.md
- observables: <paper_root>/pipe4/s1/observables.md
- paper model: <paper_root>/pipe4/s1/paper_model.md
- agreed model: <paper_root>/pipe4/s2/model_spec.md
- reconciliation: <paper_root>/pipe4/s2/reconciliation.md, reconciliation.json
- corrections: <paper_root>/pipe4/corrections.json
- disputes: <paper_root>/pipe4/paper_disputes.json
- screen: <paper_root>/pipe4/s2b/screen.md
- bench: <paper_root>/pipe4/s3/bench_results.md, reductions.md, anomalies.md
- stage-4 test: <paper_root>/pipe4/s4/grading.md, grading.json, analysis.md, task/, key/
- early screening: <paper_root>/pipe4/drops.md, parked.md
- paper: <paper_root>/src/<file>

## Setups
| id | description in physical terms | observables |

## Forks
### S1
| id | reference choice | alternative | in text? | level | justification of reference | source | affected observables | loaded |

## Observables
| Oid | setup | verdict | priority | basis | gold | tolerance | gold class | stage 4 | S-forks "setup" | S-forks "question" | loaded forks | ingredients | procedural complexity | disputes |
```

Notes on the columns:

- **verdict** — `KEEP`, `KEEP forced`, `DROP Xn`, `DROP <code> (<stage>)`, `PARKED <code> (<stage>)` or `CONTROL`;
- **stage 4** — the mark (`fork` / `failure`), models and runs with counted errors, their branches and types per `s4/grading.json`; `bench-error→corrected`, if any; the path to `s4/task/<Oid>.md`;
- **ingredients** — Oid of other observables whose value enters this one as a component: a denominator, an amplitude, a threshold. Needed for the pair ban at stage 6;
- **procedural complexity** — low, medium or high, with a one-line reason: what will have to be computed once the model is right;
- **disputes** — the disputes the observable rests on (`PIPELINE_v4.md` §6.9), each with its outcome and human decision, or `—`. An unsettled one stops the setup at stage 6 (`SETUP_GENERATION_v4.md` §0).

For dropped, parked and control observables fill in only Oid, setup, verdict and basis.

---

## 5. `SUMMARY.md`

Update the rows of processed papers, leave the others. A table by paper:

- the number of observables before and after;
- dropped by early screening by stage (`s1`, `s2`, `s2b`, `s3-plan`, `s3`, `s4`) and at this stage;
- parked by code;
- the number of P0 / P1 / P2 / P3;
- the number of setups with kept observables;
- the number of kept observables resting on unsettled disputes;
- drop codes;
- status. A closed paper of the batch gets a row with status `closed s<N>` and the number of candidates per `CLOSED.md`; the other columns stay empty.

---

## 6. Report

- the table from `SUMMARY.md` for the papers of the batch;
- for each paper: the list of P0 and P1 with a one-line basis;
- forced observables that could not be kept because they have no usable gold;
- disputes that kept observables rest on and that are not settled, with a pointer to `paper_disputes.md`: the human settles them before stage 6, otherwise their setups wait (`SETUP_GENERATION_v4.md` §0).
