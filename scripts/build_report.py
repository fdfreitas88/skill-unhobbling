#!/usr/bin/env python3
"""Merge inventory.json, usage.json, scan.json and assessment.json into the HTML report.

Usage: build_report.py --run <run folder> --out <report.html>
It refuses to build while any individually-assessed skill lacks an entry in
assessment.json or any plugin is unassigned, so nothing ships with a made-up row.
See references/assessment-schema.md for the file Claude writes.
"""
import argparse, collections, json, os, re, sys

VERDICTS = ('Keep', 'Revise', 'Merge', 'Retire')
RISKS = ('High', 'Medium', 'Low', 'None found')
MODES = {'all-keep': 'Keep', 'all-revise': 'Revise', 'all-merge': 'Merge', 'all-retire': 'Retire', 'keep-used': None, 'revise-used': None}
HERE = os.path.dirname(os.path.abspath(__file__))


def short(t, n=150):
    t = re.sub(r'\s+', ' ', t or '').strip()
    return t if len(t) <= n else t[:n - 1].rsplit(' ', 1)[0] + '…'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--template', default=os.path.join(HERE, '..', 'assets', 'template.html'))
    a = ap.parse_args()
    L = lambda f: json.load(open(os.path.join(a.run, f)))
    inv, usage, scan, A = L('inventory.json'), L('usage.json'), L('scan.json'), L('assessment.json')
    problems, warns = [], []

    bundle_of = {}
    for bid, b in A.get('bundles', {}).items():
        if b.get('mode') not in MODES and bid != 'builtin':
            problems.append('bundle %s: mode must be one of %s' % (bid, ', '.join(MODES)))
        for p in b.get('plugins', [bid]):
            bundle_of[p] = bid
    individual = set(A.get('individual_plugins', []))
    copies = collections.Counter(s['name'] for s in inv['skills'])

    rows = {}
    for s in inv['skills']:
        if s['src'] in ('synced-copy', 'unlinked'):
            continue
        plug = s['plugin']
        rev = s.get('revised') or s.get('mtime', '')
        if s['src'] in ('personal', 'upload') or plug in individual:
            nm = s['dir']; key = ('ind', nm)
            e = A['skills'].get(nm)
            if e is None:
                problems.append('no assessment for individually-reviewed skill: %s (%s)' % (nm, s['src'])); continue
            if key in rows:
                rows[key]['r'] = max(rows[key]['r'], rev); continue
            rows[key] = dict(n=nm, g='own' if e.get('mine') else 'personal', d=e['does'], a=e['author'], r=rev, u=0, lu='',
                             s=int(e['readiness']), v=e['verdict'], x=e['action'], c=copies[s['name']], l=s['lines'],
                             k=e.get('risk', 'None found'), kn=e.get('risk_note', 'Text, templates or local scripts only; nothing flagged.'))
            if e.get('merge_into'): rows[key]['mi'] = e['merge_into']
            if e.get('recommend') == 'uninstall': rows[key]['rc'] = 'u'
        elif plug in bundle_of:
            bid = bundle_of[plug]; b = A['bundles'][bid]; nm = s['name']; key = (bid, nm)
            if key in rows:
                continue
            pen = min(15, 2 * s.get('shout', 0)) + (5 if s.get('lines', 0) > 400 else 0) + (6 if s.get('coerce', 0) > 2 else 0)
            if s.get('oldmodels') and not b.get('ignore_model_names'):
                pen += 10
            rows[key] = dict(n=nm, g=bid, d=short(s['desc']) or short(s.get('head', '').lstrip('# ')), a=b['author'], r=rev, u=0, lu='',
                             s=max(5, int(b['readiness']) - pen), v='', x=b['plan'], c=copies[s['name']], l=s['lines'], pk=plug,
                             k=b.get('risk', 'None found'), kn=b.get('risk_note', 'No hooks of concern and no reports found.'))
            rows[key].update({kk: vv for kk, vv in b.get('skill_overrides', {}).get(nm, {}).items() if kk in ('k', 'kn', 's', 'v', 'x')})
        else:
            problems.append('plugin not assigned to a bundle or to individual_plugins: %s' % plug)
    for n, d in A.get('builtin', {}).items():
        rows[('builtin', n)] = dict(n=n, g='builtin', d=d, a='Anthropic', r='', u=0, lu='', s=100, v='Keep', x='', c=1, l=0, pk='builtin',
                                    k='None found', kn='Ships with the app; nothing flagged.')
    seen_ind = {k[1] for k in rows if k[0] == 'ind'}
    for n in A['skills']:
        if n not in seen_ind:
            warns.append('assessment for a skill that is no longer installed: ' + n)
    if problems:
        print('CANNOT BUILD:'); [print('  -', p) for p in sorted(set(problems))]; sys.exit(1)

    # usage
    alias = A.get('aliases', {}); extra = collections.Counter(); cmds = {}
    def hit(key, u):
        rows[key]['u'] += u['count']; rows[key]['lu'] = max(rows[key]['lu'], u['last'])
    for k, u in usage['names'].items():
        p, _, n = k.rpartition(':'); n = alias.get(n, n)
        bid = bundle_of.get(p)
        if bid and (bid, n) in rows:
            hit((bid, n), u)
        elif p in ('', 'anthropic-skills') or p == n or p in individual:
            order = [('anthropic-skills', n), ('ind', n)] if p == 'anthropic-skills' else [('ind', n), ('builtin', n), ('anthropic-skills', n)]
            for key in order:
                if key in rows:
                    hit(key, u); break
            else:
                cmds[k] = u['count']
        elif bid:
            for cand in ('skill-' + n, 'flow-' + n, 'octopus-' + n):
                if (bid, cand) in rows:
                    hit((bid, cand), u); break
            else:
                extra[bid] += u['count']
        else:
            cmds[k] = u['count']
    for key, r in rows.items():
        if key[0] in ('ind', 'builtin') or r['v']:
            continue
        mode = A['bundles'][r['g']]['mode']
        r['v'] = MODES[mode] or (('Keep' if mode == 'keep-used' else 'Revise') if r['u'] else 'Retire')
    out = sorted(rows.values(), key=lambda r: (r['g'], r['n']))
    for r in out:
        if r['v'] not in VERDICTS: sys.exit('bad verdict %r on %s' % (r['v'], r['n']))
        if r['k'] not in RISKS: sys.exit('bad risk %r on %s' % (r['k'], r['n']))

    groups = [('own', dict(label='Your skills and plugins', author=A.get('owner', ''), revised='see each row', holds_back='', plan='')),
              ('personal', dict(label='Community skills in your folder', author='various', revised='see each row', holds_back='', plan=''))]
    groups += list(A.get('bundles', {}).items())
    bs = []
    for g, b in groups:
        rs = [r for r in out if r['g'] == g]
        if not rs:
            continue
        bs.append(dict(id=g, label=b['label'], author=b['author'], rev=b.get('revised', ''), n=len(rs), used=sum(1 for r in rs if r['u']),
                       uses=sum(r['u'] for r in rs) + extra.get(g, 0), score=round(sum(r['s'] for r in rs) / len(rs)),
                       diag=b.get('holds_back', ''), act=b.get('plan', ''), vc=dict(collections.Counter(r['v'] for r in rs))))
    tot = len(out); vc = collections.Counter(r['v'] for r in out); rc = collections.Counter(r['k'] for r in out)
    own = [r for r in out if r['g'] == 'own']
    meta = dict(total=tot, used=sum(1 for r in out if r['u']), usedPct=round(100 * sum(1 for r in out if r['u']) / tot),
                ready=round(sum(r['s'] for r in out) / tot), retire=vc['Retire'], retirePct=round(100 * vc['Retire'] / tot),
                vc={v: vc.get(v, 0) for v in VERDICTS}, installs=len(inv['skills']), dups=sum(1 for c in copies.values() if c > 1),
                invocations=sum(r['u'] for r in out) + sum(extra.values()), cmds=cmds, ownN=len(own),
                ownReady=round(sum(r['s'] for r in own) / max(1, len(own))), deepN=sum(1 for r in out if r['g'] in ('own', 'personal')),
                window=usage.get('window', {}), sessions=usage.get('sessions', 0))
    S = A.get('security', {})
    hooks = sorted(([k, v['total']] for k, v in scan.get('hooks', {}).items()), key=lambda x: -x[1])
    pk = lambda r: r['n'] if r['g'] in ('own', 'personal') else r.get('pk', r['g'])
    sec = dict(rc={k: rc.get(k, 0) for k in RISKS}, exposed=rc['High'] + rc['Medium'],
               exposedPkgs=len({pk(r) for r in out if r['k'] in ('High', 'Medium')}), highPkgs=len({pk(r) for r in out if r['k'] == 'High'}), exposedPct=round(100 * (rc['High'] + rc['Medium']) / tot),
               files=scan.get('files', 0), hits=scan.get('hits', 0), searches=S.get('searches', 0), hooks=hooks, hooksTotal=sum(h[1] for h in hooks),
               findings=S.get('findings', []), clean=S.get('clean', []), web=S.get('web', []), context=S.get('context', []), steps=S.get('steps', []))
    text = {k: A.get(k, d) for k, d in (('owner', ''), ('date', inv.get('generated', '')), ('reviewer', ''), ('security_reviewer', ''), ('lede', ''),
                                         ('hobbles', []), ('plan', []), ('rule', ''), ('method_notes', []))}
    # decisions already carried out or queued (decisions.json, written after the owner pastes a decisions block)
    done = {}
    dpath = os.path.join(a.run, 'decisions.json')
    if os.path.exists(dpath):
        DJ = json.load(open(dpath))
        codes = {'uninstall': 'u', 'rewrite': 'r', 'keep': 'k', 'merge': 'm', 'check': 'c', 'check-basic': 'c'}
        unmatched = []
        for d in DJ.get('decisions', []):
            c = codes.get(d.get('action'))
            if not c:
                continue
            if d.get('whole_plugin'):
                hits = [r for r in out if r.get('pk') == d['plugin'] and r['g'] not in ('own', 'personal')]
            elif d.get('scope') == 'personal':
                hits = [r for r in out if r['g'] in ('own', 'personal') and r['n'] == d['name']]
            else:
                hits = [r for r in out if r.get('pk') == d.get('plugin') and r['n'] == d['name'] and r['g'] not in ('own', 'personal')]
            if not hits:
                unmatched.append(d.get('name') or d.get('plugin'))
            for r in hits:
                r['st'] = c
        for u in unmatched:
            warns.append('decision matches no skill in this report: %s' % u)
        done = dict(collections.Counter(r['st'] for r in out if r.get('st')))
        meta['decided'] = dict(date=DJ.get('decided', ''), round=DJ.get('round', 1), counts=done, total=sum(done.values()))
    data = json.dumps(dict(meta=meta, bundles=bs, skills=out, sec=sec, text=text), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = open(a.template, encoding='utf-8').read()
    title = 'Skill Unhobbling by ' + (A.get('owner') or 'me')
    html = html.replace('__TITLE__', title).replace('__DATA__', data)
    open(a.out, 'w', encoding='utf-8').write(html)
    for w in warns: print('warning:', w)
    print('built %s (%d KB)' % (a.out, len(html) // 1024))
    print('skills %d | used %d (%d%%) | readiness %d (own %d) | retire %d (%d%%) | high+medium risk %d (%d%%)' % (
        tot, meta['used'], meta['usedPct'], meta['ready'], meta['ownReady'], meta['retire'], meta['retirePct'], sec['exposed'], sec['exposedPct']))
    print('verdicts', meta['vc'], '| risk', sec['rc'], '| copies on disk', meta['installs'], '| duplicate names', meta['dups'])


if __name__ == '__main__':
    main()
