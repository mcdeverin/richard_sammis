"""
Loose watercolor washes that sit under the pencil drawings.

A Wash collects colored shapes and brush strokes for one layer of a scene and writes them as an SVG.
Its filter makes them read as watercolor: ragged edges, pigment pooling at the edges, uneven blooms and
paper grain. tools/render_scenes.py blends the wash under the pencil layer (multiply), so the pencil
lines stay on top.
"""
import math
import random

from sketch import W, H, VIEW_TOP, polyd, ellipse_pts


class Wash:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.seed = seed
        self.broad = []     # big washes: strong warping
        self.fine = []      # small dabs (poppies, faces): little warping so they stay near their lines

    def u(self, a, b):
        return self.r.uniform(a, b)

    def loose(self, poly, j=5.0, sub=3):
        """Subdivide the edges and nudge every point, so the shape looks brushed, not traced."""
        out = []
        n = len(poly)
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            for k in range(sub):
                t = k / sub
                out.append((x1 + (x2 - x1) * t + self.u(-j, j), y1 + (y2 - y1) * t + self.u(-j, j)))
        return out

    def blob(self, poly, color, o=0.45, j=5.0, fine=False):
        d = polyd(self.loose(poly, j))
        (self.fine if fine else self.broad).append(f'<path d="{d}" fill="{color}" fill-opacity="{o:.2f}"/>')

    def oval(self, cx, cy, rx, ry, color, o=0.45, j=None, fine=False):
        jj = j if j is not None else min(rx, ry) * 0.12
        self.blob(ellipse_pts(cx, cy, rx, ry, 22), color, o, jj, fine)

    def brush(self, pts, width, color, o=0.4, fine=False):
        """A broad brush stroke along pts (smoothed through the midpoints)."""
        pts = [(x + self.u(-3, 3), y + self.u(-2, 2)) for x, y in pts]
        if len(pts) == 2:
            d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}L{pts[1][0]:.1f} {pts[1][1]:.1f}"
        else:
            d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
            for i in range(1, len(pts) - 1):
                mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
                d += f"Q{pts[i][0]:.1f} {pts[i][1]:.1f} {mx:.1f} {my:.1f}"
            d += f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"
        (self.fine if fine else self.broad).append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{o:.2f}" stroke-width="{width:.1f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')

    def streaks(self, x0, x1, y0, y1, colors, n, width=(26, 60), o=(0.22, 0.38), skip=None):
        """Loose horizontal strokes, for skies and fields. skip=(x0, x1, y0, y1) leaves a hole."""
        for _ in range(n):
            y = self.u(y0, y1)
            a = self.u(x0, x1 - 200)
            b = min(x1, a + self.u(260, 900))
            if skip and skip[2] < y < skip[3] and a < skip[1] and b > skip[0]:
                if a < skip[0] - 80:
                    b = skip[0] - self.u(20, 60)
                else:
                    a = skip[1] + self.u(20, 60)
                if b - a < 80:
                    continue
            wd, col, op = self.u(*width), self.r.choice(colors), self.u(*o)
            pts = [(a, y), ((a + b) / 2, y + self.u(-10, 10)), (b, y + self.u(-8, 8))]
            self.brush(pts, wd, col, op * 0.6)
            c = a + (b - a) * self.u(0.1, 0.4)
            e = b - (b - a) * self.u(0.1, 0.4)
            dy = self.u(-wd * 0.3, wd * 0.3)
            self.brush([(c, y + dy), ((c + e) / 2, y + dy + self.u(-6, 6)), (e, y + dy)], wd * self.u(0.35, 0.6), col, op * 0.7)

    def graded(self, x0, x1, y_top, bottoms, color, o):
        for yb in bottoms:
            top = [(x, y_top + self.u(-22, 30)) for x in range(int(x0), int(x1) + 1, 160)]
            edge = [(x, yb + self.u(-18, 18)) for x in range(int(x1), int(x0) - 1, -160)]
            self.blob(top + edge, color, o, j=10)

    def svg(self, edges=(160, 160), top=50, warp=34, view_top=VIEW_TOP):
        left, right = edges
        s = self.seed
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {view_top} {W} {H - view_top}" preserveAspectRatio="xMidYMax slice">
<defs>
<filter id="wc" x="-5%" y="-20%" width="110%" height="140%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.011" numOctaves="3" seed="{s}" result="n1"/>
<feDisplacementMap in="SourceGraphic" in2="n1" scale="{warp}" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="1.6" result="soft"/>
<feGaussianBlur in="d" stdDeviation="9" result="wide"/>
<feComposite in="soft" in2="wide" operator="arithmetic" k2="1.7" k3="-0.7" result="edged"/>
<feTurbulence type="fractalNoise" baseFrequency="0.0045 0.009" numOctaves="2" seed="{s + 5}" result="n2"/>
<feColorMatrix in="n2" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.3 0.08" result="bloom"/>
<feComposite in="edged" in2="bloom" operator="in" result="bloomed"/>
<feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="2" seed="{s + 9}" result="n3"/>
<feColorMatrix in="n3" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -0.7 1.2" result="grain"/>
<feComposite in="bloomed" in2="grain" operator="in"/>
</filter>
<filter id="wcf" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="{s + 3}" result="n1"/>
<feDisplacementMap in="SourceGraphic" in2="n1" scale="5" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="0.8" result="soft"/>
<feGaussianBlur in="d" stdDeviation="3" result="wide"/>
<feComposite in="soft" in2="wide" operator="arithmetic" k2="1.6" k3="-0.6"/>
</filter>
<linearGradient id="wl" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>
<linearGradient id="wr" x1="0" x2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="wt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>
<mask id="wm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
<rect x="{left}" y="{view_top + top}" width="{W - left - right}" height="{H}" fill="#fff"/>
<rect x="0" y="{view_top + top}" width="{left}" height="{H}" fill="url(#wl)"/>
<rect x="{W - right}" y="{view_top + top}" width="{right}" height="{H}" fill="url(#wr)"/>
<rect x="0" y="{view_top}" width="{W}" height="{top}" fill="url(#wt)"/>
</mask>
</defs>
<g mask="url(#wm)">
<g filter="url(#wc)">
{chr(10).join(self.broad)}
</g>
<g filter="url(#wcf)">
{chr(10).join(self.fine)}
</g>
</g>
</svg>
'''
