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

The quickest start is to copy `decks/10-uneasy-crown` and change it. It uses everything described here.

## How a run goes

1. The **first card** in the file opens every run.
2. Then the run **draws cards from the pool**, `length` of them. Which card comes next depends on the run's tale, a byte taken from the frame count when fire is pressed, and on every answer given so far. Within a tale the same answers always tell the same story, and one different answer sends the rest of the run another way. Where a card sits in the file makes no difference: of the cards that can be shown, each is as likely as any other.
3. An answer can **set a flag**, and a card can **need a flag**. A card that needs a flag only turns up if an earlier answer set it. This is how a choice comes back later: spare the witch on one card, and she is back with a cure five cards on.
4. An answer can **lead straight to a card**, for a scene that takes two or three cards to play out.
5. Once **four draws or fewer are left**, every effect is 1 bigger than the file says, or 2 bigger with the left difficulty switch at A. A stat an answer does not name still does not move. Nothing caps the result, so a 6 can become an 8.
6. After the last draw comes the **finale**, whose answers lead to the good endings.

At any point a stat reaching either end of its bar ends the run with that stat's bad ending.

## The deck file

```toml
title = "THE UNEASY CROWN"                  # up to 18 cells
blurb = "THE OLD KING IS DEAD. HIS FOES ARE YOURS."   # 2 lines of 24
stats = ["ARMY", "GOLD", "FOLK", "FAITH"]   # four names, up to 6 cells each
icons = ["sword", "coin", "folk", "cross"]  # one a stat, from tools/icons.py
cover = "cover"                             # art/cover.png
length = 8                                  # cards a run draws from the pool
finale = "jubilee-dragon"                   # the card after the last draw
start = [10, 10, 10, 10]                    # optional: where each bar starts, 3 to 17

[colours]                                   # optional. These are the defaults
stats = [0x40, 0x10, 0xC0, 0x80]            # each stat's colour: red, gold, green, blue
text = 0x0E                                 # the question
pick = 0x1E                                 # the answer chosen
idle = 0x0A                                 # the answers before one is chosen
dim = 0x04                                  # the answer not chosen

[endings]
low = ["...", "...", "...", "..."]          # one for each stat running out
high = ["...", "...", "...", "..."]         # one for each stat filling up
win = ["...", "...", "..."]                 # 1 to 4 good endings

[[card]]
id = "witch"
art = "faith"                               # art/faith.png
text = "A WITCH IN THE FOREST CURES THE SICK. THE BISHOP IS FURIOUS."
left = ["PROTECT HER", "FOLK+3 FAITH-4", "set:witch"]
right = ["HAND HER OVER", "FAITH+3 FOLK-3"]

[[card]]
id = "witch-cure"
needs = "witch"                             # only if an answer set the flag
art = "faith"
text = "THE WITCH YOU SPARED IS BACK. SHE HAS A CURE FOR YOUR GOUT."
left = ["DRINK IT", "FOLK+2 FAITH-3 ARMY+1"]
right = ["TIP IT OUT", "FAITH+2 FOLK-2"]
```

A deck has 2 to 32 cards. Twenty is a good number: a run shows about eleven, so two runs differ.

### An answer

An answer is a list of two or three things:

1. **The words**, up to 22 cells.
2. **What it does.** Stat names with `+` or `-` and a number from 1 to 6: `FOLK+3 FAITH-4`. You can shorten a name as long as it still means one stat: `FO+3 FA-4`.
3. **What follows**, if anything special does. Any of these, with spaces between:
   - `set:witch` sets a flag. A deck can have 8 flags. A flag is made by using it.
   - `to:battle` leads straight to the card called `battle`.
   - `to:win`, `to:win2`, `to:win3`, `to:win4` end the run with a good ending.

   With no `to:`, the run draws its next card from the pool.

Stats run from 0 to 20 and a run starts with each at 10. A stat at 0 or 20 ends the run. So an effect of 3 is a big one, and 5 or 6 can end a run from a standing start in two cards. Write the early size: the late raise is added by the cartridge. Every answer must change something, and the good ones give with one hand and take with the other.

### Which cards are in the pool

A card is in the pool unless it is the first card, the finale, or a card some answer leads to with `to:`. Write `pool = false` on a card to keep it out anyway.

A pool card with `needs = "witch"` is only drawn once the flag is set. `needs = "!witch"` means only while it is not.

### A card that is led to, and needs a flag

When an answer leads to a card, or the run reaches the finale, and that card needs a flag the run does not have, the run takes the **next card in the file** in its place, and so on down. So a finale can have versions:

```toml
finale = "jubilee-dragon"

[[card]]
id = "jubilee-dragon"
needs = "dragon"            # the finale for runs that hired the dragon
...
[[card]]
id = "jubilee"              # and for every other run
...
```

The last card of such a chain must need nothing. The finale's answers must each say where they go.

### The limits

The screen has 24 cells to a line. A character takes one cell, except **M and W, which take two**. They are drawn wide so they can be told from an H. The compiler wraps words for you and stops if they do not fit:

| What | Room |
|---|---|
| A card's question, an ending | 3 lines of 24 cells |
| A blurb | 2 lines of 24 |
| An answer | 22 cells |
| A title | 18 cells |
| A stat's name | 6 cells |

Three lines of 24 is about 60 characters of ordinary words, because lines break between words. The font has capitals, digits and `! " # $ % & ' ( ) * + , - . / : ; < = > ? @ _`. Lower case is turned into capitals.

When something is too long, the compiler says which deck, which card and about how much to cut. It lists every problem in one go.

### Checking a deck

```
python3 tools/deck.py check                          # every deck
python3 tools/deck.py check decks/70-my-world/deck.toml    # one file
python3 tools/sim.py decks/70-my-world/deck.toml
```

`check` reads the file, fits the words, and then plays 3,000 runs with a coin. It stops if any card was never shown, or any run went round for ever.

`sim.py` plays the deck under every tale there is, with several players:

| Player | What it does | Aim for |
|---|---|---|
| coin | Picks at random | 10% to 25% of runs won |
| left, right, and the two in turn | Never reads a card | No better than the coin. The check fails if one is |
| reader | Goes by what the words suggest | Well above the coin, and below careful |
| careful | Sees every effect | Nearly all |

If going one way beats the coin, that side's effects cancel each other out over a run. Swap the left and right answers on a few cards. The story does not change.

It also prints each bad ending's share of the coin's losses, with a note if one takes more than 40%, and how many of the reader's wins met a card that an earlier answer brought back.

The reader needs `reads.toml` beside the deck file: which way somebody who cannot see the effects expects each bar to go.

```toml
[witch]
"PROTECT HER" = "FOLK+ FAITH-"
"HAND HER OVER" = "FAITH+ FOLK-"
```

A friend with a pencil is the best source. The six decks here have a generative AI model's guesses, which are kinder than a person's are likely to be. Without the file, the deck has no reader and the rest still runs. Change an answer's words and `sim.py` says the file no longer matches.

## The icons

`python3 tools/icons.py` lists them: sword, coin, folk, crowd, cross, heart, skull, bolt, book, flame, drop, star, crown, fish, eye, gear, flag, bug, paw, shield, mug, moon, tank, rocket, chip, smile, tag, horn. Each is 7 dots by 5, typed as text in that file. Add one there and any deck can use it.

## The pictures

A picture is a PNG of 96 by 25 pixels. Each row has one colour, and a pixel is either that colour or black. Different rows can have different colours, which is how the skies get their bands.

Three ways to make one:

- **Draw it** in any pixel editor at 96 by 25. Keep each row to one colour and black. `python3 tools/art.py check decks/70-my-world/art/*.png` says if a row has two.
- **Describe it** in `tools/paint.py`, where the cartridge's own pictures are drawn from small shapes typed as text. `make art` draws them all again and writes `build/art-sheet.png` to look at.
- **Convert a painting** with `python3 tools/art.py import painting.png decks/70-my-world/art/cover.png`. Be warned that this rarely works. A detailed painting loses nearly everything at this size, and SwipeVerse's own card paintings came out as noise. A bold shape on a plain background survives.

The colours are the Atari's 128. `tools/palette.py` lists them. A colour in a PNG is moved to the nearest one.

The television shows a dot a little taller than it is wide, and the picture about 3.3 times as wide as it is tall. `tools/art.py sheet` draws pictures with that shape.

A deck can have as many pictures as it likes. Each takes 325 bytes of the cartridge.

## How much room is left

`make` prints it. The cartridge is 128K in 64 slices of 2K. A deck takes one slice for its words, one for each 16 cards and one for each 4 pictures, so a deck of 20 cards and 7 pictures takes 5. Six decks use 32 slices. That leaves 28, or about five more decks.

## The title page

`title/page.toml` has the title page's words and `title/logo.png` its picture, the same kind as any other.
