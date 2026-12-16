# The paintings

- `box-front.jpg`: the composed box front, 1500 by 2000. `tools/box.py` sets the type over `boxart.jpg`.
- `boxart.jpg`: the painting on the box. A cloaked traveller on a golden road, a dragon on a crag, a rocket rising past a ringed sun.
- `key.jpg`: the wide painting on the landing page. The same traveller, the same road, a saucer and a ringed planet.
- `crown.jpg`, `neon.jpg`, `cat.jpg`, `doom.jpg`, `pizza.jpg`, `landfill.jpg`: one for each world.

The posters use the six world paintings, enlarged to A3 with a little paper grain. `tools/extras.py` sets their type. They are soft up close, which is the price of a painting about 1,100 dots wide.

None of them looks like the game, and that is the idea. Boxes for the Atari 2600 were painted that way: the painting is how the game feels, and the screen is how it looks. The landing page shows a real screen beside each painting and says which is which.

`python3 tools/box.py` composes the box front again and writes the landing page's smaller copies to `assets/art/`.

## How the paintings were made

With a generative image model run on Michael's own machine: limn, with the SDXL model `juggernautXL_v9`, on 2026-11-29. The model cannot spell, so the prompts ask for no lettering and all the type is set afterwards. Seventeen were made and eight chosen. Some still have scribbles that look like signs or signatures; `tools/box.py` trims the bottom edge, where most of them are.

Every prompt began `1981 vintage video game box art, epic airbrushed painting:` and ended `rich saturated gouache and airbrush, dramatic rim light, 1980s pulp illustration, no text`, with this negative prompt:

    text, letters, numbers, words, typography, logo, watermark, signature, frame, border, photo, 3d render, anime

| Painting | Size | Seed | The middle of the prompt |
|---|---|---|---|
| `boxart.jpg` | 896 by 1152 | 31 | a lone cloaked traveler seen from behind standing at a fork in a glowing golden road, the road splits left and right and keeps splitting into dozens of branching paths that rise into a black starry sky, each path ends at a different floating world: a medieval castle with a dragon, a neon purple city, a volcano fortress, a silver rocket beside a ringed blue planet, a desert at sunset, immense scale, awe and wonder |
| `key.jpg` | 1344 by 768 | 8 | a glowing golden road across a vast alien plain forks again and again into many branching paths toward the horizon, at the end of each path a different world under its own sky: a medieval castle with a dragon, a neon purple city, an erupting volcano fortress, a silver rocket lifting off toward a ringed blue planet, a desert with a huge setting sun, a lone cloaked traveler in the foreground at the first fork seen from behind, immense scale, awe and wonder |
| `crown.jpg` | 1152 by 896 | 12 | a nervous young monarch slumped on an enormous golden throne in a torchlit medieval great hall, a jewelled crown far too large slipping over the eyes, a huge red dragon coiled behind the throne peering over the monarch's shoulder, courtiers whispering in the shadows |
| `neon.jpg` | 1152 by 896 | 12 | a lone hacker in a long coat and mirrored visor standing in a rain soaked alley at night, towering megacorporation skyscrapers looming above, glowing purple and cyan neon signs with abstract shapes, steam, puddle reflections, cyberpunk city |
| `cat.jpg` | 1152 by 896 | 3 | a majestic fluffy house cat wearing a small golden crown seated on a red velvet throne, human servants in butler uniforms bowing low and offering a silver platter with a fish, palace interior, regal dramatic light, humorous and grand |
| `doom.jpg` | 1152 by 896 | 12 | a terrified young office intern in a shirt and tie carrying a tray of coffee cups through a supervillain's lair inside a volcano, glowing lava, a caped villain in a high backed chair seen from behind, a shark tank, a giant ray cannon aimed up through the crater at the moon |
| `pizza.jpg` | 1152 by 896 | 3 | a heroic astronaut courier in a retro space suit riding a silver rocket ship through an asteroid field, proudly holding a steaming pizza box, the giant blue planet Neptune looming ahead, stars, speed lines |
| `landfill.jpg` | 1152 by 896 | 12 | a vast desert at sunset, a yellow bulldozer pushing thousands of grey video game cartridges into an enormous pit, one single cartridge in the foreground standing upright and glowing with heroic golden light, dust clouds, dramatic orange sky |

The model did not paint everything it was asked for. The box painting has one road and no fork, the cat has no butlers, and the astronaut is riding the pizza.

The paintings are under CC BY-NC-SA 4.0: `LICENSE-DOCS`.
