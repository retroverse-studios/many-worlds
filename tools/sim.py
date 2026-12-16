"""Play every deck many times, to see whether it is fair.

    python3 tools/sim.py [FILE ...] [--runs N]

With no file, every decks/*/deck.toml. Or name deck files, wherever they are.

Every run starts from a tale, a byte from 0 to 255 that the cartridge takes
from its frame count when fire is pressed. The players here are dealt all of
them in turn. `--runs` is rounded up to a whole number of rounds of the 256.

The players:

  coin      picks left or right at random.
  one way   always left, always right, or left and right in turn from either
            side. Each plays every tale once, so these figures are exact.
  reader    cannot see which way a bar will go, and believes what the words
            say: the guesses in the deck's reads.toml. It then picks the answer
            it thinks leaves the bars nearest the middle. A deck with no
            reads.toml has no reader.
  careful   sees what every answer does, and picks the same way.

The second table is about the endings: each bad ending's share of the coin's
losses. The last columns say how much of a deck a player sees.

Fails if a deck cannot be won, or cannot be lost, or if a player who never
reads the cards and only goes one way does better than the coin.
"""
import os, random, sys, tomllib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck as D  # noqa: E402

TALES = 256
WAYS = ("L", "R", "LR", "RL")


def coin(card, stats, rnd):
    return rnd.choice(("left", "right"))


def nearest_middle(left, right, stats, rnd):
    """The side whose effects leave the stats nearest the middle, and off both ends."""
    def risk(fx):
        after = [v + f for v, f in zip(stats, fx)]
        return sum((v - D.STAT_MAX / 2) ** 2 for v in after) + (1000 if any(v <= 0 or v >= D.STAT_MAX for v in after) else 0)
    a, b = risk(left), risk(right)
    return "left" if a < b or (a == b and rnd.random() < 0.5) else "right"


def careful(card, stats, rnd):
    return nearest_middle(card["left"]["fx"], card["right"]["fx"], stats, rnd)


def one_way(way):
    """A player who answers L and R in this order, over and over, for one run."""
    turn = iter(way * 100)
    return lambda card, stats, rnd: "left" if next(turn) == "L" else "right"


def load_reads(path, d):
    """The deck's reads.toml: {(card id, answer): the effects a reader expects}. None if there is no file.

    A reader knows how big a move is, from the dash, but not the number: 3 for a long dash, 1.5 for a short."""
    path = os.path.join(os.path.dirname(os.path.abspath(path)), "reads.toml")
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        reads = tomllib.load(f)
    out, right, total, missing = {}, 0, 0, []
    for c in d["cards"]:
        for side in ("left", "right"):
            a = c[side]
            signs = {w[:-1]: w[-1] for w in reads.get(c["id"], {}).get(a["label"], "").split()}
            if set(signs) != {s for s, f in zip(d["stats"], a["fx"]) if f}:
                missing.append(f"{c['id']}: {a['label']}")
            want = []
            for s, f in zip(d["stats"], a["fx"]):
                g = 0
                if f and s in signs:
                    g = (3 if abs(f) >= 3 else 1.5) * (1 if signs[s] == "+" else -1)
                    total += 1
                    right += (g > 0) == (f > 0)
                want.append(g)
            out[c["id"], a["label"]] = want
    return {"fx": out, "right": right, "total": total, "missing": missing}


def reader(reads):
    def choose(card, stats, rnd):
        left, right = (reads["fx"][card["id"], card[s]["label"]] for s in ("left", "right"))
        return nearest_middle(left, right, stats, rnd)
    return choose


def play(d, tale, choose, rnd):
    """One run. Returns (ending 0-11, the cards shown)."""
    r = D.Run(d, tale)
    shown = []
    while r.ending is None:
        shown.append(r.card)
        r.answer(choose(d["cards"][r.card], r.stats, rnd))
    return r.ending, shown


def won(ends):
    return sum(v for e, v in ends.items() if e >= 8) / sum(ends.values())


def many(d, choose, runs, rnd):
    """Returns ({ending: how often}, cards a run, different cards 20 runs show)."""
    tales = [t for _ in range((runs + TALES - 1) // TALES) for t in rnd.sample(range(TALES), TALES)]
    ends, cards, variety, seen = {}, 0, [], set()
    for n, tale in enumerate(tales):
        e, shown = play(d, tale, choose, rnd)
        ends[e] = ends.get(e, 0) + 1
        cards += len(shown)
        seen.update(shown)
        if n % 20 == 19:
            variety.append(len(seen))
            seen = set()
    return ends, cards / len(tales), sum(variety) / max(1, len(variety))


def main():
    args = sys.argv[1:]
    runs = 4000
    if "--runs" in args:
        i = args.index("--runs")
        runs = int(args[i + 1])
        del args[i:i + 2]
    try:
        if args:
            files = args
            decks = [D.load_deck(f) for f in files]
            if D.TOO_LONG:
                raise D.DeckError("\n            ".join(D.TOO_LONG))
            for d in decks:
                D.checked(d)
        else:
            files, decks = D.deck_files(), D.load_all()[1]
    except D.DeckError as e:
        sys.exit(f"DECK ERROR  {e}")
    fails, notes, second = [], [], []
    print("How often each player wins")
    print(f"{'deck':<20}{'coin':>6}{'left':>7}{'right':>7}{'L,R..':>7}{'R,L..':>7}{'reader':>8}{'careful':>9}   words read right")
    for f, d in zip(files, decks):
        name = d["folder"]
        rnd = random.Random(2600)
        ends, _, variety = many(d, coin, runs, rnd)
        best, length, _ = many(d, careful, runs, rnd)
        ways = [sum(play(d, t, one_way(w), rnd)[0] >= 8 for t in range(TALES)) / TALES for w in WAYS]
        reads = load_reads(f, d)
        told = f"{won(many(d, reader(reads), runs, rnd)[0]):.0%}" if reads else "-"
        words = f"{reads['right']} of {reads['total']} ({reads['right'] / max(1, reads['total']):.0%})" if reads else "no reads.toml"
        print(f"{name:<20}{won(ends):>6.0%}" + "".join(f"{w:>7.0%}" for w in ways) + f"{told:>8}{won(best):>9.0%}   {words}")
        if reads and reads["missing"]:
            notes.append(f"{name}: reads.toml does not match the deck at {'; '.join(reads['missing'])}")
        if won(best) == 0:
            fails.append(f"{name} cannot be won even by a careful player")
        if won(ends) == 1:
            fails.append(f"{name} cannot be lost")
        for w, share in zip(WAYS, ways):
            if share > won(ends):
                fails.append(f"{name}: answering {w} over and over wins {share:.0%} and a coin {won(ends):.0%}. "
                             "Swap the two answers on a card or two")
        lost = sum(v for e, v in ends.items() if e < 8)
        shares = [ends.get(e, 0) / max(1, lost) for e in range(8)]
        second.append(f"{name:<20}" + "".join(f"{s[:6] + '-+'[e % 2]:>8}{shares[e]:>4.0%}" for e, s in
                                              ((e, d['stats'][e // 2]) for e in range(8)))
                      + f"   {length:.0f} a run, {variety:.0f} of {len(d['cards'])} in 20 runs; "
                      + f"good endings {sorted(e - 7 for e in ends if e >= 8)}")
        if max(shares) > 0.4:
            e = shares.index(max(shares))
            notes.append(f"{name}: {shares[e]:.0%} of the coin's losses are one ending, {'too much' if e % 2 else 'no'} {d['stats'][e // 2]}")
    print("\nHow the coin loses: each bar's share, empty (-) and full (+). Then the cards seen")
    print("\n".join(second))
    for n in notes:
        print(f"  NOTE  {n}")
    for n in fails:
        print(f"  FAIL  {n}")
    print("SOMETHING FAILED" if fails else "ALL PASS")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
