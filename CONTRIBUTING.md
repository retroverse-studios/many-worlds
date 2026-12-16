# Adding a world

There are two ways in.

**Suggest one.** [Fill in the form](https://github.com/retroverse-studios/many-worlds/issues/new?template=suggest-a-world.yml): who you are, four bars and three cards. Somebody here may build it, with credit to you.

**Send a whole deck.** Open a pull request with one new folder under `decks/`. [docs/adding-a-deck.md](docs/adding-a-deck.md) has the format. No assembly is needed. Before you send it:

```
python3 tools/deck.py check decks/70-my-world/deck.toml
python3 tools/sim.py decks/70-my-world/deck.toml
python3 tools/art.py check decks/70-my-world/art/*.png
```

**Or try it in SwipeVerse first.** [SwipeVerse](https://swipeverse.app/) is the browser game this cartridge grew from. It has a deck editor and a [community store](https://store.swipeverse.app/), so a world can be built, played and shared there without a new ROM. The two use different deck files and the cartridge's cards are much shorter, so a deck has to be rewritten to move from one to the other.

## How a world is chosen

Michael Borck picks them, by playing them. A good world has:

- somebody worth being, and four bars that pull against each other;
- answers whose words tell you which way the bars will go, if you think about it;
- a few choices that come back;
- endings worth losing for.

It must be your own work, with nobody else's characters, names or art.

## AI

Use it or don't. A good deck is a good deck, and the choice is made by playing it. If you would like to say how you made yours, say so and it goes in the credits as you wrote it. Nobody checks, and leaving it out counts for nothing either way.

## Where it goes

A finished ROM cannot be added to, so a new world means a new build. This cartridge has room for about five more. If enough good ones arrive they get a cartridge of their own, Many Worlds Volume 2, which would hold about eleven.

Decks are under the MIT licence and documents and paintings under CC BY-NC-SA 4.0, like the rest of the project. You keep the copyright in what you wrote.
