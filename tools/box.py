"""Compose the box front from a painting, and make the landing page's copies of the paintings.

    python3 tools/box.py            (writes art/box-front.jpg and assets/art/*.jpg)

The paintings in art/ come from an image model that cannot spell, so they are
made without lettering and all the type is set here: a brand band, the title,
five rules in the colours of the cartridge's logo, the painting in a window,
and a foot band. art/README.md says how each painting was made.

Uses macOS's HelveticaNeue.ttc through Pillow.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ART = os.path.join(ROOT, "art")
OUT = os.path.join(ROOT, "assets", "art")
W, H = 1500, 2000
INK, PAPER, DIM = (11, 11, 16), (244, 238, 224), (158, 152, 140)
RULES = [(184, 50, 50), (214, 108, 58), (232, 232, 74), (111, 210, 111), (101, 160, 225)]
TTC = "/System/Library/Fonts/HelveticaNeue.ttc"
WORLDS = ("crown", "neon", "cat", "doom", "pizza", "landfill")
TRIM = 0.035                    # off the bottom of every painting, where the model leaves a scribble like a signature


def face(*want):
    for i in range(24):
        try:
            f = ImageFont.truetype(TTC, 40, index=i)
        except OSError:
            break
        if all(w.lower() in f.getname()[1].lower() for w in want):
            return i
    return 0


def font(size, *want):
    return ImageFont.truetype(TTC, size, index=face(*want))


def spaced(d, xy, text, f, fill, gap, anchor="l"):
    """Text with `gap` pixels between its letters. anchor 'l' or 'r'."""
    widths = [d.textlength(ch, font=f) for ch in text]
    total = sum(widths) + gap * (len(text) - 1)
    x = xy[0] - (total if anchor == "r" else 0)
    for ch, w in zip(text, widths):
        d.text((x, xy[1]), ch, font=f, fill=fill)
        x += w + gap
    return total


def trimmed(name):
    im = Image.open(os.path.join(ART, name)).convert("RGB")
    return im.crop((0, 0, im.size[0], round(im.size[1] * (1 - TRIM))))


def box_front():
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    small = font(34, "Bold")
    spaced(d, (80, 62), "RETROVERSE STUDIOS", small, PAPER, 12)
    spaced(d, (W - 80, 62), "GAME CARTRIDGE FOR THE 2600", small, DIM, 6, "r")
    # the title, as wide as the box allows
    size = 400
    while True:
        title = font(size, "Condensed", "Black")
        if d.textlength("MANY WORLDS", font=title) <= W - 160:
            break
        size -= 4
    d.text((76, 118), "MANY WORLDS", font=title, fill=PAPER)
    bottom = 118 + d.textbbox((0, 0), "MANY WORLDS", font=title)[3]
    y = bottom + 34
    for c in RULES:
        d.rectangle((80, y, W - 80, y + 13), fill=c)
        y += 21
    tag = font(38, "Bold")
    spaced(d, (80, y + 18), "A SWIPEVERSE CARTRIDGE", tag, RULES[2], 6)
    spaced(d, (W - 80, y + 18), "SIX WORLDS IN ONE", tag, PAPER, 6, "r")
    top = y + 96
    # the painting in its window
    win = (80, top, W - 80, H - 190)
    p = trimmed("boxart.jpg")
    ww, wh = win[2] - win[0], win[3] - win[1]
    scale = max(ww / p.size[0], wh / p.size[1])
    p = p.resize((round(p.size[0] * scale), round(p.size[1] * scale)), Image.LANCZOS)
    x0 = (p.size[0] - ww) // 2
    y0 = round((p.size[1] - wh) * 0.35)
    im.paste(p.crop((x0, y0, x0 + ww, y0 + wh)), win[:2])
    d.rectangle(win, outline=PAPER, width=4)
    foot = font(36, "Bold")
    spaced(d, (80, H - 140), "ONE STICK.  TWO ANSWERS.  EVERY ANSWER COSTS YOU.", foot, PAPER, 3)
    spaced(d, (80, H - 86), "128K  ·  1 PLAYER  ·  JOYSTICK", foot, DIM, 5)
    spaced(d, (W - 80, H - 86), "RV-MW06", foot, DIM, 5, "r")
    im.save(os.path.join(ART, "box-front.jpg"), quality=93)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    box = box_front()
    box.resize((900, 1200), Image.LANCZOS).save(os.path.join(OUT, "box-front.jpg"), quality=86)
    trimmed("key.jpg").save(os.path.join(OUT, "key.jpg"), quality=84)
    for w in WORLDS:
        p = trimmed(w + ".jpg")
        p.resize((960, round(p.size[1] * 960 / p.size[0])), Image.LANCZOS).save(os.path.join(OUT, w + ".jpg"), quality=82)
    sizes = {f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in sorted(os.listdir(OUT)) if f.endswith(".jpg")}
    print("assets/art:", ", ".join(f"{f} {k}K" for f, k in sizes.items()))


if __name__ == "__main__":
    main()
