"""Loads a project (settings + manifest + recipes) and runs the build for one
sound: render -> process -> write WAVs -> QA report + picture.

A project is a folder with a project.yaml, e.g. projects/skavo/. Its settings
are sfx/defaults.yaml with the project's project.yaml on top (top-level keys
replace the default ones; `categories` is replaced as a whole)."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import yaml

from . import process, qa, synth

REPO = Path(__file__).resolve().parents[2]
SFX = REPO / "sfx"
PROJECTS = REPO / "projects"
STATUSES = ("requested", "draft", "rejected", "approved")
SUBTYPES = {16: "PCM_16", 24: "PCM_24"}


class ProjectError(Exception):
    pass


def list_projects():
    if not PROJECTS.exists():
        return []
    return sorted(p.name for p in PROJECTS.iterdir() if (p / "project.yaml").exists())


def resolve_project_dir(name=None):
    """Project folder from a name. With no name, the only project there is."""
    names = list_projects()
    if name:
        if name not in names:
            raise ProjectError(f"no project {name!r}. Projects: {', '.join(names) or 'none'}"
                               " (create one with: sfx.py new-project <name>)")
        return PROJECTS / name
    if len(names) == 1:
        return PROJECTS / names[0]
    if not names:
        raise ProjectError("no projects yet. Create one with: sfx.py new-project <name>")
    raise ProjectError(f"several projects ({', '.join(names)}): pick one with -p <name>")


def load_settings(project_dir):
    defaults = yaml.safe_load((SFX / "defaults.yaml").read_text(encoding="utf-8"))
    own = yaml.safe_load((Path(project_dir) / "project.yaml").read_text(encoding="utf-8")) or {}
    return {**defaults, **own}


@dataclass
class Project:
    name: str
    root: Path
    config: dict
    manifest_path: Path
    recipes_dir: Path
    output_dir: Path
    build_dir: Path

    @classmethod
    def load(cls, project_dir, output_dir=None, build_dir=None):
        root = Path(project_dir)
        cfg = load_settings(root)
        name = cfg.get("name") or root.name
        return cls(
            name=name,
            root=root,
            config=cfg,
            manifest_path=root / "manifest.yaml",
            recipes_dir=root / "recipes",
            output_dir=Path(output_dir or root / cfg.get("output_dir", "out")),
            build_dir=Path(build_dir or REPO / "build" / root.name),
        )

    # ---- manifest -------------------------------------------------------

    def sounds(self):
        data = yaml.safe_load(self.manifest_path.read_text(encoding="utf-8")) or {}
        sounds = data.get("sounds") or []
        problems, seen = [], set()
        for i, s in enumerate(sounds):
            where = f"manifest sounds[{i}] ({s.get('id', '?')})"
            for key in ("id", "category", "event", "description"):
                if not s.get(key):
                    problems.append(f"{where}: missing {key!r}")
            if s.get("id") in seen:
                problems.append(f"{where}: duplicate id")
            seen.add(s.get("id"))
            if s.get("id") and not re.fullmatch(r"[a-z0-9_]+", s["id"]):
                problems.append(f"{where}: id must be lowercase letters, digits, underscores")
            if s.get("category") not in self.config["categories"]:
                problems.append(f"{where}: category must be one of "
                                f"{list(self.config['categories'])}")
            if s.get("status", "requested") not in STATUSES:
                problems.append(f"{where}: status must be one of {list(STATUSES)}")
            s.setdefault("status", "requested")
            s.setdefault("variations", 1)
            s.setdefault("notes", [])
        if problems:
            raise ProjectError("\n".join(problems))
        return sounds

    def sound(self, sound_id):
        for s in self.sounds():
            if s["id"] == sound_id:
                return s
        raise ProjectError(f"no sound {sound_id!r} in {self.manifest_path.name}")

    # ---- recipes --------------------------------------------------------

    def recipe_path(self, sound_id):
        return self.recipes_dir / f"{sound_id}.json"

    def load_recipe(self, sound_id):
        p = self.recipe_path(sound_id)
        if not p.exists():
            return None, [f"no recipe yet ({p.relative_to(REPO) if p.is_relative_to(REPO) else p})"]
        try:
            recipe = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            return None, [f"{p.name}: invalid JSON: {e}"]
        return recipe, synth.validate(recipe)

    # ---- outputs --------------------------------------------------------

    def output_files(self, sound):
        n = int(sound["variations"])
        if n == 1:
            return [self.output_dir / f"{sound['id']}.wav"]
        return [self.output_dir / f"{sound['id']}_{i}.wav" for i in range(1, n + 1)]

    def existing_outputs(self, sound_id):
        pat = re.compile(rf"^{re.escape(sound_id)}(_\d+)?\.wav$")
        if not self.output_dir.exists():
            return []
        return sorted(p for p in self.output_dir.iterdir() if pat.match(p.name))

    def report_path(self, sound_id):
        return self.build_dir / sound_id / "report.json"

    def load_report(self, sound_id):
        p = self.report_path(sound_id)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    # ---- build ----------------------------------------------------------

    def build(self, sound):
        """Render, process and QA one sound. Returns the report dict."""
        recipe, errors = self.load_recipe(sound["id"])
        if errors:
            raise ProjectError("\n".join(f"{sound['id']}: {e}" for e in errors))
        cfg = self.config
        sr = cfg["sample_rate"]
        target = cfg["categories"][sound["category"]]["loudness"]
        files = self.output_files(sound)

        self.output_dir.mkdir(parents=True, exist_ok=True)
        before = {p.name: _hash(p) for p in self.existing_outputs(sound["id"])}
        # remove variation files that will no longer exist (and their Godot
        # .import sidecars); files that get rewritten keep their .import so
        # Godot keeps the same resource UID
        keep = {f.name for f in files}
        for p in self.existing_outputs(sound["id"]):
            if p.name not in keep:
                p.unlink()
                imp = p.with_name(p.name + ".import")
                if imp.exists():
                    imp.unlink()

        sound_build = self.build_dir / sound["id"]
        sound_build.mkdir(parents=True, exist_ok=True)
        for old in sound_build.glob("*.png"):
            old.unlink()

        variations = []
        for i, path in enumerate(files):
            raw = synth.render(recipe, sr, variation=i)
            audio, pinfo = process.process(raw, sr, cfg, target)
            sf.write(path, audio.astype(np.float32), sr, subtype=SUBTYPES[cfg["bit_depth"]])
            # measure what was actually written (after 16-bit quantization)
            written, _ = sf.read(path, dtype="float64")
            metrics, pitch = qa.analyze(written, sr, cfg)
            checks = qa.check(metrics, cfg, sound["category"],
                              sound.get("max_duration"), pinfo)
            png = None
            if i == 0:
                png = sound_build / f"{path.stem}.png"
                qa.plot(written, sr, pitch, png,
                        f"{path.name}  |  {metrics['duration_s']}s  "
                        f"loudness {metrics['loudness']}  centroid {metrics['centroid_hz']} Hz")
            variations.append({
                "file": path.name,
                "path": str(path),
                "hash": _hash(path),
                "image": str(png) if png else None,
                "metrics": metrics,
                "process": pinfo,
                "checks": checks,
            })

        statuses = [c["status"] for v in variations for c in v["checks"]]
        report = {
            "id": sound["id"],
            "category": sound["category"],
            "status_in_manifest": sound["status"],
            "result": "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS"),
            "changed": before != {v["file"]: v["hash"] for v in variations},
            "variations": variations,
        }
        self.report_path(sound["id"]).write_text(json.dumps(report, indent=2), encoding="utf-8")
        (sound_build / "report.md").write_text(report_markdown(report, sound), encoding="utf-8")
        return report


def _hash(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()[:10]


def report_markdown(report, sound):
    """Compact, readable report: the file an agent reads after a build."""
    lines = [f"# {report['id']}  ({report['category']}) - {report['result']}", "",
             f"Event: {sound['event']}  ",
             f"Description: {sound['description']}", ""]
    first = report["variations"][0]["metrics"]
    keys = ["duration_s", "loudness", "peak_dbfs", "attack_ms", "decay_ms",
            "centroid_hz", "noisiness", "pitch_start_hz", "pitch_end_hz",
            "pitch_change_semitones", "pitched_pct"]
    lines.append("| metric | " + " | ".join(v["file"] for v in report["variations"]) + " |")
    lines.append("|---|" + "---|" * len(report["variations"]))
    for k in keys:
        lines.append(f"| {k} | " + " | ".join(str(v["metrics"][k]) for v in report["variations"]) + " |")
    lines.append("| band_energy_pct | " + " | ".join(
        " ".join(f"{b}:{p}" for b, p in v["metrics"]["band_energy_pct"].items())
        for v in report["variations"]) + " |")
    lines.append("")
    problems = [(v["file"], c) for v in report["variations"] for c in v["checks"] if c["status"] != "PASS"]
    if problems:
        lines.append("## Problems")
        for f, c in problems:
            lines.append(f"- {c['status']} {f} {c['check']}: {c['detail']}")
    else:
        lines.append("All checks passed.")
    if first.get("lufs_integrated") is not None:
        lines += ["", f"Integrated LUFS (info only): {first['lufs_integrated']}"]
    img = report["variations"][0]["image"]
    if img:
        lines += ["", f"Picture: {Path(img).name}"]
    return "\n".join(lines) + "\n"
