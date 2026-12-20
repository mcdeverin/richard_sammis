#!/usr/bin/env python3
"""
Turns the scene SVGs into the WebP images the site loads (the SVGs are large and slow to draw).

    python3 tools/draw_scenes.py           # writes assets/scenes/*.svg
    python3 -E tools/render_scenes.py      # writes assets/scenes/*.webp

Each layer's watercolor (<scene>-<layer>-wash.svg) is blended under its pencil (multiply), so the pencil
lines stay on top and the paper takes the color.

Needs Google Chrome (headless, for the SVG filters), cwebp (brew install webp), Pillow and numpy.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.normpath(os.path.join(HERE, "..", "assets", "scenes"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH, HEIGHT = 3200, 907          # 2400 x 680 drawing at 4/3 scale
PAPER = np.array([0xF5, 0xF3, 0xEE], dtype=np.float32) / 255     # PAPER in sketch.py


def shoot(svg_path, png_path, tmp):
    html = os.path.join(tmp, "frame.html")
    with open(html, "w") as fh:
        fh.write(f'<!DOCTYPE html><html><body style="margin:0;background:transparent">'
                 f'<img src="file://{svg_path}" style="display:block;width:{WIDTH}px;height:{HEIGHT}px"></body></html>')
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--default-background-color=00000000", f"--window-size={WIDTH},{HEIGHT}",
                    "--allow-file-access-from-files", "--virtual-time-budget=4000",
                    f"--screenshot={png_path}", f"file://{html}"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def blend(pencil_png, wash_png, out_png):
    """Pencil over watercolor: exact over paper, and transparent where both are empty."""
    p = np.asarray(Image.open(pencil_png).convert("RGBA"), dtype=np.float32) / 255
    w = np.asarray(Image.open(wash_png).convert("RGBA"), dtype=np.float32) / 255
    pa, wa = p[..., 3:4], w[..., 3:4]
    seen = (p[..., :3] * pa + PAPER * (1 - pa)) * (w[..., :3] * wa + (1 - wa))
    out_a = 1 - (1 - pa) * (1 - wa)
    out_rgb = (seen - PAPER * (1 - out_a)) / np.maximum(out_a, 1e-4)
    out = np.concatenate([np.clip(out_rgb, 0, 1), out_a], axis=-1)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA").save(out_png)


def main():
    names = sys.argv[1:]
    svgs = sorted(f for f in os.listdir(SCENES) if f.endswith(".svg") and not f.endswith("-wash.svg"))
    if names:
        svgs = [f for f in svgs if f.split("-")[0] in names]
    with tempfile.TemporaryDirectory() as tmp:
        for f in svgs:
            src = os.path.join(SCENES, f)
            wash = src[:-4] + "-wash.svg"
            dst = src[:-4] + ".webp"
            png = os.path.join(tmp, "pencil.png")
            shoot(src, png, tmp)
            if os.path.exists(wash):
                wpng = os.path.join(tmp, "wash.png")
                shoot(wash, wpng, tmp)
                blend(png, wpng, os.path.join(tmp, "blend.png"))
                png = os.path.join(tmp, "blend.png")
            subprocess.run(["cwebp", "-quiet", "-q", "75", "-alpha_q", "70", "-m", "6", png, "-o", dst], check=True)
            print(f"{dst}  {os.path.getsize(dst) // 1024} KB")


if __name__ == "__main__":
    main()
