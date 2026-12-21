# Frame-synced scenes

Start with [Skyforge](../examples/forge.scene.json) and [its bank](../examples/forge.json). To test timing without a bank, save this as `signal.json` and run `python "$S/scripts/scene.py" signal.json --output signal-01`.

```json
{
  "duration": 1.5, "fps": 60, "seed": 29,
  "events": [
    {"at": 0.05, "synth": "whoosh", "params": {"dur": 0.28, "f0": 350, "f1": 3900}, "gain_db": -16},
    {"frame": 18, "synth": "click", "pan": -0.2},
    {"frame": 19, "synth": "blip", "params": {"freq": 880}, "gain_db": -12}
  ]
}
```

Use `duration` in seconds (0.1–120 per scene), `fps` (default 60), integer `seed`, optional `target_lufs` (default −18) and `ceiling_db` (default −2 dBTP). `events` holds up to 4096 entries. For long material work in shots to keep memory use low. Output is a 48 kHz stereo 24-bit WAV. The limiter trades up to about 5 dB of transient gain for loudness and prioritizes the peak ceiling.

Each event needs one position, either `at` in seconds or a zero-based integer `frame`, and one source. Use `sound` with a bank ID or `synth` with a generator name. Bank variants start at 1 and advance in JSON order unless `variant` selects one directly. Keep the list chronological. For each event `gain_db` defaults to −6, and `pan` goes from −1 (left) through 0 to 1 (right). Mono uses equal-power panning. Stereo uses balance. A source that extends beyond the scene fades quickly at the cut. Inspect `truncated` in the timing report.

## Procedural cues

Set the following keys in `params`. Parentheses mark optional fields. Use seconds and Hz.

| Generator | Parameters | Placement |
|---|---|---|
| click | (freq, dur) | Touch or toggle |
| key | none | One keypress |
| typing | chars, dur | A short burst with jitter |
| pop | f0, f1, (dur) | A badge appearing |
| blip | freq, (dur, tau) | Short melodic answer |
| chime | freqs, (dur, tau) | Reward chord |
| whoosh | dur, f0, f1, (peak, q) | Motion with peak at a fraction of the duration |
| riser | dur, (f0, f1) | End on the reveal |
| impact | (dur) | Low weight under the frame of contact |
| scratch | dur | Pencil stroke |
| pad | dur, freqs | Quiet stereo chord with a soft release |

`freqs` takes 1–12 pitches. `tau` controls decay. Place UI details slightly off centre, keep low hits centred and try −30 dB for a pad. To time a bank sound by its peak, subtract its strike time from the contact time. Render the same bank again only if its sound design changes. Preserve `bank/resolved.json` and `bank/master/` together.
