# black-frames

**What it catches:** black stretches at the start of a video or inside it: a missing clip, a
bad export, a render that starts before the picture does.

**Input:** a video file.

## Rule and source

Measured with the FFmpeg [blackdetect](https://ffmpeg.org/ffmpeg-filters.html#blackdetect_002c-blackdetect_005fvulkan) filter.
The limits are **ours** (basis `heuristic`). FFmpeg's own defaults are a 2 s minimum duration,
a 0.98 picture ratio and a 0.10 pixel threshold; the gate keeps the two thresholds but lowers
the minimum duration to 0.5 s, because a 1 s black start is already a visible defect and
FFmpeg's 2 s default would miss it. Fades to black shorter than the limit are ignored.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--min-black` | 0.5 | shortest black stretch to report, seconds |
| `--picture-threshold` | 0.98 | fraction of pixels that must be black for a frame to count (0-1) |
| `--pixel-threshold` | 0.1 | luma level below which a pixel counts as black (0-1) |
