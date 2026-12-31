# How AI was used to make Many Worlds

Some people in the Atari 2600 scene would rather not play or support games made with AI. This page is here so they can decide with the facts in front of them.

## What generative AI models did

- Wrote the cartridge's code in 6502 assembly ([`src/`](src/)), including its sound.
- Wrote the six decks in [`decks/`](decks/): the cards, the answers, their effects and the endings. Five of the six decks were grown to their present size by separate AI sessions, each given one deck and the checks to pass.
- Made the screen pictures. The cartridge's own pictures are drawn by `tools/paint.py` from shapes typed as text.
- Wrote the Python tools ([`tools/`](tools/)): the deck compiler and its copy of the game's rules, the font and icons, the picture checks and the fairness simulator.
- Guessed, from the words alone, which way each answer moves the bars. The guesses are in each deck's `reads.toml`, and the simulator plays a reader with them.
- Worked out how to send a whole run in nine letters, and wrote the page of the cartridge that draws them as a code for a phone. The idea of reports from the games is mine. The "Open my report" button in the browser player, which takes the same letters from the cartridge's memory, was written with generative AI models too. Its code is in the [reports](https://github.com/retroverse-studios/reports/tree/main/button) repo.
- Wrote the tests, the documents in [`docs/`](docs/), the README and the landing page ([`index.html`](index.html)).
- Wrote the hint book, the posters' words, outlines for six comics that are not published yet, and the program that lays out everything in `downloads/print/`. The hint book's tables come straight from the deck files.
- Made the paintings on the box, the landing page and the posters. These came from a generative image model run on my own machine. [`art/README.md`](art/README.md) has the prompts and says what the model was asked for and did not paint.

The lab kit in [`kit/`](kit/) is copied unchanged from [atari-lab-kit](https://github.com/retroverse-studios/atari-lab-kit), another of my projects. It was also made with generative AI models. So was [B3/S23](https://github.com/retroverse-studios/b3s23), where the 96 by 80 picture comes from.

## What I did

I had the idea and I set the direction. I check the work by playing it. I do not review the code line by line; the automated checks below do that job. I am a long-time watcher of the scene, not a 2600 expert.

## The song

*Nothing Comes Free*, the song on the game's page, is not in the cartridge. Generative AI models wrote its words, from the manual, and made its music and singing. Michael Borck picked it by ear from three takes. [How the song was made](https://third-voice.retroverse.studio/making-of.html) is told in the Third Voice project, which keeps a song for each game.

## The trailer

The trailer at the top of the game's page was made with [Trailerwright](https://github.com/retroverse-studios/trailerwright). The gameplay in it is recorded from the cartridge, played by a program. Generative AI models wrote the narration and made the paintings, the music and the voice. Michael Borck chose the style, watched the first versions of the studio's trailers and asked for changes. [How the trailers are made](https://trailerwright.retroverse.studio/making-trailers.html).

## What AI did not make

- The [dasm](https://dasm-assembler.github.io/) assembler, Python and Pillow, which build the cartridge, were written by people.
- The browser player in [`play/`](play/) is [Stellerator](https://github.com/6502ts/6502.ts) by Christian Speckner. See [`play/LICENSE-stellerator.md`](play/LICENSE-stellerator.md).
- The QR code standard, and [zbar](https://github.com/mchehab/zbar), which reads the cartridge's code in a check.
- The rules are those of [SwipeVerse](https://swipeverse.app/), which follow the swipe-a-card games that came before it.
- Steering a story with a shift register is the trick David Crane used to make Pitfall!'s jungle from one byte.

## How the work is checked

I have played Many Worlds in Stella, in the browser, and from a Harmony cartridge on a real Atari 2600, at each stage as it was built. I also have an UnoCart and a Wi-Fi cartridge, and will test on those next.

`make test` runs these checks.

- The ROM is driven with the joystick in a cycle-exact 6507, beside a Python copy of the rules. Two runs of every deck are compared card by card: the card chosen, the words, the picture dot for dot, the stats, the flags, the ending and the code for a phone, at both settings of the difficulty switch. Every frame is 262 lines.
- `make test-display` compares the cartridge's two pictures, solid and scanlines, on an emulator's screen, dot for dot.
- Every line of every deck fits the screen, and in 3,000 runs of each deck every card is shown and every run ends.
- Each deck is played thousands of times by simulated players, to see if it is fair and that nobody does well by pushing one way without reading.
- The pictures are checked for size and for one colour a row, and the kit is checked to be as it was copied.

`kit/tools/check_page.py` checks the browser player in headless Chrome.

Mistakes may remain. If you find one, please [open an issue](https://github.com/retroverse-studios/many-worlds/issues) or send a pull request.

## The project history

[`MAKING-OF.md`](MAKING-OF.md) tells the order things happened in, what was turned down, and what changed after I played. A generative AI model wrote it from my messages, the replies and the commits.

Every commit so far carries a co-author line that names the model which helped. Treat the whole of Many Worlds as made with AI help.
