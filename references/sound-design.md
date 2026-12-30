# What working sound designers do, fitted to this game

[SOFT] throughout: professional practice, standards and a few studies, each with its link, turned into what a mod can do. The game has no ducking, no priority, no reverb and no filter by distance (`references/game-systems.md`, "What the game can't do"), so nearly all of it is decided in the files and the cues. Nothing here outranks a listener's verdict.

## Plan the mix before the files

- **Rank the sounds by importance,** then set each one's `Volume` and `MaxDistance` by rank. [Halo Infinite's team](https://www.halowaypoint.com/news/inside-infinite-march-2021) found that loudness by distance alone left players under a wall of gunfire, unable to tell where the danger was. They fixed it with a live priority system. This game has none, so the ranking must sit in the cues.
- **Give each kind of weapon its own part of the spectrum,** so a heavy shot is still heard through many light ones. [The DUST 514 team](https://blog.playstation.com/archive/2013/02/28/crafting-the-sound-of-dust-514) borrowed this from music mixing. For example: deep bass for heavy guns only, a clear middle for medium ones, a short bright crack for light ones.
- **Keep deep bass for the few that matter.** [Splice's guide](https://splice.com/blog/design-weapon-sound-video-games/) sees little reason for most other weapons to use it. A cue here can't tell the player's gun from an enemy's, except through a `D2` wave in the controlled ship, so decide by weapon class.
- **Thin out what plays all the time.** For [Battlefield 1](https://www.asoundeffect.com/battlefield-1-sound/) DICE cut middle and lows from ambience to make room for guns and vehicles. The same goes for a mod's machines and weather. Keep the little motor bass a machine needs to be recognised.
- **Let powerful things carry farther instead of louder.** [Helldivers 2](https://www.asoundeffect.com/helldivers-2-game-sound-design/) gives strong enemies a gentler falloff so they are heard coming. Here that is a longer `MaxDistance`, or a flatter `VolumeCurve`.
- **Judge a sound in a crowd as well as alone.** The Halo page above warns that detail which impresses solo spoils the mix once 50 to 100 sounds play. Render a test: the new sound over a busy bed of the mod's own guns, engines and hits, with their real volumes. Ask whether it is heard, and whether everything else still is.

## Repetition and tired ears

- **Count which sounds play most, and spend the work there.** [A sound designer's method](https://www.asoundeffect.com/game-audio-immersion/): play for a while and tally. Doors, footsteps, tools and small guns usually win, not the big cannon.
- **More variants make the odd one out easier to hear** (same article). Compare every new variant with the whole set, and drop the misfit instead of adding more.
- **Don't vary signals.** A warning, a lock-on or a pickup is known by being the same each time (same article). One file, no `PitchVariation`.
- **Take the edge off fast guns.** After long stress tests the Helldivers 2 team kept lowering the brightness of its weapons, sometimes more the longer a gun fired. For a loop, soften the highs a little and let the first shots in `Start` be the bright ones.
- **What is harsh, in numbers:** sounds are found unpleasant mostly around [2 to 5 kHz](https://www.ncl.ac.uk/press/articles/archive/2012/10/nastynoiseswhydowerecoilatunpleasantsounds.html). In [a listening test](https://eld.bl.uk/catalog/100049897832_0x000001) a clear tone at 2,100 Hz annoyed as much as noise up to 12 dB louder, while tones at 50 and 110 Hz cost nothing. So take the whine out of a machine and leave its hum.
- **Throbbing at [40 to 80 times a second](https://www.nature.com/articles/s41467-019-11626-7) is especially unpleasant.** Listen for it in a motor and in a gun loop above about 2,400 rounds a minute.

## Loops

- **Listeners can learn a loop of 10 s and more,** even in plain noise ([study](https://isidore.co/misc/Physics%20papers%20and%20books/Zotero/storage/36B8DFKW/Warren%20et%20al.%20-%202001%20-%20Detection%20of%20acoustic%20repetition%20for%20very%20long%20stochastic%20patterns.pdf)), so length alone doesn't hide one. Take out each click, creak or thump that stands out; if you want them, a script plays them as separate one-shots.
- **Two layers of different lengths** hardly ever line up the same way twice ([ZapSplat](https://zapsplat.com/the-secret-of-looping-no-one-told-me-for-ages)). It costs a second emitter and a second place, so keep it for the one machine players stand beside.
- **An engine pulling and an engine coasting are two recordings,** not one at two pitches; steady running lies between them ([engine recordist](https://gamedeveloper.com/audio/capturing-engine-sounds-for-games)). Worth it only for an engine a script drives.
- **Sweep slowly through the whole range** and listen where two loops meet. If it turns hollow, choose a closer pair; don't repair it with an equaliser ([BeamNG's guide](https://documentation.beamng.com/modding/vehicle/sections/sounds/engine_audio/)).

## Distance

- **Air takes highs, hardly any lows.** In [ISO 9613-2](https://puc.sd.gov/commission/dockets/electric/2019/el19-003/KMExhibit9.pdf), at 20 °C and 70% humidity, a kilometre costs about 3 dB at 500 Hz, 5 dB at 1 kHz, 9 dB at 2 kHz and 23 dB at 4 kHz; dry air takes far more of the highs. Echo and ground do the rest.
- **Keep what makes the weapon recognisable.** The DUST 514 team didn't use one filter for all far guns: it kept each weapon's most distinctive band and added open-air echo.
- **A passing shell is two sounds:** a whizz heard widely, and for faster-than-sound rounds a crack heard only close to the path ([PUBG](https://www.pcgamer.com/how-gunshot-sounds-work-in-playerunknowns-battlegrounds)). The crack comes from the round, not the gun, and [fades into the background away from its path](https://fdn.montana.edu/rmaher/publications/maher_aac_0406.pdf). So keep it out of the distant shot, and put it in the fly-by sound with a short range.

## Loudness

- **No loudness standard fits a single file.** The [game industry's figure](https://www.audiogang.org/wp-content/uploads/2015/04/IESD-Mix-Ref-Levels-v03.02.pdf), about -24 LUFS with peaks under -1 dBTP, is for a long stretch of a whole console game. Never normalise a shot to it. It serves to check a recording of several minutes of play, and it leaves room for loud moments.
- **Integrated LUFS is wrong for short sounds:** it is built from [0.4 s blocks and drops incomplete ones](https://www.itu.int/dms_pubrec/itu-r/rec/bs/R-REC-BS.1770-4-201510-S!!PDF-E.pdf). Compare the loudest 0.4 s, as `check_sounds.py --compare` does.

## Too many at once

- **A one-shot that is dropped is rarely missed; a loop is.** [An Avalanche sound designer](https://splice.com/blog/dynamic-game-audio-mix/) advises not starting surplus one-shots at all, and tracking only loops. A script that plays its own sounds should skip the far and small ones before the 128 places run out, and never the player's own.
- **Set a shortest time between two starts of one sound** ([Unreal's version](https://dev.epicgames.com/documentation/en-us/unreal-engine/sound-concurrency-reference-guide)). In a cue that is `PreventSynchronization`, which drops only starts farther away than the last; a script can do it for every start.
- **Several identical guns on one craft: let one sound for all** when you have no salvo file. [War Robots](https://gamedeveloper.com/audio/how-to-record-a-giant-mech-recording-sound-design-with-war-robots) mutes the others.

## Warnings and signals

- **A recipe from [helicopter warnings](https://generic.wordpress.soton.ac.uk/isvr-new/wp-content/uploads/sites/422/2024/02/AC527A_helicopter_auditory_warnings_ocrscan.pdf):** pulses of 100 to 150 ms with soft edges, in a rhythm of its own; less than 150 ms between pulses when it is urgent, more than 300 ms when not; lowest note between 150 and 1,000 Hz with several overtones between 1 and 4 kHz; 15 to 25 dB over what would just be heard in the noise. A single high beep breaks most of these.
- **Faster means more urgent,** and an uneven rhythm pulls back a wandering mind ([study](https://www.mcgill.ca/mpcl/files/mpcl/suied_2008_jepappl.pdf)). Keep the fastest for what kills.
- **Keep it short or let it stop.** Its overtones sit in the band that tires the ear.
- **Never let a sound be the only sign of danger;** add a light, text or effect ([Xbox guideline](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/103)). Here there is a second reason: a full format drops a warning like anything else. Category `HUD` has places of its own, for a warning only the player hears.

## Energy weapons and other invented sounds

- **Put something real and heavy underneath:** a cannon, a slammed door ([Starfield](https://www.asoundeffect.com/starfield-game-audio/)). Pure synthesis tends to lack weight.
- **Starting points:** a zap is [a short, steep fall in pitch](https://www.asoundeffect.com/supreme-scifi-weapon-sound-effects/); a charge-up is slightly detuned tones that rise from a soft start; a shield or field can be a bowed or rubbed metal tone.
- **Match a charge-up to the weapon's real delay,** or the shot lands before or after its peak.

## Where the sources disagree with this skill

The skill's rule stands, since a listener settled it; offer the other way when the default doesn't please.

| This skill | The other view |
| :--- | :--- |
| A heavy gun holds its blast 0.2 to 0.6 s before it falls 10 dB (`references/guns-and-blasts.md`, "Shots") | Halo Infinite cut the time at full level sharply, to keep a big fight clear. Both agree on a long ring that falls. For fast or numerous guns, go shorter. |
| Heavy compression, limiting and distortion make a blast flat (`references/making-sounds.md`, "Building from layers") | [Some gun designers](https://designingsound.org/2010/04/chuck-russom-special-gun-sound-design/) do it on purpose, for power; Halo Infinite moved away from it. Try it on one layer, never on the whole sound first. |
| Far shots: a band of 30 to 900 or 1,500 Hz, 6 to 9 dB softer (`references/guns-and-blasts.md`, "Distant shots") | Darker than air alone makes it within a kilometre or two: a choice of style. If far guns sound muffled or all alike, open the filter or keep each gun's own band. |
| One fixed second of silence before a far shot | Right near 340 m only, by the speed of sound. |
| Synthetic layers sound fake | True for realistic sounds. Invented weapons use them everywhere, over a real one. |
