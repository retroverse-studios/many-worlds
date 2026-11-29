# SwipeVerse 2600: how to play

One cartridge, six small worlds. Each world is a deck of cards. A card asks a question and offers two answers. Every answer moves some of your four stats. Let any stat run out, or fill up, and the run is over.

## The controls

| | Choosing a world | In a run |
|---|---|---|
| Joystick left, right | Turn to the next world | Pick the left or the right answer |
| Fire | Play the world on show | Commit the answer you picked |
| RESET | Back to the title | The deck again from its first card |
| SELECT | | Back to choosing a world |

Up and down do nothing. The difficulty and colour switches do nothing.

## Choosing a world

The cartridge opens on its title. Push left or right to turn through the worlds, one cover each, with a line or two about it. The top line counts them: `3/6` is the third of six. Fire plays the one on show.

## A card

From the top of the screen:

- **The four stats' names.** Each world has its own: an army and gold in one, snacks and smugness in another.
- **A bar under each name.** It starts half full. The dotted line shows how far it could go.
- **A picture.**
- **The question.**
- **Two answers.** The first, with `<`, is the left answer. The second, with `>`, is the right.

Push the joystick left or right. That answer lights up, and a dash appears under each stat it would move. A short dash is a small change and a long one a big change. The dash does not say which way. You have to work that out from the words. Pushing the other way changes your mind.

Fire commits the answer. The bars move and the next card comes up. Which card comes next can depend on what you answered.

## How a run ends

- **A stat reaches the left end of its bar.** You ran out of it.
- **A stat reaches the right end.** You have too much of it, which is just as fatal. Each world has eight of these endings, two a stat.
- **You reach the end of the story.** Each world has two good endings, and its last card chooses between them.

A run is about ten cards and takes a few minutes. Fire plays the world again. SELECT goes back to choose another.

## The picture flickers

The screen is 96 dots across, more than the 2600 can draw in one pass. So it draws half the columns on one frame and the other half on the next, 30 times a second each. On an old television the glow of the tube joins them. In an emulator, turn on phosphor blending: the web player here already has. This is the same picture B3/S23 uses.

## Playing it

- **In a browser.** Open the landing page and press POWER ON.
- **In Stella.** Open `downloads/swipeverse-2600.bin`. If the picture is wrong, set the cartridge type to 3E in Game Properties, and turn Phosphor on.
- **On a console.** A Harmony, UnoCart or PlusCart cartridge runs 3E files. Nobody has tried this ROM on one yet.
