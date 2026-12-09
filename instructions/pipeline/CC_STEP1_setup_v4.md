# Stage 1 (v4): setup, observables and the paper model

One non-blind subagent — the stage-1 executor (`PIPELINE_v4.md` §2.1) — reads the paper and writes three files to `<paper_root>/pipe4/s1/`:

- `setup.md` — the physical setup;
- `observables.md` — candidates and controls;
- `paper_model.md` — how the paper treats the system.

The main rule of the stage: **keep "what the system is" strictly apart from "how it is treated"**.

- `setup.md` and `observables.md` go to blind roles. They contain only the setup.
- Everything the paper **derives or assumes about the treatment** goes only to `paper_model.md`.

The blind constructor of stage 2 has to build its own model without seeing the paper's treatment.

**Do not:**

- compute values;
- derive answer formulas;
- write problems;
- use web search.

---

## 1. What to read

The paper in `<paper_root>/src/` in full, in order: main text, appendices, figure captions. The bibliography only to check what the text refers to. Figure files may be missing; then captions and text are used.

---

## 2. What a setup is

A setup is a system together with a protocol. Other parameter values, another measured quantity or another order of limits do not change the setup. Another system, another initial state, another protocol or another ensemble do. Ids: `S1`, `S2`, …

---

## 3. Choice of candidates

At most 10 candidates per paper, **with no minimum**, plus 2–3 controls. A control is a result printed in the paper that the bench needs for calibration.

Do not add candidates to reach a number. Every candidate is paid for at stages 2–4, and stage 6 takes at most two questions of different types from a setup. A paper with one strong effect gives one or two candidates; that is fine.

Include **first of all**:

- quantities in regimes the paper does not cover, or covers only qualitatively or only numerically;
- quantities sensitive to effects that the paper **claims** (including those that look doubtful);
- quantities for which the standard treatment of a similar-looking system would give a different answer;
- different types of quantity within a setup: a value, an exponent, a threshold, a ratio, a sign. Not one quantity at several points.

Rules of composition:

- **At most two candidates of one type per setup:** one for a question, the second as a reserve. One type is one defining object (one response function, one correlation function, one spectrum). It stays the same type for any spin or polarization, on either side of the spectrum (addition and removal), for any family of parameters and at any point. This is the same notion as check C4 at stage 6.
- **A coefficient, not a ratio.** If a candidate is a ratio of two coefficients and the interesting physics sits in one of them, take that coefficient. A ratio often reduces to counting sectors or channels, that is, to a small integer.
- **At least one quantity at finite parameters**, not only limiting coefficients.
- **Thresholds.** A threshold or a point of regime change is worth including if the setup has one and its location depends on a modeling choice. It is not required: a threshold is often far more expensive to compute than a quantity characterizing the same mechanism away from it.
- **Not printed.** The answer of a candidate is not printed in the paper and cannot be obtained by substituting the candidate's parameters into a formula printed in the paper. If the paper prints a general formula for the quantity, choose a regime the formula does not cover, or use the quantity as a control. For candidates the field "printed in paper?" (§5) is always `no`.
- **Discontinuity point.** If a quantity is taken at a point where the ground state changes abruptly (edge of an occupied region, Fermi surface, threshold), and its value depends on which side of the discontinuity the protocol's regulators assign the point itself to, do not choose that point. Instead:
  - take a point inside a region where the answer does not depend on the regulators;
  - or define the quantity as a one-sided limit towards the discontinuity, with its order relative to the other limits stated explicitly;
  - or define it on the mass shell.

  Protocol regulators (infinitesimal fields, shifts of the chemical potential) are there to make the quantity defined, not to pick the answer at a point of measure zero.
- **Guessable answers.** A candidate's answer is not guessable: not 0, 1/2, a small integer or a value fixed by symmetry. If the correct treatment makes a contribution cancel exactly or gives a guessable value, do not drop that physics: include instead a composite quantity into which the cancelling contribution enters, so that its answer is not guessable but still depends on the cancellation.

Do **not** include:

- quantities that need only numerical work without any modeling choice (fits, purely simulational numbers);
- experimental data.

---

## 4. `setup.md` — the physical setup

For every setup:

- **System.** Its primary definition:
  - degrees of freedom;
  - geometry;
  - the Hamiltonian or equations of motion, as the definition of the system;
  - units.

  If the system is itself a model (a lattice model, a model Hamiltonian), its Hamiltonian is the definition and is written in full. Not allowed:
  - effective, reduced or rewritten forms that the paper **derives**;
  - statements about the spectrum, the ground state, occupations, dominant processes.
- **Protocol.** Preparation: state, ensemble, temperature, fields and their limits. Perturbation and measurement.
- **Parameters.** Ranges and units.

**Boundary test.** A statement that follows from the definition of the system is treatment: it goes to `paper_model.md`, not here. A statement that defines what exactly is studied goes here.

An order of limits is written into `setup.md` only if the measured quantity is undefined without it. Why this order is chosen is not written here.

If the paper leaves something open that the quantity needs in order to be defined (a boundary condition, a normalization convention, an order of limits), the executor fixes it as part of the definition and lists every such addition in the report.

`setup.md` contains no arXiv id, no words from `PIPELINE_v4.md` §5 item 6, no references to equations, sections, figures or tables of the paper, no labels `P*`, `C*`, `Z*`, no Oid.

---

## 5. `observables.md` — observables

First a section "Common definitions", if several observables need them. Then every observable in its own section, in a **fixed format**:

```
### O<n>
- **setup:** Sk
- **definition:** ...
- **parameters:** ...
- **kind:** candidate | control
- **link to paper:** ...
- **printed in paper?:** yes (where) | by substitution into a formula (which) | no
- **answer:** form of the answer
```

The fields and their order do not change. The lines "kind", "link to paper", "printed in paper?" and "added" (stage 2) are removed by a script, line by line, from the input of blind roles; only these lines may refer to the paper. Write absolute values as `\lvert … \rvert`, not with `|`.

Rules for definitions:

- **In physical terms:** through the objects of `setup.md` and a measurement, without constructs that exist only within a particular treatment (auxiliary fields, expansion coefficients of a specific method).
- **Asymptotic quantities** are defined as the leading asymptotic behaviour. The form of the asymptotics (power, logarithm, exponent) is not built into the definition: it is part of the answer.
- **Existence is not presupposed.** If the quantity is a special point, a threshold, a limit or a maximum, the answer "there is no such point" or "the limit does not exist" is allowed and the definition does not exclude it.
- **Discontinuity point** — as in §3.
- Parameters are given as specific values.

If an observable cannot be defined correctly in physical terms, it is left out of `observables.md`. The executor lists such observables with the reason in the report; the orchestrator moves them to `drops.md`: stage `s1`, code `X1`.

---

## 6. `paper_model.md` — the paper model

This describes **how the paper treats the system**. Correctness is not judged here: that is stage 2's job.

**6.1. Decisions of the paper.** A list `P1`, `P2`, … For each:

- what is decided: which processes and channels are included, which state is taken, approximations and their small parameters, the order of limits, what is treated as negligible;
- where in the paper (equation, section, page);
- whether it is stated explicitly or implied.

**6.2. Claimed effects.** A list `C1`, `C2`, … Every qualitative or quantitative claim of the paper about the behaviour of the system, including claims of the form "effect X matters", "Y dominates", "Z is absent". For each: where in the paper, and which decisions `P*` it rests on.

**6.3. Printed results** that concern candidates and controls: formula or number, and where.

**6.4. Suspicious points.** Places where the paper's derivation looks incomplete or doubtful. One line per place, unchecked.

---

## 7. Closing (orchestrator)

If no active candidate remains after the `s1` rows in `drops.md`, the paper is closed (`PIPELINE_v4.md` §2.2, §4).

---

## 8. Report `REPORT_s1.md`

Written by the executor; the general items of `PIPELINE_v4.md` §6.6 are added by the orchestrator.

- the number of setups, candidates, controls;
- observables that could not be defined (for `drops.md`, code `X1`);
- quantities left out because their answer is printed or obtainable by substitution (§3), and what replaced them, if anything;
- additions not present in the paper (§4);
- the number of decisions `P*` and effects `C*`;
- the list of suspicious points;
- sections of the paper that were not read.
