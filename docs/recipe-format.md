# Recipe format

> **In short:** a recipe is a JSON file with up to 4 **layers** (each a
> waveform or noise with a volume shape) that are mixed and then passed
> through an optional **master** chain. Unknown keys are errors, so typos
> are caught. Copy an example from
> [sfx/examples/recipes/](../sfx/examples/recipes/) rather than starting
> from scratch.

The code that reads this format is `sfx/tools/synth.py`. If you change one,
change the other.

## A complete example

```json
{
  "notes": "Impact = falling low sine (body) + filtered noise burst (texture).",
  "seed": 7,
  "layers": [
    {
      "source": "sine",
      "freq": 150, "freq_end": 45,
      "env": { "attack": 0.002, "decay": 0.22, "curve": 2.5 },
      "drive": 2
    },
    {
      "source": "noise",
      "gain_db": -4,
      "env": { "attack": 0.001, "decay": 0.12, "curve": 3 },
      "filter": { "type": "lowpass", "cutoff": 3500, "cutoff_end": 400, "q": 1.0 }
    }
  ],
  "variation": { "pitch": 1.0, "time": 0.08 }
}
```

Times are in **seconds**, frequencies in **Hz**, volumes in **dB**.

**Crackle tips:** grains are single clicks shaped by the layer's `filter`.
Always filter crackle (a bandpass for a scratch, a lowpass for crumbling);
unfiltered, it's harsh. A few large grains can make a sound too "peaky" to
reach its loudness; master `drive` around 1 tames them. Pitch variation
doesn't affect crackle or noise, but the random grains already differ
between variations.

## Top level

| Key         | Required | Default | What it is |
|-------------|----------|---------|------------|
| `layers`    | yes      | –       | 1–4 layers, mixed together |
| `master`    | no       | none    | Effects applied to the mix |
| `variation` | no       | see below | How much variations 2, 3, ... differ |
| `seed`      | no       | 1       | Random seed. Same seed means the same noise every build |
| `notes`     | no       | –       | Free text: the idea behind the recipe |

## Layer

| Key          | Default   | Range      | What it does |
|--------------|-----------|------------|--------------|
| `source`     | required  | `sine` `square` `triangle` `saw` `noise` `crackle` | The raw sound. Sine is pure and soft, triangle is soft with a little edge, square is hollow and retro, saw is buzzy and bright, noise is smooth hiss, crackle is grains (soil, gravel, scratching, fire) |
| `freq`       | required (except plain noise) | 10–20000 | Pitch at the start. On `noise` it turns it into crunchy retro noise that changes `freq` times per second |
| `freq_end`   | none      | 10–20000   | Pitch slides to this |
| `sweep`      | `exp`     | `exp` `linear` | Shape of the slide. `exp` sounds even to the ear |
| `sweep_time` | layer length | s       | How long the slide takes |
| `steps`      | none      | list       | Pitch jumps: `[{"at": 0.07, "semitones": 5}]`. Each step replaces the previous offset (it doesn't add to it). Use for 2–3 note chimes |
| `vibrato`    | none      | `{"rate": Hz, "depth": semitones}` | Wobble in pitch |
| `duty`       | 0.5       | 0.01–0.99  | Square only. 0.5 is hollow; 0.125–0.25 is thin and nasal |
| `duty_end`   | = `duty`  | 0.01–0.99  | Duty slides to this |
| `color`      | `white`   | `white` `pink` `brown` | Noise only. Pink is softer and brown is a rumble |
| `density`    | required for crackle | 1–40000 | Crackle only: grains per second. ~200 is separate pops, ~1000 is crumbling, 3000+ is a dense scratch |
| `density_end`| = `density` | 1–40000 | Crackle only: density slides to this (e.g. thinning out as dirt falls) |
| `env`        | see below | –          | Volume shape |
| `gain_db`    | 0         | -60–24     | Layer volume relative to the others |
| `delay`      | 0         | s          | Start the layer later |
| `filter`     | none      | see below  | Remove lows or highs |
| `drive`      | 0         | 0–20       | Saturation. Makes it grittier and louder-feeling |
| `mute`       | false     | –          | Skip this layer (handy when comparing) |

## Envelope (`env`): the volume shape

```
volume
  1 ┤   ┌─hold─┐
    │  /        \ decay
    │ /          \______ sustain level, for sustain_time
    │/attack            \ release
  0 ┼────────────────────────► time
```

| Key            | Default | What it does |
|----------------|---------|--------------|
| `attack`       | 0.002   | Fade-in time. Under 2 ms is clicky and sharp; 10 ms or more is soft |
| `hold`         | 0       | Time at full volume |
| `decay`        | 0.1     | Time to fall to the sustain level |
| `sustain`      | 0       | Level held after decay (0–1). 0 means a one-shot that just dies away |
| `sustain_time` | 0       | How long the sustain lasts |
| `release`      | 0       | Fade-out after sustain (only if `sustain` > 0) |
| `curve`        | 2       | Shape of decay and release. 1 is a straight line; higher drops fast, then tails off (more natural) |

The layer lasts `attack + hold + decay + sustain_time`, plus `release` when
`sustain` > 0.

## Filter

`{"type": "lowpass", "cutoff": 3000, "cutoff_end": 500, "q": 0.707}`

| Key          | What it does |
|--------------|--------------|
| `type`       | `lowpass` keeps the lows (duller), `highpass` keeps the highs (thinner), `bandpass` keeps a band around the cutoff |
| `cutoff`     | Where it cuts, in Hz |
| `cutoff_end` | Cutoff slides to this over the layer, like a "wah" or a closing door |
| `q`          | Resonance. 0.707 is neutral; 3–10 adds a ringing whistle at the cutoff |

## Master (applied to the mixed layers, in this order)

| Key       | Example | What it does |
|-----------|---------|--------------|
| `filter`  | as above | Filter on the whole mix |
| `drive`   | `1.5`   | Saturation on the whole mix |
| `crush`   | `{"bits": 6, "rate": 11025}` | Lo-fi: fewer volume steps (`bits`) and lower sample rate (`rate`). Instant retro grit |
| `echo`    | `{"delay": 0.08, "feedback": 0.3, "mix": 0.3}` | Repeats. Good for jingles and big rewards |
| `gain_db` | `0`     | Overall volume. Rarely needed, since loudness is normalized afterwards anyway |

## Variations

When the manifest asks for more than one variation, variation 1 is the
recipe exactly as written. The others get small random shifts:

| Key     | Default | Range | Meaning |
|---------|---------|-------|---------|
| `pitch` | 0.5     | 0–12  | Up to ± this many semitones |
| `time`  | 0.05    | 0–0.5 | All times stretched by up to ± this fraction |

Godot also adds pitch randomness at playback, so keep these small.

## Things you don't control (done automatically after rendering)

Removing DC offset, trimming silence, 0.5 ms fade-in and 5 ms fade-out,
setting loudness to the category target, and keeping peaks under -1 dBFS.
You never need to set the overall volume yourself. Settings are in
[sfx/defaults.yaml](../sfx/defaults.yaml) and the project's `project.yaml`.

What a recipe *should* sound like (allowed sources, notes, textures) is set
by the project's `STYLE.md`, not by this format.
