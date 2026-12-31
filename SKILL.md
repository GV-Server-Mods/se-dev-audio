---
name: se-dev-audio
description: >-
  Use this skill to find, make, review or wire sounds for any Space Engineers 1 mod: guns, energy weapons,
  explosions, hits, engines, thrusters, doors, machines, warnings and other one-shot or looping sounds. Covers
  choosing and repairing recordings, layering, loops, distant versions, levels, comparing candidates by ear,
  audio definitions in SBC (cues, waves, distance, volume curves, pitch), .xwm and .wav encoding, the limit of
  128 sounds, pitch from a mod script, ship and thruster sounds, collisions, footsteps, vacuum and helmet
  muffling, music, and mixing many sounds. Use it when a sound is missing, cut off, clicks, has a gap, is too
  quiet or too loud, sounds hollow or fake, or vanishes in a big fight, even if the task only mentions a
  weapon, block or drone that needs a sound.
license: MIT
compatibility: Python 3.10 or later for the scripts; the Space Engineers Mod SDK for its two audio encoders.
---

# Space Engineers audio

A mod's sound is a file (`.xwm` or `.wav`) and an audio definition in an `.sbc`, the **cue**, whose name a block, weapon, particle or script plays.

**You can measure a sound, not hear it.** Measurements find faults and match levels. The **listener**, the person who decides how the mod sounds (usually the user), settles whether it is good. Never call a sound good on numbers alone.

**Tags.** **[HARD]** = read in the game's or WeaponCore's source, with the citation. **[SOFT]** = measured outside the game, seen in play, or judged by ear. Everything about taste is [SOFT]: offer it first, then let the listener overrule it. Numbers in it are starting points, not standards.

**Files.** `<skill>` is this skill's folder. Read only what the task needs: `python <skill>/scripts/how.py <words>` prints the sections whose headings hold those words.

| File | Read it when |
| :--- | :--- |
| `references/making-sounds.md` | Finding recordings, building or repairing a sound, matching levels, asking a listener to choose |
| `references/guns-and-blasts.md` | Shots, automatic fire, salvos, distant shots, explosions, hits on metal, ground and water |
| `references/engines-and-machines.md` | Engines, thrusters, lifts, doors and anything that runs on: loops, near and far, pitch, crowds |
| `references/game-sound.md` | Writing the cue or encoding files: fields, volume over distance, `.xwm` and `.wav`, seamless loops, the limit of 128, pitch from a script |
| `references/game-systems.md` | Something the game plays itself: ship and thruster sounds, blocks, hits and footsteps, realistic sound, ambience, music; sounds from a script; memory; what the game can't do |
| `references/sound-design.md` | Planning a mix, tired ears, warnings, invented weapons, far sounds, crowds: outside practice with links, and where it disagrees with this skill |

`python <skill>/scripts/check_sounds.py <mod folder>` checks a mod's sound files and cues for faults that measuring can find. For a WeaponCore weapon, which field plays which sound is in the `se-dev-weaponcore` skill (its quirks §20), if you have it.

## Order of work

1. **Settle what plays it.** Name the event, everything that shares the sound, its near and far range, its loudness against a sound already in the mod, and how many can play at once.
2. **Pick the format before the files** (`references/game-sound.md`, "How many sounds play at once").
3. **Offer untouched recordings first,** each beside the current sound. Build from layers only when no whole recording will do.
4. **Get a verdict** (`references/making-sounds.md`, "Asking the listener"). Change what was criticised and nothing else.
5. **Ship the file that was picked,** encoded and otherwise unprocessed, with its far version made from it.
6. **Check the shipped files, not your work copies:** run `check_sounds.py` on the mod, and decode each file to compare length, loudness and peak with its source.
7. **Write down** the recipe, the source files, their terms and the format, so the sound can be rebuilt and its rights shown.
8. **List what only the game can show:** the near-to-far change, balance against other sounds, a big fight, clipping right beside the source.

## What bites most

- **Mono for sounds in the world.** A stereo file is logged as a mod error. [HARD]
- **An ordinary converted `.xwm` loop has a gap on every pass.** Its length must survive the encoder. [HARD] for the cause, measured.
- **Every `.xwm` of one sample rate needs the same bitrate,** or it can play as silence and take other cues with it. [HARD]
- **`Volume` above 1 needs `VolumeVariation` left out,** or it is cut to 1. [HARD]
- **A sound past the 128th of its format is not played at all,** and nothing says so. [HARD]
- **Near or far is chosen as the sound starts;** a one-shot never changes over, a loop once per start at most. [HARD]
- **A thruster copied from the game's is muted by the ship's own sounds,** and the game has no reverb, no ducking and no priority. [HARD]
- **Two copies of one recording a few milliseconds apart sound hollow.** [SOFT]
- **Another mod's sound needs its author's yes,** and a sound library's terms may forbid shipping its files in a mod. Every subscriber can open them.
