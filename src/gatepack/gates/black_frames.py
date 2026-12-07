"""black-frames: stretches of (almost) black picture at the start of a video or inside it.

Uses ffmpeg's blackdetect filter. The limits are ours, not a platform rule: a black stretch of
half a second or more in a finished video usually means a missing clip or a bad export. Fades to
black shorter than the limit are ignored.
"""
from __future__ import annotations

import re

from .._media import NUMBER, probe, run_ffmpeg
from ..core import Finding, Gate, GateError, Option, Source

BLACKDETECT = Source("FFmpeg filters: blackdetect", "https://ffmpeg.org/ffmpeg-filters.html#blackdetect_002c-blackdetect_005fvulkan")

EVENT = re.compile(r"black_start:\s*(" + NUMBER + r")\s+black_end:\s*(" + NUMBER + r")\s+black_duration:\s*(" + NUMBER + r")(?![\w.])")
START = re.compile(r"black_start:\s*(" + NUMBER + r")(?![\w.])")


def check(path, min_black=0.5, picture_threshold=0.98, pixel_threshold=0.1):
    if min_black <= 0 or not 0 < picture_threshold <= 1 or not 0 <= pixel_threshold <= 1:
        raise GateError("min_black must be above 0, picture_threshold between 0 and 1, pixel_threshold between 0 and 1")
    info = probe(path)
    if not info["video"]:
        raise GateError("no video stream in this file")
    dur = info["duration"] or (info["video"]["duration"] or 0.0)
    r = run_ffmpeg(path, info["video"]["index"],
                   ["-vf", f"blackdetect=d={min_black}:pic_th={picture_threshold}:pix_th={pixel_threshold}"])
    text = r.stderr.decode("utf-8", "replace")
    spans = [(float(s), float(e)) for s, e, _d in EVENT.findall(text)]
    starts = [float(v) for v in START.findall(text)]
    if len(starts) > len(spans):
        # A black stretch running to the end of the file: the filter flushes it, but
        # tolerate a lone black_start line rather than silently dropping the span.
        spans.append((starts[-1], dur))
    out = []
    for s, e in spans:
        what = "the whole video" if s <= 0.05 and e >= dur - 0.1 else f"{s:.2f}-{e:.2f} s"
        out.append(Finding("FAIL", "black-frames", f"black picture for {e - s:.2f} s ({what}); "
                           f"limit {min_black:g} s", details={"start": round(s, 2), "end": round(e, 2)}))
    return out, {"duration_s": round(dur, 2), "black_spans": [[round(s, 2), round(e, 2)] for s, e in spans]}


GATE = Gate(
    id="black-frames",
    title="Black frames",
    summary="Spans where the picture is (almost) black for longer than a limit.",
    category="media",
    sources=(BLACKDETECT,),
    check=check,
    options=(
        Option("min_black", float, 0.5, "shortest black stretch to report, seconds"),
        Option("picture_threshold", float, 0.98, "fraction of pixels that must be black for a frame to count (0-1)"),
        Option("pixel_threshold", float, 0.1, "luma level below which a pixel counts as black (0-1)"),
    ),
    requires=("ffmpeg", "ffprobe"),
)
