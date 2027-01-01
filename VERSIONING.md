# Versioning

Semantic Versioning (`MAJOR.MINOR.PATCH`). Record each release in the changelog below and in `pyproject.toml`, and tag it `vX.Y.Z`. Versions below 1.0.0 are drafts and get no tag.

## When to bump

- **PATCH**: corrections. A wrong citation, typos, wording, a script fault.
- **MINOR**: more coverage. New lessons, new checks or script options, new references, a recheck against a new game version.
- **MAJOR**: breaking changes for callers. Renamed or removed scripts, options or references.

## Rules

- Every claim keeps its tag: **[HARD]** only with a source citation; anything else is **[SOFT]**.
- A recheck of the citations names the game version, here and at the top of `references/game-sound.md`.
- `python tools/check_skill.py` and `python -m unittest discover tests` pass.

## Changelog

- **0.10.0** (2026-12-31): gun sounds fade with distance. Blend into every distant version, loops on WeaponCore guns included, and hold the volume so that the far version does most of the fading. Corrected: different silences in front of two blended files are an effect to offer, not a fault. `check_sounds.py` notes a one-shot that switches without a blend and reports a misspelled `DistanceCrossfade`. Also: far sounds start from each gun's own near shot, with a tail of its own sound where it dies too fast, and all takes of a fast gun come from one recording; checks against a real far recording, and jumps at the start of library recordings (`references/guns-and-blasts.md`, `references/making-sounds.md`).
- **0.9.0** (2026-12-30): first public version. New: distant versions for a whole set of guns, with starting values by size, and how to test the distances in game (`references/guns-and-blasts.md`); `distant_sounds.py --own-grain`, so that variants don't sound hollow together; `check_sounds.py` checks near, middle and far versions. Corrected: the second sound of a blend is cut off when its emitter plays again, and what that means for a fast gun with WeaponCore.
- **0.8.0** (2026-12-30): `scripts/distant_sounds.py` makes the versions a listener picked. New `--far-from far.wav` shapes the far version after a real far recording, with settings `bass` and `join`; without it no far version is made, and the filtered one is gone. Nothing computes an echo unless `echo=` asks for it without a recording. Recordings may have another sample rate. The default levels are -5 and -11 dB, and `length` is now the most, not the exact length. Lessons on real echo, far recordings and checking them: `references/guns-and-blasts.md`, "Middle and far versions of a single shot". Corrected: computed echo is no longer advised.
- **0.7.0** (2026-12-30): `scripts/distant_sounds.py --echo-from real.wav` takes the echo from a real recording the user supplies; without it nothing changes.
- **0.6.0** (2026-12-30): the intermediate default of `scripts/distant_sounds.py` is a listener's pick: the pop raised 6 dB, no computed echo (`echo=0` turns it on).
- **0.5.0** (2026-12-30): `scripts/distant_sounds.py` makes its echo from dense noise instead of copies of the pop, which rang and rattled; new setting `tail`, and `echo=-60` leaves only the filtered near sound.
- **0.4.0** (2026-12-30): prototype `scripts/distant_sounds.py`, which makes an intermediate and a far version of a near one-shot, and what recordings at middle range keep (`references/guns-and-blasts.md`, "Distant shots").
- **0.3.0** (2026-12-30): corrected: a running loop changes between near and far once per start, not each time its owner updates it, and a blend freezes. Added: several `DistantSound` entries (order, blends, range) and what WeaponCore does with them.
- **0.2.0** (2026-12-30): two new references: `game-systems.md` (ship, block, hit, character, ambience and music sounds, realistic sound, scripts, memory, what the game can't do) and `sound-design.md` (published practice with links, and where it disagrees with this skill). Corrected: when `D2` waves play, and where `SoundLimit` works. `check_sounds.py` also reports one file used as a loop and a one-shot, and stereo files in `D2` waves.
- **0.1.0** (2026-12-30): first draft for review. Split out of se-dev-weaponcore and rewritten for any mod: making sounds, guns and blasts, engines and machines, how the game plays sounds (game 1.211.019), and `scripts/check_sounds.py`.
