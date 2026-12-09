# What an LLM pipeline for research-level physics problems can and cannot do

**Notes from an attempt to automate CritPt-style problem writing, September–December 2026**

> **Status.** This is a report on a finished attempt. The instructions in this repository are kept as a record of what was done. They are not maintained and are not meant as a ready-to-use tool.

## TL;DR

- I built a pipeline of LLM agents that turns published physics papers into research-level problems in the format of the CritPt benchmark.
- It produces such problems in quantity: correct, deterministic, varied, and built on real research machinery. They take frontier models tens of minutes to solve, and sometimes an agent runs out of its token budget before answering.
- What it rarely produces is what I originally set out to find: problems that the strongest models get wrong. Those came from an earlier, largely manual phase, and by December the updated version of the model they had defeated was solving most of them.
- Where wrong answers could still be provoked, the trap had to be designed in, and it came out as a single failure mode.
- Side result: the machinery that keeps reference answers correct found errors in the source papers. The error register has 77 entries in 22 papers of 40 examined; 43 of the entries are confirmed by an independent calculation.
- Nearly half of the compute cost went to the orchestrating agent re-reading its own long context.

## The short version

In autumn 2025, none of the frontier models I tried could solve some elementary textbook problems, even with code. By December 2026, the tools I had built to find what these models still get wrong had nearly stopped finding it: problems that reliably defeated GPT 6 Sol in October are solved by its December update. The same tools still turn research papers into demanding, verifiable problems; what they no longer produce is wrong answers. This is a report on them, and on a three-month attempt to automate the writing of research-level physics problems.

## 1. Background and the rules of the game

**Background.** Since 2024 I have worked, on and off, on projects built around one idea: write problems that current frontier models cannot solve. Not long ago this was easy. In autumn 2025, none of the publicly available models I tried (and I've tryed all the major models) could solve elementary problems such as a bankruptcy (estate division) problem via the nucleolus, or a continuous beam via the three-moment equation, even with code. Those gaps closed relatively fast. By early 2026 every gap I knew of was gone, and to trip a model up I had to invent settings with a non-trivial physical model. That window closed too. When I was invited to another such project in autumn 2026, a CritPt-inspired physics benchmark, I no longer expected to invent hard problems entirely on my own, and decided to build them on other people's published results. This report is about the tools I built for that, which I kept developing on my own after my part in the project ended. By early December 2026 they too had almost stopped producing problems that models fail, and I am publishing them while that still means something.

**The target.** [CritPt](https://arxiv.org/abs/2509.26574) is a benchmark of research-level physics reasoning: 71 challenges, broken down into 190 checkpoints, written by working physicists so that the answers cannot be looked up. A challenge is roughly the size of an entry-level research project and has a single machine-checkable answer: a number, a set of numbers or an expression. The paper also defines a stricter reliability metric: a problem counts as consistently solved only if at least four of five runs are correct. I used that as my bar throughout. A problem defeats a model if the model gets it wrong in at least two of five runs.

**The rules I set myself.**

- **The difficulty has to be physical.** No wording tricks that exploit a model's habits. Real CritPt problems do not rely on them, so mine should not either.
- **The answer must not be in the source paper**, neither stated nor obtainable by substitution into one of its formulas. A paper supplies verified machinery and a starting point, not the answer.
- **The reference answer is checked by an independent calculation**, not taken on trust from the paper or from a model.
- **Solver runs are blind:** a fresh, neutrally named working folder, nothing to read but the problem statement, no identifying names anywhere in paths.
- **The two sides are deliberately unequal.** The agent that builds the reference answer reads the source paper and can compute: it writes and runs a numerical bench, usually two independent ones. The solver under test sees only the problem statement, has no access to the paper, and in the final versions of the pipeline works without code. CritPt has the same asymmetry: a problem's author knows the research behind it, the model does not. The asymmetry is what makes the reference answers trustworthy. As section 5 argues, it is also the only lever a generator of the same class has for producing problems that solvers get wrong.
- **"Expert defaults" are legitimate.** A statement that is formally underdetermined but that any specialist reads one way, by convention or by a well-known result, is not an ambiguity to be fixed. A model that misses such a default has made a real error. I brought this principle from earlier benchmark QA work.

**Who did what.** Problem construction, numerical benches and reviews were done by Claude models (Opus 5.5, Fable 5.2, Sonnet 5.5) running as agents in Claude Code. Solvers were OpenAI models, mostly GPT 6 Sol, with GPT 6 Astra as the strongest reference, plus Claude models; OpenAI models were run through Codex.

## 2. The hand-made phase: it worked, and I don't know why

The first — and, perhaps surprisingly, the most productive—phase of my work was based on active interaction with Claude Opus 5.5. I selected papers from arXiv, choosing them somewhat arbitrarily based on topics I was already familiar with — specifically those that did not rely on massive-scale computations or proprietary experimental data. I would then ask the model to formulate several potential problems derived from these papers, test them, request revisions, re-test, and so on.
This process enabled me to generate three complex problems — each capable of tricking some otherwise high-performing models — within ~10 days. More importantly, it provided insight into the mechanics of a productive workflow, which I could then formalize into a set of instructions for AI agents, paving the way for the next phase of the project.

## 3. From papers to problems: the pipeline

**Why automate.** Working in a chat, I could take at most about two papers a day through the process. And if a hard problem stays hard for a couple of months, writing them one at a time does not scale. The plan was to move everything except my judgment into agents.

### Source selection

I started from all cond-mat papers first posted in 2018–2024 in four categories (dis-nn, stat-mech, str-el, supr-con): 55,636 papers. Two passes of Sonnet subagents over titles and abstracts reduced them to 819. The first pass dropped papers that cannot supply a closed-form, by-hand answer: experiments (22% of entries), results that rest on numerics (24%), AI/ML (3%), reviews and the like (9%). The second pass required a named continuous observable that the paper's analytics reaches, plus a natural variation the paper leaves open; 3.7% passed. About one paper in seventy survived, for roughly an hour of subagent time. This filter is about feasibility, not quality: nothing I tried later could tell from an abstract which of the 819 would yield a problem that models fail. The instruction is in [`instructions/abstract_screening.md`](instructions/abstract_screening.md).

### Four versions of the pipeline

1. **Bench against blind prediction.** An executor agent listed the paper's observables and computed them on a first-principles numerical bench. A separate predictor, with no access to the bench, estimated the same quantities. Problems were to be built where the two disagreed. On a batch of 14 papers this gave about 255 observables and 7 disagreements, none of them usable: they were low-confidence numerical regimes or careless slips. In retrospect, the predictor had been handed a model specification distilled from the full paper, while real solvers go wrong earlier, when they build the model.
2. **Physical statements.** So problems became physical statements rather than specifications: unambiguous but not redundant, with an ambiguity check (section 4). Quantities that can only be obtained by simulation were dropped, because what is being tested is the physical model a solver builds, not its code. One round produced 7 problems from 6 papers; blind reconstructions matched the reference on all 7.
3. **Early rejection.** To stop spending tokens on papers that would not yield a problem, I added gates between stages. On a batch of 10 random papers, the first two gates rejected nothing. A problem built directly from a specification was solved by all five OpenAI models I tried.
4. **Solvers first.** In the last version, solvers run as soon as a reference answer exists, weakest first, and the expensive refinement stages run only if some solver fails. Disagreements between the bench and the paper go to blind arbitration by a strong model: if the paper's model wins, that is a problem candidate; if neither clearly wins, it goes to a human.

## 4. What the pipeline produces

Judged by everything except "does the strongest model get it wrong", the pipeline's output is good.

- **Volume.** 194 problems from 48 papers, each with a physical statement and a reference answer, at the cost per paper given in section 8.
- **Demanding.** Working blind and without code, frontier models typically spend tens of minutes (up to 40 minutes) on a problem, and on 12 problems an agent with Opus 5.5 model ran out of its token budget before giving an answer. These are not lookup questions: a solver has to build the physical model itself and carry a derivation through several non-trivial steps.
- **Deterministic.** Every statement goes through an ambiguity check. One agent proposes alternative readings; another tests whether any of them changes the answer; readings that do are closed, unless they are expert defaults. Every reference value comes from an independent bench, usually computed by two routes, and is compared with the paper, with blind arbitration when the two disagree. Every solver error is recorded, even one that does not reproduce.
- **Research-level and meaningful.** Each problem builds on the machinery of a recent paper and asks for a meaningful quantity the paper does not state. It is neither a textbook exercise under a new name nor a puzzle built on wording.

Problems like these are useful even when models solve them: as long, machine-checkable reasoning chains for training with verifiable rewards; for comparing models by the time and tokens they need to reach a correct answer; and, with intermediate quantities taken from the bench, as step-by-step checkpoints. Much of the credit for their correctness goes to the models that write the benches. The same machinery produced the side result in section 7.

What the pipeline does not do is the subject of the next section: produce problems that the strongest models reliably get wrong as of December 2026.

## 5. Looking for problems that models get wrong

When almost every problem kept being solved, I tried a series of changes. None of them produced problems that the strong models failed:

- **Predicting a paper's potential from its abstract**, or from a digest built automatically from the full text. Checked against papers I had already labeled, both did no better than chance.
- **Citations.** The early, productive sources had been highly cited papers. On labeled papers, citation counts carried no signal.
- **A screen for "niche" papers**, run on 18 papers including known-good ones as controls. It did not separate them.
- **Mutating existing problems** with a naive "make it harder" prompt. A first trial looked promising, until a control run showed that the weaker model failed the unmutated original as well. With Fable as the mutator, 14 variants of 3 problems were all solved.
- **Taking code away from the solvers.** Strong models still solved nearly every closed-form problem by reasoning alone.
- **"The paper's apparatus plus one step":** quantities one derivation beyond the paper, on two papers that had given good problems before. GPT 6 Sol solved every candidate without code.

**The diagnosis.** A pipeline that extracts observables from a paper produces quantities that can be derived from that paper, and a model of the same class reconstructs them, however long it takes. The problems that did defeat models always came from secondary results or from quantities the paper does not contain, and those need a step that goes beyond the paper. The generator's only advantage over the solver is the asymmetry described in section 1: it has the paper and the bench, and the solver has neither. Wrong answers have to come from that asymmetry, and a pipeline that does not deliberately exploit it gets none. That the solvers succeed anyway, blind and without code, says as much about the models as about the pipeline.

**Designing it in.** So the last stage did exploit it, deliberately. It looked for a contribution that a standard template calculation leaves out, and asked for a quantity that depends on it. On the first paper it was tried on, one candidate passed the reliability bar against GPT 6 Sol without code: 3 of 5 runs correct, and both wrong runs left out the same contribution. GPT 6 Astra and Fable solved it. That problem came from the same source paper as one of my earlier hand-made problems and defeated solvers in the same way, and the stage that produced it was designed after that failure mode was already known. It is better read as a passed positive control than as evidence that the pipeline can find new traps.

So for the purpose I started with, benchmark items that frontier models reliably fail, this approach could at best produce, at a high cost per item, problems that break a mid-tier model in a way chosen in advance. That is a probe for one failure mode rather than a benchmark item. For the uses listed in section 4, the pipeline works as it is.


## 6. Side result: errors in the source papers

To build reference answers, the pipeline re-derived each paper's claims one by one and checked the important ones against an independent calculation, a bench, usually computed by two independent routes. Over 40 papers that went through this stage, 22 ended up with at least one confirmed entry in the error register. Typos that do not affect results were not recorded.

| Confirmation | Entries | Papers (by strongest confirmation) |
|---|---|---|
| Independent calculation on the bench, usually two routes | 43 | 15 |
| Reconciliation stage only: analytic, symbolic or a direct scripted calculation | 25 | 6 |
| Minor (wording, a correct value with a wrong explanation) | 2 | — |
| Suspicion only | 7 | 1 |
| **Total** | **77** | **22** |

Most of them are not typos. Of the 70 confirmed entries:

| Type | Entries |
|---|---|
| Wrong result: an exponent, a prefactor, a functional form | 35 |
| A claim stated beyond its domain of validity ("for any n", "for all γ < 1") | 12 |
| An uncontrolled approximation or a method used where it fails | 11 |
| A wrong mechanism behind a correct number | 6 |
| Internal inconsistency, e.g. a formula taken from an earlier version left commented out in the LaTeX source | 4 |
| Minor | 2 |

All 22 of these papers are published in peer-reviewed journals including PRX and PRB. Entries per paper range from 1 to 10, with a median of 3.
(it should be noted: a significant portion of what I have logged as errors are, in fact, inaccuracies rather than errors that would seriously affect the content of the article — though they are quite substantial inaccuracies, and almost certainly unintentional on the part of the authors)

**Caveats.** All checks were done by LLM agents. A bench is an independent calculation, but it is written by a model of the same class, not by a human. I verified 8 findings by hand. The papers were selected for analytic content and read claim by claim, so a high rate is expected. And I do not know the precision of the reconciliation stage: only one flagged claim is recorded as refuted on checking, and refutations were not tracked systematically. No papers are named here, because most authors have not been contacted.

**For comparison.** A recent LLM audit of 2,500 ML conference papers flagged at least one objective error in 99.2% of them, and the papers' authors confirmed 83% of the flags they reviewed (arXiv:2512.05925). On the other hand, on the SPOT benchmark of errors serious enough to prompt an erratum or retraction, no 2025 model exceeded 21% recall (arXiv:2505.11855). The difference here is that most confirmations come from an independent calculation, not from a second model reading the same text.

**A link to the main story.** The commonest kind of author error in this register is a lost contribution: a dropped channel, a missing term of the same order, an integral over half the modes, a lost or doubled factor. The one problem the pipeline produced that defeated a strong model did so through a lost contribution too. One problem is not evidence, but it suggests that authors and models lose the same things, and that this is where problems models get wrong are to be found.

## 7. What it cost

All figures are API-list-price equivalents for the Claude side; the actual runs used flat subscriptions. They are rounded to orders of magnitude, and per-stage splits are uncertain by 20–30%. Taking one paper through problem setup, model reconstruction and screening cost about $40, and about $50 with the numerical bench. The final, cheapest route cost about $33 per paper. The last six days of the project came to roughly $730, which produced exactly one problem that passed the bar.

The cost structure was more instructive than the totals. Close to half of the money went to the orchestrating agent: its 300–400k-token context was re-read on every turn, and at some stages that cost more than all blind worker roles combined. Generated tokens were about 1% of tokens processed. The OpenAI side was not priced; the most solver-heavy stage used about 40% of a five-hour Codex usage window per paper.

## 8. If I started again

- **Don't automate what you cannot specify.** The phase that produced problems models got wrong rested on ingredients I never managed to write down: my own reading, a model's taste in papers, a long shared context. Keep a human at source selection and at the step that goes beyond the paper.
- **Decide early whether you are building a measurement or a probe.** Designing a trap in works, but it yields one failure mode at a time. Say so up front, or don't do it.
- **Measure difficulty by more than pass or fail.** Time and tokens to a correct answer separate models long after pass rates stop doing so, and they are what makes solved problems useful.
- **Pin model versions, date every run, and re-measure.** A problem that "breaks model X" expires when X does.
- **Put positive controls in from day one.** Known-good papers run through every new version of the pipeline would have shown sooner that it could not reproduce its own best results.
- **Keep the orchestrator short-lived.** State already lives in files; restart the coordinating agent for each stage.
- **Treat the correctness machinery as a product.** A bench-first audit of theory papers may be worth as much as the problems it was built to support.

## 9. What is in this repository

- [`instructions/`](instructions/): the agent-facing instructions — the screening of arXiv abstracts and the final version of the pipeline — with a README on how they fit together.
- [`scripts/`](scripts/): selection of papers from the arXiv metadata, download of LaTeX sources; [`scripts/agents/`](scripts/agents/): definitions and launchers of the blind roles.
- [`results/generated_examples/`](results/generated_examples/): 25 randomly chosen problems produced by the pipeline.

Not included: the problems that defeated models (some belong to a client, the rest are unpublished), the source papers, and the per-paper error register.



## Appendix A. The problems that defeated models, briefly

Field-level descriptions only; the problems themselves are not published.

| | Field | Status | Failed by (my own runs) |
|---|---|---|---|
| 1 | Lattice statistical mechanics | delivered to a client | GPT-5.6 (2 of 2), GPT 6 Sol; GPT 6 Astra solves |
| 2 | Strongly correlated electrons | delivered to a client | GPT 6 Sol, reproducibly, with tools |
| 3 | One-dimensional spin chains, conformal field theory | delivered to a client | GPT 6 Sol, reproducibly, with tools |
| 4 | Friedel oscillations in a non-Fermi liquid (Hatsugai–Kohmoto model) | unpublished | GPT 6 Sol (October, with tools); GPT 6 Astra solves; solved by GPT 6 Sol in December |
| 5 | α² dynamo in a thin spherical shell over a conducting core | unpublished | GPT-5.6 and Fable 5.1; GPT 6 Astra solves |

## References

- CritPt: research-level physics benchmark. arXiv:[2509.26574](https://arxiv.org/abs/2509.26574).
- SPOT: a benchmark for automated verification of scientific research. arXiv:[2505.11855](https://arxiv.org/abs/2505.11855).
- To Err Is Human: systematic quantification of errors in published AI papers via LLM analysis. arXiv:[2512.05925](https://arxiv.org/abs/2512.05925).

## About

A. Yu. Gufan, former theoretical physicist (condensed matter) [LinkedIn link](https://www.linkedin.com/in/alexander-gufan-181a611/).

Written in December 2026. Model names refer to the versions available at the time of each run.
All views and work described here are my own.
Text and instructions: CC BY 4.0.