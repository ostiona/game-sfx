"""Short action cues and separate tails. All layers are synthesized locally.

Timing and contrast come from observations in references/action.md. Oscillator
pitches, envelopes, filters and gains are design choices, not recovered stems.
"""
from . import register
from .base import Param, Recipe
from .impact import _modal
from .parts import LAYER_RULE, bell, noise, pattern_rng, rough, tone


def _hz(value, lo, hi):
    return Param('base_hz', value, lo, hi, 'Hz', 'cents', 64, 'body or resonance pitch')


def _length(value, lo, hi):
    return Param('length', value, lo, hi, 's', 'pct', 5, 'envelope length before trim and effects')


def _db(name, value, hint):
    return Param(name, value, -36, 6, 'dB', 'db', 1.4, hint)


def _register(name, summary, params, build, observation, **options):
    rule = (observation, 'Action references • references/action.md')
    register(Recipe(name, name.split('.')[0], summary, params, build,
                    rules=(rule, LAYER_RULE), **options))


def _env(n, attack, shoulder=.35, level=.48):
    """Rounded attack, audible shoulder, then a steep release."""
    return [[0, 0, 'cos'], [attack, 1, 'cos'], [shoulder * n, level, 'db'], [n, 0]]


def _drop(f, g, t):
    return [[0, f, 'exp'], [t, g]]


def _band(t, n, f, q, gain, attack=.002, color='pink', shoulder=.35, level=.48):
    return noise(t, n, 'bandpass', f, q, _env(n, attack, shoulder, level), color, gain)


def _body(n, hz, rise, gain, dive=2.6):
    return tone(0, n, _drop(hz * dive, hz, min(.085, n * .32)), env=_env(n, rise, .44, .62),
                gain_db=gain)


def _press(layers, drive, mix=.45):
    return {'layers': layers, 'chain': {'saturation': {'drive': drive, 'mix': mix}}}


def _guard(p):
    n, f = p['length'], p['base_hz']
    layers = [
        _band(0, n, _drop(510, 115, n * .68), .86, 10, .012, shoulder=.48),
        _band(0, .066, 1450, .68, p['cloth_db'] + 6, .004),
        _body(n, f, .021, -4, 1.65),
        _modal(.014, .11, f * 2.3, t_d=4, modes=3, hardness=.26, gain_db=-11)]
    return _press(layers, .16)


_register('impact.guard', 'a muffled stop with a cloth edge and a short padded knock',
          (_hz(102, 65, 175), _length(.19, .12, .32), _db('cloth_db', -6, 'cloth against the stop')),
          _guard, '217 • keep a dull body and leave space between repeated blocks')


def _arc(p):
    n, f = p['length'], p['base_hz']
    return _press([
        _band(0, .051, 2650, .78, p['edge_db'] + 14, .001, 'white'),
        _band(.008, .39 * n, _drop(1050, 260, n * .23), .76, 11, .005),
        _body(n, f, .019, -1.4),
        _band(.014, n, 118, .95, 8, .024, shoulder=.55),
        _band(.016, .86 * n, _drop(6400, 930, .65 * n), 1.15, p['edge_db'] + 14, .009, 'white'),
        _band(.043, n * .48, 1950, 2, 3, .003),
        _band(.028, n * .72, 395, 1.3, 9, .006, shoulder=.58),
        _band(.066, n * .66, 3700, 1, p['edge_db'] + 10, .004, 'white', .49)
    ], .32, .56)


_register('impact.arc_hit', 'a bright slicing contact, falling weight and a streak of air',
          (_hz(74, 50, 145), _length(.41, .2, .72), _db('edge_db', -6, 'bright edge and streak')),
          _arc, '208, 402 • separate a short flash from the slower low crest')


def _slam(p):
    n, f = p['length'], p['base_hz']
    layers = [_band(0, .099, 2850, .57, 9, .0015, 'white'),
              _band(.006, n * .51, _drop(1400, 220, n * .25), .86, 11, .008),
              tone(0, n * .78, _drop(f * 3, f, .061), env=_env(n * .78, .018, .36, .56), gain_db=2),
              _body(.164, f*1.68, .01, -3, 2.8),
              _band(.012, n, _drop(145, 54, n * .57), .91, 15 + p['floor_db'], .019, shoulder=.56),
              _band(.026, n * .91, 310, .9, 8, .015, shoulder=.48)]
    rng = pattern_rng('impact.ground_slam', p)
    for i in range(6):
        t = .021 + .032 * i + float(rng.uniform(0, .021))
        layers.append(_band(t, .095, float(rng.uniform(440, 4900)), 1.3, 11 - 1.45*i))
    # A sustained high wash under the fragments keeps the fracture audible on small speakers.
    layers.append(_band(.036, n*.68, _drop(5200, 850, n*.46), .8, 6, .022, 'white', .37))
    return _press(layers, .36, .52)


_register('impact.ground_slam', 'a sharp fracture over a sustained, dropping floor rumble',
          (_hz(52, 38, 95), _length(1.14, .46, 2.3), _db('floor_db', -2, 'rolling sub layer')),
          _slam, '206, 207 • reserve the longest floor response for the last impact')


def _rubble(p):
    rng = pattern_rng('foley.rubble', p)
    n, count = p['length'], round(p['pieces'])
    layers = [_band(0, n, _drop(600, 135, .75*n), .78, p['dust_db'] + 8, .02, shoulder=.55)]
    # Uneven gaps form little clusters. Leave one final chip after the dust.
    for u in [0., *sorted(map(float, rng.uniform(.035, .93, count - 2))), 1.]:
        t = .92*n*u**1.43
        hz = p['base_hz'] * float(rng.uniform(.68, 2.7))
        gain = -5 - 17*u + float(rng.uniform(-3, 3))
        pan = float(rng.uniform(-.72, .72))
        chip = _modal(t, .093, hz, t_d=3.6, modes=5, hardness=.67, gain_db=gain - 9)
        tip = _band(t, .029, min(9600, 6.7*hz), .83, gain + 14, .001, 'white')
        chip_air = _band(t, .061, 1.5*hz, .88, gain + 10, .002)
        layers.extend([dict(layer, pan=pan) for layer in (chip, tip, chip_air)])
    return {'layers': layers}


_register('foley.rubble', 'loose stone chips scattering over a closing dust wash',
          (_hz(267, 135, 620), _length(1.48, .52, 3), _db('dust_db', -5, 'dust beneath the chips'),
           Param('pieces', 32, 5, 40, help='number of chip pairs, rounded')),
          _rubble, '205, 206 • let distinct small ticks outlast the main body', crackle=True)


def _draw(p):
    n, f = p['length'], p['base_hz']
    layers = [_band(0, .086, 720, .9, 9),
              _band(.013, n*.56, _drop(1250, 6100, n*.29), 1.6, 13, .018, 'white'),
              _modal(.024, n, f, t_d=173, modes=5, hardness=.79, gain_db=-9),
              _modal(.031, n*.84, 1.019*f, t_d=159, modes=4, hardness=.56, gain_db=-11),
              bell(.04, n, f*1.5, _drop(3.5, .3, .16), 1.42, p['ring_db'],
                   _env(n, .006, .4, .3))]
    return {'layers': layers}


_register('foley.metal_draw', 'a mechanical tick, rising scrape and two close ringing modes',
          (_hz(1050, 520, 1800), _length(.68, .32, 1.3), _db('ring_db', -13, 'high metallic shimmer')),
          _draw, '108, 137, 229 • split the mechanism from the resonant release')


def _cut(p):
    n, f = p['length'], p['base_hz']
    sweep = [[0, 620, 'exp'], [.13*n, 7000, 'exp'], [.77*n, 890]]
    return _press([
        _band(0, n, sweep, 1.4, 11.3, .015, 'white', .52),
        _band(.013, n, _drop(940, 170, .69*n), .9, 10, .026, shoulder=.5),
        _body(.8*n, f, .022, -3, 2.3),
        bell(.01, n, _drop(2180, 520, n*.79), _drop(4, .35, n*.6), 1.43,
             p['glint_db'], _env(n, .012, .5, .22))
    ], .19)


_register('scifi.phase_cut', 'a bright direction change with an FM glint and a tucked low pulse',
          (_hz(95, 60, 175), _length(.36, .19, .91), _db('glint_db', -14, 'pitched streak')),
          _cut, '060, 403 • bring out the upper band at a turn or a luminous cut')


def _focus(p):
    n, f = p['length'], p['base_hz']
    env = [[0, 0, 'cos'], [.45*n, .29, 'cos'], [.91*n, 1, 'cos'], [n, 0]]
    layers = [noise(0, n, 'bandpass', _drop(140, 3350, n), 1.4, env, gain_db=11),
              tone(0, n, _drop(f, 2.9*f, n), 'triangle', env, gain_db=-8, tremolo=rough(32, .27)),
              tone(0, n, _drop(f/2, f*.36, n), env=env, gain_db=-5)]
    for i, u in enumerate((.18, .44, .63, .77, .86)):
        d = (.98-u)*n
        layers.append(bell(u*n, d, f*(3.1+i*.69), 1.7, 1.49, p['spark_db']-i,
                           _env(d, .003, .49, .35)))
    return {'layers': layers}


_register('magic.focus', 'a widening intake with accelerating motes that stops before release',
          (_hz(160, 95, 265), _length(.68, .3, 2.5), _db('spark_db', -20, 'small pitched accents')),
          _focus, '013, 203, 266 • stop the build at the flash and trigger the release separately')


def _wake(p):
    n, f = p['length'], p['base_hz']
    layers = [_band(0, n, _drop(2400, 410, .94*n), .85, 9, .063, shoulder=.65, level=.62),
              _band(0, .79*n, _drop(159, 68, n*.54), .97, 10, .048, shoulder=.57),
              _band(.028, n, _drop(6800, 1500, n*.92), 2.1, 4, .075, 'white', .6),
              tone(0, n, _drop(f*1.19, f*.65, n), 'triangle', _env(n, .052, .63, .57),
                   gain_db=p['tone_db'], tremolo=rough(42, .32))]
    return {'layers': layers, 'chain': {'room': {'size': 1.3, 'decay': .54, 'mix': .22}}}


_register('scifi.energy_wake', 'a sustained rush that darkens as a light trail dissolves',
          (_hz(195, 110, 420), _length(1.72, .58, 4), _db('tone_db', -13, 'flutter under the air')),
          _wake, '013, 203, 403 • keep a fading trail independent of the strike')
