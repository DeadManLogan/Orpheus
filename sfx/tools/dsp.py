"""Small DSP helpers shared by the renderer, processing and QA."""

import numpy as np
from scipy import signal


def db_to_lin(db):
    return 10.0 ** (db / 20.0)


def lin_to_db(x, floor=-200.0):
    x = np.maximum(np.abs(x), 1e-12)
    return np.maximum(20.0 * np.log10(x), floor)


def biquad(kind, fc, q, sr, gain_db=0.0):
    """RBJ cookbook biquad. Returns one SOS row [b0, b1, b2, 1, a1, a2]."""
    fc = float(np.clip(fc, 10.0, 0.45 * sr))
    w0 = 2.0 * np.pi * fc / sr
    cw, sw = np.cos(w0), np.sin(w0)
    alpha = sw / (2.0 * q)
    if kind == "lowpass":
        b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == "highpass":
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == "bandpass":  # constant 0 dB peak gain
        b = [alpha, 0.0, -alpha]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == "highshelf":
        A = 10.0 ** (gain_db / 40.0)
        sa = 2.0 * np.sqrt(A) * alpha
        b = [A * ((A + 1) + (A - 1) * cw + sa),
             -2 * A * ((A - 1) + (A + 1) * cw),
             A * ((A + 1) + (A - 1) * cw - sa)]
        a = [(A + 1) - (A - 1) * cw + sa,
             2 * ((A - 1) - (A + 1) * cw),
             (A + 1) - (A - 1) * cw - sa]
    else:
        raise ValueError(f"unknown filter type {kind!r}")
    b = np.asarray(b) / a[0]
    a = np.asarray(a) / a[0]
    return np.array([b[0], b[1], b[2], 1.0, a[1], a[2]])


def filter_static(x, kind, fc, q, sr):
    return signal.sosfilt(biquad(kind, fc, q, sr)[None, :], x)


def filter_sweep(x, kind, fc_start, fc_end, q, sr, block=64):
    """Biquad whose cutoff moves exponentially from fc_start to fc_end over the
    whole signal. Coefficients are updated every `block` samples."""
    if fc_end is None or fc_end == fc_start:
        return filter_static(x, kind, fc_start, q, sr)
    n = len(x)
    out = np.empty_like(x)
    zi = np.zeros((1, 2))
    for start in range(0, n, block):
        stop = min(start + block, n)
        t = (start + stop) / 2.0 / max(n - 1, 1)
        fc = fc_start * (fc_end / fc_start) ** t
        sos = biquad(kind, fc, q, sr)[None, :]
        out[start:stop], zi = signal.sosfilt(sos, x[start:stop], zi=zi)
    return out


def k_weight(x, sr):
    """ITU-R BS.1770 K-weighting (same pre-filter LUFS meters use)."""
    sos = np.vstack([
        biquad("highshelf", 1500.0, 1 / np.sqrt(2), sr, gain_db=4.0),
        biquad("highpass", 38.0, 0.5, sr),
    ])
    return signal.sosfilt(sos, x)


def active_loudness(x, sr, frame_ms=10.0, relative_gate_db=20.0):
    """LUFS-like loudness that also works for very short sounds.

    Real integrated LUFS uses 400 ms blocks, so a 0.1 s click has no valid
    reading. Here: K-weight, cut into 10 ms frames, keep frames within
    `relative_gate_db` of the loudest frame (and above -70), average their
    power. For sustained sounds this lands close to integrated LUFS.
    """
    y = k_weight(np.asarray(x, dtype=np.float64), sr)
    hop = max(1, int(sr * frame_ms / 1000.0))
    n = len(y) // hop
    if n == 0:
        return -200.0
    frames = y[: n * hop].reshape(n, hop)
    ms = np.mean(frames ** 2, axis=1)
    peak = ms.max()
    if peak <= 0:
        return -200.0
    gate = (ms >= peak * 10 ** (-relative_gate_db / 10.0)) & (
        -0.691 + 10 * np.log10(np.maximum(ms, 1e-30)) > -70.0)
    if not gate.any():
        return -200.0
    return float(-0.691 + 10.0 * np.log10(ms[gate].mean()))


def envelope(x, sr, hold_ms=5.0, smooth_ms=1.0):
    """Amplitude envelope: sliding max of |x| (rides over waveform cycles down
    to ~200 Hz), then a short smoothing window."""
    from scipy.ndimage import maximum_filter1d
    w = max(1, int(sr * hold_ms / 1000.0))
    e = maximum_filter1d(np.abs(x), size=w, mode="constant")
    s = max(1, int(sr * smooth_ms / 1000.0))
    return np.convolve(e, np.ones(s) / s, mode="same")
