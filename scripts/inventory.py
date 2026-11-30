#!/usr/bin/env python3
"""Inventory every installed skill. Read-only. Writes <out>/inventory.json.

Sources: ~/.claude/skills, ~/.agents/skills (via symlinks and the lock file),
Claude Code plugins (installed_plugins.json), Claude desktop plugins and the
skills bundled with the desktop app. Built-in Claude Code skills have no files
of their own; add them to assessment.json by hand from the session's skill list.
"""
import argparse, glob, json, os, re, subprocess, time

H = os.path.expanduser('~')
LAM = H + '/Library/Application Support/Claude/local-agent-mode-sessions'

SIGNALS = {
    'shout': (r'\b(MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT|MANDATORY|NON-NEGOTIABLE|ABSOLUTELY|OBRIGAT[ÓO]RIO|NUNCA|SEMPRE|PROIBIDO)\b', 0),
    'oldmodel': (r'(claude[- ]?[23]\b|sonnet[- ]?[34](\.\d)?|opus[- ]?[34](\.\d)?|haiku[- ]?[34](\.\d)?|gpt-?[345]|\bo[13]-|gemini[- ]?[12]\b)', re.I),
    'cot': (r'(step[- ]by[- ]step|think (hard|harder|deeply)|ultrathink|chain[- ]of[- ]thought|passo a passo|take a deep breath)', re.I),
    'persona': (r'(You are an? (expert|senior|world[- ]class|elite)|Você é um (especialista|expert))', re.I),
    'tokens': (r'(token (limit|budget|saving)|save tokens|economi[az]r? tokens|truncat|placeholder)', re.I),
    'coerce': (r'(rationaliz|red flags?|no exceptions|not negotiable|you (do not|don.t) have a choice)', re.I),
    'modelname': (r'\b(opus|sonnet|haiku|fable|mythos)\b', re.I),
}


def frontmatter(path):
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return {}, ''
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n', t, re.S)
    d, key = {}, None
    if m:
        for line in m.group(1).split('\n'):
            mm = re.match(r'^([A-Za-z_-]+):\s*(.*)$', line)
            if mm:
                key = mm.group(1); d[key] = mm.group(2).strip().strip('"\'')
            elif key and line.startswith((' ', '\t')):
                d[key] = (d[key] + ' ' + line.strip()).strip()
        for k in d:
            d[k] = re.sub(r'^[>|]-?\s*', '', d[k])
    return d, t


def tree_stats(dirp):
    mt = n = sz = 0
    for r, ds, fs in os.walk(dirp):
        ds[:] = [x for x in ds if x not in ('.git', 'node_modules', '__pycache__')]
        for f in fs:
            if f == '.DS_Store':
                continue
            try:
                st = os.stat(os.path.join(r, f))
            except OSError:
                continue
            mt = max(mt, st.st_mtime); n += 1; sz += st.st_size
    return mt, n, sz


def day(ts):
    return time.strftime('%Y-%m-%d', time.localtime(ts)) if ts else ''


def signals(text):
    body = re.sub(r'^---.*?---\s*', '', text, count=1, flags=re.S)
    out = {'lines': body.count('\n') + 1, 'words': len(body.split())}
    for k, (p, fl) in SIGNALS.items():
        out[k] = len(re.findall(p, body, fl))
    out['oldmodels'] = sorted({m.group(0).lower() for m in re.finditer(SIGNALS['oldmodel'][0], body, re.I)})[:8]
    out['head'] = body.strip()[:500]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, help='run folder to write inventory.json into')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    skills, plugins, notes = [], [], []

    lock = {}
    lp = H + '/.agents/.skill-lock.json'
    if os.path.exists(lp):
        try:
            for k, v in json.load(open(lp)).get('skills', {}).items():
                lock[k] = {'source': v.get('source', ''), 'installed': v.get('installedAt', '')[:10]}
        except ValueError:
            notes.append('skill lock file could not be parsed')

    def add(dirp, src, plugin, extra=None):
        p = os.path.join(dirp, 'SKILL.md')
        if not os.path.exists(p):
            return
        real = os.path.realpath(dirp)
        fm, text = frontmatter(p)
        mt, n, sz = tree_stats(real)
        try:
            owner_root = os.stat(real).st_uid == 0
        except OSError:
            owner_root = False
        e = {'name': fm.get('name') or os.path.basename(dirp), 'dir': os.path.basename(dirp),
             'desc': fm.get('description', ''), 'fm_author': fm.get('author', ''), 'fm_version': fm.get('version', ''),
             'license': fm.get('license', ''), 'src': src, 'plugin': plugin, 'path': real,
             'symlink': os.path.islink(dirp), 'root_owned': owner_root, 'mtime': day(mt), 'files': n, 'bytes': sz,
             'lock_source': lock.get(os.path.basename(dirp), {}).get('source', '')}
        e.update(signals(text))
        if extra:
            e.update(extra)
        skills.append(e)

    # 1. personal folder
    root = H + '/.claude/skills'
    for d in sorted(glob.glob(root + '/*')):
        if os.path.isdir(d):
            add(d, 'personal', 'personal')
        elif os.path.islink(d):
            notes.append('broken symlink in skills folder: ' + os.path.basename(d))
    for stray in ('SKILL.md', 'scripts', 'references'):
        if os.path.exists(os.path.join(root, stray)):
            notes.append('loose "%s" at the top of ~/.claude/skills (belongs to no skill)' % stray)
    for d in sorted(glob.glob(root + '/synced/*/*')):
        add(d, 'synced-copy', 'synced')
    agents = {os.path.basename(x) for x in glob.glob(H + '/.agents/skills/*') if os.path.isdir(x)}
    linked = {os.path.basename(x) for x in glob.glob(root + '/*')}
    orphan = sorted(agents - linked - {'synced', 'references', 'scripts'})
    for o in orphan:
        add(H + '/.agents/skills/' + o, 'unlinked', 'unlinked')
    for other in ('.codex/skills', '.gemini/skills', '.cursor/skills'):
        n = len(glob.glob(H + '/' + other + '/*/SKILL.md'))
        if n:
            notes.append('%d skills for another agent in ~/%s (not audited here)' % (n, other))
    if orphan:
        notes.append('in ~/.agents/skills but not linked into ~/.claude/skills: ' + ', '.join(orphan))

    # 2. Claude Code plugins
    ipf = H + '/.claude/plugins/installed_plugins.json'
    if os.path.exists(ipf):
        km = {}
        kmf = H + '/.claude/plugins/known_marketplaces.json'
        if os.path.exists(kmf):
            km = json.load(open(kmf))
        for key, v in json.load(open(ipf)).get('plugins', {}).items():
            v = v[0]; base = v['installPath']; name, _, market = key.partition('@')
            pj = {}
            for c in ('.claude-plugin/plugin.json', 'plugin.json'):
                if os.path.exists(os.path.join(base, c)):
                    try:
                        pj = json.load(open(os.path.join(base, c)))
                    except ValueError:
                        pass
                    break
            au = pj.get('author'); au = au.get('name') if isinstance(au, dict) else au
            mk = km.get(market, {}); ms = mk.get('source', {})
            found = sorted(set(glob.glob(base + '/skills/*/SKILL.md') + glob.glob(base + '/skills/*/*/SKILL.md')
                               + glob.glob(base + '/.claude/skills/*/SKILL.md') + glob.glob(base + '/*/skills/*/SKILL.md')))
            seen = set()
            for f in found:
                nm = os.path.basename(os.path.dirname(f))
                if nm in seen:
                    continue
                seen.add(nm)
                add(os.path.dirname(f), 'cli-plugin', name, {'revised': v.get('lastUpdated', '')[:10]})
            plugins.append({'name': name, 'kind': 'cli', 'path': base, 'author': au or '', 'version': v.get('version', ''),
                            'installed': v.get('installedAt', '')[:10], 'updated': v.get('lastUpdated', '')[:10],
                            'commit': v.get('gitCommitSha', ''), 'desc': pj.get('description', ''),
                            'market': market, 'market_source': ms.get('repo') or ms.get('url') or ms.get('path') or '',
                            'auto_update': bool(mk.get('autoUpdate')), 'skills': len(seen),
                            'commands': len(glob.glob(base + '/commands/*.md') + glob.glob(base + '/.claude/commands/*.md'))})

    # 3. desktop plugins (most recently updated session manifest)
    mans = sorted(glob.glob(LAM + '/*/*/rpm/manifest.json'), key=os.path.getmtime)
    if mans:
        rpm = os.path.dirname(mans[-1])
        for p in json.load(open(mans[-1])).get('plugins', []):
            base = os.path.join(rpm, p['id']); pj = {}
            try:
                pj = json.load(open(base + '/.claude-plugin/plugin.json'))
            except (OSError, ValueError):
                pass
            au = pj.get('author'); au = au.get('name') if isinstance(au, dict) else au
            name = pj.get('name') or p['name']
            found = sorted(glob.glob(base + '/skills/*/SKILL.md'))
            uploads = p.get('marketplaceName') == 'My Uploads'
            for f in found:
                add(os.path.dirname(f), 'upload' if uploads else 'desktop-plugin', name, {'revised': p.get('updatedAt', '')[:10]})
            plugins.append({'name': name, 'kind': 'desktop', 'path': base, 'author': au or '', 'version': pj.get('version', ''),
                            'installed': '', 'updated': p.get('updatedAt', '')[:10], 'commit': '', 'desc': pj.get('description', ''),
                            'market': p.get('marketplaceName') or '', 'market_source': p.get('upstreamRepoUrl') or '',
                            'auto_update': False, 'skills': len(found), 'commands': 0})
    else:
        notes.append('no desktop plugin manifest found')

    # 4. skills bundled with the desktop app
    bund = sorted(glob.glob(LAM + '/skills-plugin/*/*/skills'), key=os.path.getmtime)
    if bund:
        for f in sorted(glob.glob(bund[-1] + '/*/SKILL.md')):
            add(os.path.dirname(f), 'bundled', 'anthropic-skills')

    copies = {}
    for s in skills:
        copies[s['name']] = copies.get(s['name'], 0) + 1
    for s in skills:
        s['copies'] = copies[s['name']]
    json.dump({'generated': day(time.time()), 'skills': skills, 'plugins': plugins, 'notes': notes},
              open(os.path.join(a.out, 'inventory.json'), 'w'), ensure_ascii=False, indent=1)
    by = {}
    for s in skills:
        by[s['src']] = by.get(s['src'], 0) + 1
    print('skills on disk:', len(skills), by)
    print('distinct names:', len(copies), '| names installed more than once:', sum(1 for c in copies.values() if c > 1))
    print('plugins:', len(plugins))
    for n in notes:
        print('note:', n)


if __name__ == '__main__':
    main()
