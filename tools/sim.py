"""Play every deck many times, to see whether it is fair.

    python3 tools/sim.py [FILE ...] [--runs N]

With no file, every decks/*/deck.toml. Or name deck files, wherever they are.

Two players. The coin player picks left or right at random. The careful
player can see what an answer does (which the real player cannot: the
cartridge shows which stats move, not which way) and picks the answer that
leaves the stats nearest the middle. A deck is in good shape when the coin
player usually loses and the careful player usually wins.

The last columns say how much of the deck a player sees: the cards in a
careful player's average run, how many different cards 20 of the coin's runs
show between them, and which good endings the coin reached.

A deck's place on the carousel is the seed of its draws, so a deck file is
played at the place it has there.

Fails if a deck cannot be won, or cannot be lost.
"""
import os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck as D  # noqa: E402


def coin(card, stats, rnd):
    return rnd.choice(("left", "right"))


def careful(card, stats, rnd):
    def risk(side):
        after = [v + f for v, f in zip(stats, card[side]["fx"])]
        return sum((v - D.STAT_MAX / 2) ** 2 for v in after) + (1000 if any(v <= 0 or v >= D.STAT_MAX for v in after) else 0)
    a, b = risk("left"), risk("right")
    return "left" if a < b or (a == b and rnd.random() < 0.5) else "right"


def play(d, page, choose, rnd):
    """One run. Returns (ending 0-11, the cards shown)."""
    r = D.Run(d, page)
    shown = []
    while r.ending is None:
        shown.append(r.card)
        r.answer(choose(d["cards"][r.card], r.stats, rnd))
    return r.ending, shown


def main():
    args = sys.argv[1:]
    runs = 4000
    if "--runs" in args:
        i = args.index("--runs")
        runs = int(args[i + 1])
        del args[i:i + 2]
    try:
        if args:
            every = [os.path.abspath(f) for f in D.deck_files()]
            place = lambda f: every.index(os.path.abspath(f)) + 1 if os.path.abspath(f) in every else 1
            decks = [(D.load_deck(f), place(f)) for f in args]
            if D.TOO_LONG:
                raise D.DeckError("\n            ".join(D.TOO_LONG))
            for d, page in decks:
                D.checked(d, page)
        else:
            decks = [(d, i + 1) for i, d in enumerate(D.load_all()[1])]
    except D.DeckError as e:
        sys.exit(f"DECK ERROR  {e}")
    ok = True
    print(f"{'deck':<20}{'coin wins':>10}{'careful wins':>14}{'cards a run':>13}{'seen in 20 runs':>17}   most common loss")
    for d, page in decks:
        rnd = random.Random(2600)
        res = {}
        for name, who in (("coin", coin), ("careful", careful)):
            ends, cards, variety = {}, 0, 0
            seen = set()
            for n in range(runs):
                e, shown = play(d, page, who, rnd)
                ends[e] = ends.get(e, 0) + 1
                cards += len(shown)
                seen.update(shown)
                if n % 20 == 19:
                    variety += len(seen)
                    seen = set()
            res[name] = (ends, cards / runs, variety / (runs // 20))
        cw = sum(v for e, v in res["coin"][0].items() if e >= 8) / runs
        kw = sum(v for e, v in res["careful"][0].items() if e >= 8) / runs
        losses = {e: v for e, v in res["coin"][0].items() if e < 8}
        worst = max(losses, key=losses.get) if losses else None
        what = "-" if worst is None else f"{'too much' if worst % 2 else 'no'} {d['stats'][worst // 2]} ({losses[worst] * 100 // runs}%)"
        wins = sorted(e - 7 for e in res["coin"][0] if e >= 8)
        print(f"{d['folder']:<20}{cw:>9.0%}{kw:>13.0%}{res['careful'][1]:>13.1f}"
              f"{res['coin'][2]:>10.0f} of {len(d['cards']):<3}   {what}; good endings reached: {wins}")
        if kw == 0:
            print(f"  FAIL  {d['folder']} cannot be won even by a careful player"); ok = False
        if cw == 1:
            print(f"  FAIL  {d['folder']} cannot be lost"); ok = False
    print("ALL PASS" if ok else "SOMETHING FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
