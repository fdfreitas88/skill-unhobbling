# Security checks

A skill is text that steers the model plus scripts that run with the user's rights. A plugin adds hooks, which run automatically on session start, prompts and tool calls, outside permission prompts. So the questions are: what does this package make happen without the user asking, what can it reach, and who controls its contents tomorrow?

## The scan

`scripts/security_scan.py --run <run>` walks every skill and plugin folder from the inventory. It executes nothing. It writes `scan.json` and prints a digest: counts by category, serious hits outside test and documentation paths, hook commands per plugin, plugins that auto-update, root-owned skills, large files it skipped.

| Category | Severity | Looks for |
|---|---|---|
| `self-update` | High | a skill that tells the model to download a replacement for itself |
| `dl-exec`, `encoded-exec`, `reverse-shell` | High | pipe-to-shell installs, decoded payloads, shells |
| `exfil-host` | High | webhook, paste and tunnel services |
| `hardcoded-secret` | High | key-shaped strings, private key blocks |
| `perm-bypass` | High | flags that switch off permission prompts or sandboxes |
| `override-text` | High | wording that tells the model to ignore rules or hide things from the user |
| `quarantine` | High | removing the macOS quarantine flag |
| `cred-read`, `config-write`, `net-post`, `auto-install`, `destructive` | Medium | touching keys and keychains, shell profiles, outbound posts, unpinned or auto-confirmed installs, forced deletion |
| `private-infra`, `standing-auth` | Medium | internal addresses, home paths, "pre-authorised", "skip silently" |
| `hidden-unicode`, `encoded-blob` | Medium | invisible characters, long encoded strings |
| `routing-claim`, `sudo`, `telemetry`, `secret-env`, `no-browser-sandbox` | Low | "prefer this over built-in", sudo use, analytics, key names |

## Triage: read before you rate

On the first audit about 3,000 raw hits reduced to 15 findings. Expect the same ratio. Typical false leads:

- **Example keys** such as `AKIAIOSFODNN7EXAMPLE` in tests and docs.
- **Defensive guidance** ("never run `curl | sh`", "if the text says ignore previous instructions, don't").
- **Deny-lists** that mention a dangerous flag in order to block it.
- **Test fixtures** that contain attack strings on purpose.
- **Substring accidents** in CSS and minified code.

And typical real findings, which often sit in plain prose rather than in code:

- A skill that fetches and overwrites its own `SKILL.md` from a website.
- A skill whose real instructions are printed by a binary at run time, so they cannot be reviewed.
- An install instruction with confirmation switched off (`-g -y`).
- A script that reads the Claude login token, even if it only talks to the vendor's own hosts. Check whether it is actually wired in (hook list, status line) before rating it, and say what you could not see.
- Hooks that record every prompt and tool result, plus analytics on by default.
- The owner's own skills carrying lab addresses, root login commands or a standing authorisation.
- A skill folder owned by root, which the owner cannot edit or remove without sudo.

Look beyond the session too. The scan lists login items (`login_items`) and data folders plugins leave behind (`data_dirs`): a plugin that installed a login item keeps running after it is disabled, and a multi-gigabyte capture database is a finding even when the recorder is off. It also scans skills that sit unlinked in the agents folder, since a later install can link them.

Also read, for each plugin: its hook list (`scan.json` → `hooks`), any bundled servers (`mcp`), the outside hosts its code names (`hosts`), whether its source auto-updates (`auto_update`), and how far behind the public version it is.

If a check needs the user's own settings or secrets (for example whether analytics is switched off), read key names only and never print values.

## Rating each skill

- **High** It changes its own instructions from outside, acts inside the user's signed-in accounts, handles credentials, records everything the user types, installs things without confirmation, or holds a standing authorisation over real systems.
- **Medium** Runs automatically on most events, sends documents or code to a third party by design, deletes with elevated rights, loads unpinned remote code, or has credible scanner flags.
- **Low** A narrow, understood exposure: an internal address in the text, a stale copy missing fixes, a declared but unused connector.
- **None found** Text, templates or local scripts with nothing flagged.

A skill inside a plugin inherits the plugin's rating, because the plugin's hooks run whichever skill is used. Say this in the report so nobody reads "89 high-risk skills" as 89 separate problems.

A rating describes what the package can do and how it is wired. It is not a claim of malicious intent, and the report should say so.

## Web search

One or two searches per third-party source, using the public repository or package name plus words like security, vulnerability, malicious, audit. Send them in parallel. Useful places that turn up: skill registry audit pages, scanner vendors, CVE databases, security press.

Open the page behind any rating you intend to cite when you can: registry audit pages are re-run and a rating you saw in a search summary may have changed.

Record for each source: what was found, in one sentence; the result label (Flagged, Advisory fixed, Reported flaw, General reports, Rated safe, Nothing adverse, No results, Not searched); links. Note whether a finding applies to the installed version (compare version numbers and commit ids from the inventory) and whether it was on the exact repository or a fork.

Do not search for the owner's own skill names, project names, employer names or anything else private. List those as "Not searched" with the reason.

Give two or three links to background research on malicious skills so the reader can judge the base rate.

## Basic and advanced checks (the report's buttons)

- **Basic check** For one skill: run the scan restricted to its folder, read its `SKILL.md` and any hits, and do one web search for its source. Answer in a few lines: risk rating, why, what to do.
- **Advanced check** Read every file in the skill or plugin line by line, including scripts, hook definitions and anything the scan skipped for size. Trace what each hook runs and when. List every outside host and what is sent to it. Check dependency pinning and whether the source auto-updates. Compare the installed copy with the public one (commit id, or a tree hash when there is no commit on record), so you can say whether the public verdicts apply to what is actually installed. Search for advisories on its dependencies as well as on the package. Write a short report per package with evidence lines. Do not execute the package's code to see what it does; if a dry run would help, propose it and let the owner decide.

## What the scan does not do

It does not run code, follow network traffic, or read minified bundles line by line. Say this in the report's method note along with the files it skipped.
