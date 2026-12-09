# Blind roles: running without the project context

## Why

A blind role launched as a subagent through the `Agent` tool receives the orchestrator's session context. This was checked against transcripts on 2026-11-29: in all six runs checked, the first request to the model carried:

- the texts of `C:\tmp\CritPt\CLAUDE.md`, the root `CLAUDE.md` and `docs/CLAUDE.md` (the description of the project and of the task precedents);
- the auto-memory index `MEMORY.md`;
- the path of the orchestrator's working folder in the system prompt (`Primary working directory: …`). If the orchestrator is in a paper's folder at that moment, the path contains the paper's arXiv id.

Besides, in non-interactive mode (`claude -p`) a background subagent is cut off about 10 minutes after the orchestrator ends its turn to wait. There is no error text and no completion notification.

The agent files in this folder (`blind-opus.md`, `blind-opus-code.md`, `blind-fable.md`, `blind-sonnet.md`, `blind-sonnet5.md`, and the roles on OpenAI models `blind-gpt-sol.md`, `blind-gpt-sol-code.md`, `blind-gpt-spec.md`, `blind-gpt-arbiter.md`) remain the source of the model, the tools and the role text. For blind roles they must be run as a separate process, as described below, not through `Agent`.

## Method

```
python -I .claude/agents/run_blind.py <role> <folder> <prompt_file> <log> [effort]
```

- **`<role>`** — the name of an agent file in this folder: `blind-opus`, `blind-opus-code`, `blind-fable`, `blind-sonnet` or `blind-sonnet5`. The script takes the model, the tools and the role text from that file. Roles on OpenAI models (`blind-gpt-*`) are launched with the same command; details are in the section "Roles on OpenAI models (Codex)".
- **`<folder>`** — a new empty folder outside the project with a neutral name, `%TEMP%\r_<8 random characters>`, holding the role's input files. It becomes the process's working folder. The script refuses to run if the folder is inside the project.
- **`<prompt_file>`** — the role prompt: the stage template with the folder path filled in. It lies outside the role folder, for example in the orchestrator's scratchpad. The prompt is passed through stdin.
- **`<log>`** — the stream-json log, also outside the role folder.
- **`[effort]`** — by default the `effort` field of the role file, or `xhigh` if there is none.

The script runs `claude.exe` (the latest version from the VS Code extension; another path can be set with the variable `CLAUDE_EXE`) with these flags:

| flag | effect |
|---|---|
| `--safe-mode` | `CLAUDE.md`, skills, plugins, hooks, MCP and custom agents are not loaded; authorization and model selection work as usual |
| `--restricted` | user, project and local settings files are ignored; file tools are confined to the working folder; code-running tools are present only if named in `--tools` |
| `--strict-mcp-config` | no MCP servers |
| `--tools` from the role file | `Read,Write` or `Read,Write,Bash` |
| `--model` from the role file | `claude-opus-5-5` or `claude-fable-5-2` |
| `--permission-mode acceptEdits`, `--permission-prompts none` | writes in the working folder without prompts; Bash is allowed through `--allowedTools Bash` only for roles with Bash |
| `--thinking-display summarized` | the thinking blocks of the log carry a summary of the reasoning (in `-p` the field is empty by default). The reasoning and the usage are the same; a run that broke off without an answer can be examined from the log. The flag is not in `claude --help`; checked on 2.1.337 (2026-12-06). The summary has the field `thinking_display` |
| `--append-system-prompt` | the role text from the agent file |
| cwd = `<folder>` | the system prompt sees only the neutral path; the auto-memory directory for this path is empty |

`--bare` does not fit: it requires `ANTHROPIC_API_KEY` and does not read the subscription login (OAuth).

## Result and check

When the run ends, the script checks the role's transcript and prints a JSON as the last line. It writes the same JSON to `<log>.summary.json`, as its last action:

- `ok` — no instruction files loaded, no markers of the project context, working folder outside the project;
- `models` — the models of the responses according to the transcript (for the rule on model substitution);
- `cwd` — the working folder the model saw;
- `instruction_files`, `markers_found` — what was found, if `ok` is false;
- `transcript` — the path of the transcript: `~/.claude/projects/<working-folder key>/<session>.jsonl`, for example `C--Users-alexa-AppData-Local-Temp-r-xxxxxxxx`.

The exit code is the exit code of `claude.exe`, or 3 if the context check failed. With `ok = false` the role's result is not used; this is an isolation failure, and it is recorded in the stage report.

## Waiting for a long role

A role can run 40 minutes or longer, and a single Bash call is limited to 10 minutes. Therefore:

1. Launch `run_blind.py` with a Bash call with `run_in_background`.
2. **Do not end the turn** while the role is running: do not schedule a delayed wake-up. Wait in the foreground with repeated calls of at most 9 minutes, for example `until [ -f "<log>.summary.json" ]; do sleep 30; done` with a timeout of 540000 ms, until the file appears.
3. Read `<log>.summary.json`, check `ok` and the model, move `out.md`, delete the role folder.

## What remains in the role's context

The built-in system prompt of Claude Code, the date, the OS, the neutral path of the working folder, and the role text. The launch summary lists the built-in skills and agents, but without the `Skill` and `Agent` tools the role cannot use them.

`--restricted` does not restrict Bash commands. The ban on leaving the folder for `blind-opus-code` rests on the role text, so Bash commands are still checked against the transcript after the run.

## Probe (2026-11-29)

Three runs from temporary folders `%TEMP%\r_*` on a task unrelated to the project (adding up numbers from a file):

| role | model per transcript | tools | outcome |
|---|---|---|---|
| `blind-opus-code` | `claude-opus-5-5` | `Bash, Read, Write` | `ok`, the script was written and run in the folder, the answer is correct |
| `blind-fable` | `claude-fable-5-2` | `Read, Write` | `ok`, the answer is correct |
| `blind-opus` (final version of the script) | `claude-opus-5-5` | `Read, Write` | `ok`, the answer is correct, `summary.json` written |

According to the transcripts of all three runs, including the recorded bodies of the requests to the model:

- no `instructions` attachments;
- no text of `CLAUDE.md` or `MEMORY.md`;
- no path or name of the project;
- no MCP (`mcp_servers` is empty);
- the auto-memory directory was not created;
- the tools are exactly those declared in the role file.

Transcripts of the probes: sessions `7db8e315-4a89-4d8a-bd3d-87a2a72f90b9`, `647fd406-3778-47a1-8345-827fec573a87`, `5e98f34a-2e2f-4924-b5d1-5ec0092472eb`.

**Status:** the method is verified by the probe. It was later added to the pipeline instruction ([`PIPELINE_v4.md`](../../instructions/pipeline/PIPELINE_v4.md) §5, item 10).

# Roles on OpenAI models (Codex)

The same technique for OpenAI models through the Codex CLI (`codex exec`). The materials go to an external service, and the runs spend the human's OpenAI account limits, not Claude's limits. Therefore, outside pipeline v4, these roles are run only on the human's direct instruction.

## Pipeline roles

The roles `blind-gpt-sol`, `blind-gpt-spec` and `blind-gpt-arbiter` are launched with the same command as the others:

```
python -I .claude/agents/run_blind.py blind-gpt-sol <folder> <prompt_file> <log> [effort]
```

The header of such a role file has `runner: codex`. `run_blind.py` sees this field and hands the run over to `run_codex_blind.py`. Header fields:

| field | value |
|---|---|
| `runner` | `codex` |
| `model` | Codex model name: `gpt-6-sol` (`sol_model`) or `gpt-6.2-astra` (`spec_model`, `arbiter_model`); must match [`PIPELINE_v4.md`](../../instructions/pipeline/PIPELINE_v4.md) §8 |
| `effort` | `model_reasoning_effort`, currently `max`; an effort given on the command line overrides it |
| `sandbox` | `workspace-write`: the role writes (and, if code is allowed to it, runs code) only in its own folder |

These roles have no `tools` field: Codex has its own tool set. The role text from the file reaches the model as developer instructions (`-c developer_instructions=…`). The wrapper checks that it arrived.

**Solvers without code** ([`PIPELINE_v4.md`](../../instructions/pipeline/PIPELINE_v4.md), principle 11; since 2026-12-06). Graded solver runs go without code:

- `blind-sonnet` (Sonnet 5.5) — tools `Read, Write` only; the ban rests on the tools;
- `blind-gpt-sol` — the command tool of Codex cannot be switched off, so the ban rests on the role text and on the check after the run: `post_codex.py` (this folder) reads all tool calls in the session rollout and passes only reading the input files, listing the folder and writing `out.md`. Everything else goes to `nocode_violations` (an interpreter, a script, a computation in a command or in the JavaScript of an `exec` call, another file) or to `nocode_review` (manual review). A run with a confirmed violation is void: `void: code`, rerun with a new instance (§5 item 12);
- `blind-gpt-sol-code` — the former Sol role with code, only with `solver_code = on`; its runs are marked `code` and are not mixed with runs without code.

`post_codex.py` is the canonical copy; the orchestrator copies it into the stage's `scripts/`. The copies in `scripts/` of earlier papers do not contain the no-code check.

## One-off run without a role

```
python -I .claude/agents/run_codex_blind.py <model> <folder> <prompt_file> <log> [effort] [--sandbox read-only|workspace-write]
```

A bare model is run, without role text; the default effort is `xhigh`. The model catalogue is `~/.codex/models_cache.json`.

## Common to both methods

- **`<folder>`, `<prompt_file>`, `<log>`** — the same rules as for `run_blind.py`. `<log>` is the event stream of `codex exec --json`.
- **Output files:**
  - `<log>.last.md` — the model's last answer;
  - `<log>.stderr` — filtered stderr;
  - `<log>.summary.json` — written last and serves as the completion flag.
- The script takes the path of `codex.exe` from the npm package. Another path can be set with the variable `CODEX_EXE`.
- Waiting for a long role — as in the section "Waiting for a long role" above.

**Isolation:**
- `--ignore-user-config`: `~/.codex/config.toml` is not loaded, and with it the browser and computer-use plugins, the MCP server `node_repl` and the `notify` hook. Authorization still works.
- `--ignore-rules`.
- Web search is off: `web_search="disabled"`.
- The browser, image and memories features are off.
- `approval_policy="never"`.
- The process environment is cleaned: no `CLAUDE*` variables, no `PWD`/`OLDPWD`, and no values that mention the project.
- The working folder is neutral.
- The session is saved in `~/.codex/sessions` for auditing. It is therefore visible in the Codex history under the neutral folder name.

**Windows sandbox** — `windows.sandbox="unelevated"`. Both modes were checked on 2026-12-03 with `codex sandbox`:

| mode | write | read | numpy, scipy, sympy | network |
|---|---|---|---|---|
| `unelevated` (used) | the role folder only | the whole disk, including the project, `~/.claude` and `~/.codex` | work | DNS fails, the proxy points to a dead port, but a direct connection by IP goes through |
| `elevated` | the role folder only | the whole disk except `%APPDATA%` | **cannot be imported**: user site-packages live in `%APPDATA%` | fully closed |

`elevated` breaks roles with code and does not protect the project from reading. The network gap of `unelevated` is narrower than that of Claude roles with Bash, which have no sandbox at all. Commands that look like network access clear `ok`.

**Residual exposure** (checked after the run, not prevented):
- The role can **read the whole disk**. Codex has no separate read log: reads are visible only through the commands and the texts of the scripts the role wrote.
- Codex always offers the agent-team tools (`spawn_agent` etc.); flags do not switch them off. They come with an instruction not to spawn subagents unless asked. For Codex to launch its own subagents, the prompt has to ask for it.

**The model is checked through three channels:**
1. `requested_model` — the model from the role file or the command line.
2. `client_rollout_models` — what Codex recorded in the session log.
3. `server_echo_models` — the `model` field in the `response.created` and `response.completed` events received from the server.

The third channel comes from the websocket trace (`RUST_LOG=tungstenite::protocol=trace`). **This trace contains the authorization header with the account token.** The script therefore reads it through a pipe and never writes it to disk: tungstenite lines and anything resembling a token are dropped, and only the counter `trace_lines_dropped` remains. This trace must not be enabled bypassing the script.

**Summary fields for the check under [`PIPELINE_v4.md`](../../instructions/pipeline/PIPELINE_v4.md) §5 item 12:**
- `commands` — all tool calls, including the texts of scripts written through a patch;
- `paths_outside_folder` — absolute paths from the commands that lie outside the folder;
- `parent_paths` — paths through `..`;
- `process_queries` — process-list queries;
- `network_queries` — commands that look like network access;
- `env_queries` — environment-variable access; by itself it does not clear `ok`, because a role may set variables for its own code; the orchestrator looks at them;
- `role_text_delivered`, `agents_md_loaded`, `markers_found`, `cwd`, `rate_limits_last` — the remaining OpenAI limits.

`ok` in the summary requires all of the following at once:
- exit code 0;
- the session log was found;
- the three model channels agree;
- the role text arrived (if a role is given);
- `cwd` is the role folder;
- `AGENTS.md` was not loaded;
- no project markers;
- no paths outside the folder or through `..`;
- no process-list queries and no commands that look like network access.

## Probe (2026-12-03)

The question (asked in Russian) "how many wild strawberries grow in the sea?", effort `low`, folders `%TEMP%\r_*`:

| requested | session log | server answer | outcome |
|---|---|---|---|
| `gpt-6.2-sol` | `gpt-6.2-sol` | `gpt-6.2-sol` (4 events) | `ok`; answer "None. Wild strawberries grow on land." |
| `gpt-6-luna` | `gpt-6-luna` | `gpt-6-luna` (4 events) | `ok`; answer "Wild strawberries do not grow in the sea" |
| `gpt-6.2-sol-nonexistent` (control) | the same | — | server error "model is not supported when using Codex with a ChatGPT account", exit code 1 |

The control run shows that the model name reaches the server and an unknown name is not silently substituted. The server names the requested model in its answer. What it actually runs cannot be checked from the client side.

The model's context contained:
- the Codex base instructions;
- the list of standard OpenAI skills (imagegen, openai-docs, skill-creator etc.);
- the sandbox instructions;
- the neutral `cwd`;
- the user's time zone.

There were no traces of the project, `AGENTS.md` or MCP.

**Pipeline role.** `run_blind.py blind-gpt-sol` with effort `low` and template T-S. At that time the role and the template allowed code; this role text is now in `blind-gpt-sol-code`, and the template is T-S-code. The task was a script with numpy and sympy computing $\int_0^1 x^2e^x\,dx$.
- Outcome `ok`.
- All three model channels gave `gpt-6-sol`.
- `role_text_delivered: true`.
- Five commands, all inside the folder.
- Answer $e-2$; the numpy 2.4.3 and sympy 1.14.0 versions were printed by the script.

**Two negative results of the same probe:**
- In `elevated` mode the same role could not import numpy. The role reported this honestly in `out.md`; hence the choice of `unelevated`.
- A prompt with the path of someone else's (deleted) folder: the role tried to access it, and the summary gave `paths_outside_folder` and `ok: false`.
