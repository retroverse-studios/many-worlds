# Adding a deck

A deck is a folder under `decks/`. It holds one text file and some small pictures. Add a folder, run `make`, and the cartridge has another world on its carousel. No assembly changes.

```
decks/70-my-world/
  deck.toml        the words, the stats and the story
  art/cover.png    a picture for the cover
  art/doom.png     for the eight bad endings
  art/win.png      for the good endings
  art/....png      one for each kind of scene the cards use
```

Decks appear on the carousel in folder-name order, which is what the number at the front is for.

The quickest start is to copy a deck that exists, such as `decks/30-cat-overlord`, and change it.

## The deck file

```toml
title = "CAT OVERLORD"                  # up to 18 characters
blurb = "YOU ARE THE CAT. THE HUMANS THINK THE HOUSE IS THEIRS. HOW SWEET."
stats = ["CLAWS", "SNACK", "STAFF", "SMUG"]   # four names, up to 5 characters each
cover = "cover"                         # art/cover.png
start = [10, 10, 10, 10]                # optional: where each bar starts, 3 to 17

[colours]                               # optional
names = 0x5C                            # the stats' names
bars = 0x3A
pick = 0x4E                             # the answer chosen

[endings]
low = ["...", "...", "...", "..."]      # one for each stat running out
high = ["...", "...", "...", "..."]     # one for each stat filling up
win = ["...", "..."]                    # 1 to 4 good endings

[[card]]
id = "vase"
art = "vase"                            # art/vase.png
text = "A VASE SITS AT THE EDGE OF THE SHELF. IT IS LOOKING AT YOU."
left = ["PUSH IT", "SMUG+3 STAFF-3"]
right = ["LET IT LIVE", "SMUG-3 STAFF+2", "dog"]
```

A deck has 1 to 32 cards. The first `[[card]]` in the file is the first card of a run.

### An answer

An answer is a list of two or three things:

1. **The words**, up to 22 characters.
2. **What it does.** Stat names with `+` or `-` and a number from 1 to 6: `SMUG+3 STAFF-3`. You can shorten a name as long as it still means one stat: `SM+3 ST-3`.
3. **Where it goes**, if not to the next card in the file. A card's `id`, or `win`, `win2`, `win3`, `win4` for a good ending. Leave it out on the last card and the run ends with `win`.

Stats run from 0 to 20 and a run starts with each at 10. A stat at 0 or 20 ends the run. So an effect of 3 is a big one, and 5 or 6 can end a run from a standing start in two cards.

### The limits

The screen has 24 characters to a line. The compiler wraps words for you and stops if they do not fit:

| What | Room |
|---|---|
| A card's question, a blurb, an ending | 3 lines of 24 |
| An answer | 22 characters |
| A title | 18 characters |
| A stat's name | 5 characters |

Three lines of 24 is about 65 characters of ordinary words, because lines break between words. The font has capitals, digits and `! " # $ % & ' ( ) * + , - . / : ; < = > ? @`. Lower case is turned into capitals.

When something is too long, `make` says which deck, which card and about how much to cut. It lists every problem in one go.

The compiler also checks the story. Every card must be reachable, and every card must be able to reach a good ending.

### Is it fair?

```
python3 tools/sim.py
```

plays each deck 4,000 times with a coin and 4,000 times with a player who can see what every answer does. A deck is in good shape when the coin usually loses and the careful player usually wins. If the coin wins most runs, the effects are too small. If the careful player loses, some card has no safe answer.

A rule that helps is that every answer should cost something. The compiler refuses an answer that changes nothing.

## The pictures

A picture is a PNG of 96 by 36 pixels. Each row has one colour, and a pixel is either that colour or black. Different rows can have different colours, which is how the skies get their bands.

Three ways to make one:

- **Draw it** in any pixel editor at 96 by 36. Keep each row to one colour and black. `python3 tools/art.py check decks/70-my-world/art/*.png` says if a row has two.
- **Describe it** in `tools/paint.py`, where the cartridge's own pictures are drawn from small shapes typed as text. `make art` draws them all again and writes `build/art-sheet.png` to look at.
- **Convert a painting** with `python3 tools/art.py import painting.png decks/70-my-world/art/cover.png`. Be warned that this rarely works. A detailed painting loses nearly everything at this size, and SwipeVerse's own card paintings came out as noise. A bold shape on a plain background survives.

The colours are the Atari's 128. `tools/palette.py` lists them. A colour in a PNG is moved to the nearest one.

The television shows a dot a little taller than it is wide, and the picture about 2.3 times as wide as it is tall. `tools/art.py sheet` draws pictures with that shape.

A deck can have as many pictures as it likes. Each takes 468 bytes of the cartridge.

## How much room is left

`make` prints it. The cartridge is 128K in 64 slices of 2K. A deck takes one slice for its words, one for each 16 cards and one for each 4 pictures, so most take 4 or 5. Six decks use 26. With the three slices the game and the kit need and the kit's last one, that leaves 34, or about seven more decks.

## The title page

`title/page.toml` has the title page's words and `title/logo.png` its picture, the same kind as any other.
