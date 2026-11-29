# SwipeVerse 2600

Six small worlds on one Atari 2600 cartridge. A card asks a question, you answer left or right, and every answer costs you something. A relative of [SwipeVerse](https://swipeverse.app/), written for 24 columns.

**[Play it in the browser](https://retroverse-studios.github.io/swipeverse-2600/)** · [Download the ROM](downloads/swipeverse-2600.bin) (128K, cartridge type 3E) · [How to play](docs/manual.md)

![The title](assets/title.png)

![A card from Cat Overlord](assets/card-cat-overlord.png) ![A card from Doom Inc Intern](assets/card-doom-inc.png)

**Status, 2026-11-29: first build, 0.1.** The engine and six decks. Every check below passes. Nobody has run it on a real console, and nobody has listened to the sound.

## The decks

| Deck | You are | Stats |
|---|---|---|
| The Uneasy Crown | A new monarch | ARMY, GOLD, FOLK, FAITH |
| Neon Alley | One block against the megacorps | GRID, CASH, CREW, DATA |
| Cat Overlord | The cat | CLAWS, SNACK, STAFF, SMUG |
| Doom Inc Intern | The new intern at a supervillain's lair | BOSS, CASH, GOONS, DOOM |
| Pizza Rocket | A courier with a pepperoni for Neptune | HEAT, TIPS, FUEL, FAME |
| Landfill 1983 | A game cartridge nobody is buying | HYPE, PRICE, FANS, BUGS |

Each has 12 to 14 cards, a story that forks, eight ways to lose and two good endings.

**Adding one** is a folder with a text file and a few 96 by 36 pictures. No assembly. [docs/adding-a-deck.md](docs/adding-a-deck.md) has the format. The cartridge has room for about seven more.

## Build

Needs dasm and Python 3.11 or later with Pillow.

```
make            # build/swipeverse-2600.bin, exactly 131,072 bytes
make test       # every check that needs no person
make release    # copy the ROM to downloads/ for the web player
make art        # draw the cartridge's own pictures again, and a sheet of them
make shots      # the landing page's screenshots (needs Node and the atari-2600 checker)
```

To see the landing page on your own computer, run `python3 -m http.server` in this folder and open `http://localhost:8000`. The player will not start from a file opened directly.

## What is checked

`make test` runs these.

- **The game against its decks.** The ROM is driven with the joystick in a cycle-exact 6507. A run of every deck is compared card by card with the deck files: the words on screen, the picture dot for dot, the bars, the marks, the stats, the ending. Every frame is 262 lines and no read or write strays (`tests/test_game.py`).
- **The decks.** Every line fits the screen, every card can be reached, and every story can be won (`tools/deck.py`).
- **Fairness.** Each deck played 8,000 times. A coin wins 19% to 48% of runs, depending on the deck, and a player who can see the effects always wins (`tools/sim.py`).
- **The pictures.** 96 by 36, one colour a row.
- **The kit** in `kit/` is as it was copied.

`python3 kit/tools/check_page.py` checks the browser player in headless Chrome.

## Read these

1. [docs/manual.md](docs/manual.md): how to play.
2. [docs/adding-a-deck.md](docs/adding-a-deck.md): the deck file, the pictures, the limits.
3. [docs/how-it-works.md](docs/how-it-works.md): the design, the measurements, and where it differs from the first spec.
4. [docs/00-original-spec.md](docs/00-original-spec.md): the draft this started from, unchanged.

## Layout

| Path | What |
|---|---|
| `src/game.inc` | The game: the carousel, a card, an ending, the drawing, the sound |
| `src/cart_fixed.inc` | The kernel with a colour for every row, and the copies between a deck's slice and the picture |
| `src/main.asm` | The cartridge's slices |
| `decks/` | One folder a deck: `deck.toml` and `art/*.png` |
| `title/` | The title page's words and picture |
| `tools/deck.py` | The deck compiler |
| `tools/art.py`, `palette.py` | Pictures: check them, convert a painting, draw a contact sheet |
| `tools/paint.py` | Draws this cartridge's own pictures from shapes typed as text |
| `tools/sim.py` | Plays the decks to see if they are fair |
| `tools/shots.py` | Screenshots for the landing page |
| `tests/test_game.py` | The test described above |
| `kit/` | A copy of [atari-lab-kit](https://github.com/retroverse-studios/atari-lab-kit). Not edited here |
| `play/`, `index.html`, `assets/`, `downloads/` | The web page and the browser player |

## Credits

The 96 by 80 picture comes from [B3/S23](https://github.com/retroverse-studios/b3s23), and the framework from the [Atari lab kit](https://github.com/retroverse-studios/atari-lab-kit). The browser player is [Stellerator](https://github.com/6502ts/6502.ts) by Christian Speckner (`play/LICENSE-stellerator.md`). The rules are SwipeVerse's, which follow the swipe-a-card games that came before it.

## How this is made

Michael Borck had the idea and sets the direction. The code, the decks, the pictures, the tests and the documents were written with Claude, an AI model made by Anthropic, working in Claude Code. He has not reviewed the code or played the decks through yet.

Code, decks, pictures and ROMs: MIT licence (`LICENSE`). Documents and the landing page: CC BY-NC-SA 4.0 (`LICENSE-DOCS`). Atari is a trademark of its owner, which has no connection with this project.
