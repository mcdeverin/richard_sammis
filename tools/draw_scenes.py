#!/usr/bin/env python3
"""
Draws the three pencil scenes for the site, each as three layers (far / mid / near)
so the page can move them at slightly different speeds.

    python3 tools/draw_scenes.py            # all scenes
    python3 tools/draw_scenes.py home       # just one

Output: assets/scenes/<scene>-<layer>.svg (pencil) and <scene>-<layer>-wash.svg (watercolor under it)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sketch import Sketch, box, ellipse_pts, path_pts, transform, polyd, TAU, PAPER, INK  # noqa: E402
from wash import Wash  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "scenes")


def lerp_y(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0 or 1)
    return pts[-1][1]


# =====================================================================
#  Richard C. Sammis — a Long Island harbor
# =====================================================================

def cape_cottage(s, x0, x1, ground):
    wall_top = ground - 122
    roof_top = wall_top - 84
    mid = (x0 + x1) / 2
    s.chimney(mid - 18, roof_top - 46, 36, 62)
    roof = [(x0 - 16, wall_top), (x0 - 4, roof_top), (x1 + 4, roof_top), (x1 + 16, wall_top)]
    s.shape(roof)
    s.shingles(roof, row=8.5, o=0.62)
    s.shape(box(x0 - 6, roof_top - 4, x1 - x0 + 12, 5), w=0.9, o=0.85, double=False)
    for cx in (x0 + 72, x1 - 72):
        dw, dh = 56, 40
        db = roof_top + 68
        body = box(cx - dw / 2, db - dh, dw, dh)
        s.shape(body)
        s.shingles(body, row=7, o=0.4, dark=0.04)
        s.window(cx - 14, db - dh + 7, 28, 28, cols=2, rows=2, sash=False, sill=False, lintel=False)
        gable = [(cx - dw / 2 - 7, db - dh + 1), (cx, db - dh - 26), (cx + dw / 2 + 7, db - dh + 1)]
        s.shape(gable)
        s.shingles(gable, row=7, o=0.55)
        s.hatch(box(cx + dw / 2, db - dh, 8, dh), angle=80, gap=2.2, o=0.5)
    wall = box(x0, wall_top, x1 - x0, ground - wall_top)
    s.shape(wall)
    s.shingles(wall, row=7.5, o=0.3, w=0.55, dark=0.02)
    s.eave_shadow(x0, x1, wall_top, depth=13)
    for cx in (x0, x1 - 7):
        s.shape(box(cx, wall_top, 7, ground - wall_top), w=0.8, o=0.8, double=False)
    for wx in (x0 + 34, x0 + 100, x1 - 132, x1 - 66):
        s.window(wx, wall_top + 32, 32, 52, cols=2, rows=3, shutters=True)
    dx = mid - 19
    s.door(dx, ground - 88, 38, 80)
    hood = [(dx - 14, ground - 94), (mid, ground - 118), (dx + 52, ground - 94)]
    s.shape(hood)
    s.hatch(hood, angle=-60, gap=2.4, o=0.35)
    s.stroke(s.line(dx - 8, ground - 94, dx - 2, ground - 80) + s.line(dx + 46, ground - 94, dx + 40, ground - 80), 0.9, 0.8)
    found = box(x0 - 2, ground - 9, x1 - x0 + 4, 9)
    s.shape(found, w=0.9, o=0.85, double=False)
    s.stones(found, row=(8, 10), size=(14, 30), o=0.4, shade=0.2)
    s.shape(box(dx - 10, ground - 5, 58, 6), w=0.9, o=0.85, double=False)
    s.cast_shadow(x1, x1 + 90, ground, depth=14, lean=44, o=0.4)


def lighthouse(s, cx, base):
    crib = box(cx - 72, base - 40, 144, 40)
    s.shape(crib)
    s.stones(crib, row=(9, 13), size=(16, 34), o=0.55)
    s.hatch(box(cx + 24, base - 40, 48, 40), angle=90, gap=2.4, o=0.35)
    tb, tt = base - 40, base - 266
    tower = [(cx - 38, tb), (cx - 26, tt), (cx + 26, tt), (cx + 38, tb)]
    s.shape(tower)
    s.hatch(tower, angle=0, gap=15, var=0.04, o=0.28, w=0.55, broken=False)
    s.hatch(tower, angle=94, gap=2.3, o=0.55, keep=lambda px, py: max(0.0, min(1.0, (px - cx) / 26)))
    s.door(cx - 10, tb - 36, 20, 36, panels=False, dark=0.5)
    s.arch_window(cx - 6, tb - 116, 12, 22)
    s.arch_window(cx - 5, tb - 186, 10, 20)
    deck = box(cx - 46, tt - 9, 92, 9)
    s.shape(deck)
    s.hatch(deck, angle=90, gap=2.4, o=0.3)
    for bx in (cx - 36, cx - 12, cx + 12, cx + 36):
        s.stroke(s.polyline([(bx - 6, tt), (bx, tt + 10), (bx + 6, tt)], over=0.3), 0.8, 0.7)
    rail = tt - 30
    s.stroke(s.line(cx - 44, rail, cx + 44, rail) + s.line(cx - 44, rail + 3, cx + 44, rail + 3, over=0), 0.95, 0.85)
    s.stroke("".join(s.line(bx, rail + 3, bx, tt - 9, over=0, wob=0.2) for bx in range(int(cx - 42), int(cx + 43), 7)), 0.6, 0.7)
    lan = box(cx - 20, tt - 74, 40, 44)
    s.shape(lan)
    s.hatch(lan, angle=62, gap=1.9, o=0.6)
    for mx in (cx - 7, cx + 7):
        s.erase(f"M{mx:.1f} {tt - 73:.1f}V{tt - 31:.1f}", 1.6)
        s.stroke(f"M{mx:.1f} {tt - 73:.1f}V{tt - 31:.1f}", 0.4, 0.6)
    dome = ellipse_pts(cx, tt - 74, 24, 21, 18, math.pi, TAU)
    s.shape(dome)
    s.hatch(dome, angle=-60, gap=2.3, o=0.5, keep=lambda px, py: max(0.1, (px - cx + 6) / 24))
    s.raw(f'<circle cx="{cx:.1f}" cy="{tt - 99:.1f}" r="4.5" fill="{PAPER}" stroke-width=".9" stroke-opacity=".85"/>')
    s.stroke(s.line(cx, tt - 104, cx, tt - 120, over=0), 1.0, 0.85)
    s.reflection(cx, 120, base + 2, base + 60, o=0.45)
    s.reflection(cx, 50, base + 4, base + 64, o=0.4)


def catboat(s, x, wl):
    hull = path_pts([("M", (x, wl - 18)), ("C", (x + 30, wl - 11), (x + 90, wl - 11), (x + 126, wl - 15)),
                     ("L", (x + 121, wl + 2)), ("C", (x + 90, wl + 8), (x + 30, wl + 8), (x + 9, wl - 2)), ("L", (x, wl - 18))])
    s.shape(hull)
    s.hatch(hull, angle=2, gap=2.5, o=0.5, keep=lambda px, py: 1 if py > wl - 6 else 0.15)
    s.shape(box(x + 42, wl - 25, 38, 11), w=1, o=0.85, double=False)
    s.window(x + 50, wl - 23, 8, 6, cols=1, rows=1, sash=False, sill=False, lintel=False)
    s.window(x + 64, wl - 23, 8, 6, cols=1, rows=1, sash=False, sill=False, lintel=False)
    mast_x = x + 26
    sail = [(mast_x + 3, wl - 198), (x + 100, wl - 182), (x + 118, wl - 32), (mast_x + 3, wl - 30)]
    s.shape(sail, double=False)
    s.hatch(sail, angle=82, gap=9, var=0.05, o=0.16, broken=False)
    s.hatch(sail, angle=80, gap=2.6, o=0.4, keep=lambda px, py: max(0.0, (px - (x + 80)) / 40))
    s.stroke(s.line(mast_x, wl - 15, mast_x, wl - 214, over=0), 2.2, 0.9)
    s.stroke(s.line(mast_x, wl - 198, x + 102, wl - 184) + s.line(mast_x, wl - 30, x + 124, wl - 32), 1.6, 0.9)
    s.stroke(s.line(mast_x, wl - 214, x + 126, wl - 18, over=0), 0.5, 0.5)
    s.reflection(x + 60, 110, wl + 6, wl + 52, o=0.42)
    s.reflection(mast_x + 40, 40, wl + 50, wl + 70, o=0.28)


def dock_and_boathouse(s, x0, x1, deck, ground):
    for px in range(int(x0), int(x1), 40):
        post = box(px, deck - 8, 8, 46)
        s.shape(post, w=1, o=0.85, double=False)
        s.hatch(post, angle=90, gap=2.0, o=0.55)
        s.reflection(px + 4, 12, deck + 40, deck + 70, o=0.4)
    plank = box(x0 - 6, deck - 6, x1 - x0 + 10, 8)
    s.shape(plank)
    s.stroke("".join(f"M{px:.1f} {deck - 6:.1f}v8" for px in range(int(x0), int(x1), 13)), 0.5, 0.55)
    s.eave_shadow(x0 - 6, x1, deck + 2, depth=6, o=0.5)
    end = box(x0 - 8, deck - 34, 9, 76)
    s.shape(end)
    s.hatch(end, angle=90, gap=2.0, o=0.6)
    s.stroke(s.smooth([(x0 - 4, deck - 26), (x0 + 30, deck - 6), (x0 + 74, deck - 24)], wob=0.6), 0.8, 0.6)
    # boathouse, gable end to the water
    bx0, bx1 = x1 - 10, x1 + 230
    wall_top = ground - 150
    peak = wall_top - 84
    mid = (bx0 + bx1) / 2
    face = [(bx0, ground), (bx0, wall_top), (mid, peak), (bx1, wall_top), (bx1, ground)]
    s.shape(face)
    s.battens(face, step=15, o=0.42)
    for side in (-1, 1):
        ex = bx0 - 16 if side < 0 else bx1 + 16
        ey = wall_top + 10
        rake = [(ex, ey), (mid, peak - 12), (mid, peak - 3), (ex + (8 if side < 0 else -8), ey + 6)]
        s.shape(rake, w=1.05)
        s.hatch(rake, angle=90, gap=2.4, o=0.3)
    s.hatch([(bx0, wall_top), (mid, peak - 3), (bx1, wall_top), (bx1, wall_top + 12), (mid, peak + 9), (bx0, wall_top + 12)],
            angle=70, gap=2.2, o=0.5)
    dw = 128
    doors = box(mid - dw / 2, ground - 106, dw, 106)
    s.shape(doors)
    s.hatch(doors, angle=90, gap=2.6, o=0.38)
    for lx in (mid - dw / 2, mid):
        s.stroke(s.line(lx + 4, ground - 102, lx + dw / 2 - 4, ground - 4) + s.line(lx + dw / 2 - 4, ground - 102, lx + 4, ground - 4), 0.9, 0.75)
    s.stroke(s.line(mid, ground - 106, mid, ground, over=0), 1.1, 0.9)
    s.window(mid - 16, peak + 40, 32, 30, cols=2, rows=2, sash=False)
    s.cast_shadow(bx1, bx1 + 70, ground, depth=12, lean=40, o=0.4)
    return bx1


def rowboat(s, x, g):
    hull = path_pts([("M", (x, g - 28)), ("C", (x + 40, g - 19), (x + 90, g - 19), (x + 122, g - 30)),
                     ("L", (x + 114, g - 6)), ("C", (x + 82, g + 3), (x + 32, g + 3), (x + 7, g - 8)), ("L", (x, g - 28))])
    s.shape(hull)
    s.hatch(hull, angle=-1, gap=5, var=0.05, o=0.35, broken=False)
    s.hatch(hull, angle=60, gap=2.4, o=0.45, keep=lambda px, py: 1 if py > g - 12 else 0.1)
    s.stroke(s.line(x + 30, g - 40, x + 100, g - 4), 1.6, 0.8)
    s.cast_shadow(x + 8, x + 120, g, depth=8, lean=20, o=0.35)


def home():
    far, mid, near = Sketch(101), Sketch(102), Sketch(103)

    # far: the opposite shore and trees well behind the cottage and boathouse
    far.treeline(700, 2060, 652, 22, conifer=0.25, o=0.75)
    for hx in (1540, 1600, 1680):
        far.shape(box(hx, 634, 26, 14), w=0.8, o=0.7, double=False)
        far.shape([(hx - 3, 634), (hx + 13, 622), (hx + 29, 634)], w=0.8, o=0.7, double=False)
    sb = [(948, 667), (976, 667), (972, 673), (952, 673)]
    far.shape(sb, w=0.8, o=0.7, double=False)
    far.shape([(958, 666), (958, 632), (978, 664)], w=0.8, o=0.7, double=False)
    far.deciduous(150, 742, 440, 300)
    far.deciduous(600, 738, 390, 250)
    far.conifer(700, 742, 300, 86)
    far.deciduous(1990, 748, 410, 280)
    far.conifer(2190, 752, 350, 96)
    far.deciduous(2360, 752, 430, 280)

    # mid: cottage, harbor, lighthouse, dock and boathouse
    mid.ground(0, 700, 748, 40, o=0.45)
    mid.ground(1620, 2400, 758, 36, o=0.45)
    mid.water(660, 1760, 658, 805, o=0.5)
    mid.grass(0, 680, 744, 40, h=11)
    cape_cottage(mid, 250, 610, 748)
    mid.shrub(275, 748, 50, 30)
    mid.shrub(590, 748, 44, 26)
    mid.column_tree(660, 752, 250, 52)
    for rx, rw, rh in ((640, 34, 14), (690, 54, 22), (742, 66, 28), (800, 40, 16)):
        mid.rock(rx, 776, rw, rh)
    lighthouse(mid, 1180, 728)
    catboat(mid, 1400, 742)
    bx1 = dock_and_boathouse(mid, 1580, 1870, 738, 758)
    rowboat(mid, bx1 + 46, 762)
    mid.deciduous(2300, 760, 470, 300)
    mid.grass(1620, 2400, 754, 50, h=12)

    # near: dune, snow fence and beach grass
    dune = [(-20, 802), (150, 786), (330, 780), (520, 792), (760, 808), (980, 832), (1120, 870)]
    near.stroke(near.smooth(dune, wob=1), 0.9, 0.5)
    near.ground(0, 1100, 800, 80, o=0.4, pebbles=0.03)
    d = []
    for fx in range(60, 660, 11):
        y = lerp_y(dune, fx) + 2
        lean = near.j(2)
        d.append(near.line(fx, y, fx + lean - 3, y - 48 + near.j(3), over=0, wob=0.4))
    near.stroke("".join(d), 1.0, 0.75)
    for wy in (14, 36):
        pts = [(fx, lerp_y(dune, fx) - wy + near.j(1.5)) for fx in range(56, 668, 30)]
        near.stroke(near.smooth(pts, wob=0.6), 0.6, 0.6)
    near.grass(0, 980, 786, 110, h=44, depth=40, o=0.7, spread=28)
    near.ground(1100, 2400, 808, 70, o=0.4, pebbles=0.05)
    near.shrub(1960, 820, 120, 50)
    near.shrub(2230, 826, 90, 40)
    near.grass(1300, 2400, 808, 70, h=26, depth=40, o=0.65)
    near.rock(1500, 836, 70, 26)
    return far, mid, near


# =====================================================================
#  People
# =====================================================================

def limb_poly(pts, w0, w1):
    """Closed outline around a polyline, tapering from width w0 to w1."""
    n = len(pts)
    left, right = [], []
    for i, (px, py) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        hw = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((px + nx * hw, py + ny * hw))
        right.append((px - nx * hw, py - ny * hw))
    return left + right[::-1]


def figure(s, x, ground, h, facing=1, hat="fedora", hem=-40, stride=9, carry=None, skates=True,
           tone=0.5, belt=False):
    """A small walking person about h tall, feet at (x, ground), drawn on a 100-unit body."""
    sc = h / 100.0
    f = facing

    def T(pts):
        return [(x + px * f * sc, ground + py * sc) for px, py in pts]

    def part(pts, o=0.9, w=0.85):
        poly = T(pts)
        s.shape(poly, w=w, o=o, double=False)
        return poly

    s.cast_shadow(x - 12 * sc, x + 16 * sc, ground, depth=4 * sc + 2, lean=12 * sc, o=0.35)

    # legs and shoes
    hip = -45
    for side, foot in ((-1, -stride / 2), (1, stride / 2)):
        hx = side * 2.2
        knee = ((hx + foot) / 2 + 1.2, -23)
        leg = part(limb_poly([(hx, hip), knee, (foot, -2.5)], 6.2, 4.2))
        s.hatch(leg, angle=80 * f, gap=1.5, o=0.3 + (0.18 if side < 0 else 0))
        shoe = part([(foot - 2.6, -3.2), (foot + 4.2, -3.2), (foot + 6, -0.6), (foot + 5.4, 0), (foot - 3, 0)])
        s.crosshatch(shoe, gap=1.1, o=0.6)

    swing = stride * 0.28

    def arm(side, hand, elbow=None, show_hand=True):
        sh = (side * 8.6, -76.5)
        if elbow is None:
            elbow = ((sh[0] + hand[0]) / 2 + side * 1.6, (sh[1] + hand[1]) / 2)
        a = part(limb_poly([sh, elbow, hand], 4.8, 3.6))
        s.hatch(a, angle=-60 * f, gap=1.6, o=0.24 + tone * 0.35 + (0.12 if side < 0 else 0))
        if show_hand:
            s.shape(T(ellipse_pts(hand[0], hand[1] + 0.6, 1.9, 2.1, 10)), w=0.7, o=0.85, double=False)

    arm(-1, (-10.5 + swing * 1.4, -47.5))

    # coat or jacket
    body = [(-2.8, -81.2), (-7.6, -79.4), (-9.8, -75), (-10.2, -63), (-11.8 - stride * 0.15, hem), (11.2, hem),
            (10, -63), (9.8, -75), (7.6, -79.4), (2.8, -81.2)]
    bp = part(body, w=0.9)
    s.hatch(bp, angle=-62 * f, gap=1.7, o=0.2 + tone * 0.42,
            keep=lambda px, py: 1.0 if (px - x) * f < 1.5 * sc else 0.4)
    s.stroke(s.polyline(T([(-2.8, -81.2), (0.6, -69), (2.8, -81.2)]), over=0.2, wob=0.2), 0.7, 0.8)
    if belt:
        a, b = T([(-10.6, -59), (10.4, -59)])
        s.stroke(s.line(*a, *b, over=0, wob=0.2), 1.3, 0.85)
        s.shape(T([(1, -61), (4.6, -61), (4.6, -57.2), (1, -57.2)]), w=0.7, o=0.85, double=False)
    else:
        for by in (-65, -57):
            bx, byy = T([(1.8, by)])[0]
            s.raw(f'<circle cx="{bx:.1f}" cy="{byy:.1f}" r="{0.9 * sc + 0.3:.1f}" fill="{INK}" fill-opacity=".7" stroke="none"/>')

    # front arm, with whatever it carries
    if carry == "case":
        case = part([(5.5, -44), (21, -44), (21, -31.5), (5.5, -31.5)])
        s.hatch(case, angle=-30 * f, gap=1.6, o=0.45)
        s.stroke(s.smooth(T([(10.5, -44), (11, -46.8), (14, -46.8), (14.5, -44)]), wob=0.1), 0.8, 0.85)
        arm(1, (12.4, -46.5), elbow=(11.8, -61))
    elif carry == "stick":
        if skates:
            s.stroke(s.line(*T([(-19, -94)])[0], *T([(-19.5, -86)])[0], over=0, wob=0.2), 0.6, 0.7)
            boot = part([(-23, -86), (-16, -86), (-15.5, -82), (-12.5, -81), (-12.5, -79), (-23.5, -79)], w=0.7)
            s.hatch(boot, angle=70 * f, gap=1.2, o=0.4)
            a, b = T([(-24.5, -77.4), (-11.5, -77.4)])
            s.stroke(s.line(*a, *b, over=0, wob=0.1), 0.9, 0.85)
        part(limb_poly([(9, -62), (-27, -105)], 2.2, 2.0))
        blade = part(limb_poly([(-27, -105), (-37, -101.4)], 3.6, 3.2))
        s.hatch(blade, angle=0, gap=1.0, o=0.6)
        arm(1, (5.5, -66.5), elbow=(12.2, -62))
    elif carry == "torch":
        arm(1, (22, -71.5), elbow=(16, -67.5))
        lamp = part(limb_poly([(21, -72.5), (28.5, -74)], 3.2, 3.8))
        s.hatch(lamp, angle=60, gap=1.0, o=0.6)
        src = T([(29, -74)])[0]
        rays = "".join(s.line(src[0], src[1], *T([(110, -74 + d)])[0], over=0, wob=0.4) for d in (-16, -8, 0, 8, 16))
        s.stroke(rays, 0.6, 0.28)
    elif carry == "pocket":
        arm(1, (7.2, -52), elbow=(12.4, -63), show_hand=False)
    else:
        arm(1, (10.4 - swing * 1.4, -47.5))

    # head and hat
    part([(-1.9, -84), (2.1, -84), (2.1, -79.5), (-1.9, -79.5)], w=0.7)
    cx, cy = 0.9, -88.2
    head = T(ellipse_pts(cx, cy, 5.3, 6.5, 18))
    s.shape(head, w=0.85, o=0.9, double=False)
    hx = T([(cx, cy)])[0][0]
    top = ground + (cy - 3.2) * sc
    s.hatch(head, angle=70 * f, gap=1.2, o=0.55,
            keep=lambda px, py: 1.0 if ((px - hx) * f < -1.2 * sc or py < top) else 0.0)
    s.stroke(s.polyline(T([(cx + 5.1, cy - 0.6), (cx + 6.6, cy + 1.3), (cx + 5.0, cy + 2.0)]), over=0, wob=0.1), 0.6, 0.8)
    if hat == "fedora":
        crown = part([(cx - 4.8, cy - 4.6), (cx - 4.2, cy - 10.6), (cx - 1, cy - 12.2), (cx + 3, cy - 11.6),
                      (cx + 5.8, cy - 10.2), (cx + 6.1, cy - 4.6)])
        s.hatch(crown, angle=-60 * f, gap=1.3, o=0.45 + tone * 0.2)
        s.hatch(T([(cx - 4.7, cy - 4.6), (cx + 6.1, cy - 4.6), (cx + 6.0, cy - 6.8), (cx - 4.6, cy - 6.8)]),
                angle=0, gap=0.9, o=0.75)
        s.shape(T(ellipse_pts(cx + 0.6, cy - 4.4, 9.4, 1.7, 18)), w=0.8, o=0.9, double=False)
    elif hat == "cap":
        cap = part([(cx - 5.4, cy - 2.4), (cx - 5.2, cy - 6.6), (cx - 1.5, cy - 9.2), (cx + 4, cy - 8.4),
                    (cx + 6.4, cy - 5.6), (cx + 10.2, cy - 4.4), (cx + 9.8, cy - 3.2), (cx + 5.6, cy - 3.6)])
        s.hatch(cap, angle=-50 * f, gap=1.3, o=0.5)
    elif hat == "beret":
        beret = part(ellipse_pts(cx - 0.6, cy - 5.6, 6.6, 2.6, 16))
        s.hatch(beret, angle=-50 * f, gap=1.1, o=0.6)
        s.stroke(s.line(*T([(cx - 0.6, cy - 8.2)])[0], *T([(cx - 0.2, cy - 9.6)])[0], over=0, wob=0.1), 0.8, 0.85)


# Charlie Scudder and two Psi Upsilon brothers, walking back from the rink (Dartmouth green sweater on the right)
AWAKENING_PEOPLE = [
    dict(x=905, ground=816, h=118, hat="cap", hem=-48, stride=16, carry="stick", tone=0.45, coat="#8A6A4F", hatc="#6E5A48"),
    dict(x=992, ground=819, h=124, hat="fedora", hem=-37, stride=14, carry="pocket", tone=0.62, coat="#5C6068", hatc="#4A4D55"),
    dict(x=1082, ground=815, h=116, hat=None, hem=-50, stride=17, carry="stick", skates=False, tone=0.3, coat="#2F6B4F"),
]

# Charlie (suitcase) and the SOE officer walk out to the Lysander; a reception agent signals with a torch
RESCUE_PEOPLE = [
    dict(x=1244, ground=816, h=134, facing=-1, hat="fedora", hem=-35, stride=18, belt=True, tone=0.55, coat="#A08F6A", hatc="#6B604C"),
    dict(x=1150, ground=819, h=128, facing=-1, hat="cap", hem=-44, stride=18, carry="case", tone=0.42, coat="#4A5672", hatc="#4A4A50"),
    dict(x=1512, ground=815, h=126, facing=-1, hat="beret", hem=-40, stride=4, carry="torch", tone=0.6, coat="#5E5A55", hatc="#3E3C3A"),
]


# =====================================================================
#  Awakening — Hanover, New Hampshire, 1939
# =====================================================================

def college_hall(s, x0, x1, ground):
    cornice = ground - 292
    roof_top = cornice - 40
    bays = 11
    bw = (x1 - x0) / bays
    mid = (x0 + x1) / 2
    for cx in (x0 + 70, x1 - 70):
        s.chimney(cx - 14, roof_top - 36, 28, 44)
    # cupola, drawn first so the pediment sits in front of its base
    base = box(mid - 34, roof_top - 74, 68, 84)
    s.shape(base)
    s.siding(base, gap=6, o=0.3)
    s.hatch(box(mid + 12, roof_top - 74, 22, 84), angle=90, gap=2.4, o=0.32)
    s.shape(box(mid - 41, roof_top - 81, 82, 8))
    bel = box(mid - 27, roof_top - 142, 54, 61)
    s.shape(bel)
    s.hatch(box(mid + 8, roof_top - 142, 19, 61), angle=90, gap=2.4, o=0.3)
    s.arch_window(mid - 12, roof_top - 136, 24, 50, glass=0.85)
    s.stroke("".join(s.line(px, roof_top - 142, px, roof_top - 81, over=0) for px in (mid - 24, mid - 20, mid + 20, mid + 24)), 0.6, 0.6)
    s.shape(box(mid - 34, roof_top - 150, 68, 8))
    dome = ellipse_pts(mid, roof_top - 150, 28, 32, 20, math.pi, TAU)
    s.shape(dome)
    s.hatch(dome, angle=-58, gap=2.3, o=0.5, keep=lambda px, py: max(0.08, (px - mid + 8) / 28))
    s.raw(f'<circle cx="{mid:.1f}" cy="{roof_top - 185:.1f}" r="4" fill="{PAPER}" stroke-width="1.3" stroke-opacity=".85"/>')
    s.stroke(s.line(mid, roof_top - 189, mid, roof_top - 204, over=0), 1.1, 0.85)
    vy = roof_top - 198
    s.stroke(s.line(mid - 20, vy, mid + 22, vy, over=0) + s.polyline([(mid - 26, vy - 5), (mid - 20, vy), (mid - 26, vy + 5)], over=0)
             + s.polyline([(mid + 16, vy - 5), (mid + 24, vy), (mid + 16, vy + 5)], over=0), 0.9, 0.85)
    roof = [(x0 - 14, cornice), (x0 + 8, roof_top), (x1 - 8, roof_top), (x1 + 14, cornice)]
    s.shape(roof)
    s.shingles(roof, row=6.5, o=0.42, cell=(7, 12), dark=0.06)
    wall = box(x0, cornice, x1 - x0, ground - cornice)
    s.shape(wall)
    s.siding(wall, gap=6.5, o=0.2)
    band = box(x0 - 9, cornice - 2, x1 - x0 + 18, 13)
    s.shape(band)
    s.stroke("".join(f"M{px:.1f} {cornice + 6:.1f}v4" for px in range(int(x0 - 6), int(x1 + 8), 6)), 0.6, 0.6)
    s.eave_shadow(x0, x1, cornice + 11, depth=12)
    px0, px1 = x0 + 4 * bw, x0 + 7 * bw
    for px in (x0, x1 - 10, px0 - 5, px1 - 5):
        s.shape(box(px, cornice + 11, 10, ground - cornice - 21), w=0.8, o=0.75, double=False)
    s.hatch(box(px1 + 5, cornice + 11, 6, ground - cornice - 21), angle=90, gap=2, o=0.45)
    ped = [(px0 - 12, cornice - 2), (mid, cornice - 70), (px1 + 12, cornice - 2)]
    s.shape(ped)
    s.siding(ped, gap=6, o=0.25)
    s.hatch([(px0 - 4, cornice - 2), (mid, cornice - 62), (px1 + 4, cornice - 2), (px1 - 6, cornice - 2), (mid, cornice - 54), (px0 + 6, cornice - 2)],
            angle=70, gap=2.2, o=0.45)
    ocu = ellipse_pts(mid, cornice - 26, 12, 12, 16)
    s.shape(ocu, double=False)
    s.hatch(ocu, angle=62, gap=1.9, o=0.65)
    rows = [(cornice + 30, 54), (cornice + 114, 62), (cornice + 206, 66)]
    for r, (wy, wh) in enumerate(rows):
        for b in range(bays):
            cx = x0 + bw * (b + 0.5)
            if r == 2 and b == 5:
                continue
            s.window(cx - 17, wy, 34, wh, cols=3, rows=4)
    s.door(mid - 22, ground - 92, 44, 82, fan=True)
    found = box(x0 - 4, ground - 10, x1 - x0 + 8, 10)
    s.shape(found)
    s.stones(found, row=(9, 11), size=(22, 50), o=0.45, shade=0.15)
    for k in range(3):
        s.shape(box(mid - 36 - k * 7, ground - 10 + k * 4, 72 + k * 14, 5), w=0.9, o=0.85, double=False)
    s.cast_shadow(x1, x1 + 130, ground, depth=16, lean=64, o=0.4)


def greek(s, cx, cy, h=10):
    """Small Ψ and Υ, as on a fraternity portico."""
    a = h / 2
    d = s.line(cx - 9, cy - a, cx - 9, cy + a, over=0)
    d += f"M{cx - 14:.1f} {cy - a:.1f}Q{cx - 14:.1f} {cy + 1:.1f} {cx - 9:.1f} {cy + 1:.1f}Q{cx - 4:.1f} {cy + 1:.1f} {cx - 4:.1f} {cy - a:.1f}"
    d += s.line(cx + 4, cy - a, cx + 9, cy, over=0) + s.line(cx + 14, cy - a, cx + 9, cy, over=0) + s.line(cx + 9, cy, cx + 9, cy + a, over=0)
    s.stroke(d, 0.9, 0.85)


def frat_house(s, x0, x1, ground):
    eave = ground - 212
    roof_top = eave - 72
    mid = (x0 + x1) / 2
    for cx in (x0 + 26, x1 - 54):
        s.chimney(cx, roof_top - 42, 28, 60)
    roof = [(x0 - 14, eave), (x0 + 34, roof_top), (x1 - 34, roof_top), (x1 + 14, eave)]
    s.shape(roof)
    s.shingles(roof, row=8, o=0.55)
    for cx in (mid - 118, mid, mid + 118):
        db = eave - 8
        body = box(cx - 20, db - 36, 40, 36)
        s.shape(body)
        s.window(cx - 11, db - 31, 22, 26, cols=2, rows=2, sash=False, sill=False, lintel=False)
        gable = [(cx - 26, db - 35), (cx, db - 56), (cx + 26, db - 35)]
        s.shape(gable)
        s.shingles(gable, row=6, o=0.5)
    wall = box(x0, eave, x1 - x0, ground - eave)
    s.shape(wall)
    s.bricks(wall, row=6.5, brick=17, o=0.34)
    s.eave_shadow(x0, x1, eave, depth=13)
    cols = [x0 + 44, x0 + 118, x1 - 152, x1 - 78]
    for cx in cols:
        s.window(cx, eave + 28, 34, 58, cols=2, rows=3, shutters=True, shutter_dark=0.8)
        s.window(cx, eave + 114, 34, 66, cols=2, rows=3, shutters=True, shutter_dark=0.8)
    s.window(mid - 17, eave + 28, 34, 58, cols=2, rows=3, shutters=True, shutter_dark=0.8)
    s.door(mid - 19, ground - 94, 38, 86)
    bal = box(mid - 70, ground - 142, 140, 20)
    s.shape(bal)
    s.stroke("".join(s.line(bx, ground - 139, bx, ground - 124, over=0, wob=0.2) for bx in range(int(mid - 66), int(mid + 68), 7)), 0.6, 0.65)
    ent = box(mid - 74, ground - 122, 148, 20)
    s.shape(ent)
    greek(s, mid, ground - 112, 10)
    s.eave_shadow(mid - 74, mid + 74, ground - 102, depth=8)
    for cx in (mid - 58, mid - 24, mid + 16, mid + 50):
        c = box(cx, ground - 102, 9, 94)
        s.shape(c, w=1.0, o=0.85, double=False)
        s.hatch(box(cx + 5, ground - 102, 4, 94), angle=90, gap=1.6, o=0.45)
    for k in range(3):
        s.shape(box(mid - 60 - k * 6, ground - 8 + k * 3, 120 + k * 12, 4), w=0.9, o=0.85, double=False)
    s.cast_shadow(x1, x1 + 90, ground, depth=14, lean=46, o=0.4)


def sedan(s, x, g, sc=0.85):
    def T(pts):
        return transform(pts, x, g, sc)
    body = T([(0, -17), (3, -24), (9, -27), (12, -50), (20, -55), (80, -58), (92, -84), (104, -89), (150, -90), (168, -84),
              (198, -62), (214, -40), (222, -26), (220, -17)])
    s.fill(polyd(body))
    s.stroke(s.smooth(body + [body[0]], wob=0.3), 1.2, 0.9)
    s.crosshatch(body, gap=2.6, o=0.42, angles=(30, 120))
    for wp in ([(96, -79), (126, -83), (126, -61), (90, -61)], [(132, -83), (156, -84), (178, -62), (132, -61)]):
        win = T(wp)
        s.shape(win, w=0.9, o=0.85, double=False)
        s.hatch(win, angle=60, gap=2.4, o=0.4)
    s.stroke(s.line(*T([(129, -86)])[0], *T([(129, -20)])[0], over=0), 0.8, 0.7)
    for fp in ([(10, -17), (16, -34), (32, -46), (56, -48), (78, -40), (92, -22), (96, -17)],
               [(140, -17), (150, -36), (168, -46), (192, -46), (208, -34), (216, -18)]):
        fend = T(fp)
        s.fill(polyd(fend))
        s.stroke(s.smooth(fend, wob=0.3), 1.2, 0.9)
        s.crosshatch(fend, gap=2.2, o=0.5, angles=(25, 115))
    s.stroke(s.line(*T([(92, -15)])[0], *T([(142, -15)])[0], over=0), 1.6, 0.85)
    for wx in (52, 178):
        cx, cy = T([(wx, -16)])[0]
        tire = ellipse_pts(cx, cy, 17 * sc, 17 * sc, 22)
        s.shape(tire, w=1.1, o=0.9, double=False)
        s.crosshatch(tire, gap=1.9, o=0.6)
        hub = ellipse_pts(cx, cy, 8 * sc, 8 * sc, 14)
        s.shape(hub, w=0.9, o=0.85, double=False)
    lamp = ellipse_pts(*T([(24, -50)])[0], 7 * sc, 6 * sc, 12)
    s.shape(lamp, w=0.9, o=0.9, double=False)
    s.stroke(s.line(*T([(8, -27)])[0], *T([(8, -50)])[0], over=0), 0.8, 0.8)
    s.cast_shadow(x, x + 222 * sc, g, depth=9, lean=24, o=0.45)


def lamppost(s, x, g, h=132):
    s.shape(box(x - 3, g - h, 6, h), w=1, o=0.85, double=False)
    s.hatch(box(x, g - h, 3, h), angle=90, gap=1.5, o=0.5)
    s.shape(box(x - 7, g - 16, 14, 16), w=1, o=0.85, double=False)
    lan = [(x - 11, g - h - 28), (x + 11, g - h - 28), (x + 7, g - h), (x - 7, g - h)]
    s.shape(lan, w=1, o=0.85, double=False)
    s.hatch(lan, angle=62, gap=2.4, o=0.3)
    s.shape([(x - 14, g - h - 28), (x, g - h - 42), (x + 14, g - h - 28)], w=1, o=0.85, double=False)
    s.stroke(s.line(x, g - h - 42, x, g - h - 50, over=0), 1, 0.85)


def picket_fence(s, x0, x1, ground, h=42, step=14):
    d, rails = [], []
    for px in range(int(x0), int(x1), step):
        y = ground + s.j(1.5)
        pk = [(px, y), (px, y - h + 6), (px + 4, y - h), (px + 8, y - h + 6), (px + 8, y)]
        s.fill(polyd(pk))
        d.append(s.polyline(pk, over=0.4))
        s.hatch(box(px + 5, y - h + 6, 3, h - 6), angle=90, gap=1.4, o=0.4)
    for ry in (h * 0.3, h * 0.72):
        rails.append(s.line(x0 - 4, ground - ry, x1, ground - ry + s.j(2), bow=3))
    s.stroke("".join(rails), 1.0, 0.7)
    s.stroke("".join(d), 0.95, 0.85)


def bench(s, x, g, w=120):
    for k in range(3):
        s.shape(box(x, g - 46 - k * 9, w, 5), w=0.9, o=0.85, double=False)
    s.shape(box(x - 4, g - 22, w + 8, 6), w=0.9, o=0.85, double=False)
    for lx in (x + 8, x + w - 14):
        s.stroke(s.line(lx, g - 64, lx + 2, g, over=0) + s.line(lx + 4, g - 64, lx + 6, g, over=0), 1.2, 0.85)
    s.cast_shadow(x, x + w, g, depth=7, lean=18, o=0.4)


def leaves(s, x0, x1, y, n, depth=40):
    d = []
    for _ in range(n):
        lx, ly = s.u(x0, x1), y + s.u(0, depth)
        a = s.u(0, TAU)
        ln = s.u(4, 7)
        ex, ey = lx + math.cos(a) * ln, ly + math.sin(a) * ln
        nx, ny = -math.sin(a) * 2.2, math.cos(a) * 2.2
        d.append(f"M{lx:.1f} {ly:.1f}Q{(lx + ex) / 2 + nx:.1f} {(ly + ey) / 2 + ny:.1f} {ex:.1f} {ey:.1f}Q{(lx + ex) / 2 - nx:.1f} {(ly + ey) / 2 - ny:.1f} {lx:.1f} {ly:.1f}")
    s.stroke("".join(d), 0.6, 0.6)


def awakening():
    far, mid, near = Sketch(201), Sketch(202), Sketch(203)

    # far: the New Hampshire hills, a white steeple, trees behind the Green
    hill = [(0, 640), (300, 600), (620, 622), (900, 590), (1250, 612), (1600, 584), (1950, 606), (2250, 590), (2400, 610)]
    far.hills(0, 2400, [y for _, y in hill], o=0.55)
    marks = []
    x = 0.0
    while x < 2400:
        b = lerp_y(hill, x)
        if far.chance(0.6):
            hgt = far.u(10, 22)
            marks.append(far.polyline([(x, b + 2), (x + 4, b - hgt), (x + 8, b + 2)], over=0.3))
        else:
            marks.append(f"M{x:.1f} {b + 2:.1f}q5 {-far.u(8, 14):.1f} 10 0")
        x += far.u(6, 13)
    far.stroke("".join(marks), 0.8, 0.6)
    far.hatch([(0, 660)] + hill + [(2400, 660)], angle=84, gap=4, o=0.22)
    far.shape(box(556, 560, 24, 66), w=0.9, o=0.7)
    far.shape(box(558, 528, 20, 32), w=0.9, o=0.7)
    far.shape([(556, 528), (568, 462), (580, 528)], w=0.9, o=0.7)
    far.shape(box(580, 596, 64, 30), w=0.9, o=0.7)
    far.shape([(576, 596), (612, 576), (648, 596)], w=0.9, o=0.7)
    far.deciduous(760, 752, 400, 280)
    far.deciduous(1520, 752, 420, 290)
    far.conifer(1990, 756, 360, 100)
    far.deciduous(2170, 756, 380, 260)
    far.conifer(2350, 758, 330, 92)

    # mid: an elm on the Green, the college hall, a fraternity house and a sedan
    mid.ground(0, 2400, 760, 40, o=0.42)
    mid.elm(290, 762, 560, 500)
    lamppost(mid, 610, 762)
    college_hall(mid, 690, 1560, 760)
    frat_house(mid, 1760, 2170, 766)
    mid.elm(1640, 768, 430, 300)
    sedan(mid, 1720, 778, sc=0.95)
    mid.grass(0, 2400, 756, 70, h=11)

    # near: picket fence, a bench, autumn leaves
    near.ground(0, 2400, 808, 70, o=0.38, pebbles=0.03)
    picket_fence(near, 30, 640, 812)
    bench(near, 1330, 812, 130)
    for p in sorted(AWAKENING_PEOPLE, key=lambda q: q["ground"]):
        figure(near, **{k: v for k, v in p.items() if k not in ("coat", "hatc")})
    near.grass(0, 2400, 806, 120, h=22, depth=50, o=0.65)
    leaves(near, 0, 2400, 806, 160, depth=60)
    near.shrub(2280, 824, 110, 46)
    return far, mid, near


# =====================================================================
#  Rescue — occupied France, 1942
# =====================================================================

def farmhouse(s, x0, ground):
    hx1 = x0 + 310
    bx1 = hx1 + 230
    # barn first; the house overlaps its left edge
    beave = ground - 134
    broof = beave - 52
    broofp = [(hx1 - 10, beave), (hx1 - 10, broof), (bx1 + 2, broof), (bx1 + 16, beave)]
    s.shape(broofp)
    s.tiles(broofp, col=9, row=17, o=0.6)
    bwall = box(hx1, beave, bx1 - hx1, ground - beave)
    s.shape(bwall)
    s.stones(bwall, row=(10, 16), size=(16, 36), o=0.45, shade=0.25)
    s.eave_shadow(hx1, bx1, beave, depth=12)
    ax0, aw = hx1 + 60, 104
    arch = [(ax0, ground), (ax0, ground - 70)] + ellipse_pts(ax0 + aw / 2, ground - 70, aw / 2, 34, 16, math.pi, TAU) + [(ax0 + aw, ground - 70), (ax0 + aw, ground)]
    s.shape(arch)
    s.hatch(arch, angle=90, gap=aw / 7, var=0.05, o=0.55, broken=False)
    s.crosshatch(arch, gap=2.6, o=0.4)
    s.shape(box(hx1 + 186, beave + 18, 26, 24), w=0.9, o=0.85, double=False)
    s.hatch(box(hx1 + 186, beave + 18, 26, 24), angle=62, gap=2, o=0.7)
    wheel = ellipse_pts(bx1 - 6, ground - 24, 24, 24, 24)
    s.shape(wheel, w=1.1, o=0.85, double=False)
    s.stroke("".join(s.line(bx1 - 6, ground - 24, bx1 - 6 + math.cos(a) * 22, ground - 24 + math.sin(a) * 22, over=0)
                     for a in [k * TAU / 10 for k in range(10)]), 0.8, 0.75)
    # house
    eave = ground - 190
    roof_top = eave - 76
    s.chimney(hx1 - 72, roof_top - 34, 32, 50)
    roof = [(x0 - 18, eave), (x0 - 4, roof_top), (hx1 + 4, roof_top), (hx1 + 18, eave)]
    s.shape(roof)
    s.tiles(roof, col=9, row=18, o=0.6)
    wall = box(x0, eave, hx1 - x0, ground - eave)
    s.shape(wall)
    s.stones(wall, row=(11, 17), size=(16, 38), o=0.45, shade=0.25)
    s.eave_shadow(x0, hx1, eave, depth=14)
    for wx in (x0 + 52, x0 + 222):
        s.window(wx, eave + 28, 34, 48, cols=2, rows=3, shutters=True, sash=False, shutter_dark=0.5)
    s.window(x0 + 222, eave + 108, 34, 52, cols=2, rows=3, shutters=True, sash=False, shutter_dark=0.5)
    s.door(x0 + 112, ground - 92, 44, 92, planks=True, dark=0.35)
    s.shape(box(x0 + 104, ground - 100, 60, 8), w=0.9, o=0.85, double=False)
    s.cast_shadow(bx1, bx1 + 90, ground, depth=14, lean=44, o=0.4)
    return bx1


def lysander(s, ox, ground, sc=2.15):
    """Westland Lysander, side view, nose left."""
    oy = ground - 83.5 * sc

    def T(pts):
        return transform(pts, ox, oy, sc)

    def P(segs):
        return T(path_pts(segs, 8))

    # propeller disc
    s.stroke(s.smooth(T(ellipse_pts(1, 40, 3, 30, 14)), wob=0.3, closed=True), 0.5, 0.28)
    fus = P([("M", (6, 34)), ("C", (6, 28), (12, 26), (20, 25)), ("L", (46, 24)), ("L", (58, 13)), ("L", (128, 13)),
             ("L", (138, 18)), ("C", (170, 22), (205, 30), (236, 33)), ("L", (244, 33)), ("L", (250, 10)),
             ("C", (252, 3), (262, 3), (264, 10)), ("L", (267, 38)), ("L", (262, 44)), ("L", (236, 42)),
             ("C", (200, 46), (150, 52), (110, 56)), ("C", (80, 58), (40, 58), (20, 54)), ("C", (10, 52), (6, 46), (6, 40))])
    tank = T(ellipse_pts(124, 59, 34, 5, 20))
    s.shape(tank, w=1, o=0.85, double=False)
    s.crosshatch(tank, gap=2.2, o=0.5)
    s.shape(fus, w=1.3)
    s.crosshatch(fus, gap=2.5, o=0.5, angles=(32, 122))
    s.hatch(fus, angle=0, gap=2.4, o=0.35, keep=lambda px, py: 1 if py > oy + 44 * sc else 0)
    canopy = P([("M", (52, 24)), ("L", (61, 15)), ("L", (126, 15)), ("L", (134, 20)), ("L", (130, 24))])
    s.shape(canopy, w=1, o=0.9, double=False)
    s.hatch(canopy, angle=64, gap=3.2, o=0.3)
    hc = T([(70, 18.6)])[0]
    ph = ellipse_pts(hc[0], hc[1], 3.4 * sc, 4.0 * sc, 16)
    s.shape(ph, w=0.85, o=0.85, double=False)
    s.hatch(ph, angle=60, gap=1.3, o=0.6, keep=lambda px, py: 1 if (py < hc[1] - 0.5 * sc or px > hc[0] + 0.8 * sc) else 0)
    s.hatch(canopy, angle=64, gap=3.2, o=0.16)
    for mx in (76, 96, 114):
        a, b = T([(mx, 15), (mx, 24)])
        s.stroke(s.line(*a, *b, over=0), 1.4, 0.85)
    tail = P([("M", (220, 34)), ("L", (262, 31)), ("L", (262, 35)), ("L", (222, 38))])
    s.shape(tail, w=1, o=0.9, double=False)
    s.crosshatch(tail, gap=2, o=0.6)
    wing = P([("M", (46, 10)), ("C", (58, 2), (112, 3), (140, 7)), ("L", (140, 13)), ("C", (110, 15), (70, 15), (46, 15))])
    s.shape(wing, w=1.2, o=0.9)
    s.hatch(wing, angle=0, gap=1.8, o=0.6)
    strut = T([(99, 13), (102, 13), (78, 64), (75, 64)])
    s.shape(strut, w=1, o=0.9, double=False)
    s.hatch(strut, angle=-60, gap=1.6, o=0.6)
    leg = T([(66, 55), (80, 55), (80, 70), (70, 70)])
    s.shape(leg, w=1, o=0.9, double=False)
    s.crosshatch(leg, gap=1.8, o=0.6)
    spat = T(ellipse_pts(74, 76, 17, 7.5, 22))
    s.shape(spat, w=1.1, o=0.9, double=False)
    s.crosshatch(spat, gap=2, o=0.55)
    a, b = T([(250, 42), (253, 48)])
    s.stroke(s.line(*a, *b, over=0), 1.2, 0.85)
    tw = T(ellipse_pts(253, 49, 3, 3, 10))
    s.shape(tw, w=0.9, o=0.85, double=False)
    ring = T(ellipse_pts(188, 37, 7, 7, 16))
    s.shape(ring, w=1, o=0.85, double=False)
    s.shape(T(ellipse_pts(188, 37, 3, 3, 10)), w=0.9, o=0.85, double=False)
    a, b = T([(31, 27), (31, 54)])
    s.stroke(s.line(*a, *b, over=0), 0.9, 0.6)
    # the fixed ladder to the rear cockpit
    top_l, foot_l = T([(116, 24)])[0], (ox + 104 * sc, ground)
    for off in (0, 9):
        s.stroke(s.line(top_l[0] + off, top_l[1], foot_l[0] + off, foot_l[1], over=0), 1.1, 0.85)
    for k in range(1, 9):
        t = k / 9
        lx = top_l[0] + (foot_l[0] - top_l[0]) * t
        ly = top_l[1] + (foot_l[1] - top_l[1]) * t
        s.stroke(s.line(lx, ly, lx + 9, ly, over=0), 0.9, 0.8)
    s.cast_shadow(ox + 20 * sc, ox + 250 * sc, ground, depth=14, lean=50, o=0.45)


def bicycle(s, x, g):
    r = 25
    for cx in (x, x + 66):
        wheel = ellipse_pts(cx, g - r, r, r, 26)
        s.stroke(s.smooth(wheel, wob=0.3, closed=True), 1.1, 0.85)
        s.stroke(s.smooth(ellipse_pts(cx, g - r, r - 3, r - 3, 22), wob=0.3, closed=True), 0.6, 0.55)
    bb = (x + 30, g - r)
    seat = (x + 24, g - r - 38)
    head = (x + 58, g - r - 40)
    d = s.line(x, g - r, *bb) + s.line(*bb, *seat) + s.line(x, g - r, *seat) + s.line(*seat, *head)
    d += s.line(*bb, *head) + s.line(*head, x + 66, g - r) + s.line(head[0], head[1], head[0] - 4, head[1] - 10)
    d += s.line(head[0] - 12, head[1] - 12, head[0] + 4, head[1] - 10)
    s.stroke(d, 1.3, 0.85)
    s.shape(box(seat[0] - 8, seat[1] - 4, 16, 4), w=0.9, o=0.9, double=False)


def stone_wall(s, x0, x1, top, ground):
    poly = [(x0, ground), (x0, top + s.j(3))]
    x = x0
    while x < x1:
        x += s.u(40, 90)
        poly.append((min(x, x1), top + s.j(4)))
    poly.append((x1, ground))
    s.shape(poly, w=1.1)
    s.stones(poly, row=(9, 14), size=(14, 34), o=0.55, shade=0.3)
    s.hatch(poly, angle=-55, gap=2.4, o=0.3, keep=lambda px, py: max(0.0, (py - top) / (ground - top) - 0.35))


def poppies(s, x0, x1, y, n, depth=40):
    for _ in range(n):
        px, py = s.u(x0, x1), y + s.u(0, depth)
        r = s.u(2.6, 4.2)
        s.spots = getattr(s, "spots", []) + [(px, py, r)]
        s.stroke(s.line(px, py, px + s.j(3), py + s.u(10, 20), over=0), 0.6, 0.6)
        s.raw(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{PAPER}" stroke-width="1.1" stroke-opacity=".8"/>')
        s.raw(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r * 0.35:.1f}" fill="{INK}" fill-opacity=".7" stroke="none"/>')


def rescue():
    far, mid, near = Sketch(301), Sketch(302), Sketch(303)

    # far: the moon, low hills and hedgerows, a village with its church
    mx, my, mr = 1660, 300, 30
    moon = ellipse_pts(mx, my, mr, mr, 30)
    far.stroke(far.smooth(moon, wob=0.3, closed=True), 1.0, 0.8)
    far.hatch(moon, angle=60, gap=2.2, o=0.55, keep=lambda px, py: 0 if (px - mx - 13) ** 2 + (py - my + 4) ** 2 < (mr * 0.92) ** 2 else 1)
    for wx, wy, wl in ((mx - 170, my + 42, 150), (mx - 60, my + 54, 190), (mx + 60, my - 50, 120)):
        far.stroke(far.smooth([(wx, wy), (wx + wl * 0.4, wy - 4), (wx + wl, wy + 1)], wob=1), 0.7, 0.35)
    hill = [(0, 640), (360, 612), (760, 630), (1150, 600), (1500, 622), (1880, 596), (2200, 612), (2400, 600)]
    far.hills(0, 2400, [y for _, y in hill], o=0.5)
    for hy in (648, 668):
        far.treeline(0, 2400, hy, 10, conifer=0.0, o=0.55)
    for px in range(1240, 1560, 26):
        far.column_tree(px, lerp_y(hill, px) + 24, 70 - (px - 1240) * 0.08, 14)
    for hx in (1920, 1966, 2040, 2100, 2150):
        b = lerp_y(hill, hx) + 20
        far.shape(box(hx, b - 18, 34, 18), w=0.8, o=0.75, double=False)
        far.shape([(hx - 4, b - 18), (hx + 17, b - 30), (hx + 38, b - 18)], w=0.8, o=0.75, double=False)
    cx = 2006
    b = lerp_y(hill, cx) + 20
    far.shape(box(cx, b - 70, 22, 70), w=0.8, o=0.75)
    far.shape([(cx - 2, b - 70), (cx + 11, b - 132), (cx + 24, b - 70)], w=0.8, o=0.75)
    far.deciduous(150, 742, 420, 300)
    far.deciduous(560, 740, 380, 280)
    far.deciduous(2300, 750, 400, 280)

    # mid: the farm, poplars, the Lysander waiting in the field, a wall and a bicycle
    mid.ground(0, 2400, 758, 42, o=0.42)
    bx1 = farmhouse(mid, 110, 758)
    for px, h in ((bx1 + 70, 390), (bx1 + 118, 350)):
        mid.column_tree(px, 760, h, 50)
    lysander(mid, 860, 772, sc=2.15)
    for px, h in ((1560, 420), (1612, 380), (1660, 340)):
        mid.column_tree(px, 760, h, 52)
    stone_wall(mid, 1720, 2400, 712, 764)
    bicycle(mid, 1880, 764)
    mid.deciduous(2250, 712, 380, 280, shadow=False)
    mid.grass(0, 2400, 756, 80, h=13)

    # near: field grass and poppies, a low wall
    near.ground(0, 2400, 806, 70, o=0.38, pebbles=0.02)
    stone_wall(near, -20, 360, 778, 828)
    for p in sorted(RESCUE_PEOPLE, key=lambda q: q["ground"]):
        figure(near, **{k: v for k, v in p.items() if k not in ("coat", "hatc")})
    near.grass(0, 2400, 804, 150, h=34, depth=50, o=0.65, spread=30)
    poppies(near, 600, 2400, 800, 46, depth=40)
    return far, mid, near


SCENES = {"home": home, "awakening": awakening, "rescue": rescue}

# =====================================================================
#  Watercolor
# =====================================================================

def figure_wash(w, p):
    """Color for a figure: coat, hat, a touch of skin; the same body as figure()."""
    x, g, sc, f = p["x"], p["ground"], p["h"] / 100.0, p.get("facing", 1)
    hem, stride = p.get("hem", -40), p.get("stride", 9)

    def T(pts):
        return [(x + px * f * sc, g + py * sc) for px, py in pts]
    body = [(-2.8, -81.2), (-7.6, -79.4), (-10.6, -75), (-11, -63), (-12.4 - stride * 0.15, hem), (11.8, hem),
            (10.8, -63), (10.4, -75), (7.6, -79.4), (2.8, -81.2)]
    w.blob(T(body), p["coat"], 0.5, j=1.2, fine=True)
    w.blob(T([(-12, -76), (-14, -50), (-8, -48), (-8, -74)]), p["coat"], 0.45, j=1, fine=True)
    w.blob(T([(12, -76), (14, -50), (8, -48), (8, -74)]), p["coat"], 0.45, j=1, fine=True)
    w.blob(T([(-6, -44), (6.5, -44), (stride / 2 + 3, -2), (-stride / 2 - 3, -2)]), "#4E4E55", 0.35, j=1, fine=True)
    hx, hy = T([(1.4, -86.5)])[0]
    w.oval(hx, hy, 4.6 * sc, 5.2 * sc, "#E2B894", 0.4, j=0.4, fine=True)
    if p.get("hatc"):
        hx, hy = T([(1.2, -95.5)])[0]
        w.oval(hx, hy, 8 * sc, 3.6 * sc, p["hatc"], 0.5, j=0.5, fine=True)


def tree_wash(w, cx, cy, rx, ry, colors, o=0.42, dabs=7):
    """A crown: one loose base wash and a few overlapping dabs, darker below."""
    w.oval(cx, cy + ry * 0.08, rx * 0.82, ry * 0.8, colors[0], o * 0.85, j=rx * 0.08)
    for _ in range(dabs):
        a = w.u(0, TAU)
        rr = w.u(0.2, 0.7)
        w.oval(cx + math.cos(a) * rx * rr, cy + math.sin(a) * ry * rr * 0.8 + ry * 0.15,
               rx * w.u(0.22, 0.38), ry * w.u(0.2, 0.34), w.r.choice(colors), o * w.u(0.6, 0.9))
    w.oval(cx + rx * 0.1, cy + ry * 0.45, rx * 0.62, ry * 0.3, colors[-1], o * 0.65)


def home_wash():
    far, mid, near = Wash(111), Wash(112), Wash(113)
    sky, sky_pale, teal, sea, deep = "#7FA3D4", "#A9C3E2", "#6FBBAA", "#3FA58A", "#4A64B0"
    sand, sand_pale, sage, leaf, dark_leaf = "#E0AE88", "#EBC9A8", "#9DB487", "#86A86E", "#5F8A5A"

    far.graded(150, 2250, 270, [600, 470], sky_pale, 0.1)
    far.streaks(150, 2250, 300, 560, [sky, sky_pale, sky], 9, width=(34, 80), o=(0.2, 0.36))
    far.streaks(200, 2200, 590, 640, [teal, sky_pale], 5, width=(16, 26), o=(0.14, 0.24))
    far.brush([(700, 645), (1100, 642), (1500, 646), (2060, 643)], 18, dark_leaf, 0.3)
    for cx, g, h, wd in ((150, 742, 440, 300), (600, 738, 390, 250), (1990, 748, 410, 280), (2360, 752, 430, 280)):
        tree_wash(far, cx, g - h * 0.62, wd * 0.5, h * 0.3, [leaf, dark_leaf, "#9DBA88"], 0.3)
    for cx, g, h, wd in ((700, 742, 300, 86), (2190, 752, 350, 96)):
        far.blob([(cx, g - h), (cx + wd * 0.6, g - 10), (cx - wd * 0.6, g - 10)], dark_leaf, 0.3, j=8)

    # the water, banded like the painting: green-blue horizon, white surf, a blue line, a green streak
    mid.brush([(680, 664), (1200, 661), (1740, 665)], 9, deep, 0.42)
    mid.brush([(690, 678), (1200, 682), (1740, 676)], 18, sea, 0.36)
    mid.brush([(700, 716), (1100, 712), (1460, 718), (1740, 714)], 26, teal, 0.3)
    mid.brush([(700, 756), (1200, 760), (1740, 754)], 8, deep, 0.38)
    mid.brush([(900, 772), (1150, 770)], 10, "#37B08A", 0.4)
    mid.brush([(700, 790), (1300, 794), (1740, 788)], 18, teal, 0.24)
    # the cottage: weathered cedar shingles, grey roof, a blue door
    mid.blob([(234, 626), (246, 542), (614, 542), (626, 626)], "#8E8F99", 0.36)
    mid.blob([(250, 626), (610, 626), (610, 748), (250, 748)], "#BBA58E", 0.34)
    mid.blob([(412, 656), (450, 656), (450, 748), (412, 748)], "#4E7FA0", 0.5, j=2)
    for cx, g, rx, ry in ((275, 742, 40, 22), (590, 742, 36, 20)):
        mid.oval(cx, g, rx, ry, leaf, 0.45)
    mid.oval(660, 630, 30, 125, dark_leaf, 0.45, j=6)
    # the lighthouse: warm white, a shadowed side, dark lantern, red dome, stone crib
    mid.blob([(1108, 688), (1252, 688), (1252, 728), (1108, 728)], "#9C968E", 0.36, j=3)
    mid.blob([(1182, 462), (1206, 462), (1218, 688), (1182, 688)], "#A7B4C6", 0.32, j=3)
    mid.blob([(1158, 388), (1202, 388), (1202, 436), (1158, 436)], "#5E6B6A", 0.45, j=2)
    mid.oval(1180, 378, 24, 13, "#B5544A", 0.5, j=2)
    # the catboat: cream sail, red waterline
    mid.blob([(1429, 546), (1500, 562), (1516, 708), (1429, 710)], "#EAD9B6", 0.42, j=4)
    mid.brush([(1404, 738), (1462, 741), (1522, 736)], 6, "#B5544A", 0.5)
    # the dock and the red boathouse, a green dory
    mid.brush([(1574, 736), (1730, 738), (1880, 735)], 11, "#A88C70", 0.42)
    mid.blob([(1860, 758), (1860, 608), (1980, 524), (2100, 608), (2100, 758)], "#B4614E", 0.38)
    mid.blob([(1916, 652), (2044, 652), (2044, 758), (1916, 758)], "#8C4A3E", 0.25)
    mid.blob([(2146, 734), (2268, 732), (2256, 762), (2160, 762)], "#4C8C7A", 0.5, j=3)
    tree_wash(mid, 2300, 760 - 470 * 0.62, 150, 135, [leaf, "#9DBA88", dark_leaf], 0.4)
    mid.brush([(0, 760), (350, 764), (690, 758)], 30, sage, 0.28)
    mid.brush([(1620, 772), (2000, 776), (2400, 770)], 26, sage, 0.26)

    # the dune: sand, pale patches, dune grass
    dune = [(-20, 802), (150, 786), (330, 780), (520, 792), (760, 808), (980, 832), (1120, 870)]
    near.blob(dune + [(1120, 900), (-20, 900)], sand, 0.42, j=6)
    for _ in range(9):
        near.oval(near.u(0, 1050), near.u(820, 880), near.u(60, 150), near.u(10, 22), sand_pale, 0.35)
    near.blob([(1100, 812), (2400, 806), (2400, 900), (1100, 900)], sand_pale, 0.34, j=6)
    near.brush([(10, 800), (300, 790), (620, 800), (960, 822)], 26, sage, 0.34)
    near.brush([(40, 812), (400, 806), (900, 826)], 14, "#C9B26A", 0.3)
    for cx, g, rx, ry in ((1960, 806, 66, 30), (2230, 814, 50, 24)):
        near.oval(cx, g, rx, ry, leaf, 0.45)
    return far, mid, near


def awakening_wash():
    far, mid, near = Wash(211), Wash(212), Wash(213)
    sky, sky_pale, cream, hills = "#9FB9D8", "#BFD0E4", "#EBD8AE", "#9AA3C8"
    gold, orange, russet, pine, lawn = "#ECBC45", "#E8934A", "#C8673E", "#4F6F5A", "#AAB66C"

    far.graded(150, 2250, 270, [580, 450], sky_pale, 0.1)
    far.streaks(150, 2250, 300, 540, [sky, sky_pale], 7, width=(30, 70), o=(0.18, 0.32))
    far.streaks(200, 2200, 560, 600, [cream], 4, width=(18, 30), o=(0.18, 0.26))
    hill = [(0, 640), (300, 600), (620, 622), (900, 590), (1250, 612), (1600, 584), (1950, 606), (2250, 590), (2400, 610)]
    far.blob(hill + [(2400, 664), (0, 664)], hills, 0.3, j=6)
    for cx, g, h, wd in ((760, 752, 400, 280), (1520, 752, 420, 290), (2170, 756, 380, 260)):
        tree_wash(far, cx, g - h * 0.62, wd * 0.5, h * 0.3, [gold, orange, russet], 0.32)
    for cx, g, h, wd in ((1990, 756, 360, 100), (2350, 758, 330, 92)):
        far.blob([(cx, g - h), (cx + wd * 0.6, g - 10), (cx - wd * 0.6, g - 10)], pine, 0.32, j=8)

    # the elm on the Green, golden
    tree_wash(mid, 290, 392, 250, 168, [gold, orange, gold, russet], 0.44, dabs=10)
    mid.blob([(276, 762), (304, 762), (300, 620), (280, 620)], "#7B6250", 0.35, j=3)
    mid.brush([(610, 636), (610, 760)], 6, "#3F5A4E", 0.45)
    # the college hall: white clapboard kept warm, slate roof, green door, verdigris dome, brick chimneys
    mid.blob([(676, 468), (698, 428), (1552, 428), (1574, 468)], "#8792A3", 0.4)
    mid.blob([(690, 470), (1560, 470), (1560, 760), (690, 760)], "#EADFC8", 0.22, j=4)
    mid.brush([(700, 484), (1550, 484)], 14, "#A8A6B4", 0.25)
    mid.blob([(1103, 668), (1147, 668), (1147, 752), (1103, 752)], "#3F6A55", 0.5, j=2)
    mid.oval(1125, 270, 28, 18, "#7FA89A", 0.45, j=2)
    for cx in (760, 1490):
        mid.blob([(cx - 14, 392), (cx + 14, 392), (cx + 14, 432), (cx - 14, 432)], "#B5644E", 0.45, j=2)
    tree_wash(mid, 1640, 768 - 430 * 0.66, 150, 129, [orange, gold, russet], 0.44)
    # the fraternity house: brick, slate roof
    mid.blob([(1746, 554), (1794, 482), (2136, 482), (2184, 554)], "#6F7787", 0.4)
    mid.blob([(1760, 554), (2170, 554), (2170, 766), (1760, 766)], "#B5644E", 0.42)
    mid.blob([(1891, 672), (2039, 672), (2039, 766), (1891, 766)], "#EADFC8", 0.3, j=3)
    # the sedan, maroon
    mid.blob([(1722, 762), (1730, 730), (1796, 724), (1812, 700), (1880, 696), (1910, 718), (1932, 740), (1930, 764)],
             "#7E3B3B", 0.42, j=3)
    mid.brush([(0, 770), (700, 774), (1500, 768), (2400, 774)], 30, lawn, 0.28)

    # the lawn and fallen leaves; a green bench; the three of them
    near.blob([(0, 806), (2400, 802), (2400, 900), (0, 900)], lawn, 0.3, j=6)
    for _ in range(150):
        near.oval(near.u(0, 2400), near.u(812, 890), near.u(4, 9), near.u(3, 6), near.r.choice([orange, gold, russet]),
                  near.u(0.35, 0.6), j=1.2, fine=True)
    near.blob([(1330, 748), (1460, 748), (1460, 812), (1330, 812)], "#4F6F5A", 0.4, j=3)
    near.oval(2280, 806, 60, 26, "#7E9A62", 0.45)
    for p in AWAKENING_PEOPLE:
        figure_wash(near, p)
    return far, mid, near


def rescue_wash():
    far, mid, near = Wash(311), Wash(312), Wash(313)
    dusk, dusk_deep, dusk_pale, glow = "#7D8DB8", "#5F6F9E", "#B4BED8", "#F0E2A8"
    hedge, field, poplar, stone, tile = "#4F6B6A", "#8FA38A", "#4E6E62", "#C2AB8C", "#B9775E"

    mx, my = 1660, 300
    far.graded(120, 2280, 250, [620, 520, 420], dusk, 0.12)
    far.streaks(150, 2250, 300, 560, [dusk_deep, dusk, dusk_pale], 7, width=(30, 64), o=(0.2, 0.34),
                skip=(mx - 90, mx + 90, 220, 380))
    far.oval(mx, my, 62, 62, glow, 0.32, j=3)
    hill = [(0, 640), (360, 612), (760, 630), (1150, 600), (1500, 622), (1880, 596), (2200, 612), (2400, 600)]
    far.blob(hill + [(2400, 676), (0, 676)], "#7C93A0", 0.3, j=6)
    for hy in (648, 668):
        far.brush([(0, hy), (800, hy - 3), (1600, hy + 2), (2400, hy - 2)], 14, hedge, 0.32)
    for px in range(1240, 1560, 26):
        far.oval(px, 640 - 30, 9, 34, poplar, 0.3, j=2)
    for hx in (1920, 1966, 2040, 2100, 2150):
        far.blob([(hx - 4, 604), (hx + 17, 592), (hx + 38, 604)], "#A9806C", 0.32, j=2)
    for cx, g, h, wd in ((150, 742, 420, 300), (560, 740, 380, 280), (2300, 750, 400, 280)):
        tree_wash(far, cx, g - h * 0.62, wd * 0.5, h * 0.3, ["#5E7F78", "#6F8E86", "#4B6A66"], 0.32)

    # the farm: stone walls, terracotta roofs, faded green shutters, brown doors
    mid.blob([(92, 568), (106, 492), (424, 492), (438, 568)], tile, 0.42)
    mid.blob([(110, 568), (420, 568), (420, 758), (110, 758)], stone, 0.38)
    for x0, y0, hh in ((150, 596, 50), (320, 596, 50), (320, 676, 54)):
        mid.blob([(x0, y0), (x0 + 58, y0), (x0 + 58, y0 + hh), (x0, y0 + hh)], "#6E8F8C", 0.42, j=2)
    mid.blob([(222, 666), (266, 666), (266, 758), (222, 758)], "#7A5A44", 0.42, j=2)
    mid.blob([(410, 624), (410, 572), (652, 572), (666, 624)], tile, 0.4)
    mid.blob([(420, 624), (650, 624), (650, 758), (420, 758)], stone, 0.36)
    mid.blob([(480, 758), (480, 690), (532, 652), (584, 690), (584, 758)], "#6B5240", 0.38, j=3)
    for px, h in ((720, 390), (768, 350), (1560, 420), (1612, 380), (1660, 340)):
        mid.oval(px, 760 - h * 0.55, 28, h * 0.45, poplar, 0.42, j=5)
    # the Lysander: matt black night paint, pale canopy, roundel
    fus = [(873, 665), (903, 646), (985, 644), (1000, 620), (1135, 620), (1157, 631), (1368, 663), (1385, 664), (1398, 614),
           (1428, 614), (1434, 674), (1423, 687), (1368, 683), (1100, 713), (903, 710)]
    mid.blob(fus, "#4C5566", 0.34, j=3)
    mid.blob([(959, 600), (1161, 606), (1161, 625), (959, 625)], "#4C5566", 0.34, j=2)
    mid.blob([(972, 644), (991, 625), (1131, 625), (1148, 637), (1140, 644)], "#A8BCD6", 0.4, j=2)
    mid.oval(1264, 672, 15, 15, "#3F5E9A", 0.5, j=1, fine=True)
    mid.oval(1264, 672, 6.5, 6.5, "#B5473E", 0.65, j=0.5, fine=True)
    mid.blob([(1720, 714), (2400, 710), (2400, 764), (1720, 764)], "#A99F92", 0.34, j=4)
    mid.brush([(1884, 718), (1906, 740), (1938, 700)], 4, "#9E4A3C", 0.5, fine=True)
    tree_wash(mid, 2250, 712 - 380 * 0.62, 140, 114, ["#5E7F78", "#6F8E86", "#4B6A66"], 0.4)
    mid.brush([(0, 768), (800, 772), (1600, 766), (2400, 772)], 30, field, 0.28)

    # the field, poppies, the low wall, and the three figures with the torch's light
    near.blob([(0, 806), (2400, 802), (2400, 900), (0, 900)], field, 0.32, j=6)
    near.streaks(0, 2400, 820, 890, ["#6F8A76", field], 8, width=(14, 26), o=(0.18, 0.3))
    near.blob([(-20, 778), (360, 778), (360, 828), (-20, 828)], "#A99F92", 0.36, j=3)
    return far, mid, near


def rescue_near_details(w, spots):
    for px, py, r in spots:
        w.oval(px, py, r * 1.9, r * 1.7, "#C8453A", 0.7, j=0.6, fine=True)
    for p in RESCUE_PEOPLE:
        figure_wash(w, p)
    tp = RESCUE_PEOPLE[2]
    sc = tp["h"] / 100.0
    sx, sy = tp["x"] - 29 * sc, tp["ground"] - 74 * sc
    ex = tp["x"] - 110 * sc
    w.blob([(sx, sy - 3), (ex, sy - 20 * sc), (ex, sy + 20 * sc), (sx, sy + 3)], "#F1DE96", 0.42, j=2, fine=True)


WASHES = {"home": home_wash, "awakening": awakening_wash, "rescue": rescue_wash}



def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or list(SCENES)
    for name in names:
        far, mid, near = SCENES[name]()
        files = {
            "far": far.svg(fade=(220, 220, 90), opacity=0.5, wobble=2.0),
            "mid": mid.svg(fade=(150, 170, 90)),
            "near": near.svg(fade=(80, 80, 110)),
        }
        wfar, wmid, wnear = WASHES[name]()
        if name == "rescue":
            rescue_near_details(wnear, getattr(near, "spots", []))
        files.update({
            "far-wash": wfar.svg(edges=(240, 240), top=60),
            "mid-wash": wmid.svg(edges=(170, 190), top=0),
            "near-wash": wnear.svg(edges=(90, 90), top=0),
        })
        for layer, text in files.items():
            path = os.path.join(OUT, f"{name}-{layer}.svg")
            with open(path, "w") as fh:
                fh.write(text)
            print(f"{path}  {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
