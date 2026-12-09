"""Run a blind role as a separate Claude Code process, without project context.

Usage:
    python -I .claude/agents/run_blind.py <role> <folder> <prompt_file> <log_file> [effort]

<role>         name of an agent file next to this script: blind-opus, blind-opus-code, blind-fable,
               blind-sonnet, blind-sonnet5, or a Codex
               role blind-gpt-sol, blind-gpt-sol-code, blind-gpt-spec, blind-gpt-arbiter. Model, tools and the role text are taken
               from that file. A file with `runner: codex` is run on an OpenAI model through
               run_codex_blind.py (its docstring lists the flags, the checks and the summary fields); `effort`
               and `sandbox` may be set in the file, the command-line effort overrides the file.
<folder>       neutral working folder OUTSIDE the project, e.g. %TEMP%\\r_<8 random chars>,
               containing only the role's input files. It becomes the process's cwd.
<prompt_file>  the role prompt (template with {folder} substituted). Must be outside <folder>.
<log_file>     stream-json log of the run. Must be outside <folder>.
[effort]       effort level; default: `effort` of the role file, else xhigh.

The process is started with --safe-mode (no CLAUDE.md, skills, plugins, hooks, MCP, custom agents),
--restricted (user/project/local settings ignored, file tools confined to the cwd, code tools only if
named), --strict-mcp-config (no MCP servers), --thinking-display summarized (see THINKING_DISPLAY) and cwd = <folder> (so the system prompt shows only the
neutral path and the auto-memory directory is empty). The prompt goes through stdin.

After the run the transcript is checked and a JSON summary is printed (last line of stdout) and
written to <log_file>.summary.json (written last, so it also marks completion): models, cwd seen by
the model, instruction files loaded, markers of project context found in the transcript.
Exit code: claude's exit code, or 3 if the context check fails.
"""
import glob
import json
import os
import re
import subprocess
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
PROJECTS_DIR = os.path.expanduser(r'~/.claude/projects')
# Markers of project context that must not reach a blind role.
MARKERS = [os.path.basename(PROJECT), 'CritPt', 'Memory Index', 'MEMORY.md', 'Atlassian MCP', 'mcp__',
           'pipe2', 'arxiv', 'arXiv']
# Claude roles: thinking blocks in the stream-json log carry a readable summary of the reasoning (API
# thinking.display="summarized"; the default in -p is "omitted", i.e. empty thinking). Same reasoning and billing;
# it lets a run that ends without an answer (output-token limit) be read afterwards. The CLI flag is not listed
# in `claude --help` (checked on 2.1.337). User decision 2026-12-06.
THINKING_DISPLAY = 'summarized'


def claude_exe():
    exe = os.environ.get('CLAUDE_EXE')
    if exe:
        return exe
    cands = glob.glob(os.path.expanduser(r'~/.vscode/extensions/anthropic.claude-code-*-win32-x64'))
    if not cands:
        sys.exit('claude.exe not found; set CLAUDE_EXE')
    key = lambda p: [int(x) for x in re.findall(r'claude-code-([\d.]+)-', p)[0].split('.')]
    return os.path.join(sorted(cands, key=key)[-1], 'resources', 'native-binary', 'claude.exe')


def read_role(role):
    text = open(os.path.join(HERE, role + '.md'), encoding='utf-8').read()
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', text, re.S)
    if not m:
        sys.exit('bad agent file: ' + role)
    front = {k: v.strip() for k, v in re.findall(r'^(\w+):\s*(.*)$', m.group(1), re.M)}
    tools = [t.strip() for t in front.get('tools', '').split(',') if t.strip()]
    return front, tools, m.group(2).strip()


def run_codex_role(front, role_text, role, folder, prompt_file, log_file, effort):
    """Roles with `runner: codex` run on an OpenAI model through run_codex_blind.py (same folder rules)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('run_codex_blind', os.path.join(HERE, 'run_codex_blind.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.run(front['model'], folder, prompt_file, log_file, effort or front.get('effort', 'xhigh'),
                   front.get('sandbox', 'workspace-write'), role_text, role)


def inside(child, parent):
    child, parent = os.path.normcase(os.path.abspath(child)), os.path.normcase(os.path.abspath(parent))
    return child == parent or child.startswith(parent + os.sep)


def check(sid):
    paths = glob.glob(os.path.join(PROJECTS_DIR, '*', sid + '.jsonl'))
    if not paths:
        return {'ok': False, 'error': 'transcript not found'}
    L = []
    for line in open(paths[0], encoding='utf-8'):
        try:
            L.append(json.loads(line))
        except Exception:
            pass
    models = sorted({(d.get('message') or {}).get('model') for d in L if d.get('type') == 'assistant'} - {None})
    instr, cwd = [], None
    for d in L:
        a = d.get('attachment') or {}
        if a.get('type') == 'instructions':
            instr += [f.get('path') for f in a.get('files', [])]
        if a.get('type') == 'environment':
            cwd = (a.get('snapshot') or {}).get('workingDirectory')
    # everything the session recorded as sent to the model, plus attachments and the role's own messages
    sent = '\n'.join(json.dumps(d, ensure_ascii=False) for d in L
                     if d.get('type') in ('api-request-blob', 'attachment', 'user', 'system'))
    found = {m: sent.count(m) for m in MARKERS if m in sent}
    ok = not instr and not found and cwd is not None and not inside(cwd, PROJECT)
    return {'ok': ok, 'transcript': paths[0], 'models': models, 'cwd': cwd, 'instruction_files': instr,
            'markers_found': found}


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    role, folder, prompt_file, log_file = sys.argv[1:5]
    effort = sys.argv[5] if len(sys.argv) > 5 else None
    front, tools, role_text = read_role(role)
    if front.get('runner') == 'codex':
        sys.exit(run_codex_role(front, role_text, role, folder, prompt_file, log_file, effort))
    effort = effort or front.get('effort', 'xhigh')
    model = front['model']
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        sys.exit('folder does not exist: ' + folder)
    if inside(folder, PROJECT):
        sys.exit('folder must be outside the project: ' + folder)
    for p in (prompt_file, log_file):
        if inside(p, folder):
            sys.exit('prompt and log must be outside the role folder: ' + p)
    prompt = open(prompt_file, encoding='utf-8').read()
    sid = str(uuid.uuid4())
    cmd = [claude_exe(), '-p', '--safe-mode', '--restricted', '--strict-mcp-config',
           '--tools', ','.join(tools), '--model', model, '--effort', effort,
           '--permission-mode', 'acceptEdits', '--permission-prompts', 'none',
           '--session-id', sid, '--output-format', 'stream-json', '--verbose',
           '--thinking-display', THINKING_DISPLAY,
           '--append-system-prompt', role_text]
    if 'Bash' in tools:
        cmd += ['--allowedTools', 'Bash']
    print('session', sid, 'role', role, 'model', model, 'tools', tools, 'cwd', folder, flush=True)
    with open(log_file, 'a', encoding='utf-8') as log:
        r = subprocess.run(cmd, cwd=folder, input=prompt, stdout=log, stderr=subprocess.STDOUT,
                           text=True, encoding='utf-8', errors='replace')
    summary = check(sid)
    summary.update({'session': sid, 'role': role, 'effort': effort, 'thinking_display': THINKING_DISPLAY,
                    'rc': r.returncode})
    # completion flag for an orchestrator that waits in polling loops: written last
    with open(log_file + '.summary.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    sys.exit(r.returncode if r.returncode else (0 if summary.get('ok') else 3))


if __name__ == '__main__':
    main()
