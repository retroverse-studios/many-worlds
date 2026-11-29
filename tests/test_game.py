"""Check the cartridge against the decks it was built from.

    python3 tests/test_game.py        (after make)

Drives the ROM with the joystick in the kit's cycle-exact 6507 and compares
what is in its memory and on its screen with tools/deck.py's reading of the
deck files: every page of the carousel, then a whole run of every deck with
answers picked by a seeded coin, card by card, to its ending. Then the
checks every kit cartridge owes: every frame 262 lines, no stray read or
write, the stack clear of the variables.
"""
import json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from labtest import Lab, report     # noqa: E402
from make_font import G             # noqa: E402
import deck as D                    # noqa: E402
from art import load_master        # noqa: E402

ROWS = (0, 48, 54, 60, 67, 73)      # the six lines of words
PIC_TOP, PIC_H = 11, 36
STAT_MAX = D.STAT_MAX


class Game(Lab):
    def settle(self, limit=60):
        """Run frames until nothing is left to draw. Returns how many it took."""
        for n in range(limit):
            self.frame()
            if self.z("dtxt") == 12 and self.z("dpic") == 0 and self.z("dbar") == 0:
                self.frame()
                return n + 1
        return limit

    def words(self):
        return [self.text(r, G) for r in ROWS]

    def stats(self):
        return [self.z("stats", i) for i in range(4)]

    def zone(self, n):
        return self.z("zc", n)

    def pic(self):
        """The picture's dots, as rows of 96, and its rows' colours, top first."""
        lit = self.picture()
        bits = [[1 if (x, PIC_TOP + y) in lit else 0 for x in range(96)] for y in range(PIC_H)]
        return bits, [self.zone(PIC_H - 1 - y) for y in range(PIC_H)]

    def bar_rows(self):
        """Rows 6 to 9 as four strings of 96."""
        lit = self.picture()
        return ["".join("#" if (x, r) in lit else "." for x in range(96)) for r in (6, 7, 8, 9)]


def model_bars(stats, fx=None):
    """What rows 6 to 9 should hold: the bars, and the marks for the effects fx."""
    rows = [["."] * 96 for _ in range(4)]
    for s, v in enumerate(stats):
        for x in range(20):
            if x < v:
                rows[0][s * 24 + x] = rows[1][s * 24 + x] = rows[2][s * 24 + x] = "#"
            elif x % 2 == 0:
                rows[1][s * 24 + x] = "#"
        if fx and fx[s]:
            for x in (range(8, 12) if abs(fx[s]) < 3 else range(4, 16)):
                rows[3][s * 24 + x] = "#"
    return ["".join(r) for r in rows]


def master(folder, name):
    return load_master(os.path.join(ROOT, "decks", folder, "art", name + ".png"))


def main():
    model = json.load(open(os.path.join(ROOT, "build", "gen", "decks.json")))
    decks = model["decks"]
    g = Game(os.path.join(ROOT, "build", "swipeverse-2600.bin"), os.path.join(ROOT, "build", "swipeverse-2600.sym"))
    r = []

    # ---- the title
    took = g.settle()
    w = g.words()
    r.append((w[0] == model["title"]["heading"] and w[1:] == model["title"]["lines"],
              f"the title page after {took} frames: {w[0].strip()!r} ... {w[5].strip()!r}"))
    bits, cols = g.pic()
    lb, lc = load_master(os.path.join(ROOT, "title", "logo.png"))
    r.append((bits == lb and cols == lc, "its picture is title/logo.png, dot for dot, and its 36 colours"))
    r.append((g.zone(37) == 0, "no bars on a cover"))

    # ---- the carousel
    good, slowest = True, 0
    for i, d in enumerate(decks):
        g.press("R")
        slowest = max(slowest, g.settle())
        w = g.words()
        count = f"{i + 1}/{len(decks)}"
        bits, cols = g.pic()
        mb, mc = master(d["folder"], d["pics"][d["cover"]])
        ok = (g.z("page") == i + 1 and w[0] == d["title"].ljust(24 - len(count)) + count
              and w[1:4] == d["blurb"] and bits == mb and cols == mc)
        if not ok:
            r.append((False, f"page {i + 1}: {w}"))
        good &= ok
    r.append((good, f"right turns through all {len(decks)} decks: each title, blurb and cover picture is its own "
                    f"(the slowest page was whole {slowest + 6} frames after the push)"))
    g.press("R"); g.settle()
    r.append((g.z("page") == 0, "right from the last deck comes round to the title"))
    g.press("L"); g.settle()
    r.append((g.z("page") == len(decks), "and left from the title goes to the last deck"))
    g.press("R"); g.settle()
    g.press(fire=True); g.settle()
    r.append((g.z("page") == 1 and g.z("state") == 0, "fire on the title turns to the first deck"))

    # ---- a run of every deck
    for i, d in enumerate(decks):
        g.press(select=True); g.settle()            # out of the last run, back to the covers
        for _ in range(len(decks) + 2):
            if g.z("page") == i + 1:
                break
            g.press("R"); g.settle()
        rnd = random.Random(1983 + i)
        g.press(fire=True); g.settle()
        stats = list(d["start"])
        card, played, ok, why = 0, 0, True, ""
        names = "".join(x.ljust(6) for x in d["stats"])
        first = True
        while True:
            c = d["cards"][card]
            w = g.words()
            if not (g.z("state") == 1 and g.z("card") == card and w[0] == names and w[1:4] == c["text"]
                    and w[4:] == c["answers"] and g.stats() == stats and g.bar_rows() == model_bars(stats)):
                ok, why = False, f"card {c['id']}: state {g.z('state')}, card {g.z('card')}, stats {g.stats()} want {stats}, {w}"
                break
            bits, cols = g.pic()
            if (bits, cols) != master(d["folder"], d["pics"][c["pic"]]):
                ok, why = False, f"card {c['id']}: the picture is not {d['pics'][c['pic']]}"
                break
            if first:                               # fire before an answer is chosen does nothing
                g.press(fire=True); g.settle()
                if g.z("card") != card or g.stats() != stats:
                    ok, why = False, "fire with no answer chosen did something"
                    break
                first = False
            side = rnd.choice(("left", "right"))
            other = "right" if side == "left" else "left"
            g.press(other[0].upper()); g.settle()   # the other answer first, then the one wanted
            g.press(side[0].upper()); g.settle()
            fx = c[side]["fx"]
            pick, dim = d["colours"]["pick"], d["colours"]["dim"]
            want = (pick, dim) if side == "left" else (dim, pick)
            if (g.zone(39), g.zone(40)) != want or g.bar_rows() != model_bars(stats, fx) or g.stats() != stats:
                ok, why = False, f"card {c['id']}: choosing {side} gave colours {g.zone(39):02X} {g.zone(40):02X}, rows {g.bar_rows()[3]}"
                break
            g.press(fire=True); g.settle()
            played += 1
            stats = [min(STAT_MAX, max(0, v + f)) for v, f in zip(stats, fx)]
            end = None
            for s, v in enumerate(stats):
                if v == 0:
                    end = 2 * s; break
                if v == STAT_MAX:
                    end = 2 * s + 1; break
            if end is None and c[side]["next"] >= D.END_STORY:
                end = 8 + c[side]["next"] - D.END_STORY
            if end is not None:
                e = d["endings"][end]
                w = g.words()
                bits, cols = g.pic()
                if not (g.z("state") == 2 and g.z("ending") == end and w[1:] == e["lines"] and g.stats() == stats
                        and g.bar_rows() == model_bars(stats) and (bits, cols) == master(d["folder"], d["pics"][e["pic"]])):
                    ok, why = False, f"ending {end}: state {g.z('state')}, ending {g.z('ending')}, {w}"
                break
            card = c[side]["next"]
        kind = "won" if ok and end >= 8 else "lost"
        r.append((ok, f"{d['folder']}: {played} cards, every word, bar, mark, picture and stat as the deck says, "
                      f"and {kind} with ending {end}" if ok else f"{d['folder']}: {why}"))

    # ---- the switches
    g.press(fire=True); g.settle()
    r.append((g.z("state") == 1 and g.z("card") == 0 and g.stats() == decks[-1]["start"],
              "fire on an ending starts the deck again"))
    g.press("L"); g.settle()
    g.press(fire=True); g.settle()
    g.press(reset=True); g.settle()
    r.append((g.z("state") == 1 and g.z("card") == 0 and g.stats() == decks[-1]["start"] and g.z("sel") == 0,
              "RESET in a run starts the deck again"))
    g.press(select=True); g.settle()
    r.append((g.z("state") == 0 and g.z("page") == len(decks) and g.zone(37) == 0, "SELECT goes back to the deck's cover"))
    g.press(reset=True); g.settle()
    r.append((g.z("page") == 0 and g.words()[0] == model["title"]["heading"], "RESET on a cover goes to the title"))

    # ---- hammering the stick while pages draw
    for k in range(40):
        g.frame("R" if k % 4 < 2 else "", fire=(k % 7 == 0))
    g.settle()
    g.press(select=True); g.settle()
    p = g.z("page")
    want = model["title"]["heading"] if p == 0 else None
    w = g.words()
    r.append((g.z("state") == 0 and (w[0] == want if p == 0 else w[1:4] == decks[p - 1]["blurb"]),
              f"the stick hammered while pages draw: ends on page {p} with its own words"))

    g.finish(r)
    report(r)


if __name__ == "__main__":
    main()
