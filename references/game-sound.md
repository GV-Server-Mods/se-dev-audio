# How the game plays sounds

Holds for every Space Engineers 1 sound. Citations are `file:line` in the decompiled game 1.211.019: a bare file name is under `VRage.Audio/VRage/Audio/`; `MyEntity3DSoundEmitter.cs` and `MySoundPair.cs` under `Sandbox.Game/Sandbox/Game/Entities/`; `MyDefinitionManager.cs` under `Sandbox.Game/Sandbox/Definitions/`. [HARD] unless tagged; "measured" means with the Mod SDK's encoder and the game's sound library.

## The sound definition (cue)

A near shot with a distant version, in any `.sbc` under the mod's `Data` folder:

```xml
<?xml version="1.0"?>
<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <Sounds>
    <Sound>
      <Id>
        <TypeId>MyObjectBuilder_AudioDefinition</TypeId>
        <SubtypeId>MyShot</SubtypeId>
      </Id>
      <Category>SHOT</Category>
      <MaxDistance>1500</MaxDistance>
      <Volume>1.5</Volume>
      <DistantSounds>
        <DistantSound Distance="500" Sound="MyShotDistant" />
      </DistantSounds>
      <Waves>
        <Wave Type="D3"><Start>Audio\MyShot_1.xwm</Start></Wave>
        <Wave Type="D3"><Start>Audio\MyShot_2.xwm</Start></Wave>
      </Waves>
    </Sound>
  </Sounds>
</Definitions>
```

`MyShotDistant` is a second `Sound` of its own. A loop has `<Loopable>true</Loopable>` and puts `Start`, `Loop` and `End` in one `Wave`.

- **Wave paths start at the mod's folder;** a file not found there is looked for in the game's own content (`MyDefinitionManager.cs:8945-8980`, `MyWaveBank.cs:18-39`). The ending must be `.xwm` or `.wav` in lower case (`MyDefinitionManager.cs:8965`).
- **`VolumeVariation` cuts a loud cue down to `Volume` 1.** `Volume` above 1 is allowed, but any variation clamps the result to 0-1 (`MyXAudio2.cs:1826-1830`). One unit moves the volume by up to 0.07.
- **`Pitch` is in semitones, `PitchVariation` in hundredths of one,** up or down: 200 is two semitones each way (`MyXAudio2.cs:1368-1371`, `:1834-1838`). Pitch also changes the speed, so a file with silence at its front starts early or late. A voice can't go above double speed, 12 semitones, in all (`MySourceVoice.cs:171`).
- **A file is picked at random,** and an emitter avoids its last one only with three or more files (`MyCueBank.cs:401-405`). Weapons that take emitters from a pool still repeat: make 5 to 8 variants for a fast gun.
- **`Type="D2"` waves play when the sound isn't placed in the world.** By itself that happens only if the block or character that makes the sound is the very thing the player controls: that cockpit, not a gun on the same ship. Otherwise the caller must ask for it, as hand weapons and ship sounds do (`MyEntity3DSoundEmitter.cs:420-431`, `:951-960`, `:1096-1108`). A cue without `D2` waves plays its `D3` ones there.
- **A stereo `D2` file comes out as mono:** the game sends every channel to every speaker at full level (`MyXAudio2.cs:1874-1883`), so left and right add up and can clip. Music may escape it, since the game gives its voice a new output afterwards. Give `D2` waves mono files too, a little softer. [SOFT] until heard in game.
- **Name a cue plainly and use that name, and it plays in every world.** The game looks for the name as given. Only if there is none does it try `Arc` in front, for normal sound, and `Real` in front, for a vacuum in a world with realistic sound on (`MySoundPair.cs:73-97`, `MyEntity3DSoundEmitter.cs:638-664`). With only an `Arc` cue, that vacuum is silent.
- **A definition in a later mod replaces an earlier one of the same name,** so a mod can give another mod's block or weapon a new sound without touching it (`MyDefinitionManager.cs:640-642`).
- **A looped cue started in the world's first 6 seconds skips its `Start` wave** (`MyEntity3DSoundEmitter.cs:952-956`).

## Distance

- **Volume by distance, as a share of `MaxDistance`:**

| `VolumeCurve` | at 25% | at 50% | at 75% | on stereo output: 25 / 50 / 75% |
| :--- | ---: | ---: | ---: | :--- |
| `Custom_1` (default) | 0.95 | 0.93 | 0.84 | 0.72 / 0.47 / 0.21 |
| `Quadratic` | 0.94 | 0.75 | 0.44 | 0.70 / 0.38 / 0.11 |
| `Linear` | 0.75 | 0.50 | 0.25 | 0.56 / 0.25 / 0.06 |
| `Poly2` | 0.56 | 0.25 | 0.06 | 0.42 / 0.13 / 0.02 |

- **Stereo output fades every sound a second time,** by `1 - distance / MaxDistance`; surround output has the curve alone (`MyXAudio2.cs:1602-1609`, `X3DAudioExtensions.cs:37`). Players have both, so ask a tester which one they hear and judge ranges on each.
- **`UpdateDistance` above 0 replaces `MaxDistance` as the range in which a sound may start** (`MyXAudio2.cs:1751-1755`); below `MaxDistance` it cuts the sound off early.
- **`PreventSynchronization` N drops a sound that starts within N frames of the last one of the same cue, if it is farther away** (`MyEntity3DSoundEmitter.cs:714-741`). 0 still drops those of the same frame; leave the tag out to turn it off. It costs a volley its farther guns.

### Distant versions

A cue takes any number of `DistantSound` entries, so near, middle and far versions work: the game's own explosions have three distant ones. All entries sit in the near cue; those of a distant cue are never read (`MyEntity3DSoundEmitter.cs:831-837`, `:870`).

```xml
<DistantSounds>
  <DistantSound DistanceCrossfade="250" Distance="400" Sound="MyShotMiddle" />
  <DistantSound DistanceCrossfade="750" Distance="1200" Sound="MyShotFar" />
</DistantSounds>
```

- **Blend into every version by default.** [SOFT] A listener hears a switch as a hard cut, since loudness, colour and delay all change at one metre. Begin each blend at about 60% of the way to the entry's `Distance`, and not before the entry in front of it. Loops are the exception, below.
- **Write them nearest first.** The game doesn't sort them. It goes down the list, stops at the first `Distance` not yet reached, and plays the last one passed (`MyEntity3DSoundEmitter.cs:872-921`). With 1200 before 400, the 400 one is skipped between the two and plays beyond 1200 m instead of the far one.
- **Each version fades by its own `MaxDistance`, `VolumeCurve` and `Volume`** (`MyXAudio2.cs:1486-1516`), and the chosen one's range decides whether it plays at all (`MyEntity3DSoundEmitter.cs:558-565`). [SOFT] Simplest: the same `MaxDistance` and curve on all, and the steps set with `Volume`.
- **`DistanceCrossfade` is the distance where the blend into that entry begins,** not its width; it ends at the entry's `Distance`. Left out, or as large as `Distance`, the sound switches at once; 0 blends all the way from the source (`MyEntity3DSoundEmitter.cs:883-904`, `VRage/DistantSound.cs:63`). Spell it exactly: `DistanceCrossFade` is ignored without a word, and the sound switches.
  - **With several entries, begin each blend at or beyond the `Distance` before it.** Where two blends overlap, near blends straight into far and the middle version is left out.
  - **A blend takes two places,** and for a one-shot both files run to their end (`:976-990`), unless the emitter plays again first: each `PlaySound` cuts off the second, more distant sound of the last blend, whatever `stopPrevious` says (`:852-855`). So a script that plays every shot of a gun needs several emitters in turn.
  - **Different silences in front of the two files are heard as an echo inside the blend,** since both start together (`:976-990`). [SOFT] One listener liked that on a cannon. Offer it as an effect, and ask before changing a delay the listener chose.
  - **It dips.** The two volumes always add up to 1, which leaves unrelated sounds about 3 dB softer in the middle (`:884-890`, `:987-988`). [SOFT] One set of guns dipped by up to 4.5 dB and its listener still chose the blend over a switch. If the dip is heard, make the distant cue a little louder.
- **A one-shot never changes over.** Version and blend are settled as it starts, and a player who arrives halfway hears nothing of it.
- **A loop changes over once per start, then never again,** and only if its owner calls the emitter's `Update()`: the game's functional blocks do (`MyFunctionalBlock.cs:403`), WeaponCore never does. The change restarts the loop, and that restart clears the mark that lets it change (`MyEntity3DSoundEmitter.cs:363-368`, `:843`, `:874`, `:1030`). [SOFT] until heard in game:
  - Moving away, it goes from near to middle and stays there, and stays so on the way back. It chooses afresh when it stops and starts, or leaves its range and returns.
  - A blend freezes where it began, almost all near: entering it uses up the one change. Give no `DistanceCrossfade` to a loop whose owner calls `Update()`.
  - A WeaponCore gun loop can blend: nothing updates its emitter, so version and mix are chosen afresh at each burst and hold until it ends.
  - The range is checked before the change (`:341-375`), so a loop whose `MaxDistance` ends before the next `Distance` goes silent instead of changing.
  - For a sound that must follow the distance, a script plays each version on an emitter of its own and sets their `VolumeMultiplier`. Or, for hard switches, it calls `StopSound(true)` and then `PlaySound` as two calls, which chooses afresh but starts the loop over.
- **In 2D the near cue always plays** (`:957-960`).

## Files: `.xwm` and `.wav`

Both encoders are in the Space Engineers Mod SDK's `Tools` folder: `xWMAEncode.exe` (`.xwm`, smallest) and `AdpcmEncode.exe` (ADPCM `.wav`, keeps a loop's length).

- **A world reload picks up changed sound files and cues; the game needs no restart** (`MyDefinitionManager.cs:5196-5219`, `MyXAudio2.cs:981-999`).
- **Give a cue in the world mono files.** The game logs "must be in mono" as a mod error for a stereo one. It leaves the file out only with `StreamSound`; otherwise it keeps it (`MyWaveBank.cs:50-54`, `:81-92`, `:138-142`).
- **Encode every `.xwm` of one sample rate at one bitrate, 44.1 kHz ones at 48 kbit/s (`-b 48000`) as the game's own are.** The game shares voices between sounds by encoding, channels and sample rate and ignores the bitrate (`MyWaveFormat.cs:16-31`), and a voice made for one bitrate plays another as silence. One odd file can silence other cues too, those of other mods included.
- **`xWMAEncode` picks the sample rate from the bitrate, without a warning.** For mono, `-b 48000` and `-b 32000` always give 44.1 kHz, and `-b 20000` gives 22.05 or 32 kHz. (Measured.)
- **A cue's `Start`, `Loop` and `End` waves must share one encoding,** or the game leaves a part out ("Inconsistent encodings", `MyCueBank.cs:514-540`). The file ending doesn't tell: many of the game's `.xwm` files hold ADPCM, 16-bit and float `.wav` don't mix, and a downloaded `.wav` can be Ogg inside.
- **Leave a peak margin before `.xwm`.** Near full level the encoder can turn dense blast starts down by 1 to 2 dB. Decode the result and compare its loudness; if it dropped, encode from a lower peak (about 0.7) and raise `Volume`. (Measured.)

### Loops

- **A loop works as `.xwm` only if it decodes to exactly its own length.** `xWMAEncode` pads the last block with silence, so an ordinary converted loop has a hole each round, up to nearly 0.1 s. Resample the loop, and a `Start` wave it follows, to a multiple of 2048 samples first. One-shots need nothing. (Measured.)
  - **Whole blocks are often not enough.** Of 120 gunfire loops cut to whole blocks, 110 came out 512 to 960 near-silent samples (12 to 22 ms) too long, and so did one of four steady engine loops. **Compare every loop you ship with its source:** `python <skill>/scripts/check_sounds.py --compare source.wav loop.xwm` prints the extra samples, or decode it (`xWMAEncode in.xwm out.wav`) and count. [SOFT] That the gap is heard in game.
  - **ADPCM keeps a loop's length**, and many of the game's own loops use it. Make the cue's `Start`, `Loop` and `End` with `AdpcmEncode.exe -b 512 in.wav out.wav`, `Start` and `Loop` a whole number of 512-sample blocks. The game's sound library refuses longer blocks, which some other encoders write.
- **With `Loopable` true the game plays `Start`, repeats `Loop`, and plays `End` when the owner ends it** (`MySourceVoice.cs:257-274`). A cue without `Loopable` is cut dead when stopped; a loopable one fades over a few updates (`MySourceVoice.cs:375-394`).
- **Silence belongs in `Start`, never in `Loop`,** where it comes round on every pass.

## How many sounds play at once

- **At most 128 sounds of one format; the next one is not played at all,** near or far, the player's own included (`MySourceVoicePool.cs:104-126`). A format is encoding, channels and sample rate; ADPCM counts as one whatever its rate (`MyWaveFormat.cs:26`). Category `HUD` and music have places of their own, and a mod's sounds share theirs with the game's and every other mod's of that format.
- **`SoundLimit` frees none of the 128.** The game mutes the farthest voices past the limit, and they play on to their end (`MySourceVoicePool.cs:209-241`). It mutes on stereo output only, and only sounds in the world (`MyXAudio2.cs:1602-1609`): on surround it does nothing. [SOFT] It also seems to count voices that have ended, so an earlier near shot can mute a later, farther one. Don't build a mix on it.
- **A file holds its place until it ends, silence and quiet tail included.** Places a source takes = starts a second x file length in seconds. Add up everything that can happen at once in the biggest scene the mod is meant for.

[SOFT] advice, for mods with many sounds at once:

- **Give distant shots a format of their own,** so a big fight can't use up the places near shots need. In a simulated fight of eight craft with automatic guns, the player's guns lost 9 to 28% of their shots when near and distant shots shared one format, and none with two.
  - Good spares: mono `.xwm` at 22.05 kHz and at 32 kHz, both `-b 20000`; or 16-bit mono `.wav` at a rate few others use (24, 28, 32, 36, 40 kHz), at 44 to 80 KB a second. Every rate is a new set of 128.
  - No spare: ADPCM, whose rates share one set, and `.wav` at 44.1 kHz, which the game and most mods fill.
  - By ear 16 kHz is too dull for gunshots and 11 kHz unusable: stay at 22 kHz or above.
- **When a set runs over, first cut tails with a fade, then turn automatic fire into loops** (one place a burst), then move a sound to another set or split its files over two.
- **Keep a list in the mod's notes of which sound uses which format,** and update it with every sound you add. Nothing in game shows that a format is full: sounds just go missing.

## Changing a playing sound's pitch

- **The game bends some loops itself:** a thruster by 4 semitones up or down with its thrust (`MyThrust.cs`, `UpdateSoundState`), reactors, rotors, wheels and the ship sounds likewise (`ShipSoundGroups.sbc`). Those need one steady loop at middle power and no script.
- **A mod script can't touch the voice:** `emitter.Sound` and its `FrequencyRatio` are off the whitelist. `MyEntity3DSoundEmitter` with `SetPosition`, `SetVelocity`, `VolumeMultiplier`, `PlaySound` and `StopSound` is allowed.
- **Bend the pitch with a claimed speed.** The game multiplies a 3D voice's pitch by a Doppler factor held between 0.9 and 1 (`MyXAudio2.cs:1574-1577`), worked out from `emitter.Velocity`: the game's own Doppler never raises a pitch, and a claimed receding speed lowers it smoothly by up to 10%. For more range, use several cues of one wave with different `<Pitch>` values, each less than 1 / 0.9 from the next.
  - It works only while the player's Doppler option is on; with it off the game sets both speeds to zero (`MyXAudio2.cs:1559-1562`). The sound must still be right at its plain pitch.
  - Pass the emitter's constructor a `dopplerScaler` of 0.001 to take the listener's own speed out, and claim 343.5 x (1 / factor - 1) / 0.001 m/s along the line from listener to emitter.
- **Emitters work on the main thread only** (`MyEntity3DSoundEmitter.cs`, `PlaySound`), and one whose entity is out of the scene stays silent.
