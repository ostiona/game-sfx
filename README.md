# Game SFX

Design a sound once, play its variants in a game, then use the same sounds to score an animation. This Codex skill combines a bank of 43 editable sound recipes with 12 procedural generators on a frame-based timeline. It runs locally with Python and NumPy.

**По-русски** — попроси `$game-sfx` сделать звуки для игры, собрать сцену по кадрам или подготовить WAV для Roblox. [Примеры](#listen) можно послушать до установки. Для базовой генерации ключи API не нужны.

## Listen

| Demo | What you hear | Editable sources |
|---|---|---|
| [Skyforge · 5.2 s](demo/skyforge.wav) | Two locks release. A rising sweep meets a low hit at frame 96. A chord rings out over the falling fragments. | [Bank](skills/game-sfx/examples/forge.json) · [60 fps timeline](skills/game-sfx/examples/forge.scene.json) |
| [Glasspoint · 2 s](demo/glasspoint.wav) | A menu opens, the cursor moves across two controls, and a selection lands. | [Bank](skills/game-sfx/examples/menu.json) · [30 fps timeline](skills/game-sfx/examples/menu.scene.json) |

Both demos are synthesized locally. The bank keeps the individual variations, loudness measurements, a browser audition page and an export manifest for your target. The scene renderer writes a 48 kHz, 24-bit stereo mix and records the exact sample position of every cue.

## Install in Codex

```sh
npx skills add ostiona/game-sfx --skill game-sfx --agent codex
```

Try this prompt in a new session.

> Use $game-sfx to make three variants of a metal latch and a soft release chime. Place the latch at frame 20 of a 30 fps animation. Give me a preview, the editable scene and a Roblox export.

The skill needs Python 3.10+ with a compatible NumPy wheel. For a manual setup, clone this repository, activate a virtual environment and run the commands below from the repository root. Python 3.12 is a tested choice.

```sh
python3 -m venv .venv
. .venv/bin/activate
S=skills/game-sfx
python -m pip install --only-binary=:all: --require-hashes -r "$S/requirements.txt"
python "$S/scripts/scene.py" "$S/examples/forge.scene.json" --project "$S/examples/forge.json" --output out/forge
python "$S/scripts/sfx.py" export out/forge/bank --target roblox --output out/roblox
```

Open `out/forge/bank/audition.html` to compare takes. Play `out/forge/mix.wav` to hear the scene. To change the timing without changing the sounds, edit a copy of the scene and pass `--bank out/forge/bank` in place of `--project`. Pick a fresh output directory on each pass.

## Design workflow

- [Bank guide](skills/game-sfx/references/bank.md) · Adapt a recipe or combine oscillators, modal resonances, noise and recordings. Generate multiple takes, loops and stylized voices.
- [Scene guide](skills/game-sfx/references/motion.md) · Place one-shots and procedural motion cues by second or frame. Review any shortened tails in `cues.json`.
- [Export guide](skills/game-sfx/references/export.md) · Prepare files for Roblox, Godot, Unity, Unreal or the web. Uploading assets is a separate step.
- [Tests](tests/test_game_sfx.py) · Run `python -m unittest discover -s tests -v` to verify the integration offline.

## Dependencies and provenance

Synthesis and WAV export require no network connection after setup. FFmpeg is optional for additional codecs. Sample packs and external instrument hosts are optional. Use only trusted executables and check licenses on imported recordings.

The skill builds on [SFX Skill](https://github.com/owoevan-dev/sfx-skill) and the audio engine from [Claude Motion](https://github.com/whaleyxbt/claude-motion). The [dependency patch](maintenance/README.md) updates the separate video project. No Node packages are loaded by the Python renderer. See [license](LICENSE) and [credits](THIRD_PARTY_NOTICES.md).
