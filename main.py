import os

_SHORT_LIMIT = 20_000
_SAMPLE_WIN = 8192
_ZERO_TO_ONE = b"\x01" + bytes(255)
_COUNTS = None
_PAIR2 = None


def _get_counts():
    global _COUNTS
    if _COUNTS is None:
        _COUNTS = tuple(str(i).encode() for i in range(1000))
    return _COUNTS


def _get_pair2():
    global _PAIR2
    if _PAIR2 is None:
        _PAIR2 = tuple(bytes((c, 50)) for c in range(128))
    return _PAIR2


def _encode_single_pass(data):
    n = len(data)
    out = bytearray()
    append = out.append
    extend = out.extend
    it = iter(data)
    prev = next(it)
    count = 1
    if n >= 256:
        counts = _get_counts()
        limit = 1000
    else:
        counts = ()
        limit = 0
    for b in it:
        if b == prev:
            count += 1
        else:
            append(prev)
            if count < 10:
                append(48 + count)
            elif count < limit:
                extend(counts[count])
            else:
                extend(str(count).encode())
            prev = b
            count = 1
    append(prev)
    if count < 10:
        append(48 + count)
    elif count < limit:
        extend(counts[count])
    else:
        extend(str(count).encode())
    return out


def _encode_sparse(data):
    n = len(data)
    inter = bytearray(n * 2)
    inter[0::2] = data
    inter[1::2] = b"1" * n
    v = int.from_bytes(data, "little")
    mask = (v ^ (v >> 8)).to_bytes(n, "little").translate(_ZERO_TO_ONE)
    find = mask.find
    run_start = find(1, 0)
    if run_start < 0:
        return inter
    mv = memoryview(inter)
    pair2 = _get_pair2()
    out = bytearray()
    extend = out.extend
    append = out.append
    pos = 0
    while run_start >= 0:
        if run_start > pos:
            extend(mv[pos * 2 : run_start * 2])
        ch = data[run_start]
        nxt = run_start + 1
        if mask[nxt] == 0:
            extend(pair2[ch])
            pos = run_start + 2
        else:
            end = find(0, run_start + 2)
            if end < 0:
                end = n - 1
            run_len = end - run_start + 1
            append(ch)
            if run_len < 10:
                append(48 + run_len)
            else:
                extend(str(run_len).encode())
            pos = end + 1
        run_start = find(1, pos)
    if pos < n:
        extend(mv[pos * 2 :])
    return out


def _encode_groupby(data):
    from itertools import groupby

    return "".join(
        [f"{chr(ch)}{len(list(grp))}" for ch, grp in groupby(data)]
    ).encode("ascii")


def encode(data):
    n = len(data)
    if n == 0:
        return b""
    if n < _SHORT_LIMIT:
        return _encode_single_pass(data)
    w = _SAMPLE_WIN
    mid = (n - w) >> 1
    eq = 0
    for s in (data[:w], data[mid : mid + w], data[-w:]):
        v = int.from_bytes(s, "little")
        raw = (v ^ (v >> 8)).to_bytes(w, "little")
        eq += raw.count(0, 0, w - 1)
    total_pairs = 3 * (w - 1)
    if eq * 8 < total_pairs:
        return _encode_sparse(data)
    total_pos = 3 * w
    if (total_pos - eq) * 20 < total_pos:
        if eq == total_pairs and data.count(data[0]) == n:
            return f"{chr(data[0])}{n}".encode("ascii")
        return _encode_groupby(data)
    return _encode_single_pass(data)


def main():
    fname = next(f for f in os.listdir("/input") if f.endswith(".in"))
    with open("/input/" + fname, "rb") as f:
        data = f.read()
    if data.endswith(b"\n"):
        data = data[:-2] if data.endswith(b"\r\n") else data[:-1]
    out = encode(data)
    os.makedirs("/output", exist_ok=True)
    with open("/output/" + fname[:-3] + ".out", "wb") as f:
        f.write(out)


if __name__ == "__main__":
    main()
