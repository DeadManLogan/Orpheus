# Instructions for agents working in this repo

This repo is a generic sound-effect generator for games: JSON recipes →
Python synth → QA → human approval → WAVs. Each game is a project in
`projects/<name>/` (currently only **skavo**). The engine in `sfx/` must
stay game-agnostic: game-specific rules go in the project's `project.yaml`
and `STYLE.md`, never in engine code or `sfx/defaults.yaml`.

## Read first

1. [docs/workflow.md](docs/workflow.md): the loop you follow for every sound.
2. [docs/projects.md](docs/projects.md): how projects and settings work.
3. `projects/<name>/STYLE.md`: the sound rules of the game you're working on. Before any recipe.
4. [docs/recipe-format.md](docs/recipe-format.md): before writing or editing a recipe.
5. [docs/qa.md](docs/qa.md): before judging a build, and to turn feedback into changes.
6. [docs/roadmap.md](docs/roadmap.md): where the work is right now.

[docs/README.md](docs/README.md) maps every doc and has the rules for writing docs.

## Rules

- **Only the human approves.** Set `status: approved` only from their explicit
  feedback. Never approve your own sound, even if QA passes.
- **Recipes are the source of truth.** Never edit, copy in or post-process
  WAVs by hand. Change the recipe and rebuild.
- **No FAIL reaches the human.** Fix every QA FAIL before setting `status: draft`.
- **Check the metrics against the request and STYLE.md.** Passing QA isn't
  enough: if they asked for a "low thud" and `centroid_hz` is 2000, it's wrong.
- **Know which project.** If a request doesn't say, and there's more than
  one project, ask.
- **Keep the history.** Append the human's feedback to the sound's `notes:`
  in the manifest. Don't delete old notes.
- **Small steps.** Change one or two things per review round.
- **Run `selftest` after touching `sfx/tools/`.** Fix it before moving on.
- Use the venv: `.venv/Scripts/python sfx/sfx.py ...` (Windows).
- Don't put WAVs into a game repo. The human copies them from `<project>/out/`.
- **Don't commit.** The human commits by hand. Don't offer to commit either.

## Keep the docs current

The human wants this repo easy to pick up. Whenever something important
about the workflow changes, update the docs **in the same change**:

| You changed... | Update |
|---|---|
| A step of the workflow, a command, a status | [docs/workflow.md](docs/workflow.md), and [README.md](README.md) if users see it |
| Recipe keys, defaults or ranges (`synth.py` SCHEMA) | [docs/recipe-format.md](docs/recipe-format.md) |
| Project layout, settings merging, templates | [docs/projects.md](docs/projects.md) |
| A game's taste or rules (agreed with the human) | that project's `STYLE.md` (and `project.yaml` for numbers) |
| Added a project | the project table in [README.md](README.md) |
| A QA check, metric or threshold | [docs/qa.md](docs/qa.md) |
| Any choice with a reason worth remembering | add an entry to [docs/decisions.md](docs/decisions.md) (newest first, dated) |
| Finished a roadmap step, or found an open question | [docs/roadmap.md](docs/roadmap.md) |
| Added a new doc | the table in [docs/README.md](docs/README.md) |

"Important" means anything a person or agent would need to know to use the
repo correctly next week. Bug fixes that don't change behaviour don't need
docs. Follow the writing rules in [docs/README.md](docs/README.md): an
*In short* box first, tables and examples, plain words.
