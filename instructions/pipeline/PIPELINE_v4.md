# Pipeline v4: from a research paper to physics problems

Overview document. The orchestrator (Claude Code, Opus 5.5) reads it first, then the instruction for the requested stage.

Documents of other pipeline versions are not used in this chain and are not read.

---

## 1. Principles

1. The own model is built independently of the paper and reconciled with the paper's model at decision points (stage 2).
2. Every analytic reduction used by the bench is checked by a literal computation of the defined object or proven exactly (stage 3).
3. Disagreements between independent routes are resolved by a check, never by trusting one side (stages 2–4, 6, 7).
4. **Difficulty is tested on solvers, not predicted.** Each candidate is given to tier-1 solvers as a detailed physical problem statement (stage 4). A candidate that a heuristic would set aside before the bench is first tested cheaply on solvers (stage 2b). The expensive stages 5–6 run only for candidates on which solvers fail reproducibly; stage 7 tests the final text.
5. **Early screening, on evidence only.** Observables and papers that will not yield a problem are dropped as early as possible:
   - at stage 1 and in the stage-3 plan — only on an explicit negative answer with a stated reason; **when in doubt, the observable stays**;
   - at stages 2 and 3, a candidate for which the blind constructor was confirmed at every affecting divergence point is **not dropped but deferred** and screened on solvers (stage 2b). It is dropped (code `OWN`) only if the screen shows no modeling divergence;
   - at stage 4 — by the solvers' answers (code `EXT`).

   Summary — §10.
6. **Parked is not dropped.** A candidate set aside for cost, by the representative rule, as a reserve or for a human decision goes to `parked.md` with a code. Parked candidates are not processed automatically, but can be resumed (§2.2). A drop is final for the run.
7. **Every solver run is recorded** with its result and its tool mode (`no code` / `code`, principle 11) — matches, one-off and uncounted errors included (`CC_STEP4_test_v4.md` §8). Errors are needed to study how solvers fail, and matches are their denominator. A physical run has one `run_id`, also when a later stage reuses it.
8. **A solver's answer is judged wrong only on a diagnostic witness** (§6.7): the claim that separates the solver's branch from the bench's is proven exactly or checked by a computation that actually separates the branches. Gold may contain weaker parts; the decision on which an error is counted may not.
9. **One agreed model, plus corrections.** `s2/model_spec.md` is never rewritten after stage 2. Later outcomes and corrections (stage-3 `to-bench` outcomes, bench corrections of stages 4, 6, 7, settled disputes with the paper) go into the register `corrections.json` (§6.8), and every later stage uses the model with the corrections applied.
10. **The pipeline's reading of the paper is not privileged over the paper's.** The paper is read, its model rebuilt and the bench built by models of the same class as the solvers the pipeline tests. A divergence from the paper may be the pipeline's mistake — a correct simplification of the paper, or a special case that a specialist reads from it as obvious — rather than the paper's. Every decision against the paper, and every disagreement with it that the pipeline cannot settle, is recorded as a dispute and settled per §6.9. No task rests on an unsettled dispute.
11. **Code builds the reference; solvers work without it.** Every role that establishes the model or the gold may compute with code: the reviewers of stages 2 and 3, the witness checks, the bench, the spec solver of stage 2b. Every solver run whose answer is graded — the physical runs of stages 2b, 4 and 7 — is made **without code**: the solver reads its input and writes its answer, and runs no command, interpreter or script. This is the condition of the main CritPt leaderboard, and an error then reflects the solver's physics, not its numerics. A run in which a solver executed code is void (§5 item 12). The parameter `solver_code` (§8) can allow code for a separate comparison batch; such runs are marked `code` in the register and are never counted together with no-code runs.

---

## 2. Stages

| # | instruction | who | input | output | blind roles |
|---|---|---|---|---|---|
| 1 | `CC_STEP1_setup_v4.md` | stage-1 executor | paper | `s1/setup.md`, `s1/observables.md`, `s1/paper_model.md` | — |
| 2 | `CC_STEP2_model_v4.md` | orchestrator + subagents | `s1/` | `s2/own_model.md`, `s2/reconciliation.md`, `s2/reconciliation.json`, `s2/model_spec.md`; disputes in `paper_disputes.json` | constructor (Opus), reviewers (Fable, `blind-gpt-arbiter`) |
| 2b | `CC_STEP2B_screen_v4.md` | orchestrator + subagents | `s1/`, `s2/`, `parked.md` | `s2b/statement/`, `s2b/task/`, `s2b/spec/`, `s2b/runs/`, `s2b/screen.md`, `s2b/screen.json` | statement writer (Fable), physical solver (`blind-gpt-sol`), spec solver (`blind-gpt-spec`) |
| 3 | `CC_STEP3_bench_v4.md` | bench agent; orchestrator for the screen of its §1.3 and the disputes of its §5.3 | `s1/`, `s2/`, `parked.md`, paper | `s3/bench_plan.md`, `s3/bench_results.md`, `s3/reductions.md`, `s3/anomalies.md`, `s3/scripts/`, `s3/data/`; disputes in `paper_disputes.json` | as in stage 2b, only for its §1.3; reviewers as in stage 2, only for its §5.3 |
| 4 | `CC_STEP4_test_v4.md` | orchestrator + subagents | `s1/`, `s2/`, `s2b/`, `s3/` | `s4/key/`, `s4/statement/`, `s4/task/`, `s4/runs/`, `s4/grading.md`, `s4/grading.json`, `s4/analysis.md`, `s4/tests.md` | statement writer (Fable), solvers (`blind-sonnet`, `blind-gpt-sol`), both without code |
| 5 | `FILTER1_OBSERVABLES_v4.md` | orchestrator | `s1/`–`s4/`, `drops.md`, `parked.md` | `<tasks_root>/filter1/<arxiv_id>.md` | — |
| 6 | `SETUP_GENERATION_v4.md` | orchestrator + subagents | filter file, `s1/`, `s3/`, `s4/task/` | `<tasks_root>/grouped/…` | auditor, reconstructions, attacker (Opus); writer, arbiter (Fable) |
| 7 | `CC_STEP7_validate_v4.md` | orchestrator + subagents | `<tasks_root>/grouped/` | `<tasks_root>/grouped/validation/…` | final solvers (`blind-gpt-sol` by default) |

Every stage after stage 2 also reads `pipe4/corrections.json` (§6.8) and `pipe4/paper_disputes.json` (§6.9). Stage order: 1, 2, 2b, 3, 4, 5, 6, 7. Stages run on batches of papers. Each stage reads only the files of earlier stages. The human may review and edit files between stages. A file edited by the human takes precedence: the orchestrator takes earlier-stage files as they are (the stale check of §2.2 only reports such edits).

In manual mode (`tier1_mode = manual`, §8) stage 4 splits into halves 4a and 4b with a human step between them (`CC_STEP4_test_v4.md` §4.3).

### 2.1. Executors

- **Orchestrator** — the main Claude Code session (Opus 5.5). Runs stages 2, 2b, 4, 5, 6 and 7 itself, and inside stage 3 the screen (`CC_STEP3_bench_v4.md` §1.3) and the disputes (§5.3 there): reconciliation, witness checks, statement checks, comparison and grading of solver answers, analysis of disagreements, literal computations, selection and stage-6 statements, disputes with the paper and the application of their outcomes (§6.9). Launches subagents, checks their outputs for completeness against the stage instruction, commits and writes reports.
- **Non-blind subagents** — `general-purpose` with model `opus`: the stage-1 executor (reads the paper) and the stage-3 bench agent. The prompt of such a subagent contains only:
  - the paths (§3);
  - the "may read" list (§6.1) verbatim, with the paths filled in;
  - the instruction to read `PIPELINE_v4.md` and the stage instruction in full and to carry out the stage accordingly;
  - for a second bench run (`CC_STEP3_bench_v4.md` §1.5), the list of Oid to compute.

  The orchestrator adds nothing of its own understanding of the model, the observables or the expected answers: the subagent takes everything from the files.
- **Blind roles** — only the roles defined in `.claude/agents/` (§5), including the roles that run on OpenAI models through Codex.
- **Human** — reviews and edits files between stages, resumes parked candidates, decides the items that reports list for the human, including disputes with the paper (§6.9); in manual mode, runs the manual solver of stage 4.

### 2.2. Paper state and next stage

- **Active candidate** — a candidate that is in neither `drops.md` nor `parked.md`.
- **Closed paper** — `<paper_root>/pipe4/CLOSED.md` exists. It has no next stage and is skipped in batches. Only early screening closes a paper (§10): when no active candidate is left. Parked candidates do not keep a paper open; `CLOSED.md` lists them. The human may reopen a paper: delete `CLOSED.md` and name the paper for reprocessing of the stage at which it was closed, or resume parked candidates (below).
- **Return of a dropped candidate without repeating work.** The human deletes `CLOSED.md`, if any, and the candidate's row in `drops.md` (and the `setup` rows of its setup's controls):
  - a candidate dropped with `OWN` (at stage 2b or 3) goes to the bench: by the ordinary stage 3 if it has not run yet (its route is in `s2/model_spec.md`), otherwise by a second bench run (`CC_STEP3_bench_v4.md` §1.5) launched by a `Candidates:` line for stage 3;
  - a candidate dropped with `EXT` at stage 4 enters stage 5 only through a `force:` line (§7): otherwise stage 5 takes only trap-candidates.
- **Candidates screened with code before principle 11.** Runs of stages 2b and 4 made before principle 11 let the solver execute code. A candidate dropped with `OWN` or `EXT` on such runs may be returned as above and screened again without code; its earlier runs stay in the register, marked `code`, and are not counted together with the new ones.
- **Resuming parked candidates.** The launch line `Candidates: <arxiv_id> <Oid>, …` (§9) names parked candidates; the stage removes their rows from `parked.md` and runs for these candidates only, appending its outputs to the stage's files:
  - `OWN-D` — stage 2b;
  - `REP`, `COST` — stage 3, as a second bench run (`CC_STEP3_bench_v4.md` §1.5); then stage 4 for the same candidates;
  - `RES` — stage 4, more runs of `blind-gpt-sol` (`CC_STEP4_test_v4.md` §7);
  - `HOLD` — stage 4, after the human has written the decision into `s4/analysis.md` (`CC_STEP4_test_v4.md` §6.1).

  A resumed candidate passes the later stages like any other. If stages 5–7 of the paper are already complete, they become incomplete again as soon as the resumed candidate becomes a trap-candidate (completion below is defined by content), and they process only what is new: existing rows, plans, task files and validation results are kept.
- Stage `N` of a paper is **complete**:
  - stages 1, 2, 2b and 3 — if `<paper_root>/pipe4/REPORT_s<N>.md` exists; for stages 2b and 3 also the commit of §4;
  - stage 4 — if `REPORT_s4.md` and the commit of §4 exist; in manual mode half 4a is complete if `REPORT_s4a.md` exists;
  - stage 5 — if `<tasks_root>/filter1/<arxiv_id>.md` exists and every trap-candidate of `s4/grading.json` and every observable named in a `force:` line has a current stage-5 verdict there (`KEEP`, `KEEP forced` or a stage-5 `DROP Xn`) — not a `PARKED` or early-screening `DROP` row left from before it was resumed;
  - stage 6 — if every observable with verdict `KEEP` or `KEEP forced` in the filter file is covered by the plan of the paper (as a representative, a rejected candidate, a reserve, or in a setup waiting for disputes, `SETUP_GENERATION_v4.md` §0) and every planned task file and every waiting setup has a status in `<tasks_root>/grouped/INDEX.md`;
  - stage 7 — if every task file of the paper in `grouped/ready/` (and in `grouped/low/` when `validate_low = on`) has a validation status in `INDEX.md`, and none of them is marked for revalidation after a correction (§6.8).

  A commit is checked with `git status -- <path>`: the stage's files are tracked and unmodified. If the report exists but the commit does not, the orchestrator commits and does not redo the stage.
- **Next stage** of an open paper — the first stage in the order of §2 that is not complete. It starts only if all earlier stages are complete. In manual mode the step after 4a is 4b; it starts only if every file listed in `s4/runs/TODO.md` is in place, otherwise the orchestrator stops and lists the missing files. Stages 5, 6 and 7 are batch stages: stage 5 starts when every open paper of the batch has completed stage 4; stage 7 — when stage 6 is complete for the batch.
- **Stale check.** Every report records a hash of the stage's inputs (§6.6). Before starting a stage, the orchestrator recomputes the input hashes of the paper's completed stages and compares them with their reports. A mismatch is not an error — human edits take precedence — but the first lines of the new report list it: `Stale: s<k> inputs changed after the stage ran: <files>`. Nothing is redone automatically.
- **Interrupted attempt** (stage outputs exist, the report does not): the stage is redone from the start and its partial outputs are overwritten. Files of earlier stages are not touched. This stage's rows in `drops.md` and `parked.md` and its disputes in `paper_disputes.json` are deleted and written again. The count of subagent failures (§6.4) starts again; an earlier failure stays in `api_errors.md`. Exception — 4b in manual mode: the human's answers in `s4/runs/` are not overwritten.
- **A completed stage** is not redone and its outputs are not overwritten, except when the launch prompt names the paper for reprocessing or resumes candidates (§9).
- **Single pass** (`stages N–M`): stages run one after another without stops or questions. The pass stops after stage `M`, on a stop condition (§6.4), when the paper is closed, or after 4a in manual mode (waiting for the human). Each stage's report is written when that stage finishes.

---

## 3. Folder layout

**Environment.**

| what | path |
|---|---|
| project root | the root folder of the working project; all paths below are relative to it |
| git repository | `work/` |
| `<runs_root>` | `work/pipe2_runs/` |
| `<paper_root>` | `<runs_root>/<arxiv_id>/` |
| paper source | `<paper_root>/src/`: the main `.tex` file, figures in `src/figure/` if present |
| `<tasks_root>` | `<runs_root>/physical_tasks_v4/`, unless the launch prompt sets another |
| `<TEMP>` (folders of blind roles) | `%TEMP%` — the temporary folder of the user running Claude Code |

Do not search the file system for the paper: it is in `<paper_root>/src/`. Outputs of this pipeline version are written only to `<paper_root>/pipe4/`, `<tasks_root>/` and the shared files `<runs_root>/SCREEN_v4.md`, `<runs_root>/SOLVER_TESTS_v4.md`. Other folders inside `<paper_root>` are not read.

```
<runs_root>/
  SCREEN_v4.md              # early-screening summary for all papers (§10)
  FORKS_v4.md               # register of inert divergence points of stage 2 (§10); append only
  SOLVER_TESTS_v4.md        # register of all solver runs of stages 2b, 4 and 7; append only
<paper_root>/
  src/                      # paper source
  pipe4/
    drops.md                # register of drops (§10)
    parked.md               # register of parked candidates (§10)
    corrections.json        # register of model corrections (§6.8)
    paper_disputes.json     # register of disputes with the paper (§6.9)
    paper_disputes.md       # generated from paper_disputes.json
    CLOSED.md               # closed paper only
    s1/   setup.md  observables.md  paper_model.md
    s2/   own_model.md  reconciliation.md  reconciliation.json  model_spec.md  decisions_order.txt  blind/  scripts/  sealed/
    s2b/  statement/  task/  spec/  runs/  screen.md  screen.json  blind/  scripts/
    s3/   bench_plan.md  bench_results.md  reductions.md  anomalies.md  scripts/  data/
    s4/   key/  statement/  task/  runs/  grading.md  grading.json  analysis.md  tests.md  blind/  scripts/
<tasks_root>/
  filter1/<arxiv_id>.md  filter1/SUMMARY.md
  grouped/plan/  grouped/ready/  grouped/low/  grouped/meta/  grouped/validation/
  grouped/INDEX.md  grouped/HUMAN_REVIEW.md
```

`arxiv_id` is written without version; `/` in old-style identifiers is replaced by `_`.

---

## 4. Commit points (git)

Before every commit the orchestrator checks the stage's outputs for completeness against the sections of the stage instruction.

- **After stage 2b** the orchestrator commits `s1/`, `s2/`, `s2b/`, `drops.md`, `parked.md`, `paper_disputes.json` and `paper_disputes.md`.
- **After stage 3** — `s3/`, `s2b/`, `drops.md`, `parked.md`, `corrections.json`, `paper_disputes.json` and `paper_disputes.md`. Stage 4 does not start before this commit.
- **At stage 4** gold may change only in a separate correction commit, when an analysis has shown a bench error (`CC_STEP4_test_v4.md` §6.3). The reason goes into the commit message and into `s4/analysis.md`.
- **After stage 4** — `s4/`, `drops.md`, `parked.md`, `corrections.json`, `paper_disputes.json` and `paper_disputes.md`.
- **When a paper is closed** the orchestrator commits all existing `pipe4/` files of the paper except reports, with the message `closed at <stage>: <arxiv_id>`.
- Files of stages 5–7, `SOLVER_TESTS_v4.md`, and `s3/`, `corrections.json`, `paper_disputes.json` and `paper_disputes.md` of papers changed at stages 5–7 (each correction also in its own commit, `SETUP_GENERATION_v4.md` §8, `CC_STEP7_validate_v4.md` §3) are committed at the end of the batch.
- A human decision written into `paper_disputes.json` (§6.9) is committed with its application, by the stage that applies it.
- Reports `REPORT_s*.md` are not committed.

**Git rules.**

- Only commands with explicit paths: `git add <path>`, `git commit -- <path>`, `git status -- <path>`. `git add -A`, `git add .` and `git commit -a` are forbidden.
- Only the folders of the current stage named above are committed.
- Do not look at git history (`git log`, `git show`, `git diff` of old commits): the stages do not need it.
- The commit message ends with the line `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

---

## 5. Blind roles: isolation

These rules hold for all stages and for all blind roles, including those that run on OpenAI models through Codex.

1. Every call of a blind role gets a new empty folder `<TEMP>/r_<8 random characters>`. The path contains no arXiv id, Oid, paper title or project name.
2. Only the role's input files go into the folder. They are mechanical copies made by a script (copy a file, delete fields, lines or sections), not retellings. Exception — files that the stage instruction tells the orchestrator to write itself (for example `decisions.md` at stage 2, `model.md` at stage 2b). Input-preparation scripts live in the stage's `scripts/`.
3. **Dropped and parked observables.** Sections of observables listed in `drops.md` or `parked.md` are removed by the script from the input of every blind role, unless the stage works on exactly those candidates (stage 2b, resumed candidates). Gaps in numbering left by this are acceptable.
4. The prompt requires:
   - work only in this folder;
   - read, list and search nothing outside it;
   - no web search;
   - write the result to `out.md`;
   - leave no background processes.
5. After the role finishes, the orchestrator:
   - moves `out.md` to the stage's `blind/` under an informative name, unless the stage instruction sets another place;
   - checks isolation from the service part of the role's transcript (§5 item 12);
   - deletes the folder.

   Stray files found in the folder go to `blind/` with the prefix `_stray_`. The folder of a role that finished without `out.md` is not deleted until stray files are checked; its content is copied to `blind/` with the prefix `_failed_`.
6. The prompt and input files of a blind role **must not contain**:
   - the arXiv id, title or authors of the paper;
   - Oid (neutral `Q1…Qn` are used instead);
   - the words "paper", "article", "letter", "manuscript", "publication", "preprint", "bench", "gold", "added" and the Russian «статья», «эталон», «стенд»;
   - marks of origin: at which stage and why a quantity was added, references to decision points, suspicious points and errors of the paper (X*, H*, Z*, P*, C*, E*), controls (K*), disputes (PD*); which branch of a decision comes from the paper;
   - the content of `drops.md`, `parked.md`, `paper_disputes.json`, stage-4 keys and stage-2b screen results.

   Exception — the stage-6 writer: by `SETUP_GENERATION_v4.md` §2 it may see the content of the paper and the bench; its input is checked only for the arXiv id and project paths.
7. **Check before launch.** The orchestrator greps all input files of the folder (case-insensitive) for the arXiv id, the words of item 6 as whole words (`\b…\b`: "particle" does not match "article"), and the labels X*, H*, Z*, P*, C*, E*, K*, PD* and Oid as whole tokens (the letter or `PD` followed by digits). Each match is reviewed: ordinary physical usage stays ("control parameter", "reference energy"), anything else is removed and the check repeated.
8. **Copy of the input.** Before launch, the input files are copied to the stage's `blind/` with the prefix `<role>_in_`, so the human can check what the blind role saw.
9. Every call is a new instance.
10. **No project context.** A blind role sees nothing about the project: no `CLAUDE.md`, no memory, no MCP instructions, no path or name of the project or the paper (including the process working folder and the launch command line). Therefore blind roles are launched **only** by `run_blind.py` per `.claude/agents/README.md`, through a neutral wrapper: a separate process whose working folder is the role's folder. Roles on OpenAI models are launched by the same command: `run_blind.py` sees `runner: codex` in the role file and runs the role through Codex (`run_codex_blind.py`), as the README describes. Blind roles are never launched with the Agent tool.
11. **Waiting.** The orchestrator waits for the role to finish by `<log>.summary.json` (the waiting procedure for long roles is in the README). Every few minutes it checks that the process is alive.
12. **Check after the run.** From `summary.json` and the transcript: the model is the one requested; the context contains no project files, project path or MCP; every file access and every shell command stays inside the role's folder. Bash of roles with code is not restricted by tool permissions, so the command check is mandatory. For Codex roles the check uses what the wrapper reports for them (the README lists the fields); if the wrapper does not report an item, the stage report says so. Codex has no separate record of file reads: they are visible only through the shell commands and the texts of the scripts the role wrote, and the Codex sandbox lets a role read the whole disk, so this check is not a formality. A violation is written to the report; if the role received information from outside its folder (files, the process list, environment variables), its result is not used and the role is run again per §6.4.

   **Solver roles without code** (principle 11; `blind-gpt-sol` unless `solver_code = on`). Codex offers its command tool to every role, and it cannot be switched off by a flag, so the rule is enforced here. The only commands allowed are reading the role's own input files, listing its folder and writing `out.md`. Any other command — running an interpreter or a script, a computation in a one-liner, creating any file other than `out.md` — makes the run void. A void run is recorded in the register with status `void: code` and is made once more with a new instance; if the second run is also void, the candidate gets no answer for that run slot, and the stage report says so.

Role definitions (model, tools, role text) live in `.claude/agents/`; `run_blind.py` takes them from there.

```
.claude/agents/blind-opus.md          tools: Read, Write        model: opus          # constructor; stage 6: auditor, reconstructions, attacker
.claude/agents/blind-fable.md         tools: Read, Write        model: fable         # reviewer (stages 2, 3); statement writers of stages 2b, 4, 6; arbiter
.claude/agents/blind-sonnet.md        tools: Read, Write        model: sonnet        # tier-1 solver (stage 4), no code
.claude/agents/blind-gpt-sol.md       Codex, no code            model: sol_model     # physical solver (stages 2b, 4, 7)
.claude/agents/blind-gpt-spec.md      Codex, code allowed       model: spec_model    # spec solver (stage 2b)
.claude/agents/blind-gpt-arbiter.md   Codex, code allowed       model: arbiter_model # reviewer (stages 2, 3)
```

The text of each file is a short description of the role and the rule "work only in the folder named in the prompt". Roles with code also have: do not look at the system process list or other processes' environment variables; stop only your own background processes, by their PIDs; use at most `max_procs` worker processes. A Codex role without code (`blind-gpt-sol`) has instead: run no commands and no code; read the input files in the folder and write the answer to `out.md` (checked per item 12). With `solver_code = on` the orchestrator uses a separate role file `blind-gpt-sol-code.md` with the rules of roles with code; the default role file is never edited for a batch. `sol_model`, `spec_model` and `arbiter_model` are parameters (§8); the role files must name the same models, by their Codex slugs. A Codex role file also has `runner: codex` and its reasoning effort (`effort: max`).

---

## 6. General rules of execution

### 6.1. What may be read (by the orchestrator and all non-blind subagents)

- `docs/PIPELINE_v4.md`, the instruction of the current stage and the sections of other instructions it explicitly refers to;
- `<paper_root>/src/`;
- `<paper_root>/pipe4/s1/` … the current stage's folder (current and earlier stages in the order of §2), `pipe4/drops.md`, `pipe4/parked.md`, `pipe4/corrections.json`, `pipe4/paper_disputes.json`, `pipe4/CLOSED.md`, reports `REPORT_s<k>.md` of earlier stages, `api_errors.md` — except `s2/sealed/` (§6.10);
- `s2/sealed/` and `pipe4/paper_disputes.md` — the orchestrator only (§6.10);
- `<runs_root>/FORKS_v4.md` — the orchestrator only, and only to append the rows of the batch's papers;
- `<runs_root>/SCREEN_v4.md` and `<runs_root>/SOLVER_TESTS_v4.md` — the orchestrator only, and only to append the rows of the batch's papers;
- at stages 5–7 — also `<tasks_root>/`;
- `.claude/agents/`;
- temporary folders created in this run;
- the service part of transcripts of this run's subagents (model, tool calls, paths, final records) — to check the model and isolation; the reasoning text is not read;
- `notes/paper_errors.md` — the orchestrator only, and only to append (see below).

Read, list and search nothing else: folders of later stages, files in `pipe4/` not named above, other folders inside `<paper_root>` (including outputs of other pipeline versions), other folders of `work/`, the rest of `notes/`, `papers_*`, other files of `docs/`.

**Web search** is not used, with one exception: the orchestrator checks witnesses of type (e) by web search — at stage 2 (`CC_STEP2_model_v4.md` §4), for disputes (§6.9) and at stage 6 (`SETUP_GENERATION_v4.md` §6). Nothing else is searched, and no role gets web access.

**Register of paper errors.** After stages 2, 3 and 4, and whenever it applies a human decision on a dispute (§6.9), the orchestrator appends to `notes/paper_errors.md` lines about errors of the paper, in the format already used in the file. The lines contain only the physical content of the error, the dispute id, its state and a link to the stage file. The state is `confirmed` only after the outcome `slip-confirmed` or a human decision for the pipeline's branch; `refuted` after `paper-upheld` or a human decision for the paper's branch; otherwise `unconfirmed`.

### 6.2. Order of work

- Ask the human nothing during a stage or a pass.
- Do not start the next stage unless asked.
- Do not change files of earlier stages, except where a stage instruction explicitly allows it:
  - stage 2 adds physical conditions to `s1/setup.md` and observables to `s1/observables.md` (`CC_STEP2_model_v4.md` §3, §5.1);
  - the first stage after stage 2 of a paper without `s2/sealed/` moves and cleans stage-2 files once (§6.10);
  - stages 4, 6 and 7 correct `s3/` in a separate commit (`CC_STEP4_test_v4.md` §6.3, `SETUP_GENERATION_v4.md` §8, `CC_STEP7_validate_v4.md` §3); stage 7 also updates the gold in the meta file of the task.
- `drops.md`, `parked.md` and `corrections.json`: each stage only appends its own entries. A stage removes a `parked.md` row only when it resumes or decides that candidate (§2.2; `CC_STEP2B_screen_v4.md` §7). Entries of `corrections.json` are never removed.
- `paper_disputes.json`: a stage appends its own disputes and changes fields of existing ones only as §6.9 allows (affected observables, runs, outcome, application). Only the human writes `human_decision`.
- All stage files, reports and texts for blind roles and solvers are written in English.
- Delete only your own temporary folders and files created in this run. The path in a delete command is full, with a check that variables are not empty.

### 6.3. Writing files, computations and processes

- Write files in parts with Write or Edit. After every write, read the file back, at least partly.
- Edits with backslashes — only through Python or Write/Edit. Not through heredoc, sed or perl.
- Python is launched without `-I`: packages are in the user site-packages. Only scripts written in this run are executed.
- **Resources.** At most `max_procs` computation processes at a time for the whole session, including subagents and solver roles working in parallel, at every stage; after a launch at least `min_free_mem_gb` of memory stays free (§8).
- **Waiting for computations.** Background computations are waited for with a waiting tool (a monitor, a blocking command with a time limit). The turn does not end in text while computations run. A service message of the environment about an unfinished submission is not a request to hand in early.
- Leave no background processes. Long computations are finished or stopped before the report.
- **Hung processes.** After each subagent and at the end of a stage, the orchestrator looks for processes whose command line contains the path `<runs_root>` (computations, `tail -f`, waiting monitors) and stops them. If stopping fails or is not allowed, the first line of the stage report is `Hung processes: <PID> <command>`, and stages with blind roles are not started until the human stops them.

### 6.4. Subagent failures

- **API error without a result**, including a safety-filter refusal: one retry with a new instance of the same agent, the same input, in a new temporary folder. A second error stops the stage and is written to the report.
- **Codex role cannot be launched** (wrapper error, no Codex access): one retry; a second failure stops the stage. At stage 4 the human may then rerun the stage with `tier1_mode = manual`; stages 2b and 7 have no manual fallback and wait.
- **Model substitution** (the subagent ran on a model other than the one requested): stop without a retry.
- **Isolation violation** (§5 item 12): the result is not used; one retry with a new instance after the cause is removed. A second violation stops the stage.
- Every failure is written to `<paper_root>/pipe4/api_errors.md`: time, stage, role, agent, model, template, error type, request ID.

### 6.5. Prompts of blind roles

Only by the templates of the instructions, with `{folder}` filled in. If a template needs an addition, the insert describes the model, the decision or the text of the problem, not the executor's line of reasoning. Not allowed: questions about what the executor considered, which assumptions it made, where it may be wrong. Allowed: "competing options", "assumptions the calculation rests on", "which assumptions the value depends on".

### 6.6. Stage report

Every stage ends with a report per the "Report" section of its instruction: for stages 1–4 and 2b — `<paper_root>/pipe4/REPORT_s<N>.md` (stage 4 in manual mode also `REPORT_s4a.md`), for stages 5–7 — `<tasks_root>/REPORT_s<N>_<YYYY-MM-DD>.md` for the whole batch. The first line after the title is `Pipeline version: v4`. Every report also contains:

- `Stale:` lines, if the check of §2.2 found any;
- `Inputs: sha256 <hash>` — computed by a script at the end of the stage over the stage's input files (column "input" of §2, `corrections.json` for stages after 2, the main `.tex` file of `src/` and the stage instruction file; Markdown and JSON files of stage folders only; folders `blind/`, `scripts/`, `data/` and the registers `drops.md`, `parked.md` excluded, since later stages append to them), with the list of files;
- `Oids:` — the candidates the stage actually processed;
- subagent models from transcripts; for stages 2b, 4 and 7 the number of solver runs per model;
- the stage's time and share of the limit (if the orchestrator has a counter; otherwise whoever ran the stage adds it);
- the commit hash, if there was a commit;
- deviations from the instructions, if any;
- rows this stage added to `drops.md` and `parked.md`, and the closing of the paper, if any;
- disputes recorded or changed at this stage, with their outcomes; human decisions applied; disputes waiting for the human (§6.9);
- the result of the search for hung processes (§6.3).

After stages 1–4, 2b, 5, 6 and 7 the orchestrator updates the paper's row in `<runs_root>/SCREEN_v4.md` (§10).

The final message briefly repeats the report.

### 6.7. Diagnostic witness

Wherever a stage decides that one branch of a modeling decision is right and the other wrong — witness checks of stage 2 (type (d)), `to-bench` items and reductions of stage 3, analyses of stages 4 and 7, witness checks and REF-SUSPECT of stage 6 — the decision rests on a **diagnostic witness** of one of these forms:

- **exact** — an identity, a proof or a rigorous bound, written out and checked symbolically by a script;
- **literal** — a literal computation of the defined object (`CC_STEP3_bench_v4.md` §2, route L) at sizes or parameters where the competing branches give values that differ by more than the numerical error.

**Claims about a limit.** A finite-system witness for a claim about a limit (thermodynamic, asymptotic, weak coupling) must also show why the separation seen at reachable sizes bears on the limit: the trend of the literal values with size, and no sign in the routes of a crossover scale beyond the reachable sizes. Without that it is at most `validated-weak` and does not decide a solver's error.

A witness that already exists (a reduction `validated` or `exact-validated` in `s3/reductions.md`, a check recorded in `reconciliation.md` or `s4/analysis.md`) may be reused, after checking that it covers the decision in question and separates exactly the two branches at stake. A computation that agrees with both branches is not a witness: the outcome is `open` (or `unresolved` at stage 3), never a confirmation.

**Scope.** A diagnostic witness decides between branches for the system as defined in `setup.md`. It does not decide whether `setup.md` defines what the paper studies, nor a question of reading — witnesses of type (a) and (e), a reading disagreement of stage 2 (`CC_STEP2_model_v4.md` §4): a literal computation implements one reading and cannot refute another. Such questions are settled per §6.9.

### 6.8. Register of model corrections — `corrections.json`

`<paper_root>/pipe4/corrections.json` holds every change to the agreed model of stage 2 made after stage 2. Stage 2 creates it empty (`{"corrections": []}`). Append only; an entry is never removed or edited.

```
{"corrections": [
  {"n": 1,
   "stage": "s2b | s3 | s4 | s5 | s6 | s7",
   "kind": "to-bench outcome | bench correction | dispute decision",
   "point": "X7 | H2 | S1.F3 | null",
   "dispute": "PD3 | null",
   "reduction": "R3 | null",
   "accepted": "the accepted branch or form, one line",
   "outcome": "own | own-lost | setup-revised | unresolved | corrected",
   "affected": ["O3", "O5"],
   "witness": "path to the reduction row or analysis"}
]}
```

Every stage after stage 2 that uses the agreed model — the spec model of stage 2b, the bench (second runs included), keys of stage 4, fork tables of stage 5, statements of stage 6 — takes `s2/model_spec.md` with the entries of `corrections.json` applied in order; a later entry overrides an earlier one for the same point or reduction. `s2/reconciliation.json` stays the record of stage 2 as it was.

An entry of kind `dispute decision` (§6.9) records a settled branch that differs from the adopted one. Its outcome is `own-lost` when the paper's branch replaces the constructor's at a decision point, `own` when the constructor's replaces the paper's, and `corrected` at a hidden point or a fork.

**A bench correction invalidates what rests on it.** When an entry of kind `bench correction` is appended (at stage 4, 6 or 7), or an entry of kind `dispute decision` that changes a computed gold, the orchestrator of that stage, for every affected observable:

- regrades its stage-4 runs (`CC_STEP4_test_v4.md` §6.3);
- for every existing stage-6 task file whose questions include it, or whose loaded forks the correction concerns: updates gold in the meta file, sets the validation status in `INDEX.md` to `REVISION (correction <n>)` and regrades the existing stage-7 runs of the task against the corrected gold. No new runs are made if the text has not changed. The next stage-7 run sets the status again from the regraded runs.

### 6.9. Disputes with the paper — `paper_disputes.json`

The paper is read (stage 1), its model rebuilt (stage 2) and the bench built (stage 3) by models of the same class as the solvers the pipeline tests. When the pipeline's model or value diverges from the paper's, the mistake may be the pipeline's: a correct simplification of the paper that was not recognized, or a special case that a specialist reads from the paper as obvious. Such a mistake is valuable — a model missed an expert reading with the paper in front of it — but only if it is recognized. Unrecognized, it puts a wrong gold under a task, and solvers that share the blind spot then confirm it.

**What is recorded.** A dispute is recorded when the pipeline does not take the paper's branch or value:

- stage 2: a point decided `own`, or `merged` with part of the paper's branch refuted; a reading disagreement (`CC_STEP2_model_v4.md` §4);
- stage 3: a `to-bench` item decided against the paper's branch; a disagreement with a result of the paper — a control, or a printed result or route P on an active candidate (`CC_STEP3_bench_v4.md` §5);
- stage 6: an arbitration that finds the paper's branch of a fork inadmissible, or a REF-SUSPECT whose alternative is the paper's branch, when no dispute covers the fork (`SETUP_GENERATION_v4.md` §6, §8).

The paper's branch is the one `s1/paper_model.md` attributes to the paper, stated or implied, including a claimed effect. A question the paper does not address gives no dispute. If the paper's text restricts its branch to a regime that excludes the setup's parameters, the dispute is recorded with outcome `out-of-regime` and is settled without the human (`CC_STEP2_model_v4.md` §4, "Paper's regime"). A divergence at a point that a dispute already covers adds its Oid to that dispute; no new dispute is made.

**Kinds.**

- `slip` — at every decision point affecting the result the bench's model and the paper's agree (status `agree`, or the paper's branch taken), and the values differ;
- `model` — they differ at a point: `X<n>` of stage 2, a hidden point `H<n>` (below) or a fork `Sk.Fn` of stage 6.

**Recomputation by the paper's method** (a `slip`, at stage 3). The paper's own model and method — its state, approximations and limits — are computed again in own code, without the paper's printed intermediate results (route P-redone, `CC_STEP3_bench_v4.md` §2). Three values are compared: printed, recomputed, bench.

- recomputed = bench ≠ printed: outcome `slip-confirmed` — a slip of the paper. The bench takes priority; no human decision is needed;
- recomputed = printed ≠ bench: the models are not equivalent. The first decision at which the two routes differ is found, as in `CC_STEP4_test_v4.md` §6.1 step 1, and recorded as a **hidden point** `H<n>` with both branches; the dispute becomes kind `model` at `H<n>`;
- recomputed equals neither, or the paper's method cannot be reproduced from its text: outcome `human`.

**Adopted branch.** Until a dispute is settled, the model uses its adopted branch: the pipeline's branch, except at a reading disagreement of stage 2, where it is the branch that `CC_STEP2_model_v4.md` §4 takes — on a question of reading the paper is the prior. Gold computed on an adopted branch is provisional.

**Arbitration.** The two reviewers of `CC_STEP2_model_v4.md` §3 — `blind-fable` and `blind-gpt-arbiter`, of different families — with template T-R and the input of §3 there: `setup.md`, a copy of `s1/setup.md`; `decisions.md`, in which each branch is the list of assumptions it makes, in random order, with no arguments, sources, values or mark of origin. Witnesses are checked per §4 there.

- At stage 2 the review of the stage is this arbitration.
- At stage 3 a hidden point is arbitrated if it is **material**: the routes of an active candidate pass through the decision, and its branches give values that differ by more than the candidate's tolerance, or the difference is unknown. All material hidden points of a paper go into one call per reviewer. A hidden point that is not material gets the outcome `not-material`.
- Other disputes are not arbitrated again: a `to-bench` item carries the review of stage 2, a fork the arbitration of stage 6.

**Outcomes.**

| outcome | condition |
|---|---|
| `slip-confirmed` | recomputation, as above |
| `paper-upheld` | both reviewers choose the paper's branch, each with an accepted witness, and the pipeline's branch does not rest on a diagnostic witness that separates the two branches (§6.7). Also: a diagnostic witness of a later stage decides for the paper's branch against an adopted pipeline branch (`CC_STEP4_test_v4.md` §6.4, `SETUP_GENERATION_v4.md` §8) |
| `not-material` | as above |
| `out-of-regime` | the paper's text restricts its branch to a regime that excludes the setup's point; the quote is verified in the main `.tex` file. The paper makes no claim there, so this is not an error of the paper and is not written to `notes/paper_errors.md` |
| `human` | anything else: both reviewers choose the pipeline's branch; they disagree; a verdict is `both-partial` or `undetermined`; a witness is not accepted; the reviewers choose the paper's branch while the pipeline's rests on a separating diagnostic witness — then the two rest on different readings of `setup.md`; or the recomputation gave no answer |

At stage 2 a point that both reviewers decide for the paper's branch is decided `paper` and gives no dispute; every stage-2 dispute therefore has the outcome `human` or `out-of-regime`.

A dispute is **settled** when its outcome is `slip-confirmed`, `paper-upheld`, `not-material` or `out-of-regime`, or when the human has written a decision.

**Human decision.** `paper_disputes.md`, generated from the JSON, gives for each dispute:

- the disputed decision in one sentence;
- the two branches as assumption lists, marked which is the paper's and which is adopted;
- the affected observables and how far apart their values are under the two branches (computed, or the sensitivity);
- each reviewer's verdict and witness, with the result of its check;
- for a `slip`: the printed, recomputed and bench values;
- whether the pipeline's branch rests on a separating diagnostic witness, and in which model it was computed (`witness_model`: the system of `setup.md`, or a reduction with its error bound). If it rests on one computed in the system of `setup.md`, the only question is whether `setup.md` defines what the paper studies;
- `paper_regime`: the quote that places the setup's point inside the paper's regime, or `unstated`;
- the values of the affected observables under both branches, taken by the generating script from `s2/sealed/values.md` (they are not in the JSON, §6.10);
- solver runs that took a branch of the dispute other than the gold's (stages 4, 7).

The human, who has the paper, writes into the dispute `human_decision: paper | pipeline` and one line of reason. Within a stage the pipeline never waits for it (§6.2); stage 6 does not start a setup resting on an unsettled dispute (gate below).

**Application.** A settled branch that differs from the adopted one — the outcome `paper-upheld`, or a human decision against the adopted branch — is applied by the orchestrator at the stage where the outcome arises; a human decision, at the start of the next stage run that includes the paper:

1. an entry in `corrections.json` (§6.8), kind `dispute decision`;
2. if gold resting on the point is already computed, a bench correction per `CC_STEP4_test_v4.md` §6.3, with the consequences of §6.8; at stage 3, a second bench run (`CC_STEP3_bench_v4.md` §1.5) instead;
3. if the paper's branch won, the pipeline's branch becomes a known wrong branch of the keys and a fork source `pd:<n>`, with the mark `pipeline-miss`: a model of the same class as the solvers took it with the paper in front of it. This is a hypothesis of difficulty, not evidence; difficulty is still tested on solvers;
4. rows of `drops.md` and `parked.md` whose basis cites the point are listed in the report with a ready line to return or resume them (§2.2). Nothing is revived automatically.

The dispute records `applied` with the stage. A human decision equal to the adopted branch is recorded as applied without a correction.

**Gate before tasks.** An observable **rests on** a dispute if its Oid is in the dispute's affected list. Stage 6 does not start a setup with a `KEEP` observable that rests on an unsettled dispute (`SETUP_GENERATION_v4.md` §0).

**Schema.** `paper_disputes.json` is authoritative; `paper_disputes.md` is generated from it by a script.

```
{"disputes": [
  {"id": "PD1",
   "stage": "s2 | s3 | s6",
   "kind": "slip | model",
   "point": "X3 | H1 | S1.F2 | null",
   "question": "one sentence",
   "paper_branch": "...", "pipeline_branch": "...",
   "adopted": "paper | pipeline",
   "pipeline_witness": "separating | none",
   "witness_model": "setup | reduced: <reduction>, bound <estimate> | null",
   "paper_regime": "excludes: <quote, line> | includes: <quote, line> | unstated | null",
   "affected": [{"oid": "O3", "difference": "strong | weak | unknown | ratio <r>"}],
   "recomputation": {"printed": "...", "recomputed": "...", "bench": "..."},
   "review": {"order": "A=pipeline, B=paper",
              "verdicts": [{"role": "blind-fable", "verdict": "A | B | both-partial | undetermined",
                            "witness": "a | b | c | d | e | null", "accepted": true, "path": "..."}]},
   "outcome": "slip-confirmed | paper-upheld | not-material | out-of-regime | human",
   "runs": [{"run_id": "...", "stage": "s4 | s7", "branch": "paper | pipeline",
             "analysis": "bench-confirmed | bench-error | open | null"}],
   "human_decision": "paper | pipeline | null",
   "human_note": "...",
   "applied": "s4 | null"}
]}
```

`null` stands for fields that do not apply. Values of candidates are not written into the JSON (§6.10): `difference` holds a sensitivity or a ratio of the branch values.

### 6.10. Sealed values

Stage 2 obtains values of candidates on the way: reviewers compute them, witness checks reproduce them. Seen by the bench agent, they would anchor the bench, and an agreement of the bench with them would then confirm nothing. They are therefore kept in `<paper_root>/pipe4/s2/sealed/` (contents per `CC_STEP2_model_v4.md` §4, "Sealed values"), and the other files of stage 2 and `paper_disputes.json` do not contain them.

- **Who reads `s2/sealed/`.** The orchestrator only, at any stage. It passes nothing from there to a subagent or a blind role (§2.1: it adds nothing of its own understanding of the expected answers). The stage-3 bench agent and all blind roles never see it.
- **Use at stage 2b.** The orchestrator may use `values.md` as an additional reference when it compares screen runs; it does not replace the spec solve.
- **Use after the bench.** After `s3/bench_results.md` is final, the orchestrator compares it with `values.md` for every candidate present in both and adds a table to the stage-3 report: Oid, sealed value and its source, gold, agreement within tolerance. A disagreement with a script-checked sealed value is listed in the report for the human; nothing is changed automatically.
- **`paper_disputes.md`** is generated by a script from `paper_disputes.json` and `values.md`, so it shows the values to the human; it is not read by the bench agent (§6.1).
- **Papers whose stage 2 ran before this rule** (no `s2/sealed/`). At the start of their next stage, before anything else, the orchestrator: moves the reviewers' outputs from `s2/blind/`, `s2/check_witnesses.log` and the witness-check scripts to `s2/sealed/`; copies `reconciliation.md` to `s2/sealed/reconciliation_orig.md`; writes `values.md`; removes values from `reconciliation.md`, `reconciliation.json`, `model_spec.md` and `paper_disputes.json` by the rules of `CC_STEP2_model_v4.md` §4 and regenerates `paper_disputes.md`; for every existing stage-2 dispute fills `witness_model` and `paper_regime`, setting the outcome `out-of-regime` where the paper's text excludes the setup's point. The stage report lists all of this; the resulting `Stale:` line for `s2` is expected.

---

## 7. Calibration mode

The launch prompt may contain the line `force: <arxiv_id> <Oid>, <Oid>`. At stage 5 the named observables get the verdict `KEEP forced` regardless of drop codes (except `X2`) and parking: the codes are recorded but not applied. At stage 6 these observables go first. A `force:` line is allowed only in prompts of stages 5 and 6.

`force:` acts only on an observable with **usable gold**: computed in `s3/bench_results.md`, class not `not-L`, confidence not `low`, and no `open` analysis outcome — for example one dropped with `EXT` or parked as `RES`. It never acts on `X2` or `HOLD`: an unreliable gold or an open question about it is resolved first (for `HOLD`, by the human's decision in `s4/analysis.md` and resuming the candidate, §2.2). An observable without usable gold cannot be forced; stage 5 lists it in its report. A candidate parked as `RES` can also reach stage 5 by becoming a trap-candidate after more runs (resumed at stage 4).

---

## 8. Parameters

| parameter | where | default |
|---|---|---|
| `tier1` — tier-1 solvers | stage 4 | Sonnet 5.5 (`blind-sonnet`) and `sol_model` (`blind-gpt-sol`), both without code |
| `solver_code` — graded solver runs may execute code (principle 11) | stages 2b, 4, 7 | `off` |
| `tier1_mode` | stage 4 | `codex`: both solvers run automatically; `manual`: the `sol_model` runs are made by the human (`CC_STEP4_test_v4.md` §4.3) |
| `tier1_sol_runs` — runs of `blind-gpt-sol` per candidate | stage 4 | 2 |
| `tier1_extra_runs` — extra runs after a single counted error | stage 4 | 2 |
| `sol_model` | stages 2b, 4, 7 | GPT 6 Sol (Codex slug `gpt-6-sol`) |
| `spec_model` | stage 2b | GPT 6.2 Astra (`gpt-6.2-astra`) |
| `arbiter_model` — the second reviewer | stages 2, 3 | GPT 6.2 Astra (`gpt-6.2-astra`) |
| `screen_sol_runs` — runs of `blind-gpt-sol` per screened candidate | stage 2b | 2 |
| `final_models` | stage 7 | `sol_model` |
| `final_runs` — runs per model and task | stage 7 | 3 |
| `final_min_errors` — runs with a counted error needed for VALIDATED | stage 7 | 2 |
| `validate_low` — also validate READY-LOW tasks | stage 7 | `off` |
| `bench_item_minutes` — estimated machine time above which the plan of one bench item (observable, `to-bench` item, reduction check) is reduced | stage 3 | 30 |
| `max_procs` — computation processes at a time per session | all stages | 6 |
| `min_free_mem_gb` — free memory after a launch | all stages | 3 |
| `K` — number of blind reconstructions | stage 6 | 3 |
| `early_exit` | stage 6 | `off` |
| `mode` | stage 6: `plan-only` / `full` | `full` |

---

## 9. Launching a stage

Everything a stage needs is set in this document and in the stage instruction. The launch prompt contains only variables. Its first line is one of:

- `Run stage <N> of pipeline v4 per docs/PIPELINE_v4.md.` — `<N>` is one of `1`, `2`, `2b`, `3`, `4`, `5`, `6`, `7`; in manual mode also `4a`, `4b`;
- `Run the next stage of pipeline v4 per docs/PIPELINE_v4.md.` — the stage is determined by §2.2;
- `Run stages <N>–<M> of pipeline v4 per docs/PIPELINE_v4.md.` — a single pass per §2.2.

The orchestrator finds the stage instruction itself from the table of §2. Then only the lines that are needed:

```
Papers: <arxiv_id>[, <arxiv_id> …]    # if none: the same as in the previous launch of this session; if there is none, ask before starting
tasks_root: <path>                    # stages 5–7 only, if not the default
Parameters: <name> = <value>          # only differences from §8
force: <arxiv_id> <Oid>, <Oid>        # stages 5–6 only, calibration only
Reprocess: <arxiv_id>                 # only if the stage output already exists
Candidates: <arxiv_id> <Oid>, <Oid>   # stages 2b, 3, 4 only: resume parked or returned candidates (§2.2)
```

If a launch prompt needs anything beyond these lines, that is a gap in the stage instruction: it is fixed in the instruction, not in the prompt.

---

## 10. Early screening and parking: summary

**Drops** (final for the run):

| where | what is checked | code | who decides | paper |
|---|---|---|---|---|
| 1 | the quantity cannot be defined correctly in physical terms | X1 | stage-1 executor | closed if no active candidate is left |
| 2 | the quantity is affected by a `setup-gap` point | X1 | orchestrator, from `reconciliation.json` | closed if neither active nor deferred candidates are left |
| 2b | a deferred candidate: no solver run shows a modeling divergence from the agreed model | OWN | orchestrator, mechanically (`CC_STEP2B_screen_v4.md` §7) | the same |
| 3 | `bench_plan.md` gives the quantity neither a literal route nor a checkable path through reductions | X2 | bench agent | closed before computing if no active candidate is left |
| 3 | a candidate deferred after the `to-bench` items: the screen shows no modeling divergence | OWN | orchestrator (`CC_STEP3_bench_v4.md` §1.3) | the same |
| 4 | no reproduced counted error on the greedy statement, also after extra runs | EXT | orchestrator, from `s4/grading.json` (`CC_STEP4_test_v4.md` §7) | the same |

Codes X1–X3 are the same as at stage 5 (`FILTER1_OBSERVABLES_v4.md` §3). Codes `OWN` and `EXT` exist only in early screening; stage 5 carries such rows into the filter file as they are.

**Parking** (not processed automatically; resumed per §2.2):

| code | where | meaning |
|---|---|---|
| `OWN-D` | 2, 3 | deferred: the blind constructor was confirmed at every affecting divergence point. Screened at stage 2b (stage-3 deferrals inside stage 3); stays parked only if the screen is undecided |
| `REP` | 3 | not computed: each of its divergence points has a representative (`CC_STEP3_bench_v4.md` §1.6) |
| `COST` | 3 | the required precision is out of reach within the reduced plan (`CC_STEP3_bench_v4.md` §1.4) |
| `RES` | 4 | reserve: exactly one counted error, not reproduced after extra runs; or two or more runs without a final answer (`CC_STEP4_test_v4.md` §7) |
| `HOLD` | 4 | analysis outcome `open`: the check is not feasible, the human decides (`CC_STEP4_test_v4.md` §6.1) |

**Controls** are dropped by early screening only with code `setup`, when their setup has neither active nor parked candidates. A control of a setup whose candidates are all parked stays, but the bench does not compute it until a candidate of the setup is resumed.

**`drops.md`** — the register of all quantities dropped early. Table:

| Oid | stage | code | basis |
|---|---|---|---|
| `O7` | `s1` / `s2` / `s2b` / `s3-plan` / `s3` / `s4` | `X1` / `X2` / `OWN` / `EXT` / `setup` | one line |

**`parked.md`** — the register of parked candidates. Table:

| Oid | stage | code | basis | resume |
|---|---|---|---|---|
| `O4` | `s2` / `s3` / `s4` | `OWN-D` / `REP` / `COST` / `RES` / `HOLD` | one line | the stage that resumes it (§2.2) |

Every later stage works only with active candidates. Stage 5 carries both registers into the filter file.

**`<runs_root>/FORKS_v4.md`** — the register of `inert` divergence points of stage 2: points where the constructor and the paper (or the constructor's alternative) differ but no observable depends on the choice. Table:

| arxiv_id | point | question | branch 1 | branch 2 | why no observable depends on it |
|---|---|---|---|---|---|

Append only. Nothing in the pipeline processes it; it is kept for building questions around divergence points later.

**`CLOSED.md`** — the stage of closing, the rule that fired, the number of candidates before and after, the list of parked candidates with codes, a link to the stage report.

**`<runs_root>/SCREEN_v4.md`** — one row per paper:

- date of stage 1; numbers of setups, candidates and controls;
- dropped at stages 1, 2b, 3 and 4 by code; parked by code;
- at stage 2 — the number of divergence points by class `own / own-lost / open / setup-revised / inert` (`CC_STEP2_model_v4.md` §4), `own` split by competitor (`paper / alt`), and the paper type (§7 there);
- at stage 2b — candidates screened, rescued, dropped, undecided;
- at stage 3 — the number of `to-bench` items by outcome `own / own-lost / unresolved`; representatives and `REP`;
- at stage 4 — for each tier-1 model: runs and `MISMATCH`; the number of trap-candidates and of `RES`;
- disputes with the paper by kind and outcome, and how many wait for the human;
- status (`open` / `closed s<N>`);
- results of stage 5 (number of `KEEP`), stage 6 (statuses of task files: READY / READY-LOW / HUMAN / DROPPED) and stage 7 (VALIDATED / VALIDATED-LOW / REVISION / NOT-TESTED);
- time and share of the weekly limit by stage.

The orchestrator updates only the rows of the batch's papers. The table shows at which stage and how much is screened out, what it costs and what the papers yield.

---

## 11. Glossary

One term per concept; instructions never use synonyms for these.

| term | meaning |
|---|---|
| paper | the source research publication of a run |
| setup (`S1`…) | a system together with a protocol (`CC_STEP1_setup_v4.md` §2) |
| observable (`O1`…) | a quantity defined in a setup; kind `candidate` or `control` |
| control | an observable whose value is printed in the paper; used to calibrate the bench, never becomes a problem |
| active candidate | a candidate in neither `drops.md` nor `parked.md` |
| parked candidate | a candidate set aside with a code in `parked.md`; not processed until resumed (§2.2) |
| own model | the model built by the blind constructor at stage 2 (`D*` decisions) |
| paper model | how the paper treats the system (`P*` decisions, `C*` claimed effects, `Z*` suspicious points) |
| decision point (`X1`…) | a question that both the own model and the paper model answer (stage 2) |
| divergence point | a decision point with status `diverge` or `one-sided` |
| sensitivity | how strongly the answer of an observable differs between the branches of a decision point: `strong` / `weak` / `none` / `unknown` (`CC_STEP2_model_v4.md` §2) |
| inert point | a divergence point that affects no observable; not reviewed, recorded in `FORKS_v4.md` (`CC_STEP2_model_v4.md` §2, §4) |
| competitor | the source of the non-own branch of a reviewed point: the paper, or an alternative of the constructor or the orchestrator when the paper is silent (`CC_STEP2_model_v4.md` §2) |
| sealed values | values of candidates obtained at stage 2, kept in `s2/sealed/` away from the bench agent (§6.10) |
| own-deferred | a candidate for which the blind constructor was confirmed at every affecting divergence point; parked with `OWN-D` and screened at stage 2b |
| screen | the stage-2b test of a deferred candidate: physical-statement runs compared with a spec solve |
| spec solve | a solve of the quantity by `blind-gpt-spec` within the agreed model, given explicitly |
| rescued | a deferred candidate returned to the active ones because a screen run showed a modeling divergence |
| bench | the stage-3 computation of gold by independent routes |
| gold | the bench value of an observable, with tolerance and class |
| reduction (`R1`…) | an analytic simplification used by the bench, checked by a literal computation or proven exactly |
| diagnostic witness | an exact proof or a literal computation that separates the two branches at stake (§6.7) |
| corrections register | `corrections.json`: later outcomes and corrections applied on top of `model_spec.md` (§6.8) |
| literal computation | computation of the defined object on a finite system or at finite parameters without analytic reductions (route L) |
| representative | the candidate the bench computes for a divergence point; the others on the same points are parked with `REP` (`CC_STEP3_bench_v4.md` §1.6) |
| key | the stage-4 file with gold and known wrong branches; never shown to any role |
| greedy statement | the stage-4 (or stage-2b) physical problem statement that keeps every definition |
| tier-1 solver | a solver of stage 4 |
| run (`run_id`) | one physical run of a solver on one text, with a unique id (UUID); reused runs keep their `run_id` |
| counted error | a run with a confirmed solver error of a modeling type (`CC_STEP4_test_v4.md` §7) |
| decision / branch | the modeling decision a solver got wrong, and the specific wrong option it took; both normalized by the orchestrator (`CC_STEP4_test_v4.md` §5) |
| reproduced fork | counted errors in two or more distinct runs that take the same wrong branch |
| expert-default-suspect | a solver's reading that the text admits literally but that goes against a standard convention a specialist would apply; counted provisionally, decided at stage 6 (`CC_STEP4_test_v4.md` §6.2) |
| trap-candidate | a candidate whose counted errors qualify per `CC_STEP4_test_v4.md` §7 |
| fork (`Sk.Fn`) | a modeling decision the solver must take when reading a physical statement (stages 5–6) |
| loaded fork | a fork that the statement does not fix and whose reference branch is justified (stage 5 §2) |
| expert default | a choice any specialist would read from the text by a convention or a standard result |
| tie-break | a fork whose branches differ only in which side of a discontinuity the protocol assigns the point to |
| dispute (`PD1`…) | a decision of the pipeline against the paper, or a disagreement with it that the pipeline cannot settle; recorded and settled per §6.9 |
| hidden point (`H1`…) | a decision point found at stage 3 by recomputation by the paper's method: the paper's route and the bench's differ there, though stage 2 found no divergence |
| recomputation by the paper's method | route P-redone: the paper's own model and method computed again in own code (`CC_STEP3_bench_v4.md` §2) |
| adopted branch | the branch the model uses at a disputed point until the dispute is settled (§6.9) |
| reading disagreement | a stage-2 point where the reviewers disagree and a witness of type (a) or (e) is given (`CC_STEP2_model_v4.md` §4) |
| pipeline miss | a branch of the pipeline refuted in favour of the paper's (§6.9); a hypothesis of difficulty, not evidence |
