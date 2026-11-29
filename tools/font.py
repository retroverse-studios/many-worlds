"""The cartridge's font, written as the lab kit's text routine wants it.

    python3 tools/font.py OUT.inc

The kit draws characters in cells 4 dots wide, 24 to a line, from five
tables of 64 (ASCII 32 to 95), a nibble a row. Its own font puts 3 dots in
each cell, and at 3 dots an M, a W and an H are hard to tell apart.

This font is the kit's, with a wide M and W. Each is 5 dots across and
takes two cells: its left half is stored where `[` or `]` was, and its
right half where `\\` or `^` was. tools/deck.py swaps the halves in when it
packs a deck, and counts each M or W as two of a line's 24 cells.
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kit", "tools"))
from make_font import G as KIT  # noqa: E402

# A wide letter: 5 rows of 8 dots, the letter in dots 1 to 5.
WIDE = {
    "M": [".#...#..",
          ".##.##..",
          ".#.#.#..",
          ".#...#..",
          ".#...#.."],
    "W": [".#...#..",
          ".#...#..",
          ".#.#.#..",
          ".#.#.#..",
          "..#.#..."],
}
HALVES = {"M": "[\\", "W": "]^"}          # the two characters that stand for each wide letter

# Every character's rows as 4 dots, '#' lit. The kit's have a blank fourth dot.
G = {ch: [r + "." for r in rows] for ch, rows in KIT.items()}
for letter, (a, b) in HALVES.items():
    G[a] = [r[:4] for r in WIDE[letter]]
    G[b] = [r[4:] for r in WIDE[letter]]


def cells(text):
    """`text` as the characters the cartridge stores: one a cell."""
    return "".join(HALVES.get(ch, ch) for ch in text)


def uncells(stored):
    """And back: what the stored characters say."""
    for letter, pair in HALVES.items():
        stored = stored.replace(pair, letter)
    return stored


def row_bits(r):
    return sum(1 << (3 - i) for i, ch in enumerate(r) if ch == "#")


def main(path):
    with open(path, "w") as f:
        f.write("; made by tools/font.py. Do not edit.\n")
        f.write("; Five tables of 64, one per row of the characters ASCII 32-95, a nibble each.\n")
        for r in range(5):
            f.write(f"FontR{r}\n")
            vals = [row_bits(G[chr(code)][r]) for code in range(32, 96)]
            for i in range(0, 64, 16):
                f.write("        .byte " + ",".join(f"${v:02X}" for v in vals[i:i + 16]) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
