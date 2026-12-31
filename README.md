# se-dev-audio

An agent skill for the sounds of any Space Engineers 1 mod: finding and building guns, explosions, hits, engines and machines, writing their audio definitions, encoding the files, and getting a verdict from someone who can hear them.

Every claim is tagged **[HARD]** (read in the game's source, with a `file:line` citation) or **[SOFT]** (measured, seen in play, judged by ear, or taken from a linked source). What sounds good is a starting point for your own ears, not a standard.

## Files

`SKILL.md` is a short map, small enough for agents that cut off long skills: the order of work, the faults that bite most, and which reference to read when. Each reference holds one topic and stays under about 5,000 tokens.

| Path | What it holds |
| :--- | :--- |
| [`SKILL.md`](./SKILL.md) | Order of work, the common faults, which reference to read when |
| `references/making-sounds.md` | Choosing recordings, building from layers, comb filtering, levels, asking a listener |
| `references/guns-and-blasts.md` | Shots, automatic fire, distant shots, explosions, hits by surface |
| `references/engines-and-machines.md` | Loops, near and far, pitch, several at once, when to write a script |
| `references/game-sound.md` | How the game plays sounds: cue fields, distance, `.xwm` and `.wav`, seamless loops, the limit of 128, pitch from a script |
| `references/game-systems.md` | What the game plays by itself (ships, blocks, hits, ambience, music), realistic sound, sounds from a script, memory, and what the game can't do |
| `references/sound-design.md` | Mixing, repetition, distance, loudness, warnings and invented weapons from published sources, each with its link |
| `scripts/check_sounds.py` | Checks a mod's sound files and audio definitions; checks near, middle and far versions; compares two sounds' length, peak and loudness (read-only) |
| `scripts/distant_sounds.py` | Makes an intermediate and a far version of a near one-shot sound, with an echo recording and a far recording that you supply |
| `scripts/how.py` | Prints the sections of the skill whose headings have the given words |
| `tools/check_skill.py` | Maintainer check: size budgets, frontmatter limits, every path and quoted section reference |
| `tests/` | Unit tests: `python -m unittest discover tests` |

## Install

Put the repo in a folder named `se-dev-audio` inside your agent's skills folder: the name must match the skill's `name`, since some agents skip a skill whose folder name differs.

```
git clone https://github.com/GV-Server-Mods/se-dev-audio.git
```

The scripts need Python 3.10 or later and nothing else. The two audio encoders the skill names come with the Space Engineers Mod SDK on Steam.

## Usage

```
python scripts/check_sounds.py <mod folder>
python scripts/check_sounds.py --compare source.wav loop.xwm
python scripts/distant_sounds.py shot.wav --out made --echo-from echo.wav --far-from far.wav
python scripts/distant_sounds.py shot.wav --out made --echo-from echo.wav --far-from far.wav --intermediate pop=8 --far bass=4 silence=1
python scripts/distant_sounds.py shot_a.wav shot_b.wav --out made --echo-from echo.wav --own-grain
python scripts/how.py distant shots
```

## Related skills

- [se-dev-weaponcore](https://github.com/GV-Server-Mods/se-dev-weaponcore): WeaponCore weapons, including which definition field plays which sound. `scripts/how.py` and `tools/check_skill.py` here are adapted from it.
- [CometWorks skills](https://github.com/CometWorks/skills): `se-dev-mod`, `se-dev-game-code` and others for general mod work.

## Licence

MIT (`LICENSE`). The skill holds no audio and no game code: it cites the game's source by file and line and describes it in its own words.
