"""Offline integration tests. Run python -m unittest discover -s tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'game-sfx'
SCRIPTS = SKILL / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from scene import compose, generate, TYPES
from sfxlib import wav


class Integration(unittest.TestCase):
    def test_generators(self):
        options = {
            'blip': {'freq': 800}, 'pop': {'f0': 200, 'f1': 640},
            'chime': {'freqs': [440, 660]}, 'whoosh': {'dur': .2, 'f0': 150, 'f1': 1200},
            'riser': {'dur': .25}, 'scratch': {'dur': .2}, 'typing': {'chars': 4, 'dur': .4},
            'pad': {'freqs': [220, 330], 'dur': .5},
        }
        for kind in TYPES:
            with self.subTest(kind=kind):
                buf = generate(kind, options.get(kind, {}))
                self.assertTrue(np.isfinite(buf).all())
                self.assertGreater(np.max(np.abs(buf)), 0)

    def test_position_and_pan(self):
        params = dict(duration=.6, fps=30, events=[dict(frame=3, synth='click', pan=-1)])
        audio, log = compose(params)
        self.assertEqual(audio, compose(params)[0])
        x, info = wav.decode(audio)
        self.assertEqual(x.shape, (28800, 2))
        self.assertEqual(info['bits'], 24)
        self.assertEqual(log['events'][0]['sample'], 4800)
        self.assertLess(abs(x[:4800]).max(), 1e-6)
        self.assertLess(abs(x[:, 1]).max(), 1e-6)
        self.assertGreater(abs(x[4800:, 0]).max(), .05)
        self.assertLessEqual(log['true_peak_db'], -2)

    def test_cut(self):
        _, stats = compose(dict(duration=.3, events=[dict(at=.1, synth='impact')]))
        self.assertTrue(stats['events'][0]['truncated'])

    def test_rejects_malformed_events(self):
        for item in [dict(at=0, synth='__import__'), dict(at=0, synth='click', frame=4),
                     dict(at=3, synth='pop'), dict(at=0, sound='../private'),
                     dict(at=0, synth='impact', params={'dur': float('nan')})]:
            with self.assertRaises(ValueError):
                compose(dict(duration=1, events=[item]))

    def test_retry_after_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene = Path(tmp) / 'shot.json'
            target = Path(tmp) / 'shot'
            cmd = [sys.executable, SCRIPTS / 'scene.py', scene, '--output', target]
            data = dict(duration=.5, events=[dict(at=0, synth='unknown')])
            scene.write_text(json.dumps(data))
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertFalse(target.exists())
            data['events'][0]['synth'] = 'key'
            scene.write_text(json.dumps(data))
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertTrue((target / 'mix.wav').is_file())

    def test_full_render(self):
        def run(*args):
            return subprocess.run([sys.executable, '-W', 'error::RuntimeWarning', *args],
                                  check=True, capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'first'
            examples = SKILL / 'examples'
            cmd = [SCRIPTS / 'scene.py', examples / 'forge.scene.json']
            run(*cmd, '--project', examples / 'forge.json', '--output', out)
            self.assertTrue((out / 'bank/audition.html').is_file())
            log = json.loads((out / 'cues.json').read_text())
            self.assertEqual(log['frames'], 249600)
            self.assertLessEqual(log['true_peak_db'], -2)
            self.assertFalse(any(c['truncated'] for c in log['events']))
            self.assertEqual([c['variant'] for c in log['events'] if c.get('sound') == 'latch'], [1, 2])
            alt = Path(tmp) / 'second'
            run(*cmd, '--bank', out / 'bank', '--output', alt)
            with self.assertRaises(subprocess.CalledProcessError):
                run(*cmd, '--bank', out / 'bank', '--output', out)
            self.assertEqual((out / 'mix.wav').read_bytes(), (alt / 'mix.wav').read_bytes())
            export = Path(tmp) / 'roblox'
            run(SCRIPTS / 'sfx.py', 'export', out / 'bank', '--target', 'roblox', '--output', export)
            self.assertEqual(len(list(export.rglob('*.wav'))), 9)
            self.assertEqual(json.loads((export / 'manifest.json').read_text())['flags'], [])
