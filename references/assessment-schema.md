# assessment.json

The one file you write. `build_report.py` merges it with the three generated files. Every string is shown to the owner as plain text, so write finished sentences and no markup.

## Shape

```json
{
  "owner": "Ana",
  "date": "2026-11-29",
  "reviewer": "the model that judged readiness",
  "security_reviewer": "the model that did the security pass",
  "lede": "You have {total} distinct skills installed. You called {used} of them ... {exposed} sit inside packages you should decide on.",

  "aliases": {"old-skill-name": "current-skill-name"},
  "individual_plugins": ["my-own-plugin"],

  "skills": {
    "prompt-optimizer": {
      "does": "Scores a prompt on 13 criteria and rewrites it to use fewer tokens.",
      "author": "Ana Souza",
      "mine": true,
      "readiness": 60,
      "verdict": "Revise",
      "action": "Change the goal from fewer tokens to clear intent, context and success criteria.",
      "risk": "None found",
      "risk_note": "Text only; nothing flagged.",
      "merge_into": "",
      "recommend": ""
    }
  },

  "bundles": {
    "superpowers": {
      "label": "superpowers",
      "author": "Jesse Vincent",
      "revised": "v6.0.3, unchanged since 25 Jun",
      "plugins": ["superpowers"],
      "readiness": 45,
      "mode": "revise-used",
      "holds_back": "Injects a must-invoke rule into every session.",
      "plan": "Update it or remove the start-up hook.",
      "risk": "Medium",
      "risk_note": "Start-up hook injects override text every session.",
      "ignore_model_names": false,
      "skill_overrides": {"one-skill": {"k": "High", "kn": "why", "v": "Keep", "s": 80, "x": "action"}}
    },
    "anthropic-skills": {"label": "Bundled with the desktop app", "author": "Anthropic", "revised": "updates continuously", "readiness": 95, "mode": "all-keep", "holds_back": "Maintained with each model release.", "plan": "Keep."},
    "builtin": {"label": "Built into Claude Code", "author": "Anthropic", "revised": "ships with the app", "readiness": 100, "mode": "all-keep", "holds_back": "Written for the current model.", "plan": "Keep."}
  },

  "builtin": {"code-review": "Reviews a diff or PR for bugs."},

  "hobbles": [
    {"title": "Coercion written for models that ignored instructions", "body": "Which skill, what it does, what it costs.", "quote": "the offending line, verbatim"}
  ],
  "plan": [
    {"eyebrow": "First · about an hour", "title": "Remove what nobody calls", "items": [["Uninstall X.", "Why, in one sentence."]]}
  ],
  "rule": "One test the owner can apply to any future skill.",

  "security": {
    "searches": 23,
    "clean": ["No real secrets. Every key-shaped string was a documented example."],
    "findings": [
      {"s": "High", "w": "skill or plugin name", "src": "Scan + web", "t": "Short title", "d": "What it does and why it matters.", "e": "evidence line, verbatim and with private values shortened", "a": "What to do.", "targets": ["skill-folder-name", "plugin-name"], "l": [{"t": "Link label", "u": "https://..."}]}
    ],
    "web": [
      {"p": "owner / repo", "h": "what is installed from it", "r": "Flagged", "d": "One sentence.", "l": [{"t": "Source", "u": "https://..."}]}
    ],
    "context": [{"t": "Registry study", "u": "https://..."}],
    "steps": [["Delete A and B.", "They rewrite themselves."]]
  },

  "method_notes": ["Not covered. What this audit could not see, and that nothing was changed on disk."]
}
```

## Rules the builder enforces

- **`skills`** needs one entry for every skill in the personal folder, every upload, and every skill of a plugin listed in `individual_plugins`. The key is the skill's folder name. A missing entry stops the build and is listed.
- **`bundles`** must claim every other plugin. A bundle's `plugins` lists the plugin names it covers and defaults to the bundle's own key; use it to group related plugins under one row (for example several vendor plugins as one "knowledge-work" bundle). The key `anthropic-skills` covers skills bundled with the desktop app.
- **`security.findings[].targets`** names the skills (folder name, for individually-read skills) or plugins the finding is about. The report draws Remove, Keep and Rewrite buttons for each, so list every package the owner needs to decide on and leave it empty for findings about the estate as a whole.
- **`builtin`** lists skills that ship inside Claude Code and have no folder on disk. Take them from the session's skill list. It needs a `builtin` bundle entry.
- `verdict` is one of Keep, Revise, Merge, Retire. `risk` is one of High, Medium, Low, None found (default None found).
- `mode` is one of all-keep, all-revise, all-merge, all-retire, keep-used, revise-used.
- Security result labels in `web[].r`: Flagged, Advisory, fixed, Reported flaw, General reports, Rated safe, Nothing adverse, No results, Not searched.

## Optional fields

- `mine` true puts the skill under "Your skills and plugins"; otherwise it sits under "Community skills in your folder".
- `merge_into` pre-fills the merge target when the owner clicks Select recommended.
- `recommend: "uninstall"` makes Select recommended choose Uninstall for a skill whose verdict is Merge (a stale duplicate, for instance).
- `aliases` maps a skill's old name in transcripts to its current name so usage is not lost after a rename.
- `ignore_model_names` stops the automatic penalty for old model names in a bundle whose purpose is to talk to another model.
- In `lede`, `{total}`, `{used}` and `{exposed}` are replaced with the computed numbers. Elsewhere, type numbers yourself and take them from what the scripts printed.

## Good habits

- Keep private values out of evidence lines: shorten addresses and key file names (`root@10.0.…`).
- Every hobble card and every High finding quotes one line of evidence.
- The plan is a real sequence: what to remove first, what to rewrite next, what to settle after.
