# Readiness rubric

Readiness answers one question: if the model running this session loaded this skill today, would it do the job better or worse than without it?

## Hobble patterns

Each pattern lists what it looks like, why it now costs more than it gives, and what to do. The inventory script counts rough signals for several of them (`shout`, `coerce`, `cot`, `persona`, `tokens`, `modelname`, `oldmodels`); treat a count as a reason to read, not as a verdict.

| Pattern | What it looks like | Why it hobbles | Usual fix |
|---|---|---|---|
| Coercion | "You MUST", "no exceptions", "if there is a 1% chance", lists of forbidden rationalisations | Written for models that skipped instructions. A current model follows a plain sentence, and blanket force overrides judgment where the rule does not fit. | State the rule once with its reason. |
| Guards against old laziness | Bans on placeholders, "never truncate", pause-and-continue protocols | The failure it prevents is gone, and the protocol itself adds noise. | Delete. |
| Forced reasoning ritual | "Think step by step", mandatory hypothesis lists for every bug, five approval gates | The model already reasons this way. Rituals add turns and stop it skipping steps that do not apply. | Keep the output format and the one approval that protects the owner; drop the rest. |
| Persona hype | "You are a world-class senior…" | Adds nothing to capability. A real preference about tone is fine and is not this. | Replace with the concrete standard. |
| Token thrift | "Optimised for low context", "use as few tokens as possible", rewrite prompts shorter | Frontier models do better with full context and a clear goal. Thrift makes the model look at less than it can handle. | Aim at clarity of intent, context and success criteria. |
| Frozen model names | "Opus supervises, Sonnet implements", ladders by model name, tips tied to a version | The names age within months and can put an older model in charge of a newer one. | Name roles (supervisor, implementer, runner) and let the session model fill them. |
| Fixed recipes for taste | Exact fonts, shadows and layouts for every site | Produces sameness. Direction works better than a recipe. | One short note of the owner's real preferences. |
| Duplicating native ability | Skills for file organising, generic code review, finding skills, generic Python advice | The model or a built-in already does it; the copy only adds routing confusion. | Retire, or merge whatever is specific to the owner. |
| Written for another product | Skills addressed to a different agent or needing a tool this one lacks | It cannot work as written. | Retire. |
| Proactive interruption | "Surface a tip before the user asks", book-length files loaded on trigger | Costs attention and context on every match. | Keep as a reference document, not a skill. |
| Staleness | Unchanged for months while a maintained copy exists elsewhere | Misses fixes; the old copy may answer instead of the new one. | Remove the old copy. |

## What stays valuable

House standards and brand rules, private infrastructure and paths, templates and assets, scripts that do deterministic work, the owner's voice and limits, a preferred response format, vendor knowledge fetched live. A skill made mostly of these scores high even if it is old.

## Scoring (0 to 100)

Start at 100 and take points off for what you find. Rough anchors, not arithmetic:

- **85 to 100** Carries owner or vendor knowledge, short, no coercion. Nothing to change.
- **65 to 84** Sound core with one or two hobbles (a ritual, a duplicate copy, a fixed name).
- **40 to 64** The core is worth keeping but the framing works against the model, or the job is installed several times over.
- **Below 40** Mostly compensates for old weaknesses, duplicates a native ability, or was written for another tool.

For a third-party bundle, give one base score and one mode; the builder subtracts a little per skill for shouting, old model names, coercive phrasing and length.

## Verdicts

- **Keep** Leave as is.
- **Revise** Worth keeping, needs rewriting. The action says exactly what to change.
- **Merge** The job is worth doing but is installed more than once. Name the survivor, and set `merge_into` so the report can pre-fill the target.
- **Retire** Uninstall or disable. Used for hobbles with no core worth saving, exact duplicates, and things never called that the model does unaided.

Usage informs the verdict but does not decide it: a much-used skill with a harmful premise still needs revising, and say so directly.

## Bundle modes

`all-keep`, `all-revise`, `all-merge`, `all-retire` give every skill in the bundle that verdict. `keep-used` keeps the skills that were called and retires the rest; `revise-used` marks called skills Revise and retires the rest. Use the two "used" modes for large process bundles where the owner reaches for two or three skills.

## Writing the action

One or two sentences the owner can act on: what to remove, what to keep, what replaces it. Mention the evidence when it is striking ("your most-used own skill, 20 runs"). Avoid "consider" and "may want to".
