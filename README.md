# Richard C. Sammis — Author Website

A one-page, static author site for historical fiction novelist Richard C. Sammis: hero gallery, book features with excerpt drawers, biography and timeline, contact form, and footer.

No build step and no dependencies. It's plain HTML, CSS and JavaScript, with fonts from Google Fonts (Cormorant Garamond and DM Sans).

```
index.html        all content and markup, including the stand-in cover art (inline SVG)
css/styles.css    design tokens, layout, motion
js/main.js        header, nav underline / scroll spy, reveals, excerpt drawers, contact form
assets/           favicon (add covers/ and portrait.jpg here)
```

## Run it locally

```bash
python3 -m http.server 5195 --directory .
```

Then open http://localhost:5195.

## Before launch

1. **Book covers.** The covers are drawn stand-ins. Put the real files in `assets/covers/` and, in `index.html`, replace each `<svg class="cover">…</svg>` (two per book: hero pedestal and book feature) with
   `<img class="cover" src="assets/covers/awakening.jpg" alt="Cover of Awakening by Richard C. Sammis" width="400" height="600">`.
   Use a 2:3 image, at least 800 × 1200.
2. **Author portrait.** In the hero, replace the `portrait__image` placeholder's contents with `<img src="assets/portrait.jpg" alt="Richard C. Sammis">`. A 4:5 image works best.
3. **Excerpts.** Each `<dialog class="drawer">` near the end of `index.html` has placeholder text. Replace the placeholder paragraphs with the passage, one `<p>` per paragraph. Delete the `excerpt__note` line too.
4. **Contact form.** Set `data-endpoint` on `#contact-form` to a form service URL (for example a Formspree form, `https://formspree.io/f/…`). Until then the form validates but tells visitors it isn't connected.
5. **Store links.** Amazon and Bookshop.org links are ISBN searches. Goodreads links use Goodreads' ISBN redirect. Swap in direct product pages once confirmed:
   - *Awakening* (Archway, 2018): ISBN 9781480858480
   - *Rescue* (Archway, 2023, 382 pp.): paperback ISBN 9781665740401, e-book 9781665740395
6. **Goodreads author profile.** No profile URL was found, so the footer link opens a Goodreads search. Replace it with the profile URL.

## Deploy

Any static host works. On GitHub Pages: Settings → Pages → Deploy from branch → `main` / root.
