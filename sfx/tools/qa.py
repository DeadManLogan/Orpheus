"""Measure a rendered sound, check it against config, draw its picture.

Every metric here is explained in docs/qa.md (what it means and which review
words it maps to). Keep the two in sync."""

import numpy as np
import pyloudnorm

from . import dsp

BANDS = [("low", 0, 250), ("mid", 250, 2000), ("high", 2000, 6000), ("air", 6000, None)]


def _stft_frames(x, sr, n_fft=512, hop=128):
    if len(x) < n_fft:
        x = np.pad(x, (0, n_fft - len(x)))
    n = 1 + (len(x) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    frames = x[idx] * np.hanning(n_fft)[None, :]
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    return power, freqs, hop


def _pitch_track(x, sr, fmax=4000.0):
    """Autocorrelation pitch per frame. Returns (times, hz or nan, gate).
    Window size adapts to the sound's length: short sounds need short windows
    to see a sweep; long windows are needed to see low pitches. The lowest
    detectable pitch is the one whose period fits twice into the window."""
    dur = len(x) / sr
    if dur < 0.15:
        frame, hop = 512, 64      # lowest pitch ~170 Hz
    elif dur < 0.5:
        frame, hop = 1024, 128    # ~86 Hz
    else:
        frame, hop = 2048, 256    # ~43 Hz
    fmin = 2.0 * sr / frame
    if len(x) < frame:
        x = np.pad(x, (0, frame - len(x)))
    n = 1 + (len(x) - frame) // hop
    energies = np.array([np.sum(x[i * hop: i * hop + frame] ** 2) for i in range(n)])
    gate = energies >= energies.max() * 0.01  # within 20 dB of the loudest frame
    lo, hi = int(sr / fmax), int(sr / fmin)
    out = np.full(n, np.nan)
    for i in np.nonzero(gate)[0]:
        f = x[i * hop: i * hop + frame]
        f = f - f.mean()
        ac = np.correlate(f, f, mode="full")[frame - 1:]
        if ac[0] <= 0:
            continue
        # normalize each lag by the energy of the two overlapping parts, so
        # long lags (low pitches) and decaying sounds aren't penalized
        c = np.cumsum(f ** 2)
        lags = np.arange(frame)
        e_head = c[frame - 1 - lags]                 # f[:frame-L]
        e_tail = c[-1] - np.concatenate([[0.0], c[:-1]])[lags]  # f[L:]
        ac = ac / np.sqrt(np.maximum(e_head * e_tail, 1e-20))
        seg = ac[lo:min(hi, frame - 1)]
        if len(seg) < 3:
            continue
        best = seg.max()
        if best < 0.6:  # not periodic enough: noise / unpitched
            continue
        # first local peak close to the best one avoids octave-down errors
        for j in range(1, len(seg) - 1):
            if seg[j] >= 0.9 * best and seg[j] >= seg[j - 1] and seg[j] >= seg[j + 1]:
                a, b, c = seg[j - 1], seg[j], seg[j + 1]
                shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) else 0.0
                out[i] = sr / (lo + j + shift)
                break
    times = (np.arange(n) * hop + frame / 2) / sr
    return times, out, gate


def analyze(x, sr, cfg):
    x = np.asarray(x, dtype=np.float64)
    m = {}
    m["duration_s"] = round(len(x) / sr, 4)
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    m["peak_dbfs"] = round(float(dsp.lin_to_db(peak)), 2)
    m["clipped_samples"] = int(np.sum(np.abs(x) >= 0.9999))
    m["dc_offset"] = round(float(np.mean(x)), 5) if len(x) else 0.0

    thr = dsp.db_to_lin(cfg["silence_threshold_db"]) * (peak or 1.0)
    loud = np.nonzero(np.abs(x) > thr)[0]
    m["leading_silence_ms"] = round(loud[0] / sr * 1000, 1) if len(loud) else None
    m["trailing_silence_ms"] = round((len(x) - loud[-1] - 1) / sr * 1000, 1) if len(loud) else None

    m["loudness"] = round(dsp.active_loudness(x, sr), 2)
    if len(x) >= int(0.4 * sr):
        try:
            v = pyloudnorm.Meter(sr).integrated_loudness(x)
            m["lufs_integrated"] = round(float(v), 2) if np.isfinite(v) else None
        except Exception:
            m["lufs_integrated"] = None
    else:
        m["lufs_integrated"] = None  # undefined below 0.4 s

    # Envelope shape
    env = dsp.envelope(x, sr)
    ep = env.max() or 1.0
    i_peak = int(np.argmax(env))
    above10 = np.nonzero(env >= 0.1 * ep)[0]
    above90 = np.nonzero(env >= 0.9 * ep)[0]
    m["attack_ms"] = round((above90[0] - above10[0]) / sr * 1000, 1) if len(above10) else None
    above_m20 = np.nonzero(env >= 0.1 * ep)[0]
    m["decay_ms"] = round((above_m20[-1] - i_peak) / sr * 1000, 1) if len(above_m20) else None
    m["peak_at_ms"] = round(i_peak / sr * 1000, 1)

    # Spectrum
    power, freqs, _ = _stft_frames(x, sr)
    frame_energy = power.sum(axis=1)
    w = frame_energy / (frame_energy.sum() or 1.0)
    centroids = (power * freqs[None, :]).sum(axis=1) / np.maximum(frame_energy, 1e-20)
    m["centroid_hz"] = int(round(float(np.sum(w * centroids))))
    # Spectral flatness, measured only up to where 95% of the energy is
    # (min 1 kHz). Over the full spectrum, a lowpassed noise reads as "tonal"
    # just because its empty highs drag the geometric mean down.
    total_spec = power.sum(axis=0)
    cum = np.cumsum(total_spec) / (total_spec.sum() or 1.0)
    top = max(int(np.searchsorted(cum, 0.95)) + 1, int(np.searchsorted(freqs, 1000.0)))
    band = power[:, 1:top]
    flat = np.exp(np.mean(np.log(band + 1e-20), axis=1)) / (np.mean(band, axis=1) + 1e-20)
    m["noisiness"] = round(float(np.sum(w * flat)), 3)
    total = power.sum() or 1.0
    bands = {}
    for name, lo, hi in BANDS:
        sel = (freqs >= lo) & ((freqs < hi) if hi else True)
        bands[name] = round(float(power[:, sel].sum() / total * 100), 1)
    m["band_energy_pct"] = bands

    # Pitch
    t, hz, gate = _pitch_track(x, sr)
    voiced = hz[~np.isnan(hz)]
    m["pitched_pct"] = round(float(len(voiced) / max(gate.sum(), 1) * 100), 0)
    if len(voiced) >= 2 and m["pitched_pct"] >= 30:
        k = min(3, len(voiced))
        start, end = float(np.median(voiced[:k])), float(np.median(voiced[-k:]))
        m["pitch_start_hz"] = int(round(start))
        m["pitch_end_hz"] = int(round(end))
        m["pitch_change_semitones"] = round(12 * np.log2(end / start), 1)
    else:
        m["pitch_start_hz"] = m["pitch_end_hz"] = m["pitch_change_semitones"] = None
    return m, (t, hz)


def check(m, cfg, category, max_duration=None, process_info=None):
    """Compare metrics against config. Returns a list of
    {"check", "status": PASS|WARN|FAIL, "detail"}."""
    cat = cfg["categories"][category]
    out = []

    def add(name, ok, detail, level="FAIL"):
        out.append({"check": name, "status": "PASS" if ok else level, "detail": detail})

    limit = max_duration or cat["max_duration"]
    add("duration", m["duration_s"] <= limit, f"{m['duration_s']} s (max {limit} s)")
    ceil = cfg["peak_ceiling_dbfs"]
    add("peak", m["peak_dbfs"] <= ceil + 0.05, f"{m['peak_dbfs']} dBFS (max {ceil})")
    add("clipping", m["clipped_samples"] == 0, f"{m['clipped_samples']} clipped samples")
    add("dc_offset", abs(m["dc_offset"]) < 0.005, f"{m['dc_offset']}", "WARN")

    target, tol = cat["loudness"], cfg["loudness_tolerance"]
    ok = abs(m["loudness"] - target) <= tol
    detail = f"{m['loudness']} (target {target} +/- {tol})"
    if not ok and process_info and process_info.get("peak_limited"):
        detail += (" - held back by the peak ceiling: the sound is too 'peaky' "
                   "(sharp transient, little body). Lengthen the body/decay, "
                   "soften the attack or add drive.")
    add("loudness", ok, detail)

    if cat.get("pitch_range") and m["pitch_start_hz"] is not None:
        lo, hi = cat["pitch_range"]
        inside = all(lo <= m[k] <= hi for k in ("pitch_start_hz", "pitch_end_hz"))
        add("pitch_range", inside, f"{m['pitch_start_hz']} -> {m['pitch_end_hz']} Hz "
            f"(category range {lo}-{hi})", "WARN")

    lead = m["leading_silence_ms"]
    add("leading_silence", lead is not None and lead <= 5, f"{lead} ms (max 5)", "WARN")
    trail = m["trailing_silence_ms"]
    add("trailing_silence", trail is not None and trail <= 20, f"{trail} ms (max 20)", "WARN")
    return out


def plot(x, sr, pitch, path, title):
    """Waveform + envelope on top, spectrogram with pitch track below."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = np.arange(len(x)) / sr * 1000
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 2]})
    ax1.plot(t, x, lw=0.5, color="#4a6fa5")
    ax1.plot(t, dsp.envelope(x, sr), lw=1.2, color="#d1495b", label="envelope")
    lim = max(float(np.max(np.abs(x))) * 1.1 if len(x) else 1.0, 0.01)
    ax1.set_ylim(-lim, lim)
    ax1.set_ylabel("amplitude (zoomed)")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.set_title(title, fontsize=10)
    ax1.grid(alpha=0.3)

    from scipy import signal as sps
    # shorter window = sharper in time (attacks), longer = sharper in pitch (lows)
    n_fft = 512 if len(x) < sr * 0.15 else (1024 if len(x) < sr else 2048)
    half = n_fft // 2
    xs = np.pad(x, (half, half))  # centre windows on the samples so t=0 is visible
    f, ts, S = sps.spectrogram(xs, fs=sr, nperseg=n_fft, noverlap=n_fft - n_fft // 16,
                               window="hann", mode="psd")
    ts = ts - half / sr
    S_db = 10 * np.log10(S + 1e-20)
    S_db = np.maximum(S_db, S_db.max() - 90)
    keep = f >= 30
    ax2.pcolormesh(ts * 1000, f[keep], S_db[keep], cmap="magma", shading="auto")
    ax2.set_yscale("log")
    ax2.set_ylim(30, sr / 2)
    ticks = [50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]
    ax2.set_yticks(ticks, [f"{v // 1000}k" if v >= 1000 else str(v) for v in ticks])
    pt, hz = pitch
    if np.any(~np.isnan(hz)):
        ax2.plot(pt * 1000, hz, "c.", ms=4, label="detected pitch")
        ax2.legend(loc="upper right", fontsize=8)
    ax2.set_xlim(0, t[-1] if len(t) else 1)
    ax2.set_ylabel("Hz (log)")
    ax2.set_xlabel("ms")
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)
