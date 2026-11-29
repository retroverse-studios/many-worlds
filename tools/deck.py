"""The deck compiler for SwipeVerse 2600.

    python3 tools/deck.py build OUTDIR      write decks.bin, deck_dir.inc and decks.json
    python3 tools/deck.py check             read and check every deck, write nothing

Reads title/page.toml and every decks/*/deck.toml, in folder-name order, and
packs them into 2K slices for the cartridge. docs/adding-a-deck.md describes
the deck file. Every limit is checked here, with a message that says which
deck and which card.

What a deck becomes, in slices of 2,048 bytes:

  the info slice   0  the first card slice        1  the first picture slice
                   2  six colours: stat names, bars, text, chosen answer,
                      answers, the answer not chosen
                   8  the cover picture           9  the four stats at the start
                  16  the title line             40  the stat names line
                  64  the cover's words: 5 lines of 24
                 184  twelve endings of 5 lines: stat 1 low, stat 1 high, ...
                      stat 4 high, then four story endings
                1624  each ending's picture
  card slices     16 cards of 128 bytes: picture, left effects (2 bytes, a
                  signed nibble a stat), right effects, left next, right next,
                  a spare byte, then 5 lines of 24: the question, the left
                  answer, the right answer
  picture slices  4 pictures of 468 bytes: 12 columns of 36 rows, bottom row
                  first, then the 36 rows' colours, bottom first
"""
import glob, json, os, sys, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from art import load_master, W as PW, H as PH  # noqa: E402

SLICE = 2048
COLS = 24                       # characters across
FIRST_SLICE = 3                 # 0 the game, 1 the kit's multiply tables, 2 the kit's data slice
I_COLOURS, I_COVER, I_START, I_NCARDS = 2, 8, 9, 13
I_TITLE, I_NAMES, I_BLURB, I_ENDS, I_ENDPIC = 16, 40, 64, 184, 1624
BLOCK = 120                     # 5 lines of 24
CARD = 128
PIC = 12 * PH + PH              # 468
STAT_MAX = 20
END_STORY = 0xF0                # a "next card" of $F0 to $F3 is story ending 0 to 3
DEFAULT_COLOURS = {"names": 0x0C, "bars": 0x1C, "text": 0x0E, "pick": 0x1E, "idle": 0x0A, "dim": 0x04}
COLOUR_ORDER = ("names", "bars", "text", "pick", "idle", "dim")
SWAPS = {"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-", "…": "..."}


class DeckError(Exception):
    pass


TOO_LONG = []                   # words that do not fit: gathered, so one run names them all


def clean(text, where):
    for a, b in SWAPS.items():
        text = text.replace(a, b)
    text = " ".join(text.upper().split())
    for ch in text:
        if not 32 <= ord(ch) <= 95:
            raise DeckError(f"{where}: the character {ch!r} is not in the cartridge's font "
                            "(capitals, digits and ! \" # $ % & ' ( ) * + , - . / : ; < = > ? @)")
    return text


def wrap(text, where, lines=3):
    """Words wrapped to `lines` lines of 24, each padded with spaces."""
    out, cur = [], ""
    for word in clean(text, where).split(" "):
        if len(word) > COLS:
            raise DeckError(f"{where}: the word {word!r} is longer than a line")
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= COLS:
            cur += " " + word
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    if len(out) > lines:
        over = sum(len(x) + 1 for x in out[lines:])
        TOO_LONG.append(f"{where}: needs {len(out)} lines of {COLS} and there are {lines}. "
                        f"Cut about {over} characters: {text!r}")
        out = out[:lines]
    return [x.ljust(COLS) for x in out] + [" " * COLS] * (lines - len(out))


def centre(text, where):
    text = clean(text, where)
    if len(text) > COLS:
        raise DeckError(f"{where}: {text!r} is {len(text)} characters and a line is {COLS}")
    left = (COLS - len(text)) // 2
    left -= left % 2            # text is drawn in pairs, so an even start reads the same on both halves
    return (" " * left + text).ljust(COLS)


def answer_lines(left, right, where):
    left, right = clean(left, where), clean(right, where)
    for side, text in (("left", left), ("right", right)):
        if len(text) > COLS - 2:
            TOO_LONG.append(f"{where}: the {side} answer {text!r} is {len(text)} characters and {COLS - 2} fit")
    return [("< " + left[:COLS - 2]).ljust(COLS), (right[:COLS - 2] + " >").rjust(COLS)]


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


def load_deck(folder):
    name = os.path.basename(folder)
    path = os.path.join(folder, "deck.toml")
    with open(path, "rb") as f:
        try:
            d = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise DeckError(f"{path}: {e}")
    w = lambda what: f"{name}, {what}"
    title = clean(d.get("title", ""), w("title"))
    if not 1 <= len(title) <= 18:
        raise DeckError(f"{w('title')}: {title!r} must be 1 to 18 characters")
    stats = [clean(s, w("stats")) for s in d.get("stats", [])]
    if len(stats) != 4 or any(not 1 <= len(s) <= 5 for s in stats) or len(set(stats)) != 4:
        raise DeckError(f"{w('stats')}: four different names of 1 to 5 characters, not {stats}")
    start = d.get("start", [10, 10, 10, 10])
    if len(start) != 4 or any(not 3 <= v <= STAT_MAX - 3 for v in start):
        raise DeckError(f"{w('start')}: four numbers from 3 to {STAT_MAX - 3}")
    colours = dict(DEFAULT_COLOURS)
    for k, v in d.get("colours", {}).items():
        if k not in colours or not 0 <= v <= 255:
            raise DeckError(f"{w('colours')}: {k} = {v}: the names are {', '.join(COLOUR_ORDER)}, each 0 to 255")
        colours[k] = v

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
    blurb = wrap(d.get("blurb", ""), w("blurb"))

    cards_in = d.get("card", [])
    if not 1 <= len(cards_in) <= 32:
        raise DeckError(f"{name}: a deck has 1 to 32 cards, not {len(cards_in)}")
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

    def target(t, i, what):
        if t is None:
            return i + 1 if i + 1 < len(cards_in) else END_STORY
        if t in ids:
            return ids[t]
        if t.startswith("win"):
            n = int(t[3:] or 1)
            if 1 <= n <= len(wins):
                return END_STORY + n - 1
        raise DeckError(f"{w(what)}: goes to {t!r}, which is not a card, nor win, win2 ... of the {len(wins)} written")

    cards = []
    for i, c in enumerate(cards_in):
        cid = c.get("id", f"card{i + 1}")
        what = f"card {cid!r}"
        sides = []
        for side in ("left", "right"):
            s = c.get(side)
            if not isinstance(s, list) or not 2 <= len(s) <= 3:
                raise DeckError(f"{w(what)}: {side} = [\"ANSWER\", \"EFFECTS\"] or [\"ANSWER\", \"EFFECTS\", \"next card\"]")
            fx = parse_effects(s[1], stats, w(f"{what}, {side}"))
            if not any(fx):
                raise DeckError(f"{w(what)}: the {side} answer changes nothing. Every answer should cost something")
            sides.append({"label": clean(s[0], w(what)), "fx": fx, "next": target(s[2] if len(s) == 3 else None, i, what)})
        cards.append({
            "id": cid,
            "pic": pic(c.get("art", "cover"), what),
            "text": wrap(c.get("text", ""), w(what)),
            "answers": answer_lines(sides[0]["label"], sides[1]["label"], w(what)),
            "left": sides[0], "right": sides[1],
        })

    low, high = e.get("low", []), e.get("high", [])
    if len(low) != 4 or len(high) != 4:
        raise DeckError(f"{w('endings')}: low and high each need four endings, one a stat")
    doom, win_pic = pic(e.get("doom_art", "doom"), "endings"), pic(e.get("win_art", "win"), "endings")
    endings = []
    for s in range(4):
        for which, texts, head in (("low", low, f"NO {stats[s]} LEFT"), ("high", high, f"TOO MUCH {stats[s]}")):
            endings.append({"kind": which, "stat": s, "pic": doom,
                            "lines": wrap(texts[s], w(f"endings, {which} {stats[s]}"))
                            + [centre(head, w("endings")), "FIRE: AGAIN  SELECT: OUT"]})
    for n in range(4):
        text = wins[n] if n < len(wins) else wins[0]
        endings.append({"kind": "win", "pic": win_pic,
                        "lines": wrap(text, w(f"endings, win {n + 1}"))
                        + [centre("* YOU MADE IT *", w("endings")), "FIRE: AGAIN  SELECT: OUT"]})

    deck = {"folder": name, "title": title, "stats": stats, "start": start, "colours": colours,
            "cover": cover, "blurb": blurb, "cards": cards, "endings": endings, "pics": pics, "wins": len(wins)}
    check_graph(deck)
    return deck


def check_graph(deck):
    """Every card can be reached, and every card can reach an ending."""
    cards = deck["cards"]
    seen, todo = {0}, [0]
    while todo:
        c = cards[todo.pop()]
        for side in ("left", "right"):
            n = c[side]["next"]
            if n < END_STORY and n not in seen:
                seen.add(n)
                todo.append(n)
    lost = [c["id"] for i, c in enumerate(cards) if i not in seen]
    if lost:
        raise DeckError(f"{deck['folder']}: no answer leads to these cards: {', '.join(lost)}")
    ends = {i for i, c in enumerate(cards) if c["left"]["next"] >= END_STORY or c["right"]["next"] >= END_STORY}
    grew = True
    while grew:
        grew = False
        for i, c in enumerate(cards):
            if i not in ends and (c["left"]["next"] in ends or c["right"]["next"] in ends):
                ends.add(i)
                grew = True
    stuck = [c["id"] for i, c in enumerate(cards) if i not in ends]
    if stuck:
        raise DeckError(f"{deck['folder']}: no path from these cards reaches a win: {', '.join(stuck)}")


def load_title():
    folder = os.path.join(ROOT, "title")
    with open(os.path.join(folder, "page.toml"), "rb") as f:
        d = tomllib.load(f)
    bits, cols = load_master(os.path.join(folder, "logo.png"))
    lines = wrap(d["blurb"], "title, blurb") + [centre(d["hint1"], "title"), centre(d["hint2"], "title")]
    colours = dict(DEFAULT_COLOURS)
    colours.update(d.get("colours", {}))
    return {"heading": centre(d["heading"], "title, heading"), "lines": lines, "colours": colours,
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
        s[I_COLOURS:I_COLOURS + 6] = bytes(c[k] for k in COLOUR_ORDER)

    # page 0: the title
    n, s = new_slice()
    page_slices.append(n)
    s[1] = put_pics([title["pic"]])
    colours(s, title["colours"])
    s[I_COVER] = 0
    text(s, I_TITLE, [title["heading"]])
    text(s, I_BLURB, title["lines"])

    for di, d in enumerate(decks):
        n, s = new_slice()
        page_slices.append(n)
        d["info_slice"] = n
        cards = d["cards"]
        card_slices = [new_slice() for _ in range((len(cards) + 15) // 16)]
        s[0] = card_slices[0][0]
        s[1] = put_pics(d["pics"])
        colours(s, d["colours"])
        s[I_COVER] = d["cover"]
        s[I_START:I_START + 4] = bytes(d["start"])
        s[I_NCARDS] = len(cards)
        count = f"{di + 1}/{len(decks)}"
        text(s, I_TITLE, [d["title"].ljust(COLS - len(count)) + count])
        text(s, I_NAMES, ["".join(x.ljust(6) for x in d["stats"])])
        text(s, I_BLURB, d["blurb"] + ["LEFT, RIGHT: MORE WORLDS", "FIRE: PLAY THIS ONE     "])
        for e, end in enumerate(d["endings"]):
            text(s, I_ENDS + e * BLOCK, end["lines"])
            s[I_ENDPIC + e] = end["pic"]
        for i, c in enumerate(cards):
            cs = card_slices[i // 16][1]
            at = (i % 16) * CARD
            L, R = c["left"], c["right"]
            cs[at:at + 8] = bytes([c["pic"],
                                   nib(L["fx"][0]) << 4 | nib(L["fx"][1]), nib(L["fx"][2]) << 4 | nib(L["fx"][3]),
                                   nib(R["fx"][0]) << 4 | nib(R["fx"][1]), nib(R["fx"][2]) << 4 | nib(R["fx"][3]),
                                   L["next"], R["next"], 0])
            text(cs, at + 8, c["text"] + c["answers"])
    return b"".join(slices), page_slices


def load_all():
    folders = sorted(f for f in glob.glob(os.path.join(ROOT, "decks", "*")) if os.path.exists(os.path.join(f, "deck.toml")))
    if not folders:
        raise DeckError("no decks: decks/NAME/deck.toml")
    title, decks = load_title(), [load_deck(f) for f in folders]
    if TOO_LONG:
        raise DeckError("\n            ".join(TOO_LONG))
    return title, decks


def main(argv):
    if len(argv) < 2 or argv[1] not in ("build", "check"):
        sys.exit(__doc__)
    try:
        title, decks = load_all()
        blob, page_slices = pack(title, decks)
    except DeckError as e:
        sys.exit(f"DECK ERROR  {e}")
    for d in decks:
        print(f"  {d['folder']:<24} {len(d['cards']):>2} cards, {len(d['pics']):>2} pictures, {d['wins']} good ending(s)")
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
        model = [{k: v for k, v in d.items() if k != "pics"} | {"pics": [p["name"] for p in d["pics"]]} for d in decks]
        with open(os.path.join(out, "decks.json"), "w") as f:
            json.dump({"title": {"heading": title["heading"], "lines": title["lines"]}, "decks": model,
                       "page_slices": page_slices}, f, indent=1)


if __name__ == "__main__":
    main(sys.argv)
