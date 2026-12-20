#!/usr/bin/env python3
"""
Makes the nine Instagram / TikTok posts in social/: book posts drawn in the site's pencil-and-watercolor
style, alternating with WWII fact cards.

    python3 tools/draw_scenes.py      # only if assets/scenes/*.svg are missing
    python3 -E tools/social.py        # writes social/instagram/, social/tiktok/ and social/grid-preview.png

Posts are numbered in posting order. Instagram shows the newest first, so once all nine are up the grid
reads 9 8 7 / 6 5 4 / 3 2 1: book posts on the corners and in the centre, fact cards on the edges.

Scene crops are rendered from the vector drawings at twice the size and cached in tools/.cache; delete
that folder after redrawing the scenes. Needs what render_scenes.py needs, plus curl (to fetch the font once).
"""
import base64
import hashlib
import html
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render_scenes import CHROME, SCENES, blend  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "social")
CACHE = os.path.join(HERE, ".cache")
PAPER = (0xF5, 0xF3, 0xEE)
FONT_CSS = "https://fonts.googleapis.com/css2?family=Crimson+Pro:ital,wght@0,300;0,400;0,500;1,300;1,400&display=swap"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

# Instagram feed posts are 4:5 (the profile grid shows the middle 3:4); TikTok photo posts are 9:16,
# with its buttons on the right and the caption over the bottom quarter.
SIZES = {
    "instagram": dict(W=1080, H=1350, scene_top=540, scene_h=810),
    "tiktok": dict(W=1080, H=1920, scene_top=600, scene_h=1000),   # bare paper below, under TikTok's caption
}
BOTTOM = 935     # crops run a little past the drawing's foot (y 900) so it fades into paper

SITE = "richardcsammis.com"

# Book posts: crop = (centre x, top y) in drawing units (the drawings are 2400 wide, y 220-900); the crop
# runs down to BOTTOM and its width follows from the post's scene area.
POSTS = [
    dict(n=1, kind="book", page="awakening", scene="awakening",
         eyebrow="1939 · Dartmouth College", title="Awakening",
         text="Life is good for Charlie Scudder and his Psi&nbsp;Upsilon brothers—for&nbsp;now.",
         caption="Hanover, New Hampshire, 1939",
         crop={"instagram": (1100, 215), "tiktok": (1090, 215)}),
    dict(n=2, kind="fact", no=1,
         headline="123 million", sub="paperbacks went to war.",
         body="Between 1943 and 1947, U.S. troops were sent pocket-sized Armed Services Editions of more than "
              "1,300 books. <i>The Great Gatsby</i> had sold fewer than 25,000 copies when Fitzgerald died. "
              "Another 155,000 went to the troops, and the war helped make it a&nbsp;classic.",
         foot="Richard C. Sammis"),
    dict(n=3, kind="book", page="awakening", scene="awakening",
         eyebrow="Awakening · 1939", title="Charlie Scudder",
         text="Poker, hockey, and camaraderie—until war in Europe turns his life in an unforeseen&nbsp;direction.",
         caption="Hanover, New Hampshire, 1939",
         crop={"instagram": (990, 540), "tiktok": (990, 360)}),
    dict(n=4, kind="fact", no=2,
         headline="“Oh So Social”", sub="What critics called America’s wartime spy&nbsp;agency.",
         body="The Office of Strategic Services was founded in June 1942. Its Ivy League recruits and society "
              "names inspired the joke that OSS stood for “Oh So Social.” It became the forerunner of the&nbsp;CIA.",
         foot="Behind the novel <i>Rescue</i>"),
    dict(n=5, kind="book", page="home", scene="home",
         eyebrow="", title="Stories of Character, Duty, and&nbsp;History.", quiet=True,
         text="Two novels of the Greatest Generation: <i>Awakening</i> and&nbsp;<i>Rescue</i>.",
         caption="Long Island, New York",
         crop={"instagram": (1180, 280), "tiktok": (1250, 280)}),
    dict(n=6, kind="fact", no=3,
         headline="They were there.", sub="Two classic WWII novels were written by men who&nbsp;served.",
         body="Joseph Heller flew some sixty missions as a B-25 bombardier before he wrote <i>Catch-22</i>. "
              "Kurt Vonnegut was a prisoner of war in Dresden when it was firebombed, and survived in a "
              "slaughterhouse meat locker. It became <i>Slaughterhouse-Five</i>.",
         foot="Richard C. Sammis"),
    dict(n=7, kind="book", page="rescue", scene="rescue",
         eyebrow="Rescue · 1942", title="Charlie Scudder",
         text="From the Navy to the OSS, and into occupied France beside a British SOE&nbsp;officer.",
         caption="Occupied France, 1942",
         crop={"instagram": (1200, 540), "tiktok": (1200, 420)}),
    dict(n=8, kind="fact", no=4,
         headline="Three minutes.",
         sub="All it took, on a good night, to land in occupied France, swap passengers, and take off&nbsp;again.",
         body="RAF Lysanders flew agents in and out of France by moonlight, landing on farm fields marked by a "
              "few hand-held torches. They flew only in the week either side of the full moon, when there was "
              "light enough to find the&nbsp;field.",
         foot="Behind the novel <i>Rescue</i>"),
    dict(n=9, kind="book", page="rescue", scene="rescue",
         eyebrow="1942 · London · Occupied France", title="Rescue",
         text="A night flight into occupied France, in an unarmed&nbsp;Lysander.",
         caption="Occupied France, 1942",
         crop={"instagram": (1270, 230), "tiktok": (1286, 100)}),
]

# --- Rendering -------------------------------------------------------------------------------------------

def chrome_shot(page, png, w, h):
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--run-all-compositor-stages-before-draw",       # no half-painted tiles
                    "--default-background-color=00000000", f"--window-size={w},{h}",
                    "--allow-file-access-from-files", "--virtual-time-budget=6000",
                    f"--screenshot={png}", f"file://{page}"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def fonts_css():
    """Crimson Pro (latin), embedded so headless Chrome never waits on the network."""
    path = os.path.join(CACHE, "crimson-pro.css")
    if os.path.exists(path):
        return open(path).read()
    os.makedirs(CACHE, exist_ok=True)
    css = subprocess.run(["curl", "-sfL", "-A", UA, FONT_CSS], check=True, capture_output=True, text=True).stdout
    faces = []
    for subset, face in re.findall(r"/\* (\S+) \*/\s*(@font-face\s*\{[^}]*\})", css):
        if subset != "latin":
            continue
        url = re.search(r"url\((https://[^)]+)\)", face).group(1)
        data = subprocess.run(["curl", "-sfL", url], check=True, capture_output=True).stdout
        faces.append(face.replace(url, "data:font/woff2;base64," + base64.b64encode(data).decode()))
    if not faces:
        sys.exit("Could not read the Crimson Pro font from Google Fonts.")
    text = "\n".join(faces)
    with open(path, "w") as fh:
        fh.write(text)
    return text


def scene_crop(scene, cx, top, w_px, h_px, tmp, ss=2):
    """The scene's three layers, pencil over watercolor, on paper, cropped from the vector drawings."""
    h = BOTTOM - top
    w = h * w_px / h_px
    x = cx - w / 2
    key = f"{scene}-{cx}-{top}-{w_px}x{h_px}"
    cached = os.path.join(CACHE, "crops", key + ".png")
    if os.path.exists(cached):
        return cached
    os.makedirs(os.path.dirname(cached), exist_ok=True)
    W, H = w_px * ss, h_px * ss
    out = Image.new("RGBA", (W, H), PAPER + (255,))
    for layer in ("far", "mid", "near"):
        pngs = []
        for suffix in ("", "-wash"):
            src = os.path.join(SCENES, f"{scene}-{layer}{suffix}.svg")
            if not os.path.exists(src):
                sys.exit(f"Missing {src}: run python3 tools/draw_scenes.py first.")
            text = open(src).read()
            text, n = re.subn(r'viewBox="[^"]*" preserveAspectRatio="[^"]*"',
                              f'viewBox="{x:.2f} {top} {w:.2f} {h}" preserveAspectRatio="none"', text, count=1)
            assert n == 1, src
            svg = os.path.join(tmp, f"crop{suffix}.svg")
            with open(svg, "w") as fh:
                fh.write(text)
            page = os.path.join(tmp, f"crop{suffix}.html")
            with open(page, "w") as fh:
                fh.write(f'<!DOCTYPE html><body style="margin:0;background:transparent">'
                         f'<img src="file://{svg}" style="display:block;width:{W}px;height:{H}px"></body>')
            png = os.path.join(tmp, f"crop{suffix}.png")
            chrome_shot(page, png, W, H)
            pngs.append(png)
        blended = os.path.join(tmp, "blend.png")
        blend(pngs[0], pngs[1], blended)
        out.alpha_composite(Image.open(blended).convert("RGBA"))
    out.convert("RGB").resize((w_px, h_px), Image.LANCZOS).save(cached)
    return cached


GRAIN = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='240' height='240'%3E%3Cfilter id='n'%3E"
         "%3CfeTurbulence type='fractalNoise' baseFrequency='.75' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix "
         "values='0 0 0 0 .45 0 0 0 0 .43 0 0 0 0 .4 0 0 0 .09 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' "
         "filter='url(%23n)'/%3E%3C/svg%3E")

BASE_CSS = """
:root { --paper:#F5F3EE; --ink:#1F2328; --graphite:#45494F; --soft:#7B7E83; --line:#CFCAC0; }
* { box-sizing:border-box; margin:0; }
html, body { width:var(--W); height:var(--H); overflow:hidden; }
body { position:relative; background:var(--paper); color:var(--graphite);
       font-family:"Crimson Pro", Georgia, serif; -webkit-font-smoothing:antialiased; text-rendering:geometricPrecision; }
body::after { content:""; position:absolute; inset:0; z-index:9; pointer-events:none; opacity:.55;
              mix-blend-mode:multiply; background-image:url("GRAIN"); background-size:300px; }
i { font-style:italic; }

/* Book posts: the site's page, in miniature */
.menu { position:absolute; left:0; right:0; top:var(--menu-top); display:flex; justify-content:center; gap:62px;
        font-size:33px; letter-spacing:.01em; color:var(--soft); }
.menu span { position:relative; padding-bottom:7px; }
.menu .on { color:var(--ink); }
.menu .on::after { content:""; position:absolute; left:0; right:0; bottom:0; height:2px; background:currentColor; }
.intro { position:absolute; left:80px; right:80px; top:var(--intro-top); text-align:center; z-index:2; }
.eyebrow { font-size:24px; letter-spacing:.22em; text-transform:uppercase; color:var(--soft); }
.title { margin:.12em 0 .24em; font-size:112px; font-weight:300; line-height:1.04; letter-spacing:-.005em; color:var(--ink); }
.title.quiet { margin-top:0; font-size:78px; line-height:1.1; text-wrap:balance; }
.text { max-width:860px; margin:0 auto; font-size:40px; line-height:1.48; text-wrap:balance; }
.scene { position:absolute; left:0; top:var(--scene-top); width:var(--W); height:var(--scene-h);
         -webkit-mask-image:linear-gradient(to bottom, transparent 0, #000 20%); mask-image:linear-gradient(to bottom, transparent 0, #000 20%); }
.caption, .credit { position:absolute; bottom:30px; z-index:3; font-size:26px; color:var(--soft); }
.caption { left:44px; font-style:italic; }
.credit { right:44px; }
.tiktok .caption, .tiktok .credit { display:none; }
.place { margin-top:30px; font-size:28px; font-style:italic; color:var(--soft); }
.instagram .place { display:none; }

/* Fact cards: the same paper and ink, turned over */
body.fact { background:#1F2328; color:rgba(245,243,238,.8); }
body.fact::after { mix-blend-mode:normal; opacity:.7; }
.card { position:absolute; left:var(--card-left); right:var(--card-right); top:var(--card-top); bottom:var(--card-bottom);
        display:flex; flex-direction:column; justify-content:center; text-align:center; }
.label { font-size:23px; letter-spacing:.24em; text-transform:uppercase; color:rgba(245,243,238,.5); }
.headline { margin:.28em 0 .1em; font-size:150px; font-weight:300; line-height:1; letter-spacing:-.01em; color:#F5F3EE; }
.sub { font-size:47px; font-weight:300; font-style:italic; line-height:1.3; color:#F5F3EE; text-wrap:balance; }
.orn { margin:34px 0 30px; font-size:34px; color:rgba(245,243,238,.45); }
.body { max-width:860px; margin:0 auto; font-size:38px; line-height:1.52; text-wrap:pretty; }
.foot { position:absolute; left:var(--card-left); right:var(--card-right); bottom:var(--foot-bottom); display:flex; justify-content:space-between;
        padding-top:22px; border-top:1px solid rgba(245,243,238,.18); font-size:24px; color:rgba(245,243,238,.5); }
"""

LAYOUT = {
    "instagram": "--menu-top:56px; --intro-top:150px; --card-top:70px; --card-bottom:150px; --foot-bottom:64px; --card-left:96px; --card-right:96px;",
    # TikTok: clear of the top tabs, the buttons down the right, and the caption at the bottom
    "tiktok": "--menu-top:180px; --intro-top:280px; --card-top:230px; --card-bottom:560px; --foot-bottom:470px; --card-left:110px; --card-right:180px;",
}


def page_html(post, size, fonts, crop_png=None):
    S = SIZES[size]
    vars_ = f"--W:{S['W']}px; --H:{S['H']}px; --scene-top:{S['scene_top']}px; --scene-h:{S['scene_h']}px; {LAYOUT[size]}"
    head = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{fonts}\n'
            f'{BASE_CSS.replace("GRAIN", GRAIN)}</style></head>')
    if post["kind"] == "book":
        menu = "".join(f'<span class="{"on" if post["page"] == key else ""}">{label}</span>'
                       for key, label in (("home", "Richard C. Sammis"), ("awakening", "Awakening"), ("rescue", "Rescue")))
        eyebrow = f'<p class="eyebrow">{post["eyebrow"]}</p>' if post["eyebrow"] else ""
        quiet = " quiet" if post.get("quiet") else ""
        return (f'{head}<body class="{size}" style="{vars_}">'
                f'<nav class="menu">{menu}</nav>'
                f'<div class="intro">{eyebrow}<h1 class="title{quiet}">{post["title"]}</h1>'
                f'<p class="text">{post["text"]}</p>'
                f'<p class="place">{post["caption"]} &nbsp;·&nbsp; {SITE}</p></div>'
                f'<img class="scene" src="file://{crop_png}">'
                f'<p class="caption">{post["caption"]}</p><p class="credit">{SITE}</p></body></html>')
    return (f'{head}<body class="fact {size}" style="{vars_}">'
            f'<div class="card"><p class="label">From the War Years &nbsp;·&nbsp; No. {post["no"]}</p>'
            f'<h1 class="headline">{post["headline"]}</h1><p class="sub">{post["sub"]}</p>'
            f'<p class="orn">❦</p><p class="body">{post["body"]}</p></div>'
            f'<div class="foot"><span>{post["foot"]}</span><span>{SITE}</span></div></body></html>')


def slug(post):
    word = re.sub(r"[^a-z0-9]+", "-", html.unescape(re.sub(r"<[^>]+>", "", post.get("title") or post["headline"])).lower())
    return f'{post["n"]:02d}-{post["kind"]}-{word.strip("-")}'


def grid_preview(files):
    """The profile grid once all nine are posted: newest top left, each tile the middle 3:4 of the post."""
    tile_w, tile_h, gap = 360, 480, 4
    sheet = Image.new("RGB", (tile_w * 3 + gap * 2, tile_h * 3 + gap * 2), (255, 255, 255))
    for i, n in enumerate(range(9, 0, -1)):
        im = Image.open(files[n]).convert("RGB")
        cw = round(im.height * 3 / 4)
        left = (im.width - cw) // 2
        im = im.crop((left, 0, left + cw, im.height)).resize((tile_w, tile_h), Image.LANCZOS)
        sheet.paste(im, ((i % 3) * (tile_w + gap), (i // 3) * (tile_h + gap)))
    path = os.path.join(OUT, "grid-preview.png")
    sheet.save(path)
    return path


def main():
    only = {int(a) for a in sys.argv[1:]}
    fonts = fonts_css()
    made = {}
    with tempfile.TemporaryDirectory() as tmp:
        for size, S in SIZES.items():
            os.makedirs(os.path.join(OUT, size), exist_ok=True)
            for post in POSTS:
                if only and post["n"] not in only:
                    continue
                crop = None
                if post["kind"] == "book":
                    cx, top = post["crop"][size]
                    crop = scene_crop(post["scene"], cx, top, S["W"], S["scene_h"], tmp)
                page = os.path.join(tmp, "post.html")
                with open(page, "w") as fh:
                    fh.write(page_html(post, size, fonts, crop))
                dst = os.path.join(OUT, size, slug(post) + ".png")
                chrome_shot(page, dst, S["W"], S["H"])
                if size == "instagram":
                    made[post["n"]] = dst
                print(dst)
    if len(made) == 9:
        print(grid_preview(made))


if __name__ == "__main__":
    main()
