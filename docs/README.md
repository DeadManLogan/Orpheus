# How to use these docs

**In short:** find your question in the table below and read only that doc.
Every doc starts with an *In short* box, so you can stop after three lines
if that's all you need.

## I want to...

| I want to...                                   | Read                                       |
|------------------------------------------------|--------------------------------------------|
| Ask for a new sound                            | [../README.md](../README.md#request-a-new-sound) |
| Review sounds and give feedback                | [../README.md](../README.md#review-sounds) |
| Understand the whole loop, step by step        | [workflow.md](workflow.md)                 |
| Understand projects, or start a new one        | [projects.md](projects.md)                 |
| Know a game's sound style                      | `projects/<name>/STYLE.md`, e.g. [Skavo](../projects/skavo/STYLE.md) |
| Write or tweak a recipe                        | [recipe-format.md](recipe-format.md)       |
| Understand a QA report or picture              | [qa.md](qa.md)                             |
| Know *why* something is done this way          | [decisions.md](decisions.md)               |
| See what's done and what's next                | [roadmap.md](roadmap.md)                   |
| Change a game's loudness, length or pitch rules | `projects/<name>/project.yaml` (comments inside) |
| Change settings for every project              | [../sfx/defaults.yaml](../sfx/defaults.yaml) |

## Reading order

- **New here (human):** [README](../README.md) → [workflow.md](workflow.md). That's enough to work.
- **Agent:** [CLAUDE.md](../CLAUDE.md) → [workflow.md](workflow.md) →
  [projects.md](projects.md) → [recipe-format.md](recipe-format.md) → [qa.md](qa.md).
  Then the `STYLE.md` of the project you're working on. Check
  [roadmap.md](roadmap.md) for where we are.

## Rules for writing docs

Keep these, so the docs stay easy to read as they grow:

1. **One topic per doc.** If a doc covers two things, split it.
2. **Start with an *In short* box:** 1–3 lines that answer the main question.
3. **Tables and examples over paragraphs.** Show a real snippet rather than describe it.
4. **Plain words.** Explain any audio term the first time it appears in a doc.
5. **Update docs in the same change as the code.** A doc that disagrees with the code is worse than no doc.
6. **Decisions go in [decisions.md](decisions.md)** with a date and the reason, not scattered around the docs.
7. **Add new docs to the table above,** or nobody will find them.
