from itertools import groupby
import os

SHORT_LIMIT = 20_000
WINDOW = 8_192
EQ_TABLE = b"\x01" + b"\x00" * 255


def scan_bytes(buf: bytes) -> bytearray:
    out = bytearray()
    push = out.append
    push_many = out.extend
    if len(buf) >= 200:
        dec = [b""] * 58 + [str(n).encode() for n in range(10, 1000)]
        dec_limit = 1048
    else:
        dec = ()
        dec_limit = 0

    stream = iter(buf)
    curr = next(stream)
    run_code = 49
    for ch in stream:
        if ch != curr:
            push(curr)
            if run_code < 58:
                push(run_code)
            elif run_code < dec_limit:
                push_many(dec[run_code])
            else:
                push_many(str(run_code - 48).encode())
            curr = ch
            run_code = 49
        else:
            run_code += 1

    push(curr)
    if run_code < 58:
        push(run_code)
    elif run_code < dec_limit:
        push_many(dec[run_code])
    else:
        push_many(str(run_code - 48).encode())
    return out


def splice_rare_runs(buf: bytes) -> bytearray:
    size = len(buf)
    inter = bytearray(b"1") * (size * 2)
    inter[0::2] = buf

    val = int.from_bytes(buf, "little")
    mask = (val ^ (val >> 8)).to_bytes(size, "little").translate(EQ_TABLE)
    locate = mask.find
    hit = locate(1, 0)
    if hit == -1:
        return inter

    view = memoryview(inter)
    doubles = [bytes((c, 50)) for c in range(128)]
    out = bytearray()
    push = out.append
    push_many = out.extend
    offset = 0
    while hit != -1:
        if hit > offset:
            push_many(view[offset << 1 : hit << 1])
        if mask[hit + 1]:
            stop = locate(0, hit + 2)
            if stop == -1:
                stop = size - 1
            length = stop - hit + 1
            push(buf[hit])
            if length < 10:
                push(48 + length)
            else:
                push_many(str(length).encode())
        else:
            stop = hit + 1
            push_many(doubles[buf[hit]])
        offset = stop + 1
        hit = locate(1, offset)

    if offset < size:
        push_many(view[offset << 1 :])
    return out


def group_long_runs(buf: bytes) -> bytes:
    singles = [bytes((c,)) for c in range(128)]
    dec = [str(n).encode() for n in range(1000)]
    _len = len
    _list = list
    _str = str
    return b"".join(
        [
            singles[ch] + (dec[n] if (n := _len(_list(grp))) < 1000 else _str(n).encode())
            for ch, grp in groupby(buf)
        ]
    )


def compress_runs(buf: bytes) -> bytes | bytearray:
    size = len(buf)
    if size == 0:
        return b""
    if size < SHORT_LIMIT:
        return scan_bytes(buf)

    w = WINDOW
    mid = (size - w) >> 1
    eq_hits = 0
    for start in (0, mid, size - w):
        chunk = buf[start : start + w]
        v = int.from_bytes(chunk, "little")
        eq_hits += (v ^ (v >> 8)).to_bytes(w, "little").translate(EQ_TABLE).count(1, 0, w - 1)

    pair_total = 3 * (w - 1)
    if eq_hits * 8 < pair_total:
        return splice_rare_runs(buf)
    if (pair_total - eq_hits) * 20 < pair_total:
        return group_long_runs(buf)
    return scan_bytes(buf)


def run_io(input_dir: str = "/input", output_dir: str = "/output") -> None:
    in_file = None
    for entry in os.listdir(input_dir):
        if entry.endswith(".in"):
            in_file = entry
            break
    if in_file is None:
        raise FileNotFoundError(f"No .in file found in {input_dir}")

    os.makedirs(output_dir, exist_ok=True)
    with open(f"{input_dir}/{in_file}", "rb") as src:
        payload = src.read().rstrip(b"\r\n")

    result = compress_runs(payload)
    out_file = in_file[:-3] + ".out"
    with open(f"{output_dir}/{out_file}", "wb") as dst:
        dst.write(result)


if __name__ == "__main__":
    run_io()
