"""Screenshots of the cartridge for the landing page, as the eye sees them.

    python3 tools/shots.py            (after make; writes assets/*.png)

The title is shown as it powers on, in scanlines. The rest are the solid
picture, chosen with up on the title, because scanlines are hard to read in a
small copy. The solid picture draws half its columns each frame, so one frame of an emulator
shows half a picture. This runs the ROM in the atari-2600 checker (6502.ts,
with no window), saves two frames in a row at each moment wanted, and lays
one over the other. Then it stretches the result to a television's shape: a
dot is 12/7 as wide as a scanline is tall.

Needs Node and the checker: $ATARI_CHECK, or the atari-2600 skill's script.
"""
import json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECK = os.environ.get("ATARI_CHECK", os.path.expanduser("~/.claude/skills/atari-2600/scripts/check.mjs"))
ROM = os.path.join(ROOT, "build", "many-worlds.bin")
OUT = os.path.join(ROOT, "assets")
SOLID = ("up", 50)                  # on the title, before anything else


def run_rom(taps, shots, frames):
    """Run with taps [(button, frame)], and return {frame: picture} for each frame in shots."""
    with tempfile.TemporaryDirectory() as tmp:
        rom = os.path.join(tmp, "sv.bin")
        shutil.copy(ROM, rom)
        want = sorted({f for s in shots for f in (s, s + 1)})
        cmd = ["node", CHECK, rom, "--cart", "3E", "--frames", str(frames), "--shots", ",".join(map(str, want))]
        for b, f in taps:
            cmd += ["--tap", f"{b}@{f}-{f + 5}"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if "TIMING OK" not in res.stdout:
            sys.exit("the checker did not report steady timing:\n" + res.stdout + res.stderr)
        out = {}
        for s in shots:
            a = Image.open(os.path.join(tmp, f"sv-f{s}.png")).convert("RGB")
            b = Image.open(os.path.join(tmp, f"sv-f{s + 1}.png")).convert("RGB")
            im = ImageChops.lighter(a, b)
            lines = im.size[1] // 2                 # the checker saves 4 pixels a dot and 2 a line
            out[s] = im.resize((160, lines), Image.NEAREST).resize((800, lines * 800 * 7 // (160 * 12)), Image.NEAREST)
        return out


def tale_of(taps, frames):
    """The tale the last run of these taps was started from: the rules need it to know what follows."""
    with tempfile.TemporaryDirectory() as tmp:
        for ext in ("bin", "sym"):
            shutil.copy(ROM[:-3] + ext, os.path.join(tmp, "sv." + ext))
        cmd = ["node", CHECK, os.path.join(tmp, "sv.bin"), "--cart", "3E", "--frames", str(frames), "--watch", "tale"]
        for b, f in taps:
            cmd += ["--tap", f"{b}@{f}-{f + 5}"]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout
    found = re.findall(r"frame \d+: tale (?:= |\S+ -> )(\S+)", out)
    if not found:
        sys.exit("the checker did not show the tale:\n" + out)
    return int(found[-1], 0)


def main():
    if not os.path.exists(CHECK):
        sys.exit(f"the checker is not at {CHECK}: set ATARI_CHECK")
    decks = json.load(open(os.path.join(ROOT, "build", "gen", "decks.json")))["decks"]
    os.makedirs(OUT, exist_ok=True)
    made = []

    def save(im, name):
        im.save(os.path.join(OUT, name + ".png"), optimize=True)
        made.append(name)

    save(run_rom([], [80], 100)[80], "title")
    for i, d in enumerate(decks):
        name = d["folder"].split("-", 1)[1]
        taps = [SOLID] + [("right", 90 + 30 * k) for k in range(i + 1)]
        t = 90 + 30 * (i + 1)
        taps += [("fire", t + 40), ("left" if i % 2 else "right", t + 90)]
        got = run_rom(taps, [t + 30, t + 80, t + 130], t + 140)
        save(got[t + 30], f"cover-{name}")
        save(got[t + 130], f"card-{name}")
    # an ending: the third deck, always answering left. The rules say how many answers that takes.
    sys.path.insert(0, HERE)
    import deck as D
    taps = [SOLID, ("right", 90), ("right", 120), ("right", 150), ("fire", 200)]
    run, answers = D.Run(decks[2], tale_of(taps, 240)), 0
    while run.ending is None:
        run.answer("left")
        answers += 1
    t = 260
    for _ in range(answers):
        taps += [("left", t), ("fire", t + 30)]
        t += 70
    # and its code for a phone: push right, and give it time to be drawn
    taps += [("right", t + 40)]
    got = run_rom(taps, [t + 20, t + 110], t + 120)
    save(got[t + 20], "ending")
    save(got[t + 110], "code")
    print(f"{len(made)} pictures in assets/: {', '.join(made)}")


if __name__ == "__main__":
    main()
