"""Tests for the skill's plain-Python tools. Run from the repo root: python -m unittest discover tests"""
import contextlib
import io
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'scripts'), os.path.join(ROOT, 'tools')]
import check_skill  # noqa: E402
import check_sounds  # noqa: E402
import distant_sounds  # noqa: E402
import how  # noqa: E402

RATE = 44100


def write(root: str, rel: str, text: str) -> str:
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(textwrap.dedent(text))
    return p


SKILL = """\
---
name: test-skill
description: >-
  {desc}
---

# Test

See `references/a.md`, "Alpha".
"""


class CheckSkill(unittest.TestCase):
    def run_check(self, desc='Short description.', ref='## Alpha\n\nText.\n', extra=None, folder='test-skill'):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, folder)  # the skill's name must match its folder
            write(d, 'SKILL.md', SKILL.format(desc=desc))
            write(d, 'references/a.md', '# A\n\n' + ref)
            for rel, text in (extra or {}).items():
                write(d, rel, text)
            return self.check(d)

    def check(self, folder):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_skill.main(['--root', folder])
        check_skill.sections.__defaults__[0].clear()
        return code, out.getvalue()

    def test_clean_skill_passes(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_long_description(self):
        code, out = self.run_check(desc='word ' * 300)
        self.assertEqual(code, 1)
        self.assertIn('description is', out)

    def test_missing_section(self):
        _, out = self.run_check(ref='## Beta\n\nText.\n')
        self.assertIn('section "Alpha" is not in references/a.md', out)

    def test_name_differs_from_folder(self):
        _, out = self.run_check(folder='test-skill-main')
        self.assertIn('differs from the folder', out)

    def test_missing_path(self):
        _, out = self.run_check(extra={'references/b.md': '# B\n\nUse `scripts/nothing.py`.\n'})
        self.assertIn('path scripts/nothing.py does not exist', out)

    def test_oversize_reference(self):
        _, out = self.run_check(extra={'references/big.md': '# Big\n\n' + 'x' * 21000 + '\n'})
        self.assertIn('references/big.md: about', out)

    def test_this_repo_passes(self):
        code, out = self.check(ROOT)
        self.assertEqual(code, 0, out)


class How(unittest.TestCase):
    def how(self, *words):
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'how.py'), *words],
                           capture_output=True, text=True, encoding='utf-8', cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_section_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            p = write(d, 'x.md', """\
                # Top

                ## Alpha
                a text
                ### Alpha one
                sub text
                ## Beta
                - **Bold rule** [HARD]: first line
                  continued line
                - next bullet
                """)
            secs = {title: body for _, title, body in how.sections(p)}
            self.assertIn('sub text', secs['Alpha'])
            self.assertNotIn('## Beta', secs['Alpha'])
            self.assertEqual(secs['Bold rule'], ['- **Bold rule** [HARD]: first line', '  continued line'])

    def test_finds_a_rule(self):
        self.assertIn('references/game-sound.md', self.how('distant', 'versions'))

    def test_output_fits_clines_cut(self):
        for word in ('loop', 'distance', 'pitch'):
            self.assertLess(len(self.how(word)), 8000, word)


def riff(kind: bytes, fmt: bytes, data: bytes, extra: bytes = b'') -> bytes:
    body = kind + b'fmt ' + struct.pack('<I', len(fmt)) + fmt + extra + b'data' + struct.pack('<I', len(data)) + data
    return b'RIFF' + struct.pack('<I', len(body)) + body


def pcm(samples: int = 1000, channels: int = 1, tag: int = 1, volume: float = 1.0) -> bytes:
    """A 997 Hz tone."""
    values = [volume * math.sin(2 * math.pi * 997 * i / RATE) for i in range(samples) for _ in range(channels)]
    if tag == 3:
        bits, data = 32, struct.pack(f'<{len(values)}f', *values)
    else:
        bits, data = 16, struct.pack(f'<{len(values)}h', *(round(v * 32767) for v in values))
    align = channels * bits // 8
    return riff(b'WAVE', struct.pack('<HHIIHH', tag, channels, RATE, RATE * align, align, bits), data)


def xwma(kbit: int, samples: int = 2048) -> bytes:
    table = struct.pack('<4sII', b'dpds', 4, samples * 2)
    return riff(b'XWMA', struct.pack('<HHIIHH', 0x161, 1, RATE, kbit * 125, 1115, 16), b'\0' * 1115, table)


CUE = """<Sound><Id><SubtypeId>{name}</SubtypeId></Id>{fields}<Waves><Wave Type="D3">{waves}</Wave></Waves></Sound>"""


class CheckSounds(unittest.TestCase):
    def run_mod(self, files: dict[str, bytes], cues: str = '') -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            for rel, data in files.items():
                path = Path(tmp, rel)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            write(tmp, 'Data/Audio.sbc', f'<Definitions><Sounds>{cues}</Sounds></Definitions>')
            return self.run_tool(tmp)

    def run_tool(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_sounds.main(list(args))
        return code, out.getvalue()

    def cue(self, waves: str, fields: str = '', name: str = 'MyShot') -> str:
        return CUE.format(name=name, fields=fields, waves=waves)

    def test_clean_mod_passes(self):
        cue = self.cue(r'<Start>Audio\a.wav</Start>', '<Volume>2</Volume>')
        code, out = self.run_mod({'Audio/a.wav': pcm()}, cue)
        self.assertEqual(code, 0, out)
        self.assertIn('1 sound file(s), 1 cue(s), 0 problem(s), 0 note(s)', out)

    def test_file_faults(self):
        files = {'Audio/ogg.wav': b'OggS' + b'\0' * 40, 'Audio/BIG.WAV': pcm(), 'Audio/cut.wav': b'RIFF'}
        code, out = self.run_mod(files)
        self.assertEqual(code, 1)
        for text in ('is Ogg inside', 'only in lower case', 'is not a RIFF sound file'):
            self.assertIn(text, out)

    def test_stereo_is_a_fault_only_in_the_world(self):
        cue = self.cue(r'<Start>Audio\s.wav</Start>')
        _, out = self.run_mod({'Audio/s.wav': pcm(channels=2)}, cue)
        self.assertIn('has 2 channels; a D3 wave must be mono', out)
        code, out = self.run_mod({'Audio/s.wav': pcm(channels=2)}, cue.replace('D3', 'D2'))
        self.assertEqual(code, 0, out)
        self.assertIn('is stereo, but a D2 wave is heard as mono', out)

    def test_stereo_music_is_fine(self):
        cue = self.cue(r'<Start>Audio\s.wav</Start>', '<Category>Music</Category>').replace('D3', 'D2')
        code, out = self.run_mod({'Audio/s.wav': pcm(channels=2)}, cue)
        self.assertEqual(code, 0, out)
        self.assertIn('0 note(s)', out)

    def test_one_file_in_two_roles(self):
        loop = self.cue(r'<Loop>Audio\a.wav</Loop>', '<Loopable>true</Loopable>', 'Hum')
        code, out = self.run_mod({'Audio/a.wav': pcm()}, loop + self.cue(r'<Start>audio/A.wav</Start>'))
        self.assertEqual(code, 1)
        self.assertIn('used as a Loop and as a Start or End', out)
        code, out = self.run_mod({'Audio/a.wav': pcm()}, loop + loop.replace('Hum', 'Buzz'))
        self.assertEqual(code, 0, out)

    def test_mixed_bitrates(self):
        _, out = self.run_mod({'Audio/a.xwm': xwma(48), 'Audio/b.xwm': xwma(32)})
        self.assertIn('differ in bitrate', out)
        code, out = self.run_mod({'Audio/a.xwm': xwma(48), 'Audio/b.xwm': xwma(48)})
        self.assertEqual(code, 0, out)

    def test_cue_faults(self):
        files = {'Audio/a.wav': pcm(), 'Audio/f.wav': pcm(tag=3)}
        both = r'<Start>Audio\a.wav</Start><Loop>Audio\f.wav</Loop>'
        cues = (self.cue(both, '<Loopable>true</Loopable>', 'Mixed') + self.cue(both, name='NotLoopable')
                + self.cue(r'<Start>Audio\a.wav</Start>', '<Loopable>true</Loopable>', 'NoLoop')
                + self.cue(r'<Start>Audio\a.wav</Start>', '<Volume>2</Volume><VolumeVariation>1</VolumeVariation>', 'Loud')
                + self.cue(r'<Start>Audio\a.wav</Start>', name='Twice') * 2)
        code, out = self.run_mod(files, cues)
        self.assertEqual(code, 1)
        for text in ('Mixed: Start, Loop and End mix', 'NotLoopable: Loopable is not true',
                     'NoLoop: Loopable is true but', 'Loud: VolumeVariation cuts', 'Twice: defined 2 times'):
            self.assertIn(text, out)

    def test_missing_wave_and_distant_cue_are_notes(self):
        distant = '<DistantSounds><DistantSound Distance="50" Sound="{}" /></DistantSounds>'
        cues = (self.cue(r'<Start>ARC\gone.wav</Start>', distant.format('Elsewhere'))
                + self.cue(r'<Start>Audio\a.wav</Start>', distant.format('MyShot'), 'ArcOther'))
        code, out = self.run_mod({'Audio/a.wav': pcm()}, cues)
        self.assertEqual(code, 0, out)
        self.assertIn('gone.wav is not in the mod', out)
        self.assertIn('Elsewhere is not in the mod', out)
        self.assertIn('2 note(s)', out)

    def test_loudness_of_a_known_tone(self):
        """A full-scale 997 Hz sine reads -3.01 LUFS, which leaves out the standard's -0.691 dB: -2.32 here."""
        for tag in (1, 3):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp, 'tone.wav')
                path.write_bytes(pcm(RATE, tag=tag))
                peak, loud = check_sounds.levels(check_sounds.read_sound(path))
            self.assertAlmostEqual(peak, 0.0, delta=0.05)
            self.assertAlmostEqual(loud, -2.32, delta=0.05)

    def test_compare_shows_a_padded_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, loop = Path(tmp, 'a.wav'), Path(tmp, 'a.xwm')
            source.write_bytes(pcm(2048))
            loop.write_bytes(xwma(48, 2560))
            _, out = self.run_tool('--compare', str(source), str(loop))
            self.assertIn('+512 samples (+11.6 ms)', out)
            _, out = self.run_tool('--compare', str(source), str(source))
            self.assertIn('same length', out)


def shot(seconds: float = 0.8, rate: int = 22050) -> bytes:
    """A burst of noise over a low boom, both dying away."""
    noise = random.Random(1)
    values = [0.4 * math.exp(-i / rate * 6) * (math.sin(2 * math.pi * 70 * i / rate) + noise.uniform(-1, 1))
              for i in range(round(seconds * rate))]
    data = struct.pack(f'<{len(values)}h', *(round(v * 32767) for v in values))
    return riff(b'WAVE', struct.pack('<HHIIHH', 1, 1, rate, rate * 2, 2, 16), data)


class DistantSounds(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.near = self.folder / 'shot.wav'
        self.near.write_bytes(shot())

    def run_tool(self, *args: str, near: tuple[str, ...] = ()) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = distant_sounds.main([str(self.near), *near, '--out', str(self.folder / 'made'), *args])
            except SystemExit as stop:
                code = int(stop.code or 0)
        return code, out.getvalue()

    def made(self, tier: str) -> check_sounds.Sound:
        return check_sounds.read_sound(self.folder / 'made' / f'shot_{tier}.wav')

    def test_bands_add_up_to_the_sound(self):
        x = check_sounds.mono_values(check_sounds.read_sound(self.near))
        again = distant_sounds.added(distant_sounds.split(x, 22050))
        self.assertLess(max(abs(a - b) for a, b in zip(x, again)), 1e-9)

    def test_length_level_and_silence(self):
        code, out = self.run_tool('--intermediate', 'length=1.5', 'level=-7', '--far', 'length=1', 'silence=0.5', 'level=-12')
        self.assertEqual(code, 0, out)
        middle, far = self.made('intermediate'), self.made('far')
        self.assertEqual((middle.channels, middle.rate, middle.bits), (1, 22050, 16))
        self.assertAlmostEqual(middle.seconds, 1.5, places=2)
        self.assertAlmostEqual(far.seconds, 1.5, places=2)
        self.assertFalse(any(check_sounds.mono_values(far)[:11000]))
        near = check_sounds.levels(check_sounds.read_sound(self.near))[1]
        self.assertAlmostEqual(check_sounds.levels(middle)[1], near - 7, delta=0.2)
        self.assertAlmostEqual(check_sounds.levels(far)[1], near - 12, delta=0.2)

    def highs(self, tier: str, start: float, end: float) -> float:
        """Level above 1 kHz between two times, against the whole sound."""
        sound = self.made(tier)
        x = check_sounds.mono_values(sound)
        high = distant_sounds.added(distant_sounds.split(x, sound.rate)[3:])[int(start * sound.rate):int(end * sound.rate)]
        return check_sounds.decibels(sum(v * v for v in high) / sum(v * v for v in x))

    def test_settings_do_what_they_say(self):
        self.run_tool('--intermediate', 'pop=0', 'length=0.6', '--far', 'echo=-60', 'length=0.6')
        plain_pop, plain_gap = self.highs('intermediate', 0, .03), self.highs('intermediate', .15, .5)
        self.assertLess(self.highs('far', 0, .03), plain_pop - 3)
        self.run_tool('--intermediate', 'pop=6', 'length=0.6', '--far', 'length=0.5')
        self.assertGreater(self.highs('intermediate', 0, .03), plain_pop + 4)
        self.run_tool('--intermediate', 'pop=0', 'echo=0', 'length=0.6', '--far', 'length=0.5')
        self.assertGreater(self.highs('intermediate', .15, .5), plain_gap + 4)
        self.run_tool('--intermediate', 'pop=0', 'tail=8', 'length=0.6', '--far', 'length=0.5')
        self.assertGreater(self.highs('intermediate', .15, .5), plain_gap + 5)

    def test_intermediate_default_is_a_raised_pop_without_echo(self):
        self.run_tool('--far', 'length=0.5')
        default = self.made('intermediate')
        self.assertAlmostEqual(default.seconds, 0.8, places=2)
        self.run_tool('--intermediate', 'pop=6', 'echo=-60', '--far', 'length=0.5')
        self.assertEqual(default.data, self.made('intermediate').data)
        self.run_tool('--intermediate', 'echo=0', '--far', 'length=0.5')
        self.assertGreater(self.made('intermediate').seconds, 1.5)

    def test_echo_does_not_repeat_the_spacing_inside_the_pop(self):
        """A pop of two equal hits 10 ms apart: copies of it would all ring at 10 ms."""
        rate, gap, noise = 22050, 220, random.Random(3)
        hit = [noise.uniform(-1, 1) * math.exp(-i / 60) for i in range(400)]
        near = [a + b for a, b in zip(hit + [0.0] * 21650, [0.0] * gap + hit + [0.0] * 21430)]
        echo = distant_sounds.echo(distant_sounds.split(near, rate), distant_sounds.INTERMEDIATE, distant_sounds.Settings(), 0,
                                   rate, random.Random(1))[rate // 10:]

        def repeat(delay: int) -> float:
            return abs(sum(a * b for a, b in zip(echo, echo[delay:]))) / sum(v * v for v in echo)
        self.assertLess(max(repeat(delay) for delay in range(gap - 2, gap + 3)), 0.1)

    def real_shot(self, rate: int = 22050) -> Path:
        """A pop, a gap, and noise that comes back at 0.6 s for 0.2 s, with a second boom under it."""
        noise = random.Random(5)
        x = [0.0] * round(1.2 * rate)
        for i in range(rate // 50):
            x[i] = noise.uniform(-.8, .8)
        for i in range(round(.6 * rate), round(.8 * rate)):
            x[i] = noise.uniform(-.2, .2) + .5 * math.sin(2 * math.pi * 40 * i / rate)
        path = self.folder / f'real_{rate}.wav'
        distant_sounds.write_sound(path, x, rate, 0)
        return path

    def test_echo_comes_from_a_real_recording(self):
        rate, near = 22050, check_sounds.mono_values(check_sounds.read_sound(self.near))
        source = check_sounds.mono_values(check_sounds.read_sound(self.real_shot()))
        settings = distant_sounds.Settings(length=1.2)
        direct = distant_sounds.split((near + [0.0] * rate)[:round(1.2 * rate)], rate)
        added = {db: distant_sounds.real_echo(direct, source, distant_sounds.replace(settings, echo=db), 0, rate) for db in (0, -9)}

        def level(x: list[float], start: float, end: float) -> float:
            return check_sounds.decibels(sum(v * v for v in x[round(start * rate):round(end * rate)]) + 1e-12)
        self.assertFalse(any(added[0][:round(.08 * rate)]), 'the pop of the recording must stay out')
        self.assertGreater(level(added[0], .6, .8), level(added[0], .25, .55) + 30)
        self.assertAlmostEqual(level(added[0], .6, .8) - level(added[-9], .6, .8), 9, places=3)
        boom = distant_sounds.split(added[0], rate)[0]
        self.assertLess(level(boom, .62, .78), level(added[0], .62, .78) - 10, 'the boom of the recording must stay out')

    def test_echo_recording_turns_echo_on_for_both(self):
        self.run_tool('--intermediate', 'length=1.2', '--far', 'length=1.2', 'echo=-60')
        plain = self.highs('intermediate', .6, .8), self.highs('far', .6, .8)
        code, out = self.run_tool('--echo-from', str(self.real_shot()), '--intermediate', 'length=1.2', '--far', 'length=1.2')
        self.assertEqual(code, 0, out)
        self.assertGreater(self.highs('intermediate', .6, .8), plain[0] + 10)
        self.assertGreater(self.highs('far', .6, .8), plain[1] + 10)

    def test_bad_echo_recording_is_refused(self):
        code, out = self.run_tool('--echo-from', str(self.real_shot(44100)))
        self.assertEqual(code, 1)
        self.assertIn('convert one of them', out)
        short, silent = self.folder / 'short.wav', self.folder / 'silent.wav'
        distant_sounds.write_sound(short, [.5] * 5000, 22050, 0)
        distant_sounds.write_sound(silent, [0.0] * 22050, 22050, 0)
        for path, message in ((short, 'too short'), (silent, 'is silent'), (self.folder / 'none.wav', 'none.wav')):
            code, out = self.run_tool('--echo-from', str(path))
            self.assertEqual(code, 2)
            self.assertIn(message, out)

    def test_same_input_gives_the_same_file(self):
        self.run_tool('--intermediate', 'length=0.5', '--far', 'length=0.6')
        first = self.made('far').data
        self.run_tool('--intermediate', 'length=0.5', '--far', 'length=0.6')
        self.assertEqual(first, self.made('far').data)

    def test_silence_in_front_of_the_near_sound_is_dropped(self):
        x = check_sounds.mono_values(check_sounds.read_sound(self.near))
        self.assertLessEqual(abs(len(distant_sounds.without_lead([0.0] * 9000 + x, 22050)) - len(x)), 50)

    def test_bad_input_is_refused(self):
        for words, message in ((['treble=3'], 'unknown setting'), (['pop=loud'], 'needs a number'), (['pop=nan'], 'finite'),
                               (['length=0.1'], 'at least 0.5'), (['silence=-1'], 'below 0')):
            code, out = self.run_tool('--far', *words)
            self.assertEqual(code, 2)
            self.assertIn(message, out)
        code, out = self.run_tool('--out', str(self.folder), near=(str(self.folder / 'shot_far.wav'),))
        self.assertEqual(code, 2)
        self.assertIn('would replace a near one', out)
        self.near.write_bytes(pcm(volume=0))
        code, out = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn('is silent', out)


if __name__ == '__main__':
    unittest.main()
