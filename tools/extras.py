"""Make the things to print: the box, the cartridge's labels, the posters, the manual and the hint book.

    python3 tools/extras.py [box] [posters] [manual] [story] [hints]        (everything, with no names)

Writes to downloads/print/, with small pictures of them for the landing page
in assets/print/, and manual.html and making-of.html (from MAKING-OF.md) beside index.html.

  many-worlds-box.pdf               front and back, 5 by 6 2/3 inches a page
  many-worlds-labels-a4.pdf, -letter.pdf   the front and end labels, twice, with crop marks
  poster-WORLD.pdf                  a poster for each world, A3 at 200 dots an inch
  many-worlds-posters.pdf           all six
  many-worlds-manual.pdf            docs/manual.md, A5
  many-worlds-hint-book.pdf         A5. Its tables come from the deck files, so they are the cartridge's own

The box front is tools/box.py's: run that first if the painting changes. The
paintings have no lettering, and all the type is set here. Needs Pillow,
markdown and the weasyprint command; uses macOS's HelveticaNeue.ttc.
"""
import html, os, random, re, subprocess, sys, tempfile

import markdown
from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import box as B    # noqa: E402
import deck as D   # noqa: E402
import sim as S    # noqa: E402

ROOT = B.ROOT
OUT = os.path.join(ROOT, "downloads", "print")
SMALL = os.path.join(ROOT, "assets", "print")
INK, PAPER, DIM, RULES = B.INK, B.PAPER, B.DIM, B.RULES
DPI = 300
REPO = "https://github.com/retroverse-studios/many-worlds/blob/main/"
SITE = "many-worlds.retroverse.studio"


def small(im, name, width):
    im.convert("RGB").resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(
        os.path.join(SMALL, name + ".jpg"), quality=84)


def fit(d, text, size, width, *want):
    while d.textlength(text, font=B.font(size, *want)) > width:
        size -= 2
    return B.font(size, *want)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for word in text.split():
        if cur and d.textlength(cur + " " + word, font=f) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def rules(d, x0, x1, y, thick, step):
    for c in RULES:
        d.rectangle((x0, y, x1, y + thick - 1), fill=c)
        y += step
    return y


def cover(im, w, h, focus=0.4):
    """The picture scaled and cut to fill w by h. focus: how far down to keep."""
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, round((im.height - h) * focus)
    return im.crop((x, y, x + w, y + h))


# ---------------------------------------------------------------- the box and the labels
def box_back():
    w, h, pad = B.W, B.H, 80
    im = Image.new("RGB", (w, h), INK)
    d = ImageDraw.Draw(im)
    d.text((pad - 4, 50), "MANY WORLDS", font=B.font(150, "Condensed", "Black"), fill=PAPER)
    y = rules(d, pad, w - pad, 236, 9, 14) + 34
    f = B.font(42, "Medium")
    for line in wrap(d, "A card asks a question. You push left or right. Every answer moves your four bars, "
                        "and a bar that empties or fills ends the run. Nothing says which way a bar will go. "
                        "That part is in the words.", f, w - 2 * pad):
        d.text((pad, y), line, font=f, fill=PAPER)
        y += 56
    y += 28
    half = (w - 2 * pad - 40) // 2
    f, g = B.font(40, "Condensed", "Bold"), B.font(30, "Medium")
    decks = [D.load_deck(p) for p in D.deck_files()]
    for i, (dk, what) in enumerate(zip(decks, ("You are the new monarch", "One block against the megacorps", "You are the cat",
                                               "Intern to a supervillain", "A pepperoni for Neptune", "A cartridge nobody buys"))):
        x, yy = pad + (i % 2) * (half + 40), y + (i // 2) * 104
        d.text((x, yy), dk["title"], font=f, fill=RULES[i % 5])
        d.text((x, yy + 48), what, font=g, fill=DIM)
    y += 3 * 104 + 30
    for i, (name, cap) in enumerate((("cover-neon-alley", "Choose a world"), ("card-cat-overlord", "Choose an answer"),
                                     ("card-landfill-1983", "Read the words"), ("ending", "Live with it. Or don't"))):
        shot = Image.open(os.path.join(ROOT, "assets", name + ".png")).convert("RGB")
        shot = shot.crop((120, 20, 680, 530))
        sh = 392
        shot = shot.resize((round(shot.width * sh / shot.height), sh), Image.NEAREST)
        x, yy = pad + (i % 2) * (half + 40), y + (i // 2) * (sh + 64)
        d.rectangle((x, yy, x + half, yy + sh), fill=(0, 0, 0), outline=DIM, width=3)
        im.paste(shot, (x + (half - shot.width) // 2, yy))
        d.rectangle((x, yy, x + half, yy + sh), outline=DIM, width=3)
        d.text((x, yy + sh + 10), cap, font=g, fill=DIM)
    f = B.font(29, "Medium")
    for k, (line, col) in enumerate((("No processor in the cartridge, only memory. Made with the help of generative AI models:", DIM),
                                     (f"the full account is at {SITE}", DIM),
                                     ("FOR THE ATARI 2600  ·  NOT MADE OR ENDORSED BY ATARI", PAPER))):
        d.text((w / 2, h - 170 + 44 * k), line, font=f, fill=col, anchor="ma")
    assert y + 2 * (392 + 64) < h - 170, "the box back is too full"
    return im


def label_front():
    """2 3/4 by 3 3/8 inches, and 1/8 inch of bleed all round."""
    bleed = DPI // 8
    w, h, safe = round(2.75 * DPI) + 2 * bleed, round(3.375 * DPI) + 2 * bleed, 2 * bleed
    im = Image.new("RGB", (w, h), INK)
    d = ImageDraw.Draw(im)
    d.text((safe, safe), "RETROVERSE STUDIOS", font=B.font(26, "Bold"), fill=DIM)
    f = fit(d, "MANY WORLDS", 240, w - 2 * safe, "Condensed", "Black")
    b = d.textbbox((0, 0), "MANY WORLDS", font=f)
    y = safe + 46
    d.text((safe - b[0], y - b[1]), "MANY WORLDS", font=f, fill=PAPER)
    y = rules(d, safe, w - safe, y + b[3] - b[1] + 20, 6, 10) + 18
    bottom = h - safe - 56
    im.paste(cover(B.trimmed("boxart.jpg"), w - 2 * safe, bottom - y, 0.3), (safe, y))
    d.rectangle((safe, y, w - safe, bottom), outline=PAPER, width=3)
    d.text((safe, h - safe - 34), "FOR THE ATARI 2600", font=B.font(27, "Bold"), fill=PAPER)
    d.text((w - safe, h - safe - 34), "RV-MW06", font=B.font(27, "Bold"), fill=DIM, anchor="ra")
    return im


def label_end():
    """2 3/4 by 9/16 inches, and the bleed: the title as it shows on a shelf."""
    bleed = DPI // 8
    w, h = round(2.75 * DPI) + 2 * bleed, round(0.5625 * DPI) + 2 * bleed
    im = Image.new("RGB", (w, h), INK)
    d = ImageDraw.Draw(im)
    rules(d, 0, w, h - bleed - 36, 4, 7)
    d.text((bleed + 40, bleed + 62), "MANY WORLDS", font=B.font(92, "Condensed", "Black"), fill=PAPER, anchor="lm")
    d.text((w - bleed - 40, bleed + 62), "2600", font=B.font(30, "Bold"), fill=RULES[2], anchor="rm")
    return im


def label_sheet(size, front, end):
    page = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(page)
    bleed = DPI // 8
    d.text((150, 130), "MANY WORLDS: CARTRIDGE LABELS", font=B.font(46, "Bold"), fill="black")
    d.text((150, 200), "Print at 100% (actual size). Cut on the crop marks. Front 2 3/4 x 3 3/8 in, end 2 3/4 x 9/16 in.",
           font=B.font(34, "Medium"), fill=(60, 60, 60))
    for k in range(2):
        x = 220 + k * (front.width + 220)
        for im, y in ((front, 440), (end, 440 + front.height + 220)):
            page.paste(im, (x, y))
            for cx, sx in ((x + bleed, -1), (x + im.width - bleed, 1)):
                for cy, sy in ((y + bleed, -1), (y + im.height - bleed, 1)):
                    d.line((cx + sx * (bleed + 12), cy, cx + sx * (bleed + 72), cy), fill="black", width=2)
                    d.line((cx, cy + sy * (bleed + 12), cx, cy + sy * (bleed + 72)), fill="black", width=2)
    return page


def make_box():
    front = B.box_front()
    back = box_back()
    front.save(os.path.join(OUT, "many-worlds-box.pdf"), resolution=DPI, save_all=True, append_images=[back])
    lf, le = label_front(), label_end()
    for name, size in (("a4", (2480, 3508)), ("letter", (2550, 3300))):
        label_sheet(size, lf, le).save(os.path.join(OUT, f"many-worlds-labels-{name}.pdf"), resolution=DPI)
    small(front, "box-front", 480)
    small(back, "box-back", 480)
    small(lf, "label", 480)


# ---------------------------------------------------------------- the posters
PW, PH, PDPI = 2339, 3307, 200          # A3
POSTERS = (  # painting, the two lines of title, the pitch, the block's colour, its ink, how far down the painting to keep
    ("crown", ("THE UNEASY", "CROWN"), "Long live you. Probably.", (122, 24, 30), (244, 226, 170)),
    ("neon", ("NEON", "ALLEY"), "Come for the noodles. Stay off the grid.", (44, 16, 74), (120, 232, 240)),
    ("cat", ("CAT", "OVERLORD"), "The house is yours. The staff will be informed.", (150, 34, 48), (250, 232, 206)),
    ("doom", ("DOOM INC", "INTERN"), "We are hiring. Again.", (26, 24, 30), (245, 120, 44)),
    ("pizza", ("PIZZA", "ROCKET"), "Neptune in thirty minutes, or it is free.", (16, 44, 96), (250, 214, 92)),
    ("landfill", ("LANDFILL", "1983"), "Everybody ends up here. Some of us get dug up.", (92, 44, 18), (252, 206, 128)),
)


def grain(im, seed):
    """A little paper grain, so an enlarged painting reads as print and not as blur."""
    rnd = random.Random(seed)
    tile = Image.frombytes("L", (512, 512), bytes(min(255, max(0, round(rnd.gauss(128, 11)))) for _ in range(512 * 512)))
    noise = Image.new("L", im.size)
    for x in range(0, im.width, 512):
        for y in range(0, im.height, 512):
            noise.paste(tile, (x, y))
    noise = Image.merge("RGB", (noise,) * 3)
    return ImageChops.add(im, noise, 1, -128)


def poster(n, art, title, pitch, block, ink):
    im = Image.new("RGB", (PW, PH), block)
    d = ImageDraw.Draw(im)
    m, art_h = 150, 1880                                    # the margin; the painting runs to the edges
    im.paste(cover(B.trimmed(art + ".jpg"), PW, art_h), (0, 0))
    y = rules(d, 0, PW, art_h, 18, 18) + 84
    f = min((fit(d, t, 620, PW - 2 * m, "Condensed", "Black") for t in title), key=lambda f: f.size)
    size = f.size
    while 2 * size * 0.80 > 860:
        size -= 4
    f = B.font(size, "Condensed", "Black")
    for t in title:
        b = d.textbbox((0, 0), t, font=f)
        d.text((PW / 2 - (b[0] + b[2]) / 2, y - b[1]), t, font=f, fill=ink)
        y += b[3] - b[1] + 52
    y += 12
    g = fit(d, pitch, 88, PW - 2 * m, "Medium")
    d.text((PW / 2, y), pitch, font=g, fill=PAPER, anchor="ma")
    assert y + g.size < PH - 190, (art, y)
    s = B.font(40, "Bold")
    B.spaced(d, (m, PH - 140), f"MANY WORLDS  ·  {n} OF 6", s, PAPER, 7)
    B.spaced(d, (PW - m, PH - 140), "RETROVERSE STUDIOS", s, PAPER, 7, "r")
    return grain(im, n)


def make_posters():
    made = []
    for n, p in enumerate(POSTERS, 1):
        im = poster(n, *p)
        im.save(os.path.join(OUT, f"poster-{p[0]}.pdf"), resolution=PDPI, quality=88)
        small(im, "poster-" + p[0], 520)
        made.append(im)
    made[0].save(os.path.join(OUT, "many-worlds-posters.pdf"), resolution=PDPI, quality=85, save_all=True, append_images=made[1:])


# ---------------------------------------------------------------- the manual and the hint book
PRINT_CSS = """
@page { size: A5; margin: 15mm 14mm 16mm; @bottom-center { content: counter(page); font: 8pt 'Helvetica Neue'; color: #777; } }
@page :first { margin: 0; @bottom-center { content: none; } }
body { font: 9.2pt/1.4 'Helvetica Neue', Helvetica, sans-serif; color: #14141a; margin: 0; }
.front { height: 210mm; background: #0b0b10; color: #f4eee0; page-break-after: always; position: relative; }
.front .in { padding: 14mm 12mm; }
.front .over { font-weight: 700; letter-spacing: .25em; font-size: 7.5pt; color: #a8a294; }
.front h1 { font: 900 40pt/0.9 'Helvetica Neue'; font-stretch: condensed; color: #f4eee0; margin: 5mm 0; }
.front h1 small { display: block; font-size: 17pt; line-height: 1.2; color: #f2e24a; margin-top: 3mm; }
.front img { width: 148mm; display: block; }
.bands { height: 10mm; background: linear-gradient(#c8362f 0 20%, #e0702e 0 40%, #f2e24a 0 60%, #6fd26f 0 80%, #5b9be8 0); }
h2 { font: 800 16pt/1.1 'Helvetica Neue'; margin: 5mm 0 2mm; border-top: 1.4mm solid #14141a; padding-top: 2mm; page-break-after: avoid; }
h3 { font: 700 11pt/1.2 'Helvetica Neue'; margin: 4.5mm 0 1mm; page-break-after: avoid; }
p, ul, ol { margin: 0 0 2.4mm; } ul, ol { padding-left: 5mm; } li { margin-bottom: 1mm; }
table { border-collapse: collapse; width: 100%; margin: 2mm 0 3.5mm; font-size: 8.4pt; }
th, td { text-align: left; vertical-align: top; padding: 1.1mm 2mm 1.1mm 0; border-bottom: .25mm solid #bbb; }
tr { page-break-inside: avoid; } a { color: #8a2a1e; text-decoration: none; }
code { font-size: 8pt; } .shots img { width: 57mm; margin-right: 2mm; }
.world { page-break-before: always; border: 0; padding: 0; margin: 0; font-size: 22pt; }
.world + .art { width: 100%; height: 48mm; object-fit: cover; object-position: 50% 12%; margin: 2mm 0 3mm; }
.bare td:nth-child(2) { width: 42mm; } .bare td:nth-child(3) { width: 35mm; } .q { font-weight: 700; } .fx { white-space: nowrap; } .note { color: #555; font-size: 8.4pt; }
"""

PAGE_CSS = """
:root { --ink:#0b0b10; --panel:#15151d; --line:#2c2c3a; --paper:#f4eee0; --dim:#a8a294; --yellow:#f2e24a; }
* { box-sizing:border-box; } body { margin:0; background:var(--ink); color:var(--paper); font:18px/1.6 "Barlow",system-ui,sans-serif; }
a { color:var(--yellow); } .wrap { max-width:46rem; margin:0 auto; padding:0 18px; }
.bands { height:15px; background:linear-gradient(#c8362f 0 20%,#e0702e 0 40%,#f2e24a 0 60%,#6fd26f 0 80%,#5b9be8 0); }
.bar { display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; padding-top:1rem; }
h1,h2 { font-family:"Anton",Impact,sans-serif; font-weight:400; text-transform:uppercase; line-height:1.05; }
h1 { font-size:clamp(2.4rem,8vw,4rem); margin:2rem 0 1rem; } h2 { font-size:2rem; margin:2.6rem 0 .6rem; }
table { border-collapse:collapse; width:100%; margin:1rem 0; } th,td { text-align:left; vertical-align:top; padding:.5rem 1rem .5rem 0; border-bottom:1px solid var(--line); }
th { color:var(--dim); } .shots { display:grid; grid-template-columns:1fr 1fr; gap:1rem; margin:1.4rem 0; } .shots img { width:100%; image-rendering:pixelated; }
footer { border-top:1px solid var(--line); margin-top:3rem; padding:1.4rem 0 2.5rem; color:var(--dim); font-size:.92rem; }
"""


def pdf(body, name):
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=ROOT, delete=False) as f:
        f.write(f"<!doctype html><html lang='en'><meta charset='utf-8'><title>{name}</title><style>{PRINT_CSS}</style><body>{body}</body></html>")
    try:
        r = subprocess.run(["weasyprint", "-q", "-j", "85", "-D", "200", f.name, os.path.join(OUT, name + ".pdf")], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stdout + r.stderr)
    finally:
        os.remove(f.name)


def front(title, sub, art):
    return (f"<div class='front'><div class='in'><div class='over'>RETROVERSE STUDIOS</div><h1>{title}<small>{sub}</small></h1></div>"
            f"<div class='bands'></div><img src='{art}' alt=''></div>")


def make_manual():
    text = open(os.path.join(ROOT, "docs", "manual.md")).read()
    body = markdown.markdown(text, extensions=["tables", "toc"])
    body = re.sub(r'href="\.\./([^"]+)"', lambda m: f'href="{REPO}{m[1]}"', body)
    shots = ('<div class="shots"><img src="assets/cover-pizza-rocket.png" alt="A cover: four bars, a blue rocket, and the world\'s name">'
             '<img src="assets/card-cat-overlord.png" alt="A card with one answer lit, and dashes under the stats it would move"></div>')
    assert '<h2 id="a-card">' in body
    body = body.replace('<h2 id="a-card">', shots + '<h2 id="a-card">')
    rest = body[body.index("</h1>") + 5:]
    pdf(front("MANY WORLDS", "How to play", "assets/art/key.jpg") + rest, "many-worlds-manual")
    page = f"""<!doctype html>
<html lang="en">
<head>
<!-- Made from docs/manual.md by tools/extras.py. Change that file and run the tool. -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Many Worlds: how to play</title>
<meta name="description" content="The manual for Many Worlds, six worlds of two-answer decisions on one Atari 2600 cartridge.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Barlow:wght@400;700&display=swap" rel="stylesheet">
<style>{PAGE_CSS}</style>
</head>
<body>
<div class="bands"></div>
<div class="wrap">
<div class="bar"><a href="./">Many Worlds</a><a href="downloads/print/many-worlds-manual.pdf">This manual as a PDF</a></div>
{body}
<footer>Many Worlds is a <a href="https://retroverse.studio/">Retroverse Studios</a> cartridge, made with the help of generative AI models: <a href="{REPO}AI-USE.md">how</a>. Atari and Atari 2600 are trademarks of their owner, which has no part in this.</footer>
</div>
</body>
</html>
"""
    with open(os.path.join(ROOT, "manual.html"), "w") as f:
        f.write(page)


def make_story():
    """making-of.html, from MAKING-OF.md."""
    text = re.sub(r"<!--.*?-->\n*", "", open(os.path.join(ROOT, "MAKING-OF.md")).read(), flags=re.S)
    body = markdown.markdown(text, extensions=["tables", "toc"])
    body = re.sub(r'href="(?!https?:|#)([^"]+)"', lambda m: f'href="{REPO}{m[1]}"', body)
    body = re.sub(r"<p>(<img [^>]+>)\s*(<img [^>]+>)</p>", r'<div class="shots">\1\2</div>', body)
    page = f"""<!doctype html>
<html lang="en">
<head>
<!-- Made from MAKING-OF.md by tools/extras.py. Change that file and run the tool. -->
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How Many Worlds was made</title>
<meta name="description" content="The design it started from, what was turned down, and what changed after it was played: how an Atari 2600 cartridge was made with generative AI models.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Barlow:wght@400;700&display=swap" rel="stylesheet">
<style>{PAGE_CSS}
.scroll {{ overflow-x:auto; }} .scroll table {{ min-width:34rem; }}
</style>
</head>
<body>
<div class="bands"></div>
<div class="wrap">
<div class="bar"><a href="./">Many Worlds</a><a href="{REPO}AI-USE.md">Who did what</a></div>
{body.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")}
<footer>Many Worlds is a <a href="https://retroverse.studio/">Retroverse Studios</a> cartridge. Atari and Atari 2600 are trademarks of their owner, which has no part in this.</footer>
</div>
</body>
</html>
"""
    with open(os.path.join(ROOT, "making-of.html"), "w") as f:
        f.write(page)


def words(d, c):
    return " ".join(D.uncells(x).strip() for x in d["cards"][c]["lines"][:3]).strip()


def scene(d, c):
    """A card by its opening words."""
    w = words(d, c)
    first = re.match(r".*?[.?!](?= |$)", w)
    s = first[0] if first else w
    if len(s) < 16 and len(s) < len(w):
        s = re.match(r".*?[.?!] .*?(?:[.?!](?= |$)|$)", w)[0]
    return html.escape(s)


def after(d, a):
    """What an answer leads to, if not the pool."""
    if a["next"] >= D.END_STORY:
        return f"good ending {a['next'] - D.END_STORY + 1}"
    if a["next"] != D.NEXT_DRAW:
        return f"straight to: {scene(d, a['next'])}"
    return ""


def make_hints():
    files = D.deck_files()
    decks = [D.load_deck(f) for f in files]
    arts = [p[0] for p in POSTERS]
    out = [front("MANY WORLDS", "The hint book", "assets/art/key.jpg"), """
<h2>How to read this book</h2>
<p>Every run is a new tale, so there is no list of answers that wins. This book helps in three steps, and each gives away more than the last.</p>
<ol><li><b>Advice for every world</b>, below.</li>
<li><b>A chapter for each world</b>: what tends to end a run, which of your choices come back, and how to reach each good ending.</li>
<li><b>Every card laid bare</b>, at the back: which way each answer moves each bar. Once you have read it you cannot unread it.</li></ol>
<h2>Advice for every world</h2>
<ul>
<li><b>Both ends are fatal.</b> There is no good bar to fill. The best place for all four is the middle.</li>
<li><b>Look at the bars before you read the answers.</b> The same answer that saves you with a bar at one end finishes you with it at the other.</li>
<li><b>The dashes give the size and the words give the direction.</b> An answer with two long dashes usually pays for one with the other.</li>
<li><b>Tidy up early.</b> From the fourth card of the shuffle every move is a point bigger, and two points bigger at difficulty A. A bar that is a little off early is much easier to bring back than the same bar late.</li>
<li><b>A flashing bar is three points or fewer from an end.</b> Late in a run one ordinary answer can cover that. Deal with it at once.</li>
<li><b>When both answers look bad, pick the one that moves the bars you have room on.</b></li>
<li><b>Use RESET to learn.</b> It tells the same tale again. Change one answer and see what you missed.</li>
</ul>"""]
    back = []
    for i, d in enumerate(decks):
        cards, name = d["cards"], html.escape(d["title"])
        ends = S.many(d, S.coin, 5120, random.Random(2600))[0]
        lost = sum(v for e, v in ends.items() if e < 8)
        top = sorted(range(8), key=lambda e: -ends.get(e, 0))[:3]
        how = lambda e: ("too much " if e % 2 else "no ") + d["stats"][e // 2]
        out.append(f"<h2 class='world'>{i + 1}. {name}</h2><img class='art' src='assets/art/{arts[i]}.jpg' alt=''>")
        out.append(f"<p>{html.escape(BLURBS[i])}</p><h3>What ends a run</h3><p>Left to chance, the commonest ends are "
                   + ", ".join(f"<b>{how(e)}</b> ({100 * ends.get(e, 0) / lost:.0f}% of lost runs)" for e in top[:2])
                   + f" and <b>{how(top[2])}</b> ({100 * ends.get(top[2], 0) / lost:.0f}%). {html.escape(WATCH[i])}</p>")
        rows = []
        for f, bit in d["flags"].items():
            giver = [(c, s) for c in range(len(cards)) for s in ("left", "right") if cards[c][s]["set"] == bit]
            got = [c for c in range(len(cards)) if cards[c]["req"] == [bit, 1]]
            for c, s in giver:
                for g in got:
                    rows.append(f"<tr><td>{scene(d, c)}</td><td class='q'>{html.escape(cards[c][s]['label'])}</td>"
                                f"<td>{scene(d, g)}{' <i>(the last card)</i>' if not cards[g]['pool'] else ''}</td></tr>")
        out.append("<h3>Choices that come back</h3><p>Give this answer and the card on the right may turn up later. "
                   "It is never certain, because the shuffle still has to deal it. A last card is certain, if you get that far.</p>"
                   "<table><tr><th>The card</th><th>Your answer</th><th>What it can bring</th></tr>" + "".join(rows) + "</table>")
        fin, c = [], d["finale"]
        while True:
            fin.append(c)
            if cards[c]["req"] is None:
                break
            c += 1
        story, todo = list(fin), list(fin)
        while todo:                                           # the cards a last card leads to
            for s in ("left", "right"):
                n = cards[todo[0]][s]["next"]
                if n < len(cards) and n not in story:
                    story.append(n); todo.append(n)
            todo.pop(0)
        out.append("<h3>The good endings</h3><table><tr><th>The card</th><th>Your answer</th><th>Where it goes</th></tr>"
                   + "".join(f"<tr><td>{html.escape(words(d, c)) if s == 'left' else ''}</td><td class='q'>{html.escape(cards[c][s]['label'])}</td><td>{after(d, cards[c][s])}</td></tr>"
                             for c in story for s in ("left", "right")) + "</table><p class='note'>The last cards move the bars too. "
                   "A bar near an end can still lose a run on its final answer.</p>")
        back.append(f"<h3>{i + 1}. {name}</h3><table class='bare'><tr><th>The card</th><th>Answer</th><th>Early in a run</th></tr>")
        for c, card in enumerate(cards):
            for k, s in enumerate(("left", "right")):
                fx = " ".join(f"{n}&nbsp;{f:+d}".replace("-", "−") for n, f in zip(d["stats"], card[s]["fx"]) if f)
                back.append(f"<tr><td>{scene(d, c) if not k else ''}</td><td>{'&lt;' if not k else '&gt;'} {html.escape(card[s]['label'])}</td><td>{fx}</td></tr>")
        back.append("</table>")
    out.append("<h2 class='world'>Every card laid bare</h2><p>Last warning. These are the moves as they stand early in a run. "
               "From the fourth card of the shuffle add 1 to the size of each, up or down, or 2 at difficulty A.</p>" + "".join(back))
    out.append("<h2>About this book</h2><p>Michael Borck had the idea for Many Worlds and sets its direction. The game and this book were made with the "
               "help of generative AI models. The tables were drawn from the cartridge's own deck files by a program, and the figures come from simulated "
               f"runs. The full account is in <a href='{REPO}AI-USE.md'>AI-USE.md</a>, linked from {SITE}. Mistakes may remain: tell us there if you find one.</p>")
    pdf("".join(out), "many-worlds-hint-book")


BLURBS = (
    "You are new, the crown is heavy and everyone wants something. Most answers please one of the army, the people and the church at the cost of another, and gold pays for all of it.",
    "You run one block. The corps own the rest. GRID is how well you stand with the power that runs the city, CREW is your own people, and what helps one tends to hurt the other.",
    "You want the staff to fear you, feed you and love you, in some order. Being a proper cat costs you STAFF nearly every time.",
    "Four masters: the boss, the budget, the goons and the end of the world. The boss and the goons rarely want the same thing.",
    "The pizza must stay hot, and everything that warms it or speeds you up costs fuel, tips or your good name.",
    "You are a cartridge on a shelf. Hype sells you and honesty wins fans, and it is hard to do both. Yes, BUGS can run out, and that is bad too.",
)
WATCH = (
    "Gold drains a little at a time, so take it when it is offered. The other bars can go at either end.",
    "Keep an eye on what you know: it is easy to throw DATA away in exchange for something louder.",
    "When in doubt, be nice to the staff early. You can be awful to them later.",
    "You cannot please the boss on every card. Being a little out of favour is safer than being his favourite.",
    "Heat and fuel both burn down. Try not to let the two get low together.",
    "It is easy to oversell yourself here: more of these bars are lost at the top than in any other world.",
)


def main():
    want = sys.argv[1:] or ["box", "posters", "manual", "story", "hints"]
    jobs = {"box": make_box, "posters": make_posters, "manual": make_manual, "story": make_story, "hints": make_hints}
    if set(want) - set(jobs):
        sys.exit(__doc__)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(SMALL, exist_ok=True)
    for w in want:
        jobs[w]()
    for f in sorted(os.listdir(OUT)):
        if not f.startswith("."):
            print(f"  {os.path.getsize(os.path.join(OUT, f)) // 1024:>6}K  downloads/print/{f}")


if __name__ == "__main__":
    main()
