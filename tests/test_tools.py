"""Tests for the skill's plain-Python tools. Run from the repo root: python -m unittest discover tests"""
import contextlib
import io
import math
import os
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


if __name__ == '__main__':
    unittest.main()
