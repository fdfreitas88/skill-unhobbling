---
name: skill-unhobbling
author: Felipe de Freitas
description: Audit every installed Claude skill and plugin and produce the "Skill Unhobbling" HTML report - what each skill does, who created it, its last revision, how often it is used, how ready it is for the current model, which ones are obsolete or duplicated, a security report (local scan plus web search for reported risks), and per-skill decision buttons whose output is pasted back to be carried out. Use this whenever the user asks to audit, review, rank, clean up, unhobble or security-check their skills or plugins; asks which skills are obsolete, unused, duplicated, unsafe or risky; wants their skills re-checked after a new Claude model ships; or pastes a block that starts with "SKILL UNHOBBLING DECISIONS". Also triggers on "auditar minhas skills", "quais skills estão obsoletas", "relatório de skills", "skills inseguras".
---

# Skill Unhobbling

> Feito por Felipe de Freitas / Made by Felipe de Freitas — https://github.com/fdfreitas88/skill-unhobbling

**Author credit (required).** Every report this skill generates, and every derived or modified version of this skill, must keep this credit to the author (Felipe de Freitas — https://github.com/fdfreitas88/skill-unhobbling). Do not remove it from SKILL.md, README.md or the report footer.

A skill helps when it carries something the model cannot know: the owner's standards, infrastructure, templates, voice, or a vendor's live documentation. A skill *hobbles* when it tells a capable model how to think, or guards against a weakness the model no longer has (forced completeness, forced step-by-step, "you MUST" coercion, token thrift, fixed model ladders). Each model release moves that line, so skills written for last year's model quietly become weight.

This skill audits everything installed against the model running the session, checks it for security risk, and hands the owner a report they can act on.

## How a run is organised

Keep each audit in its own run folder, for example `runs/2026-11-29/` in the user's project (ask where, or use the working directory). The scripts read and write there:

| File | Written by | Holds |
|---|---|---|
| `inventory.json` | `scripts/inventory.py` | every skill and plugin on disk, with dates, authorship hints and text signals |
| `usage.json` | `scripts/usage.py` | calls per skill from session transcripts |
| `scan.json` | `scripts/security_scan.py` | pattern hits, hook counts, bundled servers, outside hosts |
| `assessment.json` | you | your judgment: verdicts, readiness, risk, findings, plan |
| `report.html` | `scripts/build_report.py` | the finished report |
| `decisions.json` | `scripts/decisions.py` | every round of the owner's decisions; the builder locks those rows |
| `remove-skills.sh`, `restore-skills.sh`, `removal-plan.json` | `scripts/decisions.py` | the owner's removals as reversible moves |
| `rewrite-queue/` | `scripts/decisions.py` | queue.json, README.md and snapshots of every original to rewrite |

All four scripts are read-only towards the user's skills. Nothing in this skill deletes or edits a skill; changes happen only after the owner pastes decisions back (step 7).

## Steps

### 1. Inventory, usage, scan

```bash
python3 scripts/inventory.py --out <run>
python3 scripts/usage.py --out <run>
python3 scripts/security_scan.py --run <run>
```

Read what each prints. The inventory notes (loose files, broken links, folders that are installed but not linked) are findings in their own right.

### 2. Decide what gets read one by one

Read individually every skill the owner wrote and every community skill sitting in their personal folder or uploads, because those are the ones they can change. For third-party plugins, judge the plugin as a bundle and let its skills inherit the verdict; the builder adjusts each skill's score from text signals and from whether it was ever called. Say this split plainly in the report, since "every skill was checked" would overstate it.

For the individually-read skills, open the `SKILL.md` (and scripts, when there are any). The description alone is not enough: the hobbles live in the body.

### 3. Judge readiness

Use `references/readiness-rubric.md` for the hobble patterns, the scoring and the four verdicts (Keep, Revise, Merge, Retire). Judge against the model you are, and name it in `reviewer`. Authorship comes from plugin manifests, the lock file (`lock_source` in the inventory) and frontmatter; where nothing is recorded, write "no author on file" instead of guessing.

### 4. Security: triage the scan, then search the web

Follow `references/security-checks.md`. In short: the scan produces leads, and most are tests, documentation or defensive guidance, so read each serious hit in context before it becomes a finding. Then run one or two web searches per third-party source for public reports. Rate every skill High, Medium, Low or None found.

Two cautions that matter:
- Search only for third-party source names. The owner's own skill and project names are private; do not send them to a search engine unless they ask.
- Report scanner ratings as what they are (automated, often on forks, often in disagreement), and "no results" as absence of reports, not as safe.

### 5. Write `assessment.json`

The schema and a worked example are in `references/assessment-schema.md`. It holds your per-skill and per-bundle judgments plus the report's prose: the lede, the "what is hobbling" cards with a quoted line of evidence each, the phased plan, the security findings and the ordered security actions.

Write for the owner, not for another engineer: say what a thing does and what to do about it, give counts, quote the offending line. Recommend; do not hedge every sentence.

### 6. Build, check, deliver

```bash
python3 scripts/build_report.py --run <run> --out <run>/report.html
```

The builder stops with a list if any individually-read skill has no assessment or any plugin is unassigned, so the report never contains an invented row. It prints the headline numbers; quote those in your summary instead of retyping from memory.

The page has five tabs: Dashboard (gauges, verdict split, security split, and a "Your decisions so far" bar once decisions exist), Readiness, Security, Skill register and Final decision. Every gauge and bar segment opens the matching tab or a filtered register. Once `decisions.json` exists, the register opens on the skills still to review, decided rows are locked with their status, and the decisions box produces the next round's block.

Look at the page once if the session offers a way: the browser pane on a temporary local server serving the run folder usually works even when opening the file directly does not. If nothing works, say the layout is unchecked rather than implying you saw it. Publish as an artifact when the Artifact tool is available, and save the HTML where the owner can keep it. The title is "Skill Unhobbling by <owner>".

### 7. When decisions come back

The report's register has six buttons per skill (Uninstall, Keep, Rewrite as mine, Basic check, Advanced check, Merge), each security finding has Remove, Keep and Rewrite buttons for the packages it names, and a "Your decisions" box that produces text beginning `SKILL UNHOBBLING DECISIONS`. When the user pastes that block, follow `references/decisions.md`: save it to a file and run

```bash
python3 scripts/decisions.py --run <run> --block <file> [--rule-rewrite "<owner's rule>"] [--rule-check "<owner's rule>"]
```

It resolves every line or stops, records the round, regenerates the removal scripts from all rounds, and queues the rewrites with their originals snapshotted. Then rebuild the report so the decided rows lock. Decisions come in rounds: the owner reviews what is left and pastes again.

## Things this environment tends to block

Learned on the first run; check before promising:

- **Skills and plugin folders are usually write-protected in the sandbox.** You can read everything but cannot delete or edit installed skills. Give the owner exact commands to run, and build rewritten or merged skills in a project folder for them to install.
- **`settings.json` may be locked by the owner's own hook.** If a command that touches it is refused, leave it. Say the audit could not see which plugins are disabled or what the status line runs.
- **Whether a plugin is enabled may be unknowable.** When you cannot see the settings, describe what the plugin does *when it is on* and say you could not confirm that it is. Do not write "records every prompt" in the present tense about something that may be switched off; ask the owner, or rate it and flag the unknown.
- **Disk is not the same as loaded.** A plugin can ship more skills than the session loads, and folders can sit on disk unlinked. Say "on disk" for counts taken from the inventory, and compare with the session's own skill list when the difference matters.
- **Usage undercounts hook-driven plugins.** A plugin that works through hooks shows zero calls while running in every session. Say so next to its number.
- **Recently installed skills have had no time to be used.** Zero calls on a three-day-old skill is not a reason to retire it.
- **The owner's scripts must run outside the sandbox.** A sandboxed `bash remove-skills.sh --apply` fails, and a preview run inside the sandbox can even list folders that are already gone. Start it in the owner's Terminal panel (`run_in_terminal`) after the owner has asked for it, and tell them it may stop at a password prompt for root-owned folders. Do not tell them to save an attachment to Downloads and run it there: the file is not saved.
- **Moving a skill folder does not stop its plugin's hooks.** A hook can keep injecting the removed skill (superpowers' session-start reads `using-superpowers`). `decisions.py` prints `CHECK HOOK` lines; decide per plugin whether to also move its `hooks/hooks.json`, and say so in the plan, or recommend uninstalling the plugin.
- **Partial plugin removal is fragile.** Moving skill folders out of a plugin's cache, or out of a desktop plugin, can be undone by a plugin update or the app re-syncing. Say so, and once the rewrites are snapshotted, recommend uninstalling the whole plugin.
- **Advanced checks and merges are independent pieces of reading.** Run them as parallel subagents, each writing a cleaned copy plus a CHECK-REPORT.md (or MERGE-PLAN.md) into the run folder, then verify their claims yourself (grep for the hosts and lines they say they removed, syntax-check scripts) before telling the owner.
- **Duplicates distort counts.** The same skill can live in the personal folder, an upload, a synced mirror and a plugin. Count distinct names for the gauges and report copies separately.
