# Richard C. Sammis — Author Website

A small static site for historical fiction novelist Richard C. Sammis. Three pages, each set in its own pencil-and-watercolor scene:

- **Richard C. Sammis** (`index.html`): a Long Island harbor. Short introduction, "Write to Richard" letter form, full biography in a pop-up.
- **Awakening** (`awakening.html`): Dartmouth College, Hanover, 1939.
- **Rescue** (`rescue.html`): a field in occupied France, 1942, with a Lysander waiting.

Each book page has a one-line blurb, store links, and a "Read an excerpt" pop-up with the full synopsis and the excerpt.

No build step and no dependencies. It's plain HTML, CSS and JavaScript, with Crimson Pro from Google Fonts.

```
index.html, awakening.html, rescue.html   the three pages (edit the words here)
css/styles.css     layout, type, motion
js/main.js         scene fade-in and parallax, mobile panning, pop-ups, letter form
assets/scenes/     the drawings, three layers per page (far / mid / near), as WebP
tools/             the Python that draws the scenes
```

## Run it locally

```bash
python3 -m http.server 5195 --directory .
```

Then open http://localhost:5195.

## Before launch

1. **Excerpts.** In `awakening.html` and `rescue.html`, the `<div class="excerpt">` inside the pop-up holds placeholder text. Replace the paragraphs with the passage, one `<p>` per paragraph, and delete the `excerpt__note` line.
2. **Letter form.** Set `data-endpoint` on `#letter-form` in `index.html` to a form service URL (for example a Formspree form, `https://formspree.io/f/…`). Until then the form checks the fields but tells visitors it isn't connected.
3. **Store links.** Amazon and Bookshop.org links are ISBN searches. Goodreads links use Goodreads' ISBN redirect. Swap in direct product pages once confirmed:
   - *Awakening* (Archway, 2018): ISBN 9781480858480
   - *Rescue* (Archway, 2023, 382 pp.): paperback ISBN 9781665740401, e-book 9781665740395
4. **Goodreads author profile.** No profile URL was found, so the Goodreads link at the bottom of each page opens a search. Replace it with the profile URL.

## Redrawing the scenes

The drawings are generated, not hand-made files:
- `tools/sketch.py` is a small pencil-drawing kit (jittered strokes, hatching, shingles, stone, foliage).
- `tools/wash.py` paints loose watercolor washes.
- `tools/draw_scenes.py` composes the three scenes: buildings, trees and the characters (`AWAKENING_PEOPLE`, `RESCUE_PEOPLE`), plus the colors under them.

```bash
python3 tools/draw_scenes.py            # writes assets/scenes/*.svg (pencil and wash; large, not committed)
python3 -E tools/render_scenes.py       # blends the watercolor under the pencil, writes the WebP files the site loads
```

Pass scene names to do just some: `python3 tools/draw_scenes.py rescue`. Rendering needs Google Chrome, `cwebp` (`brew install webp`), Pillow and numpy.

The buttons sit on watercolor brush strokes in each page's colors (sea blue, autumn orange, dusk blue). `python3 -E tools/buttons.py` paints them into `assets/buttons/<page>.webp`; each page's `<body class="page-…">` picks its stroke.

## Social posts

`tools/social.py` makes a nine-post launch grid for Instagram (4:5) and TikTok (9:16) in `social/`. It alternates book posts in the site's style with WWII fact cards. `social/` is kept out of git because everything in this repo is published on the site. Its `captions.md` (posting order, captions, alt text and the sources for each fact) is written by hand, so back it up somewhere else.

```
python3 -E tools/social.py          # all nine, both sizes, plus social/grid-preview.png
python3 -E tools/social.py 3 7      # just posts 3 and 7
```

The wording and scene crops live in `POSTS` in `tools/social.py`. Scene crops are cached in `tools/.cache/`, so delete it after redrawing the scenes.

## Deploy

Any static host works. On GitHub Pages: Settings → Pages → Deploy from branch → `main` / root.
