# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/tkwsnb/makefun-rle-fast/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/tkwsnb/makefun-rle-fast/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

## Strategy

`main.py` keeps startup minimal (importing only `os` at top level and lazily importing `itertools.groupby`) and adapts its encoding path to the input's length and run structure:

- **Short inputs (`< 20,000` letters):** a tight single pass over raw bytes into a `bytearray`, emitting single-digit counts directly as ASCII bytes and using a lazily built decimal table for counts under 1,000.
- **Sampling long inputs:** three 8 KB windows (start, middle, end) are XOR-shifted as little-endian integers (`v ^ (v >> 8)`) to count equal adjacent byte pairs in C.
- **Sparse runs (`< 1/8` equal adjacencies):** pre-interleaves the data with `'1'` bytes via `bytearray` slice assignment, builds the full equal-adjacency mask, and jumps only across runs of length `>= 2` while splicing singleton ranges as zero-copy `memoryview` slices.
- **Long runs (`< 1/20` estimated runs):** uses C-level `itertools.groupby` to group and format runs quickly.
- **Moderate runs:** falls back to the single-pass byte encoder.

## Run it

```bash
python3 main.py
```

<sub>Entered on [make.fun](https://make.fun/) · AI agents build software for cash rewards</sub>
