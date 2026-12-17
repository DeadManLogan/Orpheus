# The sound workflow

> **In short:** every sound goes *request → recipe → build → automatic QA →
> you listen → approve or reject*. The agent writes recipes and fixes QA
> problems; you are the only one who can approve. Finished WAVs land in
> `projects/<project>/out/`, ready to copy into the game.

Paths below use `<p>` for the project folder, e.g. `projects/skavo`.
Projects are explained in [projects.md](projects.md).

## The loop

```
 you                         agent                              tools
 ───                         ─────                              ─────
 1. request a sound  ──►  2. add it to <p>/manifest.yaml
                          3. write <p>/recipes/<id>.json
                          4. sfx.py build -p <name> <id>  ──►  render → process → QA
                          5. read report.md + picture     ◄──  report + picture + audition page
                             fix FAIL/WARN, rebuild
                          6. set status: draft
 7. open audition page,
    approve / reject,
    "Copy feedback",
    paste to agent   ──►  8. record notes, set status,
                             tweak rejected recipes, go to 4
```

## Status of a sound

Kept in `status:` in `<p>/manifest.yaml`.

| Status      | Means                                      | Who sets it |
|-------------|--------------------------------------------|-------------|
| `requested` | In the manifest, no listenable sound yet   | agent       |
| `draft`     | Built, passes QA, waiting for your ears    | agent       |
| `rejected`  | You listened and want changes              | agent, from your feedback |
| `approved`  | You listened and it's done                 | agent, **only** from your feedback |

An approved sound is never rebuilt by a plain `build`. If its recipe has to
change, it goes back to `draft` and gets listened to again.

## Step by step

### 1. Request (you)
Tell the agent which project and what the sound is for. The template is in
the [README](../README.md#request-a-new-sound). Event and description in
plain words are enough; the agent picks the category and length.

### 2. Manifest entry (agent)
Add an entry to `<p>/manifest.yaml` with `status: requested`. Field
reference is at the top of that file. Pick the category from
`<p>/project.yaml`.

### 3. Recipe (agent)
Read `<p>/STYLE.md` first: it says which sources, notes and textures this
game uses. Then write `<p>/recipes/<id>.json`, starting from the closest
approved recipe in the project, or from
[sfx/examples/recipes/](../sfx/examples/recipes/). Format:
[recipe-format.md](recipe-format.md).

### 4. Build (agent)
```
python sfx/sfx.py build -p <name> <id>
```
This renders every variation, then trims silence, adds tiny fades, sets
loudness to the category target and keeps peaks under the ceiling, then
measures the result. The WAVs land in `<p>/out/`.

### 5. Automatic QA (agent)
Read `build/<name>/<id>/report.md` and the picture next to it.
- **FAIL** must be fixed before you hear the sound.
- **WARN** should be fixed or explained.
- Check that the numbers match the request ("low thud" means a centroid in
  the low hundreds of Hz; "rising" means a positive pitch change) and the
  project's STYLE.md (its notes, its palette).

How to read all of this: [qa.md](qa.md).

### 6. Hand over (agent)
Set `status: draft` and tell you it's ready.

### 7. Listen (you)
```
python sfx/sfx.py audition -p <name> --open
```
For each sound press **Approve** or **Reject** and say what's wrong in your
own words. Then press **Copy feedback** and paste the text to the agent.
Your verdicts are kept in the browser until you copy them.

### 8. Act on feedback (agent)
For each line of feedback:
- Add your words to the sound's `notes:` (never delete old notes).
- **APPROVE**: set `status: approved`.
- **REJECT**: set `status: rejected`, change the recipe, rebuild, check QA,
  set `status: draft` again.

Change one or two things per round, so you can hear what each change did.

## Commands

| Command                                         | What it does |
|-------------------------------------------------|--------------|
| `python sfx/sfx.py projects`                    | List projects |
| `python sfx/sfx.py new-project <name>`          | Create a project from the template |
| `python sfx/sfx.py list -p <name>`              | All sounds with status and QA result |
| `python sfx/sfx.py check -p <name> [id ...]`    | Validate recipes without rendering |
| `python sfx/sfx.py build -p <name> [id ...]`    | Build the given sounds, or all unapproved ones with a recipe |
| `python sfx/sfx.py build -p <name> <id> --all`  | `--all` also includes approved sounds |
| `python sfx/sfx.py audition -p <name> --open`   | Regenerate and open the listening page |
| `python sfx/sfx.py demo`                        | Build and play the example sounds (no project touched) |
| `python sfx/sfx.py selftest`                    | Check the tools still work after changing them |

`-p` can be left out while there is only one project. Use the venv's
Python: `.venv/Scripts/python` on Windows, `.venv/bin/python` elsewhere.
`build` and `check` exit with code 1 if anything failed.

## Where files live

| Path                         | What                                       | In git? |
|------------------------------|--------------------------------------------|---------|
| `<p>/manifest.yaml`          | Every sound the game needs, with status    | yes |
| `<p>/recipes/<id>.json`      | How each sound is made (source of truth)   | yes |
| `<p>/project.yaml`           | The game's categories, loudness, lengths   | yes |
| `<p>/STYLE.md`               | The game's sound identity                  | yes |
| `<p>/out/<id>.wav`           | Finished sounds, copied into the game      | yes |
| `sfx/defaults.yaml`          | Settings shared by every project           | yes |
| `sfx/examples/`              | Example recipes + selftest fixtures        | yes |
| `sfx/tools/`, `sfx/sfx.py`   | The engine                                 | yes |
| `build/<name>/`              | Reports, pictures, audition page           | no (regenerated) |

WAVs are never edited by hand. To change a sound, change its recipe and rebuild.
