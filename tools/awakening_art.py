#!/usr/bin/env python3
"""
Draws the full-screen Awakening ride: Hanover in autumn, the pond in winter, poker night, Commencement,
and the escape from a German harbour. Shares its shaded-pencil kit with journey_art.py.

    python3 -E tools/awakening_art.py [part ...]     # writes assets/ride/*.webp
"""
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

import journey_art as J
from journey_art import Layer, mix, INK, PAPER, GOLDS, GREENS, FINAL, save

J.OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ride"))
A_W, FAR_W = 11600, 6200
B_W, BFAR_W = 6400, 4000
BRICK, WHITE, SLATE = (172, 106, 88), (238, 236, 230), (112, 116, 124)
SNOW = (240, 243, 246)
SPRING = [(150, 172, 112), (134, 162, 106), (166, 180, 122)]
BLOSSOM = [(232, 190, 196), (240, 214, 214), (226, 176, 186)]


def ramp(x, a, b):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def winter(x):
    return ramp(x, 3300, 3900) * (1 - ramp(x, 7650, 8150))


def spring(x):
    return ramp(x, 7650, 8150)


def lawn(x):
    c = mix((158, 152, 108), (146, 166, 108), spring(x))
    return mix(c, SNOW, winter(x))


def leaves_at(L, x):
    if spring(x) > L.u(0, 1):
        return L.r.choice(SPRING)
    return L.r.choice(GOLDS)


# --- new subjects -----------------------------------------------------------
def brick(L, x0, x1, y0, y1, base=BRICK, dark=0.0):
    L.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mix(base, PAPER, 0.25), 0.10 + dark)
    y, k = y0, 0
    while y < y1:
        x = x0 - (6 if k % 2 else 0)
        while x < x1:
            a, b = max(x0, x), min(x1, x + 11)
            if b > a:
                L.poly([(a, y), (b, y), (b, min(y1, y + 4.4)), (a, min(y1, y + 4.4))], base, 0.04 + L.u(0, 1) ** 2 * 0.24 + dark)
            x += 12
        y += 5.4
        k += 1
    for _ in range(int((x1 - x0) * 1.2)):
        x = L.u(x0, x1)
        L.line([(x, y0), (min(x1, x + 5), y0 + L.u(8, 24))], base, 0.42 + dark, 0.8)
    L.line([(x0, y0), (x0, y1)], base, 0.7, 1.1)
    L.line([(x1, y0), (x1, y1)], base, 0.8, 1.2)


def snowcap(L, pts, thick=9):
    """Snow lying along a roof edge or ridge."""
    top = [(x, y - thick * L.u(0.7, 1.1)) for x, y in pts]
    low = [(x, y + L.u(1, 5)) for x, y in reversed(pts)]
    L.poly(top + low, SNOW, 0.0)
    L.line(low, SNOW, 0.28, 0.9)


def dense(a, b, n=14):
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]


def bare(L, x, g, h, snow=0.8, base=(108, 98, 92), dark=0.0):
    """A leafless elm, with snow along the upper side of its limbs."""
    def limb(x0, y0, a, ln, w, d):
        pts, px, py, aa = [(x0, y0)], x0, y0, a
        for _ in range(4):
            aa += L.u(-0.13, 0.13)
            px, py = px + math.cos(aa) * ln / 4, py + math.sin(aa) * ln / 4
            pts.append((px, py))
        L.line(pts, base, 0.42 + dark, w)
        if w > 2:
            L.line([(p[0] + w * 0.25, p[1]) for p in pts], base, 0.7 + dark, w * 0.35)
        if snow and w > 1 and abs(math.cos(aa)) > 0.35:
            L.line([(p[0] - w * 0.1, p[1] - w * 0.45) for p in pts], SNOW, 0.02, max(0.9, w * 0.42 * snow))
        if d == 0:
            return
        for k in range(L.r.choice((2, 3))):
            end = k == 0                                           # one limb always carries on from the tip
            limb(*pts[4 if end else L.r.choice((2, 3, 4))], aa + L.u(-0.75, 0.75) * (0.45 if end else 1), ln * L.u(0.55, 0.82), w * (0.8 if end else 0.6), d - 1)
    L.poly([(x - h * 0.05, g + 3), (x - h * 0.022, g - h * 0.1), (x + h * 0.022, g - h * 0.1), (x + h * 0.055, g + 3)], base, 0.45 + dark)
    limb(x, g - 2, -math.pi / 2, h * 0.36, h * 0.044, 6)


def pine(L, x, g, h, snow=0.0, base=(88, 110, 96), dark=0.05):
    L.poly([(x - h * 0.016, g), (x, g - h), (x + h * 0.016, g)], (104, 90, 80), 0.4)
    n = int(h / 11)
    for i in range(n):
        t = (i + 0.6) / n
        y = g - h + t * h * 0.93
        half = h * 0.23 * t ** 0.85 * L.u(0.82, 1.1)
        for _ in range(int(16 + half * 0.8)):
            q = L.u(-1, 1)
            ex, ey = x + q * half, y + abs(q) * half * 0.30 + L.u(-3, 5)
            L.line([(x + q * half * 0.35, y - 4), (ex, ey)], base, 0.22 + q * 0.2 + t * 0.12 + dark + L.u(-0.1, 0.18), L.u(1, 2.2))
        if snow:
            for _ in range(int(3 + half * 0.16)):
                q = L.u(-0.9, 0.9)
                px, py = x + q * half, y + abs(q) * half * 0.28 - 2
                L.line([(px - 6, py + 1), (px, py - 2), (px + 7, py + 2)], SNOW, L.u(0, 0.1), L.u(2.4, 4.6))


def person(L, x, g, h, coat, legs=(72, 72, 78), hat=None, face=1, stride=0.0, arm=None, scarf=None, gown=False, skirt=False, skin=(214, 176, 150)):
    """A small standing or striding figure; h is the height in units."""
    k = h / 100
    hip = g - 47 * k
    if gown or skirt:
        L.poly([(x - 9 * k, hip - 22 * k), (x + 9 * k, hip - 22 * k), (x + 15 * k, g - (6 if gown else 18) * k), (x - 15 * k, g - (6 if gown else 18) * k)], coat, 0.2)
    for s in (-1, 1):
        fx = x + s * (4 + stride * 17) * k
        L.line([(x + s * 3 * k, hip), (x + s * (5 + stride * 10) * k, g - 24 * k), (fx, g - 3 * k)], legs, 0.35 + 0.15 * s, 8 * k)
        L.line([(fx - 2 * k, g - 1 * k), (fx + face * 9 * k, g - 1 * k)], INK, 0.2, 4 * k)
    body = [(x - 11 * k, hip - 32 * k), (x + 11 * k, hip - 32 * k), (x + 12 * k, hip + 6 * k), (x - 12 * k, hip + 6 * k)]
    L.poly(body, coat, 0.12)
    for _ in range(int(60 * k + 20)):
        q, y = L.u(-1, 1), L.u(hip - 32 * k, hip)
        L.line([(x + q * 11 * k, y), (x + q * 11 * k + 1, y + 7 * k)], coat, 0.22 + q * 0.28 + L.u(-0.08, 0.1), 0.9)
    hx, hy = arm or (x + face * 13 * k, hip + 2 * k)
    L.line([(x + face * 8 * k, hip - 27 * k), ((x + hx) / 2 + face * 5 * k, (hip - 27 * k + hy) / 2 + 5 * k), (hx, hy)], coat, 0.42, 7 * k)
    L.poly([(hx + math.cos(a) * 3.4 * k, hy + math.sin(a) * 3.4 * k) for a in np.linspace(0, math.tau, 10)], skin, 0.1)
    cy = hip - 42 * k
    L.poly([(x + math.cos(a) * 7.2 * k, cy + math.sin(a) * 8.6 * k) for a in np.linspace(0, math.tau, 18)], skin, 0.06)
    L.poly([(x - face * 7.4 * k, cy - 8 * k), (x + face * 3 * k, cy - 9.6 * k), (x - face * 1 * k, cy - 2 * k), (x - face * 6 * k, cy + 5 * k)], (92, 72, 58), 0.25)
    if scarf:
        L.line([(x - 8 * k, cy + 10 * k), (x + 8 * k, cy + 10 * k)], scarf, 0.1, 5 * k)
        L.line([(x - face * 5 * k, cy + 10 * k), (x - face * 15 * k, cy + 18 * k)], scarf, 0.2, 5 * k)
    if hat == "fedora":
        L.poly([(x - 6 * k, cy - 14 * k), (x + 6 * k, cy - 14 * k), (x + 7 * k, cy - 6 * k), (x - 7 * k, cy - 6 * k)], (112, 100, 90), 0.2)
        L.line([(x - 12 * k, cy - 6 * k), (x + 12 * k, cy - 6 * k)], (112, 100, 90), 0.5, 2.6 * k)
    elif hat == "cap":
        L.poly([(x - 15 * k, cy - 9 * k), (x, cy - 14 * k), (x + 15 * k, cy - 9 * k), (x, cy - 5 * k)], INK, 0.0)
        L.line([(x + 8 * k, cy - 9 * k), (x + 10 * k, cy + 1 * k)], (196, 164, 82), 0.1, 1.6 * k)
    elif hat == "wool":
        L.poly([(x + math.cos(a) * 8 * k, cy - 3 * k + math.sin(a) * 9 * k) for a in np.linspace(math.pi, math.tau, 12)], coat, 0.3)


def skater(L, x, g, h, coat, face=1, scarf=None):
    k = h / 100
    sx, sy = x + face * 44 * k, g - 1
    L.line([(x + face * 14 * k, g - 52 * k), (sx, sy), (sx + face * 13 * k, sy)], (180, 146, 100), 0.3, 2.6 * k)
    person(L, x, g, h, coat, hat="wool", face=face, stride=0.75, arm=(x + face * 17 * k, g - 50 * k), scarf=scarf)
    for s in (-1, 1):
        fx = x + s * 17 * k
        L.line([(fx - 8 * k, g + 1.5), (fx + 10 * k, g + 1.5)], INK, 0.3, 1.4)
    for i in range(12):                                              # a soft reflection on the ice
        L.line([(x + L.u(-14, 14) * k, g + 6 + i * 2.6), (x + L.u(-4, 18) * k, g + 6 + i * 2.6)], mix(coat, SNOW, 0.62 + i * 0.03), 0.05, 1.8)


def lamp(L, x, g, h=150):
    iron = (70, 78, 80)
    L.line([(x, g), (x, g - h)], iron, 0.35, 5)
    L.line([(x + 1.4, g), (x + 1.4, g - h)], iron, 0.7, 1.6)
    L.poly([(x - 9, g), (x - 5, g - 18), (x + 5, g - 18), (x + 9, g)], iron, 0.45)
    L.poly([(x - 8, g - h), (x + 8, g - h), (x + 12, g - h - 26), (x - 12, g - h - 26)], (240, 228, 188), 0.04)
    for d in (-12, 0, 12):
        L.line([(x + d * 0.67, g - h), (x + d, g - h - 26)], iron, 0.5, 1.4)
    L.poly([(x - 15, g - h - 26), (x + 15, g - h - 26), (x, g - h - 42)], iron, 0.4)


def picket(L, x0, x1, g, h=46):
    for y in (g - h * 0.7, g - h * 0.28):
        L.line([(x0, y), (x1, y)], WHITE, 0.16, 4)
        L.line([(x0, y + 2.5), (x1, y + 2.5)], WHITE, 0.5, 0.9)
    x = x0
    while x < x1:
        L.poly([(x, g), (x, g - h + 6), (x + 4, g - h), (x + 8, g - h + 6), (x + 8, g)], WHITE, 0.03)
        L.line([(x + 8, g), (x + 8, g - h + 6), (x + 4, g - h), (x, g - h + 6), (x, g)], WHITE, 0.45, 0.8)
        x += 14


def hall(L, x, g, bays=11, snow=False):
    """A long white college hall with a cupola."""
    w, h = bays * 80, 290
    top = g - h
    L.wall(x, x + w, top, g, WHITE, "clap")
    for cx in (x + w * 0.16, x + w * 0.84):
        L.chimney(cx - 18, top - 92, 36, 60)
    L.roof([(x - 14, top + 4), (x + 26, top - 74), (x + w - 26, top - 74), (x + w + 14, top + 4)], SLATE)
    for r in range(3):
        for i in range(bays):
            cx = x + w * (i + 0.5) / bays
            if r == 2 and i in (1, bays // 2, bays - 2):
                L.poly([(cx - 23, g - 86), (cx + 23, g - 86), (cx + 23, g), (cx - 23, g)], WHITE, 0.10)
                L.poly([(cx - 16, g - 78), (cx + 16, g - 78), (cx + 16, g), (cx - 16, g)], (72, 100, 84), 0.2)
                L.line([(cx, g - 78), (cx, g)], (72, 100, 84), 0.7, 1.2)
                L.poly([(cx - 28, g - 86), (cx, g - 104), (cx + 28, g - 86)], WHITE, 0.10)
                L.line([(cx - 28, g - 86), (cx, g - 104), (cx + 28, g - 86), (cx - 28, g - 86)], WHITE, 0.6, 1.1)
                L.poly([(cx - 34, g), (cx + 34, g), (cx + 38, g + 8), (cx - 38, g + 8)], (190, 186, 178), 0.12)
            else:
                L.window(cx - 13, top + 28 + r * 92, 26, 50, 2, 4, shutters=(66, 92, 80))
    c, hw = x + w / 2, 124
    L.poly([(c - hw, top + 6), (c, top - 66), (c + hw, top + 6)], WHITE, 0.07)
    for y in np.arange(top - 58, top + 4, 7):
        q = hw * (y - top + 66) / 72
        L.sketch(c - q, y, c + q, y, WHITE, 0.24, 0.8)
    L.line([(c - hw - 6, top + 6), (c, top - 70), (c + hw + 6, top + 6), (c - hw - 6, top + 6)], WHITE, 0.72, 2)
    L.poly([(c + math.cos(a) * 15, top - 20 + math.sin(a) * 15) for a in np.linspace(0, math.tau, 20)], (90, 104, 114), 0.35)
    cup(L, c, top - 70)
    return w


def cup(L, c, y, s=1.0):
    L.wall(c - 38 * s, c + 38 * s, y - 36 * s, y + 14 * s, WHITE, "clap", 0.03)
    L.wall(c - 28 * s, c + 28 * s, y - 104 * s, y - 36 * s, WHITE, "clap", 0.02)
    for d in (-14, 14):
        L.window(c + d * s - 7 * s, y - 88 * s, 14 * s, 40 * s, 2, 3)
    L.line([(c - 42 * s, y - 36 * s), (c + 42 * s, y - 36 * s)], WHITE, 0.55, 3)
    L.line([(c - 33 * s, y - 105 * s), (c + 33 * s, y - 105 * s)], WHITE, 0.55, 3)
    dome = [(c + math.cos(a) * 28 * s, y - 106 * s - math.sin(a) * 34 * s) for a in np.linspace(0, math.pi, 18)]
    cop = (120, 146, 134)
    L.poly(dome, cop, 0.1)
    for a in np.linspace(0.08, math.pi - 0.08, 34):
        L.line([(c + math.cos(a) * 27 * s, y - 106 * s), (c + math.cos(a) * 12 * s, y - 106 * s - math.sin(a) * 31 * s)], cop, 0.16 + max(0, math.cos(a)) * 0.5, 0.9)
    L.line(dome, cop, 0.75, 1.2)
    L.line([(c, y - 139 * s), (c, y - 172 * s)], INK, 0.2, 2)
    L.line([(c - 10 * s, y - 160 * s), (c + 11 * s, y - 160 * s)], INK, 0.2, 2)


def library(L, x, g):
    """Brick wings and a tall white clock tower."""
    w, h = 900, 190
    top = g - h
    c = x + w / 2
    brick(L, x, x + w, top, g)
    L.roof([(x - 12, top + 4), (x + 22, top - 62), (x + w - 22, top - 62), (x + w + 12, top + 4)], SLATE)
    for r in range(2):
        for i in range(12):
            cx = x + w * (i + 0.5) / 12
            if abs(cx - c) > 105:
                L.window(cx - 13, top + 26 + r * 84, 26, 48, 2, 4)
    brick(L, c - 105, c + 105, top - 92, g, dark=0.02)
    L.poly([(c - 118, top - 90), (c, top - 146), (c + 118, top - 90)], WHITE, 0.08)
    L.line([(c - 118, top - 90), (c, top - 146), (c + 118, top - 90), (c - 118, top - 90)], WHITE, 0.7, 2)
    for d in (-78, -39, 39, 78):
        L.poly([(c + d - 7, top - 88), (c + d + 7, top - 88), (c + d + 8, g), (c + d - 8, g)], WHITE, 0.04)
        for _ in range(110):
            q, y = L.u(-1, 1), L.u(top - 88, g - 20)
            L.line([(c + d + q * 7, y), (c + d + q * 7, y + 18)], WHITE, 0.10 + max(0, q) * 0.38, 0.8)
    L.poly([(c - 24, g - 104), (c + 24, g - 104), (c + 24, g), (c - 24, g)], (84, 66, 58), 0.3)
    L.window(c - 18, top - 58, 36, 62, 3, 4)
    L.wall(c - 52, c + 52, top - 236, top - 136, WHITE, "clap")
    L.poly([(c + math.cos(a) * 30, top - 188 + math.sin(a) * 30) for a in np.linspace(0, math.tau, 30)], (246, 244, 236), 0.0)
    L.line([(c + math.cos(a) * 30, top - 188 + math.sin(a) * 30) for a in np.linspace(0, math.tau, 30)], INK, 0.2, 2.4)
    L.line([(c, top - 188), (c, top - 210)], INK, 0, 2); L.line([(c, top - 188), (c + 14, top - 180)], INK, 0, 2.6)
    cup(L, c, top - 238, 0.92)


PSI_WINDOWS = []


def psi_u(L, x, g):
    """The fraternity house on poker night, with the game on in the big front window."""
    w, h = 560, 262
    top = g - h
    brick(L, x, x + w, top, g, (160, 98, 82))
    for cx in (x + 70, x + w - 106):
        L.chimney(cx, top - 104, 40, 70)
    L.roof([(x - 16, top + 4), (x + 26, top - 86), (x + w - 26, top - 86), (x + w + 16, top + 4)], SLATE)
    snowcap(L, dense((x - 16, top + 2), (x + w + 16, top + 2), 40), 10)
    L.poly([(x + 26, top - 86), (x + w - 26, top - 86), (x + w - 6, top - 44)] + [(x + w - 40 - i * 48, top - 40 + L.u(-14, 16)) for i in range(11)] + [(x + 6, top - 44)], SNOW, 0.03)
    snowcap(L, dense((x + 22, top - 86), (x + w - 22, top - 86), 40), 10)
    lit = (252, 214, 140)
    for i in range(5):
        cx = x + w * (i + 0.5) / 5
        L.window(cx - 17, top + 30, 34, 60, 2, 4, shutters=(58, 80, 72))
        if i in (0, 2, 3):
            L.poly([(cx - 15, top + 32), (cx + 15, top + 32), (cx + 15, top + 88), (cx - 15, top + 88)], lit, 0.03)
            L.line([(cx, top + 32), (cx, top + 88)], WHITE, 0.2, 1.6)
            for k in (1, 2, 3):
                L.line([(cx - 15, top + 32 + k * 14), (cx + 15, top + 32 + k * 14)], WHITE, 0.2, 1.4)
    dx = x + w * 0.24
    L.poly([(dx - 34, g - 116), (dx + 34, g - 116), (dx + 34, g), (dx - 34, g)], WHITE, 0.06)
    L.poly([(dx - 20, g - 88), (dx + 20, g - 88), (dx + 20, g), (dx - 20, g)], (62, 86, 76), 0.25)
    L.poly([(dx - 20, g - 104), (dx + 20, g - 104), (dx + 20, g - 91), (dx - 20, g - 91)], lit, 0.03)
    L.poly([(dx - 44, g - 116), (dx, g - 142), (dx + 44, g - 116)], WHITE, 0.08)
    L.line([(dx - 44, g - 116), (dx, g - 142), (dx + 44, g - 116), (dx - 44, g - 116)], WHITE, 0.6, 1.3)
    snowcap(L, dense((dx - 44, g - 117), (dx, g - 143), 8) + dense((dx, g - 143), (dx + 44, g - 117), 8), 6)
    # the card game
    wx0, wx1, wy0, wy1 = x + w * 0.42, x + w * 0.94, g - 136, g - 26
    L.poly([(wx0 - 7, wy0 - 8), (wx1 + 7, wy0 - 8), (wx1 + 7, wy1 + 8), (wx0 - 7, wy1 + 8)], WHITE, 0.05)
    L.poly([(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1)], (246, 206, 134), 0.06)
    c = (wx0 + wx1) / 2
    for _ in range(1500):
        px, py = L.u(wx0, wx1), L.u(wy0, wy1)
        d = math.hypot((px - c) / 150, (py - wy0 - 30) / 90)
        L.line([(px, py), (min(wx1, px + 6), py + 1)], (246, 206, 134), min(0.45, d * 0.24) + L.u(-0.03, 0.05), 1.2)
    L.poly([(wx0 + 14, wy0 + 14), (wx0 + 62, wy0 + 14), (wx0 + 62, wy0 + 50), (wx0 + 14, wy0 + 50)], (132, 96, 66), 0.2)
    L.poly([(wx0 + 19, wy0 + 19), (wx0 + 57, wy0 + 19), (wx0 + 57, wy0 + 45), (wx0 + 19, wy0 + 45)], (150, 164, 150), 0.1)
    L.line([(c, wy0), (c, wy0 + 20)], INK, 0.2, 1.6)
    L.poly([(c - 34, wy0 + 34), (c - 10, wy0 + 20), (c + 10, wy0 + 20), (c + 34, wy0 + 34)], (70, 112, 88), 0.12)
    L.poly([(c - 28, wy0 + 34), (c + 28, wy0 + 34), (c + 20, wy0 + 38), (c - 20, wy0 + 38)], (255, 244, 206), 0.0)
    men = [(-102, (92, 104, 122), 1), (-54, (150, 88, 72), 1), (2, (96, 118, 96), 1), (56, (190, 172, 138), -1), (104, (84, 80, 92), -1)]
    for d, coat, face in men:
        hx, hy = c + d, wy1 - 58 + abs(d) * 0.04
        L.poly([(hx - 19, wy1), (hx - 17, hy + 18), (hx - 7, hy + 11), (hx + 7, hy + 11), (hx + 17, hy + 18), (hx + 19, wy1)], coat, 0.15)
        for _ in range(60):
            q, yy = L.u(-1, 1), L.u(hy + 15, wy1 - 8)
            L.line([(hx + q * 15, yy), (hx + q * 15, yy + 8)], coat, 0.2 + abs(q) * 0.3, 0.9)
        L.poly([(hx + math.cos(a) * 9.5, hy + math.sin(a) * 11) for a in np.linspace(0, math.tau, 20)], (226, 184, 150), 0.05)
        L.poly([(hx + math.cos(a) * 10, hy - 2 + math.sin(a) * 11) for a in np.linspace(math.pi * 0.95, math.tau * 1.01, 14)], (88, 66, 50) if d % 4 else (150, 116, 70), 0.2)
        L.line([(hx + face * 3 - 1, hy + 1), (hx + face * 3 + 1, hy + 1)], INK, 0, 1.4)
    L.poly([(c - 124, wy1 - 20), (c + 124, wy1 - 20), (c + 136, wy1), (c - 136, wy1)], (78, 122, 92), 0.12)
    L.line([(c - 126, wy1 - 20), (c + 126, wy1 - 20)], (120, 84, 58), 0.3, 4)
    for d in (-84, -34, 24, 76):
        for j in range(3):
            L.poly([(c + d + j * 5, wy1 - 28 - j), (c + d + 6 + j * 5, wy1 - 27 - j), (c + d + 5 + j * 5, wy1 - 17), (c + d - 1 + j * 5, wy1 - 18)], (250, 248, 240), 0.03 + j * 0.05)
    for d, col in ((-8, (178, 70, 60)), (0, (70, 92, 124)), (8, (240, 236, 226))):
        L.line([(c + d, wy1 - 10), (c + d, wy1 - 18)], col, 0.1, 6)
    for i in range(1, 4):
        xx = wx0 + (wx1 - wx0) * i / 4
        L.line([(xx, wy0), (xx, wy1)], WHITE, 0.12, 2.2)
    L.line([(wx0, wy0 + 26), (wx1, wy0 + 26)], WHITE, 0.12, 2.2)
    L.line([(wx0 - 7, wy0 - 8), (wx1 + 7, wy0 - 8), (wx1 + 7, wy1 + 8), (wx0 - 7, wy1 + 8), (wx0 - 7, wy0 - 8)], WHITE, 0.6, 1.1)
    snowcap(L, dense((wx0 - 10, wy1 + 9), (wx1 + 10, wy1 + 9), 24), 6)


def ground(L, top, seed_x=0):
    """Lawn or snow, then the road, following the seasons."""
    step = 16
    for x in range(0, L.w, step):
        L.poly([(x, top(x)), (x + step + 1, top(x + step)), (x + step + 1, 1000), (x, 1000)], lawn(x), 0.06)
    for _ in range(int(L.w * 4.2)):
        x = L.u(0, L.w)
        t = top(x)
        q = L.u(0, 1)
        y = t + (812 - t) * q
        wn = winter(x)
        if L.u(0, 1) < wn:
            ln = L.u(14, 60)
            L.line([(x, y), (x + ln / 2, y - L.u(0, 2)), (x + ln, y + 1)], mix(SNOW, (150, 172, 196), 0.5), L.u(0, 0.10), 1)
        else:
            hh = 3 + q * 10
            L.line([(x, y), (x + L.u(-2, 4), y - hh)], lawn(x), 0.08 + L.u(0, 0.30) + q * 0.06, 0.9)
    edge = 812
    for x in range(0, L.w, step):
        c = mix((188, 174, 150), (222, 226, 230), winter(x))
        L.poly([(x, edge + math.sin(x / 90) * 2), (x + step + 1, edge + math.sin((x + step) / 90) * 2), (x + step + 1, 905), (x, 905)], c, 0.05)
    for _ in range(int(L.w * 3.2)):
        x, q = L.u(0, L.w), L.u(0, 1)
        y = 815 + q * 88
        c = mix((188, 174, 150), (206, 214, 222), winter(x))
        rut = math.exp(-((q - 0.34) / 0.07) ** 2) + math.exp(-((q - 0.72) / 0.07) ** 2)
        ln = L.u(10, 60)
        L.line([(x, y), (x + ln, y + L.u(-1, 1))], c, 0.05 + rut * 0.22 + L.u(0, 0.10), 1)
    for x in range(0, L.w, 5):                                       # rough edges, both sides
        wn = winter(x)
        for y, s in ((edge, 1), (907, 1.6)):
            if wn > L.u(0, 1):
                L.line([(x, y + 3), (x + 6, y - 3 * s), (x + 13, y + 3)], SNOW, L.u(0, 0.12), 5 * s)
            else:
                for _ in range(3):
                    xx = x + L.u(0, 5)
                    L.line([(xx, y + 4), (xx + L.u(-3, 5), y - L.u(4, 13) * s)], lawn(x), L.u(0.1, 0.5), 1)


def fallen(L, x0, x1, y0, y1, n, cols=GOLDS):
    for _ in range(n):
        x, y = L.u(x0, x1), L.u(y0, y1)
        s = 2 + (y - 620) / 90
        L.poly([(x - s, y), (x, y - s * 0.5), (x + s, y), (x, y + s * 0.5)], L.r.choice(cols), L.u(0, 0.3))


def main_a():
    L = Layer(A_W, 71)
    u = L.u

    def top(x):
        return 664 + math.sin(x / 700) * 10 + math.sin(x / 260) * 4
    # woods at the back
    L.haze = 0.45
    x = -40
    while x < A_W + 60:
        w, g = winter(x), top(x) + 6
        r = u(0, 1)
        if w > 0.5:
            (pine(L, x, g, u(150, 250), 1) if r < 0.6 else bare(L, x, g, u(190, 270), 0.7))
        elif r < 0.2:
            pine(L, x, g, u(150, 240))
        else:
            L.tree(x, g, u(170, 260), leaves_at(L, x), spread=u(0.65, 0.85))
        x += u(55, 125)
    L.haze = 0.0
    ground(L, top)
    # 1. autumn, the Green
    L.tree(130, 746, 470, GOLDS[0]); L.tree(420, 716, 330, GOLDS[1])
    picket(L, -10, 640, 772)
    lamp(L, 700, 790)
    L.tree(1160, 700, 260, GOLDS[2])
    hall(L, 1380, 742)
    L.tree(1330, 760, 430, GOLDS[3]); L.tree(2330, 764, 480, GOLDS[0]); L.tree(1660, 768, 0.1, GOLDS[0]) if False else None
    lamp(L, 1560, 792); lamp(L, 2130, 792)
    person(L, 1650, 796, 112, (96, 112, 92), hat="fedora", stride=0.5, scarf=(70, 120, 84))
    person(L, 1712, 798, 110, (142, 104, 78), hat=None, stride=0.45, scarf=(70, 120, 84))
    person(L, 1980, 794, 108, (84, 92, 112), hat="fedora", face=-1, stride=0.4)
    fallen(L, 0, 3400, 690, 900, 2400)
    J.church(L, 2680, 742)
    L.house(2960, 746, 250, 118, WHITE, "clap", SLATE, shutters=(70, 92, 84))
    L.tree(2590, 752, 330, GOLDS[2]); L.tree(3290, 758, 380, GOLDS[1])
    picket(L, 2900, 3240, 784)
    # 2. winter, the pond
    bare(L, 3620, 752, 380, 0.4); pine(L, 3790, 742, 300, 0.7); pine(L, 3930, 734, 230, 1)
    ice = [(5030 + math.cos(a) * 860 + math.sin(a * 5) * 14, 744 + math.sin(a) * 47) for a in np.linspace(0, math.tau, 90)]
    pine(L, 4070, 726, 330, 1); bare(L, 4240, 716, 300, 1)
    L.house(4390, 704, 190, 84, (166, 84, 70), "board", (120, 114, 110), door=(238, 234, 224), rh=66)
    snowcap(L, dense((4380, 621), (4590, 621), 22), 9); snowcap(L, dense((4402, 555), (4568, 555), 18), 9)
    L.poly([(4404, 554), (4566, 554), (4580, 596), (4390, 596)], SNOW, 0.03)
    pine(L, 4700, 700, 250, 1); pine(L, 5480, 700, 300, 1); pine(L, 5590, 704, 210, 1); bare(L, 5330, 702, 280, 1)
    L.poly(ice, (196, 212, 222), 0.03)
    for _ in range(2600):
        a, q = u(0, math.tau), math.sqrt(u(0, 1))
        px, py = 5030 + math.cos(a) * 830 * q, 744 + math.sin(a) * 43 * q
        L.line([(px, py), (px + u(10, 60), py + u(-1.5, 1.5))], (196, 212, 222), u(0, 0.16), 0.9)
    for _ in range(60):
        px, py, r = 5030 + u(-600, 600), 744 + u(-24, 24), u(30, 120)
        L.line([(px + r * t, py + r * 0.12 * t * t) for t in np.linspace(-1, 1, 9)], WHITE, 0.0, 1.1)
    for i in range(len(ice) - 1):
        L.line([ice[i], ice[i + 1]], SNOW, 0.05, 7)
        L.line([ice[i], ice[i + 1]], (150, 170, 188), 0.25, 1)
    for gx, f in ((4330, 1), (5730, -1)):                           # goals
        L.line([(gx, 758), (gx, 716), (gx + f * 34, 704), (gx + f * 34, 744)], (176, 70, 60), 0.1, 4)
        for i in range(6):
            L.line([(gx + f * i * 6, 714 - i * 2), (gx + f * i * 6, 757 - i * 2.4)], INK, 0.0 if False else 0.0, 0.7)
    green, red = (72, 122, 88), (168, 74, 64)
    for sx, sy, c, f in ((4560, 742, green, 1), (4700, 764, red, -1), (4880, 736, green, 1), (4975, 760, green, 1), (5060, 757, red, -1), (5240, 740, red, -1), (5380, 766, green, 1), (5560, 746, red, -1)):
        skater(L, sx, sy, 92 + (sy - 736) * 0.6, c, f, scarf=WHITE if c == green else (90, 100, 120))
    L.poly([(5018, 766), (5028, 766), (5028, 770), (5018, 770)], INK, 0)
    for px, c in ((4120, (120, 90, 74)), (4165, (92, 110, 128)), (5840, (150, 120, 84)), (5885, (100, 84, 104))):
        person(L, px, 796, 104, c, hat="fedora" if px % 2 else "wool", scarf=green)
    bare(L, 6060, 760, 420, 1); pine(L, 6230, 748, 330, 1)
    # 3. poker night
    pine(L, 6400, 740, 250, 1)
    psi_u(L, 6620, 754)
    lamp(L, 6560, 794); lamp(L, 7300, 794)
    bare(L, 7280, 764, 440, 1); pine(L, 7460, 744, 320, 1); bare(L, 7680, 756, 330, 0.5)
    # 4. Commencement, spring
    L.tree(7960, 752, 360, SPRING[1]); L.tree(8180, 760, 300, BLOSSOM[0])
    library(L, 8440, 742)
    L.tree(8400, 764, 400, SPRING[0]); L.tree(9430, 764, 430, SPRING[2]); L.tree(9640, 744, 280, BLOSSOM[1])
    flag(L, 8372, 786); 
    dais(L, 8560, 8800, 792)
    for r in range(3):
        for i in range(15):
            sx, sy = 8900 + i * 34 + r * 11, 770 + r * 14
            if r < 2 or i % 7:
                grad(L, sx, sy)
    person(L, 8840, 798, 112, INK, hat="cap", gown=True, face=-1, arm=(8820, 742))
    for px, c, s in ((9500, (150, 120, 96), False), (9545, (176, 140, 150), True), (9720, (104, 116, 132), False), (9762, (208, 188, 140), True)):
        person(L, px, 798, 108, c, hat=None if s else "fedora", face=-1, skirt=s)
    fallen(L, 8050, 11500, 700, 900, 700, BLOSSOM)
    L.tree(9950, 756, 380, SPRING[0]); L.tree(10260, 748, 330, BLOSSOM[2]); L.tree(10560, 758, 410, SPRING[1])
    L.house(10700, 746, 260, 116, WHITE, "clap", SLATE, shutters=(70, 92, 84))
    L.tree(11080, 756, 360, SPRING[2]); L.tree(11380, 752, 340, BLOSSOM[0])
    picket(L, 9880, 10600, 786)
    save(L.finish(), "main")


def flag(L, x, g):
    L.line([(x, g), (x, 400)], (210, 206, 196), 0.35, 5)
    L.line([(x + 1.6, g), (x + 1.6, 400)], INK, 0.3, 1.2)
    for i in range(13):
        c = (176, 66, 62) if i % 2 == 0 else (244, 240, 232)
        L.poly([(x + 3 + t * 138, 410 + i * 6.4 + math.sin(t * 5.4) * 7) for t in np.linspace(0, 1, 14)] +
               [(x + 3 + t * 138, 410 + (i + 1) * 6.4 + math.sin(t * 5.4) * 7) for t in np.linspace(1, 0, 14)], c, 0.05)
    L.poly([(x + 3 + t * 56, 410 + math.sin(t * 2.2) * 7) for t in np.linspace(0, 1, 8)] + [(x + 3 + t * 56, 455 + math.sin(t * 2.2) * 7) for t in np.linspace(1, 0, 8)], (62, 78, 112), 0.1)
    for i in range(5):
        for j in range(7):
            t = j / 7 + 0.06
            L.line([(x + 3 + t * 56, 415 + i * 8 + math.sin(t * 2.2) * 7), (x + 5 + t * 56, 415 + i * 8 + math.sin(t * 2.2) * 7)], WHITE, 0, 2)
    for _ in range(300):
        t, v = L.u(0, 1), L.u(0, 1)
        s = math.cos(t * 5.4)
        if s > 0.2:
            px, py = x + 3 + t * 138, 412 + v * 76 + math.sin(t * 5.4) * 7
            L.line([(px, py), (px + 1, py + 6)], (150, 120, 120), 0.25, 0.7)


def dais(L, x0, x1, g):
    wood = (176, 156, 128)
    L.poly([(x0, g - 44), (x1, g - 44), (x1, g), (x0, g)], wood, 0.2)
    L.line([(x0 - 6, g - 45), (x1 + 6, g - 45)], wood, 0.45, 5)
    n = 6
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        c, r = (a + b) / 2, (b - a) / 2
        for k, col in ((1, (72, 116, 86)), (0.68, (242, 240, 232)), (0.36, (72, 116, 86))):
            L.poly([(c + math.cos(t) * r * k, g - 42 + math.sin(t) * 34 * k) for t in np.linspace(0, math.pi, 16)], col, 0.08)
    L.poly([(x1 - 52, g - 104), (x1 - 22, g - 104), (x1 - 26, g - 46), (x1 - 48, g - 46)], (120, 84, 62), 0.2)
    for i, c in enumerate(((60, 62, 70), (84, 60, 64), (60, 62, 70), (70, 92, 80))):
        person(L, x0 + 28 + i * 36, g - 45, 100, c, hat="cap", gown=True)
    person(L, x1 - 70, g - 45, 106, (56, 58, 66), hat="cap", gown=True, arm=(x1 - 42, g - 108))


def grad(L, x, g):
    L.poly([(x - 14, g + 14), (x - 12, g - 24), (x - 5, g - 33), (x + 6, g - 33), (x + 13, g - 22), (x + 15, g + 14)], (62, 64, 72), L.u(0.02, 0.25))
    for _ in range(12):
        q = L.u(-1, 1)
        L.line([(x + q * 11, g - 22 + L.u(0, 14)), (x + q * 13, g + 10)], (62, 64, 72), 0.25 + abs(q) * 0.3, 0.9)
    L.poly([(x + math.cos(a) * 7.5, g - 42 + math.sin(a) * 9) for a in np.linspace(0, math.tau, 16)], (206, 166, 138), 0.1)
    L.poly([(x + math.cos(a) * 8, g - 43 + math.sin(a) * 9) for a in np.linspace(math.pi * 0.7, math.tau * 1.05, 14)], L.r.choice([(88, 66, 50), (132, 98, 62), (60, 50, 46)]), 0.2)
    L.poly([(x - 16, g - 52), (x, g - 57), (x + 16, g - 52), (x, g - 47)], INK, 0)
    L.line([(x - 10, g - 52), (x - 13, g - 40)], (196, 164, 82), 0.1, 1.6)


def far_a():
    L = Layer(FAR_W, 23)

    def tint(x, near):
        X = x / 0.34
        c = mix((170, 150, 122) if near else (158, 160, 160), (150, 172, 140) if near else (156, 172, 172), spring(X))
        return mix(c, (222, 230, 238), winter(X) * 0.8)
    for y0, amp, hz, near in ((520, 58, 0.55, 0), (590, 34, 0.42, 1)):
        L.haze = hz
        ph = L.u(0, 6)
        f = [y0 + math.sin(x / 390 + ph) * amp + math.sin(x / 170 + ph * 2) * amp * 0.4 + math.sin(x / 61 + ph) * 4 for x in range(0, FAR_W + 40, 10)]
        for i in range(len(f) - 1):
            L.poly([(i * 10, f[i]), (i * 10 + 11, f[i + 1]), (i * 10 + 11, 760), (i * 10, 760)], tint(i * 10, near), 0.05)
        for _ in range(26000):
            x = L.u(0, FAR_W)
            t = f[int(x / 10)]
            q = L.u(0, 1) ** 1.5
            y = t + (740 - t) * q
            X = x / 0.34
            base = tint(x, near)
            if near and L.u(0, 1) < 0.5 * (1 - winter(X)):
                base = mix(base, L.r.choice(SPRING if spring(X) > 0.5 else GOLDS), 0.6)
            s = L.u(4, 10)
            L.line([(x - s * 0.5, y), (x, y - s), (x + s * 0.5, y)], base, 0.05 + L.u(0, 0.32), 1)
    save(L.finish(), "far")


# --- things close to the viewer: placed one by one by js/ride.js ---------------
def nears():
    def sprite(name, w, fn, seed):
        L = Layer(w, seed)
        fn(L)
        im = L.finish()
        save(im.crop((0, round(560 * FINAL), im.width, im.height)), "near-" + name, tile=False)

    def weeds(cols, seeds=None):
        def f(L):
            for _ in range(330):
                x = 330 + (L.r.random() + L.r.random() - 1) * 300
                hh, lean = L.u(50, 190) * (1 - abs(x - 330) / 480), L.u(-0.35, 0.45)
                pts = [(x + lean * hh * t * t, 1004 - hh * t) for t in np.linspace(0, 1, 7)]
                L.line(pts, L.r.choice(cols), L.u(0.1, 0.65), L.u(1.2, 2.8))
                if seeds and L.r.random() < 0.3:
                    ex, ey = pts[-1]
                    for _ in range(5):
                        a = L.u(0, 6.3)
                        L.poly([(ex + math.cos(a) * 5 + math.cos(b) * 4, ey + math.sin(a) * 5 + math.sin(b) * 3) for b in np.linspace(0, 6.3, 7)], L.r.choice(seeds), L.u(0, 0.25))
        return f

    def fence(L):
        wood = (142, 126, 110)
        for y in (820, 890):
            L.poly([(0, y), (660, y + 4), (660, y + 22), (0, y + 18)], wood, 0.25)
            for _ in range(260):
                x, q = L.u(0, 620), L.u(0, 1)
                L.line([(x, y + q * 18), (x + L.u(20, 60), y + q * 18 + 1)], wood, 0.2 + q * 0.45, 1)
        for x in (90, 350, 600):
            L.poly([(x - 15, 1000), (x - 14, 778), (x, 768), (x + 14, 778), (x + 15, 1000)], wood, 0.3)
            for _ in range(240):
                q, y = L.u(-1, 1), L.u(778, 980)
                L.line([(x + q * 13, y), (x + q * 13, y + L.u(12, 40))], wood, 0.38 + q * 0.3, 1)

    def bankf(L):
        pts = [(x, 1000 - 118 * math.sin(max(0, min(1, x / 800)) * math.pi) ** 0.8 - math.sin(x / 47) * 6) for x in range(0, 801, 20)]
        L.poly(pts + [(800, 1010), (0, 1010)], SNOW, 0.0)
        for _ in range(1800):
            x = L.u(20, 780)
            t = pts[int(x / 20)][1]
            y = t + (1000 - t) * L.u(0.04, 1)
            L.line([(x, y), (x + L.u(12, 50), y + L.u(-1, 5))], mix(SNOW, (150, 172, 198), 0.7), L.u(0, 0.14) + (x / 800) * 0.08, 1)
        for x in (210, 236, 560):
            L.line([(x, 930), (x + 8, 860), (x + 26, 800)], (120, 100, 84), 0.3, 3)
            L.line([(x + 8, 862), (x - 12, 818)], (120, 100, 84), 0.3, 2)

    def pinef(L):
        pine(L, 330, 1060, 470, 1, dark=0.14)
    sprite("weeds", 660, weeds([(168, 146, 92), (142, 134, 90), (186, 158, 96)]), 1)
    sprite("fence", 660, fence, 2)
    sprite("snow", 800, bankf, 3)
    sprite("pine", 660, pinef, 4)
    sprite("flowers", 660, weeds([(126, 150, 92), (146, 166, 100), (108, 138, 88)], [(240, 236, 226), (232, 190, 80), (206, 130, 150)]), 5)


# --- the sedan ------------------------------------------------------------------
def car():
    """A 1930s four-door sedan, facing right; 660 units wide, wheels on y = 500 of the sprite. Wheels turn on their own."""
    L = Layer(660, 9)
    P, dy = (86, 104, 96), 440                                     # deep green
    chrome = (206, 208, 208)

    def pt(pts):
        return [(x, y + dy) for x, y in pts]

    def curve(ctrl, n=10):
        out = []
        for i in range(len(ctrl) - 1):
            p0, p1, p2, p3 = ctrl[max(0, i - 1)], ctrl[i], ctrl[i + 1], ctrl[min(len(ctrl) - 1, i + 2)]
            for t in np.linspace(0, 1, n, endpoint=False):
                out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
        return out + [ctrl[-1]]

    def shade(poly, base, n, f, ln=(8, 26)):
        ys = [p[1] for p in poly]; xs = [p[0] for p in poly]
        m = Image.new("L", (int(660 * J.S), int(1000 * J.S)), 0)
        J.ImageDraw.Draw(m).polygon([(x * J.S, y * J.S) for x, y in poly], fill=255)
        px = m.load()
        for _ in range(n):
            x, y = L.u(min(xs), max(xs)), L.u(min(ys), max(ys))
            x2 = x + L.u(*ln)
            if x2 < 659 and px[int(x * J.S), int(y * J.S)] and px[int(x2 * J.S), int(y * J.S)]:
                v = (y - min(ys)) / (max(ys) - min(ys))
                L.line([(x, y), (x2, y + L.u(-0.6, 0.6))], base, max(0, f(x, v) + L.u(-0.04, 0.05)), 0.9)
    body = curve(pt([(52, 408), (46, 366), (56, 322), (92, 286), (132, 238), (190, 214), (270, 208), (334, 216), (366, 240), (386, 288), (430, 296), (520, 304), (566, 314), (576, 350), (574, 408), (52, 408)]))
    L.poly(body, P, 0.12)
    shade(body, P, 7200, lambda x, v: 0.05 + 0.34 * v ** 1.4 + 0.28 * math.exp(-((v - 0.46) / 0.05) ** 2) - 0.16 * math.exp(-((v - 0.36) / 0.05) ** 2) + max(0, (120 - x) / 120) * 0.25)
    L.line(body, P, 0.88, 1.8)
    # windows, driver
    glass = (188, 204, 208)
    w1 = curve(pt([(150, 282), (160, 250), (190, 234), (246, 229), (246, 284), (150, 284)]), 5)
    w2 = curve(pt([(260, 229), (326, 232), (348, 248), (364, 286), (260, 285)]), 5)
    for w in (w1, w2):
        L.poly(w, glass, 0.10)
    coat, skin = (122, 96, 78), (220, 180, 152)
    L.poly(pt([(284, 286), (288, 270), (302, 264), (322, 266), (334, 286)]), coat, 0.2)
    L.poly([(309 + math.cos(a) * 10, 252 + dy + math.sin(a) * 12.5) for a in np.linspace(0, math.tau, 20)], skin, 0.05)
    L.poly(pt([(318, 250), (322, 254), (318, 257)]), skin, 0.1)
    L.poly([(307 + math.cos(a) * 10.5, 248 + dy + math.sin(a) * 11) for a in np.linspace(math.pi * 0.62, math.tau * 0.96, 16)], (104, 76, 54), 0.15)
    L.line(pt([(299, 265), (318, 265)]), (74, 122, 88), 0.05, 5)
    L.line(pt([(344, 266), (336, 284)]), INK, 0.1, 3)
    for w in (w1, w2):
        for _ in range(3):
            x = L.u(min(p[0] for p in w) + 20, max(p[0] for p in w) - 26)
            L.line([(x, 278 + dy), (x + 22, 240 + dy)], (240, 244, 244), 0, 2.4)
        L.line(w + [w[0]], P, 0.85, 2.4)
    # doors, trim, handles
    for x0, x1 in ((252, 252), (146, 150), (372, 380)):
        L.line(pt([(x0, 290), (x1, 404)]), P, 0.72, 1.4)
    L.line(pt([(66, 300), (150, 292), (300, 292), (400, 302), (566, 318)]), chrome, 0.05, 2.4)
    L.line(pt([(66, 303), (150, 295), (300, 295), (400, 305), (566, 321)]), P, 0.8, 1)
    for x in (222, 268):
        L.line(pt([(x, 308), (x + 18, 308)]), chrome, 0.12, 4)
    for i in range(9):
        L.line(pt([(420 + i * 9, 326), (426 + i * 9, 366)]), P, 0.75, 1.6)
    # grille, lamp, bumpers, running board
    L.poly(pt([(566, 312), (590, 322), (594, 396), (572, 402)]), chrome, 0.18)
    for i in range(8):
        L.line(pt([(569, 322 + i * 10), (592, 328 + i * 9)]), chrome, 0.6, 1.2)
    # fenders
    for ctrl in ([(28, 422), (30, 376), (66, 332), (122, 322), (176, 346), (204, 404), (212, 424), (176, 424)],
                 [(388, 424), (418, 408), (446, 356), (498, 326), (552, 332), (580, 368), (586, 408), (566, 424)]):
        f = curve(pt(ctrl), 8)
        cx = sum(p[0] for p in ctrl) / len(ctrl)
        full = f + pt([(cx, 424)])
        L.poly(f, P, 0.18)
        shade(f, P, 2600, lambda x, v: 0.02 + 0.5 * v ** 1.2 - 0.12 * math.exp(-((v - 0.16) / 0.08) ** 2), (6, 16))
        L.line(f, P, 0.9, 1.8)
    L.poly(pt([(196, 408), (410, 408), (404, 424), (200, 424)]), (78, 80, 82), 0.35)
    L.line(pt([(196, 408), (410, 408)]), chrome, 0.15, 2.4)
    L.poly([(556 + math.cos(a) * 21, 330 + dy + math.sin(a) * 17) for a in np.linspace(0, math.tau, 24)], chrome, 0.16)
    L.poly([(568 + math.cos(a) * 9, 330 + dy + math.sin(a) * 16) for a in np.linspace(0, math.tau, 24)], (252, 244, 214), 0.0)
    L.line([(556 + math.cos(a) * 21, 330 + dy + math.sin(a) * 17) for a in np.linspace(0, math.tau, 24)], INK, 0.2, 1.4)
    L.poly(pt([(30, 356), (42, 356), (42, 370), (30, 370)]), (176, 60, 52), 0.08)
    for x0, x1 in ((594, 626), (8, 36)):
        L.line(pt([(x0, 412), (x1, 412)]), chrome, 0.15, 9)
        L.line(pt([(x0, 417), (x1, 417)]), chrome, 0.6, 2)
    # dark wheel wells
    for cx in (116, 508):
        L.poly([(cx + math.cos(a) * 57, 432 + dy + math.sin(a) * 60) for a in np.linspace(math.pi, math.tau, 24)], (40, 42, 44), 0.2)
    im = L.finish()
    save(im.crop((0, round((dy + 190) * FINAL), im.width, round((dy + 434) * FINAL))), "car", tile=False, q=88)

    W = Layer(120, 4)
    c, y0 = 60, 500

    def disc(r, col, dk):
        W.poly([(c + math.cos(a) * r, y0 + math.sin(a) * r) for a in np.linspace(0, math.tau, 60)], col, dk)
    disc(54, (58, 58, 60), 0.35)
    for _ in range(900):
        a, r = W.u(0, math.tau), W.u(40, 53)
        W.line([(c + math.cos(a) * r, y0 + math.sin(a) * r), (c + math.cos(a + 0.09) * r, y0 + math.sin(a + 0.09) * r)], (70, 70, 72), W.u(0.1, 0.6), 1)
    disc(41, (232, 228, 218), 0.05); disc(33, P, 0.2)
    for i in range(5):
        a = i / 5 * math.tau
        W.poly([(c + math.cos(a + d) * r, y0 + math.sin(a + d) * r) for d, r in ((-0.22, 28), (0.22, 28), (0.3, 19), (-0.3, 19))], (50, 58, 54), 0.4)
    disc(15, chrome, 0.12); disc(8, chrome, 0.4); disc(6, chrome, 0.02)
    im = W.finish()
    save(im.crop((0, round(440 * FINAL), im.width, round(560 * FINAL))), "wheel", tile=False, q=88)


# --- the harbour ------------------------------------------------------------------
WL = 640


def gabled(L, x, g, w, h, wall, roof=(150, 88, 74), timber=True):
    """A narrow north-German house with a stepped gable to the water."""
    if timber:
        L.wall(x, x + w, g - h, g, wall, "clap", 0.04)
    else:
        brick(L, x, x + w, g - h, g, wall, 0.04)
    n, gh = 5, w * 0.95
    pts = [(x - 3, g - h)]
    for i in range(n):
        pts += [(x - 3 + w * 0.5 * i / n, g - h - gh * (i + 1) / n), (x - 3 + w * 0.5 * (i + 1) / n, g - h - gh * (i + 1) / n)]
    right = [(2 * x + w - p[0], p[1]) for p in reversed(pts)]
    gable = pts + right
    L.poly(gable, wall, 0.12)
    for _ in range(int(w * 9)):
        q, v = L.u(-1, 1), L.u(0, 1)
        px, py = x + w / 2 + q * w * 0.5 * (1 - v), g - h - v * gh * 0.9
        L.line([(px, py), (px + 6, py)], wall, 0.12 + max(0, q) * 0.25 + L.u(0, 0.1), 0.9)
    L.line(gable + [gable[0]], wall, 0.78, 1.6)
    wood = (92, 72, 60)
    if timber:
        for i in range(5):
            L.line([(x + w * i / 4, g), (x + w * i / 4, g - h)], wood, 0.35, 4)
        for i in range(int(h / 58) + 1):
            L.line([(x, g - i * 58), (x + w, g - i * 58)], wood, 0.35, 4)
        for i in range(4):
            a, b = x + w * i / 4, x + w * (i + 1) / 4
            L.line([(a, g - 58), (b, g)] if i % 2 else [(b, g - 58), (a, g)], wood, 0.4, 3)
    for r in range(max(1, int(h / 62))):
        for i in range(max(2, int(w / 44))):
            m = max(2, int(w / 44))
            cx = x + w * (i + 0.5) / m
            L.window(cx - 9, g - h + 12 + r * 58, 18, 32, 2, 3)
    L.window(x + w / 2 - 9, g - h - gh * 0.45, 18, 28, 2, 3)


def main_b():
    L = Layer(B_W, 88)
    u = L.u
    stone = (164, 160, 154)
    # quay
    L.poly([(-10, 590), (2350, 590), (2350, WL), (-10, WL)], stone, 0.2)
    y = 592
    while y < WL:
        x = u(-30, 0)
        while x < 2350:
            w = u(26, 60)
            L.poly([(max(0, x) + 1, y + 1), (min(2350, x + w) - 1, y + 1), (min(2350, x + w) - 1, y + 14), (max(0, x) + 1, y + 14)], stone, 0.10 + u(0, 0.32))
            x += w
        y += 16
    L.line([(0, 590), (2350, 590)], stone, 0.1, 6); L.line([(0, 595), (2350, 595)], stone, 0.8, 1.4)
    L.haze = 0.4
    x = -30
    while x < 2250:
        gabled(L, x, 586, u(90, 140), u(190, 280), L.r.choice([(196, 184, 160), (180, 150, 130), (170, 172, 164)]), timber=L.r.random() < 0.4)
        x += u(110, 170)
    L.haze = 0.0
    steeple(L, 960, 588)
    for x, w, h, c, t in ((20, 150, 196, (214, 200, 168), True), (200, 130, 230, (170, 104, 84), False), (360, 160, 180, (204, 196, 176), True), (560, 140, 240, (186, 146, 116), False),
                          (730, 150, 190, (222, 212, 186), True), (1130, 150, 210, (168, 100, 82), False), (1310, 170, 176, (208, 196, 164), True), (1520, 130, 226, (190, 170, 140), False)):
        gabled(L, x, 590, w, h, c, timber=t)
    # crane, warehouse, watchtower
    brick(L, 1720, 1990, 430, 590, (142, 92, 78), 0.06)
    L.roof([(1708, 434), (1734, 366), (1976, 366), (2002, 434)], (98, 96, 98))
    for i in range(4):
        L.window(1744 + i * 62, 470, 30, 46, 3, 4)
    iron = (78, 82, 88)
    for a, b in (((2080, 590), (2110, 330)), ((2160, 590), (2130, 330)), ((2120, 340), (2280, 250)), ((2120, 340), (2070, 300)), ((2070, 300), (2280, 250))):
        L.line([a, b], iron, 0.4, 5)
    for i in range(7):
        t0, t1 = i / 7, (i + 1) / 7
        L.line([(2080 + 30 * t0, 590 - 260 * t0), (2160 - 30 * t1, 590 - 260 * t1)], iron, 0.5, 2)
        L.line([(2160 - 30 * t0, 590 - 260 * t0), (2080 + 30 * t1, 590 - 260 * t1)], iron, 0.5, 2)
    L.line([(2276, 252), (2276, 470)], iron, 0.5, 1.6)
    wood = (112, 98, 86)
    for x in range(2380, 2960, 58):
        L.poly([(x - 6, 584), (x + 6, 584), (x + 6, WL + 6), (x - 6, WL + 6)], wood, 0.42)
    L.poly([(2340, 588), (2960, 588), (2960, 600), (2340, 600)], wood, 0.3)
    for x in range(2340, 2960, 11):
        L.line([(x, 588), (x, 599)], wood, 0.7, 0.9)
    tx = 2820
    for s in (-1, 1):
        L.line([(tx + s * 44, 590), (tx + s * 26, 400)], wood, 0.45, 7)
    for i in range(4):
        L.line([(tx - 42 + i * 4, 580 - i * 45), (tx + 38 - i * 4, 540 - i * 45)], wood, 0.5, 3.4)
        L.line([(tx + 42 - i * 4, 580 - i * 45), (tx - 38 + i * 4, 540 - i * 45)], wood, 0.5, 3.4)
    L.wall(tx - 42, tx + 42, 330, 402, wood, "board", 0.16)
    L.poly([(tx - 34, 340), (tx + 34, 340), (tx + 34, 368), (tx - 34, 368)], (226, 204, 150), 0.12)
    L.poly([(tx - 54, 332), (tx, 296), (tx + 54, 332)], (84, 84, 88), 0.3)
    person(L, tx - 8, 404, 64, (92, 96, 88))
    for px in (2460, 2540, 2700):
        person(L, px, 588, 74, (96, 100, 90), face=1, stride=0.7, hat="wool")
        L.line([(px + 4, 560), (px + 34, 545)], INK, 0.1, 3)
    # breakwater and light
    for i in range(34):
        L.rock(3660 + i * 17 + u(-8, 8), WL + 5, u(44, 96), u(24, 54) * (1.25 if 8 < i < 26 else 0.8), (150, 150, 150))
    L.lighthouse(3940, 602, 300)
    # the free shore at dawn
    L.haze = 0.2
    pts = [(5000, WL), (5200, 624), (5500, 606), (5900, 596), (B_W + 10, 588)]
    L.bank(pts, WL, (168, 160, 126), 0.12)
    x = 5380
    while x < B_W + 40:
        g = 606 - (x - 5380) * 0.014
        (pine(L, x, g + 4, u(110, 190)) if L.r.random() < 0.6 else L.tree(x, g + 4, u(120, 180), L.r.choice(GREENS)))
        x += u(46, 100)
    L.house(5800, 606, 150, 72, (168, 84, 70), "board", (112, 108, 106), door=WHITE, rh=54)
    L.house(6060, 604, 130, 66, WHITE, "clap", (150, 88, 74), rh=50)
    save(L.finish(WL, 0.6), "harbor")


def steeple(L, x, g):
    b = (160, 100, 84)
    brick(L, x, x + 110, g - 330, g, b, 0.06)
    for y in (g - 300, g - 200):
        L.window(x + 38, y, 34, 58, 2, 5)
    cop = (118, 146, 134)
    sp = [(x - 8, g - 328), (x + 30, g - 400), (x + 55, g - 540), (x + 80, g - 400), (x + 118, g - 328)]
    L.poly(sp, cop, 0.15)
    for _ in range(1500):
        v, q = L.u(0, 1), L.u(-1, 1)
        hw = 63 * (1 - v / 0.34 * 0.6) if v < 0.34 else 25 * (1 - v) / 0.66
        y = g - 328 - 212 * v
        L.line([(x + 55 + q * hw, y), (x + 55 + q * hw * 1.05, y + 10)], cop, 0.15 + max(0, q) * 0.5, 0.9)
    L.line(sp, cop, 0.8, 1.4)


def far_b():
    L = Layer(BFAR_W, 29, haze=0.45)
    for y0, amp, c in ((560, 24, (132, 146, 160)), (590, 12, (112, 128, 138))):
        ph = L.u(0, 6)
        pts = [(x, min(604, y0 + math.sin(x / 300 + ph) * amp + math.sin(x / 90) * 5)) for x in range(-20, BFAR_W + 40, 20)]
        L.poly(pts + [(BFAR_W + 40, 606), (-20, 606)], c, 0.1)
        for _ in range(9000):
            x = L.u(0, BFAR_W)
            t = pts[int((x + 20) / 20)][1]
            y = t + (606 - t) * L.u(0, 1)
            L.line([(x, y), (x + 5, y - 7)], c, L.u(0.05, 0.4), 1)
    save(L.finish(605, 0.35, 90), "harbor-far")


def launch():
    """The motorboat: Charlie at the tiller, Frieda and her parents; facing right, waterline at the bottom edge."""
    L = Layer(620, 6)
    hull, wood = (186, 152, 112), (128, 92, 66)

    def top(x):
        t = (x - 50) / 520
        return 742 - 44 * max(0, t - 0.35) ** 1.6 * 2.1
    people = [(150, 780, 178, (122, 96, 78), None, False), (262, 780, 158, (150, 84, 88), None, True), (344, 776, 160, (92, 98, 110), "fedora", False), (408, 772, 146, (108, 104, 92), None, True)]
    for i, (x, g, h, c, hat, sk) in enumerate(people):
        hy = g - h * 0.72
        L.poly([(x - 27, g), (x - 25, hy + 40), (x - 12, hy + 25), (x + 12, hy + 25), (x + 26, hy + 40), (x + 28, g)], c, 0.14)
        for _ in range(420):
            q, y = L.u(-1, 1), L.u(hy + 34, g - 8)
            L.line([(x + q * 23, y), (x + q * 23 + 1, y + L.u(6, 16))], c, 0.16 + q * 0.28 + L.u(-0.08, 0.1), 0.9)
        L.poly([(x + 3 + math.cos(a) * 14, hy + 9 + math.sin(a) * 17) for a in np.linspace(0, math.tau, 24)], (222, 184, 156), 0.04)
        L.poly([(x + 15, hy + 7), (x + 21, hy + 12), (x + 15, hy + 15)], (222, 184, 156), 0.08)
        L.poly([(x - 8 + L.u(0, 1), hy + 24), (x - 6, hy + 12), (x + 3, hy + 20)], (222, 184, 156), 0.25)
        hair = [(104, 76, 54), (196, 158, 96), (120, 116, 112), (150, 142, 136)][i]
        L.poly([(x + math.cos(a) * 16, hy + 5 + math.sin(a) * 16) for a in np.linspace(math.pi * 0.55, math.tau * 0.93, 18)], hair, 0.15)
        if i == 1:                                               # Frieda's hair in the wind
            for k in range(26):
                yy = hy + L.u(-2, 20)
                L.line([(x - 8, yy), (x - 30, yy + L.u(-3, 7)), (x - 48 - L.u(0, 16), yy + L.u(-8, 9))], hair, L.u(0.05, 0.4), 2)
        if i == 3:
            L.poly([(x + math.cos(a) * 17, hy + 5 + math.sin(a) * 18) for a in np.linspace(math.pi * 0.5, math.tau * 0.95, 18)], (150, 100, 96), 0.1)
            L.line([(x + 2, hy + 25), (x + 14, hy + 21)], (150, 100, 96), 0.3, 6)
        if hat:
            L.poly([(x - 11, hy - 14), (x + 13, hy - 14), (x + 16, hy - 1), (x - 14, hy - 1)], (92, 86, 82), 0.15)
            L.line([(x - 23, hy), (x + 25, hy)], (92, 86, 82), 0.45, 5)
    L.line([(166, 706), (132, 730), (92, 732)], (122, 96, 78), 0.4, 13)
    L.line([(98, 733), (62, 726)], wood, 0.3, 6)
    L.poly([(34, 700), (62, 700), (66, 738), (32, 738)], (92, 98, 102), 0.2)
    L.poly([(36, 700), (60, 700), (56, 690), (40, 690)], (92, 98, 102), 0.45)
    L.poly([(42, 738), (56, 738), (54, 830), (44, 830)], (92, 98, 102), 0.45)
    sheer = [(x, top(x)) for x in range(56, 581, 7)]
    side = sheer + [(566, 756), (536, 806), (500, 832), (70, 832)]
    L.poly(side, hull, 0.08)
    for _ in range(6000):
        x = L.u(62, 560)
        t = top(x)
        bot = 832 if x < 500 else 832 - (x - 500) ** 1.25 * 0.6
        v = L.u(0, 1)
        y = t + (bot - t) * v
        L.line([(min(x, np.interp(y, (700, 756, 806, 832), (576, 564, 534, 498)) - 3), y), (min(np.interp(y, (700, 756, 806, 832), (576, 564, 534, 498)), x + L.u(8, 30)), y - (0 if x < 340 else 2.2) * (1 - v))], hull, 0.06 + v ** 1.5 * 0.46 + L.u(-0.05, 0.06), 0.9)
    for k in (0.24, 0.48, 0.72):
        L.line([(x, top(x) + (832 - top(x)) * k) for x in range(62, 545, 14)], hull, 0.55, 1.1)
    L.line([(x, y + 3) for x, y in sheer], wood, 0.2, 8); L.line([(x, y - 1) for x, y in sheer], wood, 0.7, 1.6)
    L.line([(580, top(580)), (566, 756), (536, 806), (500, 832)], wood, 0.5, 4)
    L.line([(56, 742), (70, 832)], wood, 0.55, 4)
    im = L.finish()
    save(im.crop((0, round(560 * FINAL), im.width, round(822 * FINAL))), "launch", tile=False, q=88)


def sky_b():
    J.sky()


PARTS = {f.__name__: f for f in (main_a, far_a, nears, car, main_b, far_b, launch, sky_b)}


def run(n):
    PARTS[n]()


if __name__ == "__main__":
    with Pool(4) as p:
        p.map(run, sys.argv[1:] or list(PARTS), chunksize=1)
