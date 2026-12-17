# Decisions

> **In short:** why things are the way they are. Newest first. Before
> changing one of these, add a new entry that replaces it; don't edit
> history.

Format: date, decision, why, and what it replaced (if anything).

---

### 2026-12-18: Skavo's dig goes light to deep

The human asked for the start of the dig to be lighter, then deeper as the
shovel picks up more dirt. In v6 the scratch's bandpass starts higher
(1900 Hz) and sweeps down, and the soil mass layer swells in over 110 ms
instead of 40 ms. Centroid per window: ~2200 Hz (0–50 ms) → ~600–1000 Hz
(100–180 ms), while the whole sound stays in the 1100–1500 Hz range. The
master lowpass moved from 5 kHz to 4.5 kHz to keep air under 1%. Future
`dig_<terrain>` sounds keep this arc.

### 2026-12-18: No master `drive` on grain textures

`dig_soil` v4 used master `drive` 1.0 to tame the biggest crackle grains.
The human heard it as "very crunchy and old". Master drive saturates the
whole sound against its peak, so every grain gets distorted. v5 drops it
and doubles the crackle density instead. Measured in 20 ms windows, the
scratch is then as smooth as plain noise (crest about 11 dB), so nothing
else needs taming. We also tested layer drive and more even grain sizes:
neither changed the peaks much, so the engine stays as it is. Replaces
the "drive 1.0" part of the entry below.

### 2026-12-17: New `crackle` source; Skavo's dig is two phases
`dig_soil` v3 still sounded like hitting something, and the human asked
for realism: the scratch of metal going into soil, then the dirt coming
out. Smooth noise can't do grain, so the engine got `crackle` (sparse
random impulses, `density` grains per second, sliding with `density_end`).
The dig became *in* (a dense scratch that swells over 50 ms, so it pushes
rather than hits, plus a faint metal ring and soil mass) and then *out* (a
crumble that thins out). Skavo now allows 4 layers. Replaces "ground
attacks 2–6 ms" and "no late layers": late layers are fine when they fade
in and are made of small grains.

### 2026-12-17: Skavo ground sounds are close, not muffled; no late layers
`dig_soil` v2 (centroid ~570 Hz, big low thump, delayed "spill" layer) was
rejected for sounding like it came from another room, with a knock at the
end. v3: the main layer is a downward-sweeping noise swish, the thump is
just weight, and nothing starts late. Ground centroid moves from "under
1200" to "about 1000–1400 Hz".

### 2026-12-17: `noisiness` ignores the empty top of the spectrum
Spectral flatness over the whole spectrum read 0.0 ("pure tone") for
lowpassed noise, such as a muffled dig, because its empty highs dragged the
measurement down. It now measures only up to where 95% of the energy is
(at least 1 kHz). Calibrated: sine 0.00, square 0.04, white noise 0.57,
noise lowpassed at 1 kHz 0.49.

### 2026-12-17: Skavo is cozy; the dig sound is a three-part family
Skavo is cozy and educational, with no combat or characters, and the player
is a shovel cursor. So: everything is lowpassed, attacks are 2–6 ms (no
clicks), there are no failure buzzes, and `crush` and `drive` are only
subtle. Dig sounds are always *bite* (the shovel's thump) + *texture* (the
terrain) + *spill* (falling material). New terrains swap the texture and
spill and keep the bite. Replaces the earlier "crunchy 8-bit, shared dirt
grit, bad news falls" draft.

### 2026-12-17: Skavo's draft style: five notes, rise to C, shared dirt grit
Musical sounds use C major pentatonic, so overlapping sounds never clash.
Good news rises and ends on C; bad news falls. Earth sounds share one
crunchy-noise texture. Repeating sounds stay dark, and brightness is saved
for rewards. This is a draft: parts rest on guesses about the game. See
[Skavo's STYLE.md](../projects/skavo/STYLE.md).

### 2026-12-17: Categories can have a pitch range (QA warning)
`pitch_range: [low, high]` in a category turns STYLE.md's pitch rules into
a QA warning instead of something only a human notices.

### 2026-12-17: One engine, many projects
The repo is a generic generator. The engine (`sfx/`) is shared; each game is
a folder in `projects/` with its own settings, style, manifest, recipes and
WAVs. Project settings sit on top of `sfx/defaults.yaml`. Replaces the
single-game layout (`sfx/config.yaml`, `sfx/manifest.yaml`, `sfx/recipes/`).

### 2026-12-17: WAVs go to the project's `out/`; the human copies them into the game
Game projects live in other repos. Writing into them from here would couple
the repos, so the human copies approved WAVs by hand. Replaces "WAVs go
straight into the Godot project" (below). Build output moved to `build/<project>/`.

### 2026-12-17: Pitch detection uses normalized correlation and adaptive windows
Plain autocorrelation missed low and decaying pitches (an impact sweeping
150→45 Hz read as "unpitched"). The window size now depends on the sound's
length (see [qa.md](qa.md#known-limits)).

### 2026-12-17: Square waves are zero-centred
A narrow-duty square has a DC offset. Removing it afterwards smeared a 1 ms
attack into a 16 ms one. The oscillator now subtracts its own DC.

### 2026-12-17: Loudness uses "active loudness", not LUFS
Integrated LUFS is undefined under 0.4 s, and most effects are shorter.
Active loudness uses the same K-weighting as LUFS with 10 ms frames, gated
to frames within 20 dB of the loudest. It matches LUFS within 0.5 on
sustained sounds, checked by the selftest.

### 2026-12-17: One build command; WAVs go straight into the Godot project
*(Replaced above: WAVs now go to the project's `out/`.)* There is no separate `out/` folder to sync. You audition exactly the files
the game uses. Reports, pictures and the audition page go in `sfx/build/`
(gitignored) and are regenerated on every build.

### 2026-12-17: Status lives in the manifest, feedback comes from the audition page
`status` and `notes` in `manifest.yaml` replace a separate `review.md`. The
audition page collects verdicts in the browser and produces text to paste
to the agent. The page has no server, so it can't write files itself.

### 2026-12-17: Godot does most of the variation
Render one file for most sounds. Use 3–5 only for sounds that repeat a lot
(steps, digging). Godot's `AudioStreamRandomizer` adds pitch and volume
randomness at playback.

### 2026-12-17: Skills come after the first milestone
Skills will be written from approved recipes and real review rounds, not
guessed in advance. Until then, the docs plus `CLAUDE.md` guide the agent.
See [roadmap.md](roadmap.md).

### 2026-12-17: Synthesize sounds in code
JSON recipes are rendered by our own Python synth (numpy/scipy), not by an
AI audio service. Builds are deterministic, recipes are diffable, tweaks are
parameter changes, and nothing costs money or raises licensing questions.
An AI sound service may be added later only for textures that won't
synthesize well, and then layered under a synth sound.
