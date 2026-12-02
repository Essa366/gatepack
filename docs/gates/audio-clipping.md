# audio-clipping

**What it catches:** digital clipping — samples at or near full scale, which sound like harsh
distortion and cannot be fixed by turning the volume down.

**Input:** any audio or video file ffmpeg can decode.

## Rules and sources

Measured with the FFmpeg [astats](https://ffmpeg.org/ffmpeg-filters.html#astats-1) filter
(`Peak level dB` and `Peak count`).

There is no platform number for this: the threshold is ours, so findings are marked `heuristic`.

| Rule | Default | Meaning |
|---|---|---|
| Peak level at full scale | within `0.1` dB of 0 dBFS | the file's loudest sample is (nearly) at full scale |
| Clipped samples | more than `10` at full scale | FAIL; `1`–`10` is WARN (possibly a stray transient) |

The count alone cannot tell clipping from a loud clean tone: a sine peaking at −6 dBFS has
thousands of samples at its own peak, so the peak level has to be at full scale before the count
means anything. That is why the gate reports both numbers.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--max-clipped` | 10 | samples at full scale allowed before FAIL |
| `--full-scale-band` | 0.1 | peak level within this many dB of 0 dBFS counts as full scale |

## Known limits

- A file that was clipped and then turned down no longer peaks at full scale, so this gate cannot
  see it — the flat tops are gone from the samples. (The `loudness` gate's true peak is the same:
  it measures what is in the file now.)
- A single full-scale sample is WARN, not FAIL: one stray transient is usually not audible
  clipping. Lower `--max-clipped` to `0` if you want every full-scale sample to fail.
