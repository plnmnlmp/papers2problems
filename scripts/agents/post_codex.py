"""Check after a Codex blind role (PIPELINE_v4.md principle 11, §5 items 5 and 12; README.md, summary fields).

Canonical copy. An orchestrator copies this file into the stage's scripts/ folder; it is no longer copied from an
earlier batch's scripts (those copies lack the no-code check).

usage: python -X utf8 post_codex.py <role_folder> <log> <dest_out> <stray_prefix> [<input files>...]
                                    [--no-code | --code]

- reads <log>.summary.json and prints a compact JSON verdict: ok, the three model channels, cwd, role text,
  AGENTS.md, markers, paths outside the folder, '..' paths, process / network / env queries, number of commands,
  rate limits (primary / secondary used_percent only);
- lists commands that mention a drive root, the user profile, '..', environment or process access, for review;
- copies out.md to <dest_out>; other files of the folder go to the folder of <dest_out> as <stray_prefix><name>
  (files up to 2 MB; larger ones are only listed);
- no-code check (below).
Never reads the websocket trace; the summary holds only its line counter.

No-code check. Graded solver runs are made without code (principle 11). The check is on for the role
`blind-gpt-sol` (the summary's `role`) and with --no-code; --code turns it off (roles with code, e.g.
`blind-gpt-sol-code` with solver_code = on). It reads the tool calls in the session rollout (the summary's
`rollout`: the Codex session record, not the websocket trace), in full, not the 300-character copies of the
summary. Codex sends commands as JavaScript (`exec`: tools.exec_command({cmd: ...}), tools.apply_patch(...)) or,
in older versions, as exec_command / shell / apply_patch calls; both forms are read. Allowed:
  - commands that read an input file or out.md (Get-Content, gc, cat, type, Select-String -Path, rg on files),
    list the folder (Get-ChildItem, ls, dir, rg --files, Test-Path, Get-Item, Get-Location, pwd), or write out.md
    (Set-Content, Out-File, Add-Content, New-Item, [IO.File]::WriteAllText and the like, on out.md only);
    display-only pipe stages (Select-Object, Select-String, Out-String, Format-List / -Table, Out-Null, Sort-Object,
    Measure-Object -Line / -Word / -Character); a string literal assigned to a variable, or a string or a variable
    piped to such a writer; redirection only to out.md or $null;
  - apply_patch that adds, updates or deletes out.md and no other file;
  - write_stdin with empty input (polling), update_plan.
Output fields:
  nocode_check       true if the check was applied (false: not applied; null: rollout not found)
  nocode_violations  definite violations: an interpreter or a script, a computation in a command or in the
                     JavaScript of an `exec` call, a file other than out.md created, changed or left in the folder,
                     another tool (each: call number, reason, text)
  nocode_review      calls that are neither allowed nor definite violations, for the orchestrator to decide by hand
  nocode_ok          true if there are no violations and nothing to review
A run with a confirmed entry (a violation, or a review entry the orchestrator does not clear) is void: status
`void: code` (§5 item 12).
"""
import json
import os
import re
import shutil
import sys

DEFAULT_INPUTS = {'setup.md', 'observable.md', 'model.md', 'problem.md'}
NOCODE_ROLES = {'blind-gpt-sol'}
JSVAR = '\x00JSVAR\x00'

# ---------------------------------------------------------------- JavaScript of Codex `exec` calls


def js_string(src, i):
    """src[i] is a quote; returns (end, value, dynamic). ${...} in a template literal makes it dynamic."""
    q, j, out, dyn = src[i], i + 1, [], False
    while j < len(src):
        c = src[j]
        if c == '\\' and j + 1 < len(src):
            n = src[j + 1]
            out.append({'n': '\n', 't': '\t', 'r': '\r'}.get(n, n))
            j += 2
            continue
        if q == '`' and c == '$' and src[j + 1:j + 2] == '{':
            dyn, depth, j = True, 1, j + 2
            while j < len(src) and depth:
                depth += {'{': 1, '}': -1}.get(src[j], 0)
                j += 1
            out.append(JSVAR)
            continue
        if c == q:
            return j + 1, ''.join(out), dyn
        out.append(c)
        j += 1
    return j, ''.join(out), dyn


def js_skip(src, i):
    """Index after the string or comment starting at i, or None if none starts there."""
    if src[i] in '"\'`':
        return js_string(src, i)[0]
    if src.startswith('//', i):
        k = src.find('\n', i)
        return len(src) if k < 0 else k
    if src.startswith('/*', i):
        k = src.find('*/', i + 2)
        return len(src) if k < 0 else k + 2
    return None


def js_close(src, i):
    """src[i] is an opening bracket; index of the matching closing bracket."""
    depth, j = 0, i
    while j < len(src):
        k = js_skip(src, j)
        if k is not None:
            j = k
            continue
        if src[j] in '([{':
            depth += 1
        elif src[j] in ')]}':
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return len(src)


def js_expr(src, i, env=None):
    """Expression from i to the next top-level ',' or closing bracket: string literals joined by '+'.
    Returns (text, dynamic); a bare identifier found in env (variables assigned a value) is replaced by that value;
    other non-literal parts become JSVAR."""
    env = env or {}
    parts, dyn, j = [], False, i
    while j < len(src):
        while j < len(src) and src[j].isspace():
            j += 1
        if j >= len(src):
            break
        raw = re.compile(r'String\.raw\s*(?=`)').match(src, j)
        if raw:
            j = raw.end()
        if src[j] in '"\'`':
            j, v, d = js_string(src, j)
            parts.append(v)
            dyn = dyn or d
        else:
            k = j
            while k < len(src) and src[k] not in '+,)}]':
                if src[k] in '([{':
                    k = js_close(src, k) + 1
                    continue
                s = js_skip(src, k)
                k = s if s is not None else k + 1
            tok = src[j:k].strip()
            if tok in env:
                parts.append(env[tok][0])
                dyn = dyn or env[tok][1]
            elif tok:
                parts.append(JSVAR)
                dyn = True
            j = k
        while j < len(src) and src[j].isspace():
            j += 1
        if j < len(src) and src[j] == '+':
            j += 1
            continue
        break
    return ''.join(parts), dyn


def js_env(src):
    """{name: (text, dynamic)} for `const|let|var name = <expression>` outside strings (first assignment wins)."""
    env, j = {}, 0
    pat = re.compile(r'\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=(?!=)\s*')
    while j < len(src):
        k = js_skip(src, j)
        if k is not None:
            j = k
            continue
        m = pat.match(src, j)
        if m and (j == 0 or not (src[j - 1].isalnum() or src[j - 1] in '_$')):
            if m.group(1) not in env:
                env[m.group(1)] = js_expr(src, m.end(), env)
            j = m.end()
            continue
        j += 1
    return env


def js_key(args, key, env=None):
    """Value of `key` in an object literal (args = text between the call parentheses), or None."""
    pat = re.compile(r'["\']?%s["\']?\s*:' % re.escape(key))
    j = 0
    while j < len(args):
        m = pat.match(args, j)
        if m and (j == 0 or not (args[j - 1].isalnum() or args[j - 1] == '_')):
            return js_expr(args, m.end(), env)
        k = js_skip(args, j)
        j = k if k is not None else j + 1
    return None


def js_calls(src):
    """[(name, args_text, start, end)] for every tools.<name>(...) call, outermost first."""
    calls, j = [], 0
    pat = re.compile(r'tools\.(\w+)\s*\(')
    while j < len(src):
        k = js_skip(src, j)
        if k is not None:
            j = k
            continue
        m = pat.match(src, j)
        if m and (j == 0 or not (src[j - 1].isalnum() or src[j - 1] in '_.')):
            o = m.end() - 1
            c = js_close(src, o)
            calls.append((m.group(1), src[o + 1:c], j, c + 1))
            j = c + 1
            continue
        j += 1
    return calls


def js_rest(src, calls):
    """The JavaScript outside the tool calls, with string contents and comments removed."""
    out, j = [], 0
    for _, _, a, b in sorted(calls, key=lambda c: c[2]):
        out.append(src[j:a])
        out.append(' CALL ')
        j = b
    out.append(src[j:])
    s, res, i = ''.join(out), [], 0
    while i < len(s):
        k = js_skip(s, i)
        if k is not None:
            res.append('""' if s[i] in '"\'`' else ' ')
            i = k
            continue
        res.append(s[i])
        i += 1
    return ''.join(res)


JS_CALC = re.compile(r'\bMath\.|\*\*|\bBigInt\b|\bNumber\(|\bparse(Float|Int)\(|\d\s*[-+*/%]\s*[\d(]|'
                     r'[\w)\]]\s*[*%]=?\s*[\w(]|\bfor\s*\(\s*(let|var)?\s*\w+\s*=\s*\d|'
                     r'\b(require|import|fetch|eval|Function)\s*\(|\bprocess\.|\bfs\.')

# ---------------------------------------------------------------- PowerShell commands

PH = '\x01'
PH_ONE = re.compile(PH + r'(\d+)' + PH)


def ps_strings(cmd):
    """Replace here-strings and quoted strings by placeholders \\x01<n>\\x01; returns (text, list of contents)."""
    lits = []

    def keep(v):
        lits.append(v)
        return '%s%d%s' % (PH, len(lits) - 1, PH)
    cmd = re.sub(r"@'\r?\n.*?\r?\n'@", lambda m: keep(m.group(0)[3:-3]), cmd, flags=re.S)
    cmd = re.sub(r'@"\r?\n.*?\r?\n"@', lambda m: keep(m.group(0)[3:-3]), cmd, flags=re.S)
    out, i = [], 0
    while i < len(cmd):
        c = cmd[i]
        if c in '\'"':
            j, v = i + 1, []
            while j < len(cmd):
                if c == "'" and cmd[j] == "'" and cmd[j + 1:j + 2] == "'":
                    v.append("'")
                    j += 2
                    continue
                if c == '"' and cmd[j] == '`' and j + 1 < len(cmd):
                    v.append(cmd[j + 1])
                    j += 2
                    continue
                if cmd[j] == c:
                    break
                v.append(cmd[j])
                j += 1
            out.append(keep(''.join(v)))
            i = j + 1
            continue
        out.append(c)
        i += 1
    return ''.join(out), lits


INTERP = re.compile(r'(?i)(^|[\s;|&(])(python[\d.]*|py|pythonw|ipython|jupyter|node|deno|bun|julia|rscript|perl|ruby|'
                    r'php|java|javac|gcc|g\+\+|clang|dotnet|csc|wolframscript|maxima|octave|matlab|sage|bc|'
                    r'awk|gawk|powershell|pwsh|cmd|bash|sh|wsl|pip|conda|uv)(\.exe)?(?=$|[\s;|&)])')
SCRIPT = re.compile(r'(?i)\.(py|ipynb|js|mjs|cjs|ts|ps1|psm1|bat|cmd|sh|jl|wl|nb|cpp)\b')
EXEC = re.compile(r'(?im)\b(invoke-expression|iex|start-process|start-job|invoke-command|add-type|'
                  r'start-threadjob)\b|(^|[\s;|(])&\s*[^\s&>\d]|(^|[;|(])\s*\.\s+[^\s-]')
CALC = re.compile(r'(?i)\[(system\.)?(math|mathf|decimal|double|single|float|int\d*|uint\d*|long|bigint|'
                  r'numerics\.\w+)\]|\d\s*[-+*/%]\s*[\d(]|\$\w+\s*[-+*/%]=|-b(and|or|xor|not)\b|-sh[lr]\b|'
                  r'\bmeasure-object\b[^|;\n]*-(sum|average|maximum|minimum|standarddeviation)\b|'
                  r'\b(for|while|do|foreach)\s*\(|\bforeach-object\b|(^|[\s|])%\s*\{|\bwhere-object\b|\?\s*\{')
READ = {'get-content', 'gc', 'cat', 'type'}
LIST = {'get-childitem', 'gci', 'ls', 'dir', 'test-path', 'get-item', 'gi', 'get-location', 'gl', 'pwd',
        'resolve-path', 'rvpa'}
WRITE = {'set-content', 'sc', 'out-file', 'add-content', 'ac', 'new-item', 'ni'}
FILEOPS = {'copy-item', 'cp', 'copy', 'cpi', 'move-item', 'mv', 'move', 'mi', 'rename-item', 'ren', 'rni',
           'tee-object', 'tee', 'mkdir', 'md', 'compress-archive', 'expand-archive'}
REMOVE = {'remove-item', 'rm', 'del', 'erase', 'rmdir', 'rd', 'ri'}
FILTERS = {'select-object', 'select', 'select-string', 'sls', 'out-string', 'format-list', 'fl', 'format-table',
           'ft', 'format-wide', 'fw', 'out-null', 'sort-object', 'sort', 'out-host'}
PATH_OPTS = {'-path', '-literalpath', '-lp', '-filepath', '-pspath'}
VALUE_OPTS = {'-encoding', '-totalcount', '-head', '-first', '-tail', '-last', '-skip', '-readcount', '-delimiter',
              '-erroraction', '-ea', '-pattern', '-filter', '-include', '-exclude', '-depth', '-itemtype', '-type',
              '-value', '-inputobject', '-expandproperty', '-property', '-context', '-width', '-name',
              '-pathtype', '-g', '--glob', '-t', '--type', '--max-depth', '-e', '--regexp', '-m', '--max-count'}
ORDER = {'ok': 0, 'review': 1, 'violation': 2}


def base(p, folder):
    """Path relative to the role folder ('.\\' and the folder prefix removed), with backslashes."""
    p = p.strip().strip('"\'').replace('/', '\\')
    f = os.path.normcase(os.path.abspath(folder)) + '\\'
    if os.path.normcase(p).startswith(f):
        p = p[len(f):]
    while p.startswith('.\\'):
        p = p[2:]
    return p


def tokens(stage, lits):
    return [PH_ONE.sub(lambda m: lits[int(m.group(1))], t) for t in stage.split()]


def targets(toks):
    """Path arguments of a cmdlet: values of path options if any, else positional arguments."""
    opt, pos, i = [], [], 1
    while i < len(toks):
        tl = toks[i].lower()
        if tl in PATH_OPTS:
            if i + 1 < len(toks):
                opt += [x for x in toks[i + 1].split(',') if x]
            i += 2
        elif tl in VALUE_OPTS:
            i += 2
        elif tl.startswith('-'):
            i += 1
        else:
            pos += [x for x in toks[i].split(',') if x]
            i += 1
    return opt or pos


def classify_cmd(cmd, folder, readable):
    """('ok' | 'review' | 'violation', reason) for one command text (JSVAR marks parts built in JavaScript)."""
    dyn = JSVAR in cmd
    text, lits = ps_strings(cmd.replace(JSVAR, ' JSVAR '))
    for rx, what in ((INTERP, 'interpreter or shell'), (SCRIPT, 'script file'), (EXEC, 'execution'),
                     (CALC, 'computation in the command')):
        m = rx.search(text)
        if m:
            return 'violation', '%s: %s' % (what, m.group(0).strip())
    worst = ('ok', '')

    def worse(v):
        nonlocal worst
        if ORDER[v[0]] > ORDER[worst[0]]:
            worst = v
    for stmt in re.split(r'\r?\n|;|&&|\|\|', text):
        stmt = stmt.strip()
        if not stmt or stmt.startswith('#'):
            continue
        red = re.search(r'(\d?>>?|\*>)\s*(\S+)', stmt)
        if red:
            tgt = tokens(red.group(2), lits)[0]
            if tgt.lower() not in ('$null', 'nul', '&1', '&2') and base(tgt, folder).lower() != 'out.md':
                return 'violation', 'redirection to ' + tgt
            stmt = (stmt[:red.start()] + stmt[red.end():]).strip()
        m = re.match(r'^\$[\w:]+\s*=\s*(.*)$', stmt, re.S)
        if m:
            stmt = m.group(1).strip()
            if re.fullmatch(r'@?\(?\s*(%s\d+%s\s*,?\s*)+\)?' % (PH, PH), stmt):
                continue
        w0 = re.fullmatch(r'@?\((.*)\)', stmt, re.S)
        if w0:
            stmt = w0.group(1).strip()
        stages = [x.strip() for x in stmt.split('|')]
        for n, st in enumerate(stages):
            if not st:
                continue
            toks = tokens(st, lits)
            w = toks[0].lower()
            if n == 0 and re.fullmatch(r'%s\d+%s' % (PH, PH), st):
                continue
            if n == 0 and len(stages) > 1 and re.fullmatch(r'\$\w+', st):
                continue
            if w.startswith('$'):
                worse(('review', 'variable expression: ' + st[:80]))
                continue
            if w.startswith('[') and '::' in w:
                mm = re.match(r'(?i)\[(system\.)?io\.file\]::(\w+)', toks[0])
                names = [lits[int(k)] for k in PH_ONE.findall(st)]
                names = [x for x in names if re.fullmatch(r'\S+\.[A-Za-z0-9]{1,5}', x)]
                if mm and mm.group(2).lower().startswith(('write', 'append')) and \
                        any(base(x, folder).lower() == 'out.md' for x in names):
                    others = [x for x in names if base(x, folder).lower() != 'out.md']
                    if others:
                        worse(('review', 'writes other file: ' + others[0]))
                elif mm and mm.group(2).lower().startswith('read') and names and \
                        all(base(x, folder).lower() in readable for x in names):
                    pass
                else:
                    worse(('review', '.NET call: ' + toks[0][:60]))
                continue
            if w in READ:
                bad = [t for t in targets(toks) if base(t, folder).lower() not in readable]
                if bad:
                    worse(('review', 'reads ' + ', '.join(bad)))
                continue
            if w in ('select-string', 'sls') and n == 0:
                pi = [i for i, t in enumerate(toks) if t.lower() in ('-path', '-literalpath')]
                bad = [toks[i + 1] for i in pi if i + 1 < len(toks) and base(toks[i + 1], folder).lower() not in readable]
                if bad or not pi:
                    worse(('review', 'select-string on ' + (', '.join(bad) or 'unnamed input')))
                continue
            if w == 'rg':
                if '--files' in [t.lower() for t in toks]:
                    continue
                files = [t for t in targets(toks)[1:] if t != '.']
                bad = [t for t in files if base(t, folder).lower() not in readable]
                if bad:
                    worse(('review', 'rg on ' + ', '.join(bad)))
                continue
            if w in LIST:
                continue
            if w in WRITE:
                tg = targets(toks)[:1]
                if not tg or base(tg[0], folder).lower() != 'out.md':
                    return 'violation', 'writes ' + (tg[0] if tg else 'an unnamed file')
                continue
            if w in FILEOPS:
                return 'violation', 'file operation: ' + w
            if w in REMOVE:
                worse(('review', 'removes ' + ', '.join(targets(toks))))
                continue
            if n > 0 and w in FILTERS:
                continue
            if w == 'measure-object' and all(t.lower() in ('-line', '-word', '-character', '-ignorewhitespace')
                                             for t in toks[1:]):
                continue
            if n == 0 and w in ('write-output', 'echo') and \
                    all(re.fullmatch(r'%s\d+%s' % (PH, PH), t) for t in st.split()[1:]):
                continue
            worse(('review', 'not an allowed command: ' + st[:80]))
    if dyn and worst[0] == 'ok':
        worst = ('review', 'command built from JavaScript variables')
    return worst


def classify_patch(patch, dyn, folder):
    files = re.findall(r'(?m)^\*\*\* (?:Add|Update|Delete) File: (.+?)\s*$', patch) + \
        re.findall(r'(?m)^\*\*\* Move to: (.+?)\s*$', patch)
    bad = [f for f in files if base(f, folder).lower() != 'out.md']
    if bad:
        return 'violation', 'patch touches ' + ', '.join(bad)
    if not files:
        return 'review', 'patch without a recognised file header'
    if dyn:
        return 'review', 'patch text built in JavaScript'
    return 'ok', ''


# ---------------------------------------------------------------- rollout


def rollout_calls(path):
    """[(n, kind, name, text)] for the tool calls in a Codex rollout."""
    res, n = [], 0
    for line in open(path, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(line)
        except Exception:
            continue
        p = d.get('payload') if isinstance(d.get('payload'), dict) else {}
        if p.get('type') in ('function_call', 'custom_tool_call', 'local_shell_call'):
            n += 1
            text = p.get('arguments') or p.get('input') or json.dumps(p.get('action') or {})
            res.append((n, p.get('type'), p.get('name') or p.get('type'), str(text)))
    return res


def shell_cmd(args):
    c = args.get('cmd') or args.get('command')
    if isinstance(c, list):
        if len(c) >= 3 and re.search(r'(?i)(powershell|pwsh|bash|sh|cmd)(\.exe)?$', c[0]) and \
                c[1].lower() in ('-c', '-command', '/c', '-lc'):
            return c[-1]
        return ' '.join(c)
    return c or ''


def nocode_check(calls, folder, readable):
    viol, review = [], []

    def add(n, verdict, text):
        if verdict[0] != 'ok':
            (viol if verdict[0] == 'violation' else review).append(
                {'call': n, 'reason': verdict[1], 'text': text.replace(JSVAR, '<js>')[:300]})
    for n, kind, name, text in calls:
        if kind == 'custom_tool_call' and name == 'exec':
            js = js_calls(text)
            env = js_env(text)
            m = JS_CALC.search(js_rest(text, js))
            if m:
                add(n, ('violation', 'computation in JavaScript: ' + m.group(0).strip()), text)
            for tname, targs, _, _ in js:
                if tname == 'exec_command':
                    v = js_key(targs, 'cmd', env)
                    if v is None:
                        add(n, ('review', 'exec_command without a cmd'), targs)
                        continue
                    cmd = v[0] if (not v[1] or JSVAR in v[0]) else v[0] + JSVAR
                    add(n, classify_cmd(cmd, folder, readable), cmd)
                elif tname == 'apply_patch':
                    v = js_key(targs, 'input', env) or js_expr(targs, 0, env)
                    add(n, classify_patch(v[0], v[1], folder), v[0])
                elif tname == 'write_stdin':
                    v = js_key(targs, 'chars')
                    if v and (v[1] or v[0]):
                        add(n, ('review', 'input to a running process'), targs)
                elif tname != 'update_plan':
                    add(n, ('violation', 'tool ' + tname), targs)
            continue
        if kind == 'custom_tool_call' and name == 'apply_patch':
            add(n, classify_patch(text, False, folder), text)
            continue
        try:
            args = json.loads(text) if text.strip().startswith('{') else {}
        except Exception:
            args = {}
        if name in ('exec_command', 'shell', 'shell_command') or kind == 'local_shell_call':
            cmd = shell_cmd(args)
            add(n, classify_cmd(cmd, folder, readable), cmd)
        elif name == 'apply_patch':
            add(n, classify_patch(args.get('input') or text, False, folder), text)
        elif name == 'write_stdin':
            if args.get('chars'):
                add(n, ('review', 'input to a running process'), text)
        elif name != 'update_plan':
            add(n, ('review', 'tool ' + str(name)), text)
    return viol, review


def main():
    flags = {a for a in sys.argv[1:] if a.startswith('--')}
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    folder, logp, dest, prefix = args[:4]
    inputs = set(args[4:]) or DEFAULT_INPUTS
    s = json.load(open(logp + '.summary.json', encoding='utf-8'))
    rl = s.get('rate_limits_last') or {}
    v = {k: s.get(k) for k in ('ok', 'rc', 'role', 'requested_model', 'client_rollout_models', 'server_echo_models',
                               'model_check', 'efforts', 'cwd', 'role_text_delivered', 'agents_md_loaded',
                               'markers_found', 'paths_outside_folder', 'parent_paths', 'process_queries',
                               'network_queries', 'env_queries', 'thread_id')}
    v['n_commands'] = len(s.get('commands') or [])
    v['pct_primary'] = (rl.get('primary') or {}).get('used_percent')
    v['pct_secondary'] = (rl.get('secondary') or {}).get('used_percent')
    susp = re.compile(r'[A-Za-z]:[\\/](?!Users[\\/]alexa[\\/]AppData[\\/]Local[\\/]Temp[\\/]%s)|\.\.[\\/]|~[\\/]|'
                      r'\$env:|%%\w+%%|os\.environ|getenv|Get-Process|tasklist|Get-CimInstance|wmic|'
                      r'Get-ChildItem\s+(Env:|[A-Za-z]:\\)|\bcd\s+[\\/]|Invoke-WebRequest|curl|requests\.|urllib|socket'
                      % re.escape(os.path.basename(folder)), re.I)
    v['review'] = []
    for c in s.get('commands') or []:
        t = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
        for m in susp.finditer(t):
            a, b = max(0, m.start() - 60), min(len(t), m.end() + 60)
            v['review'].append(t[a:b].replace('\n', ' '))
    v['out_md'] = os.path.exists(os.path.join(folder, 'out.md'))
    if v['out_md']:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(os.path.join(folder, 'out.md'), dest)
    v['stray'], v['stray_big'] = [], []
    for root, dirs, files in os.walk(folder):
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, folder)
            if rel == 'out.md' or rel in inputs:
                continue
            if os.path.getsize(full) <= 2 * 1024 * 1024:
                shutil.copyfile(full, os.path.join(os.path.dirname(dest), prefix + rel.replace(os.sep, '__')))
                v['stray'].append(rel)
            else:
                v['stray_big'].append((rel, os.path.getsize(full)))
    on = '--no-code' in flags or (s.get('role') in NOCODE_ROLES and '--code' not in flags)
    v['nocode_check'] = on
    if on:
        rp = s.get('rollout')
        if not rp or not os.path.exists(rp):
            v['nocode_check'] = None
            v['nocode_violations'] = []
            v['nocode_review'] = [{'call': None, 'reason': 'rollout not found', 'text': str(rp)}]
        else:
            readable = {x.lower() for x in inputs} | {'out.md'}
            viol, rev = nocode_check(rollout_calls(rp), folder, readable)
            viol += [{'call': None, 'reason': 'file left in the folder', 'text': f}
                     for f in v['stray'] + [x for x, _ in v['stray_big']]]
            v['nocode_violations'], v['nocode_review'] = viol, rev
        v['nocode_ok'] = not v['nocode_violations'] and not v['nocode_review']
    print(json.dumps(v, ensure_ascii=False))


if __name__ == '__main__':
    main()
