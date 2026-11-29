# SwipeVerse 2600: Game Spec

A port of SwipeVerse (swipeverse.app) to the Atari 2600. Retroverse Studios.

Status: draft v0.2, for discussion. Byte and scanline figures are estimates to be proven in the first prototype, not measured values.

## 1. Concept

SwipeVerse 2600 keeps the rules of the web game and shrinks the presentation:

- Each card is a dilemma with two answers. Joystick left or right picks one.
- Every answer shifts four stats: POWER, WEALTH, PEOPLE, KNOWLEDGE.
- If any stat hits either end of its range, the run ends.
- You win by surviving 20 nodes of a branching story and reaching the final card.

A cartridge holds one reality (theme) with one or more stories. The engine is data-driven, so each further reality is a new deck and art set, not new code.

### Which reality first

| Option | Stats reskinned as | Notes |
|---|---|---|
| **Cyberpunk Dystopia (recommended launch cart)** | GRID, CREDITS, STREET, DATA | Already a SwipeVerse reality, covers the "AI taking over" idea, and neon-on-black suits one colour per scanline |
| Mystical Kingdom | CROWN, COIN, CROWD, LORE | Existing reality; the most familiar pitch, so the least distinctive |
| Noir detective (new) | MUSCLE, CASH, STREET, LEADS | Best fit for the art constraints (silhouettes, blinds, one colour per row) and a branching 20-node case suits the story-graph structure. Would be a new reality that can flow back to the web version |

Recommendation: ship Cyberpunk first because the deck and tone already exist, and write Noir as the second cart.

## 2. The four stats

The web game uses 0 to 100. The 2600 version stores 0 to 15, starting at 8, and ends the run at 0 or 15. The deck compiler scales web effects down (roughly divide by 6, minimum magnitude 1).

Each stat has a low ending and a high ending, giving eight losses per reality. Cyberpunk example:

| Stat | At 0 | At 15 |
|---|---|---|
| POWER (GRID) | The corps roll over you | You become the thing you were fighting |
| WEALTH (CREDITS) | Evicted, deleted from the ledger | Too rich to ignore; a bigger fish buys you out |
| PEOPLE (STREET) | The street turns on you | The crowd makes you a messiah and burns the city in your name |
| KNOWLEDGE (DATA) | Blind; you walk into the trap | You know too much; the banned tech rewrites you |

## 3. Core loop

1. Show the current node (speaker, dilemma, two answer labels).
2. Player holds LEFT or RIGHT: the stats that would change start flashing. Which stats, not which direction.
3. Player presses FIRE while holding a direction to commit.
4. Apply effects, play a sound, increment the node counter.
5. If a stat is at 0 or 15, show that ending. If the node is marked final, show the win ending. Otherwise follow the chosen answer's link to the next node.

A full run is 20 nodes, about 3 to 6 minutes.

## 4. Controls

| Input | Action |
|---|---|
| Joystick LEFT (hold) | Preview left answer |
| Joystick RIGHT (hold) | Preview right answer |
| FIRE while holding | Commit |
| RESET | New run |
| SELECT | Choose story (title screen) |
| Left difficulty switch | A: effects are 1.5x. B: normal |

Because the whole game is LEFT, RIGHT and FIRE, the Phase 1 voice joystick from the Speech-to-Atari plan works with no changes: "left" and "right" hold a direction, "confirm" pulses fire. A voice build option can commit on the word alone.

## 5. Screens and the 96x80 art

The 96-pixel bitmap is two 48-pixel sprite passes shown on alternate frames, so it flickers at 30 Hz (25 Hz on PAL). That is fine for a picture you look at for a few seconds and tiring for a screen you read for minutes. The spec therefore splits the display:

**Art screens (96x80, 2 scanlines per row, 160 scanlines, one colour per row)**

- Title
- Loss endings (eight, or four images shared by each stat's low and high ending with different captions)
- Win ending per story
- Optional: a full-size scene at key story beats (for example nodes 1, 10 and 20)

**Card screen (flicker-free, 48-pixel kernel)**

Approximate NTSC budget, 192 visible scanlines:

| Region | Scanlines | Notes |
|---|---|---|
| Top margin | 6 | |
| Four stats | 30 | Playfield bars, 16 steps, one colour each, flash on preview |
| Card scene | 64 | 48x32, 2 scanlines per row, one colour per row |
| Gap | 8 | Sprite repositioning |
| Dilemma text | 44 | 4 lines of 12 characters, 3x5 font in a 4-pixel cell |
| Answer labels | 10 | Two labels of 5 characters, for example `<DENY  PAY >`; the held side highlights |
| Node counter | 10 | `07/20` |
| Spare | 20 | Gaps between regions |

48 characters per dilemma is tight. Web cards will need rewriting in a telegraphic style, not just truncating.

## 6. Story data

### Node record (about 45 bytes)

| Field | Size | Notes |
|---|---|---|
| Scene image | 4 bits | Index into up to 16 card scenes |
| Flags | 4 bits | Final node, art screen before this node, and so on |
| Left effects | 2 bytes | Four signed nibbles, -7 to +7 per stat |
| Right effects | 2 bytes | Same |
| Left next node | 1 byte | Supports jumps and loops |
| Right next node | 1 byte | |
| Left and right labels | 7 bytes | 2 x 5 characters at 5 bits, packed |
| Text | up to 30 bytes | 48 characters at 5 bits each |

### Story rules

- A story is a graph of 40 to 60 nodes; any path from start to a final node is 20 nodes long.
- Target for v1: two stories on the cart, about 100 nodes in total.
- No random draw is needed for the core game, which removes the shuffle and repeat-tracking logic. Optional: a node can link to a small pool and pick one at random, for replay variety.
- Balance rule for authors: every answer should cost something. Most answers move two or three stats, at least one up and one down, magnitudes 1 to 3.

### Sample nodes (Cyberpunk)

Stats abbreviated P (Power), W (Wealth), E (People), K (Knowledge).

| Dilemma | Left | Right |
|---|---|---|
| A FIXER OFFERS A STOLEN CORP KEYCARD. | PASS: W+1 K-1 | BUY: W-2 P+2 |
| THE BLOCK IS DARK. SPLICE THE CORP GRID? | LEAVE: E-2 | SPLICE: E+2 P-1 K+1 |
| A RIPPERDOC HAS BANNED NEURAL WARE. | WALK: K-1 E+1 | JACK: K+3 E-1 W-2 |
| THE MEGACORP WANTS TO HIRE YOU. QUIETLY. | SPIT: P-2 E+2 | SIGN: W+3 E-3 |
| A ROGUE AI ASKS YOU TO OPEN A PORT. | DENY: K-1 P+1 | OPEN: K+3 P-2 |
| RIOT ON LEVEL 9. THE GANGS WANT GUNS. | CALM: E-1 W+1 | ARM: E+2 P+2 W-2 |

## 7. Sound

Two TIA voices, no music during play.

- Preview: soft tick when the stick moves.
- Commit: rising blip for right, falling for left.
- Warning: slow pulse when any stat is at 2 or below, or 13 or above.
- Ending: a short stinger per ending family; a brief title jingle.

## 8. Technical target

**Cartridge: F4SC (32K ROM, 128 bytes of extra RAM), pure 6507.** Runs on real carts and on Harmony, UnoCart and PlusCart.

### ROM estimate

| Item | Bytes |
|---|---|
| Engine, kernels, sound | 5,000 |
| Font (40 glyphs) and stat tables | 400 |
| 12 card scenes, 48x32 plus colour tables | 2,700 |
| 100 nodes at about 45 bytes | 4,500 |
| 10 art screens, 96x80 plus colour tables (about 1,040 each) | 10,400 |
| Bank overhead and stubs | 1,000 |
| **Total** | **about 24,000 of 32,768** |

Suggested banks: 0 engine and card kernel, 1 to 2 story data and card scenes, 3 art kernel, 4 to 6 art data, 7 spare.

### RAM

- Base 128 bytes: four stats, node counter, current node, story id, preview state, sound state (4), kernel pointers and temporaries (about 40), stack. Plenty of headroom.
- Superchip 128 bytes: pre-rendered text. 4 lines x 5 rows x 6 bytes = 120 bytes.

Text is static once a card appears, so it is unpacked and rendered into the Superchip RAM once, spread over a few frames in vertical blank, and the kernel simply streams it.

### TV formats

NTSC first. PAL60 as a palette swap. True PAL50 is out of scope for v1 (the 96-pixel flicker is noticeably worse at 25 Hz).

### Toolchain

- DASM and Stella (phosphor effect on, to judge the art screens fairly), Gopher2600 for timing checks.
- Python build scripts:
  - `deck.py`: reads a SwipeVerse deck export, scales effects to nibbles, validates (48-character text, 5-character labels, legal glyphs, 20-node path length, no dead links) and packs to assembler data.
  - `art.py`: PNG to 96x80 two-pass sprite data plus a per-row colour table; also 48x32 card scenes. The existing pixel-art card scenes are a starting point but will need redrawing at this size.
  - `sim.py`: plays thousands of random and simple-strategy runs through the graph to check balance (win rate, ending distribution) before anything is burned to ROM.

The web deck editor could gain a "2600 export" check that warns when a card exceeds the character limits.

## 9. Milestones

1. **Kernel proof.** Card screen with hard-coded text, one scene, four stats. This answers the main risk.
2. **Art proof.** One 96x80 image displayed from its own bank, with the converter script.
3. **Engine.** Node graph, effects, endings, with a 10-node test story.
4. **Tooling.** Deck compiler and balance simulator.
5. **Content.** Two 20-node-path stories, all scenes and art.
6. **Polish.** Sound, PAL60, difficulty switch, playtesting on hardware.
7. **Voice.** Test with the voice joystick; add the commit-on-word option.

## 10. Risks

| Risk | Mitigation |
|---|---|
| Text kernel timing and the 120-byte text buffer leave almost no Superchip RAM free | Prototype first (milestone 1). Fallbacks: 3 lines of text, or a taller gap between lines with per-line rendering |
| 48 characters and 5-character labels are too little for existing SwipeVerse cards | Rewrite 20 web cards on paper before any code. If it fails, move to a 96-pixel flickered text mode (24 characters per line) or the ARM route below |
| 96-pixel flicker looks poor on LCDs and in emulators without phosphor | Keep art screens short-dwell; never put reading text on them |
| Art cost of about 1K per image limits variety | Share ending images across low and high endings; drop story-beat scenes first |

**Enhanced alternative.** A CDFJ or DPC+ build has the cart's ARM chip render text and feed the kernel, which makes 24 to 32 characters per line and much larger stories practical. The cost is that it only runs on Harmony-class and UnoCart-class carts and the toolchain is heavier. Recommendation: build the F4SC version first and keep the deck format identical so an enhanced build can reuse it.

## 11. Future work

- Further reality carts: Mystical Kingdom, Galactic Imperium, Noir.
- SaveKey or AtariVox EEPROM for unlocked endings.
- AtariVox speech: a short phrase per node.
- PlusROM: download community stories to the cart.
- Voice data mode (word tokens) so the player can speak the answer label itself.

## 12. Open questions

1. Is the 96x80 mode you have in mind a specific existing kernel (for example the batari Basic titlescreen 96x2 minikernel), and are you writing in bB or assembly? The spec assumes assembly and a 2-scanline, one-colour-per-row bitmap.
2. Should full-size art appear at story beats during a run, or only for title and endings?
3. Is FIRE to commit right, or should a held direction commit after a short delay (better for a voice-only build)?
4. Are 48-character dilemmas and 5-character answer labels acceptable as a creative constraint?
5. What does the SwipeVerse deck export look like? The compiler and node record should be shaped around it.
