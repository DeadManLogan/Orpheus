"""Recipe -> raw audio. The recipe format is documented in docs/recipe-format.md;
keep that doc and SCHEMA below in sync."""

import numpy as np

from . import dsp

# Allowed keys per object. Anything else is a validation error, so typos in a
# recipe fail loudly instead of being silently ignored.
SCHEMA = {
    "recipe": {"seed", "notes", "layers", "master", "variation"},
    "layer": {"source", "freq", "freq_end", "sweep", "sweep_time", "steps",
              "vibrato", "duty", "duty_end", "color", "env", "gain_db",
              "delay", "filter", "drive", "mute", "density", "density_end"},
    "env": {"attack", "hold", "decay", "sustain", "sustain_time", "release",
            "curve"},
    "filter": {"type", "cutoff", "cutoff_end", "q"},
    "vibrato": {"rate", "depth"},
    "step": {"at", "semitones"},
    "master": {"gain_db", "filter", "drive", "crush", "echo"},
    "crush": {"bits", "rate"},
    "echo": {"delay", "feedback", "mix"},
    "variation": {"pitch", "time"},
}
SOURCES = {"sine", "square", "triangle", "saw", "noise", "crackle"}
FILTER_TYPES = {"lowpass", "highpass", "bandpass"}
NOISE_COLORS = {"white", "pink", "brown"}
MAX_LAYERS = 4

ENV_DEFAULTS = {"attack": 0.002, "hold": 0.0, "decay": 0.1, "sustain": 0.0,
                "sustain_time": 0.0, "release": 0.0, "curve": 2.0}
VARIATION_DEFAULTS = {"pitch": 0.5, "time": 0.05}  # semitones, fraction


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------

def _check_keys(obj, kind, where, errors):
    if not isinstance(obj, dict):
        errors.append(f"{where}: must be an object")
        return False
    for k in obj:
        if k not in SCHEMA[kind]:
            errors.append(f"{where}: unknown key {k!r} (allowed: "
                          f"{', '.join(sorted(SCHEMA[kind]))})")
    return True


def _check_num(obj, key, where, errors, lo=None, hi=None, required=False):
    if key not in obj:
        if required:
            errors.append(f"{where}: missing {key!r}")
        return
    v = obj[key]
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        errors.append(f"{where}.{key}: must be a number, got {v!r}")
        return
    if lo is not None and v < lo:
        errors.append(f"{where}.{key}: {v} is below the minimum {lo}")
    if hi is not None and v > hi:
        errors.append(f"{where}.{key}: {v} is above the maximum {hi}")


def _check_filter(f, where, errors):
    if not _check_keys(f, "filter", where, errors):
        return
    if f.get("type") not in FILTER_TYPES:
        errors.append(f"{where}.type: must be one of {sorted(FILTER_TYPES)}")
    _check_num(f, "cutoff", where, errors, 20, 20000, required=True)
    _check_num(f, "cutoff_end", where, errors, 20, 20000)
    _check_num(f, "q", where, errors, 0.1, 30)


def validate(recipe):
    """Return a list of human-readable problems (empty list = valid)."""
    errors = []
    if not _check_keys(recipe, "recipe", "recipe", errors):
        return errors
    layers = recipe.get("layers")
    if not isinstance(layers, list) or not layers:
        errors.append("recipe.layers: need a list with at least one layer")
        layers = []
    if len(layers) > MAX_LAYERS:
        errors.append(f"recipe.layers: at most {MAX_LAYERS} layers")
    _check_num(recipe, "seed", "recipe", errors, 0)

    for i, layer in enumerate(layers):
        w = f"layers[{i}]"
        if not _check_keys(layer, "layer", w, errors):
            continue
        src = layer.get("source")
        if src not in SOURCES:
            errors.append(f"{w}.source: must be one of {sorted(SOURCES)}")
        if src not in ("noise", "crackle") and "freq" not in layer:
            errors.append(f"{w}: 'freq' is required for source {src!r}")
        if src == "crackle":
            if "density" not in layer:
                errors.append(f"{w}: 'density' (grains per second) is required for crackle")
            for k in ("freq", "freq_end", "color", "duty", "steps", "vibrato"):
                if k in layer:
                    errors.append(f"{w}.{k}: not valid for crackle (use density and filter)")
        elif "density" in layer or "density_end" in layer:
            errors.append(f"{w}: 'density' is only valid for crackle")
        _check_num(layer, "density", w, errors, 1, 40000)
        _check_num(layer, "density_end", w, errors, 1, 40000)
        if src not in ("noise", "crackle") and "color" in layer:
            errors.append(f"{w}.color: only valid for noise")
        if "color" in layer and layer["color"] not in NOISE_COLORS:
            errors.append(f"{w}.color: must be one of {sorted(NOISE_COLORS)}")
        if src == "noise" and "freq" in layer and layer.get("color", "white") != "white":
            errors.append(f"{w}: a noise layer with 'freq' (crunchy 8-bit noise) "
                          "must be white; drop 'color' or 'freq'")
        for k in ("freq", "freq_end"):
            _check_num(layer, k, w, errors, 10, 20000)
        if layer.get("sweep", "exp") not in ("exp", "linear"):
            errors.append(f"{w}.sweep: must be 'exp' or 'linear'")
        _check_num(layer, "sweep_time", w, errors, 0.001, 10)
        for k in ("duty", "duty_end"):
            _check_num(layer, k, w, errors, 0.01, 0.99)
        _check_num(layer, "gain_db", w, errors, -60, 24)
        _check_num(layer, "delay", w, errors, 0, 10)
        _check_num(layer, "drive", w, errors, 0, 20)
        env = layer.get("env", {})
        if _check_keys(env, "env", f"{w}.env", errors):
            for k in ("attack", "hold", "decay", "sustain_time", "release"):
                _check_num(env, k, f"{w}.env", errors, 0, 10)
            _check_num(env, "sustain", f"{w}.env", errors, 0, 1)
            _check_num(env, "curve", f"{w}.env", errors, 0.2, 8)
        if "filter" in layer:
            _check_filter(layer["filter"], f"{w}.filter", errors)
        if "vibrato" in layer and _check_keys(layer["vibrato"], "vibrato", f"{w}.vibrato", errors):
            _check_num(layer["vibrato"], "rate", f"{w}.vibrato", errors, 0.1, 50, required=True)
            _check_num(layer["vibrato"], "depth", f"{w}.vibrato", errors, 0, 12, required=True)
        steps = layer.get("steps", [])
        if not isinstance(steps, list):
            errors.append(f"{w}.steps: must be a list")
            steps = []
        for j, st in enumerate(steps):
            sw = f"{w}.steps[{j}]"
            if _check_keys(st, "step", sw, errors):
                _check_num(st, "at", sw, errors, 0, 10, required=True)
                _check_num(st, "semitones", sw, errors, -48, 48, required=True)

    master = recipe.get("master", {})
    if _check_keys(master, "master", "master", errors):
        _check_num(master, "gain_db", "master", errors, -60, 24)
        _check_num(master, "drive", "master", errors, 0, 20)
        if "filter" in master:
            _check_filter(master["filter"], "master.filter", errors)
        if "crush" in master and _check_keys(master["crush"], "crush", "master.crush", errors):
            _check_num(master["crush"], "bits", "master.crush", errors, 1, 16)
            _check_num(master["crush"], "rate", "master.crush", errors, 500, 44100)
        if "echo" in master and _check_keys(master["echo"], "echo", "master.echo", errors):
            _check_num(master["echo"], "delay", "master.echo", errors, 0.005, 1, required=True)
            _check_num(master["echo"], "feedback", "master.echo", errors, 0, 0.9)
            _check_num(master["echo"], "mix", "master.echo", errors, 0, 1)

    var = recipe.get("variation", {})
    if _check_keys(var, "variation", "variation", errors):
        _check_num(var, "pitch", "variation", errors, 0, 12)
        _check_num(var, "time", "variation", errors, 0, 0.5)
    return errors


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def _env_curve(env, sr, tscale):
    e = {**ENV_DEFAULTS, **env}
    a, h, d = e["attack"] * tscale, e["hold"] * tscale, e["decay"] * tscale
    st, r = e["sustain_time"] * tscale, e["release"] * tscale
    s, c = e["sustain"], e["curve"]

    def seg(seconds):
        return max(0, int(round(seconds * sr)))

    parts = []
    na = seg(a)
    if na:
        parts.append(np.linspace(0.0, 1.0, na, endpoint=False))
    parts.append(np.ones(seg(h)))
    nd = seg(d)
    if nd:
        x = np.linspace(0.0, 1.0, nd, endpoint=False)
        parts.append(s + (1.0 - s) * (1.0 - x) ** c)
    parts.append(np.full(seg(st), s))
    nr = seg(r)
    if nr and s > 0:
        x = np.linspace(0.0, 1.0, nr, endpoint=False)
        parts.append(s * (1.0 - x) ** c)
    out = np.concatenate(parts) if parts else np.zeros(0)
    return out if len(out) else np.zeros(1)


def _freq_curve(layer, n, sr, pitch_mult, tscale):
    t = np.arange(n) / sr
    f0 = layer["freq"] * pitch_mult
    f = np.full(n, f0)
    if "freq_end" in layer:
        f1 = layer["freq_end"] * pitch_mult
        # default: sweep across the whole layer
        T = layer["sweep_time"] * tscale if "sweep_time" in layer else n / sr
        x = np.clip(t / max(T, 1e-9), 0.0, 1.0)
        if layer.get("sweep", "exp") == "exp":
            f = f0 * (f1 / f0) ** x
        else:
            f = f0 + (f1 - f0) * x
    # steps are absolute offsets from the base curve: the latest one wins
    offset = np.zeros(n)
    for st in sorted(layer.get("steps", []), key=lambda s: s["at"]):
        offset[t >= st["at"] * tscale] = st["semitones"]
    f = f * 2.0 ** (offset / 12.0)
    if "vibrato" in layer:
        v = layer["vibrato"]
        f = f * 2.0 ** (v["depth"] * np.sin(2 * np.pi * v["rate"] * t) / 12.0)
    return np.clip(f, 1.0, 0.49 * sr)


def _noise(color, n, rng):
    w = rng.uniform(-1.0, 1.0, n)
    if color == "white":
        return w
    spec = np.fft.rfft(w)
    k = np.arange(len(spec))
    k[0] = 1
    spec = spec / (np.sqrt(k) if color == "pink" else k)
    y = np.fft.irfft(spec, n)
    return y / (np.max(np.abs(y)) + 1e-12)


def _crackle(density, density_end, n, sr, rng):
    """Sparse random impulses: the grains of soil, gravel, a scratch.
    Density (grains per second) can slide linearly to density_end. Grain
    sizes follow a skewed distribution (many small, few big), which sounds
    more natural than equal grains. Scaled to the same RMS as white noise so
    gain_db compares fairly between crackle and noise layers."""
    d = np.linspace(density, density_end if density_end else density, n)
    hits = rng.random(n) < np.clip(d / sr, 0.0, 1.0)
    amp = rng.uniform(-1.0, 1.0, n) ** 3
    wave = np.where(hits, amp, 0.0)
    rms = np.sqrt(np.mean(wave ** 2))
    return wave * (1 / np.sqrt(3) / rms) if rms > 0 else wave


def _render_layer(layer, sr, rng, pitch_mult, tscale):
    env = _env_curve(layer.get("env", {}), sr, tscale)
    n = len(env)
    src = layer["source"]

    if src == "crackle":
        wave = _crackle(layer["density"], layer.get("density_end"), n, sr, rng)
    elif src == "noise" and "freq" not in layer:
        wave = _noise(layer.get("color", "white"), n, rng)
    else:
        f = _freq_curve(layer, n, sr, pitch_mult, tscale)
        phase = np.cumsum(f) / sr
        frac = phase % 1.0
        if src == "sine":
            wave = np.sin(2 * np.pi * phase)
        elif src == "square":
            d0 = layer.get("duty", 0.5)
            duty = np.linspace(d0, layer.get("duty_end", d0), n)
            # subtract the duty-cycle DC so narrow pulses are zero-centred
            # (otherwise DC removal later smears the attack)
            wave = np.where(frac < duty, 1.0, -1.0) - (2.0 * duty - 1.0)
        elif src == "triangle":
            wave = 4.0 * np.abs(frac - 0.5) - 1.0
        elif src == "saw":
            wave = 2.0 * frac - 1.0
        else:  # noise with freq: sample-and-hold "8-bit" noise
            idx = np.floor(phase).astype(np.int64)
            wave = rng.uniform(-1.0, 1.0, idx[-1] + 2)[idx]

    if "filter" in layer:
        flt = layer["filter"]
        wave = dsp.filter_sweep(wave, flt["type"], flt["cutoff"],
                                flt.get("cutoff_end"), flt.get("q", 0.707), sr)
    if layer.get("drive"):
        k = layer["drive"]
        wave = np.tanh(wave * (1 + k)) / np.tanh(1 + k)

    out = wave * env * dsp.db_to_lin(layer.get("gain_db", 0.0))
    pad = int(round(layer.get("delay", 0.0) * tscale * sr))
    return np.concatenate([np.zeros(pad), out])


def _master(x, master, sr):
    if "filter" in master:
        f = master["filter"]
        x = dsp.filter_sweep(x, f["type"], f["cutoff"], f.get("cutoff_end"),
                             f.get("q", 0.707), sr)
    if master.get("drive"):
        k = master["drive"]
        peak = np.max(np.abs(x)) + 1e-12
        x = np.tanh(x / peak * (1 + k)) / np.tanh(1 + k) * peak
    if "crush" in master:
        c = master["crush"]
        if "rate" in c:
            hold = max(1, int(round(sr / c["rate"])))
            x = np.repeat(x[::hold], hold)[: len(x)]
        if "bits" in c:
            peak = np.max(np.abs(x)) + 1e-12
            levels = 2 ** (c["bits"] - 1)
            x = np.round(x / peak * levels) / levels * peak
    if "echo" in master:
        e = master["echo"]
        d = int(round(e["delay"] * sr))
        fb = e.get("feedback", 0.3)
        mix = e.get("mix", 0.3)
        repeats = 1 if fb <= 0 else min(20, int(np.ceil(np.log(0.01) / np.log(fb))))
        y = np.concatenate([x, np.zeros(d * repeats)])
        wet = np.zeros_like(y)
        for r in range(1, repeats + 1):
            wet[d * r: d * r + len(x)] += x * fb ** (r - 1)
        x = y + mix * wet
    return x * dsp.db_to_lin(master.get("gain_db", 0.0))


def render(recipe, sr, variation=0):
    """Render one variation. Variation 0 is the recipe exactly as written;
    1, 2, ... get small seeded pitch/timing jitter (recipe['variation'])."""
    seed = int(recipe.get("seed", 1))
    rng = np.random.default_rng(seed * 1000 + variation)
    pitch_mult, tscale = 1.0, 1.0
    if variation > 0:
        var = {**VARIATION_DEFAULTS, **recipe.get("variation", {})}
        pitch_mult = 2.0 ** (rng.uniform(-var["pitch"], var["pitch"]) / 12.0)
        tscale = 1.0 + rng.uniform(-var["time"], var["time"])

    rendered = [
        _render_layer(layer, sr, rng, pitch_mult, tscale)
        for layer in recipe["layers"] if not layer.get("mute")
    ]
    if not rendered:
        return np.zeros(int(0.01 * sr))
    n = max(len(r) for r in rendered)
    mix = np.zeros(n)
    for r in rendered:
        mix[: len(r)] += r
    return _master(mix, recipe.get("master", {}), sr)
