"""The Atari 2600's NTSC colours, as red, green and blue.

A colour is one byte: the hue in the high four bits, the brightness in bits
3 to 1. Bit 0 does nothing. So there are 16 hues of 8 brightnesses, 128 in
all. These values are close to what emulators show; a real television
differs from set to set.
"""

_HEX = """
000000 4a4a4a 6f6f6f 8e8e8e aaaaaa c0c0c0 d6d6d6 ececec
484800 69690f 86861d a2a22a bbbb35 d2d240 e8e84a fcfc54
7c2c00 904811 a26221 b47a30 c3903d d2a44a dfb755 ecc860
901c00 a33915 b55328 c66c3a d5824a e39759 f0aa67 fcbc74
940000 a71a1a b83232 c84848 d65c5c e46f6f f08080 fc9090
840064 97197a a8308f b846a2 c659b3 d46cc3 e07cd2 ec8ce0
500084 68199a 7d30ad 9246c0 a459d0 b56ce0 c57cee d48cfc
140090 331aa3 4e32b5 6848c6 7f5cd5 956fe3 a980f0 bc90fc
000094 181aa7 2d32b8 4248c8 545cd6 656fe4 7580f0 8490fc
001c88 183b9d 2d57b0 4272c2 548ad2 65a0e1 75b5ef 84c8fc
003064 185080 2d6d98 4288b0 54a0c5 65b7d9 75cceb 84e0fc
004030 18624e 2d8169 429e82 54b899 65d1ae 75e7c2 84fcd4
004400 1a661a 328432 48a048 5cba5c 6fd26f 80e880 90fc90
143c00 355f18 527e2d 6e9c42 87b754 9ed065 b4e775 c8fc84
303800 505916 6d762b 88923e a0ab4f b7c25f ccd86e e0ec7c
482c00 694d14 866a26 a28638 bb9f47 d2b656 e8cc63 fce070
""".split()

# NTSC[value] for every even value 0 to 254
NTSC = {}
for _i, _h in enumerate(_HEX):
    NTSC[(_i // 8) * 16 + (_i % 8) * 2] = (int(_h[0:2], 16), int(_h[2:4], 16), int(_h[4:6], 16))


def rgb(value):
    """The colour of byte `value` (bit 0 ignored)."""
    return NTSC[value & 0xFE]


def nearest(r, g, b, min_luma=0, max_luma=7):
    """The colour byte nearest to (r, g, b), among brightnesses min_luma to max_luma."""
    best, best_d = 0, None
    for v, (pr, pg, pb) in NTSC.items():
        if not (min_luma <= (v >> 1) & 7 <= max_luma):
            continue
        d = (pr - r) ** 2 * 3 + (pg - g) ** 2 * 4 + (pb - b) ** 2 * 2
        if best_d is None or d < best_d:
            best, best_d = v, d
    return best
