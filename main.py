from itertools import groupby
import os

SHORT_THRESHOLD = 20_000
SAMPLE_LEN = 8192
_EQ_TRANS = bytes((1,)) + bytes(255)


def _encode_single_pass(data: bytes) -> bytearray:
    out = bytearray()
    append = out.append
    extend = out.extend
    nums = None

    it = iter(data)
    prev = next(it)
    count = 49
    for b in it:
        if b == prev:
            count += 1
        else:
            append(prev)
            if count < 58:
                append(count)
            else:
                c = count - 48
                if c < 1000:
                    if nums is None:
                        nums = [f"{i}".encode() for i in range(min(len(data) + 1, 1000))]
                    extend(nums[c])
                else:
                    extend(str(c).encode())
            prev = b
            count = 49

    append(prev)
    if count < 58:
        append(count)
    else:
        extend(str(count - 48).encode())
    return out


def _count_eq_pairs(sample: bytes) -> int:
    n = len(sample)
    v = int.from_bytes(sample, "little")
    diff = (v ^ (v >> 8)).to_bytes(n, "little")
    return diff.count(0, 0, n - 1)


def _encode_sparse(data: bytes) -> bytearray:
    n = len(data)
    inter = bytearray(b"1") * (n * 2)
    inter[0::2] = data

    v = int.from_bytes(data, "little")
    mask = (v ^ (v >> 8)).to_bytes(n, "little").translate(_EQ_TRANS)
    del v

    find = mask.find
    limit = n - 1
    start = find(1, 0, limit)
    if start == -1:
        return inter

    out = bytearray()
    append = out.append
    extend = out.extend
    pos = 0
    while start != -1:
        if start > pos:
            extend(inter[pos << 1 : start << 1])
        nxt = start + 1
        if mask[nxt] == 0:
            append(data[start])
            append(50)
            pos = start + 2
        else:
            end = find(0, nxt + 1)
            if end == -1:
                end = limit
            run_len = end - start + 1
            append(data[start])
            if run_len < 10:
                append(48 + run_len)
            else:
                extend(str(run_len).encode())
            pos = end + 1
        start = find(1, pos, limit)

    if pos < n:
        extend(inter[pos << 1 :])
    return out


def _encode_groupby(data: bytes) -> bytes:
    n = len(data)
    if data[0] == data[-1] and data.count(data[0]) == n:
        return f"{chr(data[0])}{n}".encode("ascii")
    return "".join(
        [f"{chr(k)}{sum(g) // k}" for k, g in groupby(data)]
    ).encode("ascii")


def encode(data: bytes) -> bytes | bytearray:
    n = len(data)
    if n == 0:
        return b""
    if n < SHORT_THRESHOLD:
        return _encode_single_pass(data)

    w = SAMPLE_LEN
    mid = (n - w) >> 1
    eq = (
        _count_eq_pairs(data[:w])
        + _count_eq_pairs(data[mid : mid + w])
        + _count_eq_pairs(data[n - w :])
    )
    total_pos = 3 * w
    if eq * 8 < total_pos:
        return _encode_sparse(data)
    if (total_pos - eq) * 20 < total_pos:
        return _encode_groupby(data)
    return _encode_single_pass(data)


def main() -> None:
    in_dir = "/input"
    out_dir = "/output"
    in_name = next(name for name in os.listdir(in_dir) if name.endswith(".in"))
    with open(f"{in_dir}/{in_name}", "rb") as f:
        data = f.read().rstrip(b"\r\n")
    result = encode(data)
    os.makedirs(out_dir, exist_ok=True)
    with open(f"{out_dir}/{in_name[:-3]}.out", "wb") as f:
        f.write(result)


if __name__ == "__main__":
    main()
