"""Raw render -> game-ready audio: DC removal, trim, fades, loudness, peak ceiling."""

import numpy as np
from scipy import signal

from . import dsp


def process(x, sr, cfg, target_loudness):
    """Returns (audio, info). `info` records what was done, for the QA report."""
    info = {}
    x = np.asarray(x, dtype=np.float64)

    # 1. DC offset: gentle 10 Hz high-pass (inaudible, removes offset/rumble)
    x = signal.sosfilt(signal.butter(1, 10.0, "highpass", fs=sr, output="sos"), x)

    # 2. Trim silence at both ends
    thr = dsp.db_to_lin(cfg["silence_threshold_db"]) * (np.max(np.abs(x)) or 1.0)
    loud = np.nonzero(np.abs(x) > thr)[0]
    if len(loud) == 0:
        info["empty"] = True
        return np.zeros(int(0.01 * sr)), info
    start, stop = loud[0], loud[-1] + 1
    info["trimmed_start_ms"] = round(start / sr * 1000, 1)
    info["trimmed_end_ms"] = round((len(x) - stop) / sr * 1000, 1)
    x = x[start:stop]

    # 3. Fades (never longer than a quarter of the sound)
    for key, ramp_dir in (("fade_in_ms", 1), ("fade_out_ms", -1)):
        n = min(int(sr * cfg[key] / 1000.0), len(x) // 4)
        if n > 1:
            ramp = np.linspace(0.0, 1.0, n)
            if ramp_dir > 0:
                x[:n] *= ramp
            else:
                x[-n:] *= ramp[::-1]

    # 4. Loudness to the category target, then respect the peak ceiling
    measured = dsp.active_loudness(x, sr)
    gain_db = target_loudness - measured
    ceiling = dsp.db_to_lin(cfg["peak_ceiling_dbfs"])
    peak_after = np.max(np.abs(x)) * dsp.db_to_lin(gain_db)
    info["peak_limited"] = bool(peak_after > ceiling)
    if info["peak_limited"]:
        gain_db -= 20 * np.log10(peak_after / ceiling)
    info["gain_db"] = round(float(gain_db), 2)
    x = x * dsp.db_to_lin(gain_db)
    return x, info
