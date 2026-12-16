"""Check that the scanline picture shows what the solid picture shows.

    python3 tests/test_display.py     (after make; needs Node and the checker, as tools/shots.py does)

The picture can be drawn in two ways, chosen on the title with up or down
(src/cart_fixed.inc, SvKernel). Solid draws half the 8-dot strips on each
frame. Scanlines draws every strip on every frame: the even strips on each
row's top line and the odd strips on its bottom line.

This plays the same game twice in the atari-2600 checker's emulator, once
each way, and compares the television pictures at a cover, a card, a card
with an answer chosen, and the title:

- solid: two frames in a row, laid over each other, are the whole picture;
- scanlines: one frame is the whole picture, and the next frame is the same;
- row by row, the two lines of the scanline picture laid over each other
  are the solid picture's row, dot for dot and colour for colour.

On the title the display line itself differs (it names the picture), so
its rows are left out there.
"""
import os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECK = os.environ.get("ATARI_CHECK", os.path.expanduser("~/.claude/skills/atari-2600/scripts/check.mjs"))
ROM = os.path.join(ROOT, "build", "many-worlds.bin")
OPT_ROWS = range(68, 74)            # the title's fourth line, which names the picture, and the gap under it

# frame: what is on show then
MOMENTS = {150: "the title", 240: "a cover", 330: "a card", 420: "a card with an answer chosen"}
TAPS = [("right", 160), ("fire", 250), ("right", 340)]
UP = ("up", 60)                     # on the title, before anything else: solid
FRAMES = 440


def run(taps):
    """{frame: (picture, the next frame's picture)}, each 160 dots by the frame's lines."""
    with tempfile.TemporaryDirectory() as tmp:
        rom = os.path.join(tmp, "mw.bin")
        shutil.copy(ROM, rom)
        want = sorted({f for s in MOMENTS for f in (s, s + 1)})
        cmd = ["node", CHECK, rom, "--cart", "3E", "--frames", str(FRAMES), "--shots", ",".join(map(str, want))]
        for b, f in taps:
            cmd += ["--tap", f"{b}@{f}-{f + 5}"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if "TIMING OK" not in res.stdout:
            sys.exit("the checker did not report steady timing:\n" + res.stdout + res.stderr)

        def load(f):
            im = Image.open(os.path.join(tmp, f"mw-f{f}.png")).convert("RGB")
            return im.resize((160, im.size[1] // 2), Image.NEAREST)   # the checker saves 4 pixels a dot, 2 a line
        return {s: (load(s), load(s + 1)) for s in MOMENTS}


def lines(im):
    px = im.load()
    return [tuple(px[x, y] for x in range(160)) for y in range(im.size[1])]


def over(a, b):
    return tuple(tuple(max(p, q) for p, q in zip(m, n)) for m, n in zip(a, b))


def main():
    if not os.path.exists(CHECK):
        sys.exit(f"the checker is not at {CHECK}: set ATARI_CHECK")
    solid, scan = run([UP] + TAPS), run(TAPS)
    black = ((0, 0, 0),) * 160
    results = []
    for f, what in MOMENTS.items():
        s = lines(ImageChops.lighter(*solid[f]))
        a, b = lines(scan[f][0]), lines(scan[f][1])
        lit = [y for y, row in enumerate(s) if row != black]
        if not lit:
            results.append((False, f"{what}: the solid picture is black"))
            continue
        # The picture's 80 rows are 160 lines. Find where they start from the lit lines: an even
        # number of lines above the first lit one, since every row is two lines.
        halves = [lines(im) for im in solid[f]]
        flick = any(halves[0][y] != halves[1][y] for y in lit)
        steady = a == b
        top = None
        for t in range(max(0, lit[-1] - 159), lit[0] + 1):
            if all(s[t + 2 * r] == s[t + 2 * r + 1] for r in range(80) if t + 2 * r + 1 < len(s)):
                top = t
                break
        if top is None:
            results.append((False, f"{what}: cannot find the solid picture's rows"))
            continue
        rows = [r for r in range(80) if not (f == 150 and r in OPT_ROWS)]
        wrong = [r for r in rows if over(a[top + 2 * r], a[top + 2 * r + 1]) != s[top + 2 * r]]
        outside = [y for y in range(len(a)) if not top <= y < top + 160 and a[y] != black]
        halfrows = sum(1 for r in rows if a[top + 2 * r] != a[top + 2 * r + 1])
        ok = steady and flick and not wrong and not outside and halfrows > 0
        text = (f"{what}: scanlines show the solid picture's {len(rows)} rows dot for dot and colour for colour, "
                f"the same on two frames in a row" if ok else
                f"{what}: rows that differ {wrong[:8]}, lines lit outside the picture {outside[:8]}, "
                f"scanline frames alike {steady}, solid frames differ {flick}, rows split over two lines {halfrows}")
        results.append((ok, text))
    for ok, text in results:
        print(("  ok    " if ok else "  FAIL  ") + text)
    print("ALL PASS" if all(ok for ok, _ in results) else "SOMETHING FAILED")
    sys.exit(0 if all(ok for ok, _ in results) else 1)


if __name__ == "__main__":
    main()
