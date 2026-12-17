# Projects

> **In short:** each game is a folder in `projects/`. It holds the game's
> sound rules (`project.yaml`), its style (`STYLE.md`), its sound list
> (`manifest.yaml`), its recipes and its finished WAVs (`out/`). The engine
> in `sfx/` is shared and knows nothing about any game.

## A project folder

```
projects/skavo/
  project.yaml     # settings: categories, loudness, lengths, pitch ranges
  STYLE.md         # the game's sound identity, in words (read before any recipe)
  manifest.yaml    # every sound the game needs, with status and review notes
  recipes/         # one <id>.json per sound
  out/             # finished WAVs, copied into the game by hand
```

Reports, pictures and the audition page go in `build/<project>/`. That
folder isn't in git and is rebuilt on every build.

## Settings: defaults + project

A project's settings are [sfx/defaults.yaml](../sfx/defaults.yaml) with
its `project.yaml` on top.

- Any top-level key in `project.yaml` replaces the default (for example `output_dir`).
- `categories` is replaced **as a whole**. If a project defines categories,
  only its categories exist.
- Each category has `loudness`, `max_duration` and an optional
  `pitch_range: [low, high]`.

| Put it in...       | When it's... |
|--------------------|--------------|
| `sfx/defaults.yaml` | True for every game (format, processing, generic categories) |
| `project.yaml`     | Specific to one game (its categories and numbers) |
| `STYLE.md`         | The *why* and the taste: palette, signature, do and don't |

## Choosing a project in commands

Commands that work on sounds take `-p <name>`:

```
python sfx/sfx.py build -p skavo dig_dirt
python sfx/sfx.py audition -p skavo --open
```

While there is only one project, `-p` can be left out.

## Making a new project

```
python sfx/sfx.py new-project <name>
```

This copies [sfx/templates/project/](../sfx/templates/project/). Then:

1. Write `STYLE.md` with the human: identity, palette, categories,
   signature, do and don't. [projects/skavo/STYLE.md](../projects/skavo/STYLE.md)
   is a filled-in example.
2. Put the matching numbers in `project.yaml`.
3. Add the project to the table in the root [README](../README.md).
4. Take two or three sounds through the whole loop before requesting the rest.

## Examples

[sfx/examples/](../sfx/examples/) is a tiny project of its own, using the
default categories. It holds reference recipes, and `demo` and `selftest`
use it. It isn't a game, so don't add game sounds to it.
