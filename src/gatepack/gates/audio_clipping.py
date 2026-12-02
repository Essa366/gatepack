"""audio-clipping: digital clipping (samples at or near full scale).

Measured with ffmpeg's astats filter: a file is clipped when its peak level
sits at full scale (0 dBFS, within a small band) and more than a handful of
samples sit at that peak. The count alone cannot tell clipping apart from a
loud clean tone: a -6 dBFS sine has thousands of samples at its own peak, so
the peak level has to be at full scale first.
"""
from __future__ import annotations

import re

from .._media import NUMBER, probe, run_ffmpeg
from ..core import Finding, Gate, GateError, Option, Source

ASTATS = Source("FFmpeg filters: astats", "https://ffmpeg.org/ffmpeg-filters.html#astats-1")

PEAK_LEVEL = re.compile(r"Peak level dB:\s+(" + NUMBER + r"|-inf)")
PEAK_COUNT = re.compile(r"Peak count:\s+(" + NUMBER + r")")
SAMPLES = re.compile(r"Number of samples:\s+(\d+)")

# A sample counts as "at full scale" when the peak level is within this many
# dB of 0 dBFS. Real-world masters peak just under full scale, so the band is
# narrow on purpose: a clean file peaking at -0.5 dBFS is not clipping.
FULL_SCALE_BAND_DB = 0.1


def measure(path, stream):
    """(peak level dBFS, samples at the peak level, total samples) from astats.

    astats prints one block per channel and a final Overall block; the
    Overall block is last, so its values are the file-wide ones.
    """
    r = run_ffmpeg(path, stream, ["-af", "astats=metadata=1:reset=0"])
    log = r.stderr.decode("utf-8", "replace")
    levels = PEAK_LEVEL.findall(log)
    counts = PEAK_COUNT.findall(log)
    samples = SAMPLES.findall(log)
    if not levels or not counts:
        raise GateError("ffmpeg printed no astats peak level / peak count")
    level = levels[-1]
    peak = -120.0 if level == "-inf" else float(level)
    return peak, int(float(counts[-1])), (int(samples[-1]) if samples else None)


def check(path, max_clipped=10, full_scale_band=FULL_SCALE_BAND_DB):
    if max_clipped < 0:
        raise GateError("max_clipped must be 0 or more")
    if not 0 <= full_scale_band <= 1:
        raise GateError("full_scale_band must be between 0 and 1 dB")
    audio = probe(path)["audio"]
    if not audio:
        raise GateError("no audio stream in this file")
    peak, at_peak, total = measure(path, audio["index"])
    at_full_scale = peak >= -full_scale_band
    clipped = at_peak if at_full_scale else 0
    out = []
    if at_full_scale and clipped > max_clipped:
        out.append(Finding("FAIL", "clipped-samples",
                           f"{clipped} samples at full scale (peak {peak:.2f} dBFS, limit {max_clipped}); "
                           "the audio is digitally clipped", "heuristic",
                           {"peak_dbfs": round(peak, 2), "clipped_samples": clipped}))
    elif at_full_scale and clipped > 0:
        out.append(Finding("WARN", "samples-at-full-scale",
                           f"{clipped} sample(s) at full scale (peak {peak:.2f} dBFS) — "
                           "possibly a stray transient, worth a listen", "heuristic",
                           {"peak_dbfs": round(peak, 2), "clipped_samples": clipped}))
    return out, {"peak_dbfs": round(peak, 2), "clipped_samples": clipped,
                 "samples_at_peak": at_peak, "total_samples": total}


GATE = Gate(
    id="audio-clipping",
    title="Audio clipping",
    summary="Digital clipping: samples at full scale, counted with ffmpeg astats.",
    category="media",
    sources=(ASTATS,),
    check=check,
    options=(
        Option("max_clipped", int, 10, "samples at full scale allowed before FAIL"),
        Option("full_scale_band", float, FULL_SCALE_BAND_DB,
               "peak level within this many dB of 0 dBFS counts as full scale"),
    ),
    requires=("ffmpeg", "ffprobe"),
)
