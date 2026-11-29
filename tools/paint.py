"""Draws the cartridge's own pictures: the title and every deck's art.

    python3 tools/paint.py            write every master PNG
    python3 tools/paint.py SHEET.png  and a contact sheet of them all

A picture is 96 dots by 36 rows, one colour a row on black (tools/art.py).
These are built from small shapes drawn as text below, enlarged, on a
background of bands of colour. The PNGs this writes are the masters the
cartridge is built from, so a picture can also be redrawn by hand in a pixel
editor: then take its line out of here, or this will draw over it.
"""
import os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
from art import W, H, save_master, sheet  # noqa: E402
from make_font import G  # noqa: E402

SHAPES = {}
# The kit's W is three dots wide and reads as an H when it is drawn large. The logo uses this one.
WIDE = {"W": ["#...#", "#...#", "#.#.#", "#.#.#", ".#.#."]}


def shape(name, text):
    rows = [r for r in text.strip("\n").split("\n")]
    w = max(len(r) for r in rows)
    SHAPES[name] = [r.ljust(w, ".") for r in rows]


class Pic:
    def __init__(self, bands):
        """bands: [(first row, colour), ...]: each colour runs to the next band."""
        self.bits = [[0] * W for _ in range(H)]
        self.col = [0x0E] * H
        for i, (y, c) in enumerate(bands):
            end = bands[i + 1][0] if i + 1 < len(bands) else H
            for r in range(y, end):
                self.col[r] = c

    def dot(self, x, y, on=1):
        if 0 <= x < W and 0 <= y < H:
            self.bits[y][x] = on

    def box(self, x0, y0, x1, y1, on=1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.dot(x, y, on)

    def shade(self, x0, y0, x1, y1, step=2, phase=0):
        """A dotted fill: every `step`th dot, staggered row to row."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if (x + y * (step // 2 + 1) + phase) % step == 0:
                    self.dot(x, y)

    def put(self, name, x, y, sx=2, sy=2, on=1, flip=False):
        """Shape `name` with its top left at x, y, each of its dots sx by sy."""
        for r, row in enumerate(SHAPES[name]):
            row = row[::-1] if flip else row
            for c, ch in enumerate(row):
                if ch == "#":
                    self.box(x + c * sx, y + r * sy, x + c * sx + sx - 1, y + r * sy + sy - 1, on)

    def mid(self, name, y, sx=2, sy=2, on=1, dx=0):
        self.put(name, (W - len(SHAPES[name][0]) * sx) // 2 + dx, y, sx, sy, on)

    def words(self, text, x, y, sx=1, sy=1, on=1, gap=1):
        for ch in text:
            glyph = WIDE.get(ch, G[ch])
            for r, row in enumerate(glyph):
                for c, d in enumerate(row):
                    if d == "#":
                        self.box(x + c * sx, y + r * sy, x + c * sx + sx - 1, y + r * sy + sy - 1, on)
            x += len(glyph[0]) * sx + gap
        return x

    def stars(self, n, y0, y1, seed=1):
        rnd = random.Random(seed)
        for _ in range(n):
            self.dot(rnd.randrange(W), rnd.randrange(y0, y1 + 1))

    def disc(self, cx, cy, r, on=1):
        """A round disc: dots are a little taller than wide, so it is r / 0.857 dots across."""
        for y in range(H):
            for x in range(W):
                if ((x - cx) * 0.857) ** 2 + (y - cy) ** 2 <= r * r:
                    self.dot(x, y, on)

    def hill(self, cx, top, half, on=1):
        """A slope from `top` at cx down to the bottom, `half` dots wide at the foot."""
        for y in range(top, H):
            w = half * (y - top + 1) // (H - top)
            self.box(cx - w, y, cx + w, y, on)

    def save(self, *path):
        save_master(os.path.join(ROOT, *path) + ".png", self.bits, self.col)
        return os.path.join(ROOT, *path) + ".png"


# ------------------------------------------------------------------ shapes
shape("skull", """
..#######..
.#########.
###########
###########
#..#####..#
#..#####..#
####.#.####
.#########.
..#######..
..#.#.#.#..
..#.#.#.#..
""")
shape("star", """
......#......
......#......
.....###.....
.....###.....
#############
.###########.
..#########..
...#######...
...#######...
..####.####..
..###...###..
.##.......##.
""")
shape("crown", """
#......#......#
#......#......#
##....###....##
###..#####..###
###############
###############
#.###.###.###.#
###############
###############
""")
shape("castle", """
#.#.#.......#.#.#
#####.......#####
#####.#.#.#.#####
#.###.#####.###.#
#####.#####.#####
#################
#################
######.....######
#####.......#####
#####.......#####
#####.......#####
""")
shape("sword", """
....#....
...###...
...###...
...###...
...###...
...###...
...###...
...###...
.#######.
#########
...###...
...###...
....#....
""")
shape("sack", """
..###########..
.#############.
###############
###############
......###......
#####.#.#.#####
######.#.######
###############
###############
###############
""")
shape("chapel", """
......#......
.....###.....
......#......
......#......
.....###.....
....#####....
...#######...
..#########..
.###########.
.###.....###.
.###.###.###.
.###.###.###.
.###.###.###.
""")
shape("eye", """
.....#######.....
...###########...
.####...#...####.
###....###....###
##....#####....##
###....###....###
.####...#...####.
...###########...
.....#######.....
""")
shape("chip", """
..#.#.#.#.#..
.###########.
##.........##
.#.#######.#.
##.#.....#.##
.#.#.###.#.#.
##.#.....#.##
.#.#######.#.
##.........##
.###########.
..#.#.#.#.#..
""")
shape("visor", """
...#######...
..#########..
.###########.
.###########.
#.....#.....#
#.###.#.###.#
#.....#.....#
.###########.
.####...####.
..#########..
...#.#.#.#...
""")
shape("cat", """
.#.....#......
.##...##......
.#######......
.#.###.#......
.#######...##.
..##.##.....##
..#####......#
.#######.....#
.########...##
.#########.##.
.############.
.##.##.####...
""")
shape("fish", """
....####.....#
..########..##
.##.#########.
#############.
.############.
..########..##
....####.....#
""")
shape("vase", """
..#####..
...###...
...###...
..#####..
.#######.
#########
#########
#########
.#######.
..#####..
.#######.
""")
shape("human", """
...###...
...###...
...###...
....#....
#########
#.#####.#
#.#####.#
#.#####.#
..#####..
..##.##..
..##.##..
..##.##..
.###.###.
""")
shape("box", """
..###########..
.#...........#.
###############
#.............#
#.............#
#....#####....#
#.............#
#.............#
###############
""")
shape("mouse", """
.##...##......
####.####.....
.#######......
..#.#.###.....
.###########..
#############.
.############.
..#########..#
...#.....#...#
.............#
..........###.
""")
shape("volcano", """
......#.#......
.....#...#.....
......###......
.....#####.....
....#######....
....#######....
...###.#####...
..####..#####..
..#####.######.
.######.#######
###############
""")
shape("boss", """
.#.........#.
.##.......##.
.###########.
.###########.
.#..#####..#.
.##..###..##.
.###########.
..####.####..
..#.......#..
...#######...
.###########.
#############
#############
""")
shape("raygun", """
..............#.
#########....#.#
##########....#.
#########.#.#.#.
##########....#.
#########....#.#
..###.........#.
..###...........
..###...........
..###...........
""")
shape("mug", """
.#..#..#....
..#..#..#...
.#..#..#....
............
#########...
##########..
#########.#.
#########.#.
##########..
#########...
#########...
.#######....
""")
shape("shark", """
........#.........
.......##.........
......###.........
#....#####........
##.############...
################..
.#############.#..
##.###########.##.
#....###########..
.......####.......
""")
shape("rocket", """
.....#.....
....###....
...#####...
...#####...
...#...#...
...#...#...
...#####...
...#####...
..#######..
.#########.
##.#####.##
#..#####..#
....#.#....
...#.#.#...
""")
shape("pizza", """
###############
.#############.
.##.#####.####.
..###########..
..####.######..
...#########...
...###.##.##...
....#######....
....###.###....
.....#####.....
.....#####.....
......###......
.......#.......
""")
shape("alien", """
...#.....#...
....#...#....
...#######...
..##.###.##..
.###########.
.#.#######.#.
.#.#.....#.#.
....##.##....
""")
shape("planet", """
......#####.......
....#########.....
...###########....
..#############..#
..############.##.
.###########.####.
.########..#######
#.....##########..
.##############...
..#############...
...###########....
....#########.....
......#####.......
""")
shape("ufo", """
......#####......
.....#######.....
....#.#.#.#.#....
..#############..
#################
..#############..
....#.......#....
...#.........#...
""")
shape("cart", """
################
#..............#
#.############.#
#.#..........#.#
#.#..........#.#
#.############.#
#..............#
################
################
.##############.
.#.#.#.#.#.#.#..
""")
shape("stick", """
.....##.....
.....##.....
.....##.....
.....##.....
.....##.....
.....##.....
..########..
.##########.
############
############
""")
shape("tv", """
..#.......#....
...#.....#.....
....#...#......
###############
#.........#...#
#.#######.#.#.#
#.#######.#...#
#.#######.#.#.#
#.#######.#...#
#.........#.#.#
###############
.##.........##.
""")
shape("dozer", """
........######....
........#....#....
........#....#....
#.....########....
#....#############
#...##############
#..###############
#.################
##################
..##############..
.#.#.#.#.#.#.#.#..
..##############..
""")
shape("crate", """
#############
#...........#
#.#.#.#.#.#.#
#...........#
#############
#...........#
#.#########.#
#...........#
#############
""")
shape("card", """
.#########.
###########
##.......##
##..###..##
##.#...#.##
##.....#.##
##....#..##
##...#...##
##.......##
##...#...##
##.......##
###########
.#########.
""")

# ------------------------------------------------------------------ colours
SUNSET = [(0, 0x44), (4, 0x36), (9, 0x28), (14, 0x2A), (19, 0x1A), (24, 0x1C), (30, 0x1E)]
NIGHT = [(0, 0x84), (8, 0x86), (16, 0x88), (24, 0x8A), (30, 0x9C)]
DUSK = [(0, 0x64), (6, 0x56), (12, 0x58), (18, 0x4A), (24, 0x3A), (30, 0x2C)]
SEA = [(0, 0x98), (10, 0x9A), (18, 0xAA), (26, 0xAC), (32, 0xBE)]
GRASS = [(0, 0xC6), (10, 0xC8), (20, 0xCA), (28, 0xDA), (32, 0xDC)]
GOLD = [(0, 0x2A), (8, 0x1A), (16, 0x1C), (26, 0x1E), (32, 0x2C)]
ROSE = [(0, 0x58), (8, 0x5A), (16, 0x4A), (24, 0x4C), (30, 0x3C)]
BONE = [(0, 0x08), (8, 0x0A), (18, 0x0C), (28, 0x0E)]
BLOOD = [(0, 0x42), (8, 0x44), (16, 0x46), (24, 0x36), (30, 0x38)]
RAINBOW = [(0, 0x46), (5, 0x38), (9, 0x2A), (13, 0x1C), (17, 0xDA), (21, 0xC8), (25, 0xA8), (29, 0x86), (33, 0x66)]


def lit(bands, shape_name, sx=3, sy=2, y=None, ground=30, extra=None):
    """A black shape against rows of light: a silhouette at sunset."""
    p = Pic(bands)
    p.box(0, 0, W - 1, ground - 1)
    p.shade(0, ground, W - 1, H - 1, 2)
    h = len(SHAPES[shape_name]) * sy
    p.mid(shape_name, ground - h if y is None else y, sx, sy, on=0)
    if extra:
        extra(p)
    return p


def dark(bands, shape_name, sx=3, sy=2, y=None, stars=40, ground=32, extra=None, seed=3):
    """A bright shape on black: stars above, a dotted floor below."""
    p = Pic(bands)
    p.stars(stars, 0, ground - 2, seed)
    p.shade(0, ground, W - 1, H - 1, 2)
    h = len(SHAPES[shape_name]) * sy
    w = len(SHAPES[shape_name][0]) * sx
    x = (W - w) // 2
    top = ground - 1 - h if y is None else y
    p.box(x - 3, top - 1, x + w + 2, top + h, 0)        # no stars through the shape
    p.mid(shape_name, top, sx, sy)
    if extra:
        extra(p)
    return p


def doom(bands=BONE):
    p = Pic(bands)
    p.mid("skull", 5, 3, 2)
    p.shade(0, 30, W - 1, H - 1, 3)
    for x in (10, 80):
        p.box(x + 2, 8, x + 3, 27)
        p.box(x, 12, x + 5, 13)
    return p


def win(bands=GOLD):
    p = Pic(bands)
    p.stars(26, 0, 35, 9)
    p.box(22, 4, 73, 31, 0)
    p.mid("star", 6, 3, 2)
    for x, y in ((8, 8), (80, 20), (12, 24), (84, 6)):
        p.put("star", x, y, 1, 1)
    return p


def paint():
    out = []

    # ---- the title
    p = Pic(RAINBOW)
    p.words("SWIPEVERSE", 6, 2, 2, 2, gap=2)
    p.box(6, 14, 87, 14)
    p.words("2600", 27, 18, 3, 3, gap=3)
    p.put("card", 4, 20, 1, 1)
    p.put("card", 81, 20, 1, 1)
    p.words("<", 17, 24, 2, 1)
    p.words(">", 72, 24, 2, 1)
    out.append(p.save("title", "logo"))

    # ---- The Uneasy Crown
    d = ("decks", "10-uneasy-crown", "art")
    out.append(lit(SUNSET, "castle", 4, 2, extra=lambda p: p.disc(78, 7, 5, 0)).save(*d, "cover"))
    out.append(dark(GOLD, "crown", 4, 2, y=6).save(*d, "court"))
    out.append(lit(BLOOD, "sword", 3, 2, y=3, ground=31).save(*d, "war"))
    out.append(dark(GOLD, "sack", 4, 2, stars=0).save(*d, "gold"))
    out.append(lit(DUSK, "chapel", 3, 2).save(*d, "faith"))
    out.append(doom().save(*d, "doom"))
    out.append(win().save(*d, "win"))

    # ---- Neon Alley
    d = ("decks", "20-neon-alley", "art")
    p = Pic([(0, 0x64), (6, 0x66), (12, 0x58), (18, 0x5A), (24, 0x4A), (30, 0xAC)])
    rnd = random.Random(7)
    x = 0
    while x < W:
        w, top = rnd.choice((7, 9, 11, 13)), rnd.randrange(4, 22)
        for yy in range(top + 1, 31, 2):
            for xx in range(x + 1, min(x + w - 1, W), 2):
                if rnd.random() < 0.6:
                    p.dot(xx, yy)
        p.box(x, top, min(x + w - 2, W - 1), top)
        x += w
    p.shade(0, 32, W - 1, H - 1, 2)
    p.stars(10, 0, 4, 2)
    out.append(p.save(*d, "cover"))
    out.append(dark(NIGHT, "eye", 4, 3, y=4, stars=0).save(*d, "ai"))
    out.append(dark([(0, 0xC8), (12, 0xCA), (24, 0xDA)], "chip", 4, 2, y=6, stars=0).save(*d, "chip"))
    out.append(dark(ROSE, "visor", 4, 2, y=6, stars=14).save(*d, "street"))
    out.append(doom([(0, 0x54), (10, 0x56), (20, 0x58), (30, 0x5A)]).save(*d, "doom"))
    out.append(win([(0, 0xA8), (10, 0xAA), (20, 0xAC), (30, 0xAE)]).save(*d, "win"))

    # ---- Cat Overlord
    d = ("decks", "30-cat-overlord", "art")
    out.append(lit(ROSE, "cat", 4, 2, ground=31, extra=lambda p: p.disc(16, 8, 5, 0)).save(*d, "cover"))
    out.append(dark(SEA, "fish", 5, 3, y=7, stars=0).save(*d, "fish"))
    out.append(lit(GOLD, "vase", 3, 2, ground=27, extra=lambda p: p.box(20, 27, 75, 28, 0)).save(*d, "vase"))
    out.append(dark(GRASS, "human", 3, 2, y=5, stars=0).save(*d, "human"))
    out.append(dark(GOLD, "box", 4, 2, stars=0, y=10).save(*d, "box"))
    out.append(dark(BONE, "mouse", 4, 2, stars=0, y=7).save(*d, "mouse"))
    out.append(doom(ROSE).save(*d, "doom"))
    out.append(win().save(*d, "win"))

    # ---- Doom Inc Intern
    d = ("decks", "40-doom-inc", "art")

    def smoke(p):
        for x, y in ((44, 2), (50, 0), (40, 0)):
            p.box(x, y, x + 2, y + 1, 0)
    out.append(lit(BLOOD, "volcano", 5, 2, ground=30, extra=smoke).save(*d, "cover"))
    out.append(dark(DUSK, "boss", 4, 2, y=5, stars=0).save(*d, "boss"))
    out.append(dark(GRASS, "raygun", 4, 2, y=8, stars=20).save(*d, "ray"))
    out.append(dark(GOLD, "mug", 4, 2, y=6, stars=0).save(*d, "coffee"))
    out.append(dark(SEA, "shark", 4, 2, y=8, stars=0).save(*d, "shark"))
    out.append(doom(BLOOD).save(*d, "doom"))
    out.append(win(GRASS).save(*d, "win"))

    # ---- Pizza Rocket
    d = ("decks", "50-pizza-rocket", "art")
    out.append(dark(NIGHT, "rocket", 3, 2, y=3, stars=50, ground=34).save(*d, "cover"))
    out.append(dark(GOLD, "pizza", 4, 2, y=4, stars=0).save(*d, "pizza"))
    out.append(dark(GRASS, "alien", 5, 3, y=6, stars=24).save(*d, "alien"))
    out.append(dark(DUSK, "planet", 4, 2, y=4, stars=40, ground=36).save(*d, "planet"))
    out.append(dark(SEA, "ufo", 4, 3, y=5, stars=30).save(*d, "ufo"))
    out.append(doom(NIGHT).save(*d, "doom"))
    out.append(win().save(*d, "win"))

    # ---- Landfill 1983
    d = ("decks", "60-landfill-1983", "art")
    out.append(lit(SUNSET, "dozer", 4, 2, ground=30).save(*d, "cover"))
    out.append(dark(BONE, "cart", 4, 2, y=6, stars=0).save(*d, "cart"))
    out.append(dark(ROSE, "stick", 4, 2, y=8, stars=0).save(*d, "stick"))
    out.append(dark(SEA, "tv", 4, 2, y=5, stars=0).save(*d, "tv"))
    out.append(lit(GOLD, "crate", 4, 2, ground=29).save(*d, "crate"))
    out.append(doom(SUNSET).save(*d, "doom"))
    out.append(win(RAINBOW).save(*d, "win"))
    return out


if __name__ == "__main__":
    made = paint()
    print(f"{len(made)} pictures drawn")
    if len(sys.argv) > 1:
        sheet(sys.argv[1], made, per_row=4)
