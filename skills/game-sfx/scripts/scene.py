"""Render a JSON timeline from a sound bank and procedural motion cues."""
import argparse
import json
import math
import random
import tempfile
from pathlib import Path

import numpy as np

from motion import dsp, synth
from sfxlib import RATE, dynamics, loudness, measure, project, record, render, wav

assert RATE == synth.SR
TYPES = {
    'click': {'freq', 'dur'}, 'key': set(), 'blip': {'freq', 'dur', 'tau'},
    'pop': {'f0', 'f1', 'dur'}, 'chime': {'freqs', 'dur', 'tau'},
    'whoosh': {'f0', 'f1', 'dur', 'q', 'peak'}, 'riser': {'dur', 'f0', 'f1'},
    'impact': {'dur'}, 'scratch': {'dur'}, 'pad': {'dur', 'freqs'},
    'typing': {'dur', 'chars'},
}
LIMITS = {'freq': (20, 15000), 'f0': (20, 15000), 'f1': (20, 15000),
          'dur': (.01, 60), 'tau': (.002, 10), 'peak': (.01, .99), 'q': (.15, 1.2)}


def number(x, low, high):
    if type(x) not in (int, float) or not low <= x <= high:
        raise ValueError(f'Expected a number in [{low}, {high}], got {x!r}')
    return x


def fields(obj, allowed):
    if not isinstance(obj, dict) or obj.keys() - allowed:
        raise ValueError('Expected an object with fields from ' + ', '.join(sorted(allowed)))


def generate(kind, params):
    if kind not in TYPES:
        raise ValueError(f'Unknown generator {kind!r}')
    fields(params, TYPES[kind])
    for k, v in params.items():
        if k in LIMITS:
            number(v, *LIMITS[k])
    if kind in ('pad', 'chime'):
        notes = params.get('freqs')
        if not isinstance(notes, list) or not 1 <= len(notes) <= 12:
            raise ValueError('Give 1 to 12 chord frequencies')
        for freq in notes:
            number(freq, 20, 7000)
    if kind == 'pad':
        return np.asarray(synth.pad(params['dur'], [(0, notes)])).T
    if kind == 'typing':
        count, sec = params['chars'], params['dur']
        if type(count) is not int or not 1 <= count <= min(1500, sec * 40):
            raise ValueError('Expected 1 to 40 keystrokes per second, up to 1500 total')
        out = np.zeros(int(sec * RATE))
        for i in range(count):
            at = int((i + random.uniform(0, .15)) * len(out) / count)
            tone = np.asarray(synth.key()) * random.uniform(.6, 1)
            out[at:at+len(tone)] += tone[:len(out)-at]
        return out[:, None]
    return np.asarray(getattr(synth, kind)(**params), dtype=float)[:, None]


def anchor_offset(x, anchor):
    """Offset inside the actual take, before pan, scene gain and tail taper."""
    if anchor == 'start':
        return 0
    if anchor == 'end':
        return len(x)
    if anchor not in ('strike', 'peak'):
        raise ValueError('Use anchor start, strike, peak or end')
    timing = measure.landing(x)
    ms = timing['strike_ms']
    if anchor == 'peak':
        ms += timing['strike_rise_ms']
    return round(ms * RATE / 1000)


def compose(data, bank=None):
    fields(data, {'duration', 'fps', 'seed', 'target_lufs', 'ceiling_db', 'events'})
    duration = number(data['duration'], .1, 120)
    fps = number(data.get('fps', 60), 1, 240)
    target = number(data.get('target_lufs', -18), -40, -10)
    ceiling = number(data.get('ceiling_db', -2), -12, -1)
    seed = data.get('seed', 11)
    if type(seed) is not int or not isinstance(data['events'], list) or not 1 <= len(data['events']) <= 4096:
        raise ValueError('Use an integer seed and 1 to 4096 events')
    sounds = {} if not bank else {s['id']: s['variants'] for s in record.load(bank)['sounds']}
    mix = np.zeros((round(duration * RATE), 2))
    log = []
    counts = {}
    for i, event in enumerate(data['events']):
        try:
            fields(event, {'at', 'frame', 'sound', 'variant', 'synth', 'params', 'gain_db', 'pan', 'anchor'})
            if ('frame' in event) == ('at' in event) or ('synth' in event) == ('sound' in event):
                raise ValueError('Select one time (at or frame) and one source (sound or synth)')
            if 'frame' in event:
                if type(event['frame']) is not int:
                    raise ValueError('Frames must be integers')
                at = event['frame'] / fps
            else:
                at = event['at']
            target_pos = round(number(at, 0, duration) * RATE)
            anchor = event.get('anchor', 'start')
            if target_pos >= len(mix) and anchor != 'end':
                raise ValueError('Cue starts after the last sample')
            pan = number(event.get('pan', 0), -1, 1)
            gain = 10 ** (number(event.get('gain_db', -6), -96, 12) / 20)
            entry = {'index': i}
            if 'sound' in event:
                key = event['sound']
                if 'params' in event or key not in sounds:
                    raise ValueError(f'Check bank, sound id and params for {key!r}')
                variants = sounds[key]
                idx = event.get('variant', counts.get(key, 0) % len(variants) + 1)
                if type(idx) is not int or not 1 <= idx <= len(variants):
                    raise ValueError(f'Invalid variant for {key}')
                counts[key] = idx
                x = record.master(bank, variants[idx-1]['file']).astype(float)
                entry.update(sound=key, variant=idx)
            else:
                if 'variant' in event:
                    raise ValueError('Only bank sounds have a variant')
                random.seed(seed + i)
                x = generate(event['synth'], event.get('params', {}))
                entry.update(synth=event['synth'])
            if not len(x) or x.shape[1] not in (1, 2) or not np.isfinite(x).all():
                raise ValueError('Expected nonempty mono or stereo audio')
            pos = target_pos - anchor_offset(x, anchor)
            if pos < 0:
                raise ValueError(f'Anchor {anchor} needs {-pos} more samples before the cue')
            entry.update(sample=pos, seconds=pos / RATE)
            if 'anchor' in event:
                entry.update(anchor=anchor, anchor_sample=target_pos)
            n = min(len(mix) - pos, len(x))
            entry.update(truncated=n < len(x), frames=n)
            # Taper clipped tails and short generated notes without softening the hit.
            tail = min(n // 3, 24000 if event.get('synth') == 'pad' else (720 if n < len(x) else 192))
            if tail:
                x[n-tail:n] *= np.cos(np.linspace(0, math.pi / 2, tail))[:, None] ** 2
            balance = np.asarray(dsp.pan_gains(pan))
            if x.shape[1] == 2:
                balance = np.minimum(balance * math.sqrt(2), 1)
            mix[pos:pos+n] += x[:n] * gain * balance
            log.append(entry)
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as err:
            raise ValueError(f'Event {i}: {err}') from err
    level = loudness.integrated(mix)
    if level is None:
        raise ValueError('Silent timeline')
    # Allow up to 5 dB of transient control, preserving the original dynamics of quieter cues.
    gain = min(target - level, ceiling - loudness.true_peak_db(mix) + 5)
    mix *= 10 ** (gain / 20)
    mix, reduction = dynamics.limit(mix, ceiling - .02)
    mix *= 10 ** (min(0, ceiling - .01 - loudness.true_peak_db(mix)) / 20)
    audio = wav.encode(mix, bits=24)
    final, _ = wav.decode(audio)
    measured = loudness.integrated(final)
    if measured is None or not np.isfinite(measured):
        raise ValueError('The rendered signal is too quiet to measure')
    stats = dict(rate=RATE, reduction_db=float(reduction), bits=24, frames=len(final), lufs=float(measured),
                 true_peak_db=float(loudness.true_peak_db(final)), events=log)
    return audio, stats


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('scene', type=Path)
    source = cli.add_mutually_exclusive_group()
    source.add_argument('--project', type=Path, help='Generate a fresh bank first')
    source.add_argument('--bank', type=Path, help='Use existing render folder')
    cli.add_argument('--output', type=Path, required=True, help='New output directory')
    args = cli.parse_args()
    data = json.loads(args.scene.read_text(encoding='utf-8'))
    target = args.output
    if target.exists() or target.is_symlink():
        raise ValueError(f'{target} already exists. Choose a new directory.')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.game-sfx-', dir=target.parent) as scratch:
        folder = Path(scratch)
        bank = args.bank
        if args.project:
            bank = folder / 'bank'
            render.render(project.load(args.project), bank)
        audio, stats = compose(data, bank)
        (folder / 'mix.wav').write_bytes(audio)
        (folder / 'cues.json').write_text(json.dumps(stats, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        target.mkdir(exist_ok=False)
        for item in folder.iterdir():
            item.rename(target / item.name)
    cuts = sum(e['truncated'] for e in stats['events'])
    print(f"{target / 'mix.wav'} | {stats['lufs']:.2f} LUFS | {stats['true_peak_db']:.2f} dBTP | {cuts} truncated")


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f'Scene error: {exc}')
