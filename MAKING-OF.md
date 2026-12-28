# How Many Worlds was made

*Many Worlds* is a card game for the Atari 2600: one card, two answers, four bars to keep off both ends. Generative AI models wrote the code, the words, the pictures and the tests under my direction. [`AI-USE.md`](AI-USE.md) lists who did what. This page tells the order things happened in, what was turned down, and what changed after I played.

It did not come from one request, although the first version nearly did. I sent a written design and a paragraph of instructions, and a working cartridge with six decks came back. Every test passed. Then I tried it. I could not find the way out of a game, I doubted anyone would know what the four bars were for, and a second go showed mostly the same cards as the first. Most of what makes it worth playing came after that.

![The same card in the first build: four short bars in a row, all one colour, with the names hard to read](assets/making/card-first-build.png) ![The same card in build 0.4: four long bars stacked, each with its own colour, name and icon](assets/making/card-build-0.4.png)

*The first card of Doom Inc Intern, in the first build and in build 0.4.*

## Why I work this way

I cannot write 6507 assembly, the language the Atari 2600 runs, and I cannot paint a box cover. An idea like this one was out of my reach. Generative AI models let me try it, and I am proud that I used them.

It is still creative work, at a higher level. I do not choose the instructions that draw a line on the television. I choose what the game is, which ideas stay, what it is called and what it should feel like. I play it, say what is wrong, and go round again. The rest of this page is that loop.

## Where the idea came from

I had already made [SwipeVerse](https://swipeverse.app/), a swipe-left, swipe-right game for phones and browsers. It was inspired by *Reigns*, by Nerial, in which a monarch answers one question at a time and keeps four powers in balance. The army, gold, people and church of our first deck, *The Uneasy Crown*, are close to the four in that game.

Nothing moves and nothing is timed in a game like this. That suits a console with 128 bytes of memory. It also means the picture can be as detailed as the machine allows, because it only has to sit still.

I was curious whether the 2600 could do something similar. The logic looked easy enough for the 6507, and a swipe is only left or right on a joystick. I thought the real challenges would be the story and drawing it on the screen. The first spec came out of that.

## The design it started from

[The original spec](docs/00-original-spec.md) is in the repository, unchanged. It is marked draft 0.2, has a list of risks, and ends with five open questions. It planned one world on a 32K cartridge, four lines of twelve letters, and a fixed story where every path was twenty cards long.

Very little of that survived. [How it works](docs/how-it-works.md) has the full list of differences, with reasons.

## Decisions, and what was turned down

| Question | Turned down | Chosen | Why |
| --- | --- | --- | --- |
| How many worlds? | One to a cartridge | Six, picked from a menu, with room for more | I wanted new decks to be easy to add |
| What picture? | A small picture and twelve letters a line, with no flicker | 96 dots across everywhere, and 24 letters a line | I wanted the fine dots we had used for Conway's Life |
| Whose art? | SwipeVerse's paintings, converted | New pictures drawn for this screen | The paintings were tried. At 96 dots and one colour a row they came out as noise |
| Whose stories? | SwipeVerse's decks, cut down | New, short ones | A card here holds about 60 letters |
| Where do the bars go? | Four in a row, all one colour | Stacked, each with its own colour, name and icon | I asked for colour. The console gives this picture one colour a row, so four colours need four rows. The card's picture lost eleven rows to pay for it |
| What deals the next card? | A fixed path through the story | Your answers, stirred into one byte | I asked for the trick *Pitfall!* used to make its jungle |
| What is it called? | SwipeVerse 2600, Either/Or, Fork, Both Ends, Sway | Many Worlds | Nobody swipes a joystick. Many Worlds names the cartridge and what each answer does |
| Flicker or a steady picture? | One or the other | Both, chosen on the title page. It starts steady | Solid flickers. Scanlines are steady and dimmer. Which is easier to look at is up to the player |
| Is each run different? | The same answers always tell the same story | A new tale each time, and RESET tells the last one again | See "One direction wins" below |
| A processor in the cartridge? | Yes | No | The console's own 6507 does all the work |

## The first build, and what was wrong with it

The models turned the spec and my instructions into a cartridge, a landing page and a set of tests. Within ten minutes of getting it I was asking how to leave a deck half way through. My next message asked whether there should be more cards, whether it was obvious what you were managing, and whether the bars could have icons.

The answers were yes, no and yes. The bars were never introduced, and the letters were three dots wide, so ARMY read as ARHY. Before anything was rebuilt I was shown a drawing of a card with icons and a clearer font next to the real one.

I asked for all of it, and for two things more. I wanted each bar to fill with its own colour. And I wanted a story that branched, so that a decision would mean something. I remembered that *Pitfall!* made its jungle with a shift register, and asked if we could use that.

## The second build

That message became build 0.2, and it is closer to a new game than to a fix. The decks grew from 12 to 14 cards to about 20. Each answer is stirred into one byte, and that byte picks the next card. An answer can also leave a mark that brings a card back later: spare the witch and she may return, hire the dragon and the last card changes.

The Uneasy Crown was rewritten first, as the pattern. The other five decks were then grown by separate AI sessions, each given one deck and the checks it had to pass.

## The name

I asked whether SwipeVerse 2600 was a good name or whether the game should have its own. The model's pick was Either/Or, with Many Worlds third on its list. I thought of *Reigns* and leaned towards Many Worlds, and asked for both to be checked. "Either/or" turned out to be the usual label for quiz and party games. Many Worlds it was.

## The box

Atari's boxes promised far more than the cartridges could show. I asked for a landing page that was over the top in the same way: grand paintings, loud copy, simple games. About twenty paintings were made and eight were kept. The model ignored parts of what it was asked for. The astronaut was meant to ride a rocket and is riding the pizza. That one stayed because it is funnier.

Every painting on the page has a real screen beside it, marked "as played".

## Playing it on the console

I played build 0.3 in Stella, in the browser and from a Harmony cartridge on a real Atari 2600. After that I asked for a choice on the title page between the solid picture, which flickers, and scanlines, which do not. It took a second way of drawing the screen. A test compares the two, dot for dot.

The flicker is tough on a real console. Scanlines are the way to play it there, so since build 0.4.1 the cartridge starts with them.

## One direction wins

I am writing a book about making games this way, and I added a chapter on this one. To get real numbers for it, a model counted every possible run. It found that you could win four of the six decks by pushing the same way at every card, without reading a word.

Sid Meier is often quoted as saying that a good game is a series of interesting decisions. A deck you can win without reading has none. So I took the finding back to the game and asked for an audit.

The advice that came with the finding was to start each run from a different place. The audit tried that in simulation first, and found it was not enough. In some decks one side's costs happened to cancel out, so leaning that way was safe from most starts. Always pushing right still won *Pizza Rocket* 65 times in 100. The audit also found that a player who read the words would nearly always win.

Five changes were proposed and I agreed to them. They are build 0.4:

1. **A new tale each run.** The moment you press fire decides it. RESET tells the same tale again.
2. **Left and right swapped** on some cards in every deck, until neither side was the safe one.
3. **Higher stakes late in a run.** The last cards move the bars further, and further still at difficulty A.
4. **More answers that come back.** Eighteen new cards, three to a deck. The Crown's gold was also evened out, because half the runs lost by tossing a coin ended with an empty vault.
5. **Clearer answers.** A model that could not see the effects guessed which way each bar would go. Where it guessed wrong, the words were changed.

| Runs won in 100, by a simulated player | Before | After |
| --- | --- | --- |
| Always pushing right, *Pizza Rocket* | 65 | 10 |
| Always pushing left, *Neon Alley* | 63 | 11 |
| Going by the words, all decks | 93 to 99 | 88 to 97 |
| Going by the words, all decks, difficulty A | | 68 to 83 |

"Before" is the old decks started from 256 different places, so that the two can be compared. The tests now fail if pushing one way ever does better than tossing a coin.

The third row of that table is still high. The simulated reader weighs the bars perfectly, and a person will not, so the number cannot say how hard the game feels. Playing it can.

I have played build 0.4, and it has a tougher feel. It matters more now that you read the card, because the decision means something. There is more work to do and I will tweak it over time, but it is in a good state for an early release.

## A tale to keep

Late in December I asked what else our games could send to a phone. The Fortune Machines already did it, with a code on the screen that opens your reading on a web page. *Lot & Block* came first, with a report of your town. *Many Worlds* was next.

It turned out to be the small one. A run is decided by the world, the tale's number, the difficulty and your answers, so the link needs nine letters, and the web page plays the run again. The page was made first, with eight runs played by a program, so that I could look at it before the cartridge was touched. I liked the look of the reports and said to start on the cartridge.

That is build 0.5: push right at an ending. The words and the odds are the same as in 0.4.

## What the record shows

I sent nine messages in the session that made builds 0.1 to 0.3, and about ten since that changed the game, its page or its extras. Most were a few lines long. A generative AI model wrote this page from those messages, the replies to them and the commits, and took its numbers from them.

The first three builds were made in one evening, and the commits show it. The spec came before that evening, and so did [the lab kit](https://github.com/retroverse-studios/atari-lab-kit) the game is built on, which grew out of [a Conway's Life cartridge](https://github.com/retroverse-studios/b3s23), and SwipeVerse itself. The change that did most to make it a game came more than two weeks later.

The git history is thin in places. The first commit holds a finished build, so nothing shows the steps inside it.

## What is still open

- How hard the ordinary setting should be, after more play.
- PAL televisions, and a warning sound when a bar is near its end. Both were in the spec and are not built.
- Tests on an UnoCart and a Wi-Fi cartridge.
- A comic for each world, in outline only.
- Worlds from other people. [Suggest one](CONTRIBUTING.md).

Mistakes may remain. If you find one, please [open an issue](https://github.com/retroverse-studios/many-worlds/issues) or send a pull request.

The people who worked out how to make this console do these things are the experts here. I am a long-time watcher who makes things with AI. More of that work is at [2600.retroverse.studio](https://2600.retroverse.studio/) and [Cartridge Worlds](https://worlds.retroverse.studio/), and the method is the subject of the book [*Design the Game, Direct the AI*](https://michael-borck.github.io/design-the-game-direct-ai/).
