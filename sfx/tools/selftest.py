"""Checks the pipeline itself, using sfx/examples/. Run after changing any tool:
    python sfx/sfx.py selftest
Writes only to a temporary folder; no project is touched."""

import tempfile
from pathlib import Path

import numpy as np
import pyloudnorm

from . import dsp, synth
from .project import SFX, Project, ProjectError


def run():
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'  - ' + detail if detail else ''}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        p = Project.load(SFX / "examples", output_dir=tmp / "out", build_dir=tmp / "build")
        sr = p.config["sample_rate"]

        # 1. every example recipe validates and builds without QA failures
        for s in p.sounds():
            recipe, errors = p.load_recipe(s["id"])
            check(f"{s['id']} recipe is valid", not errors, "; ".join(errors))
            try:
                r = p.build(s)
                fails = [c for v in r["variations"] for c in v["checks"] if c["status"] == "FAIL"]
                check(f"{s['id']} builds and passes QA", not fails,
                      "; ".join(f"{c['check']}: {c['detail']}" for c in fails))
                check(f"{s['id']} wrote {s['variations']} file(s)",
                      len(p.existing_outputs(s["id"])) == s["variations"])
            except ProjectError as e:
                check(f"{s['id']} builds", False, str(e))

        # 2. rendering is deterministic (same recipe + seed -> same samples)
        recipe, _ = p.load_recipe("example_impact")
        a, b = synth.render(recipe, sr, 1), synth.render(recipe, sr, 1)
        check("rendering is deterministic", np.array_equal(a, b))
        c = synth.render(recipe, sr, 2)
        check("variations differ from each other", len(a) != len(c) or not np.allclose(a, c))

        # 3. active loudness agrees with real LUFS on a sustained sound
        t = np.arange(sr * 2) / sr
        tone = 0.1 * np.sin(2 * np.pi * 440 * t)
        ref = pyloudnorm.Meter(sr).integrated_loudness(tone)
        ours = dsp.active_loudness(tone, sr)
        check("active loudness ~= integrated LUFS (2 s tone)", abs(ref - ours) < 0.5,
              f"ours {ours:.2f}, pyloudnorm {ref:.2f}")

        # 4. pitch detection finds a known pitch
        from . import qa
        m, _ = qa.analyze(0.5 * np.sign(np.sin(2 * np.pi * 330 * t[: sr // 2])), sr, p.config)
        check("pitch detection (330 Hz square)",
              m["pitch_start_hz"] is not None and abs(m["pitch_start_hz"] - 330) < 5,
              f"got {m['pitch_start_hz']}")

        # 5. validation catches typos
        bad = {"layers": [{"source": "sqare", "freq": 440, "env": {"decai": 0.1}}]}
        errs = synth.validate(bad)
        check("validation catches unknown source and keys",
              any("source" in e for e in errs) and any("decai" in e for e in errs))

        # 6. crackle: valid, deterministic, grainy (noisy), density matters
        def crackle(density):
            return {"seed": 3, "layers": [{"source": "crackle", "density": density,
                                           "env": {"attack": 0.01, "decay": 0.2}}]}
        check("crackle recipe is valid", not synth.validate(crackle(800)))
        check("crackle rejects freq", bool(synth.validate(
            {"layers": [{"source": "crackle", "density": 800, "freq": 100}]})))
        ca, cb = synth.render(crackle(800), sr, 0), synth.render(crackle(800), sr, 0)
        check("crackle is deterministic", np.array_equal(ca, cb))
        sparse = np.count_nonzero(synth.render(crackle(200), sr, 0))
        dense = np.count_nonzero(synth.render(crackle(5000), sr, 0))
        check("crackle density controls grain count", dense > 10 * sparse, f"{sparse} vs {dense}")

        # 7. optional pitch_range in a category warns when a sound is outside it
        cfg = {**p.config, "categories": {"ui": {**p.config["categories"]["ui"],
                                                  "pitch_range": [500, 2500]}}}
        m = {"duration_s": 0.1, "peak_dbfs": -6, "clipped_samples": 0, "dc_offset": 0,
             "loudness": cfg["categories"]["ui"]["loudness"], "leading_silence_ms": 0,
             "trailing_silence_ms": 0, "pitch_start_hz": 3000, "pitch_end_hz": 2000}
        pr = [c for c in qa.check(m, cfg, "ui") if c["check"] == "pitch_range"]
        check("pitch_range warns outside the range", pr and pr[0]["status"] == "WARN")

        # 8. shrinking variations removes stale files
        s = dict(next(x for x in p.sounds() if x["id"] == "example_impact"), variations=1)
        p.build(s)
        names = [f.name for f in p.existing_outputs("example_impact")]
        check("fewer variations removes old files", names == ["example_impact.wav"], str(names))

    failed = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0
