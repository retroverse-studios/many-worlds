"""Play every deck many times, to see whether it is fair.

    python3 tools/sim.py [RUNS]

Two players. The coin player picks left or right at random. The careful
player can see what an answer does (which the real player cannot: the
cartridge shows which stats move, not which way) and picks the answer that
leaves the stats nearest the middle. A deck is in good shape when the coin
player usually loses and the careful player usually wins.

Fails if a deck cannot be won, or cannot be lost.
"""
import os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck as D  # noqa: E402


def play(d, choose, rnd):
    """One run. Returns (ending 0-11, cards answered)."""
    stats = list(d["start"])
    card, n = 0, 0
    while True:
        c = d["cards"][card]
        side = choose(c, stats, rnd)
        n += 1
        stats = [min(D.STAT_MAX, max(0, v + f)) for v, f in zip(stats, c[side]["fx"])]
        for s, v in enumerate(stats):
            if v == 0:
                return 2 * s, n
            if v == D.STAT_MAX:
                return 2 * s + 1, n
        nxt = c[side]["next"]
        if nxt >= D.END_STORY:
            return 8 + nxt - D.END_STORY, n
        card = nxt
        if n > 200:
            return -1, n


def coin(c, stats, rnd):
    return rnd.choice(("left", "right"))


def careful(c, stats, rnd):
    def risk(side):
        after = [v + f for v, f in zip(stats, c[side]["fx"])]
        return sum((v - D.STAT_MAX / 2) ** 2 for v in after) + (1000 if any(v <= 0 or v >= D.STAT_MAX for v in after) else 0)
    a, b = risk("left"), risk("right")
    return "left" if a < b or (a == b and rnd.random() < 0.5) else "right"


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    try:
        _, decks = D.load_all()
    except D.DeckError as e:
        sys.exit(f"DECK ERROR  {e}")
    ok = True
    print(f"{'deck':<22}{'coin wins':>10}{'careful wins':>14}{'cards a run':>13}   most common loss")
    for d in decks:
        rnd = random.Random(2600)
        res = {}
        for name, who in (("coin", coin), ("careful", careful)):
            ends, cards = {}, 0
            for _ in range(runs):
                e, n = play(d, who, rnd)
                ends[e] = ends.get(e, 0) + 1
                cards += n
            res[name] = (ends, cards / runs)
        cw = sum(v for e, v in res["coin"][0].items() if e >= 8) / runs
        kw = sum(v for e, v in res["careful"][0].items() if e >= 8) / runs
        losses = {e: v for e, v in res["coin"][0].items() if 0 <= e < 8}
        worst = max(losses, key=losses.get) if losses else None
        what = "-" if worst is None else f"{'too much' if worst % 2 else 'no'} {d['stats'][worst // 2]} ({losses[worst] * 100 // runs}%)"
        print(f"{d['folder']:<22}{cw:>9.0%}{kw:>13.0%}{res['coin'][1]:>13.1f}   {what}")
        if kw == 0:
            print(f"  FAIL  {d['folder']} cannot be won even by a careful player"); ok = False
        if cw == 1:
            print(f"  FAIL  {d['folder']} cannot be lost"); ok = False
        if -1 in res["coin"][0]:
            print(f"  FAIL  {d['folder']} has a loop that a run can stay in"); ok = False
    print("ALL PASS" if ok else "SOMETHING FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
