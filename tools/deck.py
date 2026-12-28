"""The deck compiler for Many Worlds, and the rules of the game in Python.

    python3 tools/deck.py build OUTDIR      write decks.bin, deck_dir.inc and decks.json
    python3 tools/deck.py check [FILE]      read and check every deck, or one deck file

Reads title/page.toml and every decks/*/deck.toml, in folder-name order, and
packs them into 2K slices for the cartridge. docs/adding-a-deck.md describes
the deck file. Every limit is checked here, with a message that says which
deck and which card.

`Run` further down is the game's rule book: how an answer moves the stats,
sets a flag and picks the next card. The cartridge does the same sums;
tests/test_game.py holds it to them, and tools/sim.py uses them to play.

What a deck becomes, in slices of 2,048 bytes:

  the info slice   0  the first card slice        1  the first picture slice
                   2  four colours: the question, the answer chosen, the
                      answers before one is chosen, the answer not chosen
                   6  the four stats' hues       10  the cover picture
                  11  how many cards             12  the finale
                  13  how many cards a run draws before the finale
                  14  the four stats at the start
                  18  four icons of five rows    40  the stats' names, 6 cells each
                  64  the cover's five lines of 24
                 184  twelve endings of five lines: stat 1 low, stat 1 high, ...
                      stat 4 high, then four story endings
                1624  each ending's picture
                1640  a byte a card: bit 7 it is in the pool, bit 6 it needs a
                      flag, bit 5 set (or clear), bits 0-2 which flag
  card slices     16 cards of 128 bytes: picture, left effects (2 bytes, a
                  signed nibble a stat), right effects, left next, right next,
                  the flags the answers set (left in the high nibble, 15 for
                  none), then 5 lines of 24: the question, the two answers
  picture slices  4 pictures of 325 bytes: 12 columns of 25 rows, bottom row
                  first, then the 25 rows' colours, bottom first
"""
import glob, json, os, random, sys, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from art import load_master, W as PW, H as PH  # noqa: E402
from font import cells, uncells                 # noqa: E402
from icons import ICONS, icon_bytes             # noqa: E402

SLICE = 2048
COLS = 24                       # cells across. An M or a W takes two
FIRST_SLICE = 3                 # 0 the game, 1 the kit's multiply tables, 2 the kit's data slice
I_COLOURS, I_HUES, I_COVER, I_NCARDS, I_FINALE, I_LENGTH, I_START, I_ICONS = 2, 6, 10, 11, 12, 13, 14, 18
I_NAMES, I_BLURB, I_ENDS, I_ENDPIC, I_CARDINFO = 40, 64, 184, 1624, 1640
BLOCK = 120                     # 5 lines of 24
CARD = 128
PIC = 12 * PH + PH              # 325
STAT_MAX = 20
LATE = 4                        # with this many draws left or fewer, every effect is bigger by the stakes
MAX_CARDS = 32
MOST_ANSWERS = 15               # a run's answers are kept in two bytes: src/game_zp.inc
NEXT_DRAW = 0xE0                # a "next card" of $E0: draw one from the pool
END_STORY = 0xF0                # $F0 to $F3: story ending 0 to 3
NO_FLAG = 15
DEFAULT_COLOURS = {"text": 0x0E, "pick": 0x1E, "idle": 0x0A, "dim": 0x04}
COLOUR_ORDER = ("text", "pick", "idle", "dim")
DEFAULT_HUES = [0x40, 0x10, 0xC0, 0x80]     # red, gold, green, blue
DEFAULT_ICONS = ["bolt", "coin", "folk", "book"]
SWAPS = {"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-", "…": "..."}
LEGAL = set(chr(c) for c in range(32, 91)) | {"_"}      # [ \ ] ^ are the halves of M and W


class DeckError(Exception):
    pass


TOO_LONG = []                   # words that do not fit: gathered, so one run names them all


# ---------------------------------------------------------------- words
def clean(text, where):
    for a, b in SWAPS.items():
        text = text.replace(a, b)
    text = " ".join(text.upper().split())
    for ch in text:
        if ch not in LEGAL:
            raise DeckError(f"{where}: the character {ch!r} is not in the cartridge's font "
                            "(capitals, digits and ! \" # $ % & ' ( ) * + , - . / : ; < = > ? @ _)")
    return text


def width(text):
    """How many of a line's 24 cells the words take."""
    return len(cells(text))


def pad(text):
    return cells(text) + " " * (COLS - width(text))


def wrap(text, where, lines=3):
    """Words wrapped to `lines` lines of 24 cells, as the cartridge stores them."""
    out, cur = [], ""
    for word in clean(text, where).split(" "):
        if width(word) > COLS:
            raise DeckError(f"{where}: the word {word!r} is longer than a line")
        if not cur:
            cur = word
        elif width(cur) + 1 + width(word) <= COLS:
            cur += " " + word
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    if len(out) > lines:
        over = sum(width(x) + 1 for x in out[lines:])
        TOO_LONG.append(f"{where}: needs {len(out)} lines of {COLS} and there are {lines}. "
                        f"Cut about {over} characters (an M or a W counts as two): {text!r}")
        out = out[:lines]
    return [pad(x) for x in out] + [" " * COLS] * (lines - len(out))


def centre(text, where):
    text = clean(text, where)
    if width(text) > COLS:
        TOO_LONG.append(f"{where}: {text!r} takes {width(text)} cells and a line is {COLS}")
        return " " * COLS
    left = (COLS - width(text)) // 2
    left -= left % 2            # text is drawn in pairs of cells
    return (" " * left + cells(text)).ljust(COLS)


def two_ends(left, right, where):
    """`left` at the left of a line and `right` at its right."""
    left, right = clean(left, where), clean(right, where)
    if width(left) + 1 + width(right) > COLS:
        TOO_LONG.append(f"{where}: {left!r} and {right!r} do not fit one line")
        return " " * COLS
    return cells(left) + " " * (COLS - width(left) - width(right)) + cells(right)


def answer_lines(left, right, where):
    out = []
    for side, text in (("left", left), ("right", right)):
        if width(text) > COLS - 2:
            TOO_LONG.append(f"{where}: the {side} answer {text!r} takes {width(text)} cells and {COLS - 2} fit "
                            "(an M or a W counts as two)")
            text = ""
        out.append(pad("< " + text) if side == "left" else (cells(text) + " >").rjust(COLS))
    return out


def parse_effects(text, stats, where):
    """'ARMY+2 GOLD-1' to four numbers."""
    fx = [0, 0, 0, 0]
    for part in text.upper().split():
        for sign in "+-":
            if sign in part:
                name, _, num = part.partition(sign)
                break
        else:
            raise DeckError(f"{where}: {part!r} is not an effect. Write them like {stats[0]}+2 {stats[1]}-1")
        hits = [i for i, s in enumerate(stats) if s.startswith(name)] if name else []
        if len(hits) != 1:
            raise DeckError(f"{where}: {name!r} is not one of the stats {', '.join(stats)}")
        try:
            n = int(num)
        except ValueError:
            raise DeckError(f"{where}: {part!r} needs a number after the {sign}")
        if not 1 <= n <= 6:
            raise DeckError(f"{where}: {part!r}: an effect is 1 to 6")
        fx[hits[0]] += n if sign == "+" else -n
    return fx


# ---------------------------------------------------------------- a deck file
def load_deck(path, number=1, of=1):
    folder = os.path.dirname(os.path.abspath(path))
    name = os.path.basename(folder)
    with open(path, "rb") as f:
        try:
            d = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise DeckError(f"{path}: {e}")
    w = lambda what: f"{name}, {what}"
    title = clean(d.get("title", ""), w("title"))
    if not 1 <= width(title) <= 18:
        raise DeckError(f"{w('title')}: {title!r} must take 1 to 18 cells")
    stats = [clean(s, w("stats")) for s in d.get("stats", [])]
    if len(stats) != 4 or any(not 1 <= width(s) <= 6 for s in stats) or len(set(stats)) != 4:
        raise DeckError(f"{w('stats')}: four different names of up to 6 cells (an M or a W is two), not {stats}")
    icons = d.get("icons", DEFAULT_ICONS)
    if len(icons) != 4 or any(i not in ICONS for i in icons):
        raise DeckError(f"{w('icons')}: four of {', '.join(sorted(ICONS))}")
    start = d.get("start", [10, 10, 10, 10])
    if len(start) != 4 or any(not 3 <= v <= STAT_MAX - 3 for v in start):
        raise DeckError(f"{w('start')}: four numbers from 3 to {STAT_MAX - 3}")
    colours, hues = dict(DEFAULT_COLOURS), list(DEFAULT_HUES)
    for k, v in d.get("colours", {}).items():
        if k == "stats":
            if len(v) != 4 or any(not 0 <= h <= 255 for h in v):
                raise DeckError(f"{w('colours')}: stats is four colours")
            hues = [h & 0xF0 for h in v]
        elif k in colours and 0 <= v <= 255:
            colours[k] = v
        else:
            raise DeckError(f"{w('colours')}: {k} = {v}: the names are {', '.join(COLOUR_ORDER)} and stats")

    pics, pic_index = [], {}

    def pic(pname, what):
        if pname not in pic_index:
            p = os.path.join(folder, "art", pname + ".png")
            if not os.path.exists(p):
                raise DeckError(f"{w(what)}: no picture art/{pname}.png")
            try:
                bits, cols = load_master(p)
            except ValueError as e:
                raise DeckError(str(e))
            pic_index[pname] = len(pics)
            pics.append({"name": pname, "bits": bits, "colours": cols})
        return pic_index[pname]

    cover = pic(d.get("cover", "cover"), "cover")
    blurb = wrap(d.get("blurb", ""), w("blurb"), 2)

    cards_in = d.get("card", [])
    if not 2 <= len(cards_in) <= MAX_CARDS:
        raise DeckError(f"{name}: a deck has 2 to {MAX_CARDS} cards, not {len(cards_in)}")
    ids = {}
    for i, c in enumerate(cards_in):
        cid = c.get("id", f"card{i + 1}")
        if cid in ids:
            raise DeckError(f"{name}: two cards are called {cid!r}")
        ids[cid] = i
    e = d.get("endings", {})
    wins = e.get("win", [])
    if isinstance(wins, str):
        wins = [wins]
    if not 1 <= len(wins) <= 4:
        raise DeckError(f"{w('endings')}: win is 1 to 4 endings")
    finale = d.get("finale", cards_in[-1].get("id", f"card{len(cards_in)}"))
    if finale not in ids:
        raise DeckError(f"{w('finale')}: {finale!r} is not a card")
    finale = ids[finale]

    flags = {}

    def flag(fname, what):
        if fname not in flags:
            if len(flags) == 8:
                raise DeckError(f"{w(what)}: a deck has 8 flags and {fname!r} would be the ninth")
            flags[fname] = len(flags)
        return flags[fname]

    cards, linked = [], set()
    for i, c in enumerate(cards_in):
        cid = c.get("id", f"card{i + 1}")
        what = f"card {cid!r}"
        sides = []
        for side in ("left", "right"):
            s = c.get(side)
            if not isinstance(s, list) or not 2 <= len(s) <= 3:
                raise DeckError(f"{w(what)}: {side} = [\"ANSWER\", \"EFFECTS\"], with \"to:card set:flag\" third if wanted")
            fx = parse_effects(s[1], stats, w(f"{what}, {side}"))
            if not any(fx):
                raise DeckError(f"{w(what)}: the {side} answer changes nothing. Every answer should cost something")
            nxt, sets = NEXT_DRAW, NO_FLAG
            for token in (s[2].split() if len(s) == 3 else []):
                kind, _, val = token.partition(":")
                if not val:
                    kind, val = "to", kind
                if kind == "set":
                    sets = flag(val, what)
                elif kind == "to" and val in ids:
                    nxt = ids[val]
                    linked.add(nxt)
                elif kind == "to" and val.startswith("win") and 1 <= int(val[3:] or 1) <= len(wins):
                    nxt = END_STORY + int(val[3:] or 1) - 1
                else:
                    raise DeckError(f"{w(what)}: {token!r}: write to:CARD, to:win, to:win2 ... or set:FLAG")
            sides.append({"label": clean(s[0], w(what)), "fx": fx, "next": nxt, "set": sets})
        req = None
        if "needs" in c:
            n = c["needs"]
            req = [flag(n.lstrip("!"), what), 0 if n.startswith("!") else 1]
        cards.append({
            "id": cid, "pic": pic(c.get("art", "cover"), what), "req": req, "pool": c.get("pool"),
            "lines": wrap(c.get("text", ""), w(what)) + answer_lines(sides[0]["label"], sides[1]["label"], w(what)),
            "left": sides[0], "right": sides[1],
        })
    # A linked card with a need passes on to the card after it when the need is not met:
    # that card is part of the story too, not of the pool.
    for i in sorted(linked | {finale}):
        while cards[i]["req"] is not None:
            i += 1
            if i == len(cards):
                raise DeckError(f"{name}: the last card needs a flag, and a card that is led to must be "
                                "followed by one that needs nothing")
            linked.add(i)
    for i, c in enumerate(cards):
        if c["pool"] is None:
            c["pool"] = i != 0 and i != finale and i not in linked
    pool = sum(1 for c in cards if c["pool"])
    length = d.get("length", min(8, pool))
    if not 0 <= length <= pool:
        raise DeckError(f"{w('length')}: {length} cards a run, and the pool has {pool}")
    for side in ("left", "right"):
        if cards[finale][side]["next"] == NEXT_DRAW:
            raise DeckError(f"{w('finale')}: the finale's {side} answer must say where it goes: to:win, or to:a card")
    used = {c["req"][0] for c in cards if c["req"]}
    never = [n for n, b in flags.items() if b in used and not any(c[s]["set"] == b for c in cards for s in ("left", "right"))]
    if never:
        raise DeckError(f"{name}: no answer sets the flag {', '.join(never)}")

    low, high = e.get("low", []), e.get("high", [])
    if len(low) != 4 or len(high) != 4:
        raise DeckError(f"{w('endings')}: low and high each need four endings, one a stat")
    doom, win_pic = pic(e.get("doom_art", "doom"), "endings"), pic(e.get("win_art", "win"), "endings")
    again = two_ends("FIRE: AGAIN", "SELECT: OUT", w("endings"))
    endings = []
    for s in range(4):
        for which, texts, head in (("low", low, f"NO {stats[s]} LEFT"), ("high", high, f"TOO MUCH {stats[s]}")):
            endings.append({"kind": which, "stat": s, "pic": doom,
                            "lines": wrap(texts[s], w(f"endings, {which} {stats[s]}")) + [centre(head, w("endings")), again]})
    for n in range(4):
        text = wins[n] if n < len(wins) else wins[0]
        endings.append({"kind": "win", "pic": win_pic,
                        "lines": wrap(text, w(f"endings, win {n + 1}")) + [centre("* YOU MADE IT *", w("endings")), again]})

    count = f"{number}/{of}"
    cover_lines = ([two_ends(title, count, w("title"))] + blurb
                   + [centre("KEEP BARS OFF BOTH ENDS", w("cover")), two_ends("< > WORLDS", "FIRE: PLAY", w("cover"))])
    return {"folder": name, "title": title, "stats": stats, "icons": icons, "start": start, "colours": colours,
            "hues": hues, "cover": cover, "cover_lines": cover_lines, "cards": cards, "endings": endings,
            "pics": pics, "wins": len(wins), "length": length, "finale": finale, "flags": flags}


# ---------------------------------------------------------------- the rules
def lfsr_step(v, sel):
    """The byte that picks the next card: the answer goes in, then one turn of an LFSR."""
    v = (v + sel) & 0xFF
    carry = v & 1
    v >>= 1
    return v ^ 0xB8 if carry else v


class Run:
    """One run of a deck, by the cartridge's rules. `tale` is the byte it starts from, 0 to 255:
    the cartridge takes its frame count when fire is pressed. Same tale, same answers, same run.
    `stakes` is what a run's last draws add to every effect: 1, or 2 with the left difficulty at A."""

    def __init__(self, deck, tale, stakes=1):
        self.stakes = stakes
        self.d = deck
        self.stats = list(deck["start"])
        self.flags = 0
        self.seen = set()
        self.drawn = 0
        self.lfsr = tale
        self.ending = None
        self.enter(0)

    def enter(self, card):
        self.card = card
        self.seen.add(card)

    def fits(self, c):
        req = self.d["cards"][c]["req"]
        return req is None or ((self.flags >> req[0]) & 1) == req[1]

    def gate(self, c):
        while not self.fits(c):
            c += 1
        return c

    def draw(self):
        """The next card from the pool: of those that can be shown, the one the
        LFSR's byte picks. Each is as likely as any other, wherever it is in the file."""
        if self.drawn < self.d["length"]:
            can = [c for c, card in enumerate(self.d["cards"]) if c not in self.seen and card["pool"] and self.fits(c)]
            if can:
                self.drawn += 1
                return can[self.lfsr % len(can)]
        return self.gate(self.d["finale"])

    def fx(self, side):
        """What an answer to the card on show does to the four stats, late raise and all."""
        up = self.stakes if self.d["length"] - self.drawn <= LATE else 0
        return [f + up if f > 0 else f - up if f < 0 else 0 for f in self.d["cards"][self.card][side]["fx"]]

    def answer(self, side):
        """Commit 'left' or 'right'. Sets self.ending (0-11) if the run is over."""
        a = self.d["cards"][self.card][side]
        self.stats = [min(STAT_MAX, max(0, v + f)) for v, f in zip(self.stats, self.fx(side))]
        for s, v in enumerate(self.stats):
            if v == 0 or v == STAT_MAX:
                self.ending = 2 * s + (1 if v else 0)
                return
        if a["set"] != NO_FLAG:
            self.flags |= 1 << a["set"]
        self.lfsr = lfsr_step(self.lfsr, 1 if side == "left" else 2)
        if a["next"] >= END_STORY:
            self.ending = 8 + a["next"] - END_STORY
        elif a["next"] == NEXT_DRAW:
            self.enter(self.draw())
        else:
            self.enter(self.gate(a["next"]))


def explore(deck, runs=3000, seed=2600):
    """Play many runs with a coin. Returns (cards never shown, runs that never ended, answers in the longest)."""
    rnd = random.Random(seed)
    shown, stuck, longest = set(), 0, 0
    for _ in range(runs):
        r = Run(deck, rnd.randrange(256))
        for n in range(100):
            shown.add(r.card)
            r.answer(rnd.choice(("left", "right")))
            longest = max(longest, n + 1)
            if r.ending is not None:
                break
        else:
            stuck += 1
    return [c["id"] for i, c in enumerate(deck["cards"]) if i not in shown], stuck, longest


# ---------------------------------------------------------------- packing
def load_title():
    folder = os.path.join(ROOT, "title")
    with open(os.path.join(folder, "page.toml"), "rb") as f:
        d = tomllib.load(f)
    bits, cols = load_master(os.path.join(folder, "logo.png"))
    lines = ([centre(d["heading"], "title, heading")] + wrap(d["blurb"], "title, blurb", 2)
             + [centre(d["scanlines"], "title, scanlines"), two_ends("< > WORLDS", "FIRE: PLAY", "title")])
    colours = dict(DEFAULT_COLOURS)
    colours.update(d.get("colours", {}))
    # The fourth line says which picture is on, and up or down changes it. So the title has its words twice.
    solid = lines[:3] + [centre(d["solid"], "title, solid")] + lines[4:]
    return {"lines": lines, "solid": solid, "colours": colours,
            "pic": {"name": "logo", "bits": bits, "colours": cols}}


def pic_bytes(p):
    out = bytearray()
    for col in range(12):
        for i in range(PH):
            row = p["bits"][PH - 1 - i]
            b = 0
            for bit in range(8):
                b = (b << 1) | row[col * 8 + bit]
            out.append(b)
    for i in range(PH):
        out.append(p["colours"][PH - 1 - i])
    assert len(out) == PIC
    return out


def nib(v):
    return v & 0x0F


def pack(title, decks):
    """All the slices, as bytes, and each page's info slice."""
    slices, page_slices = [], []

    def new_slice():
        slices.append(bytearray([0xFF]) * SLICE)
        return FIRST_SLICE + len(slices) - 1, slices[-1]

    def put_pics(pics):
        first = None
        for i in range(0, len(pics), 4):
            n, s = new_slice()
            first = n if first is None else first
            for k, p in enumerate(pics[i:i + 4]):
                s[k * PIC:(k + 1) * PIC] = pic_bytes(p)
        return first

    def text(s, at, lines):
        for i, line in enumerate(lines):
            assert len(line) == COLS, line
            s[at + i * COLS:at + (i + 1) * COLS] = line.encode("ascii")

    def colours(s, c):
        s[I_COLOURS:I_COLOURS + 4] = bytes(c[k] for k in COLOUR_ORDER)

    # page 0: the title. No cards, and no stats: its hues are black.
    n, s = new_slice()
    page_slices.append(n)
    s[1] = put_pics([title["pic"]])
    colours(s, title["colours"])
    s[I_HUES:I_HUES + 4] = bytes(4)
    s[I_COVER] = 0
    s[I_NCARDS] = 0
    s[I_ICONS:I_ICONS + 20] = bytes(20)
    text(s, I_NAMES, [" " * COLS])
    text(s, I_BLURB, title["lines"])
    text(s, I_ENDS, title["solid"])     # the title has no endings: its words when the picture is solid

    for d in decks:
        n, s = new_slice()
        page_slices.append(n)
        cards = d["cards"]
        card_slices = [new_slice() for _ in range((len(cards) + 15) // 16)]
        s[0] = card_slices[0][0]
        s[1] = put_pics(d["pics"])
        colours(s, d["colours"])
        s[I_HUES:I_HUES + 4] = bytes(d["hues"])
        s[I_COVER] = d["cover"]
        s[I_NCARDS] = len(cards)
        s[I_LENGTH] = d["length"]
        s[I_FINALE] = d["finale"]
        s[I_START:I_START + 4] = bytes(d["start"])
        for k, icon in enumerate(d["icons"]):
            s[I_ICONS + 5 * k:I_ICONS + 5 * k + 5] = bytes(icon_bytes(icon))
        text(s, I_NAMES, ["".join(cells(x).ljust(6) for x in d["stats"])])
        text(s, I_BLURB, d["cover_lines"])
        for e, end in enumerate(d["endings"]):
            text(s, I_ENDS + e * BLOCK, end["lines"])
            s[I_ENDPIC + e] = end["pic"]
        for i, c in enumerate(cards):
            info = 0x80 if c["pool"] else 0
            if c["req"]:
                info |= 0x40 | (0x20 if c["req"][1] else 0) | c["req"][0]
            s[I_CARDINFO + i] = info
            cs = card_slices[i // 16][1]
            at = (i % 16) * CARD
            L, R = c["left"], c["right"]
            cs[at:at + 8] = bytes([c["pic"],
                                   nib(L["fx"][0]) << 4 | nib(L["fx"][1]), nib(L["fx"][2]) << 4 | nib(L["fx"][3]),
                                   nib(R["fx"][0]) << 4 | nib(R["fx"][1]), nib(R["fx"][2]) << 4 | nib(R["fx"][3]),
                                   L["next"], R["next"], L["set"] << 4 | R["set"]])
            text(cs, at + 8, c["lines"])
    return b"".join(slices), page_slices


def deck_files():
    return sorted(f for f in glob.glob(os.path.join(ROOT, "decks", "*", "deck.toml")))


def checked(deck):
    """Stop if the deck has a card no run reaches, or a run that never ends."""
    lost, stuck, longest = explore(deck)
    if stuck:
        raise DeckError(f"{deck['folder']}: {stuck} of 3000 runs went round for ever. Some card leads back to itself")
    if longest > MOST_ANSWERS and not stuck:
        raise DeckError(f"{deck['folder']}: a run had {longest} answers, and the cartridge keeps {MOST_ANSWERS} for its report")
    if lost:
        raise DeckError(f"{deck['folder']}: 3000 runs never showed these cards: {', '.join(lost)}")


def load_all():
    files = deck_files()
    if not files:
        raise DeckError("no decks: decks/NAME/deck.toml")
    title = load_title()
    decks = [load_deck(f, i + 1, len(files)) for i, f in enumerate(files)]
    if TOO_LONG:
        raise DeckError("\n            ".join(TOO_LONG))
    for d in decks:
        checked(d)
    return title, decks


def describe(d):
    pool = sum(1 for c in d["cards"] if c["pool"])
    return (f"  {d['folder']:<22} {len(d['cards']):>2} cards: {pool} in the pool, {d['length']} drawn a run; "
            f"{len(d['flags'])} flags, {len(d['pics'])} pictures, {d['wins']} good ending(s)")


def for_json(lines):
    return [uncells(x) for x in lines]


def main(argv):
    if len(argv) < 2 or argv[1] not in ("build", "check"):
        sys.exit(__doc__)
    try:
        if argv[1] == "check" and len(argv) > 2:         # one deck file, wherever it is
            d = load_deck(argv[2])
            if TOO_LONG:
                raise DeckError("\n            ".join(TOO_LONG))
            checked(d)
            print(describe(d))
            return
        title, decks = load_all()
        blob, page_slices = pack(title, decks)
    except DeckError as e:
        sys.exit(f"DECK ERROR  {e}")
    for d in decks:
        print(describe(d))
    used = FIRST_SLICE + len(blob) // SLICE
    print(f"  {len(decks)} decks in {len(blob) // SLICE} slices; slices {used} to 62 are free")
    if used > 63:
        sys.exit("DECK ERROR  the decks do not fit a 128K cartridge")
    if argv[1] == "build":
        out = argv[2]
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "decks.bin"), "wb") as f:
            f.write(blob)
        with open(os.path.join(out, "deck_dir.inc"), "w") as f:
            f.write("; Made by tools/deck.py. The carousel's pages: 0 is the title, then the decks.\n")
            f.write(f"NPAGES          = {len(page_slices)}\n")
            f.write(f"SV_DECK_SLICES  = {len(blob) // SLICE}\n")
            f.write("PageSlice       .byte " + ", ".join(str(n) for n in page_slices) + "\n")
        model = []
        for d in decks:
            m = {k: v for k, v in d.items() if k not in ("pics", "cards", "endings", "cover_lines")}
            m["pics"] = [p["name"] for p in d["pics"]]
            m["cover_lines"] = for_json(d["cover_lines"])
            m["cards"] = [c | {"lines": for_json(c["lines"])} for c in d["cards"]]
            m["endings"] = [e | {"lines": for_json(e["lines"])} for e in d["endings"]]
            model.append(m)
        with open(os.path.join(out, "decks.json"), "w") as f:
            json.dump({"title": {"lines": for_json(title["lines"]), "solid": for_json(title["solid"])}, "decks": model, "page_slices": page_slices}, f, indent=1)


if __name__ == "__main__":
    main(sys.argv)
