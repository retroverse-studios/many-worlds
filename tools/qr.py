"""The QR code that carries a run to its report page, as src/qr.inc draws it.

    python3 tools/qr.py BAQDxBqI_         print the code of a report (tools/report.py says what its letters hold)
    python3 tools/qr.py tables OUTDIR     the tables src/qr.inc uses

HEXON's, which is ARCANON's and ASTRON's, with this cartridge's own message.
Version 3 of the standard (29 by 29), with correction level M and one mask,
always the same. The link is in two pieces: the site in capitals, which pack
small, and then # and the report's nine letters. What is after a # is never
sent to the web server.

The console keeps the finished code of an empty message, and turns over one
square for each 1 in the data. path() says which square each bit belongs to, in
the order the console makes them: the data, then its correction bytes.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import report  # noqa: E402

MASK = 0
SIZES = {3: (29, 22, (44,), 26)}   # across, the small eye, data bytes in each block, correction bytes
ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"

EXP = [1]
for _ in range(254):
    v = EXP[-1] << 1
    EXP.append(v ^ 0x11D if v > 255 else v)
LOG = [0] * 256
for _i, _v in enumerate(EXP):
    LOG[_v] = _i
EXP.append(1)


def mul(a, b):
    return EXP[(LOG[a] + LOG[b]) % 255] if a and b else 0


def generator(n):
    """Its coefficients after the leading 1, highest first."""
    g = [1]
    for i in range(n):
        g = [a ^ mul(b, EXP[i]) for a, b in zip(g + [0], [0] + g)]
    return g[1:]


def correction(data, n):
    g, r = generator(n), [0] * n
    for d in data:
        f = d ^ r[0]
        r = [a ^ mul(f, c) for a, c in zip(r[1:] + [0], g)]
    return r


# ------------------------------------------------------------------ the bits
def number(n, bits):
    return f"{n:0{bits}b}"


def alnum(s):
    out = "0010" + number(len(s), 9)
    for i in range(0, len(s), 2):
        p = [ALNUM.index(c) for c in s[i:i + 2]]
        out += number(p[0] * 45 + p[1], 11) if len(p) == 2 else number(p[0], 6)
    return out


def octets(s):
    return "0100" + number(len(s), 8) + "".join(number(ord(c), 8) for c in s)


def data(bits, size):
    """The message as bytes, filled up as the standard says."""
    bits += "0" * min(4, size * 8 - len(bits))
    assert len(bits) <= size * 8, "too long for this code"
    bits += "0" * (-len(bits) % 8)
    out = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    return out + [(0xEC, 0x11)[i % 2] for i in range(size - len(out))]


# ------------------------------------------------------------------ the squares
def frame(version):
    """The squares every code of this size has: {(row, column): dark}, the mask's own mark among them."""
    n, eye, _, _ = SIZES[version]
    g = {}
    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r0 + r < n and 0 <= c0 + c < n:
                    g[r0 + r, c0 + c] = 0 <= r < 7 and 0 <= c < 7 and max(abs(r - 3), abs(c - 3)) != 2
    for r in range(-2, 3):
        for c in range(-2, 3):
            g[eye + r, eye + c] = max(abs(r), abs(c)) != 1
    for i in range(8, n - 8):
        g[6, i] = g[i, 6] = i % 2 == 0
    f = v = (0b00 << 3) | MASK                  # level M is 00
    for _ in range(10):
        v = v << 1 ^ (0x537 if v & 0x200 else 0)
    f = (f << 10 | v) ^ 0x5412
    a = [(8, c) for c in (0, 1, 2, 3, 4, 5, 7, 8)] + [(r, 8) for r in (7, 5, 4, 3, 2, 1, 0)]
    b = [(r, 8) for r in range(n - 1, n - 8, -1)] + [(8, c) for c in range(n - 8, n)]
    for spots in (a, b):
        for i, at in enumerate(spots):
            g[at] = bool(f >> (14 - i) & 1)
    g[n - 8, 8] = True
    return g


def squares(version):
    """The free squares, in the standard's order."""
    n, used, out, up = SIZES[version][0], frame(version), [], True
    for right in range(n - 1, 0, -2):
        c = right if right > 6 else right - 1
        for r in range(n - 1, -1, -1) if up else range(n):
            out += [(r, k) for k in (c, c - 1) if (r, k) not in used]
        up = not up
    return out


def path(version):
    """For each byte in the console's order, its eight squares."""
    _, _, blocks, ec = SIZES[version]
    s, order = squares(version), []
    for b in range(len(blocks)):
        order += [i * len(blocks) + b for i in range(blocks[b])]
        order += [sum(blocks) + i * len(blocks) + b for i in range(ec)]
    return [s[i * 8:i * 8 + 8] for i in order]


def empty(version):
    """The code whose bits are all 0: the frame, and the mask."""
    g = frame(version)
    return g | {(r, c): (r + c) % 2 == 0 for r, c in squares(version)}


def code(version, bits):
    _, _, blocks, ec = SIZES[version]
    g, p, d = empty(version), iter(path(version)), data(bits, sum(blocks))
    for size in blocks:
        block, d = d[:size], d[size:]
        for byte, spots in zip(block + correction(block, ec), p):
            for i, at in enumerate(spots):
                g[at] ^= bool(byte >> (7 - i) & 1)
    n = SIZES[version][0]
    return [[g[r, c] for c in range(n)] for r in range(n)]


# ------------------------------------------------------------------ the console's tables
def strip(version, column):
    """Which of the playfield's six bytes a column is in, and its bit there."""
    x = column + (40 - SIZES[version][0]) // 2
    side, x = divmod(x, 20)
    k, bit = (0, 0x10 << x) if x < 4 else (1, 0x80 >> (x - 4)) if x < 12 else (2, 1 << (x - 12))
    return side * 3 + k, bit


def picture(version, g):
    """The six strips, each from the bottom row up."""
    n = SIZES[version][0]
    out = [0] * (6 * n)
    for r in range(n):
        for c in range(n):
            if g[r][c]:
                k, bit = strip(version, c)
                out[k * n + n - 1 - r] |= bit
    return out


def write(out, version, fixed, var_at, var_len):
    """What changes is var_len bytes, from the one the fixed bits end in. The tables:
    qr_base.inc, for the slice of src/qr.inc, and qr_path.inc, for a slice of its own."""
    n, _, blocks, ec = SIZES[version]
    size = sum(blocks)
    e = empty(version)
    whole = fixed[:len(fixed) // 8 * 8]
    assert var_at == len(whole) // 8
    first = [int(whole[i:i + 8], 2) for i in range(0, len(whole), 8)] + [0] * var_len
    first += [(0xEC, 0x11)[i % 2] for i in range(size - len(first))]
    with open(os.path.join(out, "qr_base.inc"), "w") as f:
        f.write("; made by tools/qr.py. Do not edit.\n")
        f.write(f"QR_N = {n}\nQR_VAR = {var_at}\nQR_VARS = {var_len}\nQR_VAR_BITS = {len(fixed) % 8}\nQR_VAR_HEAD = {int(fixed[len(fixed) // 8 * 8:] or "0", 2)}\nQR_BLOCK = {blocks[0]}\nQR_EC = {ec}\nQR_BYTES = {size + ec * len(blocks)}\n")
        for name, t in (("QrBase", picture(version, [[e[r, c] for c in range(n)] for r in range(n)])), ("QrData", first),
                        ("QrGen", [LOG[v] for v in generator(ec)])):
            f.write(name + "\n")
            bytes_(f, t)
    with open(os.path.join(out, "qr_logs.inc"), "w") as f:
        f.write("; made by tools/qr.py. Do not edit.\nQrExp\n")
        bytes_(f, EXP)
        f.write("QrLog\n")
        bytes_(f, LOG)
    where, bit = [], []
    for spots in path(version):
        for r, c in spots:
            k, b = strip(version, c)
            where.append(k * n + n - 1 - r)
            bit.append(b)
    with open(os.path.join(out, "qr_path.inc"), "w") as f:
        f.write("; made by tools/qr.py. Do not edit.\nQrWhere\n")
        bytes_(f, where)
        f.write("QrBit\n")
        bytes_(f, bit)


def bytes_(f, data):
    for i in range(0, len(data), 16):
        f.write("        .byte " + ",".join(str(b) for b in data[i:i + 16]) + "\n")


# ------------------------------------------------------------------ Many Worlds' own
SITE = "HTTPS://REPORTS.RETROVERSE.STUDIO/"     # it is in every cartridge made, so it must not change
VERSION = 3
LETTERS = 8                                     # after the game's own letter
FIXED = alnum(SITE) + "0100" + number(LETTERS + 2, 8) + "".join(number(ord(c), 8) for c in "#" + report.GAME)


def tables(out):
    bits = len(FIXED) % 8 + 8 * LETTERS + 4
    assert len(FIXED) % 8 == 4 and bits % 8 == 0        # src/qr.inc counts on a letter lying across two bytes
    write(out, VERSION, FIXED, len(FIXED) // 8, bits // 8)
    with open(os.path.join(out, "qr_base.inc"), "a") as f:
        f.write(f"EDITION = {report.EDITION}\nQR_CHECK = {report.CHECK}\n")
        f.write(f'QrSafe  .byte "{report.SAFE[:32]}"\n        .byte "{report.SAFE[32:]}"\n')


def link(text):
    """The code of a report's nine letters: rows of squares, True for dark."""
    assert len(text) == LETTERS + 1 and text[0] == report.GAME
    return code(VERSION, alnum(SITE) + octets("#" + text))


if __name__ == "__main__":
    if sys.argv[1] == "tables":
        tables(sys.argv[2])
    else:
        for row in link(sys.argv[1]):
            print("".join("##" if v else "  " for v in row))
