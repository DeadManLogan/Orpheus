# Reading QA reports

> **In short:** after a build, read `build/<project>/<id>/report.md`. **FAIL** lines
> must be fixed before a human listens. The metrics table tells you what the
> sound *is* (bright or dull, sharp or soft, rising or falling), so you can
> check it matches the request without hearing it. The picture shows the
> same thing visually.

Code: `sfx/tools/qa.py`. Thresholds come from the project's settings
(`projects/<name>/project.yaml` on top of
[sfx/defaults.yaml](../sfx/defaults.yaml)). See [projects.md](projects.md).

## Checks

| Check              | Level | Passes when | If it fails |
|--------------------|-------|-------------|-------------|
| `duration`         | FAIL  | ≤ category `max_duration` (or the sound's own `max_duration`) | Shorten `decay`/`hold`/`sustain_time`, remove `echo` |
| `peak`             | FAIL  | ≤ -1 dBFS   | Shouldn't happen (processing prevents it). Report it as a tool bug |
| `clipping`         | FAIL  | 0 clipped samples | Same as above |
| `loudness`         | FAIL  | Within ±1.5 of the category target | Usually "held back by the peak ceiling": the sound is one sharp spike with little body. Lengthen `decay`, add `hold`, soften `attack`, or add `drive` |
| `pitch_range`      | WARN  | Pitched sounds start and end inside the category's `pitch_range` (if it has one) | Move `freq`/`freq_end`/`steps` into range, or ask whether the category is right |
| `dc_offset`        | WARN  | \|mean\| < 0.005 | Rare. Check `noise` layers that use `freq` |
| `leading_silence`  | WARN  | ≤ 5 ms      | A `delay` on every layer. Start one layer at 0 |
| `trailing_silence` | WARN  | ≤ 20 ms     | Rare after trimming. Check `echo` |

## Metrics, and the words they match

These are what let you "hear" without ears. When the human's feedback uses
the word on the right, the metric on the left is what should move.

| Metric | Meaning | Typical values | Feedback words |
|--------|---------|----------------|----------------|
| `duration_s` | Length after trimming | UI 0.03–0.15, hits 0.1–0.4 | "too long", "drags", "cut off" |
| `loudness` | Perceived loudness (LUFS-like, see below) | Set by category | (handled automatically) |
| `attack_ms` | Time to rise from 10% to 90% volume | < 2 sharp, 2–10 firm, > 10 soft | "clicky", "sharp", "snappy" ↔ "soft", "mushy", "slow" |
| `decay_ms` | Time from the loudest point until it's 20 dB quieter | < 50 tight, 50–200 normal, > 300 ringing | "tight", "short" ↔ "boomy", "rings", "tail" |
| `centroid_hz` | "Brightness": the balance point of the spectrum | < 300 dark/thuddy, 300–1500 warm, 1500–4000 bright, > 4000 harsh/hissy | "dull", "muffled", "thud" ↔ "bright", "harsh", "tinny", "piercing" |
| `noisiness` | 0 = pure tone, about 0.55 = white noise. Measured only up to where 95% of the energy is, so lowpassed noise still counts as noise | < 0.05 tonal, 0.05–0.2 mixed, > 0.2 noisy (a muffled dig reads 0.35–0.5) | "beepy", "musical" ↔ "crunchy", "hissy", "gritty" |
| `pitch_start_hz` / `pitch_end_hz` | Detected pitch at start and end | – | "higher", "lower" |
| `pitch_change_semitones` | + rises, − falls (12 = an octave) | – | "rising", "happy", "up" ↔ "falling", "sad", "down" |
| `pitched_pct` | How much of the sound has a clear pitch | 0 means noise or a thud | "no note", "just noise" |
| `band_energy_pct` | Energy share in low (< 250 Hz), mid (250–2k), high (2k–6k), air (> 6k) | – | "no weight" = low too small; "boxy" = mid too big; "harsh" = high too big |

### Turning feedback into changes

| Feedback | First thing to try |
|----------|--------------------|
| too clicky / too sharp | Raise `attack` to 3–8 ms, or lowpass the noise layer |
| too soft / no punch | Lower `attack` to 1 ms or less, add a short high noise layer (decay 5–15 ms) |
| too harsh / tinny | Lowpass (cutoff 2–4 kHz), `triangle` instead of `square`/`saw`, lower `freq` |
| too dull / muffled | Raise or remove the lowpass, `square` instead of `triangle` |
| needs more weight | Add a `sine` layer at 50–150 Hz, sweeping down |
| too long / boomy | Shorter `decay`, higher `curve` |
| sounds distant / from another room / in the background | Less lowpass (centroid up toward 1–1.5 kHz) and a quieter low layer. Distance = no highs + lots of low boom |
| sounds like hitting something (when it should scrape, push or rub) | The attack is too fast. Use a 30–60 ms attack plus a hold, and build the texture from `crackle` instead of smooth noise |
| crunchy / old / lo-fi (when it should be clean) | Remove master `drive` (it saturates everything). Make `crackle` denser so grains blend. Check that no `crush` is on |
| not realistic / too synthetic (for materials) | Use `crackle` grains instead of smooth noise. Real materials are made of many small events |
| a knock / second hit at the end | A layer that starts late (`delay`) with its own attack. Remove it, or start it with the others and let it fade in slowly |
| too short / thin | Longer `decay`, add `hold` |
| too robotic (when repeated) | More variations, raise `variation.pitch` and `variation.time` |
| too retro / chiptune | Less square, avoid `crush`, more filtered noise and sine |
| not retro enough | `square` with narrow `duty`, `crush`, crunchy noise (`noise` with `freq`) |

Change one or two things per round, then rebuild and compare the numbers.

## The picture

`build/<project>/<id>/<file>.png` shows the first variation.

- **Top: waveform and envelope (red).** The envelope shows the shape: a
  vertical start is a sharp attack, a long slope is a slow decay. The
  waveform is zoomed to fit, so the size of the waves tells you nothing
  about loudness.
- **Bottom: spectrogram** (time left to right, pitch bottom to top on a log
  scale, brightness = energy). Horizontal lines are tones; a smear across
  many heights is noise; lines that slope are pitch sweeps. Cyan dots are
  the detected pitch.

## Known limits

- **Pitch** is only detected down to about 170 Hz in sounds shorter than
  0.15 s, about 86 Hz up to 0.5 s, and about 43 Hz in longer sounds. A low
  thud often reads as unpitched, and that's fine.
- **`loudness` is not exactly LUFS.** Real LUFS needs at least 0.4 s of
  audio, which most effects don't have. Ours uses the same frequency
  weighting with 10 ms frames, so it works for a 30 ms click too. On
  sustained sounds it matches real LUFS within 0.5 (the selftest checks
  this). For sounds of 0.4 s or more, the report also shows real LUFS for
  reference.
- **`attack_ms`** measures up to the loudest point of the whole sound. In a
  two-phase sound (a dig going in, then out) that may be in the second
  phase, so it can read 200 ms or more. Check the picture instead.
- **`noisiness`** is weighted by energy, so a loud low tone hides a quieter
  noise layer on top. Check `band_energy_pct` and the picture as well.
