# Instructions

Agent-facing instructions of **papers2problems**, as they stood at the end of the project (December 2026). They are a record of what was run, **not a maintained tool**: they name the models, command-line tools and usage limits of that time, and several stages were never run end to end. Why the pipeline looks the way it does is explained in the main [README](../README.md) and in [`notes/`](../notes/).

All instructions are written for an **orchestrator**: a Claude Code session on Opus 5.5. The orchestrator does part of the work itself and launches subagents: non-blind ones that read the paper, and **blind roles** on Claude and OpenAI models that see only their own inputs.

## Contents

| File | What it is |
|---|---|
| [`abstract_screening.md`](abstract_screening.md) | Selection of source papers from arXiv titles and abstracts; runs before everything else |
| [`pipeline/PIPELINE_v4.md`](pipeline/PIPELINE_v4.md) | The overview document, read first: principles, stages, folder layout, commits, isolation of blind roles, general rules, disputes with the paper, parameters, launching, early screening, glossary |
| `pipeline/CC_STEP*_v4.md`, `FILTER1_OBSERVABLES_v4.md` | Stage instructions of the main route (table below) |
| `pipeline/CC_CONTRIB_screen_v4.md`, `CC_ONESTEP_v4d.md` | The final route, run on papers that already had a numerical bench |

The instructions refer to each other as `docs/<file>`; in this repository they are in `instructions/pipeline/`.

## Main route

| Stage | File | Executor and blind roles | What it does | Run during the project |
|---|---|---|---|---|
| 0 | [`CC_STEP0_niche_v4.md`](pipeline/CC_STEP0_niche_v4.md) | orchestrator; screeners (Opus); probe (GPT 6 Sol, no code) | Screens papers on automatically built digests by fixed criteria. Hard filters: theory, controlled closed-form results, self-contained, checkable by a moderate computation. Niche marks: a non-canonical model, a system-specific step of the method, a narrow research line. An optional probe asks a solver the paper's own results. The verdict is computed by a script; papers are never ranked against each other | 18 papers, including known-good ones as controls; did not separate them |
| 1 | [`CC_STEP1_setup_v4.md`](pipeline/CC_STEP1_setup_v4.md) | stage-1 executor (Opus, non-blind) | Reads the paper. Writes the physical setup and the observables (at most 10 candidates plus 2–3 controls) for blind roles, and, separately, how the paper treats the system: its decisions, claimed effects, printed results and suspicious points | 10 papers |
| 2 | [`CC_STEP2_model_v4.md`](pipeline/CC_STEP2_model_v4.md) | orchestrator; blind constructor (Opus); two blind reviewers of different families (Fable, GPT 6.2 Astra) | A blind constructor builds its own model without seeing the paper's treatment. The two models are reconciled at decision points. Divergences go to blind review with typed witnesses, which the orchestrator checks; decisions against the paper become disputes. Candidates on which the constructor was confirmed everywhere are deferred to stage 2b | 10 papers |
| 2b | [`CC_STEP2B_screen_v4.md`](pipeline/CC_STEP2B_screen_v4.md) | orchestrator; statement writer (Fable); physical solver (GPT 6 Sol, no code); spec solver (GPT 6.2 Astra, with code) | Tests deferred candidates before any bench: given only a physical statement, does a solver build the model that the constructor and the paper agreed on? A modeling divergence rescues the candidate; otherwise it is dropped | 7 papers |
| 3 | [`CC_STEP3_bench_v4.md`](pipeline/CC_STEP3_bench_v4.md) | bench agent (Opus, non-blind) | Reference values ("gold") by independent routes. Every analytic reduction is checked by a literal computation of the defined object or proven exactly; gold gets a class by its weakest link. Disagreements with the paper are classified, if needed by recomputing with the paper's own method | 1 paper in this version; benches of earlier versions were reused by the final route |
| 4 | [`CC_STEP4_test_v4.md`](pipeline/CC_STEP4_test_v4.md) | orchestrator; statement writer (Fable); tier-1 solvers (Sonnet 5.5, GPT 6 Sol), both without code | A detailed physical statement per candidate, checked against gold; solver runs; grading; every disagreement decided by a diagnostic witness. Candidates with reproduced errors become trap-candidates | not run in this version |
| 5 | [`FILTER1_OBSERVABLES_v4.md`](pipeline/FILTER1_OBSERVABLES_v4.md) | orchestrator | Observable filter and fork table for trap-candidates: the modeling decisions a solver has to take on its own, with priorities | not run in this version |
| 6 | `SETUP_GENERATION_v4.md` | [not included] | Final problem statements, grouped by setup | not run in this version |
| 7 | [`CC_STEP7_validate_v4.md`](pipeline/CC_STEP7_validate_v4.md) | orchestrator; GPT 6 Sol, no code | Fresh solver runs on the final texts; the main measure of yield | not run in this version |

<!-- AUTHOR: SETUP_GENERATION_v4.md (stage 6) is referenced by stages 2, 4, 5, 7 and by PIPELINE_v4.md but is not in the folder. Either add it, or keep "[not included]" and say why. -->

## Final route

| Step | File | Executor and blind roles | What it does | Run during the project |
|---|---|---|---|---|
| screen | [`CC_CONTRIB_screen_v4.md`](pipeline/CC_CONTRIB_screen_v4.md) | orchestrator; screener (Fable) | Lists quantities of the paper's model that are sums of contributions, one of which has no counterpart in the nearest standard model and changes the quantity by at least 10% | 4 papers |
| one step | [`CC_ONESTEP_v4d.md`](pipeline/CC_ONESTEP_v4d.md) | orchestrator; bench agent (Opus); candidate, statement and gold writers (Fable); solver (GPT 6 Sol, no code) | Builds problems from the screened quantities that the paper does not state; reference values from an existing bench, extended only by admissible changes; solver runs graded against the bench; a closed-form gold only where a solver deviates; hard by the CritPt reliability rule (at most 3 of 5 runs correct) | 3 papers; one problem passed the bar |

These two instructions use only the isolation rules, the failure rules, the prompt rules and a few parameters of `PIPELINE_v4.md`.

## How a run works

**Launching.** The launch prompt contains only variables; anything else is treated as a gap in the instructions. For the main route the first line is one of:

```
Run stage <N> of pipeline v4 per docs/PIPELINE_v4.md.
Run the next stage of pipeline v4 per docs/PIPELINE_v4.md.
Run stages <N>–<M> of pipeline v4 per docs/PIPELINE_v4.md.
```

followed, as needed, by `Papers:`, `Parameters:`, `Reprocess:`, `Candidates:` and, for calibration only, `force:` (`PIPELINE_v4.md` §9). Stage 0 and the final route have launch lines of their own, given at the top of their files.

**State lives in files.** Each paper has a folder with one subfolder per stage, and registers of dropped and parked candidates, of model corrections and of disputes with the paper. Which stage comes next is determined from these files. A human may edit any file between stages, and the edited version takes precedence. Shared registers record every solver run, the early-screening summary of every paper, and divergence points that no observable depends on. Errors found in the source papers are appended to a separate register.

**Blind roles.** Every call of a blind role runs in a new empty folder with a random name, through a neutral wrapper, so that the role sees no project context. Its inputs are mechanical copies made by scripts, grepped before launch for the arXiv id, for words such as "paper" or "gold", and for internal labels. After the run, the transcript is checked for any access outside the folder. Solver roles run without code: any command other than reading the input and writing the answer voids the run.

| Role | Model | Used for |
|---|---|---|
| `blind-opus` | Opus 5.5 | constructor (stage 2); auditor, reconstructions, attacker (stage 6) |
| `blind-fable` | Fable 5.2 | reviewer; statement writers; arbiter; contribution screener; gold writer |
| `blind-sonnet` | Sonnet 5.5 | tier-1 solver, no code |
| `blind-gpt-sol` | GPT 6 Sol via Codex | physical solver, no code |
| `blind-gpt-spec` | GPT 6.2 Astra via Codex | spec solver of stage 2b, with code |
| `blind-gpt-arbiter` | GPT 6.2 Astra via Codex | second reviewer, with code |

## Principles, in brief

The full list is in `PIPELINE_v4.md` §1. The ones that shaped the design most:

- The pipeline's own model is built blind and only then reconciled with the paper's.
- Every analytic reduction under a reference value is checked by a literal computation or proven exactly.
- Difficulty is tested on solvers, not predicted.
- Code builds the reference; graded solvers work without it.
- The pipeline's reading of the paper is not privileged over the paper's own: every decision against the paper is recorded as a dispute, and no problem rests on an unsettled one.
- Every solver run is recorded, matches included.

## What is needed to run them

- Claude Code with Opus-, Fable- and Sonnet-class models; Codex CLI with the OpenAI models named in `PIPELINE_v4.md` §8; Python; git (the pipeline commits its outputs).
- Role definitions and launchers for blind roles: [`../scripts/agents/`](../scripts/agents/), with their own README. The instructions expect them in `.claude/agents/` of the project; copy the folder there before a run.
- Source papers selected by [`abstract_screening.md`](abstract_screening.md), with their LaTeX sources downloaded by `scripts/download_paper_src_http.py`; for stage 0, digests of the papers [built by …].
- The paths in `PIPELINE_v4.md` §3 are placeholders and must be set for your machine.

## Known limitations

- Stages 4–7 of this version were never run end to end, and stage 3 was run on one paper. The final route was run on four papers.
- The instructions assume the behaviour of Claude Code and Codex in December 2026, including subagent isolation and usage windows.
- They are expensive to run: tens of dollars per paper at API prices, close to half of it spent by the orchestrator re-reading its own context (main README, section 8).
