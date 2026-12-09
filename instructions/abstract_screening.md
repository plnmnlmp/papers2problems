# Abstract screening: selecting source papers from arXiv titles and abstracts

The first selection step of **papers2problems**, run in October 2026 on cond-mat papers first posted in 2018–2024. It runs before everything else: its output is the list of papers whose LaTeX sources are downloaded and taken into the pipeline. Like the other instructions here, this is a record of what was run, not a maintained tool. Translated from Russian; in the original run the free-text fields (`reason`, `number_of_what`) were written in Russian.

The screening is done by an **orchestrator** (a Claude Code session) that prepares the input, launches **subagents** (Sonnet), checks their outputs and merges them. A subagent sees one chunk of 200 papers and decides from the title, abstract, categories and arXiv comments only.

## Overview

| Step | Who | Input | Output |
|---|---|---|---|
| 0. Selection by category and date | script [`filter_arxiv-archive_v2.py`](../scripts/filter_arxiv-archive_v2.py) | arXiv metadata snapshot | JSONL files per category and publication status |
| 1. Pass 1: coarse drop | subagents, prompt P1 below | chunks of 200 papers | verdict `E` / `N` / `A` / `O` (dropped) or `KEEP` / `BORDER` (passed) |
| 2. Pass 2: tiers | subagents, prompt P2 below (KEEP) and its variant P2-BORDER | chunks of 200 papers that passed pass 1 | tier `A` / `B` / `C` |
| 3. Review of tier A | orchestrator | all tier-A records | tier A confirmed or demoted to B |
| 4. Download | script [`download_paper_src_http.py`](../scripts/download_paper_src_http.py) | list of tier-A arXiv ids | LaTeX sources |

The filter is about **feasibility**, not quality: it removes papers that cannot supply a closed-form, by-hand answer, and keeps those where a continuous observable and an open variation are visible from the abstract. It does not predict which papers will yield problems that models get wrong.

## Orchestrator procedure

### Preparing chunks

1. Merge the JSONL files of step 0 and deduplicate by arXiv id: a cross-listed paper is screened once.
2. Papers already screened in an earlier batch keep their earlier verdict and are not sent again. Papers the project has already analysed are marked `SEEN` and skipped.
3. Split the remaining records, in a fixed and reproducible order, into chunks of about 200. A chunk record holds only `arxiv_id`, `title`, `abstract`, `categories`, `comments`.

### Helper scripts

Two short scripts, given to the subagents by absolute path:

- **show** — `show <chunk> <a> <b>` prints papers `a … b−1` of a chunk: for each, `[index] arxiv_id | categories | title`, then the abstract, then `COMMENTS: …` if present. The last line is `(shown a..b−1 of N)`, so the subagent knows the size of its chunk.
- **check** — `check <chunk> <result>` verifies the result file: valid JSON on every line; a valid verdict or tier; required fields present and non-empty (for tier A, `number_of_what` must be non-empty); no missing and no extra ids. It prints the counts and `OK` or `FIX NEEDED`.

### Launching

- One subagent per chunk, with the prompt below and the placeholders `<work>` (the working folder) and `NNN` (the chunk number) filled in. At most 20 subagents at a time.
- After each subagent: run **check** yourself; also look for reasons repeated word for word within a chunk. In pass 2 some chunks had filled tiers B and C with template phrases, after which the rule "a reason of its own for every paper" was added to the prompt; a chunk with template reasons is redone.
- If a subagent wrote its result in two parts, check the alignment of ids and titles at the seam.

### Merging

- Pass 1: every record gets `p1_verdict` and `p1_reason`; records with `KEEP` or `BORDER` pass, the rest are moved to a `dropped/` folder.
- Pass 2: every record gets `p2_tier`, `p2_number_of_what`, `p2_reason`, `p2_chunk`, and `p2_tier_agent` (the subagent's tier, kept after any demotion).
- `KEEP` and `BORDER` papers go through pass 2 separately: `KEEP` with prompt P2, `BORDER` with P2-BORDER.

### Review of tier A

The orchestrator rereads every tier-A abstract and demotes to B those that fail on a closer look. A demotion appends `[demoted by the orchestrator]` to `p2_reason`; `p2_tier_agent` keeps the original tier. Reasons for demotion that came up in the run:

- **the abstract claims full generality**, so the natural variation is already closed: "for any potential", "for each l", "for arbitrary spin structure", "for all network distributions", or the answer is expressed only through a central charge or a scaling dimension;
- **dense literature around the variation**: SYK and its variants, ε- and 1/N-expansions, the large-charge expansion, defects and boundaries of O(N) models, holography, Kibble–Zurek scaling, Floquet renormalization, measurement-induced transitions;
- **the answer is not closed-form**: estimates and inequalities, self-consistent equations solved numerically, numerical points only;
- **the answer is an artifact of an approximation**: Gutzwiller, a variational ansatz, the pair approximation, the T-matrix, RPA, Schwinger bosons, heterogeneous mean field;
- **the answer reduces to a sign**;
- **low level**: a textbook model under a new name, or bookkeeping of high orders of perturbation theory;
- for `BORDER` papers in addition: the theory of machine learning and inference (perceptrons, learning dynamics, block models), social and epidemic models, results that are essentially numerical (DMRG, pCUT, QMC).

### Output

A text file with the arXiv ids of the confirmed tier A, one per line, without duplicates. It is the input of [`download_paper_src_http.py`](../scripts/download_paper_src_http.py).

## Prompt P1: pass 1, coarse drop

```
# Pass 1: coarse screening of arXiv abstracts (cond-mat)

The project builds theoretical research-level problems (CritPt-style). The answer of a future
problem is derived BY HAND in closed form (the solver does not run code); it is a number or a
set of numbers; experimental data are not allowed in a problem. Here you only need to roughly
drop the papers that are obviously unsuitable as a source.

Notation: <work> is the working folder; NNN is the number of your chunk (three digits).

Your chunk: <work>/p1/chunks/chunk_NNN.jsonl (up to 200 papers).

## Reading

Read the chunk ONLY this way, 20 papers per call (0 20, 20 40, … to the end), and read ALL
the papers:

    python -I "<work>/p1_show.py" "<work>/p1/chunks/chunk_NNN.jsonl" 0 20

The last line of the output says how many papers the chunk has. Do not read any other files;
do not use the web. Decide only from the title, the abstract, the categories and the comments.

## Verdicts

For each paper, one of the codes:

- E — experiment: the paper reports measurements or experimental data; a joint
  theory+experiment work; a theory whose purpose is to explain or fit a specific experiment
  on a specific material.
- N — load-bearing numerics: the main result is obtained numerically — DFT/ab initio, DMRG,
  QMC, ED, tensor networks, MD, Monte Carlo simulations, numerical phase diagrams, numerical
  solution of equations, Kwant/NEGF, micromagnetics. Important: a theory paper whose key number
  (a critical point, an exponent, a gap, a phase boundary) comes from DMRG/MC/ED is also N.
  If the numerics only confirm an analytic result, it is not N.
- A — AI/ML as a tool or a subject: neural networks, neural-network quantum states, ML
  classification of phases, ML potentials, training models on data. Exception: the analytic
  statistical physics of learning (replicas, cavity, DMFT for SGD, perceptron capacity and
  the like, in closed form) is NOT A; mark it BORDER with the reason "analytic theory of
  learning".
- O — other unsuitable: reviews, lectures, tutorial notes; engineering or device proposals;
  a numerical algorithm or code described for its own sake; pure quantum information without
  a physical observable of condensed matter; Comment/Reply; philosophy/history.
- KEEP — analytic theory in which the abstract shows exact or closed-form results (exact
  solutions, integrability, renormalization group with explicit exponents, field theory,
  asymptotics, exact inequalities, etc.).
- BORDER — unclear: theory with noticeable but possibly not load-bearing numerics; analytics
  without a visible numerical result; mixed cases.

Drop threshold: give E/N/A/O only if the feature is OBVIOUS from the abstract. When in doubt,
KEEP or BORDER. Do not judge whether the paper is interesting: that is the next pass.

## Writing

Write the result with the Write tool to <work>/p1/results/chunk_NNN.jsonl: exactly one JSON
line per paper of the chunk, in the order of the chunk:

    {"arxiv_id": "1801.00403", "verdict": "KEEP", "reason": "exact amplitude distributions, analytic"}

reason: at most 12 words, to the point (what exactly carries the result).

## Check

    python -I "<work>/p1_check.py" "<work>/p1/chunks/chunk_NNN.jsonl" "<work>/p1/results/chunk_NNN.jsonl"

If it is not OK, fix the file and check again. In your final reply: only one line — the chunk
number, OK and the verdict counts.
```

## Prompt P2: pass 2, tiers A/B/C

```
# Pass 2: tiers A/B/C from arXiv abstracts (cond-mat)

The project builds ORIGINAL theoretical research-level problems (CritPt-style) from papers.
A paper is a source of verified machinery and a starting point, not of the answer: we derive
the answer of the problem, and it MUST NOT be in the paper, neither stated nor obtainable by
substitution into its general formula. The solver of the problem does not run code: the answer
is derived by hand in closed form and is a number or a set of numbers with an unambiguous
normalization. A discrete label (±1, a class, a small integer, yes/no) cannot be an answer.
Experimental data are not allowed in a problem.

All papers of this chunk have already passed the coarse screening (experiment, load-bearing
numerics, AI/ML, reviews have been dropped). Your task is to sort them into tiers more
carefully.

Notation: <work> is the working folder; NNN is the number of your chunk (three digits).

## Reading

Read the chunk <work>/p2/chunks/chunk_NNN.jsonl ONLY this way, 20 papers per call (0 20,
20 40, … to the end), and read ALL the papers:

    python -X utf8 -I "<work>/p2_show.py" "<work>/p2/chunks/chunk_NNN.jsonl" 0 20

Do not truncate the output (no cut, head or shortened copies). Do not read other files; do not
use the web. Decide only from the title, the abstract, the categories and the comments.

## The mandatory question

For each paper, first ask yourself: "a number OF WHAT would our problem's answer be?" — which
continuous observable of this model (an exponent, an amplitude, a critical point, a gap, a
current, a correlation length, a coefficient, a probability, etc.) could become the answer.
Answer it about the MODEL, not about the title: a discrete headline result (a parity, a phase,
a classification) is no reason for C if a continuous parameter stands behind it; but if the
model has no continuous quantities anywhere, it is C.

## Tiers

- A — strict. Give it only if all of the following hold:
  1. you can name a specific continuous observable that, judging by the abstract, the
     analytics visibly reaches (an exact solution, integrability, asymptotics, RG with explicit
     exponents, a closed formula, an exact limit);
  2. a natural variation is visible that, judging by the abstract, the paper does not contain:
     another parameter, a neighbouring geometry, the next order, another regime, a
     generalization of the model;
  3. the abstract does NOT claim full generality of the result ("for arbitrary …", "in full
     generality", "for all …"); otherwise the variations are already closed;
  4. the model does not look like a textbook problem under a new name (then the variations
     have most likely been done long ago).
  Count as a plus (not required): the authors themselves say that they cannot do some case or
  leave it open; the result is counterintuitive; the answer is assembled from contributions of
  different places or regimes; the leading contribution cancels by symmetry; different
  standard approximations give different answers.
  The expected share of A is about 10–15% of a chunk. If you get noticeably more, you are
  giving A too softly.
- B — reserve: there are analytics, but the observable is vague or not named; or the numerics
  are noticeable; or the topic looks densely studied; or the abstract claims a general result;
  or a formalism without an explicit number.
- C — on careful reading unsuitable: no continuous observable anywhere (only phases,
  classification, existence, a qualitative picture); the result is essentially numerical or
  experimental (an error of the coarse screening); pure mathematics without a physical
  observable; a methods paper.

## Writing

Write the result with the Write tool to <work>/p2/results/chunk_NNN.jsonl: exactly one JSON
line per paper, in the order of the chunk, in a single Write call:

    {"arxiv_id": "0000.00000", "tier": "A", "number_of_what": "amplitude of the leading correction to the current in model X at finite ring width", "reason": "exact solution for infinite width; finite width not done"}

- number_of_what: specific, at most 15 words; required for A, for B if you can name it, for C
  an empty string.
- reason: at most 15 words: why this tier (for A, which variation is open). A reason of its
  own for EVERY paper, including B and C; identical template phrases per tier are not
  allowed: tier B is re-checked by them later.

## Check

    python -X utf8 -I "<work>/p2_check.py" "<work>/p2/chunks/chunk_NNN.jsonl" "<work>/p2/results/chunk_NNN.jsonl"

If it is not OK, fix it and check again. In your final reply: one line — the chunk number, OK
and the counts of A/B/C.
```

### Variant P2-BORDER

For papers marked `BORDER` in pass 1, the same prompt with two changes (and the folder `p2b/` instead of `p2/`):

1. After "All papers of this chunk have already passed the coarse screening (…)" the paragraph continues:

   ```
   but were marked BORDER in it: borderline — there seem to be analytics, but with a doubt
   (noticeable numerics, a qualitative or phenomenological theory, an analytic theory of
   learning, a result that looks discrete). Your task is to sort them into tiers more
   carefully. The borderline status is no reason either to soften or to tighten the criteria:
   judge every abstract by the same rules.
   ```

2. The expected share of A is "about 5–10% of a chunk (borderline papers reach a closed-form answer less often)" instead of 10–15%.

## The run of October 2026

Four cond-mat categories (dis-nn, stat-mech, str-el, supr-con), first versions posted 2018–2024.

| Step | Papers | Result |
|---|---|---|
| Selection by category and date | 55,636 unique (65,064 records with cross-lists) | — |
| Pass 1, by record | 65,064 | `KEEP` 14,589 · `BORDER` 12,813 · dropped: `E` 14,113, `N` 15,301, `A` 2,079, `O` 5,679 · `SEEN` 490 |
| Pass 2, `KEEP` | 11,018 unique | subagents: A 809; after review: **A 593**, B 6,382, C 4,043 |
| Pass 2, `BORDER` | 10,968 unique | subagents: A 360; after review: **A 226**, B 4,481, C 6,261 |
| **Total** | 21,986 in pass 2 | **A 819** (3.7%), B 10,863, C 10,304 |

Notes on the run:

- 1,921 `KEEP` papers already had a tier from an earlier batch and were not re-screened; they are not among the 819.
- The orchestrator's review demoted 27% of the subagents' tier A among `KEEP` papers and 37% among `BORDER` papers.
- Tokens: about 40 M in pass 1, about 17 M in pass 2, about 0.5 M for the orchestrator's review of tier A.
- Neither pass, nor anything tried later on abstracts or automatically built digests, could tell which of the 819 papers would yield a problem that models fail (main [README](../README.md), section 5).
