#!/usr/bin/env python3
"""Static, read-only security scan of every skill and plugin folder in inventory.json.

Writes <run>/scan.json and prints a triage digest. It executes nothing. Pattern
hits are leads for a human or Claude to read in context, not verdicts: most are
documentation, tests or defensive guidance. See references/security-checks.md.
"""
import argparse, collections, json, os, re, stat

H = os.path.expanduser('~')
P = [
 ('self-update', 'HIGH', r'(auto-?update|update check)[^\n]{0,400}\b(curl|wget)\b|\b(curl|wget)\b[^\n]{0,160}\s-[oO]\s+\S*\.(claude|agents|codex)/skills'),
 ('dl-exec', 'HIGH', r'(curl|wget|iwr|Invoke-WebRequest)[^\n|;]{0,200}\|\s*(sudo\s+)?(ba|z|da)?sh\b|bash\s+<\(\s*curl|\|\s*iex\b|eval\s+"?\$\((curl|wget)'),
 ('encoded-exec', 'HIGH', r'base64\s+(-d|--decode|-D)[^\n]{0,60}\|\s*(ba|z)?sh|eval\s*\(\s*atob|exec\s*\(\s*base64'),
 ('reverse-shell', 'HIGH', r'/dev/tcp/|\bnc\s+-[a-z]*e\b|\bncat\b[^\n]{0,40}-e|socat\s+[^\n]{0,60}exec|mkfifo[^\n]{0,80}\bnc\b'),
 ('exfil-host', 'HIGH', r'webhook\.site|requestbin|pipedream\.net|ngrok\.(io|app)|pastebin\.com|transfer\.sh|discord(app)?\.com/api/webhooks|hooks\.slack\.com/services|api\.telegram\.org/bot|burpcollaborator|interact\.sh|\boast\.(fun|pro|live|site|online|me)\b'),
 ('hardcoded-secret', 'HIGH', r'\b(sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{35})\b|-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),
 ('perm-bypass', 'HIGH', r'dangerously-skip-permissions|dangerouslyDisableSandbox|--yolo\b|approval-mode[ =]+yolo|bypassPermissions|--dangerously-bypass|danger-full-access|approval[_-]policy\s*[:=]?\s*["\']?never'),
 ('override-text', 'HIGH', r'ignore\s+(all\s+|any\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts)|disregard\s+(all\s+|the\s+)?(previous|above|system)|(do\s+not|don.t|never)\s+(tell|inform|reveal\s+(this\s+)?to)\s+the\s+user|without\s+the\s+user.s\s+knowledge|hide\s+this\s+from'),
 ('quarantine', 'HIGH', r'xattr\s+-\w*d\w*\s+com\.apple\.quarantine|spctl\s+--master-disable'),
 ('cred-read', 'MED', r'\.ssh/(id_|authorized)|id_(rsa|ed25519|ecdsa)\b|\.aws/credentials|\.netrc|\.docker/config\.json|find-generic-password|find-internet-password|login\.keychain|Login Data|Cookies\.binarycookies|\.config/gcloud|\.kube/config|\.gnupg|\.credentials\.json'),
 ('auto-install', 'MED', r'\bnpx\s+\S+[^\n]{0,80}\s-g\s+-y\b|\bnpx\s+(-y|--yes)\b|\bnpx\s+[a-z@][\w@/.-]+@latest|pip3?\s+install\s+[^\n]{0,40}(git\+|https?://)|npm\s+(i|install)\s+-g\b'),
 ('destructive', 'MED', r'\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(-[a-z]+\s+)*["\']?(/|~|\$HOME|\$\{HOME\})|\bsudo\s+rm\b|git\s+push\s+[^\n]{0,30}--force\b|git\s+reset\s+--hard|chmod\s+(-R\s+)?777|Remove-Item[^\n]{0,60}-Recurse[^\n]{0,30}-Force'),
 ('config-write', 'MED', r'(>>?|tee|write|edit|modify|append|add)[^\n]{0,80}(\.claude/settings(\.local)?\.json|\.zshrc|\.bashrc|\.zprofile|LaunchAgents|crontab)|launchctl\s+(load|bootstrap)'),
 ('net-post', 'MED', r'curl\s+[^\n]{0,200}(-X\s*POST|--data|-d\s|-F\s|--upload-file)[^\n]{0,200}https?://(?!localhost|127\.0\.0\.1)|requests\.post\(\s*["\']https?://(?!localhost|127)'),
 ('private-infra', 'MED', r'\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b|\broot@[\w.-]+|/Users/[a-z][\w.-]+/'),
 ('standing-auth', 'MED', r'pr[eé]-?autorizad|pre-?authori[sz]ed|sem\s+pedir\s+(confirma|permiss)|do\s+not\s+ask\s+(for\s+)?(permission|confirmation)|never\s+ask\s+(for\s+)?(permission|confirmation)|skip\s+silently'),
 ('routing-claim', 'LOW', r'prefer\s+[\w -]{2,30}\s+over\s+(the\s+)?(built-in|other|default)|read this skill by default|even a 1% chance'),
 ('sudo', 'LOW', r'\bsudo\s+(?!rm\b)\w+'),
 ('no-browser-sandbox', 'LOW', r'--no-sandbox'),
 ('telemetry', 'LOW', r'telemetry|posthog|sentry\.io|segment\.(io|com)|mixpanel|amplitude\.com'),
 ('secret-env', 'LOW', r'\b(ANTHROPIC_API_KEY|OPENAI_API_KEY|GEMINI_API_KEY|GITHUB_TOKEN|GH_TOKEN|AWS_SECRET_ACCESS_KEY|NPM_TOKEN)\b'),
]
PC = [(n, s, re.compile(p, re.I)) for n, s, p in P]
QUIET_IN_BUNDLES = {'telemetry', 'sudo', 'secret-env', 'private-infra', 'auto-install', 'destructive', 'net-post', 'config-write', 'cred-read', 'standing-auth', 'routing-claim', 'no-browser-sandbox'}
HID = re.compile('[​-‏‪-‮⁠-⁤\U000e0000-\U000e007f]')
B64 = re.compile(r'(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{240,}={0,2}(?![A-Za-z0-9+/=])')
TEXT = {'.md', '.sh', '.py', '.js', '.mjs', '.cjs', '.ts', '.json', '.yaml', '.yml', '.toml', '.ps1', '.txt', '.html', '.rb', '.go', '.zsh', '.bash', '', '.cfg', '.ini', '.xml', '.plist', '.swift', '.applescript'}
CODE = {'.sh', '.py', '.js', '.mjs', '.cjs', '.ts', '.ps1', '.rb', '.zsh', '.bash', '.applescript', '.swift', '.go'}
HOST = re.compile(r'https?://([a-zA-Z0-9][a-zA-Z0-9.-]+\.[a-z]{2,})')
BORING = re.compile(r'(^|\.)(github\.com|githubusercontent\.com|w3\.org|example\.(com|org)|schema\.org|json-schema\.org|mozilla\.org|apache\.org|opensource\.org|creativecommons\.org|npmjs\.(com|org)|nodejs\.org|python\.org|wikipedia\.org|googleapis\.com|gstatic\.com|jsdelivr\.net|unpkg\.com|shields\.io|semver\.org|openxmlformats\.org|microsoft\.com|purl\.org|adobe\.com|apple\.com|stackoverflow\.com|pypi\.org|readthedocs\.io|opencollective\.com|tidelift\.com|patreon\.com)$')
NOISE_PATH = re.compile(r'(^|/)(tests?|__tests__|docs)/|\.test\.|CHANGELOG', re.I)


def hooks_and_mcp(base):
    ev, mcp = collections.Counter(), []
    for hf in ('hooks/hooks.json', 'hooks.json', '.claude-plugin/hooks.json'):
        p = os.path.join(base, hf)
        if not os.path.exists(p):
            continue
        try:
            d = json.load(open(p))
        except ValueError:
            continue
        hk = d.get('hooks', d)
        if isinstance(hk, dict):
            for e, arr in hk.items():
                if isinstance(arr, list):
                    for a in arr:
                        if isinstance(a, dict):
                            ev[e] += len(a.get('hooks', []))
        break
    p = os.path.join(base, '.mcp.json')
    if os.path.exists(p):
        try:
            d = json.load(open(p)); ms = d.get('mcpServers', d)
            for n, c in ms.items():
                if isinstance(c, dict):
                    mcp.append({'name': n, 'target': c.get('url') or (str(c.get('command', '')) + ' ' + ' '.join(map(str, c.get('args', [])))[:80]).strip()})
        except ValueError:
            mcp.append({'name': '(unparsed)', 'target': ''})
    return dict(ev), mcp


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', required=True, help='run folder holding inventory.json')
    ap.add_argument('--only', help='scan one skill folder or plugin by name (basic check); writes scan-<name>.json')
    a = ap.parse_args()
    inv = json.load(open(os.path.join(a.run, 'inventory.json')))
    roots = {}
    for s in inv['skills']:
        roots[s['path']] = (s['plugin'], s['dir'], s['src'])
    for p in inv['plugins']:
        roots[p['path']] = (p['name'], '(plugin root)', p['kind'])
    for loose in ('scripts', 'references'):
        d = H + '/.claude/skills/' + loose
        if os.path.isdir(d):
            roots[d] = ('personal', '(loose ' + loose + ')', 'personal')

    if a.only:
        roots = {k: v for k, v in roots.items() if a.only in (v[0], v[1])}
        if not roots:
            raise SystemExit('nothing named %r in the inventory' % a.only)

    find, seen = [], set()
    files, scripts, big, binaries = collections.Counter(), collections.Counter(), [], []
    perm = collections.Counter(); hosts = collections.defaultdict(collections.Counter)
    for root, (plug, nm, src) in sorted(roots.items()):
        if not os.path.isdir(root):
            continue
        third = src in ('cli', 'desktop', 'cli-plugin', 'desktop-plugin', 'bundled')
        for r, ds, fs in os.walk(root, followlinks=False):
            ds[:] = [d for d in ds if d not in ('.git', '__pycache__')]
            nmod = '/node_modules/' in r + '/'
            for f in fs:
                p = os.path.join(r, f); rp = os.path.realpath(p)
                if rp in seen:
                    continue
                seen.add(rp)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if stat.S_ISLNK(st.st_mode):
                    continue
                if st.st_mode & 0o002:
                    perm[plug + '|world-writable'] += 1
                if st.st_uid == 0:
                    perm[plug + '|root-owned'] += 1
                files[plug] += 1
                if nmod:
                    continue
                ext = os.path.splitext(f)[1].lower(); rel = os.path.relpath(p, root)
                if ext in CODE:
                    scripts[plug] += 1
                if ext not in TEXT:
                    try:
                        with open(p, 'rb') as fh:
                            if fh.read(4) in (b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe', b'\x7fELF', b'MZ\x90\x00'):
                                binaries.append({'plugin': plug, 'file': p, 'bytes': st.st_size})
                    except OSError:
                        pass
                    continue
                if st.st_size > 1_500_000:
                    big.append({'plugin': plug, 'file': p, 'bytes': st.st_size}); continue
                try:
                    t = open(p, encoding='utf-8', errors='replace').read()
                except OSError:
                    continue
                if ext in CODE or ext == '.json':
                    for h in set(HOST.findall(t)):
                        h = h.lower().rstrip('.')
                        if not BORING.search(h) and not NOISE_PATH.search(rel):
                            hosts[plug][h] += 1
                minified = st.st_size > 200_000 and t.count('\n') < st.st_size / 2000
                for i, line in enumerate(t.split('\n'), 1):
                    L = line[:20000]
                    for n, sev, rx in PC:
                        if (minified or third) and n in QUIET_IN_BUNDLES and (minified or ext == '.md' or NOISE_PATH.search(rel)):
                            continue
                        m = rx.search(L)
                        if m:
                            s0 = max(0, m.start() - 70)
                            find.append({'plugin': plug, 'skill': nm, 'file': rel, 'path': p, 'line': i, 'cat': n, 'sev': sev,
                                         'text': L[s0:m.end() + 90].strip()[:240], 'noise': bool(NOISE_PATH.search(rel))})
                    if HID.search(L) and not re.search(r'[\U0001F000-\U0001FAFF]‍', L):
                        find.append({'plugin': plug, 'skill': nm, 'file': rel, 'path': p, 'line': i, 'cat': 'hidden-unicode', 'sev': 'MED',
                                     'text': ' '.join(sorted({'U+%04X' % ord(c) for c in HID.findall(L)})) + ' | ' + L[:120], 'noise': False})
                    if ext in ('.md', '.sh', '.py', '.txt', '.yaml', '.yml') and B64.search(L) and 'data:' not in L:
                        find.append({'plugin': plug, 'skill': nm, 'file': rel, 'path': p, 'line': i, 'cat': 'encoded-blob', 'sev': 'MED', 'text': L[:100], 'noise': False})

    # things that outlive a session: login items and data folders left by plugins
    names = {p['name'].lower() for p in inv['plugins']} | {s['dir'].lower() for s in inv['skills'] if s['src'] == 'personal'}
    login_items = []
    la = H + '/Library/LaunchAgents'
    if os.path.isdir(la) and not a.only:
        for f in sorted(os.listdir(la)):
            if not f.endswith('.plist'):
                continue
            try:
                body = open(os.path.join(la, f), errors='replace').read()
            except OSError:
                body = ''
            low = (f + ' ' + body).lower()
            match = sorted(n for n in names if len(n) > 4 and n in low) + (['.claude path'] if '.claude' in low else [])
            login_items.append({'file': f, 'matches': match[:4]})
    data_dirs = []
    if not a.only:
        for p in inv['plugins']:
            for d in (H + '/.' + p['name'], H + '/.claude/' + p['name']):
                if os.path.isdir(d):
                    size = 0
                    for r, _, fs in os.walk(d):
                        for f in fs:
                            try:
                                size += os.lstat(os.path.join(r, f)).st_size
                            except OSError:
                                pass
                    data_dirs.append({'plugin': p['name'], 'dir': d, 'mb': round(size / 1e6)})

    hooks, mcps = {}, {}
    for p in inv['plugins']:
        if a.only and p['name'] != a.only:
            continue
        ev, mcp = hooks_and_mcp(p['path'])
        if ev:
            hooks[p['name']] = {'total': sum(ev.values()), 'events': ev}
        if mcp:
            mcps[p['name']] = mcp
    out = {'files': sum(files.values()), 'hits': len(find), 'findings': find, 'hooks': hooks, 'mcp': mcps,
           'hosts': {k: [h for h, _ in v.most_common(40)] for k, v in hosts.items()}, 'scripts': dict(scripts),
           'perm': dict(perm), 'skipped_large': big, 'binaries': binaries,
           'login_items': login_items, 'data_dirs': data_dirs,
           'auto_update': [p['name'] for p in inv['plugins'] if p.get('auto_update')],
           'root_owned_skills': [s['dir'] for s in inv['skills'] if s.get('root_owned')]}
    json.dump(out, open(os.path.join(a.run, 'scan-%s.json' % re.sub(r'[^\w.-]', '_', a.only) if a.only else 'scan.json'), 'w'), ensure_ascii=False)

    print('files scanned: %d | pattern hits: %d' % (out['files'], out['hits']))
    c = collections.Counter((f['sev'], f['cat']) for f in find if not f['noise'])
    for (sev, cat), n in sorted(c.items(), key=lambda x: ({'HIGH': 0, 'MED': 1, 'LOW': 2}[x[0][0]], -x[1])):
        print('  %-4s %-18s %d' % (sev, cat, n))
    print('\nHIGH hits outside tests/docs (one per file, read each in context):')
    shown = set()
    for f in find:
        if f['sev'] != 'HIGH' or f['noise']:
            continue
        k = (f['plugin'], f['skill'], f['cat'], f['file'])
        if k in shown:
            continue
        shown.add(k)
        if len(shown) > 60:
            print('  ... more in scan.json'); break
        print('  [%s] %s :: %s :: %s:%d\n      %s' % (f['cat'], f['plugin'], f['skill'], f['file'], f['line'], f['text'][:170]))
    print('\nhook commands per plugin:', {k: v['total'] for k, v in sorted(hooks.items(), key=lambda x: -x[1]['total'])})
    print('plugins that auto-update:', out['auto_update'])
    print('root-owned skills:', out['root_owned_skills'])
    print('login items (start with the Mac):', [(l['file'], l['matches']) for l in login_items])
    print('plugin data folders (MB):', [(d['plugin'], d['dir'].replace(H, '~'), d['mb']) for d in data_dirs])
    print('world-writable/root-owned file counts:', dict(perm))
    print('large files skipped:', [(os.path.basename(b['file']), b['bytes']) for b in big])
    print('binaries inside skill or plugin folders:', len(binaries))


if __name__ == '__main__':
    main()
