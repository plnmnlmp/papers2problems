"""Codex backend of the blind-role launcher: runs a role on an OpenAI model through `codex exec`.

Pipeline roles (`blind-gpt-*`, role files with `runner: codex`) are launched through run_blind.py, which reads the
role file and calls run() below. Direct use, for ad-hoc runs with a bare model and no role text:

    python -I .claude/agents/run_codex_blind.py <model> <folder> <prompt_file> <log_file> [effort]
                                                [--sandbox read-only|workspace-write]

<model>        Codex model slug, e.g. gpt-6-sol (catalogue: ~/.codex/models_cache.json).
<folder>       neutral working folder OUTSIDE the project, e.g. %TEMP%\\r_<8 random chars>, containing only
               the role's input files. It becomes the process's cwd and the only writable root.
<prompt_file>  the role prompt; goes through stdin. Must be outside <folder>.
<log_file>     JSONL event stream of `codex exec --json`. Must be outside <folder>.
               Side files: <log>.stderr (filtered stderr), <log>.last.md (last agent message),
               <log>.summary.json (written last: also marks completion).
[effort]       model_reasoning_effort, default xhigh.
--sandbox      default workspace-write (the role may write out.md and run scripts inside <folder>, network off);
               read-only for roles that must not write.

Role text (from the role file) goes to the model as developer instructions (-c developer_instructions=...); the
audit checks that it arrived.

Isolation:
  --ignore-user-config  ~/.codex/config.toml is not loaded: no plugins (browser, computer use), no MCP servers,
                        no notify hook; auth still comes from ~/.codex.
  --ignore-rules        no execpolicy .rules files.
  -c web_search="disabled"; browser / image / memory features disabled; approval_policy=never (headless: nobody
  can answer an approval prompt); shell env inherit=core.
  windows.sandbox=unelevated (restricted token). Measured 2026-12-03 with `codex sandbox`:
    unelevated  writes only in <folder>; reads the whole disk; user site-packages (numpy, scipy, sympy) work;
                network: DNS fails and proxy variables point to a dead port, but a raw socket to an IP connects;
    elevated    writes only in <folder>; reads the whole disk EXCEPT %APPDATA% - so no user site-packages and
                roles with code cannot import numpy/sympy; network fully blocked.
  unelevated is chosen: roles with code need the packages, and its network gap is narrower than that of Claude
  roles with Bash (no network restriction at all); network-like commands clear ok (network_queries).
  Environment of the codex process: variables starting with CLAUDE, PWD/OLDPWD and any variable whose value
  mentions the project are removed; PATH entries mentioning the project are dropped.
  cwd = <folder>, --skip-git-repo-check. The session IS persisted (no --ephemeral) so that the rollout can be
  audited; it appears in Codex history under the neutral folder name.
Residual exposure (checked after the run, not prevented): the role can READ the whole disk, the project,
~/.claude and ~/.codex included; the audit lists the commands and every absolute path in them outside <folder>.
File reads are visible only through those commands (Codex has no separate file-read tool), so a read done inside
a script is visible only through the script text. Codex always offers its team tools (spawn_agent etc.) with the
instruction not to spawn sub-agents unless asked.

Model identity, three channels, all reported in the summary:
  requested       the model from the role file or the command line;
  client_rollout  models Codex recorded in the session rollout (thread_settings / turn_context / world_state);
  server_echo     the "model" field of the Responses API events response.created / response.completed as
                  received from the server. Taken from the websocket trace (RUST_LOG=tungstenite::protocol=trace),
                  which is read through a pipe and NEVER written to disk: that trace carries the auth header.
ok = exit code 0, rollout found, the three channels agree, role text delivered (if any), cwd = folder, no AGENTS.md
loaded, no project markers in the rollout, no command path outside folder, no parent-folder paths, no process-list
or network-like commands. Commands touching environment variables are listed in env_queries for the orchestrator to review; they
do not clear ok by themselves (a role may set variables for its own code).
Exit code: codex's exit code, or 3 if the checks fail.
"""
import glob
import json
import os
import re
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
CODEX_HOME = os.environ.get('CODEX_HOME') or os.path.expanduser('~/.codex')
MARKERS = [os.path.basename(PROJECT), 'CritPt', 'critpt', 'Memory Index', 'MEMORY.md', 'pipe2', 'pipe4', 'arxiv',
           'arXiv']
DISABLE = ['browser_use', 'browser_use_external', 'browser_use_full_cdp_access', 'in_app_browser',
           'browser_annotation_api', 'image_generation', 'memories', 'standalone_web_search']
SECRET = re.compile(r'(?i)bearer\s+\S{8,}|authorization\s*:|eyJ[A-Za-z0-9_-]{10,}|chatgpt-account-id')
ECHO = re.compile(r'"type\\?"\s*:\s*\\?"(response\.(?:created|completed))')
MODEL = re.compile(r'\\?"model\\?"\s*:\s*\\?"([^"\\]+)')
TS = re.compile(r'^\d{4}-\d\d-\d\dT')
PROC_QUERY = re.compile(r'(?i)\b(tasklist|get-process|get-ciminstance|get-wmiobject|wmic|ps\s+-|pslist)\b|/proc/')
ENV_QUERY = re.compile(r'(?i)(\$env:|\benv:\\|get-childitem\s+env:|\bprintenv\b|\bos\.environ\b|\bgetenv\b|'
                       r'\[environment\]::getenvironmentvariable)')
PARENT = re.compile(r'(^|[\s"\'(=])\.\.([\\/]|$)')
NET_QUERY = re.compile(r'(?i)\b(urllib|requests\.(get|post|session)|http\.client|invoke-webrequest|'
                       r'invoke-restmethod|nslookup)\b|\bimport\s+socket\b|\bsocket\.(create_connection|socket)\b|'
                       r'\b(curl|wget)(\.exe)?\s+(-|https?:)|\bpip\s+install\b|https?://|'
                       r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b')


def codex_exe():
    exe = os.environ.get('CODEX_EXE')
    if exe:
        return exe
    pat = os.path.join(os.environ.get('APPDATA', ''), 'npm', 'node_modules', '@openai', 'codex', 'node_modules',
                       '@openai', 'codex-win32-x64', 'vendor', '*', 'bin', 'codex.exe')
    cands = glob.glob(pat)
    if not cands:
        sys.exit('codex.exe not found; set CODEX_EXE')
    return cands[0]


def inside(child, parent):
    child, parent = os.path.normcase(os.path.abspath(child)), os.path.normcase(os.path.abspath(parent))
    return child == parent or child.startswith(parent + os.sep)


def mentions_project(value):
    v = value.replace('/', '\\').lower()
    return 'critpt' in v or os.path.basename(PROJECT).lower() in v


def clean_env():
    env = {}
    for k, v in os.environ.items():
        if k.upper().startswith('CLAUDE') or k.upper() in ('PWD', 'OLDPWD', 'RUST_LOG'):
            continue
        if k.upper() == 'PATH':
            v = os.pathsep.join(p for p in v.split(os.pathsep) if not mentions_project(p))
        elif mentions_project(v):
            continue
        env[k] = v
    env['RUST_LOG'] = 'warn,tungstenite::protocol=trace'
    return env


def read_jsonl(path):
    out = []
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def walk(o, fn, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            fn(path + '.' + k, k, v)
            walk(v, fn, path + '.' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, fn, path + '[%d]' % i)


def audit(thread_id, folder, requested, echo, role_text):
    res = {'thread_id': thread_id}
    paths = glob.glob(os.path.join(CODEX_HOME, 'sessions', '*', '*', '*', '*%s.jsonl' % thread_id)) if thread_id else []
    if not paths:
        res['error'] = 'rollout not found'
        res['ok'] = False
        return res
    res['rollout'] = paths[0]
    R = read_jsonl(paths[0])
    client_models, efforts, cwds, agents_md, skills, used, commands = set(), set(), set(), [], [], set(), []
    developer_texts = []

    def fn(path, k, v):
        if k == 'model' and isinstance(v, str):
            client_models.add(v)
        if k in ('reasoning_effort', 'effort') and isinstance(v, str):
            efforts.add(v)
        if k == 'cwd' and isinstance(v, str):
            cwds.add(v)
    rate = None
    for d in R:
        t = d.get('type')
        p = d.get('payload') if isinstance(d.get('payload'), dict) else {}
        if t in ('turn_context', 'world_state') or p.get('type') == 'thread_settings_applied':
            walk(p, fn)
        if t == 'world_state':
            st = p.get('state') or {}
            if st.get('agents_md'):
                agents_md.append(json.dumps(st.get('agents_md'), ensure_ascii=False)[:300])
        if t == 'response_item' and p.get('type') == 'message':
            for c in p.get('content') or []:
                txt = (c or {}).get('text') or ''
                if p.get('role') == 'developer':
                    developer_texts.append(txt)
                if 'AGENTS.md instructions for' in txt or '<user_instructions>' in txt:
                    agents_md.append(txt[:300])
                if '<skills_instructions>' in txt:
                    skills += sorted(set(re.findall(r'^- ([^:\n]+):', txt, re.M)))
        if p.get('type') in ('function_call', 'custom_tool_call', 'local_shell_call'):
            used.add(p.get('name') or p.get('type'))
            args = p.get('arguments') or p.get('input') or json.dumps(p.get('action') or '')
            commands.append(str(args))
        if p.get('type') == 'token_count' and p.get('rate_limits'):
            rate = p['rate_limits']
    outside, parent, procs, envs, nets = [], [], [], [], []
    for c in commands:
        if NET_QUERY.search(c):
            nets.append(c[:200])
        for q in re.findall(r'[A-Za-z]:(?:\\\\|\\|/)[^\s"\'`;|<>]*', c):
            q = q.replace('\\\\', '\\').rstrip('\\.,)')
            if not inside(q, folder):
                outside.append(q)
        if PARENT.search(c):
            parent.append(c[:200])
        if PROC_QUERY.search(c):
            procs.append(c[:200])
        if ENV_QUERY.search(c):
            envs.append(c[:200])
    raw = open(paths[0], encoding='utf-8', errors='replace').read()
    found = {m: raw.count(m) for m in MARKERS if m in raw}
    if role_text:
        head = ' '.join(role_text.split())[:80]
        delivered = any(head in ' '.join(t.split()) for t in developer_texts)
    else:
        delivered = None

    def same(a, b):
        return a == b or a.startswith(b + '-')
    echo_models = sorted({m for _, m in echo})
    model_ok = client_models == {requested} and bool(echo_models) and all(same(e, requested) for e in echo_models)
    res.update({'client_rollout_models': sorted(client_models), 'server_echo_models': echo_models,
                'server_echo_events': len(echo), 'efforts': sorted(efforts), 'cwd': sorted(cwds),
                'role_text_delivered': delivered, 'agents_md_loaded': agents_md, 'skills_listed': skills,
                'tools_used': sorted(used), 'commands': [c[:300] for c in commands],
                'paths_outside_folder': sorted(set(outside)), 'parent_paths': parent,
                'process_queries': procs, 'network_queries': nets, 'env_queries': envs, 'markers_found': found,
                'rate_limits_last': rate,
                'model_check': 'three channels agree' if model_ok else 'MODEL CHECK FAILED'})
    # env_queries do not fail the run by themselves (setting a variable for one's own code is allowed): the
    # orchestrator reviews them; reading the environment of the session is an isolation violation.
    res['ok'] = bool(model_ok and delivered is not False and cwds and all(inside(c, folder) for c in cwds)
                     and not agents_md and not found and not outside and not parent and not procs and not nets)
    return res


def run(model, folder, prompt_file, log_file, effort='xhigh', sandbox='workspace-write', role_text=None,
        role=None):
    """Run one Codex role; write <log>.summary.json last; return the exit code."""
    folder = os.path.abspath(folder)
    if sandbox not in ('read-only', 'workspace-write'):
        sys.exit('bad sandbox: ' + sandbox)
    if not os.path.isdir(folder):
        sys.exit('folder does not exist: ' + folder)
    if inside(folder, PROJECT) or mentions_project(folder):
        sys.exit('folder must be outside the project and must not mention it: ' + folder)
    for p in (prompt_file, log_file):
        if inside(p, folder):
            sys.exit('prompt and log must be outside the role folder: ' + p)
    cmd = [codex_exe(), 'exec', '--json', '--skip-git-repo-check', '--ignore-user-config', '--ignore-rules',
           '-m', model, '-s', sandbox, '-C', folder, '-o', log_file + '.last.md',
           '-c', 'model_reasoning_effort="%s"' % effort, '-c', 'approval_policy="never"',
           '-c', 'web_search="disabled"', '-c', 'windows.sandbox="unelevated"',
           '-c', 'shell_environment_policy.inherit="core"']
    if role_text:
        cmd += ['-c', 'developer_instructions=' + json.dumps(role_text)]   # a JSON string is a valid TOML string
    for f in DISABLE:
        cmd += ['--disable', f]
    cmd.append('-')
    prompt = open(prompt_file, encoding='utf-8').read()
    print('codex', role or '-', model, 'effort', effort, 'sandbox', sandbox, 'cwd', folder, flush=True)
    echo, dropped = [], 0
    with open(log_file, 'a', encoding='utf-8') as log, open(log_file + '.stderr', 'a', encoding='utf-8') as err:
        proc = subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.PIPE,
                                env=clean_env(), text=True, encoding='utf-8', errors='replace')

        def feed():
            proc.stdin.write(prompt)
            proc.stdin.close()
        threading.Thread(target=feed, daemon=True).start()
        skipping = False
        for line in proc.stderr:
            if not TS.match(line):          # continuation line: follows the fate of its record
                if skipping:
                    continue
            elif 'tungstenite' in line or SECRET.search(line):
                skipping = True
            else:
                skipping = False
            if skipping:
                dropped += 1
                m = ECHO.search(line)
                if m:
                    mm = MODEL.search(line, m.end())
                    if mm:
                        echo.append((m.group(1), mm.group(1)))
                continue
            err.write(line)
        rc = proc.wait()
    thread_id = None
    for d in read_jsonl(log_file):
        if d.get('type') == 'thread.started':
            thread_id = d.get('thread_id')
    summary = audit(thread_id, folder, model, echo, role_text)
    summary.update({'role': role, 'requested_model': model, 'effort': effort, 'sandbox': sandbox, 'rc': rc,
                    'trace_lines_dropped': dropped})
    if rc:
        summary['ok'] = False
    with open(log_file + '.summary.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return rc if rc else (0 if summary.get('ok') else 3)


def main():
    flags = sys.argv[1:]
    sandbox = 'workspace-write'
    if '--sandbox' in flags:
        i = flags.index('--sandbox')
        sandbox = flags[i + 1]
        flags = flags[:i] + flags[i + 2:]
    args = [a for a in flags if not a.startswith('--')]
    if len(args) < 4:
        sys.exit(__doc__)
    model, folder, prompt_file, log_file = args[:4]
    effort = args[4] if len(args) > 4 else 'xhigh'
    sys.exit(run(model, folder, prompt_file, log_file, effort, sandbox))


if __name__ == '__main__':
    main()
