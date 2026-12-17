# Skavo: sound style

> **In short:** cozy, soft 8-bit. Digging is warm, muffled and pleasant to
> hear a thousand times; finding things is gentle and musical. Musical
> sounds use only five notes (C D E G A), good news rises and lands on C,
> and nothing is ever harsh, loud or scary.

**Status: DRAFT (roadmap step 2).** Hard numbers (loudness, length, pitch
range) live in [project.yaml](project.yaml); this file explains them.

## The game, as far as sound is concerned

- **Cozy and chill.** The goal is fun and learning about history in a
  playful way. No combat, no danger, no failure stings.
- **The player is a shovel cursor.** There are no characters or NPCs, so
  there are no footsteps or voices. The scene is mostly static.
- **Digging is the core action.** It's soil only for now; more terrains will
  come later. The dig sound is heard more than any other, so it sets the tone.

## Identity

Two families of sounds:

- **The ground** (digging, terrain): soft, muffled, earthy, with gentle
  crunch. Never musical, never sharp.
- **Discovery** (finds, rewards, UI): clean, gentle triangle and square
  tones, musical, rising.

The contrast is the reward: after many muffled *fumph* sounds, a soft
bright *bling* feels special. Even the brightest sound should feel
friendly, like a music box rather than an arcade.

## Palette

| Use | Sources | Notes |
|-----|---------|-------|
| Ground | `crackle` (grains: the main source for anything earthy), filtered noise (white, pink, brown) for mass, a faint resonant noise for metal | Lowpassed, but **close, not distant**: centroid ~1000–1400 Hz. Under ~700 Hz sounds like it's in another room |
| Discovery / feedback | `triangle`, `square` with duty 0.25–0.5, lowpassed | Notes from the scale below |
| UI | `triangle`, `sine` | Short, quiet, rounded |

| Effect | Allowed? |
|--------|----------|
| `filter` | Yes, everywhere. Lowpass is the main "cozy" tool |
| `drive` | Gentle, up to 1.5. Not on grain/noise textures (ground sounds): it makes them crunchy and old |
| `crush` | Only subtle (`bits` ≥ 8), for a touch of retro texture |
| `echo` | Feedback only (big finds) |
| `vibrato` | Only for special or rare things |
| `saw` | Not used |

At most **4 layers** per sound.

**Ground sounds push, they don't hit.** A fast attack followed by a decay
always reads as "hitting something", even when it's soft (`dig_soil` v2
and v3 were rejected for this). The shovel *pushes in*: attack 30–60 ms,
a short hold, then a decay. UI and feedback sounds can have short attacks
(2–6 ms), but never under 1 ms.

## Categories

| Category | For | Length | Pitch | Character |
|----------|-----|--------|-------|-----------|
| `ui` | Menus, buttons, hover, inventory | ≤ 0.15 s | 400–2000 Hz | Soft tick or blip; quietest |
| `player` | What the shovel does: dig, scrape, tap | ≤ 0.5 s | 50–1000 Hz | Short, dark, pleasant on repeat |
| `world` | Things the ground does: crumble, dirt settling, uncovering | ≤ 1.0 s | 40–1200 Hz | Soft, weighty, muffled |
| `feedback` | Finds, rewards, progress | ≤ 1.2 s | 200–2100 Hz | Musical, gentle, the loudest |

Sounds that repeat a lot (digging) get **4–5 variations** and keep their
centroid around 1000–1400 Hz, with under 1% energy above 6 kHz: close, but
never hissy. Realism wins over shortness for the dig: about 0.4–0.45 s.

## Terrain family (digging)

A dig is two phases, **in** then **out**, like a real shovel: the blade
scratches into the ground, then lifts a clump that crumbles off. Every
terrain uses the same structure, so new terrains feel like the same shovel
in different ground. See `recipes/dig_soil.json`.

| Phase | Part | What it is | Soil (now) | Later terrains |
|-------|------|-----------|------------|----------------|
| In (0–0.2 s) | **Scratch** | Blade grinding into the material: the main layer | `crackle` 22000→9000 grains/s, bandpass 1900→800 Hz (starts light, gets deeper), attack 50 ms | Sand: denser, softer, higher. Clay: sparser, duller. Gravel: sparse, big grains |
| In | **Metal** | The shovel blade itself | Faint noise through a narrow bandpass (q 12) around 4 kHz, -16 dB | Same everywhere: it's the shovel. Louder on hard ground |
| In | **Mass** | The weight of the material | Brown noise lowpassed 350→700 Hz, -11 dB, **swells in over 110 ms**: the blade picks up more dirt as it goes deeper | Heavier for clay, lighter for sand |
| Out (from ~0.19 s) | **Crumble** | The lifted clump falling apart | `crackle` 11000→3000 grains/s, lowpassed, -5 dB, fades in over 40 ms | Sand pours (denser, smoother); stone clatters (sparse, pitched) |

A late phase is fine **if it fades in** (30 ms or more) and is made of many
small grains. A late layer with a sharp start or a few big grains sounds
like a knock. The in phase goes **light to deep**: it starts thin and
scratchy (centroid ~2000 Hz in the first 50 ms) and ends heavy (~600–1000 Hz
by 100–180 ms) as the soil mass builds up. Master: lowpass at 4.5 kHz, **no master `drive`**: it saturates
the whole sound and makes it crunchy and old-sounding. Keep grains dense
(thousands per second) so the texture stays smooth and clean.

Name them `dig_<terrain>`: `dig_soil`, later `dig_sand`, `dig_clay`.

## Signature: what makes every sound "Skavo"

### 1. Five notes only (C major pentatonic)

Every musical sound (rewards, UI blips, jingles) uses only these pitches.
Any two of them sound good together, so sounds never clash even when they
overlap.

| Note | Octave 3 | Octave 4 | Octave 5 | Octave 6 | Octave 7 |
|------|---------:|---------:|---------:|---------:|---------:|
| C    | 131 | 262 | 523 | 1047 | 2093 |
| D    | 147 | 294 | 587 | 1175 | |
| E    | 165 | 330 | 659 | 1319 | |
| G    | 196 | 392 | 784 | 1568 | |
| A    | 220 | 440 | 880 | 1760 | |

Moving up the scale in `steps` (in semitones): C→D **+2**, D→E **+2**,
E→G **+3**, G→A **+2**, A→C **+3**. An octave is **+12**.

Pitch *sweeps* (a falling thump) don't need to follow the scale. Only sounds
with clear notes do.

### 2. Good news rises and lands on C

Finds and rewards are rising steps that **end on a C**. A bigger or rarer
find gets more notes, a higher C, or a soft `echo`. Example: G5 → C6
(`freq: 784`, `steps: [{"at": 0.06, "semitones": 5}]`).

There are no failure sounds. If one is ever needed (say, "can't dig
here"), it's a soft, low, short *bump*, not a buzz.

### 3. Soft highs, but close

Nothing in Skavo has fizzy highs: keep energy above 6 kHz under ~1%. Even
rewards are lowpassed around 6–8 kHz. But don't overdo it. Too much lowpass
plus a big low thump sounds *distant*, like it's in another room
(`dig_soil` v2, rejected for exactly that).

## Do / Don't

**Do**
- Make the dig sound pleasant enough to hear for an hour.
- Use variations and Godot's pitch randomness on anything that repeats.
- Make bigger finds longer and richer, not louder (loudness is set by category).

**Don't**
- Don't use sharp clicks, harsh highs, buzzes or alarm-like sounds.
- Don't make ground sounds musical.
- Don't use long tails or `echo` on anything you hear often.
- Don't make UI louder or brighter than finds.

## Open questions

1. **What's found?** Historical artefacts (pottery, coins, bones)? Do they
   differ in rarity or era? This shapes the feedback sounds.
2. **Music:** what key and mood? If it isn't in C, the five notes above
   should move to the music's key.
3. **Reference games:** coming later.
4. **Which terrains come next?** This decides how far the dig family has to stretch.
