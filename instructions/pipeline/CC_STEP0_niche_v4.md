# Stage 0 of pipeline v4: niche screen of source papers

Instruction for the orchestrator (Claude Code, Opus 5.5). Part A is the orchestrator's procedure. Part B is the screener's task: a screener subagent reads Part B and the sections Part B refers to, and nothing else of this file.

Stage 0 runs before stage 1, on digests of papers from the pool, not on full texts. It decides which papers go to stage 1. It uses the blind-role rules of `PIPELINE_v4.md` §5 and the failure rules of §6.4. No other part of `PIPELINE_v4.md` applies to it.

Each paper is judged on its own, by fixed criteria. Papers are never compared with each other or ranked. The verdict is computed by a script from the screener's answers, so every verdict can be traced to named evidence.

---

# Part A. Orchestrator

## A1. Paths

| what | path |
|---|---|
| `<runs_root>` | as in `PIPELINE_v4.md` §3 |
| `<digest_root>` | **set once by the human here:** the folder with one digest per paper, `<arxiv_id>.md` |
| `<niche_root>` | `<runs_root>/niche_v4/` |
| per-paper output | `<niche_root>/<arxiv_id>/`: `screen.md`, `screen.json`, `probe.md`, `key.md` (screener); `probe_out.md`, `compare.md`, `verdict.txt` (orchestrator) |
| scripts | `<niche_root>/scripts/` |
| summary table | `<runs_root>/NICHE_v4.md` — one row per paper, appended |
| report | `<niche_root>/REPORT_<YYYY-MM-DD>_<n>.md` |
| `<TEMP>` | as in `PIPELINE_v4.md` §3 |

The orchestrator and the screeners read and write nothing else. The digest is not edited.

## A2. Launch

First line of the launch prompt: `Run the niche screen per docs/CC_STEP0_niche_v4.md.` Then only:

```
Papers: <arxiv_id>[, <arxiv_id> …]      # or: Papers: file <path>, one id per line
Parameters: <name> = <value>            # only differences from A9
Reprocess: <arxiv_id>[, …]              # only if <niche_root>/<arxiv_id>/ already exists
```

A paper that already has `verdict.txt` is skipped unless listed in `Reprocess`. A paper without a digest is listed in the report as `no digest` and skipped.

## A3. Usage windows

- Claude window: the check call used by the pipeline's stage instructions, before each launch of screeners. At `claude_stop` or above, no new screener is launched.
- Codex window: `rate_limits.primary` from the Codex session logs, before each probe. At `codex_stop` or above, no new probe is launched.

On a stop: wait for running subagents, finish steps A4–A8 for papers whose screen is complete, write the report, and list the papers not screened and the papers screened but not probed. A paper screened but not probed gets the verdict it has before the probe, with the flag `np` (not probed).

## A4. Screening

For each paper, one screener: a `general-purpose` subagent with model `screen_model`, one paper per subagent. Up to `parallel_screeners` run at once. The prompt is exactly:

```
Paper digest: <digest_root>/<arxiv_id>.md
Output folder: <niche_root>/<arxiv_id>/
Instruction: docs/CC_STEP0_niche_v4.md
You may read only Part B of the instruction, the sections Part B refers to, and the digest.
Do not search the web. Do not read any other file or folder, including outputs for other papers.
Read Part B in full and carry it out for this paper.
```

The orchestrator adds nothing of its own about the paper.

After the screener finishes, the orchestrator checks its output against B6 by a script: every field present, values from the allowed lists, an evidence line for every `yes` or `no`, a named model for N1 and named methods for N2, `probe.md` and `key.md` present when `screen.json` says `"probe": true`. If the check fails, the screener is run once more with a new instance. If the second output also fails, each faulty field is set to `unknown` by the script, and the report lists it. The orchestrator never changes a classification itself.

## A5. Preliminary verdict

Computed by `niche_verdict.py` from `screen.json`:

1. **Hard filters.** `H3` is `yes` if at least one result of `H2_results` has `"controlled": "yes"`, `no` if all have `"no"`, `unknown` otherwise. If any of `H1`–`H5` is `no` → `DROP-H` (list the failed filters).
2. **Niche marks.**
   - `n1` = N1 class is `variant` or `non-standard`;
   - `n2` = at least one result with `"controlled": "yes"` has N2 class `specific`;
   - `n3` = N3 class is `moderate` or `narrow`.

   `unknown` never gives a mark.
3. If N1 class is `canonical` and every controlled result has N2 class `standard` → `DROP-C`.
4. Otherwise, by the number of marks: 2 or 3 → `GO`; 1 → `HOLD`; 0 → `DROP-C`.
5. Flags: `S` if `S` is `special`; `U` if any H or N field is `unknown`.

`GO` papers go to stage 1 when the human names them. `HOLD` papers are a reserve. A `DROP` is final for this run.

## A6. Probe

For each `GO` and `HOLD` paper whose `screen.json` has `"probe": true`, unless `probe = off`:

1. **Leak check of `probe.md`** by a script (`PIPELINE_v4.md` §5 item 7: arXiv id, the words of item 6 as whole words), plus the orchestrator's check against `key.md`: `probe.md` must contain no answer of `key.md`, no part of an answer (a value, an exponent, a function, the form of a dependence), and no name of a method. Offending text is deleted, not rewritten. If deleting it leaves a question undefined, that question is deleted; if no question is left, the paper gets the flag `np`.
2. **Run.** Role `blind-gpt-probe` (A8) through `run_blind.py`, in a new folder per `PIPELINE_v4.md` §5 items 1–2, with `probe.md` copied as `problem.md`. One run per paper. Prompt:

   ```
   The folder {folder} contains problem.md. Answer each question in it. For each question write the final answer in the format the question requests, and one line naming the method used. Write everything to out.md.
   Work only in {folder}. Read, list and search nothing outside it. Do not search the web. Run no commands and no code. Leave no background processes.
   ```
3. **Check after the run** per `PIPELINE_v4.md` §5 item 12, with the rule for solver roles without code. A void run is made once more; a second void run gives the flag `np`. `out.md` is copied to `probe_out.md`.
4. **Comparison**, written to `compare.md`, one line per question: the answer of `key.md`, the probe's answer, the class, and how equivalence was checked.
   - `match` — the same expression or number. When the two are not identical as written, equivalence is checked by a script that evaluates both at three or more generic parameter values (agreement to 6 significant digits), or symbolically.
   - `form` — the same functional dependence (the same exponents, logarithms, special functions) with a different coefficient.
   - `no` — anything else, including a different form or a missing answer.
5. If every question of the paper is `match` → the verdict becomes `DROP-P`. Otherwise the verdict stays, and `compare.md` marks the matched questions, so that stage 1 knows which results a solver predicts.

## A7. Recording

- `verdict.txt` in the paper's folder: one line, `<verdict> [flags]`.
- A row in `<runs_root>/NICHE_v4.md`, columns: `paper | H1 | H2 | H3 | H4 | H5 (cost) | N1 | N2 | N3 | S | probe (match/form/no counts) | verdict | flags`.
- Commit `<niche_root>/` and `NICHE_v4.md` at the end of the run (the files of this stage only).

## A8. Role file of the probe

`.claude/agents/blind-gpt-probe.md` is a copy of `blind-gpt-sol.md` (`runner: codex`, model `sol_model`, no code) with two changes: the role name, and `effort: <probe_effort>`. The default role file `blind-gpt-sol.md` is not edited.

## A9. Parameters

| parameter | default |
|---|---|
| `screen_model` — model of the screener subagents | `opus` |
| `parallel_screeners` — screeners at a time | 3 |
| `probe` — run the probe (A6) | `on` |
| `probe_effort` — reasoning effort of `blind-gpt-probe` | `medium` |
| `probe_questions_max` | 3 |
| `claude_stop` — Claude window share at which no new screener is launched | 70 % |
| `codex_stop` — Codex window share at which no new probe is launched | set by the human; if not set, ask before the first probe |

## A10. Report

- counts of verdicts and flags; the papers skipped (`no digest`, already screened) and not finished (A3);
- **share of `unknown` per field** (H1–H5, N1, N2, N3, S) over the batch. If the share for N1 or N2 exceeds 30 %, write at the top of the report: "Digests do not carry enough information for N1/N2".
- for each `GO` and `HOLD` paper, one line: the model as written in N1, the specific step of N2 (if any), the N3 class, the probe line (`match/form/no`), the flags;
- for each `DROP-P` paper, the questions and the probe's answers;
- reruns, faulty fields set to `unknown`, void probe runs, deletions made by the probe leak check;
- token use of each screener (as reported by the Agent tool) and of each probe (as reported by the wrapper), and the Claude and Codex window readings at the start and at the end.

---

# Part B. Screener

You judge one paper from its digest. Write only to the output folder given in the prompt. You may use your general knowledge of physics and of the research literature; that is the point of N1–N3. You do not compare this paper with any other paper of the batch and you do not rank it.

Answer every field. If the digest does not let you decide a field, answer `unknown` — never guess. An answer `yes` or `no` needs an evidence line: a quote from the digest of at most two lines, or the name of the section of the digest it rests on.

Judge what the model and the method **are**, not how the digest names them. A familiar model may be presented under a new name or in new notation; an unusual model may be attached to a famous name.

## B1. Hard filters

- **H1. Theory.** The paper derives results for a defined model. `no` for an experiment, an analysis of data, a review, a study of a numerical method, or a paper whose results are only simulations.
- **H2. Closed-form result.** List in `H2_results` every main result that is a closed-form expression, an exact number, an exponent, or the exact leading term of an asymptotic law, and that is obtained without numerics: no numerical root-finding, quadrature, lattice sums, fits or iterative procedures; at most a cubic equation. For each result give the quantity, its form (`closed form`, `exact number`, `exponent`, `leading term`), and where the digest states it. `H2 = no` if there is none.
- **H3. Exact or controlled** (per result, field `controlled`): `yes` if the result is exact within the model, or the exact leading term in a stated limit; `no` if it rests on an approximation without a small parameter (mean field where it is not exact, a truncation, fitted or adjusted parameters, a nonuniversal cutoff on which the result depends).
- **H4. Self-contained.** The model and the quantities of `H2_results` can be defined completely in about one page, without experimental data, fitted parameters or a nonuniversal cutoff.
- **H5. Bench-checkable.** Name a computation of moderate size that checks at least one controlled result of `H2_results`: exact diagonalization or complete enumeration of small systems, numerical solution of ordinary differential equations, of partial differential equations in low dimension or of integral equations, quadrature, transfer matrices, small Monte Carlo. Give its cost class: `minutes`, `hours` or `beyond`. `beyond` means a large simulation, or a regime that can be reached only by extrapolation over many decades of a parameter; then `H5 = no`.

## B2. Niche criteria

- **N1. Model.** First write the model after its obvious exact mappings (sign changes on a sublattice, rotations, dualities, Jordan–Wigner and similar transformations, rescalings, changes of variables) — what the model is once these are applied. Then classify it:
  - `canonical` — a standard model in its standard form, or such a model with changes that the same standard machinery handles (other parameter values, other boundary conditions, an added field or another standard term). Name the canonical model.
  - `variant` — a canonical model with a change that requires a new step of the method: a new constraint, a geometry, a boundary or a defect that the standard solution does not cover, a non-standard coupling. Name the canonical model, the change, and why the change requires a new step.
  - `non-standard` — not reducible to a canonical model. Name the nearest canonical model and the difference.

  Examples of canonical models (not a complete list): Ising, Potts, XY and Heisenberg models and spin chains of the XXZ type; O(N), CP^{N−1} and φ⁴ theories; QED₃ and Chern–Simons–matter theories at large N; Hubbard, t–J, Bose–Hubbard; Anderson impurity and Kondo models; free fermions or bosons on standard lattices; Kitaev chain and honeycomb model; SSH, Haldane, BHZ, Dirac and Weyl k·p models; Luttinger liquid; BCS and Ginzburg–Landau; Gross–Pitaevskii; Dicke, Jaynes–Cummings, spin-boson and Landau–Zener models; SYK; six- and eight-vertex models and dimers; TASEP and ASEP with standard boundaries; KPZ; random walks and Brownian motion; plane shear flows, Rayleigh–Bénard and Taylor–Couette flows; Kepler and restricted three-body problems; the hydrogen atom and the harmonic oscillator.
- **N2. Method** (per result of `H2_results`):
  - `standard` — a textbook technique applied in its standard way. Name it. Examples: mean field and Landau theory, RPA, Hartree–Fock, Born and self-consistent Born approximations, one-loop renormalization group and the ε-expansion, the leading order of the 1/N expansion, bosonization and Luttinger-liquid theory, finite-size scaling of conformal field theory, the Bethe ansatz with the Wiener–Hopf method in its standard form, a transfer matrix diagonalized in the standard way, free-fermion solution after Jordan–Wigner, Bogoliubov transformation, Fermi's golden rule, the Kubo formula with free propagators, WKB and instantons, adiabatic perturbation theory, high-frequency Floquet expansion, linear stability analysis with normal modes, matched asymptotics and multiple scales in standard form, saddle point.
  - `specific` — the result needs a step particular to this system: an exact solution that exists only because of a special structure of this model; a mapping to a different problem that is not standard; a construction tied to the geometry, a boundary, a contact or a defect; a combination of methods in which the matching itself is the work. Describe the step in one sentence (field `step`).
- **N3. Activity of the research line.** Judge the line of work on this model and this question, not the paper's own citations:
  - `crowded` — a recognized subfield, with reviews or many independent groups working on the same model and question. Name the subfield, a review or the groups.
  - `moderate` — several papers by more than one group, no established subfield.
  - `narrow` — one group or a few papers, to your knowledge.

## B3. Special points (a flag, not a criterion)

- **S.** `generic` if the controlled results of `H2_results` hold at generic parameter values or are given as functions of the parameters; `special` if they are available only at isolated parameter values whose choice would point a solver to the method (a self-dual or free point, a resonance, a marginal case chosen on purpose).

## B4. Probe file

Write `probe.md` and `key.md` if `H2_results` contains at least one controlled result whose answer the digest states precisely (the expression, the number, or the exponent itself, not only "a power law"). Otherwise set `"probe": false` and write neither.

`probe.md` is a problem text for a solver who has not seen the paper:

```
# Problem

## Setup
<the model: degrees of freedom, Hamiltonian or equations, parameters with their ranges, units, the state or conditions; every symbol defined>

## Questions
Q1. <one quantity, defined completely>. Answer format: <a closed-form expression in the named parameters / the exact leading term with its coefficient / the exponent / an exact number>.
Q2. …
```

- At most `probe_questions_max` (A9, default 3) questions, each about one controlled result with a precisely stated answer. Prefer results whose N2 class is `specific`.
- No answer and no part of an answer: no value, exponent, function, form of a dependence, sign or order of magnitude.
- No name of a method, and nothing that points to one ("using…", "by mapping to…", "note that at this value…").
- No remark on parameter values beyond what defines the system.
- No mention of a paper, authors, a publication or the literature.
- Only the definitions the questions need.

`key.md`: for each question, the result it refers to and the answer as the digest states it, with the line of the digest it is taken from.

## B5. Output files

- `screen.md` — the fields of B1–B4 in readable form, with all evidence lines and names.
- `screen.json` — the same, in this structure:

```json
{
  "H1": {"value": "yes|no|unknown", "evidence": ""},
  "H2": {"value": "yes|no|unknown", "evidence": ""},
  "H2_results": [
    {"id": "R1", "quantity": "", "form": "closed form|exact number|exponent|leading term",
     "where": "", "controlled": "yes|no|unknown", "controlled_evidence": ""}
  ],
  "H4": {"value": "yes|no|unknown", "evidence": ""},
  "H5": {"value": "yes|no|unknown", "method": "", "cost": "minutes|hours|beyond|unknown", "result": "R1"},
  "N1": {"mapped_model": "", "class": "canonical|variant|non-standard|unknown",
         "canonical_or_nearest": "", "difference": ""},
  "N2": [{"result": "R1", "class": "standard|specific|unknown", "method": "", "step": ""}],
  "N3": {"class": "crowded|moderate|narrow|unknown", "line": "", "named": ""},
  "S": {"value": "generic|special|unknown", "evidence": ""},
  "probe": true
}
```

`H3` is not a separate field: it is computed from the `controlled` fields (A5). `N2` has one entry per result of `H2_results`.

## B6. Completeness

Before finishing, check that every field of `screen.json` has a value from its list; every `yes` or `no` has evidence; N1 names a model; every N2 entry names a method and, if `specific`, a step; N3 names the subfield, a review or the groups when `crowded`; and `probe.md` and `key.md` exist exactly when `"probe": true`.
