"""Make an intermediate and a far version of a near one-shot sound: a gunshot, hit or blast. Prototype.

  python <skill>/scripts/distant_sounds.py shot.wav --out made            made/shot_intermediate.wav, made/shot_far.wav
  python <skill>/scripts/distant_sounds.py shot_a.wav shot_b.wav --out made        a set of variants, each with its own echo
  python <skill>/scripts/distant_sounds.py shot.wav --out made --echo-from real.wav        the echo of a real recording
  python <skill>/scripts/distant_sounds.py shot.wav --out made --intermediate pop=3 echo=0 --far highs=-4 silence=1

Settings, after --intermediate or --far as name=number. 0 dB is what recordings at that range measured, and the default
except where given:
  highs    dB, everything above 250 Hz, pop and echo included: down is duller, up is clearer
  pop      dB, the crack at the start alone, taken from the near sound itself; the intermediate default is 6, a listener's pick
  tail     dB, the near sound's own highs behind the pop: up keeps more of the recording's ring
  echo     dB, the open-air echo, computed or from --echo-from; -60 or less leaves it out, so that only the filtered near
           sound is left, which is the intermediate default. With --echo-from 0 is as strong as in that recording, -9 the default
  length   s without the silence; 0 is as long as the near sound, or until the last echo if that is later
  level    dB of loudness against the near sound (K-weighted, loudest 0.4 s); -4 and -9 if left out
  silence  s in front, so that the shot comes after the flash

What it does, from close, middle and far recordings of the same guns. A filter alone gives only the first:
1. Takes highs off: at middle range 2 to 4 dB up to 4 kHz and 7 to 10 above, from afar a steeper slope.
2. Keeps the pop: its first 25 ms lose little, the hiss after it 5 to 15 dB more.
3. If echo is on, fills the gap: a swell 0.1 to 0.4 s behind the pop, a faint one near 1 s, and a soft roll under the boom.
   It is dense noise in the colour of the pop, never copies of the pop: copies ring and rattle, since each repeats the
   spacing of the hits inside the pop. The boom has no separate echo, so one shot stays one bang.
--echo-from takes the echo from a real recording instead: one shot in open country, cut so that the shot comes first and
nothing but its echo follows, at the near sound's sample rate. What follows its pop is laid behind ours, above 250 Hz only,
each band as far under our pop as it was under its own.
Not for loops: the game picks near or far as a sound starts. Wire the tiers with the nearest DistantSound first.

Reads PCM or float .wav, first channel (decode an .xwm first: xWMAEncode in.xwm out.wav); writes 16-bit mono .wav at the
same sample rate. Never overwrites its input. Needs only Python 3.10 or later; allow some 10 s for each near sound.
"""
import argparse
import math
import random
import sys
import wave
from array import array
from dataclasses import dataclass, fields, replace
from pathlib import Path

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
REAL_ECHO = -9.0  # dB, both defaults once there is a source
CEILING = 0.98
SHORTEST = 0.5  # s


@dataclass(frozen=True)
class Settings:
    """What a user turns."""
    highs: float = 0.0
    pop: float = 0.0
    tail: float = 0.0
    echo: float = 0.0
    length: float = 0.0
    level: float = -6.0
    silence: float = 0.0


@dataclass(frozen=True)
class Shape:
    """What distance does, as measured: dB for each band of the pop, of the noise 0.1 s after it and of that from 0.5 s on."""
    pop: tuple[float, ...]
    after: tuple[float, ...]
    late: tuple[float, ...]
    echo: tuple[tuple[float, float], ...]  # (s after the pop, dB against the pop)
    roll: float  # dB against the boom
    roll_fall: float  # s until the roll is 20 dB down


INTERMEDIATE_DEFAULTS = Settings(pop=6, echo=NO_ECHO, level=-4)
FAR_DEFAULTS = Settings(level=-9)

INTERMEDIATE = Shape(
    pop=(0, -2, -3, -4, -4, -7, -10),
    after=(0, -5, -8, -8, -10, -12, -14),
    late=(0, -10, -16, -18, -20, -22, -24),
    echo=((.03, -40), (.1, -14), (.16, -11), (.26, -13), (.4, -20), (.6, -26), (.95, -33), (1.15, -31), (1.4, -36), (2, -55)),
    roll=-16, roll_fall=1.2)
FAR = Shape(
    pop=(0, -3, -5, -8, -13, -20, -30),
    after=(0, -10, -13, -17, -22, -28, -36),
    late=(0, -12, -16, -20, -26, -32, -40),
    echo=((.04, -40), (.14, -18), (.22, -16), (.38, -19), (.6, -24), (.85, -27), (1.15, -23), (1.4, -27), (2.2, -48)),
    roll=-10, roll_fall=2.0)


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


def split(x: list[float], rate: int) -> list[list[float]]:
    """Seven bands that add up to the sound again. Filtered forwards and backwards, so a pop stays in place."""
    lows = [low_pass(low_pass(x, hz, rate)[::-1], hz, rate)[::-1] for hz in EDGES] + [x]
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


def real_echo(direct: list[list[float]], source: list[float], settings: Settings, pop: int, rate: int) -> list[float]:
    """What follows the pop in a real recording, laid behind ours. Each band sits under our pop as it sat under its own.

    The lowest band is left out: a second boom would be heard as a second shot.
    """
    samples, zone = len(direct[0]), round(ECHO_SOURCE * rate)
    bands = split(source, rate)
    begin = pop_start(added(bands[1:]), rate)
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


def distant(near: list[float], rate: int, shape: Shape, settings: Settings, seed: str,
            source: list[float] | None = None) -> list[float]:
    """One distant version, as loud as asked, without the silence in front. The echo comes from the source, if there is one."""
    echoing = settings.echo > NO_ECHO
    last_echo = len(source) / rate if source else shape.echo[-1][0]
    seconds = settings.length or max(len(near) / rate, last_echo if echoing else SHORTEST)
    samples = round(seconds * rate)
    x = (near + [0.0] * samples)[:samples]
    bands = split(x, rate)
    start = pop_start(added(bands[1:]), rate)
    direct = dulled(bands, shape, settings, start, rate)
    out = added(direct)
    if echoing and source:
        out = added([out, real_echo(direct, source, settings, start, rate)])
    elif echoing:
        out = added([out, echo(direct, shape, settings, start, rate, random.Random(seed))])
    out = faded(out, rate)
    gain = ratio(loudness(near, rate) + settings.level - loudness(out, rate))
    return [v * gain for v in out]


def write_sound(path: Path, x: list[float], rate: int, silence: float) -> None:
    values = array('h', [0] * round(silence * rate) + [round(v * 32767) for v in x])
    if sys.byteorder == 'big':
        values.byteswap()
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(values.tobytes())


def parse_settings(words: list[str], default: Settings) -> Settings:
    known = {f.name for f in fields(Settings)}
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
    return settings


def read_shot(path: Path) -> tuple[list[float], int]:
    """The sound without the silence in front, and its sample rate."""
    sound = read_sound(path)
    x = mono_values(sound)
    if not any(x):
        raise SoundError('is silent')
    return without_lead(x, sound.rate), sound.rate


def read_echo(path: Path) -> tuple[list[float], int]:
    source, rate = read_shot(path)
    if len(source) < SHORTEST * rate:
        raise SoundError(f'is shorter than {SHORTEST:g} s, too short to hold an echo')
    return source, rate


def make(path: Path, out: Path, tier: str, shape: Shape, settings: Settings, source: tuple[list[float], int] | None) -> str:
    """Write one version and say what it is."""
    near, rate = read_shot(path)
    if source and source[1] != rate:
        raise SoundError(f'is at {rate} Hz and the echo recording at {source[1]} Hz: convert one of them')
    x = distant(near, rate, shape, settings, path.stem + tier, source[0] if source else None)
    peak, turned = max(map(abs, x)), ''
    if peak > CEILING:
        x = [v * CEILING / peak for v in x]
        turned = f'; turned down {20 * math.log10(peak / CEILING):.1f} dB to keep its peak whole, so raise its cue\'s Volume'
    target = out / f'{path.stem}_{tier}.wav'
    write_sound(target, x, rate, settings.silence)
    return f'{target}: {len(x) / rate:.2f} s after {settings.silence:g} s of silence, {settings.level:+g} dB{turned}'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('near', nargs='+', type=Path, help='near sounds, .wav')
    parser.add_argument('--out', type=Path, required=True, help='folder for the made sounds')
    parser.add_argument('--intermediate', nargs='*', default=[], metavar='name=number', help='settings of the middle version')
    parser.add_argument('--far', nargs='*', default=[], metavar='name=number', help='settings of the far version')
    parser.add_argument('--echo-from', type=Path, metavar='real.wav', help='real recording of one shot whose echo to use')
    args = parser.parse_args(argv)
    defaults = [INTERMEDIATE_DEFAULTS, FAR_DEFAULTS]
    if args.echo_from:
        defaults = [replace(default, echo=REAL_ECHO) for default in defaults]
    try:
        tiers = [('intermediate', INTERMEDIATE, parse_settings(args.intermediate, defaults[0])),
                 ('far', FAR, parse_settings(args.far, defaults[1]))]
    except ValueError as error:
        parser.error(str(error))
    if len({path.stem for path in args.near}) < len(args.near):
        parser.error('two near sounds have the same name')
    made = {(args.out / f'{path.stem}_{tier}.wav').resolve() for path in args.near for tier, _, _ in tiers}
    if made & {path.resolve() for path in [*args.near, *([args.echo_from] if args.echo_from else [])]}:
        parser.error('a made sound would replace a near one or the echo recording: choose another --out')
    try:
        source = read_echo(args.echo_from) if args.echo_from else None
    except (SoundError, OSError) as error:
        parser.error(f'{args.echo_from}: {error}')
    args.out.mkdir(parents=True, exist_ok=True)
    failed = False
    for path in args.near:
        try:
            for tier, shape, settings in tiers:
                print(make(path, args.out, tier, shape, settings, source))
        except (SoundError, OSError) as error:
            print(f'{path}: {error}', file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
