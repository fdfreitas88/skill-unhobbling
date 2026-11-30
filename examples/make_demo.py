#!/usr/bin/env python3
"""Build a demo report from entirely fictional data (no real skills, people or paths).
Usage: python3 examples/make_demo.py <out-dir>   -> writes demo-run/ and demo-report.html"""
import json, os, random, sys, subprocess
random.seed(7)
out = sys.argv[1] if len(sys.argv) > 1 else 'demo'
run = os.path.join(out, 'demo-run'); os.makedirs(run, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))

def sk(name, desc, src, plugin, lines, shout=0, coerce=0, old=None, rev='2026-10-02'):
    return dict(name=name, dir=name, desc=desc, src=src, plugin=plugin, lines=lines, shout=shout, coerce=coerce,
                oldmodels=old or [], head='# ' + name, revised=rev, mtime=rev)

own = [('invoice-formatter', 'Formats invoices in the company template.', 120, 0, 0, None),
       ('weekly-report', 'Builds the weekly status report from notes.', 210, 3, 4, None),
       ('brand-voice', 'Rewrites text in the house voice.', 90, 0, 0, None),
       ('meeting-notes', 'Turns raw meeting notes into action items.', 160, 2, 3, None),
       ('step-by-step-coach', 'Forces numbered steps for every answer.', 300, 6, 7, ['claude-2']),
       ('sql-style-guide', 'Applies the team SQL conventions.', 140, 0, 0, None)]
comm = [('pdf-helper', 'Extracts text and tables from PDF files.', 340, 1, 1, None),
        ('slide-maker', 'Creates slide decks from an outline.', 280, 2, 2, None),
        ('prompt-tuner', 'Scores a prompt and rewrites it shorter.', 220, 4, 5, ['gpt-3.5']),
        ('commit-writer', 'Writes conventional commit messages.', 80, 0, 0, None),
        ('regex-buddy', 'Explains and builds regular expressions.', 110, 0, 0, None),
        ('changelog-gen', 'Generates a changelog from git history.', 130, 0, 1, None),
        ('todo-triage', 'Sorts a to-do list by urgency.', 100, 1, 2, None)]
bundleA = [('plan-first', 'Forces a written plan before any code.', 180, 5, 6, ['claude-2']),
           ('tdd-loop', 'Runs a test-first loop for every change.', 260, 2, 3, None),
           ('debug-trace', 'Guides a structured debugging session.', 190, 1, 1, None),
           ('review-pass', 'Reviews a diff for bugs and style.', 150, 0, 1, None),
           ('ship-it', 'Opens a pull request and watches CI.', 120, 0, 0, None),
           ('brainstorm', 'Explores options before building.', 140, 3, 4, None)]
bundleB = [('stand-up', 'Summarises yesterday and today.', 70, 0, 0, None),
           ('okr-writer', 'Drafts objectives and key results.', 130, 1, 1, None),
           ('retro-board', 'Runs a retrospective board.', 110, 0, 0, None),
           ('roadmap-sync', 'Keeps the roadmap doc in sync.', 160, 2, 2, None),
           ('release-notes', 'Writes customer-facing release notes.', 100, 0, 0, None)]
skills = [sk(n, d, 'personal', '', l, s, c, o) for n, d, l, s, c, o in own + comm]
skills += [sk(n, d, 'plugin', 'flowkit', l, s, c, o) for n, d, l, s, c, o in bundleA]
skills += [sk(n, d, 'plugin', 'teamwork', l, s, c, o) for n, d, l, s, c, o in bundleB]
plugins = [dict(name='flowkit', auto_update=True, skills=len(bundleA), commands=2),
           dict(name='teamwork', auto_update=False, skills=len(bundleB), commands=0)]
json.dump(dict(generated='2026-11-29', skills=skills, plugins=plugins, notes=[]), open(run + '/inventory.json', 'w'))
names = [n for n, *_ in own + comm + bundleA + bundleB]
usage = {}
for n in names:
    if random.random() < .55:
        pre = 'flowkit:' if n in [x[0] for x in bundleA] else ('teamwork:' if n in [x[0] for x in bundleB] else '')
        usage[pre + n] = dict(count=random.randint(1, 40), last='2026-11-%02d' % random.randint(1, 28))
json.dump(dict(window=dict(first='2026-09-01', last='2026-11-29'), sessions=84, names=usage), open(run + '/usage.json', 'w'))
json.dump(dict(files=212, hits=9, hooks={'flowkit': dict(total=3), 'teamwork': dict(total=0)}, auto_update=['flowkit'], root_owned_skills=[]),
          open(run + '/scan.json', 'w'))

def ent(does, author, ready, verdict, action, mine=False, risk='None found', note='Text only; nothing flagged.', rec=''):
    return dict(does=does, author=author, mine=mine, readiness=ready, verdict=verdict, action=action, risk=risk, risk_note=note, merge_into='', recommend=rec)
A = dict(owner='Ana Demo', date='2026-11-29', reviewer='Claude (demo)', security_reviewer='Claude (demo)',
         lede='You have {total} distinct skills installed (all fictional, for this demo). You called {used} of them. {exposed} sit inside packages you should decide on.',
         skills={}, bundles={
             'flowkit': dict(label='flowkit', author='Example Labs', revised='v2.1.0, updated 12 Oct', plugins=['flowkit'], readiness=55, mode='revise-used',
                             holds_back='Injects a must-follow rule into every session.', plan='Update it or remove the start-up hook.', risk='Medium',
                             risk_note='Start-up hook injects override text each session.'),
             'teamwork': dict(label='teamwork', author='Sample Co', revised='v1.0.4, unchanged since 3 Mar', plugins=['teamwork'], readiness=80, mode='keep-used',
                              holds_back='Nothing significant.', plan='Keep what you use; retire the rest.')},
         hobbles=[dict(title='Forced step-by-step written for older models', body='step-by-step-coach makes every answer a numbered list, which costs tokens and hides the answer.', quote='You MUST answer in numbered steps, always.')],
         plan=[dict(eyebrow='First · about an hour', title='Remove what nobody calls', items=[['Uninstall unused skills.', 'They add text to every session.']])],
         rule='If a skill only tells the model how to think, it is weight; if it carries your standards or templates, keep it.',
         security=dict(searches=12, clean=['No real secrets. Every key-shaped string was a documented example.'],
                       findings=[dict(s='Medium', w='flowkit', src='Scan', t='Start-up hook overrides instructions', d='The plugin runs a hook at session start that injects a long must-follow rule.', e='echo "You MUST invoke a skill before answering"', a='Update the plugin or disable the hook.', targets=['flowkit'])],
                       web=[dict(p='example-labs / flowkit', h='plugin flowkit', r='Advisory', d='A public advisory notes the plugin auto-updates from its main branch.', l=[{'t': 'Example advisory', 'u': 'https://example.com/advisory'}])],
                       context=[dict(t='Example registry study', u='https://example.com/study')], steps=[['Disable auto-update on flowkit.', 'It pulls new code without review.']]),
         method_notes=['Demo data: every name, number and finding here is fictional. Nothing on disk was read or changed.'])
for n, d, l, s, c, o in own:
    bad = n == 'step-by-step-coach'
    A['skills'][n] = ent(d, 'Ana Demo', 35 if bad else 85, 'Revise' if bad else 'Keep', 'Drop the forced steps.' if bad else '', mine=True)
for n, d, l, s, c, o in comm:
    bad = n in ('prompt-tuner', 'todo-triage')
    A['skills'][n] = ent(d, 'Community author', 45 if bad else 80, 'Merge' if n == 'todo-triage' else ('Revise' if bad else 'Keep'),
                         'Overlaps with weekly-report.' if n == 'todo-triage' else ('Update the goal.' if bad else ''), rec='uninstall' if n == 'todo-triage' else '')
json.dump(A, open(run + '/assessment.json', 'w'), indent=1)
D = [dict(action='uninstall', scope='personal', name='todo-triage'), dict(action='rewrite', scope='personal', name='step-by-step-coach'),
     dict(action='rewrite', scope='personal', name='prompt-tuner'), dict(action='keep', scope='personal', name='invoice-formatter'),
     dict(action='keep', scope='personal', name='brand-voice'), dict(action='keep', scope='personal', name='sql-style-guide'),
     dict(action='uninstall', plugin='teamwork', name='retro-board'), dict(action='uninstall', plugin='teamwork', name='stand-up'),
     dict(action='keep', plugin='flowkit', name='review-pass'), dict(action='uninstall', plugin='flowkit', name='plan-first')]
json.dump(dict(decided='2026-11-29', round=1, decisions=D), open(run + '/decisions.json', 'w'))
subprocess.check_call([sys.executable, os.path.join(HERE, '..', 'scripts', 'build_report.py'), '--run', run, '--out', os.path.join(out, 'demo-report.html')])
