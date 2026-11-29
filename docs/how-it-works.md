# How SwipeVerse 2600 works

This is the design as built on 29 November 2026. `00-original-spec.md` is the draft it started from. The last section says where the two differ and why.

## The cartridge

A 3E cartridge of 128K. That format gives ROM in 64 slices of 2K and RAM in banks of 1K. The console's 6507 does everything. The cartridge has no processor of its own.

| Slices | What |
|---|---|
| 0 | The game: all of it, in 1,149 of its 2,048 bytes |
| 1, 2 | Two slices the lab kit needs. The game uses neither |
| 3 to 28 | The title page and six decks, 26 slices |
| 29 to 62 | Free: about seven more decks |
| 63 | The kit's fixed slice, with 46 bytes to spare |

The framework is the [lab kit](../kit/KIT.md), copied into `kit/` and not changed. It supplies the frame, the joystick, the 96 by 80 picture and the text. The game is the kit's room 0. `src/cart_fixed.inc` adds five routines to the fixed slice.

Only one thing can be in the 2K window at `$F000` at a time: a ROM slice or the RAM. So the game's code, a deck's data and the picture's RAM are never in reach together. Anything that moves bytes between them lives in the fixed slice and swaps the window for each byte.

## The screen

One picture of 96 dots by 80 rows, held in 960 bytes of the cartridge's RAM. Everything on screen is dots in that picture, the words included.

| Rows | What |
|---|---|
| 0 to 4 | A line of words: a deck's title, or the four stats' names |
| 6 to 8 | Four bars, 20 dots each |
| 9 | Marks under the stats an answer would move |
| 11 to 46 | The card's picture, 36 rows |
| 48 to 64 | The question, three lines |
| 67 to 71 | The left answer |
| 73 to 77 | The right answer |

The 2600 has two sprites of 8 dots. The kit's kernel, which comes from B3/S23, shows three copies of each and changes what they hold as the beam crosses, which gives 48 dots a line. It draws the even columns of bytes on one frame and the odd ones on the next. So the picture flickers at 30 Hz.

### A colour for every row

The kit's picture is one colour. This cartridge brings its own kernel, `SvKernel`, which is the kit's with one change. At the start of each line, while the beam is still left of the picture, it looks up the row's zone in a table and sets both sprites to that zone's colour.

There are 41 zones. Each of the picture's 36 rows is a zone of its own, and the stats' names, the bars, the question and the two answers are one each. Their colours are 41 bytes of zero page. Lighting the chosen answer means changing one byte.

The kit's kernel also draws a cursor. This one does not, and the cycles the cursor took are what pay for the colour. The six writes to the sprites land on the same cycles as the kit's.

## A deck in ROM

`tools/deck.py` reads each `decks/*/deck.toml` and packs it. The layout is at the top of that file. In short:

- **An info slice.** The deck's colours and starting stats, its title, its stats' names, the cover's words, and twelve endings of five lines each.
- **Card slices**, 16 cards each. A card is 128 bytes: a picture number, the two answers' effects as a signed nibble a stat, where each answer leads, and five lines of 24 characters.
- **Picture slices**, 4 pictures each. A picture is 468 bytes: 12 columns of 36 rows, then the 36 rows' colours.

Words are stored as plain characters, already wrapped and padded to 24. Nothing is compressed. There is room.

## Drawing a card

A frame has two spells with the picture off, about 3,600 and 3,200 cycles. Drawing a card takes far more than that, so nothing is drawn in one go. The game keeps three counts of what is left to draw, and does one piece at a time while the timer says there is room for it.

| Piece | Measured | The game asks for |
|---|---|---|
| A bar, or the marks | 15.1 ticks of 64 cycles | 18 |
| A column of the picture | 17.3 | 20 |
| Half a line of words | 27.5 | 35 |

A picture is 12 columns and then its colours. A card's words are 10 half lines. While a zone is being drawn its colour is black, so a card appears whole and never half written. The test measured the slowest page of the carousel at 9 frames from the push of the stick to the last dot, which is 0.15 seconds.

The game ignores the joystick in a run until the card is whole.

## The rules

- Four stats, each 0 to 20, starting at 10 unless the deck says otherwise.
- An answer adds its effects, each from -6 to 6. A stat stops at 0 and at 20.
- After an answer, the first stat found at 0 or 20 ends the run with that stat's low or high ending.
- Otherwise the answer names the next card, or one of the deck's good endings.

There is no random draw. A deck is a story that forks and joins again, so the same answers always give the same run.

## What is checked

`make test` runs four things.

1. The kit in `kit/` is as it was copied.
2. Every picture is 96 by 36 with one colour a row.
3. `tests/test_game.py` drives the ROM with the joystick in the kit's cycle-exact 6507. It turns through every page of the carousel, then plays a run of every deck with answers picked by a seeded coin. At each card it compares the words on screen, the picture dot for dot, the picture's colours, the bars, the marks, the chosen answer's colour and the four stats with what the deck file says. Then it tries RESET, SELECT, fire with no answer chosen, and the stick hammered while a page draws. All 1,615 frames are 262 lines, no read or write strays, and the stack stays clear of the variables.
4. `tools/sim.py` plays each deck 4,000 times with a coin and 4,000 times with a careful player.

| Deck | A coin wins | A careful player wins | Cards a run |
|---|---|---|---|
| The Uneasy Crown | 29% | 100% | 10.3 |
| Neon Alley | 48% | 100% | 10.4 |
| Cat Overlord | 19% | 100% | 9.4 |
| Doom Inc Intern | 38% | 100% | 9.6 |
| Pizza Rocket | 32% | 100% | 8.9 |
| Landfill 1983 | 44% | 100% | 8.9 |

The careful player sees what each answer does, which a real player has to guess from the words. So a real player sits somewhere between the two columns.

The screenshots on the landing page come from a second emulator, 6502.ts, which also reports 262 lines a frame.

## What is not checked

- **A real console.** The ROM has run in two emulators and no hardware. The kit's picture has the same gap.
- **How the sound sounds.** The emulator shows the sound registers being written at the right moments. Nobody has listened to it.
- **Stella.** It should run with the cartridge type set to 3E and phosphor on. Not tried here.
- **Whether the decks are fun.** The numbers say they are fair.

## Where this differs from the original spec

| The spec said | What was built | Why |
|---|---|---|
| One reality a cartridge | Six decks on one, chosen from a carousel | Michael asked for one cartridge with a menu |
| F4SC: 32K with 128 bytes of RAM | 3E: 128K with 1K of RAM | The lab kit already had a 96-dot picture and text for 3E. A whole screen of dots in RAM makes every layout the same problem |
| Art screens at 96 by 80, and a separate card screen with a 48-dot picture and no flicker | One screen. A 96 by 36 picture on every card. All of it flickers | Michael asked for the high-resolution dots throughout, since nothing moves and nothing is timed |
| 4 lines of 12 characters for a question | 3 lines of 24 | The 96-dot picture gives 24 characters a line. The spec's own fallback was this |
| Answer labels of 5 characters | 22 characters | The same |
| Hold a direction and press fire | Push a direction once, then fire | No need to hold. It also suits the voice joystick, which sends pushes |
| Stats 0 to 15 | 0 to 20 | A bar of 20 dots fits its cell of 24 |
| SwipeVerse's decks, compiled from its export | New decks written for 24 columns | Michael asked for short, fun decks made for the Atari. The web decks average 110 to 190 characters a card and this screen holds about 65 |
| SwipeVerse's paintings, converted | New pictures drawn at 96 by 36 | The paintings were tried. At this size and one colour a row they are noise |
| A difficulty switch, PAL60, a warning tone | None of them yet | Left for later |
