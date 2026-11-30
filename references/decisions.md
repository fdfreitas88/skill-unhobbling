# Carrying out pasted decisions

The report's "Your decisions" box produces text like this:

```
SKILL UNHOBBLING DECISIONS (report of 29 Nov 2026). Please carry these out.

UNINSTALL (200 skills)
- plugin octo (all 54 skills)
- find-skills (Community skills in your folder)

KEEP AS IS (3 skills)
- ego-browser (Community skills in your folder)

REWRITE AS MY OWN SKILL (8)
- prompt-optimizer (Your skills and plugins)

SECURITY CHECK, BASIC (2)
SECURITY CHECK, ADVANCED (40)

MERGE (7)
- into "ui-audit": interface-audit-lite (...), ui-audit-approval-loop (...)
```

Find the run folder for that report date, save the pasted block to a file there (`decisions-round<N>.txt`) and run `scripts/decisions.py --run <run> --block <file>`. It resolves every line against the report's rows and `inventory.json` and stops on anything it cannot resolve; ask about those, never guess a path. If the owner states rules for rewrites or checks ("doing only my own work", "nothing sends my data elsewhere"), pass them as `--rule-rewrite` / `--rule-check` so they are stored in the queue and applied to every item.

Decisions come in rounds. Round 1 is usually the clear-cut removals and rewrites; the owner then reviews what is left in the rebuilt report and pastes round 2. `decisions.json` keeps every round; rows already decided are locked in the report and left out of the next block.

Start by restating what you understood in a few lines (counts per action), then work in this order: security checks first, because their results can change the other decisions; then uninstalls; then merges and rewrites.

## Uninstall

`decisions.py` writes `remove-skills.sh` and `restore-skills.sh` covering every round. Run the preview, then, once the owner asks for it, start `bash remove-skills.sh --apply` in the owner's Terminal panel (it runs outside the sandbox; the session's own shell cannot write to the skills folders). Root-owned folders make it stop at a password prompt: tell the owner to type it there. Afterwards verify from the session: every planned path gone, `manifest.tsv` line count, whole plugins uninstalled.

The rules the script follows, which also apply to anything you write by hand: prefer reversible removal: move each folder into a dated backup folder (for example `~/skill-backups/2026-11-29/`) instead of deleting it, and show what would move before anything does. Offer permanent deletion only when the owner asks for it, and say that it is permanent. For each item give the exact command, one per line so each can be run on its own:

- **Whole plugin** the plugin manager's uninstall for that plugin and source. Mention any data folder it leaves behind (a memory database, a cache) and ask whether to remove that too.
- **Personal skill** remove the folder under the skills directory and, when it is a symlink, the real folder it points to. List every copy the inventory shows (personal, agents folder, upload, synced mirror) so no copy survives to answer in its place.
- **Uploaded skill** these live in the user's account; tell them where to remove it in the app.
- **Root-owned folder** needs sudo; say so.

Before giving a delete command for anything the report rated Keep or that was used recently, point that out once and carry on with what they asked.

Act on the `CHECK HOOK` lines it prints: a plugin hook that names a removed skill may keep injecting it (superpowers' session-start injects `using-superpowers` whether or not the folder exists). For a hook whose only job is that injection, also move the plugin's `hooks/hooks.json`; otherwise tell the owner the hooks stay active and recommend uninstalling the plugin.

Afterwards, offer to re-run the inventory to confirm the result.

## Keep as is

The owner has seen the finding and decided the skill stays. Change nothing. Record the decision in the run folder (for example `decisions.json`) so the next audit shows it as accepted instead of raising it as new, and if the skill carries a High or Medium risk, restate in one line what they are accepting.

## Rewrite as my own skill

The goal is the owner's own version: their standards kept, the hobbles removed.

1. Read the whole original, including reference files and scripts.
2. Separate knowledge (standards, paths, templates, formats, limits) from instruction on how to think. Keep the first, drop or soften the second using `readiness-rubric.md`.
3. If the original is third-party, write a new skill in your own words that does the job the owner uses it for; do not copy its text, and keep its licence in mind for any script you carry over.
4. Apply the report's specific action for that skill.
5. Take out private infrastructure, addresses and standing authorisations; read them from a local config file or ask at run time.
6. Write the new skill into a project folder (not the installed location), show a short before-and-after summary, and give the install command.

If a skill-authoring skill is available in the session, use it for format and testing.

`decisions.py` queues each rewrite in `rewrite-queue/` with a snapshot of the original, so a plugin can be uninstalled before its rewrites are done. Order the queue by what the owner actually uses, and note per plugin which uninstall each finished batch unlocks. When the owner's rule leaves nothing of a skill (its whole job is an outside service, for example syncing to a vendor's cloud), say so and recommend moving it to Uninstall instead of rewriting.

## Security check, basic and advanced

Definitions are in `security-checks.md`. Report per package: rating, evidence, action. If an advanced check changes a rating, say what changed since the report.

When the owner asks for the fix as well ("remove anything suspicious, nothing sends my data elsewhere"), the check produces a cleaned copy next to its report: `checked/<skill>/skill/` and `checked/<skill>/CHECK-REPORT.md` with the rating before and after, each finding with file:line and a quoted line, what changed and what was kept. Typical fixes: servers bound to 127.0.0.1 only, remote scripts, fonts, images and beacons blocked in generated pages, uploads to outside APIs replaced by local work, standing authorisations replaced by a yes per action, embedded addresses and logins moved to a local config. The owner's own machines are not "elsewhere", but root logins and standing authorisations still go. Checks of several packages are independent: run them as parallel subagents and verify each claimed fix before reporting it.

## Merge

Skills that share a target become one skill.

1. Read every member. List what each contributes that the others lack.
2. Pick the base (the one the owner uses most, or the report's named survivor) and fold the unique parts in. Where the members contradict each other, say which version you kept and ask; never drop a rule silently.
3. Name the result with the target name. Write it into a project folder and give the install command plus the uninstall commands for the members it replaces.
4. A target of "(target not chosen)" means the owner clicked Merge without naming one: propose groupings and ask.

When members are third-party and the target is the owner's, treat it as a rewrite: new text, the owner's standards.

Merging can end in "no merge": when a member does a job nothing else covers, say so and return it to the open list. A personal copy of a skill that ships bundled with the app merges by removal once a diff shows it holds nothing the bundled one lacks.

## Installing what was produced

Write one `install-cleaned.sh` in the run folder for the checked and merged skills: back up each copy it replaces into the same `~/skill-backups/<date>/` layout and `manifest.tsv`, skip anything already installed, and preview by default. A plugin installed from the owner's own git repo is updated by copying the new files into that repo (refuse when its tree has uncommitted changes) so `git diff` shows the change before anything is committed. Desktop-app uploads are replaced by the owner in the app: build the upload zips (`.claude-plugin/plugin.json` plus `skills/<name>/`) and list the steps.

## After

Summarise what was done, what is waiting on the owner (commands to run), and suggest re-running the audit so the gauges show the new state.
