"""Check a Space Engineers mod's sound files and audio definitions, or compare two sounds. Read-only.

  python <skill>/scripts/check_sounds.py <mod folder or files>     list each file's format and report faults
  python <skill>/scripts/check_sounds.py --levels <folder>         also peak and loudness of PCM .wav files
  python <skill>/scripts/check_sounds.py --compare a.wav b.wav     length, peak and loudness side by side

Reports, for files: Ogg or unknown data behind a .wav or .xwm ending, an ending not in lower case, and .xwm files of
one format at different bitrates. For cues in the folder's .sbc files: a wave file that is not in the mod, more than
one channel in a D3 wave, Start, Loop and End in different encodings, Loopable without a Loop wave (or the reverse),
VolumeVariation with a Volume above 1, a cue name used twice, one file used as a Loop and as a Start or End, a stereo
file in a D2 wave outside music, and a distant sound that is not in the mod. For near, middle and far versions: distant
sounds not listed nearest first, one that can't be heard where it begins or that lies beyond the near sound's own range,
a blend that begins before the version in front of it is reached, a switch without a blend, a misspelled
DistanceCrossfade, a blend on a loop, and a list the game never reads.
"note" lines may be fine: a wave or distant sound can be the game's own. "problem" lines are not; any makes exit code 1.

An .xwm shows the length it decodes to, padding included, so a loop's length can be held against its source.
Peak and loudness need PCM or float .wav: decode an .xwm first (xWMAEncode in.xwm out.wav).
Loudness is K-weighted over the loudest 0.4 s, in dB: compare two values, the absolute number means little.
Needs only Python 3.10 or later.
"""
import argparse
import math
import struct
import sys
import xml.etree.ElementTree as ET
from array import array
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ENCODINGS = {0x1: 'PCM', 0x2: 'ADPCM', 0x3: 'float', 0x161: 'xWMA', 0x162: 'xWMA Pro', 0xFFFE: 'extensible'}
ENDINGS = ('.wav', '.xwm')
PARTS = ('Start', 'Loop', 'End')
WINDOW, STEP = 0.4, 0.1


class SoundError(ValueError):
    """A file that is not a sound the game can read."""


@dataclass
class Sound:
    path: Path
    encoding: str
    channels: int
    rate: int
    bits: int
    bytes_per_second: int
    samples: int
    data: bytes = field(repr=False)

    @property
    def seconds(self) -> float:
        return self.samples / self.rate

    @property
    def pool(self) -> tuple[str, int, int]:
        """What shares one set of 128 voices: the game ignores the rate for ADPCM and the bitrate for all."""
        return self.encoding, self.channels, 0 if self.encoding == 'ADPCM' else self.rate


@dataclass
class Wave:
    in_world: bool
    parts: dict[str, str]


@dataclass
class Tier:
    """One DistantSound entry."""
    sound: str
    distance: float
    blend_from: float  # m; the same as distance: a clean switch
    misspelled: str  # an attribute the game ignores because of its capitals


@dataclass
class Cue:
    name: str
    source: str
    music: bool
    volume: float
    volume_variation: float
    loopable: bool
    waves: list[Wave]
    distant: list[Tier]
    range: float  # m in which it may start; 0 if the cue doesn't say


@dataclass
class Report:
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def chunks(raw: bytes) -> dict[bytes, bytes]:
    out: dict[bytes, bytes] = {}
    pos = 12
    while pos + 8 <= len(raw):
        name, size = raw[pos:pos + 4], struct.unpack_from('<I', raw, pos + 4)[0]
        out.setdefault(name, raw[pos + 8:pos + 8 + size])
        pos += 8 + size + size % 2
    return out


def count_samples(encoding: str, parts: dict[bytes, bytes], channels: int, align: int) -> int:
    """Samples per channel after decoding."""
    fmt, data = parts[b'fmt '], parts[b'data']
    if encoding.startswith('xWMA'):
        table = parts.get(b'dpds', b'')
        decoded = struct.unpack_from('<I', table, len(table) - 4)[0] if len(table) >= 4 else 0
        return decoded // (2 * channels)
    if encoding == 'ADPCM' and len(fmt) >= 20:
        per_block = struct.unpack_from('<H', fmt, 18)[0]
        whole, rest = divmod(len(data), align)
        partial = (rest - 7 * channels) * 2 // channels + 2 if rest > 7 * channels else 0
        return whole * per_block + partial
    return len(data) // align


def read_sound(path: Path) -> Sound:
    raw = path.read_bytes()
    if raw[:4] == b'OggS':
        raise SoundError('is Ogg inside: convert it to PCM .wav first')
    if raw[:4] != b'RIFF' or raw[8:12] not in (b'WAVE', b'XWMA'):
        raise SoundError('is not a RIFF sound file')
    parts = chunks(raw)
    if len(parts.get(b'fmt ', b'')) < 16 or b'data' not in parts:
        raise SoundError('has no format or data part')
    tag, channels, rate, per_second, align, bits = struct.unpack_from('<HHIIHH', parts[b'fmt '])
    if not (channels and rate and align):
        raise SoundError('has a broken format part')
    encoding = ENCODINGS.get(tag, f'format {tag:#x}')
    return Sound(path, encoding, channels, rate, bits, per_second,
                 count_samples(encoding, parts, channels, align), parts[b'data'])


def mono_values(sound: Sound) -> list[float]:
    """The first channel as -1 to 1."""
    kind, data = sound.encoding, sound.data
    if kind == 'extensible':
        kind = 'PCM' if sound.bits < 32 else ''
    if kind == 'PCM' and sound.bits == 24:
        step = 3 * sound.channels
        return [int.from_bytes(data[i:i + 3], 'little', signed=True) / 8388608
                for i in range(0, len(data) - 2, step)]
    codes = {('PCM', 16): ('h', 32768.0), ('PCM', 32): ('i', 2147483648.0), ('float', 32): ('f', 1.0)}
    if (kind, sound.bits) not in codes:
        raise SoundError(f'is {sound.encoding}, decode it to PCM .wav first')
    code, full = codes[kind, sound.bits]
    width = sound.bits // 8
    values = array(code, data[:len(data) - len(data) % width])
    if sys.byteorder == 'big':
        values.byteswap()
    return [v / full for v in values[::sound.channels]]


def biquad(x: list[float], b: tuple[float, float, float], a: tuple[float, float]) -> list[float]:
    out: list[float] = []
    x1 = x2 = y1 = y2 = 0.0
    for v in x:
        y = b[0] * v + b[1] * x1 + b[2] * x2 - a[0] * y1 - a[1] * y2
        x2, x1, y2, y1 = x1, v, y1, y
        out.append(y)
    return out


def k_weighted(x: list[float], rate: int) -> list[float]:
    """The two filters of ITU-R BS.1770, worked out for this sample rate."""
    k = math.tan(math.pi * 1681.974450955533 / rate)
    q, high = 0.7071752369554196, 10 ** (3.999843853973347 / 20)
    mid, norm = high ** 0.4996667741545416, 1 + k / q + k * k
    shelf = biquad(x, ((high + mid * k / q + k * k) / norm, 2 * (k * k - high) / norm,
                       (high - mid * k / q + k * k) / norm),
                   (2 * (k * k - 1) / norm, (1 - k / q + k * k) / norm))
    k = math.tan(math.pi * 38.13547087602444 / rate)
    q = 0.5003270373238773
    norm = 1 + k / q + k * k
    return biquad(shelf, (1.0, -2.0, 1.0), (2 * (k * k - 1) / norm, (1 - k / q + k * k) / norm))


def decibels(power: float) -> float:
    return 10 * math.log10(power) if power > 0 else -math.inf


def loudness(x: list[float], rate: int) -> float:
    """K-weighted loudness of the loudest 0.4 s, dB."""
    total, sums = 0.0, [0.0]
    for v in k_weighted(x, rate):
        total += v * v
        sums.append(total)
    size, step = int(WINDOW * rate), int(STEP * rate)
    starts = range(0, max(1, len(x) - size + 1), step)
    return decibels(max(sums[min(s + size, len(x))] - sums[s] for s in starts) / size)


def levels(sound: Sound) -> tuple[float, float]:
    """Peak and loudness in dB."""
    x = mono_values(sound)
    if not x:
        return -math.inf, -math.inf
    return decibels(max(v * v for v in x)), loudness(x, sound.rate)


def describe(sound: Sound) -> str:
    kbit = sound.bytes_per_second * 8 / 1000
    return (f'{sound.encoding} {sound.bits}-bit, {sound.channels} ch, {sound.rate} Hz, {kbit:.0f} kbit/s, '
            f'{sound.samples} samples, {sound.seconds:.2f} s')


def level_text(sound: Sound) -> str:
    try:
        peak, loud = levels(sound)
    except SoundError as error:
        return f'no levels: it {error}'
    return f'peak {peak:.1f} dB, loudness {loud:.1f} dB'


def find_files(paths: list[Path], endings: tuple[str, ...]) -> list[Path]:
    out: list[Path] = []
    for path in paths:
        inside = sorted(path.rglob('*')) if path.is_dir() else [path]
        out += [p for p in inside if p.is_file() and p.suffix.lower() in endings]
    return out


def check_files(files: list[Path], report: Report) -> dict[Path, Sound]:
    sounds: dict[Path, Sound] = {}
    for path in files:
        if path.suffix not in ENDINGS:
            report.problems.append(f'{path}: the game takes the ending only in lower case')
        try:
            sound = read_sound(path)
        except SoundError as error:
            report.problems.append(f'{path}: {error}')
            continue
        sounds[path.resolve()] = sound
    check_bitrates(list(sounds.values()), report)
    return sounds


def check_bitrates(sounds: list[Sound], report: Report) -> None:
    pools: dict[tuple[str, int, int], Counter[int]] = defaultdict(Counter)
    for sound in sounds:
        if sound.encoding.startswith('xWMA'):
            pools[sound.pool][sound.bytes_per_second] += 1
    for (encoding, channels, rate), counts in pools.items():
        if len(counts) > 1:
            found = ', '.join(f'{n} at {b * 8 / 1000:.0f} kbit/s' for b, n in counts.most_common())
            report.problems.append(f'{encoding} {channels} ch {rate} Hz files differ in bitrate ({found}): '
                                   'one of them can play as silence')


def text_of(node: ET.Element, tag: str) -> str:
    return (node.findtext(tag) or '').strip()


def number_of(node: ET.Element, tag: str, default: float) -> float:
    text = text_of(node, tag)
    try:
        return float(text) if text else default
    except ValueError:
        return default


def attribute(node: ET.Element, name: str, default: float) -> float:
    try:
        return float(node.get(name, default))
    except ValueError:
        return default


def tier_from_xml(node: ET.Element) -> Tier:
    distance = attribute(node, 'Distance', 50.0)
    blend = attribute(node, 'DistanceCrossfade', -1.0)
    misspelled = next((name for name in node.attrib
                       if name.lower() == 'distancecrossfade' and name != 'DistanceCrossfade'), '')
    return Tier(node.get('Sound') or node.get('sound') or '', distance, blend if 0 <= blend < distance else distance,
                misspelled)


def cue_from_xml(node: ET.Element, source: str) -> Cue:
    waves = [Wave(wave.get('Type') == 'D3', {part: text_of(wave, part) for part in PARTS if text_of(wave, part)})
             for wave in node.iterfind('Waves/Wave')]
    distant = [tier_from_xml(d) for d in node.iterfind('DistantSounds/DistantSound')]
    return Cue(text_of(node, 'Id/SubtypeId'), source, text_of(node, 'Category') == 'Music',
               number_of(node, 'Volume', 1.0), number_of(node, 'VolumeVariation', 0.0),
               text_of(node, 'Loopable').lower() == 'true', waves, [d for d in distant if d.sound],
               number_of(node, 'UpdateDistance', 0.0) or number_of(node, 'MaxDistance', 0.0))


def read_cues(files: list[Path], report: Report) -> list[Cue]:
    cues: list[Cue] = []
    for path in files:
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as error:
            report.problems.append(f'{path}: not valid XML ({error})')
            continue
        cues += [cue_from_xml(node, path.name) for node in root.iterfind('Sounds/Sound')]
    return cues


def check_wave(cue: Cue, wave: Wave, mod: Path, sounds: dict[Path, Sound], report: Report) -> None:
    encodings: set[str] = set()
    for name in wave.parts.values():
        path = (mod / name.replace('\\', '/')).resolve()
        if path in sounds:
            encodings.add(sounds[path].encoding)
            if wave.in_world and sounds[path].channels != 1:
                report.problems.append(f'{cue.name}: {name} has {sounds[path].channels} channels; a D3 wave must be mono')
            if not wave.in_world and not cue.music and sounds[path].channels == 2:
                report.notes.append(f'{cue.name}: {name} is stereo, but a D2 wave is heard as mono')
        elif not path.exists():
            report.notes.append(f'{cue.name}: {name} is not in the mod; it must be one of the game\'s files')
    if len(encodings) > 1:
        report.problems.append(f'{cue.name}: Start, Loop and End mix encodings ({", ".join(sorted(encodings))}); '
                               'the game leaves a part out')
    if cue.loopable and 'Loop' not in wave.parts:
        report.notes.append(f'{cue.name}: Loopable is true but a wave has no Loop file, so nothing repeats')
    if not cue.loopable and 'Start' in wave.parts and 'Loop' in wave.parts:
        report.problems.append(f'{cue.name}: Loopable is not true, so only the Start file plays, never the Loop')


def check_roles(cues: list[Cue], report: Report) -> None:
    roles: dict[str, set[bool]] = {}
    for wave in (wave for cue in cues for wave in cue.waves):
        for part, name in wave.parts.items():
            roles.setdefault(name.replace('\\', '/').lower(), set()).add(part == 'Loop')
    report.problems += [f'{name}: used as a Loop and as a Start or End; the game keeps one of the two, so ship a copy'
                        for name, uses in sorted(roles.items()) if len(uses) > 1]


def check_tiers(cue: Cue, by_name: dict[str, Cue], report: Report) -> None:
    """The near, middle and far versions of one cue."""
    for before, tier in zip(cue.distant, cue.distant[1:]):
        if tier.distance < before.distance:
            report.problems.append(f'{cue.name}: lists {tier.sound} ({tier.distance:g} m) after {before.sound} '
                                   f'({before.distance:g} m); the game does not sort them, so write the nearest first')
        elif tier.blend_from < before.distance:
            report.notes.append(f'{cue.name}: the blend into {tier.sound} begins at {tier.blend_from:g} m, before '
                                f'{before.sound} is reached at {before.distance:g} m, so {before.sound} is never heard alone')
    if cue.loopable and any(tier.blend_from < tier.distance for tier in cue.distant):
        report.notes.append(f'{cue.name}: a loop with DistanceCrossfade; its blend stays as it was when it began, '
                            'which suits a WeaponCore gun only')
    switched = [tier.sound for tier in cue.distant if tier.blend_from >= tier.distance]
    if switched and not cue.loopable:
        report.notes.append(f'{cue.name}: switches to {", ".join(switched)} at one distance, which can be heard as a '
                            'hard cut; DistanceCrossfade blends it')
    for tier in cue.distant:
        if tier.misspelled:
            report.problems.append(f'{cue.name}: {tier.misspelled} on {tier.sound} is ignored; write DistanceCrossfade')
        if 0 < cue.range <= tier.distance:
            report.notes.append(f'{cue.name}: is heard to {cue.range:g} m, but {tier.sound} begins at {tier.distance:g} m: '
                                'a loop stops before it can change, and WeaponCore drops most sounds before it')
        version = by_name.get(tier.sound)
        if version is None:
            continue
        if 0 < version.range <= tier.distance:
            report.problems.append(f'{cue.name}: {tier.sound} begins at {tier.distance:g} m but is heard only to '
                                   f'{version.range:g} m')
        if version.distant:
            report.notes.append(f'{version.name}: plays as a distant sound of {cue.name}, where its own list of distant '
                                'sounds is not read')


def check_cues(cues: list[Cue], mod: Path, sounds: dict[Path, Sound], report: Report) -> None:
    names = Counter(cue.name for cue in cues)
    for name, count in names.items():
        if count > 1:
            report.problems.append(f'{name}: defined {count} times; one replaces the others')
    by_name = {cue.name.removeprefix(prefix): cue for prefix in ('Real', 'Arc', '') for cue in cues}
    for cue in cues:
        if cue.volume > 1 and cue.volume_variation:
            report.problems.append(f'{cue.name}: VolumeVariation cuts its Volume of {cue.volume:g} down to 1')
        for wave in cue.waves:
            check_wave(cue, wave, mod, sounds, report)
        report.notes += [f'{cue.name}: distant sound {tier.sound} is not in the mod; it must be one of the game\'s cues'
                         for tier in cue.distant if tier.sound not in by_name]
        check_tiers(cue, by_name, report)
    check_roles(cues, report)


def print_compare(first: Sound, second: Sound) -> None:
    for sound in (first, second):
        print(f'{sound.path}: {describe(sound)}, {level_text(sound)}')
    if first.rate != second.rate:
        print(f'sample rates differ; lengths: {second.seconds - first.seconds:+.4f} s')
        return
    extra = second.samples - first.samples
    print(f'the second is {extra:+d} samples ({extra * 1000 / first.rate:+.1f} ms) against the first'
          + (': same length' if extra == 0 else '; a loop with extra samples has a gap on every pass'))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('paths', nargs='*', type=Path, help='a mod folder, or sound files')
    parser.add_argument('--levels', action='store_true', help='also print peak and loudness')
    parser.add_argument('--compare', nargs=2, type=Path, metavar=('A', 'B'), help='compare two sound files')
    args = parser.parse_args(argv)
    if args.compare:
        try:
            print_compare(read_sound(args.compare[0]), read_sound(args.compare[1]))
        except (SoundError, OSError) as error:
            print(f'cannot compare: {error}', file=sys.stderr)
            return 2
        return 0
    missing = [str(p) for p in args.paths if not p.exists()]
    if missing or not args.paths:
        parser.error('no such path: ' + ', '.join(missing) if missing else 'give a mod folder or sound files')

    report = Report()
    sounds = check_files(find_files(args.paths, ENDINGS), report)
    for sound in sounds.values():
        print(f'{sound.path}: {describe(sound)}' + (f', {level_text(sound)}' if args.levels else ''))
    cue_count = 0
    for mod in (p for p in args.paths if p.is_dir()):
        cues = read_cues(find_files([mod], ('.sbc',)), report)
        cue_count += len(cues)
        check_cues(cues, mod, sounds, report)
    for note in dict.fromkeys(report.notes):
        print(f'note: {note}')
    for problem in dict.fromkeys(report.problems):
        print(f'problem: {problem}')
    print(f'{len(sounds)} sound file(s), {cue_count} cue(s), {len(set(report.problems))} problem(s), '
          f'{len(set(report.notes))} note(s)')
    return 1 if report.problems else 0


if __name__ == '__main__':
    sys.exit(main())
