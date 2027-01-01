# Guns, explosions and hits

[SOFT] throughout unless tagged: defaults to check by ear, learned on realistic guns and blasts and judged mostly on listening files, not in game. For energy weapons and other invented ones, keep the rules on size, length, variants, salvos and distance, and choose the character freely. How to build and review: `references/making-sounds.md`. Cue fields and formats: `references/game-sound.md`.

Sizes here: **light** = rifles to small autocannons, **medium** = large autocannons to tank guns, **heavy** = big artillery and ship guns.

## Shots

- **Size is boom and length, not the label.** A heavy gun needs a large blast that holds 0.2 to 0.6 s before it drops 10 dB, and its whole ring. Too big fails as well: a light gun that sounds like artillery is wrong.
- **Keep the ring whole up close.** A cut-short tail is heard as cheap.
- **Light and medium: one untouched recording.** Heavy guns are where whole recordings can sound too small; then build from 2 to 7 (opening shot, body, bass thump, long real ring).
- **Keep the order of sizes.** Put the mod's guns side by side: each should sound bigger than the class below it, and guns that fire the same ammunition should sound alike.
- **One bang is one barrel.** People count hits: a single barrel gets a sound with one bang, and one with three or four belongs only on a mount with that many. Cut out second bangs hidden in the recording.
- **Variants:** 5 to 8 for a fast gun, 2 to 4 for a slow one, all from the same source, within about 2 dB and a fraction of a semitone of each other. Leave the cue's `PitchVariation` out.

### Barrels that fire together

**One sound a salvo, not one a barrel.** Two random files in the same instant are 3 to 6 dB louder than one, so salvos jump. Make each file a whole salvo, as loud as the barrels were together, with later barrels at the weapon's own interval. The weapon must then always fire whole salvos.

### Automatic fire

- **A loop from about 300 rounds a minute up:** one place a burst instead of 5 to 25 (`references/game-sound.md`, "How many sounds play at once"). Below that, one sound a shot.
- **A loop needs a fixed rate of fire.** Keep single shots on a gun whose rate the player can set, that slows as it heats, or that fires its barrels in turn.
- **Use the rate the gun really fires, not the one written in its definition.** The game runs 60 ticks a second and shots land on whole ticks, so the true interval is a whole number of ticks. Time it in game if you don't know how your weapon rounds.
- **Build it from 16 or more different single shots of one gun,** at the true interval, each cut to its own punch. Ship about four versions of the loop, since two guns that play the same one comb.
- **Some variation, narrow:** 0.2 to 0.3 semitones. One low shot makes the burst sound silly.
- **No wobble.** A low note near 100 Hz that moves from shot to shot is heard as vibrato. Bring the notes below about 320 Hz to one pitch and level in every shot, and fade them out before the next shot.
- **Twins read as two guns when they drift:** in the sound, the second fires a few percent slower, so the two run from together to half a beat apart and back every 1.5 to 2 s. A fixed 5 to 17 ms offset sounds like one fat gun. Different shots for each, one shared bass, and a whole number of rounds each in the loop so it closes.
- **The `End` wave is the last shot's ring,** starting so that no extra thump follows.
- When the server runs slow, the loop keeps its beat while the shots slow down; they meet again at the next burst.

## Distant shots

- **Make them from the gun's own near shot,** softer than the near one, so that every gun keeps its own voice from afar. Add a real far recording to a few big guns only. See "Middle and far versions of a single shot" below. For a loop, a band of the near shot (about 30 to 900 Hz for heavy guns, up to 1,500 Hz for light ones) with a longer decay served.
- **A single-shot gun's distant sound may come late:** about 1 s of silence at the front of the file feels right in a large, realistic battle, even though one fixed wait can't match every distance. It holds a place while silent.
- **All distant guns sound alike or muffled?** See `references/sound-design.md`, "Distance" and "Where the sources disagree with this skill".
- **A loop's distant sound comes with the flash.** With a delay every burst sounds a second short.
- **Blend into every distant version, loops on WeaponCore guns included:** a switch is heard as a hard cut. Where a delayed file makes an echo inside the blend, play that to the listener before changing the delay (`references/game-sound.md`, "Distant versions").
- **A middle version is possible,** with more of the highs than the far one: list two distant versions (`references/game-sound.md`, "Distant versions"). It costs no more places. Compare near, middle and far with near and far by ear before making it for every gun.
- **[HARD] With WeaponCore** (citations at commit `6e01748`, under `Data/Scripts/CoreSystems/`):
  - **Shots and hits choose their version each time** (`AudioVisual/AvShot.cs:995-1021`, `:1045-1065`). A firing loop chooses once a burst, and its `End` wave chooses again as the burst stops (`EntityComp/Parts/Weapon/WeaponAv.cs:481-487`, `:530-541`), so make the versions' `End` waves fit each other's loops.
  - **The near cue's `MaxDistance` limits every version** of a hit, burst, flight or per-shot firing sound: give it the full range of the farthest. For hits on ground, players, shields or water it is still the plain `HitSound` cue's that counts. The distant cues' own are never read (`Definitions/SerializedConfigs/AmmoConstants.cs:1440-1467`). The game's own cues with near ranges of 200 to 300 m are therefore cut off there.
  - **For a per-shot `FiringSound` it is read only if the cue is named `Arc` plus the name in the weapon;** otherwise the ammo's longest `MaxTrajectory` is the limit (`Definitions/CoreSystems.cs:709-764`).
  - **A blend on a fast gun:** with `FiringSoundPerShot` on, each shot has an emitter of its own, as each hit has (`AudioVisual/AvShot.cs:1012-1020`, `:1057-1063`), so all near and distant sounds of a burst play on together and count twice against the 128. The emitter goes back for reuse once its near sound has ended (`Session/SessionSupport.cs:549-575`), so a distant tail that outlasts the near file can be cut. With it off, the weapon has one emitter and plays once each time it starts to fire (`EntityComp/Parts/Weapon/WeaponFields.cs:279-284`, `WeaponState.cs:119-121` beside it): the next burst cuts the second sound of the last.
- **Where to switch:** start at about a third of the distance the shot is heard to, nearer for light guns than for heavy ones. Set both from the ranges your mod is played at.

## Middle and far versions of a single shot

### From the gun's own shot: try this first

[SOFT] Picked by one listener on pages with about thirty guns from 20 to 420 mm, not yet heard in game. Far sounds shaped by a dozen shared recordings had all come out alike; these kept the guns apart.

1. **Filter the near shot.** Far: about +5 dB at 45 Hz, -3 at 110, -6 at 280, -15 at 500 and -30 at 1,100, then down another 12 dB an octave. A filter that levels off there leaves a scratchy fizz. Middle: a gentler slope. Add no thump, crack or rumble.
2. **Time the tail.** A gun whose far shot falls by 30 dB in under about 1.2 s, or that is short for its size, gets a longer one made of its own sound: the filtered shot convolved with random noise (countless quiet copies, scattered), then levelled to fall in a straight line in dB. Start with 2 s for a light gun and 5 s for a heavy one, 20 dB under the shot in the middle version and 15 dB in the far one. Filtered brown noise is second best; reverb and extreme time stretching sounded metallic.
3. **Mix a whole far recording under a few big guns:** light in the middle version, stronger in the far one, none in the near one. Line up the loudest moments, not the starts, since a recording that builds up slowly comes late. Neighbouring sizes get different recordings.
4. **Make all takes of a fast gun from one recording,** with slight variations. Three recordings in turn were heard as a cycle going round in the burst.
5. **Measure against an untouched far recording.**
   - Above 1 kHz, from 0.4 to 2.2 s after the shot: a real gun at 1.2 km had 24 dB less there than in the whole sound. With only 10 to 19 dB less it crackled like fireworks, so never turn up mids and highs cut out of a recording.
   - From 90 to 220 Hz, in the first 0.6 s: raw recordings held 14 to 28% of their energy there. At 47 to 62% every gun sounded like a tom drum, so leave a recording its own bass.

### With a real far recording

[SOFT] Learned over several listening rounds on one heavy gun, plus measurements of real recordings: a starting point to check by ear.

`python <skill>/scripts/distant_sounds.py shot.wav --out made --echo-from echo.wav --far-from far.wav` makes both versions from the near sound and two real recordings that you supply. `--help` has the settings. Its defaults are what the listener picked.

- **The two recordings decide the result, so let the listener pick them first,** untouched and equally loud. Rounds spent on far versions built from measurements alone all failed; five untouched far recordings settled it in one.
- **Check every donor for voices and other noises, over its whole length.** The quiet tail hides them until it is turned up: one gave a listener people talking behind the shot. Look for calls, birds, wind, clicks, second shots and spoken announcements, by ear with the tail turned up or in a spectrogram with the fade evened out, where a voice is a stack of evenly spaced, bending lines. End the cut before the noise, or replace what follows with pieces of the same recording's clean echo at its own falling level.
- **Echo: real, not computed.** The listener heard copies of the pop as a metallic rattle, since each repeats the spacing of the hits inside the pop, and dense shaped noise as unnatural at every amount. The echo of a real recording was picked.
  - Pick a shot in open country with a clear pop, then a smooth swell or roll and nothing else. Echoes in several bounces pulse behind another gun, and quick slaps right after the pop add grain.
  - Take only what follows its bang, from 0.08 to 0.25 s after the pop, and only above 250 Hz: earlier brings a second bang, lower a second boom, which is heard as another barrel.
  - At the recording's own strength it is too much behind another gun. The pick was `echo=-9`.
- **Middle: a crisp pop, duller hiss, real echo.** Close and middle recordings of the same guns show it: the first 50 ms loses up to 6 dB between 250 Hz and 4 kHz against the boom, the hiss behind it 3 to 15 dB. The pick has the pop raised another 6 dB.
- **Far: colour alone isn't distance.** On this gun, cutting the highs while keeping the lows was heard as muffled, then muddy and rumbly. A hard bass punch was too much. What worked is a soft start, full but soft bass, restrained highs in the echo and a long tail, all taken from one real far recording band by band over time.
- **One far recording makes every gun it shapes sound like the same gun.** Two guns of 88 and 203 mm measured as alike afterwards as two shots of one gun. Set `bass` by size, and use another recording for each size class.
- **The near sound must ring for about a second:** the far version turns its fading tail up by at most 24 dB, and a tail that is gone can't be turned up.

### Doing it for a whole set of guns

[SOFT] Measured on a set of about fifty guns and blasts from 20 mm up, made with a real far recording. Nobody has heard these in game yet, so try one gun of each size first.

**Starting values.** Bass is the tool's `bass` with a 76 mm gun as the far recording; count from your recording's own size. Without it a 20 mm gun sounds as big as an 88 mm one from afar.

| Size | Middle alone from | Far from | `bass` | Longest, without silence |
| :--- | ---: | ---: | ---: | ---: |
| 20 to 30 mm | 200 m | 700 m | -8 | 1.3 to 1.7 s |
| 37 to 40 mm | 200 m | 800 m | -6 | 2.4 s |
| 45 to 90 mm | 250 m | 1,000 m | -4 to 0 | 3.5 to 4.5 s |
| 100 to 155 mm | 300 m | 1,300 to 1,800 m | 0 | 4.5 s |
| 200 mm | 300 m | 2,000 m | 4 | 4.6 s |
| 280 mm and up | 300 m | 2,000 m | 6 | 6.5 s |

- **Distances:** a far version from about half the range the gun is fired at in play. A server sends nothing beyond its sync distance, so all of it must fit inside that. Blend over the last 40% of the way to each version: 500 to 800 m, then 1,200 to 2,000 m.
- **Hold the volume, and let the far version do most of the fading.** The game fades every version by distance as well, so large steps between them take most of the loudness away early: steps of 5 and 11 dB were too much for one listener. Picked instead, in dB under the near shot with the game's own fade counted: a 20 mm gun 3 at 300 m, 8 at 1,000 m and 15 at 2,200 m; a battleship gun 2, 4 and 9. Keep every file near full level and set the steps with `Volume`, so they can be changed without a new file.
- **Compare the far versions by size.** One softer near sound makes its far one softer too, which can put a big gun behind a smaller one.
- **Give each near take its own middle and far file,** and never let two end in the same echo: two guns that fire together then sound hollow.
  - Middle: `--own-grain` keeps the recorded echo's loudness and colour at every moment and gives each take other fine detail. Two takes strayed 1.4 dB from two unrelated sounds, as little as chance does; giving copies a smooth shift of phase left 3 to 6 dB, since each note stays out of step to the end.
  - Far: another shot of the same far recording for each take. If it holds too few, use them again.
- **Barrels heard one after the other:** make the versions from one bang and put the bangs together afterwards, at the gun's own interval. Made in one go, the second bang drowns in the first one's fall.
- **Fit the gap and the 128 places.** Places a gun holds = shots a second x file length, silence included; inside a blend add the near file. Cut fast guns short with a fade, cut silence off the end, and let a sound end before the next salvo if the weapon stops it there.
- **What gets lost:** guns of 75 to 155 mm came out within 1 to 2 dB of each other from afar, since one recording shaped them all, and a hit on ground or water sounds like one on metal, since falling debris stays behind. Far versions from each gun's own shot avoid the first; keep the debris in the middle version for the second.

**Check the files:** `check_sounds.py` finds distant sounds in the wrong order, out of hearing or never reached. Also decode every version and look for silence, a wrong delay, peaks at full scale and an end that is cut off.

### Testing the distances in game

- **Slow gun and fast gun, each on its own.** Stand well inside the near range, just before the end of the blend, just past it, and on both sides of the far switch. It should only ever get softer and duller. Faults: a cut at one metre, two bangs a shot that nobody asked for, a burst that thins out inside the blend and comes back past it, a late thump after the burst, another gun's voice past a switch.
- **A burst from far away:** every shot is there, the beat stays even, and it sounds smaller than the next size up.
- **Barrels in turn:** the bangs keep their interval at every distance.
- **Biggest beside smaller:** the bigger gun must sound bigger at the same distance.
- **An explosion** before, inside and past the blend, then from far off: one event each time, never thin or cut short.
- **Two guns together,** near and far: no hollow sweep.
- On a server as well, since it limits what is sent.

## Explosions

- **A hit lands as one event,** lows and highs at the same instant, falling away together. Whole recordings of a real detonation do that by themselves and beat most layered builds, the largest included.
- **Open with a shockwave:** a hard, bright crack with a bass thump you feel. Bass alone is dull; the crack must be in the recording, since one laid over a slow, bassy blast stays separate.
- **Rumble has a right length:** too little is weak, too long drags. For a medium-to-heavy shell, start with lows that last about 1.3 s.
- **Longer with size:** small shell 1 to 1.5 s, medium 3 to 4 s, heavy 4 to 5 s, big bomb or warhead 9 to 10 s, that one with a double blow and thunder rolling back.
- **Clean, then not too clean.** Remove scratch, fizz and pulsing from the tail, but a bare tail is boring. For large shells add a little chaos from about 0.3 s on: small secondary blasts and a few separate heavy pieces, 9 to 12 dB under the hit.
- **What often sounds wrong in a realistic blast:** wispy or fiery whooshes, synthetic tones, ricochets, wood and metal ticks meant as fragments (they sound like boxes being smashed), dry room sound.
- **A layered build that works:** a bright blast, a dense blast and a low-passed thump together; for larger shells more blasts behind, each slower, softer and darker; open-air echo; five variants from different takes.
- **The far explosion** comes with the flash. Make it as for guns ("Middle and far versions of a single shot" above); a filter from 30 to 900 Hz, 6 dB softer, is the quick way. Blends suit explosions: nothing is delayed, so near and distant land as one.

## Hits by surface

- **Large shells and bombs:** the same blast for all, followed by what falls: metal pieces on a ship, earth and stones on the ground, a column of water on water. The fall lies under the hit and lasts 1 to 3 s longer than on the hull.
- **Bullets on metal:** short real impacts, with or without ricochets. **On ground:** a dirt thud. **On water:** a dry smack with a short hiss of spray; sloshing and splashing sound like play.
- **On people:** ask how graphic the mod should be. A plain thud with no flesh or body sounds is the safe default.
- **Shells passing by:** about three variants, best kept for large rounds.
- **Keep a fast gun's hits short** (about 1 s), or a burst fills the 128 places of its format.
