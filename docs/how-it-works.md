# How Many Worlds works

This is the design as built on 29 November 2026 and changed on 16 December 2026. `00-original-spec.md` is the draft it started from. The last section says where the two differ and why.

## The cartridge

A 3E cartridge of 128K. That format gives ROM in 64 slices of 2K and RAM in banks of 1K. The console's 6507 does everything. The cartridge has no processor of its own.

| Slices | What |
|---|---|
| 0 | The game: all of it, in 1,774 of its 2,048 bytes |
| 1, 2 | Empty. They held tables of the lab kit's that the game does not use |
| 3 to 34 | The title page and six decks, 32 slices |
| 35 to 62 | Free: about five more decks |
| 63 | The kit's fixed slice, with 328 bytes to spare |

The framework is the [lab kit](../kit/KIT.md), copied into `kit/` and not changed. It supplies the frame, the joystick, the 96 by 80 picture and the text. The game is the kit's room 0. `src/cart_fixed.inc` adds five routines to the fixed slice.

Only one thing can be in the 2K window at `$F000` at a time: a ROM slice or the RAM. So the game's code, a deck's data and the picture's RAM are never in reach together. Anything that moves bytes between them lives in the fixed slice and swaps the window for each byte.

## The screen

One picture of 96 dots by 80 rows, held in 960 bytes of the cartridge's RAM. Everything on screen is dots in that picture, the words included.

| Rows | What |
|---|---|
| 0 to 23 | The four stats, six rows each: an icon, a name, and a bar of 60 dots, 3 to a point |
| 24 to 48 | The card's picture, 25 rows |
| 50 to 66 | The question, three lines |
| 68 to 72 | The left answer |
| 74 to 78 | The right answer |

The 2600 has two sprites of 8 dots. The kit's kernel, which comes from B3/S23, shows three copies of each and changes what they hold as the beam crosses, which gives 48 dots a line. It draws the even columns of bytes on one frame and the odd ones on the next. So that picture, the solid one, flickers at 30 Hz.

The cartridge starts with a second kernel, `SvScan`, which does not flicker. Up or down on the title changes between the two. Each row of the picture is two scanlines. `SvScan` draws the even columns on the top one and the odd columns on the bottom one, on every frame, and moves the sprites 8 dots right and back again between them. Each dot is then one line tall with a dark line under it. The method is the lab kit's, with the row's colour added. The kit's variable `flicker` says which kernel draws: 0 for scanlines, as at power on, and 1 for solid. Until build 0.4.1 it started solid.

### A colour for every row

The kit's picture is one colour. This cartridge brings its own kernel, `SvKernel`, which is the kit's with one change. At the start of each line, while the beam is still left of the picture, it looks up the row's zone in a table and sets both sprites to that zone's colour.

There are 32 zones. Each of the picture's 25 rows is a zone of its own, each stat's band is one, and the question and the two answers are one each. Their colours are 32 bytes of zero page. Lighting the chosen answer means changing one byte.

The kit's kernel also draws a cursor. This one does not, and the cycles the cursor took are what pay for the colour. The six writes to the sprites land on the same cycles as the kit's.

A row can have one colour and no more. That is why the four stats are stacked, one to a band, and not side by side: stacked, each has a colour of its own. A stat's band goes brighter when the chosen answer would move it, dimmer when it would not, and flashes white when the stat is three points from either end. None of that draws anything. It is four bytes of colour, set once a frame.

### The font

The kit draws text in cells 4 dots wide, 24 to a line. Its font puts 3 dots in a cell, and at 3 dots an M, a W and an H look alike. `tools/font.py` makes the font this cartridge is built with: the kit's, with an M and a W that are 5 dots wide and take two cells each. The deck compiler swaps the two halves in and counts them when it wraps a line. The kit's text routine is unchanged. It draws two characters where there was one.

## A deck in ROM

`tools/deck.py` reads each `decks/*/deck.toml` and packs it. The layout is at the top of that file. In short:

- **An info slice.** The deck's colours and starting stats, its four icons, its stats' names, the cover's words, twelve endings of five lines each, and a byte for each card saying whether it is in the pool and which flag it needs.
- **Card slices**, 16 cards each. A card is 128 bytes: a picture number, the two answers' effects as a signed nibble a stat, where each answer leads, the flag each sets, and five lines of 24 cells.
- **Picture slices**, 4 pictures each. A picture is 325 bytes: 12 columns of 25 rows, then the 25 rows' colours.

Words are stored as plain characters, already wrapped and padded to 24. Nothing is compressed. There is room.

## The story

- Four stats, each 0 to 20, starting at 10 unless the deck says otherwise.
- An answer adds its effects, each from -6 to 6 in the deck file, and up to 2 more either way late in a run (see The stakes). A stat stops at 0 and at 20. After an answer, the first stat found at 0 or 20 ends the run with that stat's low or high ending.
- A deck has up to 8 **flags**. An answer can set one. A card can need one set, or need it clear.
- An answer either names what follows, a card or a good ending, or it **draws from the pool**.

### The draw

The game keeps one byte, `lfsr`, that every answer is stirred into. It starts as the run's **tale**: the kit's count of frames, as it stands when fire starts the run. When an answer is committed, 1 is added for left or 2 for right, and the byte is put through one turn of a linear feedback shift register: shifted right, and if a 1 fell off the end, exclusive-ored with `$B8`. David Crane used the same kind of register in Pitfall! to make 255 jungle screens from one byte.

A draw then goes over the deck twice. The first pass counts the cards that can be shown: in the pool, not yet shown this run, and with their flag as they need it. `lfsr` modulo that count picks one, and the second pass finds it. So each card that can be shown is as likely as any other, and its place in the file does not matter.

The tale is kept for the length of the run. RESET starts from it again, so within a tale the same answers give the same run. Fire on a cover or an ending takes a new one. There are 256.

Until build 0.4 the byte started at the same value every time, so a line of answers that won once won always. Pushing one way at every card won four of the six decks. A new tale alone does not cure that. In a deck where one side's effects happen to cancel out, holding that side is safe in most tales: up to 65% of them. So the left and right answers of some cards were also swapped, until no deck rewards going one way more than it rewards a coin. `tools/sim.py` fails if one does.

### The stakes

Once four draws or fewer are left, which in these decks is from the fourth card drawn, every effect is bigger by `stakes`: 1, or 2 if the left difficulty switch was at A when the run started. The finale and any scene it leads to are included. It is done in `GetFx`, the one place that reads an effect, so the bars, the lit stats and the dashes all agree. An effect of 0 stays 0, and nothing caps the sum: a 6 in the deck file becomes an 8. A stat still stops at 0 and 20.

A dash has three lengths, because with two nearly every late answer would show the long one: 8 dots for 1 or 2, 16 for 3 or 4, and 24 for 5 or more.

After `length` draws, 8 in every deck here, the run goes to the **finale**. If the finale, or any card an answer leads to, needs a flag the run has not got, the run takes the next card in the file in its place. That is how a deck has a second finale for the runs that hired the dragon.

A run of the six decks here shows 10 to 12 of a deck's 23 to 25 cards. Twenty runs with a coin show 20 to 22 different cards.

`tools/deck.py` has all of this again in Python, as `class Run`. The test below holds the cartridge to it.

## Drawing a card

A frame has two spells with the picture off, about 3,600 and 3,200 cycles. Drawing a card takes far more than that, so nothing is drawn in one go. The game keeps counts of what is left to do, and does one piece at a time while the timer says there is room for it.

| Piece | Measured | The game asks for |
|---|---|---|
| One card of a draw from the pool | 11.5 ticks of 64 cycles | 14 |
| A stat's icon and name | 23.2 | 26 |
| A bar, or the marks | 34.2 | 38 |
| A column of the picture | 12.5 | 16 |
| Half a line of words | 26.9 | 35 |

A picture is 12 columns and then its colours. A card's words are 10 half lines. While a zone is being drawn its colour is black, so a card appears whole and never half written. The slowest thing to draw is a deck's cover, with its four names and bars: the test measured 11 frames from the push of the stick to the last dot, which is 0.18 seconds.

The game ignores the joystick in a run until the card is whole.

## The code for a phone

A run is decided by the world, its tale, the difficulty and the answers. So those are all a report needs: six bytes, which the link carries as nine letters. `tools/report.py` says what is in each. The [report page](https://reports.retroverse.studio/many-worlds/samples.html) has the decks and the rules, and plays the run again.

The answers are kept as they are given, in two bytes: a 1, and then a bit for each, 0 for left and 1 for right. That is room for 15. The longest run in these decks is 12 answers, and `tools/deck.py` stops the build if a deck can go over 15. There was no free zero page for them. One went into the high byte of a pointer the kit no longer uses here, and the other into the kit's cursor row, since this cartridge shows no cursor.

The code is the kit's second room, `src/qr.inc`, in slice 1, with a table of where each square goes in slice 2. The way it is made came from [HEXON](https://github.com/retroverse-studios/hexon-2600). It is 29 squares across, with the standard's correction level M, so about 15% of it can be misread. The finished code of an empty message is copied to a second bank of the cartridge's RAM. Each 1 in the message, and in its 26 correction bytes, then turns one square over. It takes a little over half a second. The squares are playfield, 4 dots wide and 5 lines tall, the same on every frame.

The room works in the game's own variables, the ones an ending can do without. The ending's picture stays where it is until the kit clears it on the way back, and then the ending is drawn again.

A report made today has to read the same in a year, so a link carries the edition of the decks. `make release` stops if the decks have changed and the edition has not.

## What is checked


`make test` runs four things.

1. The kit in `kit/` is as it was copied.
2. Every picture is 96 by 25 with one colour a row.
3. `tests/test_game.py` drives the ROM with the joystick in the kit's cycle-exact 6507, beside the Python rules. It turns through every page of the carousel, then plays two runs of every deck, one with a seeded coin and one with a careful player. At each card it compares the card the cartridge chose, the words on screen, the picture dot for dot and its colours, each stat's icon, name, bar and colour, the marks, the stats, the flags and `lfsr`. At each ending it opens the code for a phone and compares it, square for square, with the one `tools/qr.py` makes for the answers it gave, and then checks that the ending comes back. Then it tries RESET, SELECT, fire with no answer chosen, and the stick and button hammered while things draw. All 5,393 frames are 262 lines, no read or write strays, and the stack stays clear of the variables.
   The coin plays at difficulty B with the picture solid, and the careful player at A in scanlines, and the title's display line is checked both ways.
4. `tools/sim.py` plays each deck under all 256 tales with each of several players.

| Deck | Cards | A coin | Best of four one-way players | Reader, B / A | Careful, B / A |
|---|---|---|---|---|---|
| The Uneasy Crown | 23 | 23% | 21% | 93% / 79% | 97% / 83% |
| Neon Alley | 24 | 17% | 13% | 88% / 72% | 93% / 81% |
| Cat Overlord | 25 | 13% | 10% | 92% / 71% | 95% / 78% |
| Doom Inc Intern | 25 | 18% | 14% | 97% / 83% | 98% / 84% |
| Pizza Rocket | 24 | 14% | 11% | 88% / 68% | 95% / 74% |
| Landfill 1983 | 24 | 16% | 12% | 95% / 76% | 98% / 82% |

The one-way players never read a card: always left, always right, and the two in turn from either side. The careful player sees what each answer does. The reader does not, and goes by the words: it believes the guesses in the deck's `reads.toml`, made by a generative AI model that was shown the cards without their effects. Those guesses are right 94% to 98% of the time, and the reader then weighs the bars perfectly, so a person should expect to win less often than it does. The coin reached all three good endings in every deck.

The deck compiler also plays 3,000 runs of each deck and stops the build if any card is never shown or any run never ends.

`make test-display` needs Node and the second emulator below. It plays the same game in both pictures and compares the television screens: the scanline picture shows the solid one's dots and colours, the same on every frame.

`zbarimg`, a QR code reader, reads the code in a screenshot from that emulator. The screenshots on the landing page come from a second emulator, 6502.ts, which also reports 262 lines a frame. A third check opens the web player in headless Chrome and looks for the title.

## What the programs cannot check

How the sound sounds, how the picture looks on a television, and whether the decks are fun. Those are judged by playing: see [How the work is checked](../AI-USE.md#how-the-work-is-checked).

## Where this differs from the original spec

| The spec said | What was built | Why |
|---|---|---|
| The name SwipeVerse 2600 | Many Worlds, a SwipeVerse cartridge | Nobody swipes a joystick. The cartridge holds many decks, which the screen calls worlds, and every answer sends the story down another one |
| One reality a cartridge | Six decks on one, chosen from a carousel | Michael asked for one cartridge with a menu |
| F4SC: 32K with 128 bytes of RAM | 3E: 128K with 1K of RAM | The lab kit already had a 96-dot picture and text for 3E. A whole screen of dots in RAM makes every layout the same problem |
| Art screens at 96 by 80, and a separate card screen with a 48-dot picture and no flicker | One screen. A 96 by 25 picture on every card. It is drawn in scanlines, which do not flicker, or solid, which does | Michael asked for the high-resolution dots throughout, since nothing moves and nothing is timed |
| Four bars side by side in one colour | Four bars stacked, each its own colour, with an icon and a name | Michael asked whether the stats were obvious, and for icons and colour. One colour a row means four colours need four rows |
| 4 lines of 12 characters for a question | 3 lines of 24 cells | The 96-dot picture gives 24 a line. The spec's own fallback was this |
| Answer labels of 5 characters | 22 cells | The same |
| Hold a direction and press fire | Push a direction once, then fire | No need to hold. It also suits the voice joystick, which sends pushes |
| Stats 0 to 15 | 0 to 20 | Three dots a point fills a bar of 60 |
| A fixed graph of 40 to 60 nodes, every path 20 long | About 20 cards: an opening, a pool drawn from by the answers so far, flags, and a finale. A run is about 11 | Michael asked for a story that branches and for answers to mean something. A pool with flags does that in 20 cards |
| An optional random draw | A draw seeded by the moment fire is pressed and by the answers, with an LFSR | Michael asked for the Pitfall trick. At first the answers were the only seed. Since build 0.4 each run is a new tale, so that a winning line cannot be learned by heart, and RESET keeps the old promise: the same tale told the same way |
| SwipeVerse's decks, compiled from its export | New decks written for 24 columns | Michael asked for short, fun decks made for the Atari. The web decks average 110 to 190 characters a card and this screen holds about 60 |
| SwipeVerse's paintings, converted | New pictures drawn at 96 by 25 | The paintings were tried. At this size and one colour a row they are noise |
| A difficulty switch, PAL60, a warning tone | A stat near either end flashes, and the left difficulty switch sets the stakes. The rest not yet | Left for later |
