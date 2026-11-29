"""Pictures for SwipeVerse 2600.

A picture on the cartridge is 96 dots across and 36 down. Every row has one
colour: a dot is either that colour or black. This tool turns a painting into
such a picture, and keeps it as a small PNG (the "master") that can be opened
and touched up in any pixel editor.

    python3 tools/art.py import PAINTING MASTER.png [--focus 0.5] [--gamma 1.0] [--sat 1.4]
        Make a master from a painting of any size.
    python3 tools/art.py check MASTER.png ...
        Check masters: 96 by 36, one colour a row besides black.
    python3 tools/art.py sheet OUT.png MASTER.png ...
        A contact sheet, drawn with the 2600's wide dots.

A dot on the television is 12/7 as wide as a scanline is tall, and a row is
two scanlines, so the picture is shown about 2.3 times as wide as it is
tall. `import` crops the painting to that shape first: --focus says where,
from 0 (the top) to 1 (the bottom).
"""
import os, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from palette import NTSC, rgb, nearest  # noqa: E402

W, H = 96, 36
DOT_W, DOT_H = 12 / 7, 2.0                 # a dot, in scanline heights
SHAPE = (W * DOT_W) / (H * DOT_H)          # the picture's width over its height on the television


def _lum(c):
    return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255.0


def convert(path, focus=0.5, gamma=1.0, sat=1.4, min_luma=3):
    """A painting to (bits, colours): bits[row][x] is 0 or 1, colours[row] a colour byte."""
    im = Image.open(path).convert("RGB")
    sw, sh = im.size
    ch = min(sh, round(sw / SHAPE))
    cw = min(sw, round(ch * SHAPE))
    left = (sw - cw) // 2
    top = round((sh - ch) * focus)
    im = im.crop((left, top, left + cw, top + ch)).resize((W, H), Image.LANCZOS)
    px = [[im.getpixel((x, y)) for x in range(W)] for y in range(H)]

    lums = sorted(_lum(p) for row in px for p in row)
    lo, hi = lums[int(len(lums) * 0.03)], lums[int(len(lums) * 0.985)]
    span = max(hi - lo, 0.05)
    L = [[min(1.0, max(0.0, (_lum(p) - lo) / span)) ** gamma for p in row] for row in px]

    colours = []
    for y in range(H):
        # the row's colour: what its brighter dots have in common, over three rows
        r = g = b = wsum = 0.0
        for yy in (y - 1, y, y + 1):
            if 0 <= yy < H:
                for x in range(W):
                    w = L[yy][x] ** 2 + 0.01
                    pr, pg, pb = px[yy][x]
                    r += w * pr; g += w * pg; b += w * pb; wsum += w
        r, g, b = r / wsum, g / wsum, b / wsum
        grey = (r + g + b) / 3
        r, g, b = (max(0.0, grey + (c - grey) * sat) for c in (r, g, b))
        # how bright the row's colour should be: near its brightest dots
        row = sorted(L[y])
        top_l = max(row[int(W * 0.9)], 0.45)
        peak = max(r, g, b, 1.0)
        scale = (110 + 145 * top_l) / peak
        colours.append(nearest(r * scale, g * scale, b * scale, min_luma=min_luma))

    # dots: error diffusion, each row against the brightness of its own colour
    want = [[0.0] * W for _ in range(H)]
    for y in range(H):
        cl = max(_lum(rgb(colours[y])), 0.2)
        for x in range(W):
            want[y][x] = min(1.0, L[y][x] * 0.92 / cl)
    bits = [[0] * W for _ in range(H)]
    for y in range(H):
        xs = range(W) if y % 2 == 0 else range(W - 1, -1, -1)
        step = 1 if y % 2 == 0 else -1
        for x in xs:
            old = want[y][x]
            new = 1 if old >= 0.5 else 0
            bits[y][x] = new
            err = old - new
            if 0 <= x + step < W:
                want[y][x + step] += err * 7 / 16
            if y + 1 < H:
                if 0 <= x - step < W:
                    want[y + 1][x - step] += err * 3 / 16
                want[y + 1][x] += err * 5 / 16
                if 0 <= x + step < W:
                    want[y + 1][x + step] += err * 1 / 16
    return bits, colours


def save_master(path, bits, colours):
    im = Image.new("RGB", (W, H))
    for y in range(H):
        c = rgb(colours[y])
        for x in range(W):
            im.putpixel((x, y), c if bits[y][x] else (0, 0, 0))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.save(path)


def load_master(path):
    """A master PNG to (bits, colours). Stops with a message if it cannot be a picture."""
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        raise ValueError(f"{path}: is {im.size[0]} by {im.size[1]}, not {W} by {H}")
    bits, colours = [], []
    for y in range(H):
        row = [im.getpixel((x, y)) for x in range(W)]
        lit = [p for p in row if max(p) > 24]
        if lit:
            seen = {}
            for p in lit:
                seen[p] = seen.get(p, 0) + 1
            if len(seen) > 1:
                near = {nearest(*p, min_luma=1) for p in seen}
                if len(near) > 1:
                    raise ValueError(f"{path}: row {y} has {len(near)} colours besides black; a row can have one")
            common = max(seen, key=seen.get)
            colours.append(nearest(*common, min_luma=1))
        else:
            colours.append(colours[-1] if colours else 0x0E)
        bits.append([1 if max(p) > 24 else 0 for p in row])
    return bits, colours


def draw(bits, colours, dot=(6, 7)):
    """The picture as the television shows it: dots a little taller than wide."""
    dw, dh = dot
    im = Image.new("RGB", (W * dw, H * dh))
    for y in range(H):
        c = rgb(colours[y])
        for x in range(W):
            if bits[y][x]:
                im.paste(c, (x * dw, y * dh, x * dw + dw, y * dh + dh))
    return im


def sheet(out, paths, per_row=3):
    tiles = [draw(*load_master(p)) for p in paths]
    tw, th = tiles[0].size
    rows = (len(tiles) + per_row - 1) // per_row
    im = Image.new("RGB", (per_row * (tw + 8) + 8, rows * (th + 8) + 8), (40, 40, 48))
    for i, t in enumerate(tiles):
        im.paste(t, (8 + (i % per_row) * (tw + 8), 8 + (i // per_row) * (th + 8)))
    im.save(out)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    cmd, rest = argv[1], argv[2:]
    if cmd == "import":
        opts = {"focus": 0.5, "gamma": 1.0, "sat": 1.4}
        pos = []
        i = 0
        while i < len(rest):
            if rest[i].startswith("--"):
                opts[rest[i][2:]] = float(rest[i + 1]); i += 2
            else:
                pos.append(rest[i]); i += 1
        bits, colours = convert(pos[0], **opts)
        save_master(pos[1], bits, colours)
        print(f"{pos[1]}: {sum(map(sum, bits))} dots lit, {len(set(colours))} colours")
    elif cmd == "check":
        bad = 0
        for p in rest:
            try:
                load_master(p)
            except ValueError as e:
                print(e); bad += 1
        print(f"{len(rest) - bad} of {len(rest)} masters are good")
        sys.exit(1 if bad else 0)
    elif cmd == "sheet":
        sheet(rest[0], rest[1:])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
