#!/usr/bin/env python3
"""Carry a pasted "SKILL UNHOBBLING DECISIONS" block into the run folder.

Usage:
  decisions.py --run <run> --block <file with the pasted block> [--rule-rewrite TEXT] [--rule-check TEXT]

What it does, in order:
  1. Parses the block (UNINSTALL, KEEP AS IS, REWRITE AS MY OWN SKILL, SECURITY CHECK BASIC/ADVANCED, MERGE).
  2. Resolves every line against the report's own rows (report.html) and inventory.json. If any line does not
     resolve, it stops and lists them: never guess a path.
  3. Appends the round to decisions.json (the builder reads it and locks decided rows in the report).
  4. Rebuilds removal-plan.json from every Uninstall decision of every round and writes remove-skills.sh and
     restore-skills.sh into the run folder. The scripts MOVE folders into ~/skill-backups/<report date>/ and log
     each move, so restore-skills.sh can undo everything. Nothing is deleted.
  5. Snapshots the original of every Rewrite into rewrite-queue/originals/ and writes rewrite-queue/queue.json
     and README.md, so the rewrites survive the plugins being uninstalled.

It writes only inside the run folder and reads the installed skills; it never touches them.
"""
import argparse, collections, json, os, re, shutil, sys

H = os.path.expanduser('~')
SECTIONS = {'UNINSTALL': 'uninstall', 'KEEP AS IS': 'keep', 'REWRITE AS MY OWN SKILL': 'rewrite',
            'SECURITY CHECK, BASIC': 'check-basic', 'SECURITY CHECK, ADVANCED': 'check', 'MERGE': 'merge'}
STATUS = {'uninstall': 'removal queued', 'keep': 'kept', 'rewrite': 'rewrite queued',
          'check-basic': 'basic check queued', 'check': 'advanced check queued', 'merge': 'merge queued'}
DESKTOP_KINDS = ('desktop',)


def load_report(run):
    s = open(os.path.join(run, 'report.html'), encoding='utf-8').read()
    m = re.search(r'const DATA=(\{.*?\});\n', s, re.S)
    if not m:
        sys.exit('report.html has no DATA block; build the report first')
    return json.loads(m.group(1).replace('<\\/', '</'))


def parse(text):
    sec, out = None, []
    for line in text.splitlines():
        head = re.match(r'^([A-Z ,]+?) \(', line) or re.match(r'^([A-Z ,]+)$', line.strip())
        if head and head.group(1).strip() in SECTIONS:
            sec = SECTIONS[head.group(1).strip()]
            continue
        if not line.startswith('- ') or not sec:
            continue
        if sec == 'merge':
            m = re.match(r'^- into "(.*?)": (.*)$', line)
            for it in re.finditer(r'([^,()]+?) \(([^)]*)\)', m.group(2)):
                out.append(dict(act=sec, into=m.group(1), name=it.group(1).strip(), label=it.group(2)))
            continue
        m = re.match(r'^- plugin (\S+) \(all \d+ skills?\)$', line)
        if m:
            out.append(dict(act=sec, whole=True, name=m.group(1), label=m.group(1)))
            continue
        m = re.match(r'^- (.+?) \(([^()]*(?:\([^)]*\))?[^()]*)\)$', line)
        if m:
            out.append(dict(act=sec, name=m.group(1), label=m.group(2)))
        else:
            out.append(dict(act=sec, name=line[2:], label='', bad=True))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--run', required=True)
    ap.add_argument('--block', required=True)
    ap.add_argument('--rule-rewrite', default='')
    ap.add_argument('--rule-check', default='')
    a = ap.parse_args()
    run = a.run
    D = load_report(run)
    inv = json.load(open(os.path.join(run, 'inventory.json')))
    plugs = {p['name']: p for p in inv['plugins']}
    GL = {b['id']: b['label'] for b in D['bundles']}
    mine = ('own', 'personal')
    label = lambda r: r['pk'] if r.get('pk') and r['pk'] != r['g'] else GL[r['g']]
    items = parse(open(a.block, encoding='utf-8').read())
    if not items:
        sys.exit('no decision lines found in the block')

    # resolve against the report's rows
    bad = []
    for it in items:
        if it.get('whole'):
            it['rows'] = [r for r in D['skills'] if r.get('pk') == it['name'] and r['g'] not in mine]
        else:
            it['rows'] = [r for r in D['skills'] if r['n'] == it['name'] and label(r) == it['label']]
        if not it['rows'] or it.get('bad'):
            bad.append('%s (%s)' % (it['name'], it['label']))
    if bad:
        print('CANNOT RESOLVE, ask the owner:'); [print('  -', b) for b in bad]; sys.exit(1)

    # decisions.json: append this round, skip rows already decided
    dpath = os.path.join(run, 'decisions.json')
    DJ = json.load(open(dpath)) if os.path.exists(dpath) else dict(report=inv.get('generated', ''), round=0, decisions=[])
    rnd = DJ.get('round', 0) + 1
    rewr = {(r['g'], r['n']) for it in items if it['act'] == 'rewrite' for r in it['rows']}
    added = collections.Counter()
    for it in items:
        if it['act'] == 'check' and all((r['g'], r['n']) in rewr for r in it['rows']):
            continue  # the rewrite carries the advanced check
        d = dict(action=it['act'], status=STATUS[it['act']], round=rnd)
        if it.get('whole'):
            d.update(whole_plugin=True, plugin=it['name'])
        elif it['rows'][0]['g'] in mine:
            d.update(scope='personal', name=it['name'])
        else:
            d.update(plugin=it['rows'][0].get('pk') or it['rows'][0]['g'], name=it['name'])
        if it['act'] == 'merge':
            d['into'] = it['into']
        DJ['decisions'].append(d)
        added[it['act']] += len(it['rows'])
    DJ['round'], DJ['decided'] = rnd, inv.get('generated', '')
    json.dump(DJ, open(dpath, 'w'), indent=1, ensure_ascii=False)
    print('round %d recorded:' % rnd, dict(added))

    # removal plan from every Uninstall decision of every round
    def rows_of(d):
        if d.get('whole_plugin'):
            return [r for r in D['skills'] if r.get('pk') == d['plugin'] and r['g'] not in mine]
        if d.get('scope') == 'personal':
            return [r for r in D['skills'] if r['g'] in mine and r['n'] == d['name']]
        return [r for r in D['skills'] if (r.get('pk') or r['g']) == d['plugin'] and r['n'] == d['name'] and r['g'] not in mine]
    groups, manual, uninstall, hook_warn = collections.OrderedDict(), set(), [], set()
    add = lambda g, p, note='': groups.setdefault(g, []).count([p, note]) or groups[g].append([p, note])
    for d in [d for d in DJ['decisions'] if d['action'] == 'uninstall']:
        if d.get('whole_plugin'):
            p = plugs.get(d['plugin'], {})
            if p.get('kind') == 'cli':
                uninstall.append([d['plugin'], p['market'], p['path']])
            else:
                manual.add('Uninstall the plugin %s in the Claude app (Customize, then Plugins).' % d['plugin'])
            continue
        for r in rows_of(d):
            if r['g'] in mine:
                for base in ('.claude/skills', '.agents/skills'):
                    path = os.path.join(H, base, r['n'])
                    root = os.path.lexists(path) and os.lstat(path).st_uid == 0
                    add('sudo' if root else 'personal', path)
                if any(s['src'] == 'upload' and (s['name'] == r['n'] or s['dir'] == r['n']) for s in inv['skills']):
                    manual.add('Remove the uploaded skill %s in the Claude app (Customize, then Skills).' % r['n'])
                continue
            pk = r.get('pk') or r['g']
            for s in inv['skills']:
                if s['plugin'] == pk and s['name'] == r['n'] and s['src'] in ('cli-plugin', 'desktop-plugin'):
                    add('plugin:' + pk, s['path'])
            # a plugin hook that names this skill may keep injecting it after the folder moves; flag it, don't act on it
            hooks = os.path.join(plugs.get(pk, {}).get('path', ''), 'hooks')
            if os.path.isdir(hooks):
                for f in os.listdir(hooks):
                    fp = os.path.join(hooks, f)
                    if os.path.isfile(fp) and f != 'hooks.json' and re.search(r'\b%s\b' % re.escape(r['n']), open(fp, errors='ignore').read()):
                        hook_warn.add('%s: hooks/%s names the removed skill %s' % (pk, f, r['n']))
    for w in sorted(hook_warn):
        print('CHECK HOOK:', w)
    plan = dict(groups=groups, manual=sorted(manual), uninstall=uninstall, date=DJ['report'], hook_warnings=sorted(hook_warn))
    json.dump(plan, open(os.path.join(run, 'removal-plan.json'), 'w'), indent=1)
    write_scripts(run, plan)
    print('remove-skills.sh: %d folders, %d whole plugins, %d steps in the app' % (
        sum(len(v) for v in groups.values()), len(uninstall), len(manual)))

    # rewrite queue
    qdir = os.path.join(run, 'rewrite-queue')
    qpath = os.path.join(qdir, 'queue.json')
    Q = json.load(open(qpath)) if os.path.exists(qpath) else dict(items=[], rules={})
    if a.rule_rewrite: Q['rules']['rewrite'] = a.rule_rewrite
    if a.rule_check: Q['rules']['advanced_check'] = a.rule_check
    have = {(x['plugin'], x['name']) for x in Q['items']}
    checks = {(r['g'], r['n']) for it in items if it['act'] == 'check' for r in it['rows']}
    for it in [i for i in items if i['act'] == 'rewrite']:
        for r in it['rows']:
            pk = r.get('pk') or r['g']
            if (pk, r['n']) in have:
                continue
            src = [s for s in inv['skills'] if s['plugin'] == pk and s['name'] == r['n'] and s['src'] in ('cli-plugin', 'desktop-plugin', 'personal')]
            snap = os.path.join(qdir, 'originals', pk, r['n'])
            if src and os.path.isdir(src[0]['path']):
                shutil.copytree(src[0]['path'], snap, symlinks=True, dirs_exist_ok=True)
            Q['items'].append(dict(name=r['n'], plugin=pk, original=src[0]['path'].replace(H, '~') if src else '',
                                   snapshot=os.path.relpath(snap, run), calls=r['u'], readiness=r['s'], risk=r['k'],
                                   report_action=r['x'], round=rnd, also_advanced_check=(r['g'], r['n']) in checks, status='queued'))
    if Q['items']:
        os.makedirs(qdir, exist_ok=True)
        json.dump(Q, open(qpath, 'w'), indent=1, ensure_ascii=False)
        L = ['# Rewrite queue', '', '%d skills to rewrite as the owner\'s own. Originals are snapshotted in `originals/`.' % len(Q['items']), '']
        for k, v in Q['rules'].items():
            L.append('- **%s:** %s' % (k.replace('_', ' ').capitalize(), v))
        L.append('')
        for pk in sorted({x['plugin'] for x in Q['items']}, key=lambda p: -sum(x['calls'] for x in Q['items'] if x['plugin'] == p)):
            xs = [x for x in Q['items'] if x['plugin'] == pk]
            L += ['## %s (%d)' % (pk, len(xs)), '', '| Skill | Calls | Risk | Round | Status |', '|---|---|---|---|---|']
            L += ['| `%s` | %s | %s | %s | %s |' % (x['name'], x['calls'], x['risk'], x['round'], x['status']) for x in xs] + ['']
        open(os.path.join(qdir, 'README.md'), 'w').write('\n'.join(L))
        print('rewrite queue: %d skills' % len(Q['items']))


def write_scripts(run, plan):
    def q(p):
        assert not set(p) & set('"$`'), p
        return '"$HOME' + p[len(H):] + '"' if p.startswith(H) else '"' + p + '"'
    date = plan.get('date') or 'run'
    L = ['#!/bin/bash', '# Skill Unhobbling: every skill the owner marked Uninstall, all rounds. Generated by decisions.py.',
         '# Nothing is deleted: each folder is MOVED into ~/skill-backups/%s/ and logged in manifest.tsv.' % date,
         '#   bash remove-skills.sh           preview (changes nothing)', '#   bash remove-skills.sh --apply   do it',
         'set -u', 'APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1',
         'B="$HOME/skill-backups/%s"; MAN="$B/manifest.tsv"; n=0; skipped=0; failed=0' % date, '[ $APPLY = 1 ] && mkdir -p "$B"',
         'move(){ local src="$1" how="${2:-}" dest',
         '  if [ ! -e "$src" ] && [ ! -L "$src" ]; then echo "  already gone: ${src/#$HOME/~}"; skipped=$((skipped+1)); return; fi',
         '  dest="$B/${src#$HOME/}"',
         '  if [ $APPLY = 0 ]; then echo "  would move: ${src/#$HOME/~}"; n=$((n+1)); return; fi',
         '  if [ -e "$dest" ] || [ -L "$dest" ]; then echo "  NOT moved, the backup already holds: ${dest/#$HOME/~}"; failed=$((failed+1)); return; fi',
         '  mkdir -p "$(dirname "$dest")"',
         '  if $how mv "$src" "$dest"; then printf "%s\\t%s\\t%s\\n" "$src" "$dest" "${how:-user}" >> "$MAN"; echo "  moved: ${src/#$HOME/~}"; n=$((n+1));',
         '  else echo "  FAILED: ${src/#$HOME/~}"; failed=$((failed+1)); fi; }', '']
    for g, lst in plan['groups'].items():
        title = {'personal': 'Personal folders (~/.claude/skills, ~/.agents/skills)', 'sudo': 'Root-owned folders (asks for your password)'}.get(g, g.replace('plugin:', '') + ': %d folders' % len(lst))
        L.append('echo; echo "== %s"' % title)
        L += ['move %s%s%s' % (q(p), ' sudo' if g == 'sudo' else '', '   # ' + note if note else '') for p, note in lst]
    for name, market, path in plan['uninstall']:
        L += ['echo; echo "== %s: whole plugin (a copy goes to the backup first)"' % name,
              'if [ ! -d %s ]; then echo "  already gone"; skipped=$((skipped+1))' % q(path),
              'elif [ $APPLY = 0 ]; then echo "  would copy it to the backup, then run: claude plugin uninstall %s@%s"; n=$((n+1))' % (name, market),
              'else mkdir -p "$B/plugin-copies" && cp -R %s "$B/plugin-copies/%s" && claude plugin uninstall %s@%s && n=$((n+1)) || { echo "  FAILED: %s"; failed=$((failed+1)); }; fi' % (q(path), name, name, market, name)]
    L += ['', 'echo', 'if [ $APPLY = 0 ]; then echo "Preview: $n items would move, $skipped already gone. Nothing changed. Run again with --apply."',
          'else echo "Done: $n moved, $skipped already gone, $failed not moved. Log: ${MAN/#$HOME/~}"; echo "Restart Claude Code and the desktop app."; fi']
    if plan['manual']:
        L.append('echo; echo "Still to do by hand in the Claude app:"')
        L += ['echo ' + json.dumps('  - ' + m) for m in plan['manual']]
    L.append('[ $failed = 0 ]')
    open(os.path.join(run, 'remove-skills.sh'), 'w').write('\n'.join(L) + '\n')
    R = ['#!/bin/bash', '# Puts back everything remove-skills.sh moved, newest first. Whole plugins: reinstall with claude plugin install.',
         'set -u', 'MAN="$HOME/skill-backups/%s/manifest.tsv"' % date, '[ -f "$MAN" ] || { echo "No manifest at $MAN"; exit 1; }',
         'tail -r "$MAN" | while IFS=$\'\\t\' read -r src dest how; do', '  [ "$how" = user ] && how=""',
         '  if [ -e "$src" ] || [ -L "$src" ]; then echo "  skip, something is back at: $src"; continue; fi',
         '  mkdir -p "$(dirname "$src")" && $how mv "$dest" "$src" && echo "  restored: ${src/#$HOME/~}"', 'done']
    open(os.path.join(run, 'restore-skills.sh'), 'w').write('\n'.join(R) + '\n')


if __name__ == '__main__':
    main()
