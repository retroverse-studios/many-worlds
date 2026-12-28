"""Check the cartridge against the decks it was built from.

    python3 tests/test_game.py        (after make)

Drives the ROM with the joystick in the kit's cycle-exact 6507 and compares
what is in its memory and on its screen with tools/deck.py: the deck files
as it packed them, and its Python copy of the rules (class Run). Every page
of the carousel, then two whole runs of every deck, one with answers picked
by a seeded coin and one by a careful player, card by card to the ending.
The coin plays with the picture solid and the careful player with it in
scanlines, chosen on the title with the stick.
At each card: the words, the picture dot for dot, the four stats' icons,
names, bars and colours, the marks, the flags, and the byte that picks the
next card. At each ending: the code for a phone, square for square, and the
ending again after it. Then the checks every kit cartridge owes: every frame 262 lines,
no stray read or write, the stack clear of the variables.
"""
import json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from labtest import Lab, report     # noqa: E402
import deck as D                    # noqa: E402
import qr                           # noqa: E402
import report as R                  # noqa: E402
from art import load_master        # noqa: E402
from font import G, cells, uncells  # noqa: E402
from icons import ICONS             # noqa: E402
from sim import careful, coin       # noqa: E402

ROWS = (50, 56, 62, 68, 74)         # the five lines of words
PIC_TOP, PIC_H = 24, 25
HINT = "PUSH RIGHT FOR YOUR TALE"   # an ending's last line, by turns with its own: src/qr.inc
Z_BAND, Z_ANSL, Z_ANSR = 25, 30, 31
L_MID, L_HOT, L_DIM, C_ALARM = 0x0A, 0x0E, 0x04, 0x0E
GLYPH = {tuple(rows): ch for ch, rows in G.items()}


class Game(Lab):
    left_a = False                      # the left difficulty switch

    def frame(self, stick="", fire=False, reset=False, select=False):
        lines = self.run.frame(stick=stick, fire=fire, reset=reset, select=select, left_a=self.left_a)
        if lines != 262:
            self.bad_frames.append((self.n, lines))
        self.n += 1

    def settle(self, limit=90):
        """Run frames until nothing is left to draw. Returns how many it took."""
        for n in range(limit):
            self.frame()
            if (self.z("dtxt") == 10 and self.z("dpic") == 0 and self.z("dbar") == 0
                    and self.z("dlab") == 0 and self.z("dq") == 0):
                self.frame()
                return n + 1
        return limit

    def grid(self):
        """The whole picture: 80 strings of 96, '#' lit."""
        lit = self.picture()
        return ["".join("#" if (x, y) in lit else "." for x in range(96)) for y in range(80)]

    def words(self, grid, rows=ROWS):
        out = []
        for top in rows:
            line = ""
            for c in range(24):
                rows = tuple(grid[top + r][c * 4:c * 4 + 4] for r in range(5))
                line += GLYPH.get(rows, "?")
            out.append(uncells(line))
        return out

    def stats(self):
        return [self.z("stats", i) for i in range(4)]

    def zone(self, n):
        return self.z("zc", n)

    def pic(self, grid):
        """The picture's dots, as rows of 96 numbers, and its rows' colours, top first."""
        bits = [[1 if ch == "#" else 0 for ch in grid[PIC_TOP + y]] for y in range(PIC_H)]
        return bits, [self.zone(PIC_H - 1 - y) for y in range(PIC_H)]


def model_bands(d, stats, fx=None):
    """What rows 0 to 23 should hold: for each stat an icon, a name, a bar, and a mark if fx moves it."""
    rows = [["."] * 96 for _ in range(24)]
    for s in range(4):
        top = 6 * s
        for r in range(5):
            for x, ch in enumerate(ICONS[d["icons"][s]][r]):
                if ch == "#":
                    rows[top + r][x] = "#"
            for i, ch in enumerate(cells(d["stats"][s])):
                for x, dot in enumerate(G[ch][r]):
                    if dot == "#":
                        rows[top + r][8 + 4 * i + x] = "#"
        for r in (1, 2, 3):
            rows[top + r][32] = rows[top + r][95] = "#"
            for x in range(34, 34 + 3 * stats[s]):
                rows[top + r][x] = "#"
        for x in range(34, 94, 2):
            rows[top + 2][x] = "#"
        if fx and fx[s]:
            for x in range(8, 16 if abs(fx[s]) < 3 else 24 if abs(fx[s]) < 5 else 32):
                rows[top + 5][x] = "#"
    return ["".join(r) for r in rows]


def band_colours_ok(g, d, stats, fx, in_run):
    for s in range(4):
        luma = L_MID if fx is None else (L_HOT if fx[s] else L_DIM)
        want = {d["hues"][s] | luma}
        if in_run and (stats[s] <= 3 or stats[s] >= D.STAT_MAX - 3):
            want.add(C_ALARM)                   # flashing white near either end
        if g.zone(Z_BAND + s) not in want:
            return False
    return True


def master(folder, name):
    return load_master(os.path.join(ROOT, "decks", folder, "art", name + ".png"))


def strip(lines):
    return [x.rstrip() for x in lines]


def phone(g, world, tale, sides):
    """At an ending: push right, and compare the code on show with the run played. Returns what is wrong, or None."""
    g.press("R")
    for _ in range(120):
        if g.z("room") == g.sym["ROOM_QR"] and not g.z("clearing") and g.z("qready") and g.z("qstep") == g.sym["QS_DONE"]:
            break
        g.frame()
    text = R.pack(world, tale, 2 if g.left_a else 1, sides)
    size = qr.SIZES[qr.VERSION][0]
    got = bytes(g.m.e3ram[g.sym["RAM_QR"]][:6 * size])
    if got != bytes(qr.picture(qr.VERSION, qr.link(text))):
        return f"the code on show is not the code for {text}"
    g.frames(30)                                # and it stays as it is
    return None if got == bytes(g.m.e3ram[g.sym["RAM_QR"]][:6 * size]) else "the code changed while it was on show"


def play_run(g, d, world, who, seed, first):
    """Play one run on the cartridge beside the Python rules. Returns (ok, text)."""
    rnd = random.Random(seed)
    g.press(fire=True); g.settle()
    tale = g.z("tale")
    run = D.Run(d, tale, 2 if g.left_a else 1)           # the cartridge picks the tale. The rules must tell the same one
    sides = []
    while True:
        c = d["cards"][run.card]
        grid = g.grid()
        if not (g.z("state") == 1 and g.z("card") == run.card and g.stats() == run.stats
                and g.z("flags") == run.flags and g.z("lfsr") == run.lfsr
                and g.z("left") == d["length"] - run.drawn):
            return False, (f"card {c['id']}: cartridge at card {g.z('card')}, stats {g.stats()}, flags {g.z('flags')}, "
                           f"lfsr {g.z('lfsr')}, left {g.z('left')}; the rules say card {run.card}, {run.stats}, "
                           f"{run.flags}, {run.lfsr}, {d['length'] - run.drawn}")
        if strip(g.words(grid)) != strip(c["lines"]):
            return False, f"card {c['id']}: words {g.words(grid)}"
        if g.pic(grid) != master(d["folder"], d["pics"][c["pic"]]):
            return False, f"card {c['id']}: the picture is not {d['pics'][c['pic']]}"
        if grid[:24] != model_bands(d, run.stats) or not band_colours_ok(g, d, run.stats, None, True):
            return False, f"card {c['id']}: the stats' bands are wrong"
        if first:                                   # fire before an answer is chosen does nothing
            g.press(fire=True); g.settle()
            if g.z("card") != run.card or g.stats() != run.stats or g.z("lfsr") != run.lfsr:
                return False, "fire with no answer chosen did something"
            first = False
        side = who(run, rnd)
        other = "right" if side == "left" else "left"
        g.press(other[0].upper()); g.settle()       # the other answer first, then the one wanted
        g.press(side[0].upper()); g.settle()
        fx = run.fx(side)
        pick, dim = d["colours"]["pick"], d["colours"]["dim"]
        if ((g.zone(Z_ANSL), g.zone(Z_ANSR)) != ((pick, dim) if side == "left" else (dim, pick))
                or g.grid()[:24] != model_bands(d, run.stats, fx) or not band_colours_ok(g, d, run.stats, fx, True)):
            return False, f"card {c['id']}: choosing {side} did not light the answer, the marks and the bands"
        g.press(fire=True); g.settle()
        sides.append(side)
        run.answer(side)
        if run.ending is not None:
            e = d["endings"][run.ending]
            grid = g.grid()
            if not (g.z("state") == 2 and g.z("ending") == run.ending and g.stats() == run.stats
                    and strip(g.words(grid)) == strip(e["lines"]) and grid[:24] == model_bands(d, run.stats)
                    and g.pic(grid) == master(d["folder"], d["pics"][e["pic"]])):
                return False, f"ending {run.ending}: state {g.z('state')}, ending {g.z('ending')}, {g.words(grid)}"
            wrong = phone(g, world, tale, sides)
            if wrong:
                return False, wrong
            back = {"fire": True} if len(sides) % 2 else {"stick": "UDLR"[world % 4]}
            g.press(**back); g.settle()
            if not (g.z("room") == 0 and g.z("state") == 2 and g.grid() == grid and g.stats() == run.stats
                    and g.pic(grid) == master(d["folder"], d["pics"][e["pic"]]) and band_colours_ok(g, d, run.stats, None, True)):
                return False, f"after the code, {back} did not bring the ending back: {g.words(g.grid())}"
            kind = "won" if run.ending >= 8 else "lost"
            return True, f"{len(sides)} cards, {bin(run.flags).count('1')} flags set, {kind} with ending {run.ending}, its code right and the ending back after it"


def main():
    model = json.load(open(os.path.join(ROOT, "build", "gen", "decks.json")))
    decks = model["decks"]
    g = Game(os.path.join(ROOT, "build", "many-worlds.bin"), os.path.join(ROOT, "build", "many-worlds.sym"))
    r = []

    # ---- the title
    took = g.settle()
    grid = g.grid()
    w = g.words(grid)
    r.append((strip(w) == strip(model["title"]["lines"]),
              f"the title page after {took} frames: {w[0].strip()!r} ... {w[4].strip()!r}"))
    r.append((g.pic(grid) == load_master(os.path.join(ROOT, "title", "logo.png")),
              "its picture is title/logo.png, dot for dot, and its 25 colours"))
    idle = g.z("dh", 4)
    r.append((all(g.zone(Z_BAND + s) == 0 for s in range(4)) and g.zone(Z_ANSL) == g.zone(Z_ANSR) == idle != 0,
              "no stats on the title: four bands black, and its last two lines in the hints' colour"))
    words = {"scan": strip(model["title"]["lines"]), "solid": strip(model["title"]["solid"])}
    solid, scan = words["solid"][3], words["scan"][3]

    def display():
        # The line that says which picture is on, if the rest of the page is as it should be.
        # (Stats left in the bands by a cover stay in the picture's memory, unseen.)
        now = strip(g.words(g.grid()))
        good = now in words.values() and all(g.zone(Z_BAND + s) == 0 for s in range(4)) and g.zone(Z_ANSL) == idle
        return now[3] if good else "?"

    r.append((g.z("flicker") == 0 and display() == scan, f"the picture is in scanlines at power on, and the title says {scan.strip()!r}"))
    g.press("U"); g.settle()
    r.append((g.z("flicker") == 1 and display() == solid, f"up on the title: solid, and it says {solid.strip()!r}"))
    g.frames(20)
    g.press("U"); g.settle()
    one = g.z("flicker") == 0 and display() == scan
    g.press("D"); g.settle()
    two = g.z("flicker") == 1 and display() == solid
    g.frames(20)
    g.press("D"); g.settle()
    r.append((one and two and g.z("flicker") == 0 and display() == scan and strip(g.words(g.grid())) == strip(model["title"]["lines"]),
              "up or down changes it back and forth, 20 frames drawn each way, and the title's words stay"))
    g.press("U"); g.settle()                            # solid for the covers and the first runs

    # ---- the carousel
    good, slowest = True, 0
    for i, d in enumerate(decks):
        g.press("R")
        slowest = max(slowest, g.settle())
        grid = g.grid()
        ok = (g.z("page") == i + 1 and strip(g.words(grid)) == strip(d["cover_lines"])
              and g.pic(grid) == master(d["folder"], d["pics"][d["cover"]])
              and grid[:24] == model_bands(d, d["start"]) and band_colours_ok(g, d, d["start"], None, False)
              and g.zone(Z_ANSL) == d["colours"]["idle"] and g.zone(Z_ANSR) == idle)
        if not ok:
            r.append((False, f"page {i + 1}: {g.words(grid)}"))
        good &= ok
    r.append((good, f"right turns through all {len(decks)} decks: each cover has its own words, picture, and four stats "
                    f"with icon, name, bar and colour, and its last line in the title's hint colour (the slowest was whole {slowest + 6} frames after the push)"))
    g.press("R"); g.settle()
    r.append((g.z("page") == 0, "right from the last deck comes round to the title"))
    g.press("L"); g.settle()
    r.append((g.z("page") == len(decks), "and left from the title goes to the last deck"))
    g.press("R"); g.settle()
    g.press(fire=True); g.settle()
    r.append((g.z("page") == 1 and g.z("state") == 0, "fire on the title turns to the first deck"))
    g.press("U"); g.settle()
    g.press("D"); g.settle()
    r.append((g.z("flicker") == 1 and g.grid()[:24] == model_bands(decks[0], decks[0]["start"]),
              "up and down on a cover do nothing"))

    # ---- two runs of every deck
    tales = []
    for who, name, seed0 in ((coin, "a coin", 1983), (careful, "a careful player", 2600)):
        if who is careful:                              # the second run of each deck in scanlines, at difficulty A
            g.left_a = True
            g.press(select=True); g.settle()
            g.press(reset=True); g.settle()
            g.press("U"); g.settle()
            r.append((g.z("page") == 0 and g.z("flicker") == 0 and display() == scan,
                      "back on the title after the runs, up: scanlines for the runs that follow"))
        for i, d in enumerate(decks):
            seed = seed0 + i
            g.press(select=True); g.settle()            # out of the last run, back to the covers
            for _ in range(len(decks) + 2):
                if g.z("page") == i + 1:
                    break
                g.press("R"); g.settle()
            ok, text = play_run(g, d, i, who, seed, first=(who is coin))
            tales.append(g.z("tale"))
            r.append((ok, f"{d['folder']}, {name}: {text}" + (", all as the rules and the deck say" if ok else "")))
    r.append((g.z("flicker") == 0, "the picture stayed in scanlines through the runs"))

    # ---- the switches
    last = decks[-1]
    r.append((len(set(tales)) > len(tales) // 2, f"the {len(tales)} runs told {len(set(tales))} different tales"))
    old = g.z("tale")
    g.frame()
    now = (g.z("frame") + 1) & 0xFF                 # the frame fire goes down in
    g.press(fire=True); g.settle()
    r.append((g.z("tale") == now != old, "fire on an ending starts another tale: the frame count as it is pressed"))
    r.append((g.z("state") == 1 and g.z("card") == 0 and g.stats() == last["start"] and g.z("flags") == 0,
              "fire on an ending starts the deck again, its flags cleared"))
    g.left_a = False
    g.frame()
    latched = g.z("stakes") == 2                    # moved in a run, the switch waits for the next
    tale = g.z("tale")
    g.press("L"); g.settle()
    g.press(fire=True); g.settle()
    moved = g.z("lfsr") != tale
    g.press(reset=True); g.settle()
    r.append((g.z("state") == 1 and g.z("card") == 0 and g.stats() == last["start"] and g.z("sel") == 0
              and moved and g.z("tale") == g.z("lfsr") == tale,
              "RESET in a run starts the same tale again"))
    r.append((latched and g.z("stakes") == 1, "the difficulty switch counts from the next start, not in the middle of a run"))
    while g.z("state") == 1:
        g.press("L"); g.settle()
        g.press(fire=True); g.settle()
    g.press(reset=True); g.settle()
    r.append((g.z("state") == 1 and g.z("card") == 0 and g.z("tale") == g.z("lfsr") == tale,
              "and RESET on its ending does too"))
    sides = []
    while g.z("state") == 1:
        g.press("R"); g.settle()
        g.press(fire=True); g.settle()
        sides.append("right")
    said, hint, now = strip(g.words(g.grid()))[4], strip([HINT])[0], set()
    for _ in range(400):
        g.frame()
        if g.z("dtxt") == 10:
            now.add(strip(g.words(g.grid()))[4])
    r.append((now == {said, hint}, f"an ending's last line says {said!r} and {hint!r} by turns"))
    wrong = phone(g, len(decks) - 1, tale, sides)
    g.press(reset=True); g.settle()
    r.append((not wrong and g.z("room") == 0 and g.z("state") == 1 and g.z("card") == 0 and g.z("tale") == g.z("lfsr") == tale
              and strip(g.words(g.grid())) == strip(last["cards"][0]["lines"]),
              "RESET with the code on show starts the same tale again"))
    while g.z("state") == 1:
        g.press("L"); g.settle()
        g.press(fire=True); g.settle()
    phone(g, len(decks) - 1, tale, ["left"])
    g.press(select=True); g.settle()
    r.append((g.z("room") == 0 and g.z("state") == 0 and g.z("page") == len(decks)
              and strip(g.words(g.grid())) == strip(last["cover_lines"]) and g.grid()[:24] == model_bands(last, last["start"]),
              "SELECT with the code on show goes back to the deck's cover"))
    g.press(fire=True); g.settle()
    r.append((g.z("state") == 1 and g.z("ansh") == 0 and g.z("ansl") == 1, "a new run starts with no answers kept"))
    g.press(select=True); g.settle()
    r.append((g.z("state") == 0 and g.z("page") == len(decks), "SELECT goes back to the deck's cover"))
    g.press(reset=True); g.settle()
    r.append((g.z("page") == 0 and g.z("flicker") == 0 and display() == scan,
              "RESET on a cover goes to the title"))

    # ---- hammering the stick and the button while things draw
    for k in range(60):
        g.frame("R" if k % 4 < 2 else "", fire=(k % 7 == 0))
    for k in range(60):
        g.frame("L" if k % 3 == 0 else "R" if k % 3 == 1 else "", fire=(k % 2 == 0))
    g.settle()
    g.press(select=True); g.settle()
    p = g.z("page")
    w = strip(g.words(g.grid()))
    r.append((g.z("state") == 0 and (w in words.values() if p == 0 else w == strip(decks[p - 1]["cover_lines"])),
              f"the stick and button hammered while things draw: ends on page {p} with its own words"))

    g.finish(r)
    report(r)


if __name__ == "__main__":
    main()
