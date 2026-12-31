# Engines and machines that run on

For ship, aircraft and vehicle engines, thrusters, lifts, doors and other looping sounds. [SOFT] unless tagged: defaults to check by ear, tuned in play on propeller engines and a lift; distances are starting points. File rules for loops: `references/game-sound.md`, "Loops".

## Recordings

- **One machine for the whole set:** start, idle, run-up, one loop for each power level, stop. A set recorded from one engine at fixed speeds beats anything cut from fly-bys, cockpit tracks and old film. Parts from different engines don't fit together, however good each is alone.
- **Outside, not cockpit,** unless it is the wave heard from inside (`Type="D2"`).
- **Join parts at their loudest note, not at the engine speed on the label.** A run-up into a loop whose main note sits an octave away sounds like slowing down. Leave the speed of near recordings alone apart from small bends.
- **Steady first:** pitch, loudness and tone within 2 to 3 dB from start to end, or every pass of the loop shows. Swell and wander come from a script or from several voices, not from the file.

## Making a loop

- **4 to 10 s long,** cut where start and end match best, the last quarter second crossfaded into the opening. Do nothing else to a near loop but set its level.
- **A sound always starts at its beginning,** so a loop that restarts often (pitch steps, near and far, a new owner) repeats the same opening. If a script restarts it, ship the loop at several starting points, up to eight for a close pass, and take another each time.
- **Fade both ways over a restart:** the old voice to silence, the new one from silence, sine-shaped so the sum stays level, 0.3 s near and 0.7 s far. Cutting the old one at half volume is heard as steps.

## Near and far

- **The far version is a darker copy of a clean close recording:** tuned to the near loop's main note, highs rolled off from a few hundred Hz, blurred with echo, loudness evened. Recordings made far away tend to be noisy, and cleaning makes them worse. Keep some low rumble that slowly swells.
- **In a script, cross over slowly on an S-curve,** level at the middle: about 200 to 900 m for a loud engine, wider for something fast. A cubed curve or a narrow change is heard as a switch.
- **A plain cue can't follow an engine out and back.** [HARD] A running loop changes version once, then stays on it until it stops or leaves its range, and a blend freezes where it began (`references/game-sound.md`, "Distant versions"). So give a plain engine cue one distant version and no `DistanceCrossfade`, and put the switch where the two sound most alike. Anything players fly past or circle needs a script.
- **No travel delay inside a loop file.** The wait repeats at each restart and is wrong as the distance changes. Only a script can hold it.

## Pitch

- **Bend with load and speed, more in a dive and less in a climb.** Speed alone leaves a machine at constant speed flat. A start for a propeller aircraft: about 20% down at take-off speed, 6% up at full, up to 12% off in a climb.
- **Steps of 3.5% or less, each faded.** Steps of 7% with short fades are choppy.
- **Bring Doppler in over a few seconds** after a launch, or it is heard as the engine slowing, and let pitch follow quickly near the listener, slowly far away.

## Several at once

- **Two identical loops sound like one, spread wide.** Give each machine its own fixed tune (2% down to 4% up) and its own starting point. Set it once: the cue's `PitchVariation` changes at every restart and warbles.
- **A crowd far off turns into a beehive.** Take the buzz above the main note out of the far loop, and let a crowd share the loudness of about two.
- **Count the voices:** near, far, slow and fast loops of one craft hold a place each. Drop voices that are inaudible.

## Machines that run all day

- **Softer than feels right on its own.** What repeats all the time tires the ear at a level that is fine once: try half the volume, `VolumeCurve` `Poly2` and an early distant version.
- **Take out whistles and harsh highs, keep a little motor bass.**
- **A cycle of fixed length** (a door, a lift) can be one timed, non-looping file. It never switches to its distant version, and someone who arrives halfway hears nothing.
- **Stops overlap the loop:** fade the loop under the stop sound over about 0.4 s, and play the stop softer than the loop.

## When to script

A ship's own engine and thruster sounds come from its ship sound group, which also mutes a custom thruster: `references/game-systems.md`, "Ship sounds".

[HARD] The game bends thrusters, reactors, rotors and wheels by itself (`references/game-sound.md`, "Changing a playing sound's pitch"). Script an engine only for what a cue can't do: a near-to-far change that is gradual or happens more than once, sound that arrives late by distance, more than a fixed pitch, crowd sharing, hand-over between two objects. Tell the user what the script adds and costs, and get a yes first.

- Start a sound on "due or overdue", never on "due this very tick": a skipped tick leaves it silent.
- A rhythm that sounds wrong in game is often the trigger, not the sound: check how the weapon or block fires before changing files.
- For a WeaponCore drone or missile, see "An engine sound that holds up in a fight" in the `se-dev-weaponcore` skill's quirks §20.
