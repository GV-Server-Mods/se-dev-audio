"""Make an intermediate and a far version of a near one-shot sound: a gunshot, hit or blast.

  python <skill>/scripts/distant_sounds.py shot.wav --out made --echo-from echo.wav --far-from far.wav
                                                              made/shot_intermediate.wav, made/shot_far.wav
  python <skill>/scripts/distant_sounds.py shot_a.wav shot_b.wav --out made ...        a set of variants
  python <skill>/scripts/distant_sounds.py shot.wav --out made ... --intermediate echo=-6 --far bass=4 silence=1

It needs two real recordings of your own, which decide most of the result. Both hold one shot, cut so that it comes first and only
its echo follows. Check them for voices, birds, wind and second shots before use: a quiet tail hides them until it is turned up.
  --echo-from  a shot in open country with a clear echo. What follows its pop is laid behind ours, above 250 Hz only, each band as
               far under our pop as it was under its own. Without it the intermediate has no echo.
  --far-from   a big gun or blast recorded from far away, 2 s or longer, that sounds as your far version should. Our shot takes over
               its colour, start and fall, band by band over time, then hands over to its real tail, and our own tail stays
               under it and may outlast it. Without it no far version is made: a filter alone sounds muddy.

Variants of one sound that can play at the same time must not end in the same echo, or they sound hollow together:
  --own-grain  every near sound but the first gets the recorded echo with a fine grain of its own. Loudness and colour stay as
               recorded at every moment. Measured, not yet judged by ear: compare it with the plain echo first. For the far
               versions, run the tool once for each variant with another shot of the same far recording.

Settings, after --intermediate or --far as name=number. The defaults are the versions a listener picked for one heavy gun, but bass=0:
  highs    dB on everything of our shot above 250 Hz: down is duller, up is clearer
  length   s at most, without the silence; 0 is until the last sound ends
  level    dB of loudness against the near sound (K-weighted, loudest 0.4 s); -5 and -11 if left out
  silence  s in front, so that the shot comes after the flash
Intermediate only:
  pop      dB, the crack at the start alone, taken from the near sound itself; 6 if left out
  tail     dB, the near sound's own highs behind the pop: up keeps more of the recording's ring
  echo     dB, the echo of --echo-from: 0 is as strong as in that recording, -9 if left out, -60 or less is none. Given without
           --echo-from it computes an echo from noise, which listeners found unnatural
Far only:
  bass     dB more below 90 Hz than the far recording has: up for a gun bigger than the recorded one, down for a smaller one
  join     s after the start when our shot begins to give way to the recording's tail, over 0.5 s; 0.9 if left out. Set it before
           the recording's echo comes back

Not for loops: the game picks near or far as a sound starts. Wire the tiers with the nearest DistantSound first.
Reads PCM or float .wav, first channel (decode an .xwm first: xWMAEncode in.xwm out.wav); writes 16-bit mono .wav at the near
sound's sample rate. Never overwrites its input. Needs only Python 3.10 or later; allow about half a minute for each near sound.
"""
import argparse
import cmath
import math
import random
import sys
import wave
from array import array
from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from functools import cache
from itertools import accumulate
from operator import mul
from pathlib import Path
from statistics import linear_regression
from typing import TypeVar

from check_sounds import SoundError, biquad, loudness, mono_values, read_sound

EDGES = (250, 500, 1000, 2000, 4000, 8000)  # Hz, between the seven bands
POP_HOLD, POP_GONE, LATE = 0.025, 0.08, 0.5  # s after the pop starts
ECHO_SOURCE = 0.07  # s of the pop that echoes
ROLL_BANDS = 3  # the roll reaches up to 1 kHz
NO_ECHO = -60.0  # dB
ECHO_CAP = -6  # dB against the pop: nearer than that an echo is heard as a second shot
ECHO_DULLS = (0, 0, -1, -2, -6, -14, -26)  # dB a second, for each band
JOIN = (0.08, 0.25)  # s after the pop: a real echo fades in here, once the source's own bang is over
MATCH = 9.0  # dB, the most one band of a real echo is turned to suit the colour of our pop
GRAIN = 0.05  # s, about: longer smears the course of the echo, shorter its colour
GRAIN_RISE = 0.01  # s
REAL_ECHO = -9.0  # dB, the default once there is a source

FAR_EDGES = (45, 90, 180, 350, 700, 1400, 2800, 5600)  # Hz, between the nine bands of the far version
MOST_UP = (14, 14, 14, 16, 20, 24, 24, 12, 0)  # dB, the most each of them is turned up: more would raise hiss
BASS_SHARE = (1, .75, .25, 0, 0, 0, 0, 0, 0)  # of the bass setting
FRAME = 0.002  # s
SMOOTH = ((0, .004), (.08, .02), (.35, .065))  # (s after the start, s): how finely the level is followed from there on
SMOOTH_LOW = (.016, .009, .006, .004)  # s, never finer than this in the lowest bands
ROUNDS = 4  # the bands overlap, so the result is measured and corrected this often
LEAD = 0.03  # s kept before the start
HAND_OVER = 0.5  # s
UNDER = -7.0  # dB of our own tail under the recording's
OUTLAST = 1.1  # s that our own tail rings on, if it is that long
LAST_FADE = 1.3  # s, of our own tail, and of the recording's where length cuts it
CLICK_FADE = 0.05  # s, at the end of the recording
CUT_FADE = 0.65  # s at the end of the far recording that may hold a fade-out: its fall is measured before that
FALL_SEEN = 1.45  # s before that
SLOWEST_FALL = -4.0  # dB a second, past the end of the recording
SHORTEST_FAR = 2.0  # s
CEILING = 0.98
SHORTEST = 0.5  # s


@dataclass(frozen=True)
class Settings:
    """What a user turns on the intermediate version."""
    highs: float = 0.0
    pop: float = 0.0
    tail: float = 0.0
    echo: float = 0.0
    length: float = 0.0
    level: float = -5.0
    silence: float = 0.0


@dataclass(frozen=True)
class FarSettings:
    """What a user turns on the far version."""
    highs: float = 0.0
    bass: float = 0.0
    join: float = 0.9
    length: float = 0.0
    level: float = -11.0
    silence: float = 0.0


AnySettings = TypeVar('AnySettings', Settings, FarSettings)
LowPass = Callable[[list[float], float, int], list[float]]
Render = Callable[[list[float], int, str, bool], list[float]]


@dataclass(frozen=True)
class Shape:
    """What distance does, as measured: dB for each band of the pop, of the noise 0.1 s after it and of that from 0.5 s on."""
    pop: tuple[float, ...]
    after: tuple[float, ...]
    late: tuple[float, ...]
    echo: tuple[tuple[float, float], ...]  # (s after the pop, dB against the pop)
    roll: float  # dB against the boom
    roll_fall: float  # s until the roll is 20 dB down


INTERMEDIATE_DEFAULTS = Settings(pop=6, echo=NO_ECHO, length=4.5)

INTERMEDIATE = Shape(
    pop=(0, -2, -3, -4, -4, -7, -10),
    after=(0, -5, -8, -8, -10, -12, -14),
    late=(0, -10, -16, -18, -20, -22, -24),
    echo=((.03, -40), (.1, -14), (.16, -11), (.26, -13), (.4, -20), (.6, -26), (.95, -33), (1.15, -31), (1.4, -36), (2, -55)),
    roll=-16, roll_fall=1.2)


def ratio(db: float) -> float:
    return 10 ** (db / 20)


def low_pass(x: list[float], hz: float, rate: int) -> list[float]:
    """Second-order Butterworth."""
    if hz >= rate * 0.45:
        return list(x)
    k = math.tan(math.pi * hz / rate)
    norm = 1 + k * math.sqrt(2) + k * k
    b = k * k / norm
    return biquad(x, (b, 2 * b, b), (2 * (k * k - 1) / norm, (1 - k * math.sqrt(2) + k * k) / norm))


def steep_low_pass(x: list[float], hz: float, rate: int) -> list[float]:
    """Third-order Butterworth."""
    if hz >= rate * 0.45:
        return list(x)
    k = math.tan(math.pi * hz / rate)
    norm = 1 + k + k * k
    b = k * k / norm
    first = biquad(x, (k / (1 + k), k / (1 + k), 0), ((k - 1) / (1 + k), 0))
    return biquad(first, (b, 2 * b, b), (2 * (k * k - 1) / norm, (1 - k + k * k) / norm))


def split(x: list[float], rate: int, edges: tuple[int, ...] = EDGES, low: LowPass = low_pass) -> list[list[float]]:
    """Bands that add up to the sound again. Filtered forwards and backwards, so a pop stays in place."""
    lows = [low(low(x, hz, rate)[::-1], hz, rate)[::-1] for hz in edges] + [x]
    return [lows[0]] + [[a - b for a, b in zip(upper, lower)] for lower, upper in zip(lows, lows[1:])]


def added(parts: list[list[float]]) -> list[float]:
    return [sum(values) for values in zip(*parts)]


def loudest(x: list[float], rate: int, seconds: float = 0.01) -> float:
    """Highest level of any stretch that long."""
    size = max(1, round(seconds * rate))
    return max((math.sqrt(sum(v * v for v in x[i:i + size]) / size) for i in range(0, len(x), size)), default=0.0)


def pop_start(highs: list[float], rate: int) -> int:
    """The first moment the highs come within 6 dB of their peak in the first 0.1 s of sound."""
    top = max(map(abs, highs))
    first = next((i for i, v in enumerate(highs) if abs(v) > top / 30), 0)
    near = highs[first:first + rate // 10]
    peak = max(map(abs, near), default=0.0)
    return first + next((i for i, v in enumerate(near) if abs(v) >= peak / 2), 0)


def without_lead(x: list[float], rate: int) -> list[float]:
    """The sound from 2 ms before it first comes within 50 dB of its peak."""
    top = max(map(abs, x))
    first = next(i for i, v in enumerate(x) if abs(v) > top * ratio(-50))
    return x[max(0, first - rate // 500):]


def curve(points: list[tuple[int, float]], samples: int) -> list[float]:
    """Gain for each sample: straight lines in dB between (sample, dB) points."""
    out: list[float] = []
    for (start, a), (end, b) in zip(points, points[1:]):
        step = ratio((b - a) / max(1, end - start))
        gain = ratio(a)
        for _ in range(start, min(end, samples)):
            out.append(gain)
            gain *= step
    return out + [ratio(points[-1][1])] * (samples - len(out))


def dulled(bands: list[list[float]], shape: Shape, settings: Settings, pop: int, rate: int) -> list[list[float]]:
    """The bands of the near sound with highs taken off: little from the pop, more from the noise behind it."""
    marks = [round(s * rate) + pop for s in (POP_HOLD, POP_GONE, LATE)]
    out = []
    for i, band in enumerate(bands):
        highs = settings.highs if i else 0.0
        tail = highs + (settings.tail if i else 0.0)
        crack = shape.pop[i] + highs + (settings.pop if i else 0.0)
        gains = curve([(0, crack), (marks[0], crack), (marks[1], shape.after[i] + tail), (marks[2], shape.late[i] + tail)],
                      len(band))
        out.append([v * g for v, g in zip(band, gains)])
    return out


def echo(direct: list[list[float]], shape: Shape, settings: Settings, pop: int, rate: int, rng: random.Random) -> list[float]:
    """Dense noise, each band as loud as that band of the pop allows, that swells and dies as echoes in open air do."""
    samples = len(direct[0])
    noise = split([rng.gauss(0, 1) for _ in range(samples)], rate)
    out = []
    for i, (band, hiss) in enumerate(zip(direct, noise)):
        even = 1 / math.sqrt(sum(v * v for v in hiss) / samples)
        parts: list[list[float]] = []
        if i:
            top = even * loudest(band[:pop + round(ECHO_SOURCE * rate)], rate)
            levels = [(at, min(ECHO_CAP, level + settings.echo) + ECHO_DULLS[i] * at) for at, level in shape.echo]
            levels.append((levels[-1][0] + 1, levels[-1][1] - 40))
            parts.append(swell(levels, top, pop, rate, samples))
        if i < ROLL_BANDS:
            level = shape.roll + settings.echo
            levels = [(.02, level - 30), (.12, level), (3 * shape.roll_fall, level - 58)]
            parts.append(swell(levels, even * loudest(band, rate, .1), pop, rate, samples))
        out.append([v * math.hypot(*gains) for v, *gains in zip(hiss, *parts)])
    return added(out)


@cache
def turns_of(size: int) -> list[complex]:
    return [cmath.exp(-2j * math.pi * k / size) for k in range(size // 2)]


def fourier(x: list[complex]) -> list[complex]:
    """The discrete Fourier transform of a power of two of values."""
    if len(x) == 1:
        return x
    even = fourier(x[::2])
    odd = [v * w for v, w in zip(fourier(x[1::2]), turns_of(len(x)))]
    return [a + b for a, b in zip(even, odd)] + [a - b for a, b in zip(even, odd)]


def regrained(x: list[float], rate: int, rng: random.Random) -> list[float]:
    """The same loudness and colour at every moment, with random phases."""
    size = 2 ** round(math.log2(GRAIN * rate))
    window = [math.sin(math.pi * (i + .5) / size) for i in range(size)]
    held = [0.0] * size + x + [0.0] * 2 * size
    out = [0.0] * len(held)
    for start in range(0, len(x) + size, size // 4):
        sizes = map(abs, fourier([v * w for v, w in zip(held[start:start + size], window)])[1:size // 2])
        half = [cmath.rect(v, rng.uniform(0, 2 * math.pi)) for v in sizes]
        mirrored = [v.conjugate() for v in reversed(half)]
        for i, (v, w) in enumerate(zip(fourier([0j, *half, 0j, *mirrored]), window), start):
            out[i] += v.real * w / size
    return out[size:size + len(x)]


def own_grain(source: list[float], after: int, rate: int, rng: random.Random) -> list[float]:
    """A recording whose echo, from `after` on, has a grain of its own. The shot stays: the echo is measured by it."""
    rise = round(GRAIN_RISE * rate)
    out = source[:after]
    for i, (old, new) in enumerate(zip(source[after:], regrained(source[after:], rate, rng))):
        part = min(1.0, i / rise)
        out.append(old * (1 - part) + new * part)
    return out


def real_echo(direct: list[list[float]], source: list[float], settings: Settings, pop: int, rate: int,
              grain: random.Random | None = None) -> list[float]:
    """What follows the pop in a real recording, laid behind ours. Each band sits under our pop as it sat under its own.

    The lowest band is left out: a second boom would be heard as a second shot.
    """
    samples, zone = len(direct[0]), round(ECHO_SOURCE * rate)
    bands = split(source, rate)
    begin = pop_start(added(bands[1:]), rate)
    if grain:
        bands = split(own_grain(source, begin + zone, rate, grain), rate)
    turns = [20 * math.log10(max(loudest(ours[:pop + zone], rate), 1e-9) / max(loudest(theirs[:begin + zone], rate), 1e-9))
             for ours, theirs in zip(direct[1:], bands[1:])]
    middle = sorted(turns)[len(turns) // 2]
    first, full = (round(at * rate) for at in JOIN)
    out = [0.0] * samples
    for theirs, turn in zip(bands[1:], turns):
        gain = ratio(min(middle + MATCH, max(middle - MATCH, turn)) + settings.echo)
        for i in range(first, min(len(theirs) - begin, samples - pop)):
            rise = math.sin(math.pi / 2 * min(1.0, (i - first) / (full - first)))
            out[pop + i] += theirs[begin + i] * gain * rise
    return out


def swell(levels: list[tuple[float, float]], top: float, pop: int, rate: int, samples: int) -> list[float]:
    """Gains from (s after the pop, dB) points, nothing before the first."""
    points = [(pop + round(at * rate), level) for at, level in levels]
    return [0.0] * min(points[0][0], samples) + [top * g for g in curve(points, samples)][:max(0, samples - points[0][0])]


def faded(x: list[float], rate: int) -> list[float]:
    """Half a millisecond in, the last third out."""
    out, start, end = list(x), rate // 2000, len(x) // 3
    for i in range(start):
        out[i] *= i / start
    for i in range(end):
        out[-1 - i] *= math.sin(math.pi / 2 * i / end) ** 2
    return out


def at_loudness(x: list[float], rate: int, level: float) -> list[float]:
    gain = ratio(level - loudness(x, rate))
    return [v * gain for v in x]


def intermediate(near: list[float], rate: int, settings: Settings, seed: str, source: list[float] | None = None,
                 grained: bool = False) -> list[float]:
    """The middle version, without the silence in front. The echo comes from the source, if there is one."""
    echoing = settings.echo > NO_ECHO
    last_echo = len(source) / rate if source else INTERMEDIATE.echo[-1][0]
    seconds = max(len(near) / rate, last_echo if echoing else SHORTEST)
    samples = round(min(seconds, settings.length or seconds) * rate)
    bands = split(fitted(near, samples), rate)
    start = pop_start(added(bands[1:]), rate)
    direct = dulled(bands, INTERMEDIATE, settings, start, rate)
    out = added(direct)
    if echoing and source:
        out = added([out, real_echo(direct, source, settings, start, rate, random.Random(seed) if grained else None)])
    elif echoing:
        out = added([out, echo(direct, INTERMEDIATE, settings, start, rate, random.Random(seed))])
    return at_loudness(faded(out, rate), rate, loudness(near, rate) + settings.level)


def fitted(x: list[float], samples: int) -> list[float]:
    return (x + [0.0] * samples)[:samples]


def from_start(x: list[float], rate: int) -> list[float]:
    """The sound from LEAD before it first comes within 20 dB of its peak: a distant recording has noise before the shot."""
    top = max(map(abs, x))
    start = next(i for i, v in enumerate(x) if abs(v) > top / 10) - round(LEAD * rate)
    return [0.0] * -start + x[max(0, start):]


def running_mean(x: list[float], width: int) -> list[float]:
    """Mean of `width` neighbours, an odd number; the ends are held."""
    half = width // 2
    held = [x[0]] * (half + 1) + x + [x[-1]] * half
    sums = list(accumulate(held))
    return [(b - a) / width for a, b in zip(sums, sums[width:])]


def smoothed(x: list[float], frames: float) -> list[float]:
    """Close to a Gaussian of that standard deviation."""
    width = 2 * round(frames) + 1
    for _ in range(3):
        x = running_mean(x, width)
    return x


def far_split(x: list[float], rate: int) -> list[list[float]]:
    return split(x, rate, FAR_EDGES, steep_low_pass)


def course(band: list[float], rate: int, finest: float) -> list[float]:
    """dB of a band in each frame, followed finely at the start and more slowly later."""
    size = round(FRAME * rate)
    power = [sum(v * v for v in band[i:i + size]) / size for i in range(0, len(band) - size + 1, size)]
    out = [0.0] * len(power)
    for start, seconds in SMOOTH:
        weights = [min(1.0, max(0.0, ((i + .5) * FRAME - LEAD - start) / .1)) if start else 1.0 for i in range(len(power))]
        levels = [10 * math.log10(max(v, 0.0) + 1e-13) for v in smoothed(power, max(seconds, finest) / FRAME)]
        out = [old + weight * (new - old) for old, new, weight in zip(out, levels, weights)]
    return out


def courses(bands: list[list[float]], rate: int) -> list[list[float]]:
    return [course(band, rate, SMOOTH_LOW[min(i, len(SMOOTH_LOW) - 1)]) for i, band in enumerate(bands)]


def carried_on(levels: list[float], end: float) -> list[float]:
    """The course of a band with its last clean fall drawn on from CUT_FADE before the end of the recording."""
    last = round((end - CUT_FADE) / FRAME)
    first = max(round((LEAD + .3) / FRAME), last - round(FALL_SEEN / FRAME))
    slope, begin = linear_regression(range(first, last), levels[first:last])
    fall = min(slope, SLOWEST_FALL * FRAME)
    return levels[:last] + [begin + slope * last + fall * (i - last) for i in range(last, len(levels))]


def turned(bands: list[list[float]], gains: list[list[float]], rate: int) -> list[list[float]]:
    """Each band with its gain in dB, one for each frame."""
    size = round(FRAME * rate)
    out = []
    for band, levels in zip(bands, gains):
        points = [(0, levels[0]), *((size * i + size // 2, level) for i, level in enumerate(levels))]
        out.append([v * g for v, g in zip(band, curve(points, len(band)))])
    return out


def shaped_like(near: list[float], theirs: list[list[float]], rate: int) -> tuple[list[list[float]], list[list[float]]]:
    """The bands of the near sound and the gains that give each of them the course of the far recording."""
    bands = far_split(near, rate)
    gains = [[0.0] * len(levels) for levels in theirs]
    for _ in range(ROUNDS):
        ours = courses(far_split(added(turned(bands, gains, rate)), rate), rate)
        gains = [[min(most, max(-60.0, gain + goal - level)) for gain, goal, level in zip(*rows)]
                 for *rows, most in zip(gains, theirs, ours, MOST_UP)]
    return bands, gains


def far(near: list[float], rate: int, settings: FarSettings, real: list[float]) -> list[float]:
    """Our shot with the colour, start and fall of a real far recording, then that recording's own tail over ours."""
    recorded = from_start(real, rate)
    end = len(recorded) / rate
    shot = from_start(near, rate)
    rings = min(max(end, len(shot) / rate), end + OUTLAST)
    samples = round(min(rings, settings.length or rings) * rate)
    whole = max(samples, len(recorded))
    recorded = at_loudness(fitted(recorded, whole), rate, -20)
    theirs = [carried_on(levels, end) for levels in courses(far_split(recorded, rate), rate)]
    bands, gains = shaped_like(at_loudness(fitted(shot, whole), rate, -20), theirs, rate)
    for i, (levels, share) in enumerate(zip(gains, BASS_SHARE)):
        lift = [settings.bass * share * min(1.0, max(0.0, (1.6 + LEAD - k * FRAME) / 1.2)) for k in range(len(levels))]
        highs = settings.highs if i and FAR_EDGES[i - 1] >= EDGES[0] else 0.0
        gains[i] = [level + more + highs for level, more in zip(levels, lift)]
    ours = added(turned(bands, gains, rate))
    return at_loudness(handed_over(ours, recorded, settings.join, end, samples, rate), rate, loudness(near, rate) + settings.level)


def handed_over(ours: list[float], recorded: list[float], join: float, end: float, samples: int, rate: int) -> list[float]:
    """Our shot gives way to the recording's tail, stays under it, and comes back as the recording ends."""
    begin, back, last = LEAD + join, end - CUT_FADE, samples / rate
    closing = LAST_FADE if last < end else CLICK_FADE
    part = lambda time, start, seconds: min(1.0, max(0.0, (time - start) / seconds))
    out = []
    for i in range(samples):
        time = i / rate
        over = part(time, begin, HAND_OVER)
        own = 1 - over * (1 - ratio(UNDER)) * (1 - part(time, back, .5))
        own *= math.cos(math.pi / 2 * part(time, last - LAST_FADE, LAST_FADE)) ** 2
        tail = math.sin(math.pi / 2 * over) * math.cos(math.pi / 2 * part(time, min(end, last) - closing, closing)) ** 2
        out.append(ours[i] * own + recorded[i] * tail)
    return out


def resampled(x: list[float], old: int, new: int) -> list[float]:
    """The same sound at another sample rate, through a windowed sinc."""
    common = math.gcd(old, new)
    up, down = new // common, old // common
    limit = min(1.0, new / old) * .95
    half = math.ceil(24 / limit)

    def kernel(shift: float) -> list[float]:
        points = [k - shift for k in range(1 - half, half + 1)]
        weights = [(math.sin(math.pi * limit * t) / (math.pi * t) if t else limit) * math.cos(math.pi / 2 * t / (half + 1)) ** 2
                   for t in points]
        total = sum(weights)
        return [w / total for w in weights]
    kernels = [kernel(phase / up) for phase in range(up)]
    held = [0.0] * half + x + [0.0] * (half + 1)
    out = []
    for i in range(len(x) * up // down):
        whole, phase = divmod(i * down, up)
        out.append(sum(map(mul, held[whole + 1:whole + 1 + 2 * half], kernels[phase])))
    return out


def write_sound(path: Path, x: list[float], rate: int, silence: float) -> None:
    values = array('h', [0] * round(silence * rate) + [round(v * 32767) for v in x])
    if sys.byteorder == 'big':
        values.byteswap()
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(values.tobytes())


def parse_settings(words: list[str], default: AnySettings) -> AnySettings:
    known = {f.name for f in fields(default)}
    values: dict[str, float] = {}
    for word in words:
        name, _, number = word.partition('=')
        if name not in known:
            raise ValueError(f'unknown setting {word!r}: use name=number with {", ".join(sorted(known))}')
        try:
            values[name] = float(number)
        except ValueError:
            raise ValueError(f'{word!r} needs a number') from None
        if not math.isfinite(values[name]):
            raise ValueError(f'{word!r} needs a finite number')
    settings = replace(default, **values)
    if settings.silence < 0:
        raise ValueError('silence can\'t be below 0')
    if settings.length and settings.length < SHORTEST:
        raise ValueError(f'length must be 0 or at least {SHORTEST:g} s')
    if isinstance(settings, FarSettings) and settings.join < 0:
        raise ValueError('join can\'t be below 0')
    return settings


def read_shot(path: Path) -> tuple[list[float], int]:
    """The sound without the silence in front, and its sample rate."""
    sound = read_sound(path)
    x = mono_values(sound)
    if not any(x):
        raise SoundError('is silent')
    return without_lead(x, sound.rate), sound.rate


@dataclass(frozen=True)
class Donor:
    """A real recording the user supplies."""
    values: list[float]
    rate: int

    @classmethod
    def from_file(cls, path: Path, shortest: float) -> 'Donor':
        values, rate = read_shot(path)
        if len(values) < shortest * rate:
            raise SoundError(f'is shorter than {shortest:g} s, too short to hold an echo')
        return cls(values, rate)

    def at(self, rate: int) -> list[float]:
        return self.values if rate == self.rate else resampled(self.values, self.rate, rate)


@dataclass(frozen=True)
class Tier:
    name: str
    settings: Settings | FarSettings
    render: Render


def make(path: Path, out: Path, tier: Tier, first: bool) -> str:
    """Write one version and say what it is."""
    near, rate = read_shot(path)
    x = tier.render(near, rate, path.stem + tier.name, first)
    peak, note = max(map(abs, x)), ''
    if peak > CEILING:
        x = [v * CEILING / peak for v in x]
        note = f'; turned down {20 * math.log10(peak / CEILING):.1f} dB to keep its peak whole, so raise its cue\'s Volume'
    target = out / f'{path.stem}_{tier.name}.wav'
    silence = tier.settings.silence
    write_sound(target, x, rate, silence)
    return f'{target}: {len(x) / rate:.2f} s after {silence:g} s of silence, {tier.settings.level:+g} dB{note}'


def donor(path: Path | None, shortest: float, parser: argparse.ArgumentParser) -> Donor | None:
    try:
        return Donor.from_file(path, shortest) if path else None
    except (SoundError, OSError) as error:
        parser.error(f'{path}: {error}')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('near', nargs='+', type=Path, help='near sounds, .wav')
    parser.add_argument('--out', type=Path, required=True, help='folder for the made sounds')
    parser.add_argument('--echo-from', type=Path, metavar='echo.wav', help='real recording of one shot whose echo to use')
    parser.add_argument('--far-from', type=Path, metavar='far.wav', help='real recording of one far shot to shape the far version by')
    parser.add_argument('--own-grain', action='store_true', help='every near sound but the first gets an echo grain of its own')
    parser.add_argument('--intermediate', nargs='*', default=[], metavar='name=number', help='settings of the middle version')
    parser.add_argument('--far', nargs='*', default=[], metavar='name=number', help='settings of the far version')
    args = parser.parse_args(argv)
    default = replace(INTERMEDIATE_DEFAULTS, echo=REAL_ECHO) if args.echo_from else INTERMEDIATE_DEFAULTS
    try:
        middle, distant = parse_settings(args.intermediate, default), parse_settings(args.far, FarSettings())
    except ValueError as error:
        parser.error(str(error))
    if args.far and not args.far_from:
        parser.error('--far needs --far-from: a real far recording')
    if args.own_grain and (not args.echo_from or len(args.near) < 2):
        parser.error('--own-grain needs --echo-from and two or more near sounds')
    if len({path.stem for path in args.near}) < len(args.near):
        parser.error('two near sounds have the same name')
    made = {(args.out / f'{path.stem}_{tier}.wav').resolve() for path in args.near for tier in ('intermediate', 'far')}
    if made & {path.resolve() for path in [*args.near, args.echo_from, args.far_from] if path}:
        parser.error('a made sound would replace a near one or a recording: choose another --out')
    source, real = donor(args.echo_from, SHORTEST, parser), donor(args.far_from, SHORTEST_FAR, parser)
    tiers = [Tier('intermediate', middle, lambda x, rate, seed, first: intermediate(
        x, rate, middle, seed, source.at(rate) if source else None, args.own_grain and not first))]
    if real:
        tiers.append(Tier('far', distant, lambda x, rate, seed, first: far(x, rate, distant, real.at(rate))))
    else:
        print('No far version: it needs --far-from, a real recording from far away.', file=sys.stderr)
    if middle.echo <= NO_ECHO:
        print('The intermediate version has no echo: give --echo-from, a real recording with one.', file=sys.stderr)
    args.out.mkdir(parents=True, exist_ok=True)
    failed = False
    for path in args.near:
        first = path == args.near[0]
        try:
            for tier in tiers:
                print(make(path, args.out, tier, first))
        except (SoundError, OSError) as error:
            print(f'{path}: {error}', file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
