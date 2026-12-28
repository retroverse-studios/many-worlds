"""The report of a run: what its link holds after the #.

    python3 tools/report.py check        have the decks changed since the edition they are known by?

A run is decided by the deck, its tale, the difficulty and the answers, so
that is all a link carries. The report page (site/many-worlds in the reports
repo) has the decks, and plays the run again by the same rules.

The first letter is the game: B is Many Worlds. Then six bytes, six bits a
letter, in the letters of SAFE:

  0      the edition of the decks (EDITION, below)
  1      the world, 0 for the first on the carousel (high 4 bits), difficulty A (bit 3)
  2      the tale: `tale` on the console
  3, 4   the answers, high byte first: a 1, and then a bit an answer, 0 for left
         and 1 for right, the last answer in the lowest bit. There is room for
         15, and the longest run in these decks is 12
  5      a check: CHECK and the five bytes before it, added up, the low 8 bits

That is nine letters in all.

**The edition.** A report made today has to read the same in a year. If a
card's words or effects change, or a card is added, the same answers would
tell another story. So the page keeps every edition of the decks it was ever
given, and a link says which it was played with. When a release has different
decks: give EDITION the next number, add its fingerprint to EDITIONS, and run
`make worlds` in the reports repo. `check` stops a release that forgot.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck as D  # noqa: E402
from font import uncells  # noqa: E402
from icons import icon_bytes  # noqa: E402
from palette import rgb  # noqa: E402

SAFE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
GAME = "B"
CHECK = 0xA5
MOST = 15                               # answers
EDITION = 1
EDITIONS = {1: ("0.4.1", "b36234752197e2c5")}  # the build, and the fingerprint of its decks


def pack(world, tale, stakes, answers, edition=EDITION):
    """answers: 'left' and 'right', in order. stakes: 1 at difficulty B, 2 at A."""
    assert 0 < len(answers) <= MOST
    bits = 1
    for a in answers:
        bits = bits << 1 | (a == "right")
    out = [edition, world << 4 | (stakes == 2) << 3, tale, bits >> 8, bits & 255]
    out.append((CHECK + sum(out)) & 255)
    flat = "".join(f"{v:08b}" for v in out)
    return GAME + "".join(SAFE[int(flat[i:i + 6], 2)] for i in range(0, 48, 6))


def words(lines):
    return " ".join(" ".join(uncells(x).split()) for x in lines).strip()


def hexes(colour):
    return "%02x%02x%02x" % rgb(colour)


def edition_data(decks):
    """Everything the page needs to play and draw a run: the decks' words, rules and pictures."""
    worlds = []
    for d in decks:
        names = {b: n for n, b in d["flags"].items()}
        worlds.append({
            "folder": d["folder"][3:], "title": d["title"], "blurb": words(d["cover_lines"][1:3]), "stats": d["stats"],
            "hues": [hexes(h | 0x04) for h in d["hues"]], "icons": [icon_bytes(i) for i in d["icons"]],
            "start": d["start"], "length": d["length"], "finale": d["finale"], "wins": d["wins"], "cover": d["cover"],
            "cards": [{"id": c["id"], "pic": c["pic"], "q": words(c["lines"][:3]), "a": [c[s]["label"] for s in ("left", "right")],
                       "fx": [c[s]["fx"] for s in ("left", "right")], "next": [c[s]["next"] for s in ("left", "right")],
                       "set": [c[s]["set"] for s in ("left", "right")], "req": c["req"], "pool": bool(c["pool"])} for c in d["cards"]],
            "endings": [{"kind": e["kind"], "stat": e.get("stat"), "pic": e["pic"], "text": words(e["lines"][:3])} for e in d["endings"]],
            "pics": [{"rows": ["%024x" % int("".join(map(str, row)), 2) for row in p["bits"]], "colours": [hexes(c) for c in p["colours"]]} for p in d["pics"]],
            "flags": [names[b] for b in sorted(names)]})
    return worlds


def fingerprint(worlds):
    return hashlib.sha256(json.dumps(worlds, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]


def main():
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    got = fingerprint(edition_data(D.load_all()[1]))
    build, want = EDITIONS[EDITION]
    if got != want:
        sys.exit(f"The decks are not edition {EDITION} (build {build}) any more: {got}, not {want}. See the end of tools/report.py's notes.")
    print(f"  the decks are edition {EDITION}, build {build}")


if __name__ == "__main__":
    main()
