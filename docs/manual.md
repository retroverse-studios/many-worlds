# Many Worlds: how to play

A SwipeVerse cartridge for the Atari 2600. One cartridge, six small worlds. Each world is a deck of cards. A card asks a question and offers two answers. Every answer moves some of your four stats. Let any stat run out, or fill up, and the run is over.

## The controls

| | Choosing a world | In a run |
|---|---|---|
| Joystick left, right | Turn to the next world | Pick the left or the right answer |
| Fire | Play the world on show | Commit the answer you picked |
| RESET | Back to the title | The same tale again from its first card |
| SELECT | | Leave the run, back to choosing a world |
| Joystick up, down | On the title: the picture solid or in scanlines | |

The left difficulty switch sets the stakes: see [The stakes](#the-stakes). It counts from the next time a run starts. The right difficulty switch and the colour switch do nothing.

In the web player the keys are these:

| Key | What |
|---|---|
| Arrow keys, or W, A, S and D | The joystick |
| Space | Fire |
| Shift+Space | SELECT |
| Shift+Enter | RESET |

SELECT and RESET are also buttons under the picture. In Stella, SELECT is F1 and RESET is F2.

## Choosing a world

The cartridge opens on its title. Push left or right to turn through the worlds. Each has a cover: its four stats at the top, a picture, its name and a line about it. The count after the name says which it is: `3/6` is the third of six. Fire plays the one on show.

## A card

From the top of the screen:

- **The four stats**, one to a line, each in its own colour. An icon, a name, and a bar. Every world has its own four: an army and gold in one, snacks and smugness in another. A bar starts half full, and the dotted line shows how far it could go.
- **A picture.**
- **The question.**
- **Two answers.** The first, with `<`, is the left answer. The second, with `>`, is the right.

Push the joystick left or right. That answer lights up. So do the stats it would move, while the others go dim, and a dash appears under each moving stat's name. A short dash is a change of 1 or 2, a longer one 3 or 4, and a dash as long as the name 5 or more. Nothing says which way the stat will go. You have to work that out from the words. Pushing the other way changes your mind.

Fire commits the answer. The bars move and the next card comes up.

A stat that is three points or fewer from either end of its bar flashes white. That is the warning.

## The story

A run is a story, and your answers steer it.

- The first card is always the same. After it, **which card comes next depends on every answer you have given so far.** Change one answer and the rest of the run goes another way.
- **Every run is a new tale.** The cartridge starts a tale from the moment you press fire, so the same answers will not carry you through twice. RESET tells the same tale again: give the same answers and it goes the same way, or change one and see what you missed.
- **Some answers come back.** Spare the witch and she may turn up later with a cure. Hire the dragon and it may ask for a rise. Those later cards never appear in a run where you chose otherwise.
- **Some answers lead straight into a scene** of two or three cards.
- After about ten cards comes the last one, which can also depend on what you did.

A run shows about eleven of a world's two dozen cards, so a second run is not the first one again.

## The stakes

After the fourth card of the shuffle everything gets bigger. Every answer moves its stats one point further than it would have early on, right through to the last card. The dashes show the new size. Set the left difficulty switch to A and it is two points further. B is the ordinary game.

So the first half of a run is the time to get your bars near the middle.

## How a run ends

- **A stat reaches the left end of its bar.** You ran out of it.
- **A stat reaches the right end.** You have too much of it, which is just as fatal. Each world has eight of these endings, two a stat.
- **You reach the end of the story.** Each world has three good endings. One of them needs something you did earlier.

Fire plays the world again as a new tale. RESET plays the same tale again. SELECT goes back to choose another.

## Solid or scanlines

The screen is 96 dots across, more than the 2600 can draw in one pass. So it draws half the columns on one frame and the other half on the next, 30 times a second each. On an old television the glow of the tube joins them. In an emulator, turn on phosphor blending. The web player here already has. This is the same picture B3/S23 uses.

That is the solid picture, and the cartridge starts with it. On a real console the flicker is hard on the eyes, so push up or down on the title for scanlines. Do the same anywhere else if it bothers you. Then every dot is drawn on every frame, one line tall with a dark line under it, and nothing flickers. The picture is dimmer, and neighbouring letters sit a line apart. The top line of the title says which picture is on. Your choice lasts until the power goes off.

## Playing it

- **In a browser.** Open the landing page and press POWER ON.
- **In Stella.** Open `downloads/many-worlds.bin`. If the picture is wrong, set the cartridge type to 3E in Game Properties, and turn Phosphor on.
- **On a console.** A Harmony, UnoCart or PlusCart cartridge runs 3E files. An earlier build, 0.3, was played from a Harmony on a real Atari 2600.

## More worlds

Many Worlds grew from [SwipeVerse](https://swipeverse.app/), a free game of the same kind for phones and browsers, with longer cards, a deck editor and a community store.

## How this was made

Michael Borck had the idea and sets the direction. The code, the decks, the pictures, the tests and this manual were written with generative AI models under his direction. [AI-USE.md](../AI-USE.md) has the full account.
