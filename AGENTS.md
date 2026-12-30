# se-dev-audio

The se-dev-audio agent skill: making, wiring and reviewing sounds for any Space Engineers 1 mod.

This repo is local only (no remote) and not installed in any agent skill folder until the owner has reviewed it. Don't push it, publish it or add it to a sync script before they say so.

## Agent skills

### Required skills

Load skills with the Skill tool before you read or edit what they cover, in every task, follow-ups included.

Baseline, loaded first for any task here:
- `writing-for-agents`: every file here: this repo is a skill other agents load.

Triggers, loaded only when your task hits them:
- When you read or edit the Python tools (`scripts/`, `tools/`, `tests/`), load `python-guidelines`.
- When you check a claim about how the game plays sounds, load `se-dev-game-code`.
- When you check a claim about WeaponCore, load `se-dev-weaponcore`.

## Rules

- **The reader makes any mod,** in any setting or era, on no particular server, without our files. No server, mod, player, author or sound library names, no cue or file names from a real mod, no local paths, no licence details of particular people.
- **Tags**: [HARD] needs a `file:line` citation in the game's source (name the game version) or WeaponCore's; everything else is [SOFT].
- **Taste is a default.** Write what a listener preferred as a starting point to check by ear, never as a law or as one person's verdict.
- **Every method runs on any files:** describe the steps, or add a script that needs only Python and the Mod SDK.
- **WeaponCore wiring** (which definition field plays what) belongs in `se-dev-weaponcore`; name that skill, don't copy it.
- **No audio files and no pasted game code** in this repo.
- **Size budgets**: `python tools/check_skill.py` must pass (limits in its docstring); split a reference that outgrows them into an index plus parts.
- Before committing, run `python -m unittest discover tests` and `python tools/check_skill.py`.
- Releases follow `VERSIONING.md`.
