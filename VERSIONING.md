# Versioning

Semantic Versioning (`MAJOR.MINOR.PATCH`). Record each release in the changelog below and in `pyproject.toml`, and tag it `vX.Y.Z`. Versions below 1.0.0 are drafts under review and get no tag.

## When to bump

- **PATCH**: corrections. A wrong citation, typos, wording, a script fault.
- **MINOR**: more coverage. New lessons, new checks or script options, new references, a recheck against a new game version.
- **MAJOR**: breaking changes for callers. Renamed or removed scripts, options or references.

## Rules

- Every claim keeps its tag: **[HARD]** only with a source citation; anything else is **[SOFT]**.
- A recheck of the citations names the game version, here and at the top of `references/game-sound.md`.
- `python tools/check_skill.py` and `python -m unittest discover tests` pass.

## Changelog

- **0.1.0** (2026-12-30): first draft for review. Split out of se-dev-weaponcore and rewritten for any mod: making sounds, guns and blasts, engines and machines, how the game plays sounds (game 1.211.019), and `scripts/check_sounds.py`.
