# Contribution screen of pipeline v4: quantities with a contribution that has no counterpart

Instruction for the orchestrator (Claude Code, Opus 5.5). One run screens **one paper**.

The screen asks, for a paper, whether its model contains a quantity whose value is a sum of contributions (processes, channels, diagrams, sectors, branches, saddle points, states) and one of these contributions **has no counterpart in the nearest standard model**: it exists only because of a structural feature of this model, such as composite local objects, a degenerate manifold, a constraint, a second species, or a background that can take part in a process. The screen lists such quantities. It decides nothing about difficulty; it selects material for `CC_ONESTEP_v4d.md`.

From `PIPELINE_v4.md` the screen uses only §5 (blind roles: isolation), §6.4 (subagent failures) and §6.5 (prompts of blind roles).

---

## 1. Launch and paths

First line of the launch prompt: `Run the contribution screen per docs/CC_CONTRIB_screen_v4.md.` Then only:

```
Paper: <arxiv_id>
Source: <folder with the paper's main .tex file>
Observables: <path to an observables file of an earlier stage>   # optional
Parameters: <name> = <value>                                     # only differences from §6
```

Output folder `<out>` = `<runs_root>/<arxiv_id>/contrib/` (created if absent): `screen.md`, `screen.json`, `blind/`, `REPORT.md`. `<runs_root>` and `<TEMP>` as in `PIPELINE_v4.md` §3.

**What may be read.** The orchestrator reads only this instruction, the named sections of `PIPELINE_v4.md`, the folder `Source`, the file `Observables` and `<out>`. Nothing else of the paper's folders: no earlier tasks, statements, predictions, comparisons, benches, gradings, solver runs, notes or reports.

---

## 2. Inputs of the screener

The screener is a blind role and receives, made by a script:

- `paper.tex` — a copy of the main `.tex` file of `Source`;
- `quantities.md` — only if `Observables` is given: for each observable, its label replaced by a neutral `Q<k>` and its **definition** only. A script keeps the definition lines and removes every other line: values, expressions, forms of answers, confidence, methods, routes, notes, sources, statuses. If the file has no recognizable definition lines, `quantities.md` is not made and the report says so.

The leak check of `PIPELINE_v4.md` §5 item 7 applies to `quantities.md`; `paper.tex` is the paper itself.

---

## 3. The screener

Role: `screen_role` (§6) through `run_blind.py`, in a new folder per `PIPELINE_v4.md` §5 items 1–2. Prompt (filled per §6.5):

```
The folder {folder} contains paper.tex, a research paper{, and quantities.md, a list of quantities defined for the model of the paper}. Read the files in full.
Carry out the task in the section "Task" below and write the result to out.md with the Write tool, in the format of the section "Format". Check that out.md exists before you finish.
Work only in {folder}. Read, list and search nothing outside it. Do not search the web. Leave no background processes.

<the sections "Task" and "Format" of this instruction, copied verbatim>
```

### Task

Consider the model studied in the paper and quantities of that model: those of `quantities.md` if it is given, the quantities the paper computes, and quantities a specialist would naturally ask about this model (rates, lifetimes, responses, susceptibilities, thermodynamic coefficients, spectra, correlation lengths, transport coefficients, boundaries of regions). Keep a quantity only if all four answers below are positive.

1. **Standard counterpart.** Name the nearest standard model and the standard way the same quantity is computed there. List the contributions that make up the quantity in that standard computation (channels, processes, diagrams, sectors, branches, saddle points, states).
2. **Contributions in this model.** List the contributions that make up the same quantity in the model of the paper, each with the physical process or object it comes from.
3. **Contribution without counterpart.** At least one contribution of item 2 has no counterpart in item 1. State which, and which structural feature of the model creates it: composite local objects, a degenerate manifold, a constraint, a second species, a background that takes part in the process, or another feature, named. A contribution of the standard list that only changes its weight or threshold is **not** without counterpart. A contribution that appears only because a parameter of the standard model takes another value is not without counterpart either.
4. **Its share.** Estimate by how much the quantity changes when this contribution is left out, at generic parameter values, as a relative change. Keep the quantity only if the change is at least `min_share` (§6). State whether the value with the contribution left out (the **template value**) is itself a natural wrong answer: what a computation that lists only the counterparts of item 1 would give.

For each kept quantity, state also:

- whether its value is expected in closed form at generic parameters, and why;
- how it could be computed numerically directly from the model (exact diagonalization or enumeration of small systems, numerical solution of equations, direct summation of the processes from their definitions), and whether such a computation would include every contribution automatically;
- whether the paper states its value or expression (it may, the stage that follows will use only quantities it does not state; say which).

If no quantity of the model passes the four items, say so: that is a valid result.

### Format

```
## Model
<one paragraph: the model, its structural features>

## Q<k> — <name of the quantity>
- definition: <complete definition: what, in which state, which limit>
- standard counterpart: <nearest standard model; standard computation; its contributions, listed>
- contributions here: <listed, each with its process or object>
- without counterpart: <which; the structural feature that creates it>
- share: <estimated relative change when it is left out, at which parameter values; how estimated>
- template value: <is the value without it a natural wrong answer; why>
- closed form: <expected or not; why>
- direct computation: <how; does it include every contribution automatically>
- stated in the paper: <no / yes, where>

## Verdict
<SUITABLE: list of Q<k> kept | NOT SUITABLE: one paragraph why>
```

Do not state values or expressions of any quantity outside the field `share`, and there only as a relative change.

---

## 4. Orchestrator after the run

1. Check after the run per `PIPELINE_v4.md` §5 item 12. A screener that ends without `out.md` is run once more with a new instance (§6.4).
2. Copy `out.md` to `screen.md`; a script extracts `screen.json` (one object per kept quantity, one field per line of the format, plus the verdict).
3. A kept quantity with a missing field, or with values or expressions outside `share`, is marked `FORMAT` in `screen.json`; the screener is not rerun for it.
4. The paper is `SUITABLE` if at least one kept quantity has no `FORMAT` mark, `stated in the paper: no`, and a `direct computation` that includes every contribution automatically. Otherwise `NOT SUITABLE`.

---

## 5. Report — `REPORT.md`

- the verdict, and for each kept quantity one line: name, the contribution without counterpart, the structural feature, the estimated share, the marks;
- whether `quantities.md` was made, and from which file;
- the post-run check, reruns, and token use of the screener.

No commit is made unless the human asks for one.

---

## 6. Parameters

| parameter | default |
|---|---|
| `screen_role` — role of the screener | `blind-fable` |
| `min_share` — smallest relative change for a contribution to count | 0.1 |
