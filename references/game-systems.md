# What the game plays by itself, and what it can't do

[HARD] unless tagged: read in the decompiled game 1.211.019, so what a listener hears of it is still worth a check in game. Citations are `file:line`. `MyXAudio2.cs`, `MySourceVoice.cs`, `MyWaveBank.cs` and `MyCueBank.cs` are under `VRage.Audio/VRage/Audio/`, `MyFakes.cs` under `Sandbox.Game/Sandbox/Engine/Utils/`, every other file under `Sandbox.Game/Sandbox/Game/` in the folder its section names. The cue itself, distance, files and the limit of 128: `references/game-sound.md`.

## What the game can't do

Bake these into the files, or leave them out of the plan.

- **No reverb.** The option exists, but the call behind it is empty and its switch is off (`MyXAudio2.cs:670-672`, `MyFakes.cs:1244`). Echo of a hangar, canyon or open field must be in the recording, the same everywhere.
- **No muffling by walls or distance.** A cue has no filter for either; the only low-pass effects are those in "Worlds with realistic sound". A distant version of the cue is the only way to make far sounds darker.
- **No limiter on the whole mix** (`MyFakes.cs:1006`). Loud sounds add up, so leave room: what plays together must fit together.
- **No ducking,** apart from ship sounds under their own speed-up and speed-down sounds. A shot can't push an engine down; keep the engine quieter.
- **No priority.** When a format's 128 places are full, whatever comes next is lost, however important.
- **No travel time.** Sound arrives with the flash. Only a script, or silence at the front of a file, can hold it back.
- **Three volumes only:** game, HUD and music. A cue's `Category` moves it to HUD (`HUD`) or music (`Music`); any other name changes nothing in the mix.
- **Ears are the camera,** not the character or ship: a chase camera 50 m back hears the ship from 50 m.

## Ship sounds

A ship with a controller and thrusters or wheels gets a sound set of its own from `ShipSoundGroups.sbc`; the comments in that file describe every sound in it. Code: `EntityComponents/MyShipSoundComponent.cs`.

- **The group is picked by the ship's mass and grid size:** the one with the highest `MinWeight` below its mass that allows the size. A wheel suspension's `SoundDefinitionId` overrides it (`:1051-1078`). A mod can add groups, for example for light craft, but not tie one to a single ship or cockpit.
- **While a group applies, the ship silences its own blocks** that have `SilenceableByShipSoundSystem` (`:1128-1155`). All the game's thrusters do, so **a thruster copied from one has a `PrimarySound` nobody hears on an ordinary ship**. Leave the tag out of the new block's definition to hear it, on top of the group's sounds.
- **A new `ThrusterType` name sounds like ion.** Only Hydrogen, Atmospheric and Prototech have sounds of their own.
- **Loops follow speed, not thrust,** by a player option that is on from the start (`:631-634`): hovering is quiet and coasting loud. Write group sounds for speed: a slow, a medium and a fast band, `FullSpeed` 96 m/s. On a world with a higher speed limit everything above that sounds the same.
- **Bands change with a hard restart,** so slow, medium and fast loops should share one main note and open softly.
- **The game bends the pitch up by up to 4 semitones** with speed (`:432`, `:442`). Leave that room: a loop that whines at rest shrieks at full speed.
- **They start only within `MaxUpdateRange`, 50 m** of the ship. A ship heard from afar needs sound from its blocks, weapons or a script.

## Blocks

- **`PrimarySound` runs while the block works, `ActionSound` when it does its job, `DamagedSound` while it is badly damaged, `DestroySound` once.** Which of them a block uses depends on its type: test on the real block.
- **A block looks at its distance every 100 ticks** (`Entities/Cube/MyFunctionalBlock.cs:389-405`), so a loop comes in up to 1.7 s after you walk into range, and without its `Start` wave. `UpdateDistance` above 0 is the range where the sound runs; set it a little above `MaxDistance` and the loop is already going, unheard, when the player arrives (`MyXAudio2.cs:1751-1755`).
- **Walking out of range stops a loop without its `End`;** switching the block off plays it (`Entities/MyEntity3DSoundEmitter.cs:345-356`, `:1034-1037`).
- **A sound comes from the middle of the block's box,** however large, unless the caller gives a place.
- **To put a cue in the sound block's list,** add a `SoundCategoryDefinition` with a `SoundDesc` for it, as `SoundCategories.sbc` does. The block's range and volume sliders replace the cue's `MaxDistance` and `Volume` (`SpaceEngineers.Game/.../MySoundBlock.cs:373-383`).

## Hits, footsteps and collisions

One table drives them all: `PhysicalMaterialDefinition` in `MaterialProperties.sbc`, a sound for each pair of materials and each event (`Hit` for bullets, `Start` for collisions, `Walk`, `Run`, `Sprint`, `CrouchWalk`, `Fall`).

- **A pair is written once and works both ways,** and a material takes its missing pairs from `InheritFrom` (`MyMaterialPropertiesHelper.cs`). A mod's new material without `InheritFrom` or pairs is silent to walk on and to hit.
- **Collisions pick by mass and speed** with `AlternativeImpactSounds`: the heaviest entry the object reaches. Without them the pair's one sound serves a dropped tool and a crashing ship.
- **An object makes one collision sound in 30 ticks,** none below 0.5 m/s, and from half volume up to full at 10 m/s (`World/MyAudioComponent.cs:26`, `:275`, `:333`).
- **Bullet hits of the game's own guns** are heard within 100 m of the player, and one per spot in about 60 ms (`Weapons/MyProjectile.cs:71-79`, `:1027-1037`), "spot" being a cube of 25 m, so a fast gun's hits thin out by themselves.
- **Hits, blasts, collisions and building share 50 emitters.** When all are busy the next sound is dropped (`World/MyAudioComponent.cs:30`, `:101-126`): another reason to keep hits short. They can't manage a loop: give them one-shot cues only.

## Worlds with realistic sound

`RealisticSound` is a world setting, off unless the host turns it on. All of this section applies only there (`Entities/MyEntity3DSoundEmitter.cs`).

- **Without air, a sound is heard only through contact:** the thing the player controls, the weapon in hand, and grids joined to the one they sit in or stand on (`:433-583`, `:1096-1108`). An enemy's guns and engines in space are silent. "Air" there means a planet's atmosphere at more than half density around the player.
- **What plays its `Real` version, as in a vacuum, has no direction and no Doppler,** and doesn't follow `VolumeCurve` (`MyXAudio2.cs:1583-1600`).
- **Helmet and closed cockpit put a low-pass filter over sounds** (`:666-712`, frequencies in `AudioEffects.sbc`): 1,800 Hz for a helmet in air, 750 Hz for a closed cockpit in air. A sound that lives above that, such as a hiss or a click, vanishes, so give warnings some middle.
- **Cue fields for it:** `ModifiableByHelmetFilters` false leaves the filters out (use it for warnings, music and voices), `RealisticVolumeChange` scales the volume, `RealisticFilter` and `ArcadeFilter` name the filter for a helmet without air.
- **Test a mod in both kinds of world.** Most play with it off, and there none of these filters exist.

## Planets, weather and characters

- **Planet ambience** follows height, latitude and sun by the planet generator's `SoundRules`, blended over 5 s. In an enclosed place it fades to nothing: 26 rays of 25 m decide (`EntityComponents/MyEntityReverbDetectorComponent.cs`). Weather has an `AmbientSound` of its own, cut to 30% in a closed cockpit (`SessionComponents/MySectorWeatherComponent.cs:1644-1693`).
- **These play in 2D.** Make them steady, wide in time and without events that seem to have a place.
- **A character's steps start when a foot lands,** at least 0.1 s apart, unless the character definition sets `LoopingFootsteps` (`Components/MyCharacterSoundComponent.cs`): short one-shots, no rhythm in the file.
- **Wind for a falling or flying character** (`FastFlySoundName`) needs a planet's air, fades in from 40 to 80 m/s and pushes the planet ambience down by as much.

## Music and warnings

- **A music cue** has `<Category>Music</Category>`, a `D2` wave, a `MusicCategory` and `StreamSound` true. It joins the pool of its category: `Space`, `Calm`, `Mystery`, `Planet`, `Danger`, `Building`, `LightFight`, `HeavyFight` (`MyCueBank.cs:126-136`, `Audio/MyMusicController.cs:66-78`). The game plays each piece of a category once before it repeats, with a few seconds of quiet between.
- **A planet generator can name its own `MusicCategories`** (`Audio/MyMusicController.cs:418-475`).
- **Sounds steer the music.** `DynamicMusicCategory` (`LightFight`, `HeavyFight`, `Building`) and `DynamicMusicAmount` on a cue add to a counter each time it plays, and at 100 the fight music starts (`:331-371`; for `Building` 7,000). A modded gun without them never does. The game's own values run from 3 to 25: give a heavy gun more, a fast gun little.
- **The interface sounds have fixed names** (`HudClick` and so on): a cue of the same name in a mod replaces one.

## Playing sounds from a mod script

- **An emitter follows only its newest sound.** Play a second without `stopPrevious` and the first runs on by itself, stuck at its last direction and volume. One emitter for each sound that can overlap.
- **`SetPosition` keeps the place relative to the camera at that moment** (`Entities/MyEntity3DSoundEmitter.cs:303-313`). For anything longer than a blink call it every tick, or the sound travels with the camera.
- **Stop with `StopSound(true)`,** which fades over about 0.2 s. `StopSound(false)` lets a loop play its `End`, but cuts a one-shot dead, with a click (`MySourceVoice.cs:375-394`).
- **`MyVisualScriptLogicProvider`** (`Sandbox.Game`) needs no emitter: `PlaySingleSoundAtPosition` and `PlaySingleSoundAtEntity`, called on the server, play a one-shot for every player; the versions ending in `Local` play on this machine only. `MusicPlayMusicCue` and `MusicPlayMusicCategory` start music (`MyVisualScriptLogicProvider.cs:1641-2027`).
- **Sound made by a script:** `emitter.PlaySound(byte[] buffer, volume, maxDistance)` plays 16-bit mono samples at 24,000 Hz and queues up to 62 buffers (`Entities/MyEntity3DSoundEmitter.cs:743-764`, `MySourceVoice.cs:313-315`). It is outside the limit of 128 and fades in a straight line. Every member of the emitter's class is open to mods by namespace. [SOFT] No example seen: try it in game first, and call `Cleanup()` when done, since nothing else frees the voice.

## Memory and loading

- **Every sound file of every cue is read whole into memory when the world loads,** played or not (`MyWaveBank.cs:63-98`). Memory equals file size: a minute is about 0.35 MB as `.xwm` at 48 kbit/s and 5 MB as 16-bit mono `.wav` at 44.1 kHz.
- **`StreamSound` true reads the file when it plays instead.** Use it for music and long ambience, not for shots: the read happens at that moment, and a stereo file is refused in a `D3` wave.
- **One file, one role.** The game keeps a file once by its path, and the first cue to name it settles whether it loops. The same file as `Start` in one place and `Loop` in another breaks one of the two (`MyWaveBank.cs:73-90`): ship a copy.
