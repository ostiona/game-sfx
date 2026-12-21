# Third-party notices

The bank engine and reference materials derive from [SFX Skill](https://github.com/owoevan-dev/sfx-skill/tree/c28bc08c4242a95b73c959f5f8fca47b953f7ab7), copyright 2026 sfx-skill contributors, under the [MIT license](LICENSE). The motion engine and dependency patch derive from [Claude Motion](https://github.com/whaleyxbt/claude-motion/tree/6f80380b91858dad66524a5b34e027dad656d538), copyright 2026 whaleyxbt, under its [MIT license](skills/game-sfx/LICENSES/claude-motion-MIT.txt). This is an independent integration. External sound libraries and applications are not included.

## Code

A few small helpers (WAV reading, loudness measurement, a tempo map's clock, a Surge patch's tempo, a package check, the run of Surge XT's effects and a search of the PATH) are copied or adapted from the
[music-production](https://github.com/owoevan-dev/music-skill) skill under its MIT licence:
[skills/game-sfx/LICENSES/music-production-MIT.txt](skills/game-sfx/LICENSES/music-production-MIT.txt). The files
that hold them say so.

## Data

`skills/game-sfx/scripts/sfxlib/babble.py` holds, as data, the code points to which the Unicode Character Database (Unicode 15.1,
`PropList.txt`) gives the Sentence_Terminal property, the marks that end a sentence, and those to which it gives the Indic_Conjunct_Break
values Linker and Consonant (`DerivedCoreProperties.txt`), which keep a conjunct one character. Copyright © 1991-2026 Unicode, Inc., under the Unicode
License v3: [skills/game-sfx/LICENSES/Unicode-3.0.txt](skills/game-sfx/LICENSES/Unicode-3.0.txt).

`skills/game-sfx/scripts/sfxlib/voice.py` holds, as its vowel targets, mean formants of 45 adult men from the measurements of
Hillenbrand, Getty, Clark and Wheeler (1995), as the descriptive statistics of their data (`vowdata.ds`) give them. The data were read from
the copy at https://github.com/santiagobarreda/hillenbrand_et_al_1995, hosted there with Jim Hillenbrand's permission under the MIT licence
(Copyright (c) 2024 Santiago Barreda); the values and their source are named in `references/voices.md`.

