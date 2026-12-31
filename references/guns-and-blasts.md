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

- **Make them from the gun's own near shot and a real far recording,** 6 to 12 dB softer than the near one: the shot keeps near and far one gun, the recording brings what distance does. `scripts/distant_sounds.py` does it, see "Middle and far versions of a single shot" below. For a loop, a band of the near shot (about 30 to 900 Hz for heavy guns, up to 1,500 Hz for light ones) with a longer decay served.
- **A single-shot gun's distant sound may come late:** about 1 s of silence at the front of the file feels right in a large, realistic battle, even though one fixed wait can't match every distance. It holds a place while silent.
- **All distant guns sound alike or muffled?** See `references/sound-design.md`, "Distance" and "Where the sources disagree with this skill".
- **A loop's distant sound comes with the flash.** With a delay every burst sounds a second short.
- **Switch without a blend** when the far file is delayed: a blend plays a second burst.
- **A middle version is possible,** with more of the highs than the far one: list two distant versions (`references/game-sound.md`, "Distant versions"). It costs no more places. Compare near, middle and far with near and far by ear before making it for every gun.
- **[HARD] With WeaponCore** (citations at commit `6e01748`, under `Data/Scripts/CoreSystems/`):
  - **Shots and hits choose their version each time** (`AudioVisual/AvShot.cs:995-1021`, `:1045-1065`). A firing loop chooses once a burst, and its `End` wave chooses again as the burst stops (`EntityComp/Parts/Weapon/WeaponAv.cs:481-487`, `:530-541`), so make the versions' `End` waves fit each other's loops.
  - **The near cue's `MaxDistance` limits every version** of a hit, burst, flight or per-shot firing sound: give it the full range of the farthest. For hits on ground, players, shields or water it is still the plain `HitSound` cue's that counts. The distant cues' own are never read (`Definitions/SerializedConfigs/AmmoConstants.cs:1440-1467`). The game's own cues with near ranges of 200 to 300 m are therefore cut off there.
  - **For a per-shot `FiringSound` it is read only if the cue is named `Arc` plus the name in the weapon;** otherwise the ammo's longest `MaxTrajectory` is the limit (`Definitions/CoreSystems.cs:709-764`).
- **Where to switch:** start at about a third of the distance the shot is heard to, nearer for light guns than for heavy ones. Set both from the ranges your mod is played at.

## Middle and far versions of a single shot

[SOFT] Learned over several listening rounds on one heavy gun, plus measurements of real recordings: a starting point to check by ear.

`python <skill>/scripts/distant_sounds.py shot.wav --out made --echo-from echo.wav --far-from far.wav` makes both versions from the near sound and two real recordings that you supply. `--help` has the settings. Its defaults are what the listener picked.

- **The two recordings decide the result, so let the listener pick them first,** untouched and equally loud. Rounds spent on far versions built from measurements alone all failed; five untouched far recordings settled it in one.
- **Check every donor for voices and other noises, over its whole length.** The quiet tail hides them until it is turned up: one gave a listener people talking behind the shot. Look for calls, birds, wind, clicks, second shots and spoken announcements, by ear with the tail turned up or in a spectrogram with the fade evened out, where a voice is a stack of evenly spaced, bending lines. End the cut before the noise, or replace what follows with pieces of the same recording's clean echo at its own falling level.
- **Echo: real, not computed.** The listener heard copies of the pop as a metallic rattle, since each repeats the spacing of the hits inside the pop, and dense shaped noise as unnatural at every amount. The echo of a real recording was picked.
  - Pick a shot in open country with a clear pop, then a smooth swell or roll and nothing else. Echoes in several bounces pulse behind another gun, and quick slaps right after the pop add grain.
  - Take only what follows its bang, from 0.08 to 0.25 s after the pop, and only above 250 Hz: earlier brings a second bang, lower a second boom, which is heard as another barrel.
  - At the recording's own strength it is too much behind another gun. The pick was `echo=-9`.
- **Middle: a crisp pop, duller hiss, real echo.** Close and middle recordings of the same guns show it: the first 50 ms loses up to 6 dB between 250 Hz and 4 kHz against the boom, the hiss behind it 3 to 15 dB. The pick has the pop raised another 6 dB.
- **Far: colour alone isn't distance.** Cutting the highs while keeping the lows was heard as muffled, then muddy and rumbly. A hard bass punch was too much. What worked is a soft start, full but soft bass, restrained highs in the echo and a long tail, all taken from one real far recording band by band over time.
- **One far recording makes every gun it shapes sound like the same gun.** Two guns of 88 and 203 mm measured as alike afterwards as two shots of one gun. Set `bass` by size, and use another recording for each size class.
- **The near sound must ring for about a second:** the far version turns its fading tail up by at most 24 dB, and a tail that is gone can't be turned up.

## Explosions

- **A hit lands as one event,** lows and highs at the same instant, falling away together. Whole recordings of a real detonation do that by themselves and beat most layered builds, the largest included.
- **Open with a shockwave:** a hard, bright crack with a bass thump you feel. Bass alone is dull; the crack must be in the recording, since one laid over a slow, bassy blast stays separate.
- **Rumble has a right length:** too little is weak, too long drags. For a medium-to-heavy shell, start with lows that last about 1.3 s.
- **Longer with size:** small shell 1 to 1.5 s, medium 3 to 4 s, heavy 4 to 5 s, big bomb or warhead 9 to 10 s, that one with a double blow and thunder rolling back.
- **Clean, then not too clean.** Remove scratch, fizz and pulsing from the tail, but a bare tail is boring. For large shells add a little chaos from about 0.3 s on: small secondary blasts and a few separate heavy pieces, 9 to 12 dB under the hit.
- **What often sounds wrong in a realistic blast:** wispy or fiery whooshes, synthetic tones, ricochets, wood and metal ticks meant as fragments (they sound like boxes being smashed), dry room sound.
- **A layered build that works:** a bright blast, a dense blast and a low-passed thump together; for larger shells more blasts behind, each slower, softer and darker; open-air echo; five variants from different takes.
- **The far explosion** is the near one through a 30 to 900 Hz filter, 6 dB softer, with the flash.

## Hits by surface

- **Large shells and bombs:** the same blast for all, followed by what falls: metal pieces on a ship, earth and stones on the ground, a column of water on water. The fall lies under the hit and lasts 1 to 3 s longer than on the hull.
- **Bullets on metal:** short real impacts, with or without ricochets. **On ground:** a dirt thud. **On water:** a dry smack with a short hiss of spray; sloshing and splashing sound like play.
- **On people:** ask how graphic the mod should be. A plain thud with no flesh or body sounds is the safe default.
- **Shells passing by:** about three variants, best kept for large rounds.
- **Keep a fast gun's hits short** (about 1 s), or a burst fills the 128 places of its format.
