"""Offline coverage for the local action bank and source-relative placement."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'skills' / 'game-sfx'
EX = ROOT / 'examples'
sys.path.insert(0, str(ROOT / 'scripts'))
from scene import anchor_offset, compose
from sfxlib import RATE, project, recipes, render, synth, wav


NAMES = ('impact.guard', 'impact.arc_hit', 'impact.ground_slam', 'foley.rubble',
         'foley.metal_draw', 'scifi.phase_cut', 'scifi.energy_wake', 'magic.focus')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


class Recipes(unittest.TestCase):
    def test_min_default_max_are_playable_and_editable(self):
        for key in (*NAMES, 'impact.punch', 'impact.swing'):
            recipe = recipes.get(key)
            for attr in ('lo', 'default', 'hi'):
                with self.subTest(recipe=key, value=attr):
                    spec = recipe.build({p.name: float(getattr(p, attr)) for p in recipe.params})
                    # The --layers output should work in a plain, editable project.
                    project.validate({'schema': 'sound-effects/1', 'title': 'Probe',
                                      'sounds': [dict(id='probe', category=recipe.category, **spec)]})
                    x = synth.render_sound(spec, seed=19, channels=2)
                    self.assertTrue(np.isfinite(x).all())
                    self.assertGreater(np.max(np.abs(x)), .001)
                    self.assertLess(np.max(np.abs(x[-1])), .001)

    def test_old_controls_are_opt_in(self):
        for name, keys in [('impact.punch', ('attack_ms',)), ('impact.swing', ('peak', 'weight'))]:
            r = recipes.get(name)
            params = r.defaults()
            original = r.build({k: v for k, v in params.items() if k not in keys})
            self.assertEqual(original, r.build(params))
            for key in keys:
                self.assertNotEqual(original, r.build(dict(params, **{key: r.param(key).hi})))

    def test_rubble_repeats_and_scatters(self):
        recipe = recipes.get('foley.rubble')
        params = recipe.defaults()
        a = recipe.build(params)
        self.assertEqual(a, recipe.build(dict(reversed(list(params.items())))))
        self.assertNotEqual(a, recipe.build(dict(params, base_hz=231)))
        x = synth.render_sound(a, seed=39, channels=2)
        self.assertFalse(np.array_equal(x[:, 0], x[:, 1]))

    def test_bad_parameters_rejected(self):
        for name, bad in [('impact.swing', {'peak': 1}), ('impact.punch', {'attack_ms': -4}),
                          ('foley.rubble', {'pieces': 5000}), ('magic.focus', {'hack': 4})]:
            with self.subTest(name=name), self.assertRaises(project.ProjectError):
                project.validate({'schema': 'sound-effects/1', 'title': 'Bad', 'sounds': [
                    dict(id='probe', category=name.split('.')[0], recipe=name, params=bad)]})


class Timing(unittest.TestCase):
    def test_distinct_reference_points(self):
        x = np.zeros((4800, 2))
        x[480:960, 0] = .02
        x[960:1440, 1] = .4
        x[1440:1920, 0] = 1
        self.assertEqual([anchor_offset(x, k) for k in ('start', 'strike', 'peak', 'end')],
                         [0, 960, 1440, 4800])

    def test_generator_end_and_default(self):
        cue = dict(at=.2, synth='click')
        data = dict(duration=.5, events=[cue])
        self.assertEqual(compose(data)[0], compose(dict(data, events=[dict(cue, anchor='start')]))[0])
        _, log = compose(dict(data, events=[dict(cue, at=.5, anchor='end')]))
        item = log['events'][0]
        self.assertEqual(item['sample'] + item['frames'], RATE // 2)
        self.assertFalse(item['truncated'])

    def test_bad_anchors_and_preroll(self):
        for anchor in ('typo', None, [], 'end'):
            with self.subTest(anchor=anchor), self.assertRaisesRegex(ValueError, 'Event 0'):
                compose(dict(duration=1, events=[dict(frame=0, anchor=anchor, synth='click')]))

    def test_action_bank_scenes_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            bank = Path(folder) / 'bank'
            render.render(project.load(EX / 'action.json'), bank)
            check = read(bank / 'check.json')
            self.assertFalse(check['flags'])
            self.assertEqual(len(check['files']), 36)
            for item in check['files']:
                self.assertFalse(item['clipped'] or item['ending']['cut'])
            for name in ('counter', 'fracture', 'velocity'):
                scene = read(EX / (name + '.scene.json'))
                audio, stats = compose(scene, bank)
                self.assertEqual(audio, compose(scene, bank)[0])
                self.assertLessEqual(stats['true_peak_db'], -2)
                for cue, event in zip(scene['events'], stats['events']):
                    self.assertFalse(event['truncated'])
                    path = bank / 'master' / f"{event['sound']}_{event['variant']:02}.wav"
                    x, _ = wav.decode(path.read_bytes())
                    # Measure the actual selected file, independently of the renderer.
                    power = (x[:len(x)//48*48].reshape(len(x)//48, -1).astype(float)**2).mean(1)
                    offsets = {'start': 0, 'strike': int(np.argmax(power >= power.max()*10**(-1.2))) * 48,
                               'peak': int(np.argmax(power))*48, 'end': len(x)}
                    target = round(cue['frame'] * RATE / scene['fps'])
                    self.assertEqual(event['anchor_sample'], target)
                    self.assertEqual(event['sample'] + offsets[cue['anchor']], target)
            dest = Path(folder) / 'game'
            subprocess.run([sys.executable, ROOT/'scripts/sfx.py', 'export', bank,
                            '--target', 'roblox', '--output', dest], check=True, capture_output=True)
            self.assertEqual(len(list(dest.rglob('*.wav'))), 36)
            self.assertFalse(read(dest/'manifest.json')['flags'])


if __name__ == '__main__':
    unittest.main()
