#!/usr/bin/env python3
"""Count skill calls in Claude Code and Claude desktop session transcripts. Read-only. Writes <out>/usage.json.

Counts two things per name: Skill tool calls and typed slash commands. The
transcripts do not record plugins that act only through hooks, so those show
zero here even when they run in every session.
"""
import argparse, glob, json, os, re, time

H = os.path.expanduser('~')
TOOL = re.compile(rb'"name":"Skill","input":\{[^}]{0,300}?"skill":"([^"]+)"')
SLASH = re.compile(rb'<command-name>/([^<]{1,80})</command-name>')


def day(ts):
    return time.strftime('%Y-%m-%d', time.localtime(ts))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    ap.add_argument('--root', action='append', help='extra transcript folder (repeatable)')
    a = ap.parse_args()
    desktop = H + '/Library/Application Support/Claude/local-agent-mode-sessions'
    roots = [H + '/.claude/projects'] + ([desktop] if os.path.isdir(desktop) else []) + (a.root or [])
    files = []
    for r in roots:
        files += glob.glob(r + '/**/*.jsonl', recursive=True)
    use, first, last = {}, None, None
    for f in files:
        try:
            mt = os.path.getmtime(f)
            data = open(f, 'rb').read()
        except OSError:
            continue
        first = mt if first is None else min(first, mt)
        last = mt if last is None else max(last, mt)
        for rx, kind in ((TOOL, 'tool'), (SLASH, 'slash')):
            for m in rx.finditer(data):
                n = m.group(1).decode('utf-8', 'replace').strip()
                u = use.setdefault(n, {'count': 0, 'tool': 0, 'slash': 0, 'first': mt, 'last': mt})
                u['count'] += 1; u[kind] += 1
                u['first'] = min(u['first'], mt); u['last'] = max(u['last'], mt)
    for u in use.values():
        u['first'] = day(u['first']); u['last'] = day(u['last'])
    out = {'window': {'first': day(first) if first else '', 'last': day(last) if last else ''},
           'sessions': sum(1 for f in files if f.count(os.sep) - (H + '/.claude/projects').count(os.sep) == 2),
           'files': len(files), 'names': use}
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, 'usage.json'), 'w'), indent=1)
    print('transcripts:', len(files), '| window:', out['window'], '| names seen:', len(use), '| calls:', sum(u['count'] for u in use.values()))
    for n, u in sorted(use.items(), key=lambda x: -x[1]['count'])[:25]:
        print('  %4d  %-48s tool=%d slash=%d last=%s' % (u['count'], n, u['tool'], u['slash'], u['last']))


if __name__ == '__main__':
    main()
