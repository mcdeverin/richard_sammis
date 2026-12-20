#!/usr/bin/env python3
"""
Watercolor brush strokes behind the buttons, one per page, in that page's colors.

    python3 -E tools/buttons.py          # writes assets/buttons/<page>.webp

Each stroke uses the same watercolor treatment as the scenes (tools/wash.py): ragged edges, pigment
pooling at the edges, uneven blooms and paper grain. css/styles.css stretches it behind .button.

Needs Google Chrome (headless, for the SVG filters), cwebp (brew install webp) and Pillow.
"""
import os
import random
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "assets", "buttons"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 720, 200          # canvas; the stroke itself spans about x 26..706, y 36..164

# page: (main color, wet-in-wet color, edge color, seed), taken from each scene's palette
PAGES = {
    "home": ("#7FA3D4", "#6FBBAA", "#4A64B0", 11),        # Long Island sky and sea
    "awakening": ("#E8934A", "#ECBC45", "#C8673E", 23),   # Dartmouth elms in October
    "rescue": ("#7D8DB8", "#8FA38A", "#5F6F9E", 37),      # dusk over the French fields
}


def path(pts):
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        d += f"Q{pts[i][0]:.1f} {pts[i][1]:.1f} {mx:.1f} {my:.1f}"
    return d + f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"


def stroke_svg(main, wet, edge, seed):
    r = random.Random(seed)
    u = r.uniform
    shapes = []     # the stroke: ragged, with pigment pooled at its edges
    blooms = []     # color dropped into the wet paint: soft edges, kept inside the stroke

    # the body of the stroke: a loaded brush pulled left to right, rounder where it starts,
    # thinner and broken where it runs dry
    top = [(x, 46 + u(-5, 5) + (x / W) * 6) for x in range(50, 660, 38)]
    tail = [(672, 52 + u(-4, 4)), (694, 66 + u(-6, 6)), (704, 98 + u(-8, 8)), (694, 132 + u(-6, 6)), (672, 146 + u(-4, 4))]
    bottom = [(x, 154 + u(-5, 5) - (x / W) * 4) for x in range(640, 49, -38)]
    head = [(34 + u(-3, 3), 138), (27 + u(-3, 3), 112), (27 + u(-3, 3), 86), (36 + u(-3, 3), 60)]
    body = top + tail + bottom + head
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in body) + "Z"
    shapes.append(f'<path d="{d}" fill="{main}" fill-opacity="0.56"/>')

    # a second, wetter pass that doesn't quite cover the first
    pts = [(80, 92 + u(-6, 6)), (240, 98 + u(-8, 8)), (420, 94 + u(-8, 8)), (600, 102 + u(-6, 6))]
    shapes.append(f'<path d="{path(pts)}" fill="none" stroke="{main}" stroke-opacity="0.32" '
                  f'stroke-width="{u(56, 66):.0f}" stroke-linecap="round"/>')
    # a bloom of the second color dropped into the wet paint
    cx = u(380, 560)
    blooms.append(f'<ellipse cx="{cx:.0f}" cy="{u(96, 108):.0f}" rx="{u(110, 150):.0f}" ry="{u(38, 48):.0f}" '
                  f'fill="{wet}" fill-opacity="0.42"/>')
    # a little deeper pigment where the brush first touched down
    blooms.append(f'<ellipse cx="{u(70, 100):.0f}" cy="{u(96, 106):.0f}" rx="{u(60, 76):.0f}" ry="{u(44, 52):.0f}" '
                  f'fill="{edge}" fill-opacity="0.22"/>')
    # dry-brush streaks where the paint runs out
    for y in (62, 84, 108, 130):
        y += u(-6, 6)
        a = u(560, 620)
        pts = [(a, y), ((a + 700) / 2, y + u(-3, 3)), (u(690, 712), y + u(-4, 4))]
        shapes.append(f'<path d="{path(pts)}" fill="none" stroke="{main}" stroke-opacity="{u(0.22, 0.36):.2f}" '
                      f'stroke-width="{u(7, 15):.0f}" stroke-linecap="round"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<filter id="wc" x="-5%" y="-25%" width="110%" height="150%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="3" seed="{seed}" result="n1"/>
<feDisplacementMap in="SourceGraphic" in2="n1" scale="15" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="1" result="soft"/>
<feGaussianBlur in="d" stdDeviation="5" result="wide"/>
<feComposite in="soft" in2="wide" operator="arithmetic" k2="1.75" k3="-0.75" result="edged"/>
<feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="2" seed="{seed + 5}" result="n2"/>
<feColorMatrix in="n2" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.2 0.22" result="bloom"/>
<feComposite in="edged" in2="bloom" operator="in" result="bloomed"/>
<feTurbulence type="fractalNoise" baseFrequency="0.22" numOctaves="2" seed="{seed + 9}" result="n3"/>
<feColorMatrix in="n3" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.6 1.15" result="grain"/>
<feComposite in="bloomed" in2="grain" operator="in"/>
</filter>
<filter id="wet" x="-20%" y="-40%" width="140%" height="180%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves="2" seed="{seed + 2}" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="44" xChannelSelector="R" yChannelSelector="G"/>
<feGaussianBlur stdDeviation="11"/>
</filter>
<clipPath id="inside"><path d="{d}"/></clipPath>
</defs>
<g filter="url(#wc)">
{chr(10).join(shapes)}
</g>
<g clip-path="url(#inside)"><g filter="url(#wet)">
{chr(10).join(blooms)}
</g></g>
</svg>
'''


def shoot(svg_path, png_path, tmp):
    html = os.path.join(tmp, "frame.html")
    with open(html, "w") as fh:
        fh.write(f'<!DOCTYPE html><html><body style="margin:0;background:transparent">'
                 f'<img src="file://{svg_path}" style="display:block;width:{W}px;height:{H}px"></body></html>')
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--default-background-color=00000000", f"--window-size={W},{H}",
                    "--allow-file-access-from-files", "--virtual-time-budget=3000",
                    "--run-all-compositor-stages-before-draw",
                    f"--screenshot={png_path}", f"file://{html}"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for page, (main_c, wet, edge, seed) in PAGES.items():
            svg = os.path.join(tmp, f"{page}.svg")
            png = os.path.join(tmp, f"{page}.png")
            with open(svg, "w") as fh:
                fh.write(stroke_svg(main_c, wet, edge, seed))
            shoot(svg, png, tmp)
            dst = os.path.join(OUT, f"{page}.webp")
            subprocess.run(["cwebp", "-quiet", "-q", "82", "-alpha_q", "85", "-m", "6", png, "-o", dst], check=True)
            print(f"{dst}  {os.path.getsize(dst) // 1024} KB")


if __name__ == "__main__":
    main()
