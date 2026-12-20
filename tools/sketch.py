"""
A small pencil-drawing kit that writes SVG.

Everything is drawn as hand-jittered strokes on a paper-coloured ground, then the
whole layer is run through a "pencil" filter (a slight wobble plus graphite grain)
and faded out at the edges with a ragged mask, like a drawing on a sheet of paper.
Random choices are seeded, so a scene comes out the same on every run.
"""
import math
import random

W, H = 2400, 900
VIEW_TOP = 220          # the drawings start below this; the page shows 2400 x 680
PAPER = "#F5F3EE"
INK = "#2b2b2b"
TAU = math.tau


def polyd(poly):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in poly) + "Z"


def box(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def ellipse_pts(cx, cy, rx, ry, n=28, a0=0.0, a1=TAU):
    full = abs((a1 - a0) - TAU) < 1e-9
    steps = n if full else n - 1
    return [(cx + math.cos(a0 + (a1 - a0) * i / steps) * rx,
             cy + math.sin(a0 + (a1 - a0) * i / steps) * ry) for i in range(n)]


def cubic(p0, p1, p2, p3, n=8):
    out = []
    for i in range(1, n + 1):
        t = i / n
        m = 1 - t
        out.append((m ** 3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t ** 3 * p3[0],
                    m ** 3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def path_pts(segs, n=8):
    """[('M',p), ('L',p), ('C',c1,c2,p)] -> list of points."""
    pts, cur = [], None
    for s in segs:
        if s[0] in ("M", "L"):
            cur = s[1]
            pts.append(cur)
        else:
            pts += cubic(cur, s[1], s[2], s[3], n)
            cur = s[3]
    return pts


def transform(pts, ox, oy, s):
    return [(ox + x * s, oy + y * s) for x, y in pts]


class Sketch:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.defs = []
        self.parts = []
        self.ids = 0
        self.sw = 1.55   # stroke weight multiplier: the scene is shown at about 0.6x

    # --- randomness -------------------------------------------------------
    def j(self, a):
        return self.r.uniform(-a, a)

    def u(self, a, b):
        return self.r.uniform(a, b)

    def chance(self, p):
        return self.r.random() < p

    def uid(self, prefix="c"):
        self.ids += 1
        return f"{prefix}{self.ids}"

    # --- output -----------------------------------------------------------
    def stroke(self, d, w=1.1, o=0.9):
        if d:
            self.parts.append(f'<path d="{d}" stroke-width="{w * self.sw:.2f}" stroke-opacity="{min(1, o):.2f}"/>')

    def fill(self, d, color=PAPER):
        self.parts.append(f'<path d="{d}" fill="{color}" stroke="none"/>')

    def erase(self, d, w=2.0):
        """Paper-coloured stroke, to lift graphite off (muntins, highlights)."""
        self.parts.append(f'<path d="{d}" stroke="{PAPER}" stroke-width="{w * self.sw:.2f}"/>')

    def raw(self, s):
        self.parts.append(s)

    def clip(self, poly):
        cid = self.uid()
        self.defs.append(f'<clipPath id="{cid}"><path d="{polyd(poly)}"/></clipPath>')
        self.parts.append(f'<g clip-path="url(#{cid})">')

    def unclip(self):
        self.parts.append("</g>")

    # --- strokes ----------------------------------------------------------
    def line(self, x1, y1, x2, y2, over=1.6, bow=None, wob=0.5):
        """A hand-drawn line: slight bow, wobbly ends, a little overshoot."""
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        ux, uy = dx / ln, dy / ln
        a, b = self.u(0, over), self.u(0, over)
        ax, ay = x1 - ux * a + self.j(wob), y1 - uy * a + self.j(wob)
        bx, by = x2 + ux * b + self.j(wob), y2 + uy * b + self.j(wob)
        k = self.j(min(2.2, ln * 0.012) if bow is None else bow)
        mx, my = (ax + bx) / 2 - uy * k, (ay + by) / 2 + ux * k
        return f"M{ax:.1f} {ay:.1f}Q{mx:.1f} {my:.1f} {bx:.1f} {by:.1f}"

    def polyline(self, pts, closed=False, over=1.6, wob=0.5):
        n = len(pts)
        return "".join(self.line(*pts[i], *pts[(i + 1) % n], over=over, wob=wob)
                       for i in range(n if closed else n - 1))

    def smooth(self, pts, wob=0.6, closed=False):
        """Catmull-Rom curve through points."""
        P = [(x + self.j(wob), y + self.j(wob)) for x, y in pts]
        if closed:
            P = P + P[:3]
        d = f"M{P[0][0]:.1f} {P[0][1]:.1f}"
        for i in range(len(P) - 1):
            p0 = P[i - 1] if i > 0 else P[i]
            p1, p2 = P[i], P[i + 1]
            p3 = P[i + 2] if i + 2 < len(P) else p2
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            d += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
        return d

    def shape(self, poly, w=1.15, o=0.9, double=True, fill=True):
        if fill:
            self.fill(polyd(poly))
        self.stroke(self.polyline(poly, closed=True), w, o)
        if double:
            self.stroke(self.polyline(poly, closed=True, over=3, wob=1.1), w * 0.55, o * 0.4)

    def curve_shape(self, pts, w=1.15, o=0.9, fill=True):
        if fill:
            self.fill(polyd(pts))
        self.stroke(self.smooth(pts, wob=0.4, closed=True), w, o)

    # --- hatching ---------------------------------------------------------
    def hatch(self, poly, angle=45, gap=5, w=0.7, o=0.55, broken=True, keep=None,
              jit=0.6, var=0.25, seg=(40, 160)):
        """Parallel strokes clipped to poly. keep(px, py) gives the chance a stroke is drawn."""
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        R = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 4
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        d = []
        t = -R
        while t <= R:
            px, py = cx + nx * t, cy + ny * t
            if keep is None or self.chance(keep(px, py)):
                s = -R
                while s < R:
                    e = min(R, s + (self.u(*seg) if broken else 2 * R))
                    d.append(self.line(px + ux * s, py + uy * s, px + ux * e, py + uy * e, over=0, wob=jit))
                    s = e + (self.u(2, 9) if broken else 0)
            t += gap * self.u(1 - var, 1 + var)
        if d:
            self.clip(poly)
            self.stroke("".join(d), w, o)
            self.unclip()

    def crosshatch(self, poly, gap=3.2, o=0.5, w=0.6, angles=(35, 125), keep=None):
        for a in angles:
            self.hatch(poly, angle=a, gap=gap, o=o, w=w, keep=keep)

    def strokes_in(self, poly, n, length=(3, 8), angle=(-70, -40), w=0.65, o=0.5):
        """Loose short strokes scattered inside a polygon (shading texture)."""
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        d = []
        for _ in range(n):
            x, y = self.u(min(xs), max(xs)), self.u(min(ys), max(ys))
            ln = self.u(*length)
            a = math.radians(self.u(*angle))
            d.append(self.line(x, y, x + math.cos(a) * ln, y + math.sin(a) * ln, over=0, wob=0.3))
        self.clip(poly)
        self.stroke("".join(d), w, o)
        self.unclip()

    # --- surfaces ---------------------------------------------------------
    def siding(self, poly, gap=7, o=0.28, w=0.6):
        self.hatch(poly, angle=0, gap=gap, w=w, o=o, var=0.06, jit=0.25, seg=(60, 220))

    def shingles(self, poly, row=9, o=0.6, w=0.75, cell=(9, 17), dark=0.12):
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, x1 = min(xs) - 4, max(xs) + 4
        rows, ticks, shade = [], [], []
        y = min(ys) + row * self.u(0.4, 1)
        while y < max(ys) + row:
            x = x0
            while x < x1:
                e = min(x1, x + self.u(30, 110))
                rows.append(self.line(x, y, e, y + self.j(0.7), over=0, wob=0.35))
                x = e + self.u(1, 5)
            x = x0 + self.u(0, cell[1])
            while x < x1:
                step = self.u(*cell)
                ticks.append(self.line(x, y - row + 1.5, x + self.j(0.6), y - 1, over=0, wob=0.25))
                if self.chance(dark):
                    for k in range(3):
                        sx = x + 2 + k * (step - 4) / 3
                        shade.append(self.line(sx, y - 1.5, sx + 2.5, y - row + 2, over=0, wob=0.2))
                x += step
            y += row * self.u(0.94, 1.06)
        self.clip(poly)
        self.stroke("".join(rows), w, o)
        self.stroke("".join(ticks), w * 0.8, o * 0.7)
        self.stroke("".join(shade), 0.55, o * 0.75)
        self.unclip()

    def bricks(self, poly, row=6.5, o=0.32, w=0.55, brick=17, dark=0.06):
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, x1 = min(xs) - 4, max(xs) + 4
        rows, ticks, shade = [], [], []
        y, k = min(ys) + row, 0
        while y < max(ys) + row:
            x = x0
            while x < x1:
                e = min(x1, x + self.u(40, 140))
                rows.append(self.line(x, y, e, y, over=0, wob=0.25))
                x = e + self.u(1, 6)
            x = x0 + (brick / 2 if k % 2 else 0)
            while x < x1:
                ticks.append(f"M{x:.1f} {y - row:.1f}v{row:.1f}")
                if self.chance(dark):
                    for s in range(3):
                        sx = x + 3 + s * 4.5
                        shade.append(self.line(sx, y - 0.5, sx + 2, y - row + 0.5, over=0, wob=0.15))
                x += brick
            y += row
            k += 1
        self.clip(poly)
        self.stroke("".join(rows), w, o)
        self.stroke("".join(ticks), w * 0.8, o * 0.75)
        self.stroke("".join(shade), 0.5, o * 1.3)
        self.unclip()

    def stones(self, poly, row=(11, 19), size=(16, 42), o=0.6, shade=0.35):
        """Irregular fieldstone or rubble courses."""
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, x1 = min(xs) - 6, max(xs) + 6
        y = min(ys)
        outl, sh = [], []
        while y < max(ys):
            rh = self.u(*row)
            x = x0 + self.u(-10, 0)
            while x < x1:
                sw = self.u(*size)
                p = [(x + self.u(1, 3), y + self.u(1, 3)), (x + sw - self.u(1, 3), y + self.u(1, 3)),
                     (x + sw - self.u(0, 2), y + rh / 2), (x + sw - self.u(1, 3), y + rh - self.u(1, 2)),
                     (x + self.u(1, 3), y + rh - self.u(1, 2)), (x + self.u(0, 2), y + rh / 2)]
                outl.append(self.smooth(p, wob=0.5, closed=True))
                if self.chance(shade):
                    for s in range(int(sw / 5)):
                        sx = x + 3 + s * 4.5
                        sh.append(self.line(sx, y + rh - 2, sx + 3, y + rh * 0.45, over=0, wob=0.2))
                x += sw
            y += rh
        self.clip(poly)
        self.stroke("".join(outl), 0.75, o)
        self.stroke("".join(sh), 0.55, o * 0.8)
        self.unclip()

    def tiles(self, poly, col=10, row=20, o=0.55):
        """French canal-tile roof: vertical channels with scalloped course ends."""
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        x0, x1, y0, y1 = min(xs) - 4, max(xs) + 4, min(ys), max(ys)
        chans, scal = [], []
        x = x0
        while x < x1:
            chans.append(self.line(x, y0, x + self.j(1), y1, over=0, bow=1.2, wob=0.4))
            x += col * self.u(0.9, 1.1)
        y = y0 + row * self.u(0.5, 1)
        while y < y1 + row:
            x = x0
            while x < x1:
                scal.append(f"M{x:.1f} {y:.1f}q{col / 2:.1f} {col * 0.45:.1f} {col:.1f} 0")
                x += col
            y += row * self.u(0.9, 1.1)
        self.clip(poly)
        self.stroke("".join(chans), 0.65, o * 0.8)
        self.stroke("".join(scal), 0.7, o)
        self.unclip()

    def battens(self, poly, step=14, o=0.45):
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        d = []
        x = min(xs) + step / 2
        while x < max(xs):
            d.append(self.line(x - 1.6, min(ys), x - 1.6, max(ys), over=0, bow=0.8, wob=0.3))
            d.append(self.line(x + 1.6, min(ys), x + 1.6, max(ys), over=0, bow=0.8, wob=0.3))
            x += step
        self.clip(poly)
        self.stroke("".join(d), 0.6, o)
        self.unclip()

    # --- architecture -----------------------------------------------------
    def window(self, x, y, w, h, cols=2, rows=2, shutters=False, glass=0.62, sash=True,
               sill=True, lintel=True, shutter_dark=0.55):
        if shutters:
            sw = w * 0.44
            for sx in (x - sw - 2.5, x + w + 2.5):
                sp = box(sx, y, sw, h)
                self.shape(sp, w=0.9, o=0.85, double=False)
                self.hatch(sp, angle=0, gap=3.1, var=0.05, o=shutter_dark, broken=False, jit=0.2)
        self.shape(box(x, y, w, h), w=1.0, o=0.9, double=False)
        ins = max(2.2, w * 0.08)
        ix, iy, iw, ih = x + ins, y + ins, w - 2 * ins, h - 2 * ins
        inner = box(ix, iy, iw, ih)
        band = self.u(0.3, 0.5)
        self.hatch(inner, angle=62, gap=2.0, w=0.55, o=glass, var=0.3, jit=0.35,
                   keep=lambda px, py: 0.12 if abs(((px - x) / w + (py - y) / h) / 2 - band) < 0.09 else 1)
        self.stroke(self.polyline(inner, closed=True, over=0), 0.6, 0.7)
        mx = [ix + iw * c / cols for c in range(1, cols)]
        my = [iy + ih * r / rows for r in range(1, rows)]
        d = "".join(f"M{v:.1f} {iy:.1f}V{iy + ih:.1f}" for v in mx)
        d += "".join(f"M{ix:.1f} {v:.1f}H{ix + iw:.1f}" for v in my)
        if d:
            self.erase(d, 2.0)
            self.stroke(d, 0.4, 0.5)
        if sash:
            ym = iy + ih / 2
            self.erase(f"M{ix:.1f} {ym:.1f}H{ix + iw:.1f}", 3.4)
            self.stroke(f"M{ix:.1f} {ym - 1.7:.1f}H{ix + iw:.1f}M{ix:.1f} {ym + 1.7:.1f}H{ix + iw:.1f}", 0.5, 0.6)
        if sill:
            self.shape(box(x - 4, y + h, w + 8, 4), w=0.9, o=0.85, double=False)
        if lintel:
            lp = box(x - 3, y - 6, w + 6, 6)
            self.shape(lp, w=0.9, o=0.85, double=False)
            self.hatch(lp, angle=90, gap=2.4, o=0.3, w=0.5)

    def arch_window(self, x, y, w, h, glass=0.7):
        r = w / 2
        pts = [(x, y + h), (x, y + r)] + ellipse_pts(x + r, y + r, r, r, 14, math.pi, TAU) + [(x + w, y + r), (x + w, y + h)]
        self.shape(pts, w=1.0, o=0.9, double=False)
        ins = 2.5
        inner = [(x + ins, y + h - ins), (x + ins, y + r)] + ellipse_pts(x + r, y + r, r - ins, r - ins, 14, math.pi, TAU) + [(x + w - ins, y + r), (x + w - ins, y + h - ins)]
        self.hatch(inner, angle=62, gap=1.9, w=0.55, o=glass)
        self.erase(f"M{x + r:.1f} {y + ins:.1f}V{y + h - ins:.1f}", 1.8)

    def door(self, x, y, w, h, dark=0.32, panels=True, fan=False, planks=False):
        p = box(x, y, w, h)
        self.shape(p, w=1.1, o=0.9, double=False)
        if planks:
            self.hatch(p, angle=90, gap=w / 5, var=0.05, o=0.55, broken=False, jit=0.3)
            self.hatch(p, angle=90, gap=2.4, o=dark, w=0.5)
        else:
            self.hatch(p, angle=90, gap=2.8, o=dark, w=0.55)
        if panels and not planks:
            pw, ph = (w - 12) / 2, (h - 16) / 3
            for c in range(2):
                for rr in range(3):
                    pp = box(x + 4 + c * (pw + 4), y + 4 + rr * (ph + 4), pw, ph)
                    self.stroke(self.polyline(pp, closed=True, over=0.4), 0.6, 0.65)
        self.raw(f'<circle cx="{x + w - 6:.1f}" cy="{y + h * 0.55:.1f}" r="1.6" fill="{INK}" fill-opacity=".7" stroke="none"/>')
        if fan:
            r = w / 2
            arc = [(x, y)] + ellipse_pts(x + r, y, r, r * 0.8, 12, math.pi, TAU) + [(x + w, y)]
            self.shape(arc, w=1.0, o=0.9, double=False)
            self.hatch(arc, angle=62, gap=2, o=0.55, w=0.5)
            for k in range(1, 5):
                a = math.pi + math.pi * k / 5
                self.erase(f"M{x + r:.1f} {y:.1f}L{x + r + math.cos(a) * r:.1f} {y + math.sin(a) * r * 0.8:.1f}", 1.4)

    def chimney(self, x, y, w, h):
        p = box(x, y, w, h)
        self.shape(p, w=1.05, o=0.9)
        self.bricks(p, row=5.5, brick=12, o=0.4)
        self.hatch(box(x + w * 0.55, y, w * 0.45, h), angle=90, gap=2.4, o=0.35)
        self.shape(box(x - 3, y - 5, w + 6, 5), w=1, o=0.9, double=False)

    def eave_shadow(self, x0, x1, y, depth=10, o=0.45):
        self.hatch(box(x0, y, x1 - x0, depth), angle=70, gap=2.2, o=o, w=0.55,
                   keep=lambda px, py: 1.0)
        self.hatch(box(x0, y, x1 - x0, depth * 0.5), angle=110, gap=2.4, o=o * 0.8, w=0.5)

    def cast_shadow(self, x0, x1, y, depth=14, lean=30, o=0.4):
        poly = [(x0, y), (x1, y), (x1 + lean, y + depth), (x0 + lean * 0.4, y + depth)]
        self.hatch(poly, angle=15, gap=2.6, o=o, w=0.55, keep=lambda px, py: 1 - (py - y) / depth * 0.6)

    # --- nature -----------------------------------------------------------
    def clump(self, cx, cy, r, shade=0.75, squash=0.86, ticks=True, w=0.9, o=0.85):
        n = max(6, int(r / 2.6))
        rot = self.u(0, TAU)
        pts = []
        for i in range(n):
            t = rot + TAU * i / n + self.j(0.14)
            rr = r * self.u(0.86, 1.06)
            pts.append((cx + math.cos(t) * rr, cy + math.sin(t) * rr * squash))
        d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
        edge = []
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            vx, vy = mx - cx, my - cy
            vl = math.hypot(vx, vy) or 1
            b = r * self.u(0.13, 0.28)
            seg = f"Q{mx + vx / vl * b:.1f} {my + vy / vl * b:.1f} {q[0]:.1f} {q[1]:.1f}"
            d += seg
            # outline the lit top and sides; let the shaded underside dissolve
            ang = math.atan2(vy, vx)
            if not (0.45 < ang < 2.7) or self.chance(0.25):
                edge.append(f"M{p[0]:.1f} {p[1]:.1f}{seg}")
        self.fill(d + "Z")
        self.stroke("".join(edge), w, o)
        # a darker band of graphite along the shadowed underside
        arc = [(cx + math.cos(t) * r * 0.86, cy + math.sin(t) * r * 0.86 * squash)
               for t in [self.u(-0.25, 0.1) + k * (math.pi * 0.95) / 6 for k in range(7)]]
        self.stroke(self.smooth(arc, wob=0.8), 1.1, 0.42 * shade)
        s = []
        for _ in range(int(r * shade * 1.7)):
            t = self.u(-0.4, math.pi)
            rr = r * math.sqrt(self.u(0.1, 0.95))
            x, y = cx + math.cos(t) * rr, cy + math.sin(t) * rr * squash
            ln = self.u(3.5, 10)
            a = math.radians(self.u(-78, -42))
            s.append(self.line(x, y, x + math.cos(a) * ln, y + math.sin(a) * ln, over=0, wob=0.3))
        self.stroke("".join(s), 0.6, 0.6 * o / 0.85)
        if ticks:
            tk = []
            for _ in range(max(2, int(r / 4))):
                t = self.u(math.pi * 0.95, TAU * 1.02)
                rr = r * self.u(0.25, 0.85)
                x, y = cx + math.cos(t) * rr, cy + math.sin(t) * rr * squash
                tk.append(f"M{x:.1f} {y:.1f}q{self.u(2, 3):.1f} {-self.u(1.5, 3):.1f} {self.u(4, 7):.1f} 0")
            self.stroke("".join(tk), 0.55, 0.5)

    def crown(self, x, cy, rx, ry, rs, density=1.5, shade=0.8, spread=0.82, top_flat=0.0):
        ravg = sum(rs) / 2
        count = max(4, int(rx * ry / (ravg * ravg) * density))
        cl = []
        for _ in range(count):
            a = self.u(0, TAU)
            k = math.sqrt(self.u(0, 1)) ** 0.6
            px = x + math.cos(a) * rx * k * spread
            py = cy + math.sin(a) * ry * k * spread
            if top_flat and py < cy:
                py = cy - (cy - py) * (1 - top_flat)
            cl.append((py, px, self.u(*rs)))
        cl.sort()
        # the deep inside of the crown is darkest: it shows in the gaps between clumps
        core = ellipse_pts(x, cy + ry * 0.12, rx * 0.8, ry * 0.78, 24)
        self.crosshatch(core, gap=2.6, o=0.42 * shade, w=0.55, angles=(-55, 35))
        for py, px, r in cl:
            self.clump(px, py, r, shade=shade)

    def trunk(self, x, ground, top, tw, lean=0.0):
        poly = [(x - tw, ground), (x - tw * 0.55 + lean, top), (x + tw * 0.55 + lean, top), (x + tw, ground)]
        self.shape(poly, w=1.1, o=0.85, double=False)
        self.hatch(poly, angle=94, gap=2.5, w=0.55, o=0.55,
                   keep=lambda px, py: 0.95 if px > x - tw * 0.15 else 0.12)
        return poly

    def limb(self, x0, y0, x1, y1, w0, w1, bend=0.0):
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        mx, my = (x0 + x1) / 2 + nx * bend, (y0 + y1) / 2 + ny * bend
        left = [(x0 - nx * w0, y0 - ny * w0), (mx - nx * (w0 + w1) / 2, my - ny * (w0 + w1) / 2), (x1 - nx * w1, y1 - ny * w1)]
        right = [(x1 + nx * w1, y1 + ny * w1), (mx + nx * (w0 + w1) / 2, my + ny * (w0 + w1) / 2), (x0 + nx * w0, y0 + ny * w0)]
        pts = left + right
        self.fill(polyd(pts))
        self.stroke(self.smooth(left, wob=0.3) + self.smooth(right, wob=0.3), 0.9, 0.8)
        self.hatch(pts, angle=math.degrees(math.atan2(dy, dx)) + 4, gap=2.4, o=0.4, w=0.5)

    def deciduous(self, x, ground, h, w, trunk=0.3, shade=0.85, rmin=0.085, rmax=0.15, density=1.9, shadow=True):
        crown_bot = ground - h * trunk
        ry = h * (1 - trunk) / 2 + h * 0.04
        cy = ground - h + ry
        rx = w / 2
        tw = max(4.5, w * 0.045)
        self.trunk(x, ground, crown_bot - ry * 0.3, tw)
        for _ in range(4):
            ex, ey = x + self.j(rx * 0.55), crown_bot - self.u(0.3, 1.0) * ry
            self.limb(x + self.j(tw * 0.3), crown_bot - ry * 0.15, ex, ey, tw * 0.45, 1.2, bend=self.j(10))
        self.crown(x, cy, rx, ry, (rmin * w, rmax * w), density=density, shade=shade)
        if shadow:
            self.cast_shadow(x - tw * 2, x + w * 0.35, ground, depth=10, lean=24, o=0.35)

    def elm(self, x, ground, h, w, shade=0.85):
        """American elm: a short trunk that forks into a vase of limbs under a wide crown."""
        fork = ground - h * 0.24
        tw = max(7, w * 0.04)
        self.trunk(x, ground, fork, tw)
        crown_y = ground - h * 0.66
        ry = h * 0.3
        for k in range(4):
            t = (k + 0.5) / 4 - 0.5
            ex = x + t * w * 0.72
            ey = crown_y + ry * 0.3 + self.j(14)
            self.limb(x + t * tw * 1.2, fork + 4, ex, ey, tw * 0.5, tw * 0.22, bend=-t * 60)
            for side in (-1, 1):
                self.limb(ex, ey, ex + side * w * 0.08 + t * w * 0.14, ey - ry * 0.5, tw * 0.2, 1.0, bend=side * 8)
        self.crown(x, crown_y, w / 2, ry, (w * 0.06, w * 0.105), density=1.8, shade=shade, top_flat=0.25)
        for side in (-1, 1):
            for k in range(4):
                px = x + side * (w * 0.44 - k * 14) + self.j(8)
                py = crown_y + ry * 0.45 + k * 15 + self.j(6)
                self.clump(px, py, w * self.u(0.05, 0.072), shade=shade)
        self.cast_shadow(x - w * 0.1, x + w * 0.5, ground, depth=12, lean=30, o=0.32)

    def column_tree(self, x, ground, h, w, shade=0.8):
        """Lombardy poplar or cypress."""
        self.trunk(x, ground, ground - h * 0.12, max(3.5, w * 0.07))
        self.crown(x, ground - h * 0.54, w / 2, h * 0.46, (w * 0.14, w * 0.24), density=2.0, shade=shade, spread=0.8)

    def conifer(self, x, ground, h, w, tiers=None, shade=0.8):
        tiers = tiers or max(5, int(h / 34))
        self.shape(box(x - 3.5, ground - 16, 7, 16), w=1, o=0.8, double=False)
        top = ground - h
        span = h - 12
        for i in range(tiers):
            yt = top + span * (i / tiers) * 0.88 + self.j(2)
            yb = top + span * (i + 1) / tiers + self.j(2) + 4
            hw = w / 2 * (0.2 + 0.8 * (i + 1) / tiers) * self.u(0.9, 1.08)
            steps = max(3, int((yb - yt) / 7))
            pts = [(x + self.j(2), yt)]
            for s in range(1, steps + 1):
                t = s / steps
                ex, ey = x + hw * t, yt + (yb - yt) * t
                pts += [(ex + self.u(2, 6), ey - self.u(1, 3)), (ex - self.u(1, 4), ey + self.u(1, 3))]
            nb = max(4, int(hw * 2 / 8))
            for s in range(nb + 1):
                pts.append((x + hw - 2 * hw * s / nb, yb + (self.u(2, 6) if s % 2 else -self.u(0, 2))))
            for s in range(steps, 0, -1):
                t = s / steps
                ex, ey = x - hw * t, yt + (yb - yt) * t
                pts += [(ex + self.u(1, 4), ey + self.u(1, 3)), (ex - self.u(2, 6), ey - self.u(1, 3))]
            self.fill(polyd(pts))
            self.stroke(self.polyline(pts, closed=True, over=0.5, wob=0.35), 0.85, 0.85)
            self.hatch(pts, angle=-62, gap=2.3, o=0.5 * shade, w=0.55,
                       keep=lambda px, py, x=x, hw=hw, yt=yt, yb=yb: max(0.0, min(1.0, (px - x) / hw * 0.9 + (py - yt) / (yb - yt + 1) * 0.7 - 0.15)))

    def shrub(self, x, ground, w, h, shade=0.8):
        n = max(3, int(w / 14))
        cl = []
        for _ in range(n):
            px = x + self.j(w / 2 * 0.8)
            py = ground - self.u(0.25, 0.75) * h
            cl.append((py, px, self.u(h * 0.28, h * 0.45)))
        cl.sort()
        for py, px, r in cl:
            self.clump(px, py, r, shade=shade)

    def tuft(self, x, y, h=12, n=None, o=0.75, spread=38):
        n = n or self.r.randint(4, 8)
        d = []
        for _ in range(n):
            a = math.radians(-90 + self.j(spread))
            ln = h * self.u(0.45, 1.1)
            bx, by = x + self.j(3), y + self.j(1)
            tx, ty = bx + math.cos(a) * ln, by + math.sin(a) * ln
            d.append(f"M{bx:.1f} {by:.1f}Q{(bx + tx) / 2 + self.j(ln * 0.2):.1f} {(by + ty) / 2:.1f} {tx:.1f} {ty:.1f}")
        self.stroke("".join(d), 0.75, o)

    def grass(self, x0, x1, y, count, h=12, depth=0, o=0.75, spread=38):
        for _ in range(count):
            self.tuft(self.u(x0, x1), y + self.u(0, depth), h * self.u(0.6, 1.2), o=o, spread=spread)

    def ground(self, x0, x1, y, depth=60, n=None, o=0.5, pebbles=0.08):
        n = n or int((x1 - x0) / 6)
        d = []
        for _ in range(n):
            yy = y + depth * self.u(0, 1) ** 1.8
            xx = self.u(x0, x1)
            ln = self.u(4, 16) * (1 - (yy - y) / depth * 0.5)
            d.append(self.line(xx, yy, xx + ln, yy + self.j(1), over=0, wob=0.3))
        self.stroke("".join(d), 0.7, o)
        for _ in range(int(n * pebbles)):
            xx, yy = self.u(x0, x1), y + depth * self.u(0, 0.8)
            r = self.u(1.5, 4)
            self.raw(f'<ellipse cx="{xx:.1f}" cy="{yy:.1f}" rx="{r * 1.4:.1f}" ry="{r:.1f}" fill="{PAPER}" stroke-width=".7" stroke-opacity=".6"/>')

    def rock(self, x, y, w, h, o=0.85):
        pts = [(x, y), (x + w * 0.1, y - h * 0.6), (x + w * 0.35, y - h), (x + w * 0.7, y - h * 0.9),
               (x + w * 0.95, y - h * 0.45), (x + w, y)]
        pts = [(px + self.j(2), py + self.j(2)) for px, py in pts]
        self.fill(polyd(pts))
        self.stroke(self.smooth(pts + [pts[0]], wob=0.4), 1.0, o)
        self.hatch(pts, angle=-55, gap=2.3, o=0.5, w=0.55,
                   keep=lambda px, py: max(0.05, min(1, (px - x) / w * 1.3 - 0.15)))

    def treeline(self, x0, x1, base, h, conifer=0.3, o=0.8):
        x = x0
        d = []
        while x < x1:
            bw = self.u(9, 24)
            if self.chance(conifer):
                th = h * self.u(1.0, 1.7)
                d.append(self.polyline([(x, base - h * 0.35), (x + bw / 2, base - th), (x + bw, base - h * 0.35)], over=0.4))
            else:
                th = h * self.u(0.6, 1.1)
                d.append(f"M{x:.1f} {base - h * 0.35:.1f}Q{x + bw / 2:.1f} {base - th - h * 0.35:.1f} {x + bw:.1f} {base - h * 0.35:.1f}")
            x += bw * self.u(0.65, 0.95)
        self.stroke("".join(d), 0.8, o)
        self.hatch([(x0, base - h * 0.45), (x1, base - h * 0.45), (x1, base), (x0, base)],
                   angle=84, gap=3.4, o=o * 0.45, w=0.55)

    def hills(self, x0, x1, ys, o=0.6):
        pts = [(x0 + (x1 - x0) * i / (len(ys) - 1), y) for i, y in enumerate(ys)]
        self.stroke(self.smooth(pts, wob=1.2), 0.9, o)
        return pts

    def water(self, x0, x1, y0, y1, o=0.55, skip=None):
        d = []
        y = y0
        while y < y1:
            t = (y - y0) / (y1 - y0)
            x = x0 + self.u(0, 30)
            while x < x1:
                ln = self.u(8, 40) * (0.6 + t * 1.6)
                if self.chance(0.72 - t * 0.15) and not (skip and skip(x, y)):
                    d.append(self.line(x, y + self.j(0.5), min(x1, x + ln), y + self.j(0.5), over=0, wob=0.3))
                x += ln + self.u(6, 30) * (0.5 + t)
            y += (2.2 + t * 7) * self.u(0.8, 1.2)
        self.stroke("".join(d), 0.7, o)

    def reflection(self, xc, width, y0, y1, o=0.55):
        d = []
        y = y0
        while y < y1:
            t = (y - y0) / (y1 - y0)
            ln = width * self.u(0.3, 1.0) * (1 - t * 0.5)
            x = xc - ln / 2 + self.j(width * 0.15)
            d.append(self.line(x, y, x + ln, y, over=0, wob=0.3))
            y += self.u(2.4, 4.5) * (1 + t)
        self.stroke("".join(d), 0.7, o)

    # --- page ------------------------------------------------------------
    def svg(self, fade=(140, 160, 80), opacity=1.0, wobble=2.6, top=0, view_top=VIEW_TOP):
        left, right, bottom = fade
        lo = 100 / (left + 100)
        ro = 1 - 100 / (right + 100)
        top_rect = ""
        if top:
            top_rect = (f'<rect x="-100" y="-100" width="{W + 200}" height="{top + 100}" fill="url(#ft)"/>')
        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {view_top} {W} {H - view_top}" preserveAspectRatio="xMidYMax slice">
<defs>
<filter id="pencil" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
<feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="4" result="warp"/>
<feDisplacementMap in="SourceGraphic" in2="warp" scale="{wobble}" xChannelSelector="R" yChannelSelector="G" result="wob"/>
<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="11" result="grain"/>
<feColorMatrix in="grain" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  1.7 0 0 0 -0.8" result="specks"/>
<feComposite in="specks" in2="wob" operator="atop"/>
</filter>
<filter id="rag" filterUnits="userSpaceOnUse" x="-200" y="-200" width="{W + 400}" height="{H + 400}">
<feTurbulence type="fractalNoise" baseFrequency="0.006 0.018" numOctaves="3" seed="7" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="110" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<linearGradient id="fl" x1="0" x2="1"><stop offset="0"/><stop offset="{lo:.3f}"/><stop offset="1" stop-opacity="0"/></linearGradient>
<linearGradient id="fr" x1="0" x2="1"><stop offset="0" stop-opacity="0"/><stop offset="{ro:.3f}"/><stop offset="1"/></linearGradient>
<linearGradient id="fb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-opacity="0"/><stop offset=".55"/><stop offset="1"/></linearGradient>
<linearGradient id="ft" x1="0" y1="0" x2="0" y2="1"><stop offset="0"/><stop offset=".3"/><stop offset="1" stop-opacity="0"/></linearGradient>
<mask id="fade" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
<g filter="url(#rag)">
<rect x="-100" y="-100" width="{W + 200}" height="{H + 200}" fill="#fff"/>
<rect x="-100" y="-100" width="{left + 100}" height="{H + 200}" fill="url(#fl)"/>
<rect x="{W - right}" y="-100" width="{right + 100}" height="{H + 200}" fill="url(#fr)"/>
<rect x="-100" y="{H - bottom}" width="{W + 200}" height="{bottom + 160}" fill="url(#fb)"/>
{top_rect}
</g>
</mask>
{"".join(self.defs)}
</defs>
<g mask="url(#fade)" opacity="{opacity}"><g filter="url(#pencil)" fill="none" stroke="{INK}" stroke-linecap="round" stroke-linejoin="round">
{chr(10).join(self.parts)}
</g></g>
</svg>
'''
