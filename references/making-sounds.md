# Finding, building and reviewing sounds

[SOFT] throughout: measured, or judged by ear in listening rounds. Any audio editor or a script can do the steps below; none needs a certain tool.

## Choosing recordings

- **Real and whole beats built.** For most guns, hits, blasts and engines an untouched recording won over anything layered. One that was sped up, slowed or cut short to fit usually lost too.
- **Judge a file by what it sounds like, not by its name.** Labels for size, type and distance are often wrong: a small gun can sound bigger than a large one, and "close" can be the distant take. A gunshot used as an explosion is heard as a gunshot.
- **Reject at the source what can't be repaired:**
  - comb filtering (hollow, phasey) already in the recording, or two microphones summed: take one channel;
  - peaks cut flat for a long stretch; low bitrate; noise reduction that left it watery;
  - a second bang, clink, whine or mechanical noise in the tail, unless you can end the file before it;
  - a scratch in the tail: fast ticks between about 700 and 6,000 Hz. Smoothing the rumble doesn't touch it. Old library tapes of blasts often flutter there.
- **Look for jumps of a full height within one sample in the first 0.25 s** of a library recording; they can sit at the block edges of a former MP3. Bridge each over about 2 ms and the crack stays. A fade or a low-pass hides them only by taking the crack away.
- **Take every variant from one source:** same thing, same place, same distance. Drop the take that is a few semitones off the others: one odd take is heard every time it comes round.
- **Rights before work.** Note the origin and terms of each file as you take it.
  - A mod's files lie open in the Workshop folder, so a licence that forbids passing files on rules a source out, however much you paid for it.
  - Another mod's sound needs its author's yes.
  - CC0 recordings are the safe start. Other licences: read whether they allow edited use, shipping the file, and what credit they ask.
- **Invented sounds** (energy weapons, shields, alien machines) have no real recording. Start from real ones with the right weight and length, and offer sources that differ widely. The rules here on layers, combing, levels and loops still hold.

## Building from layers

Only when whole recordings sound too small. After two failed rounds of layers, stop: offer solo recordings and single ingredients again.

- **One event.** All layers start within 15 to 30 ms, low and high together, and die away together. The middle (120 to 500 Hz) ties the bass to the crack; without it the parts are heard separately.
- **Prefer recordings to computed parts.** A synthetic pop, thump or drawn-on decay is easily heard as fake in a realistic sound. The same goes for computed echo behind a gun; the one kind that passed is a quiet tail made of the shot's own sound, on middle and far versions (`references/guns-and-blasts.md`, "Middle and far versions of a single shot"). For invented weapons see `references/sound-design.md`, "Energy weapons and other invented sounds".
- **Keep the peaks and the natural fall.** Heavy saturation, limiting and drawn level curves make a blast flat and dull. Turn the whole sound down until it fits, then set loudness with the cue's `Volume`.
- **Speed sets size, within limits.** Slowing explosions to 0.5 to 0.85 makes them bigger. Guns and engines sound stretched after 3 or 4 semitones; 4% either way is safe for making variants.
- **Open air is part of an outdoor sound.** A dry one reads as indoors. Take the echo from a real recording made in the open, highs dying first, 7 to 14 dB under the sound (less under for bigger ones), never one clear repeat.
- **More bass costs loudness.** At the same peak a stronger thump turns everything else down. Add about 3 dB of lows in the first third of a second, not 7.

## No combing

Two near-identical waveforms a few milliseconds apart cancel some notes and double others: a hollow, sweeping sound. It comes from two emitters with the same file, two layers from one recording, two variants that share a part, or two microphones mixed.

- Never let two sounds that can overlap hold the same recording. Near-copies in one variant set need different source takes.
- Two long tails need different fine detail, not a shifted copy (`references/guns-and-blasts.md`, "Doing it for a whole set of guns").
- Share one bass (below about 200 to 300 Hz) between two sources that always start together: two basses comb however different the sources are.
- Point all first thumps the same way (same polarity), or two in the same instant cancel.
- **Measure it:** sum the two at offsets of 17, 33 and 50 ms (1 to 3 game ticks) and at the offsets that really occur, then compare each sixth-octave band with the sum of two unrelated takes at the same levels. Up to about 2.5 dB off passed the ear, 4 dB did not.

## Levels

- **Match by a loudness measure** (K- or A-weighted, over the loudest 0.4 s), never by peak or plain RMS: rumble measures louder than it sounds. `python <skill>/scripts/check_sounds.py --compare a.wav b.wav` prints K-weighted loudness, peak and length.
- **Set a new sound against one already accepted in the mod,** or against a game sound of the same kind. A far version sits about 6 to 9 dB under its near one.
- **Two sounds that start together are 3 to 6 dB louder than one.** Count that in for anything that fires or starts in pairs.
- **Above `Volume` 1 the peaks can clip right beside the source.** A few tens of milliseconds in a blast may go unnoticed; check it in game.

## Asking the listener

- **One sound a question.** Say in plain words which event it is ("when a shell hits a ship and explodes") and what it covers. Shot, burst and hit get mixed up easily.
- **Three to five clearly different candidates plus the current one,** near and far of each. Different means another source or build, not shades of one. A single file with "keep or redo?" is not a choice.
- **Name each choice by its file,** with a word or two that describes it (`hard-crack_near.wav`), and by nothing else. Say whether more than one may be picked.
- **Hand over `.wav` files,** which play anywhere; `.xwm` doesn't.
- **Equal loudness, at a comfortable level, the same in every set.** The louder one wins otherwise. Listen well under game level.
- **Say how each file is laid out:** for example single shot, pause, burst at the real rate, then far. For a loop, include start, a long hold and the stop.
- **For something that moves, render a full pass** as heard from one fixed spot, with the same pitch, volume and distance rules the game or script will use, and ask for the time of what is wrong.
- **Keep favourites in play.** Put an earlier pick beside its revision, carry a liked but unused one into the next set, and never overwrite, rename or delete a file that was heard.
- **"What is wrong with the best one?"** Keep the words, fix only that. A complaint names what was heard, not its cause: "distorted" can be a ricochet in the recording, "low bitrate" a slowed file.
- **Find a fault with solo clips.** Cut the suspect sound into its layers or takes, a few seconds each, and let the listener name the one. That beats repairing by spectrogram.
- **A pick is final:** build it in, unchanged, and move on.
