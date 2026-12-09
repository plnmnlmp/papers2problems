# Scripts

Helper scripts of **papers2problems**, as they were used. They are published as they are and are not maintained. Paths in their settings are relative to the folder they are run from; edit the settings at the top of each script before use. Some comments are in Russian.

Requirements: Python 3.9 or later, standard library only.

## Order of use

```
arXiv metadata snapshot
  → filter_arxiv-archive_v2.py      selection by category and date
  → abstract screening              agents, instructions/abstract_screening.md
  → download_paper_src_http.py      LaTeX sources of the selected papers
  → pipeline stages                 agents, instructions/pipeline/; blind roles launched by agents/run_blind.py
```

The metadata snapshot is the public arXiv dataset published by Cornell University on Kaggle (one JSON record per line, about 4 GB). It is not included here.

## Files

| Script | What it does | Input | Output |
|---|---|---|---|
| `filter_arxiv-archive_v2.py` | Streams the snapshot line by line and keeps papers whose first version falls within a date range and that are listed, primarily or as a cross-list, in any of the chosen categories (here dis-nn, stat-mech, str-el, supr-con of cond-mat). Marks a paper as published if it has a DOI or a journal reference; "unknown" otherwise, since these fields are often left empty. A paper in several chosen categories is written to each of their files | the snapshot | JSONL files of at most 1000 records per category and publication status, with title, abstract, authors, categories, dates, DOI, journal reference, comments, license |
| `filter_by_id.py` | Extracts the snapshot records of a given list of arXiv ids, in the order given; reports ids that are not found. Used for batches assembled by hand | the snapshot; ids pasted into the script | one JSON array |
| `download_paper_src_http.py` | Downloads the source package of each paper, one request per paper, from `export.arxiv.org`, and extracts its largest `.tex` file (with fallbacks for PDF-only, zip and single-file gzip submissions). Rate-limited: one connection, at least 3 s between requests, the interval doubled after each HTTP 429, a stop after two 403 responses in a row or five failures in a row. Resumable: papers already in the output folder are skipped, and finished files are moved in from a staging folder in one step. Writes a download log and a list of failures | a text file with one arXiv id per line | `<arxiv_id>_<original name>.tex` (or `.pdf`) per paper |

## `agents/`

Definitions of the blind roles and the scripts that launch them, with their own README. The pipeline instructions expect them in `.claude/agents/` of the project, where Claude Code looks for agent definitions: to run the pipeline, copy this folder there.

- `run_blind.py` starts a blind role as a separate Claude Code process in a neutral folder outside the project, without project instructions, memory, plugins or MCP servers, and checks the transcript afterwards for any trace of project context. Roles marked `runner: codex` are passed on to the Codex launcher in the same folder.
- `blind-*.md`: one file per role, with its model, tools and role text.

## License

MIT.
