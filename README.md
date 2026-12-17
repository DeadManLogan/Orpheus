# Orpheus

A sound-effect generator for games. An AI agent writes a small JSON
**recipe** for each sound. A Python synth turns it into a WAV and checks it
automatically, then you listen on a web page and approve or reject it.

One engine, many games: each game is a **project** with its own sound rules,
sound list and finished WAVs.

| Project | Game | Style |
|---------|------|-------|
| [skavo](projects/skavo/) | Pixel-art game (Godot) | [STYLE.md](projects/skavo/STYLE.md) |

## Setup (once)

Needs Python 3.11+.

```
python -m venv .venv
.venv/Scripts/python -m pip install -r sfx/requirements.txt     # Windows
# .venv/bin/python -m pip install -r sfx/requirements.txt       # macOS/Linux

.venv/Scripts/python sfx/sfx.py demo                             # hear three example sounds
```

## Request a new sound

Tell the agent, in plain words. Copy this and fill it in:

```
New sound for <project, e.g. skavo>: <short name, e.g. door_open>
When it plays: <the game moment, e.g. "player opens a wooden door">
What it should sound like: <e.g. "short creak, then a soft thump">
Repeats a lot? <yes/no; if yes it gets several variations>
```

The agent picks the category, length and loudness from the project's rules,
builds the sound, checks it, and tells you when it's ready to hear.

## Review sounds

```
.venv/Scripts/python sfx/sfx.py audition -p skavo --open
```

1. Press **play** (or **In game ×6** to hear it the way the game will repeat it).
2. Press **Approve** or **Reject**, and type what's wrong in your own words:
   "too clicky", "lower", "more like a coin". No audio vocabulary needed.
3. Press **Copy feedback** and paste it to the agent.

The agent turns your words into recipe changes and asks you again. Only you
can approve a sound.

## Get the sounds into your game

Finished WAVs are in `projects/<project>/out/`. Copy them into the game
(for Skavo: by hand, into the Godot repo).

## Start a new project

```
.venv/Scripts/python sfx/sfx.py new-project <name>
```

Then fill in that project's `STYLE.md`, or ask the agent to draft it with
you. See [docs/projects.md](docs/projects.md).

## Where things are

| Path | What |
|------|------|
| `projects/<name>/` | One game: its rules, sound list, recipes and finished WAVs |
| [sfx/](sfx/) | The engine, shared by every project |
| [docs/](docs/README.md) | Detailed docs. **Start at [docs/README.md](docs/README.md)**, which tells you which doc answers which question |
| [CLAUDE.md](CLAUDE.md) | Standing instructions for the agent |
