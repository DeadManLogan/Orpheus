# Roadmap

> **In short:** we're building the sound workflow in six steps, using Skavo
> as the first project. Steps 1 and 2 are done. Step 3 is under way: the
> first sound (`dig_soil`) is waiting for review.

| # | Step | Status |
|---|------|--------|
| 1 | **Tooling**: renderer, processing, QA with metrics, audition page, docs, multi-project layout | ✅ done (2026-12-17) |
| 2 | **Draft STYLE.md** for Skavo: palette, categories, signature, dig family | ✅ draft (2026-12-17), a few [open questions](../projects/skavo/STYLE.md#open-questions) left |
| 3 | **Milestone**: `dig_soil`, one UI click and one find/reward for Skavo, all the way into the game. Write `docs/godot.md` (importing WAVs, `AudioStreamRandomizer`, buses) | 🔄 `dig_soil` v7 waiting for review (v2, v3 rejected; v4 too crunchy; v5 → more refined, light-to-deep; v6 → a bit lighter) |
| 4 | **Lock it down**: freeze the recipe format and set Skavo's `project.yaml` numbers from the approved sounds | ⬜ |
| 5 | **Write the skill**: one `sfx` skill (how to work + cookbook from approved recipes + feedback-to-change guide from real reviews). It must be game-agnostic and read the project's STYLE.md for taste | ⬜ |
| 6 | **Full manifest** for Skavo: every sound the game needs | ⬜ |

## Open questions

- Skavo game details: see the questions at the end of
  [Skavo's STYLE.md](../projects/skavo/STYLE.md#open-questions).
- Any looping sounds (ambience, hums)? The renderer has no loop support
  yet. Add it when the first one is needed.
- Should QA check that musical sounds stay on the project's scale? Possible
  once STYLE.md settles; for now the agent checks by hand with the note table.
