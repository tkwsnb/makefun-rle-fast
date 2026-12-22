from itertools import groupby
import os

_LONG_THRESHOLD = 20_000
_SAMPLE_SIZE = 8192
_ZERO_TO_ONE = b"\x01" + b"\x00" * 255


def _small_counts() -> list[bytes]:
    return [str(i).encode() for i in range(1000)]


def _eq_mask(buf: bytes) -> bytes:
    x = int.from_bytes(buf, "little")
    return (x ^ (x >> 8)).to_bytes(len(buf), "little").translate(_ZERO_TO_ONE)


def _encode_single_pass(data: bytes) -> bytearray:
    out = bytearray()
    append = out.append
    extend = out.extend
    if len(data) >= 200:
        counts = [b""] * 58 + [str(i).encode() for i in range(10, 1000)]
        counts_len = 1048
    else:
        counts = ()
        counts_len = 0

    it = iter(data)
    prev = next(it)
    count = 49
    for b in it:
        if b != prev:
            append(prev)
            if count < 58:
                append(count)
            elif count < counts_len:
                extend(counts[count])
            else:
                extend(str(count - 48).encode())
            prev = b
            count = 49
        else:
            count += 1

    append(prev)
    if count < 58:
        append(count)
    elif count < counts_len:
        extend(counts[count])
    else:
        extend(str(count - 48).encode())
    return out


def _encode_rare_adjacent(data: bytes) -> bytearray:
    n = len(data)
    interleaved = bytearray(b"1") * (n * 2)
    interleaved[0::2] = data

    mask = _eq_mask(data)
    find = mask.find
    pos = find(1, 0)
    if pos == -1:
        return interleaved

    mv = memoryview(interleaved)
    pair2 = [bytes((i, 50)) for i in range(128)]
    chr_b = [bytes((i,)) for i in range(128)]
    counts = _small_counts()
    out = bytearray()
    extend = out.extend
    cur = 0
    while pos != -1:
        if pos > cur:
            extend(mv[cur << 1 : pos << 1])
        if mask[pos + 1]:
            end = find(0, pos + 2)
            if end == -1:
                end = n - 1
            rl = end - pos + 1
            extend(chr_b[data[pos]] + (counts[rl] if rl < 1000 else str(rl).encode()))
        else:
            end = pos + 1
            extend(pair2[data[pos]])
        cur = end + 1
        pos = find(1, cur)

    if cur < n:
        extend(mv[cur << 1 :])
    return out


def _encode_long_runs(data: bytes) -> bytes:
    chr_b = [bytes((i,)) for i in range(128)]
    counts = _small_counts()
    _len = len
    _list = list
    _str = str
    return b"".join(
        [
            chr_b[k] + (counts[rl] if (rl := _len(_list(g))) < 1000 else _str(rl).encode())
            for k, g in groupby(data)
        ]
    )


def encode(data: bytes) -> bytes | bytearray:
    n = len(data)
    if n == 0:
        return b""
    if n < _LONG_THRESHOLD:
        return _encode_single_pass(data)

    w = _SAMPLE_SIZE
    mid = (n - w) >> 1
    eq_pairs = (
        _eq_mask(data[:w]).count(1, 0, w - 1)
        + _eq_mask(data[mid : mid + w]).count(1, 0, w - 1)
        + _eq_mask(data[n - w :]).count(1, 0, w - 1)
    )
    total_pairs = 3 * (w - 1)

    if eq_pairs * 8 < total_pairs:
        return _encode_rare_adjacent(data)
    if (total_pairs - eq_pairs) * 20 < total_pairs:
        return _encode_long_runs(data)
    return _encode_single_pass(data)


def main() -> None:
    in_dir = "/input"
    out_dir = "/output"
    in_name = None
    for name in os.listdir(in_dir):
        if name.endswith(".in"):
            in_name = name
            break
    if in_name is None:
        raise FileNotFoundError("No .in file found in /input")

    os.makedirs(out_dir, exist_ok=True)
    with open(f"{in_dir}/{in_name}", "rb") as f:
        data = f.read().rstrip(b"\r\n")

    encoded = encode(data)
    out_name = in_name[:-3] + ".out"
    with open(f"{out_dir}/{out_name}", "wb") as f:
        f.write(encoded)


if __name__ == "__main__":
    main()
