"""Make an intermediate and a far version of a near one-shot sound: a gunshot, hit or blast. Prototype.

  python <skill>/scripts/distant_sounds.py shot.wav --out made            made/shot_intermediate.wav, made/shot_far.wav
  python <skill>/scripts/distant_sounds.py shot_a.wav shot_b.wav --out made        a set of variants, each with its own echo
  python <skill>/scripts/distant_sounds.py shot.wav --out made --intermediate pop=4 echo=3 --far highs=-4 silence=1

Settings, after --intermediate or --far as name=number; 0 dB is the measured default:
  highs    dB, everything above 250 Hz, pop and echo included: down is duller, up is clearer
  pop      dB, the crack at the start alone, taken from the near sound itself
  echo     dB, the open-air echoes and the roll behind the boom; -60 is none
  length   s without the silence; 0 is as long as the near sound, at least until the last echo
  level    dB of loudness against the near sound (K-weighted, loudest 0.4 s); -4 and -9 if left out
  silence  s in front, so that the shot comes after the flash

What it does, from close, middle and far recordings of the same guns. A filter alone gives only the first:
1. Takes highs off: at middle range 2 to 4 dB up to 4 kHz and 7 to 10 above, from afar a steeper slope.
2. Keeps the pop: its first 25 ms lose little, the hiss after it 5 to 15 dB more.
3. Puts echoes of that pop in the gap, in smeared groups between 0.1 and 0.4 s and again near 1 s, and a soft roll
   under the boom. The boom has no separate echo, so one shot stays one bang.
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
ROLL_TOP = 900  # Hz
ECHO_CAP = -6  # dB against the pop: nearer than that an echo is heard as a second shot
BED = -9  # dB of the noise between the echoes, against the echoes
CEILING = 0.98
SHORTEST = 0.5  # s

Taps = list[tuple[int, float]]


@dataclass(frozen=True)
class Settings:
    """What a user turns."""
    highs: float = 0.0
    pop: float = 0.0
    echo: float = 0.0
    length: float = 0.0
    level: float = -6.0
    silence: float = 0.0


@dataclass(frozen=True)
class Echo:
    at: float  # s after the pop
    level: float  # dB against the pop


@dataclass(frozen=True)
class Shape:
    """What distance does, as measured: dB for each band of the pop, of the noise 0.1 s after it and of that from 0.5 s on."""
    pop: tuple[float, ...]
    after: tuple[float, ...]
    late: tuple[float, ...]
    echoes: tuple[Echo, ...]
    roll: float  # dB against the boom
    roll_fall: float  # s until the roll is 20 dB down


INTERMEDIATE = Shape(
    pop=(0, -2, -3, -4, -4, -7, -10),
    after=(0, -5, -8, -8, -10, -12, -14),
    late=(0, -10, -16, -18, -20, -22, -24),
    echoes=(Echo(.11, -9), Echo(.18, -9), Echo(.26, -10), Echo(.34, -13), Echo(.42, -15), Echo(.56, -20), Echo(.75, -25),
            Echo(1.03, -27), Echo(1.16, -28), Echo(1.32, -31)),
    roll=-16, roll_fall=1.2)
FAR = Shape(
    pop=(0, -3, -5, -8, -13, -20, -30),
    after=(0, -10, -13, -17, -22, -28, -36),
    late=(0, -12, -16, -20, -26, -32, -40),
    echoes=(Echo(.16, -14), Echo(.29, -16), Echo(.41, -18), Echo(.55, -21), Echo(.8, -24), Echo(1.05, -22), Echo(1.2, -20),
            Echo(1.33, -22), Echo(1.6, -28)),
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


def dulled(bands: list[list[float]], shape: Shape, settings: Settings, pop: int, rate: int) -> list[float]:
    """The near sound with highs taken off: little from the pop, more from the noise behind it."""
    marks = [round(s * rate) + pop for s in (POP_HOLD, POP_GONE, LATE)]
    out = []
    for i, band in enumerate(bands):
        highs = settings.highs if i else 0.0
        crack = shape.pop[i] + highs + (settings.pop if i else 0.0)
        gains = curve([(0, crack), (marks[0], crack), (marks[1], shape.after[i] + highs), (marks[2], shape.late[i] + highs)],
                      len(band))
        out.append([v * g for v, g in zip(band, gains)])
    return added(out)


def scatter(x: list[float], taps: Taps, samples: int) -> list[float]:
    """The sum of delayed copies."""
    out = [0.0] * samples
    for delay, gain in taps:
        part = x[:max(0, samples - delay)]
        out[delay:delay + len(part)] = [a + gain * v for a, v in zip(out[delay:delay + len(part)], part)]
    return out


def smear(rng: random.Random, seconds: float, rate: int) -> Taps:
    """An echo from many surfaces: a quick rise, a slower fall, too dense to hear a second bang in it."""
    count = 60 + round(1500 * seconds)
    return [(round(seconds * rate * (at := rng.random() ** 1.5)), rng.choice((-1, 1)) * min(1.0, at * 8 + .3) * math.exp(-3 * at))
            for _ in range(count)]


def bed(pop: list[float], shape: Shape, rate: int, samples: int, rng: random.Random) -> list[float]:
    """Noise that follows the level of the echoes and fills the gaps between them."""
    points = [(0, shape.echoes[0].level)] + [(round(e.at * rate), e.level) for e in shape.echoes]
    end = min(samples, points[-1][0] + rate // 4)
    gains = curve(points + [(end, points[-1][1] - 15)], end)
    taps = [(at := rng.randrange(rate // 25, max(rate // 25 + 1, end)), rng.choice((-1, 1)) * gains[min(at, end - 1)])
            for _ in range(900 * end // rate)]
    return low_pass(scatter(pop, taps, samples), 5000, rate)


def echoes(pop: list[float], shape: Shape, settings: Settings, rate: int, samples: int, rng: random.Random) -> list[float]:
    """Groups of echoes of the pop, later ones wider and duller, with noise between them."""
    top = loudest(pop, rate)
    out = bed(pop, shape, rate, samples, rng)
    strongest = min(ECHO_CAP, max(echo.level for echo in shape.echoes) + settings.echo)
    gain = ratio(strongest + BED) * top / max(loudest(out, rate), 1e-12)
    out = [v * gain for v in out]
    for echo in shape.echoes:
        at = echo.at * rng.uniform(.88, 1.12)
        group = scatter(pop, smear(rng, .04 + .22 * at, rate), len(pop) + round((.05 + .22 * at) * rate))
        group = low_pass(group, 8000 / (1 + 1.5 * at), rate)
        level = min(ECHO_CAP, echo.level + settings.echo + rng.uniform(-1.5, 1.5))
        gain = ratio(level) * top / max(loudest(group, rate), 1e-12)
        out = [a + b for a, b in zip(out, scatter(group, [(round(at * rate), gain)], samples))]
    return out


def roll(boom: list[float], shape: Shape, settings: Settings, rate: int, samples: int, rng: random.Random) -> list[float]:
    """Dense open-air echo under the boom, from two rounds of scattering."""
    near = [(round(rng.uniform(0, .09) * rate), rng.choice((-1, 1))) for _ in range(28)]
    wide = []
    for _ in range(45):
        at = rng.uniform(.05, 1.3 * shape.roll_fall)
        wide.append((round(at * rate), rng.choice((-1, 1)) * ratio(-20 * at / shape.roll_fall)))
    out = scatter(scatter(boom, near, samples), wide, samples)
    gain = ratio(shape.roll + settings.echo) * loudest(boom, rate, .1) / max(loudest(out, rate, .1), 1e-12)
    return [v * gain for v in out]


def faded(x: list[float], rate: int) -> list[float]:
    """Half a millisecond in, the last third out."""
    out, start, end = list(x), rate // 2000, len(x) // 3
    for i in range(start):
        out[i] *= i / start
    for i in range(end):
        out[-1 - i] *= math.sin(math.pi / 2 * i / end) ** 2
    return out


def distant(near: list[float], rate: int, shape: Shape, settings: Settings, seed: str) -> list[float]:
    """One distant version, as loud as asked, without the silence in front."""
    seconds = settings.length or max(len(near) / rate, shape.echoes[-1].at + .5)
    samples = round(seconds * rate)
    x = (near + [0.0] * samples)[:samples]
    bands = split(x, rate)
    start = pop_start(added(bands[1:]), rate)
    rng = random.Random(seed)

    direct = dulled(bands, shape, settings, start, rate)
    crack = [v - b for v, b in zip(direct, bands[0])][:start + round(ECHO_SOURCE * rate)]
    out = added([direct, echoes(faded(crack, rate), shape, settings, rate, samples, rng),
                 roll(low_pass(direct, ROLL_TOP, rate), shape, settings, rate, samples, rng)])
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


def make(path: Path, out: Path, tier: str, shape: Shape, settings: Settings) -> str:
    """Write one version and say what it is."""
    sound = read_sound(path)
    near = mono_values(sound)
    if not any(near):
        raise SoundError('is silent')
    x = distant(without_lead(near, sound.rate), sound.rate, shape, settings, path.stem + tier)
    peak, turned = max(map(abs, x)), ''
    if peak > CEILING:
        x = [v * CEILING / peak for v in x]
        turned = f'; turned down {20 * math.log10(peak / CEILING):.1f} dB to keep its peak whole, so raise its cue\'s Volume'
    target = out / f'{path.stem}_{tier}.wav'
    write_sound(target, x, sound.rate, settings.silence)
    return f'{target}: {len(x) / sound.rate:.2f} s after {settings.silence:g} s of silence, {settings.level:+g} dB{turned}'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('near', nargs='+', type=Path, help='near sounds, .wav')
    parser.add_argument('--out', type=Path, required=True, help='folder for the made sounds')
    parser.add_argument('--intermediate', nargs='*', default=[], metavar='name=number', help='settings of the middle version')
    parser.add_argument('--far', nargs='*', default=[], metavar='name=number', help='settings of the far version')
    args = parser.parse_args(argv)
    try:
        tiers = [('intermediate', INTERMEDIATE, parse_settings(args.intermediate, Settings(level=-4))),
                 ('far', FAR, parse_settings(args.far, Settings(level=-9)))]
    except ValueError as error:
        parser.error(str(error))
    if len({path.stem for path in args.near}) < len(args.near):
        parser.error('two near sounds have the same name')
    made = {(args.out / f'{path.stem}_{tier}.wav').resolve() for path in args.near for tier, _, _ in tiers}
    if made & {path.resolve() for path in args.near}:
        parser.error('a made sound would replace a near one: choose another --out')
    args.out.mkdir(parents=True, exist_ok=True)
    failed = False
    for path in args.near:
        try:
            for tier, shape, settings in tiers:
                print(make(path, args.out, tier, shape, settings))
        except (SoundError, OSError) as error:
            print(f'{path}: {error}', file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
