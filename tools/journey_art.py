#!/usr/bin/env python3
"""
Draws "The Journey": a long, full-screen world to sail past, in shaded pencil over watercolor.

    python3 -E tools/journey_art.py            # writes assets/journey/*.webp

Original artwork, generated here. Unlike the line drawings in draw_scenes.py, everything is built from
thousands of small marks whose darkness follows one light (upper left), so forms read as solid.
World units: 1000 = the full height of the screen. Needs Pillow, numpy and cwebp.
"""
import math
import os
import random
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "journey"))
S = 2.0            # drawing pixels per unit
FINAL = 1.3        # saved pixels per unit
H = 1000
TILE = 1600        # units per saved tile
INK = (44, 46, 52)
PAPER = (245, 243, 238)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def ic(c):
    return tuple(int(max(0, min(255, v))) for v in c)


class Layer:
    def __init__(self, width, seed, ink=INK, haze=0.0):
        self.w = width
        self.r = random.Random(seed)
        self.seed = seed
        self.img = Image.new("RGBA", (int(width * S), int(H * S)), PAPER + (0,))
        self.d = ImageDraw.Draw(self.img)
        self.ink = ink
        self.haze = haze        # distance: everything pales toward the sky

    def u(self, a, b):
        return self.r.uniform(a, b)

    def tone(self, base, dark):
        c = mix(mix(base, (188, 186, 180), 0.26), self.ink, dark)
        return ic(mix(c, (226, 232, 236), self.haze)) + (255,)

    def poly(self, pts, base, dark=0.0):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=self.tone(base, dark))

    def line(self, pts, base, dark, w=1.0):
        self.d.line([(x * S, y * S) for x, y in pts], fill=self.tone(base, dark), width=max(1, round(w * S)), joint="curve")

    def sketch(self, x1, y1, x2, y2, base, dark, w=1.0, wob=0.8):
        """A pencil line that bows and breaks slightly."""
        n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 26))
        pts = [(x1 + (x2 - x1) * i / n + self.u(-wob, wob) * 0.5, y1 + (y2 - y1) * i / n + self.u(-wob, wob) * 0.5) for i in range(n + 1)]
        self.line(pts, base, dark * self.u(0.8, 1.1), w)

    # --- foliage ---------------------------------------------------------
    def clump(self, cx, cy, r, base, shade, leaf=3.2):
        n = 15
        ph = self.u(0, 6)
        edge = []
        for i in range(n * 3):
            a = i / (n * 3) * math.tau
            k = r * (0.9 + 0.11 * abs(math.sin(a * n / 2 + ph)) + self.u(-0.05, 0.05))
            edge.append((cx + math.cos(a) * k * 1.12, cy + math.sin(a) * k * 0.86))
        self.poly(edge, base, 0.10 + shade * 0.5)
        marks = int(r * r * 0.34)
        for _ in range(marks):
            a, q = self.u(0, math.tau), math.sqrt(self.u(0, 1)) * 1.04
            nx, ny = math.cos(a) * q, math.sin(a) * q
            x, y = cx + nx * r * 1.12, cy + ny * r * 0.86
            lit = -(nx * 0.55 + ny * 0.85)                     # 1 = facing the light
            dk = 0.30 - lit * 0.34 + shade * 0.55 + self.u(-0.13, 0.13)
            if lit > 0.35 and self.r.random() < 0.55:
                self.leaf(x, y, leaf, mix(base, PAPER, 0.42), 0.02)
            else:
                self.leaf(x, y, leaf, base, dk)

    def leaf(self, x, y, s, base, dk):
        a = self.u(0.1, 1.2)
        s *= self.u(0.7, 1.4)
        c, n = math.cos(a) * s, math.sin(a) * s
        self.line([(x - c, y - n * 0.2), (x, y + s * 0.5), (x + c, y - n * 0.3)], base, dk, 0.9)

    def tree(self, x, g, h, base, spread=0.62, dark=0.0):
        """A broad summer tree: trunk, limbs, then clumps painted back to front."""
        w = h * spread
        trunk = mix((126, 108, 92), base, 0.15)
        tw = h * 0.032
        lean = self.u(-0.05, 0.05) * h
        top = g - h * 0.5
        self.poly([(x - tw * 2.1, g + 3), (x - tw * 1.05, g - h * 0.05), (x + lean * 0.5 - tw * 0.75, g - h * 0.25), (x + lean - tw * 0.5, top),
                   (x + lean + tw * 0.5, top), (x + lean * 0.5 + tw * 0.75, g - h * 0.25), (x + tw * 1.1, g - h * 0.05), (x + tw * 2.3, g + 3)], trunk, 0.32)
        for _ in range(int(h * 0.7)):
            t, q = self.u(0, 1), self.u(-0.9, 0.9)
            xx, yy = x + lean * t + q * tw * (1.1 - 0.5 * t), g - t * h * 0.5
            self.line([(xx, yy), (xx - lean * 0.03, min(g, yy + self.u(8, 20)))], trunk, 0.42 + q * 0.3 + self.u(-0.1, 0.1), 0.8)
        for side in (-1, 1, -0.5, 0.6):                        # limbs reaching into the leaves
            y0 = g - h * self.u(0.26, 0.36)
            ex, ey = x + side * w * self.u(0.2, 0.32), g - h * self.u(0.5, 0.6)
            self.line([(x + lean * 0.6, y0), ((x + ex) / 2 + side * 3, (y0 + ey) / 2 + 6), (ex, ey)], trunk, 0.5, tw * 0.55)
        lobes = [(self.u(-0.55, 0.55), self.u(-0.75, 0.2), self.u(0.4, 0.62)) for _ in range(6)] + [(-0.5, 0.25, 0.42), (0.52, 0.22, 0.42), (0, -0.55, 0.45)]
        cl = []
        for lx, ly, lr in lobes:
            for _ in range(int(7 + h * 0.022)):
                a, q = self.u(0, math.tau), math.sqrt(self.u(0, 1))
                cx, cy = lx + math.cos(a) * q * lr, ly + math.sin(a) * q * lr * 0.8
                if cy > 0.62 or (cy > 0.35 and abs(cx) < 0.2):
                    continue
                cl.append((cx, cy, self.u(0.11, 0.19), lx, ly))
        cl.sort(key=lambda c: c[1] * 0.6 + self.u(-0.3, 0.3))
        cyc = g - h * 0.60
        for cx, cy, q, lx, ly in cl:
            sh = max(0, 0.14 + (cx * 0.30 + cy * 0.45) * 0.5 + ((cx - lx) * 0.35 + (cy - ly) * 0.75) * 0.42) + dark
            self.clump(x + lean * 0.7 + cx * w * 0.46, cyc + cy * h * 0.36, h * q * 0.60, base, sh)

    def cedar(self, x, g, h, base, dark=0.05):
        """A narrow red cedar, a Long Island native."""
        n = int(h / 13)
        rows = []
        for i in range(n):
            t = i / (n - 1)
            half = h * 0.15 * math.sin(min(1, t * 1.25 + 0.06) * math.pi * 0.55) * (1 - 0.25 * max(0, t - 0.8) * 5)
            for _ in range(1 + int(half / 9)):
                rows.append((self.u(-half, half) * 0.75, g - h + t * h * 0.97, 7 + half * 0.36))
        for dx, y, r in rows:
            self.clump(x + dx, y, r, base, 0.22 + dark + dx / (h * 0.15) * 0.22, leaf=2.6)

    def bush(self, x, g, r, base, dark=0.05):
        for _ in range(7):
            dx = self.u(-1, 1)
            self.clump(x + dx * r, g - r * self.u(0.25, 0.75) * (1 - abs(dx) * 0.4), r * self.u(0.35, 0.55), base, 0.2 + dx * 0.15 + dark, leaf=2.6)

    def grass(self, x0, x1, y, n, base, hgt=(8, 22), dk=(0.15, 0.6), w=0.9):
        for _ in range(n):
            x = self.u(x0, x1)
            yy = y(x) if callable(y) else y
            yy += self.u(-2, 6)
            hh, lean = self.u(*hgt), self.u(-0.35, 0.45)
            self.line([(x, yy), (x + lean * hh * 0.4, yy - hh * 0.6), (x + lean * hh, yy - hh)], base, self.u(*dk), w)

    # --- rock and ground ---------------------------------------------------
    def rock(self, cx, g, w, h, base=(178, 172, 163)):
        n = 11
        pts = []
        for i in range(n + 1):
            a = math.pi + math.pi * i / n
            pts.append((cx + math.cos(a) * w / 2 * self.u(0.9, 1.05), g + math.sin(a) * h * self.u(0.8, 1.08)))
        self.poly(pts, base, 0.12)
        mask = Image.new("L", (int(w * 1.2 * S), int(h * 1.3 * S)), 0)
        ox, oy = cx - w * 0.6, g - h * 1.2
        ImageDraw.Draw(mask).polygon([((x - ox) * S, (y - oy) * S) for x, y in pts], fill=255)
        keep = self.img.copy() if False else None
        px = mask.load()

        def inside(x, y):
            i, j = int((x - ox) * S), int((y - oy) * S)
            return 0 <= i < mask.width and 0 <= j < mask.height and px[i, j] > 0
        ridge = self.u(-0.15, 0.1)
        for _ in range(int(w * h * 0.085)):
            x, y = self.u(cx - w / 2, cx + w / 2), self.u(g - h, g)
            nx, ny = (x - cx) / (w / 2), (y - (g - h)) / h
            face = nx - ridge - (ny - 0.4) * 0.25 + 0.12 * math.sin(ny * 9 + cx)
            dk = (0.10 if face < 0 else 0.38) + ny * 0.22 + self.u(-0.12, 0.12)
            ln = self.u(4, 11)
            x2, y2 = x + ln * (0.35 if face > 0 else 0.8), y + ln * (0.95 if face > 0 else 0.35)
            if inside(x, y) and inside(x2, y2):
                self.line([(x, y), (x2, y2)], base, dk, 0.8)
        for _ in range(max(1, int(w / 40))):
            x, y = cx + self.u(-0.3, 0.3) * w, g - h * self.u(0.5, 0.85)
            crack = [(x, y)]
            for _ in range(5):
                x, y = x + self.u(-7, 9), y + self.u(6, h * 0.14 + 6)
                if inside(x, y):
                    crack.append((x, y))
            if len(crack) > 1:
                self.line(crack, base, 0.75, 1.0)
        self.line(pts, base, 0.72, 1.1)

    def bank(self, pts, water, base, dark=0.1):
        """Sloping ground from a top edge down to the waterline."""
        self.poly(pts + [(pts[-1][0], water), (pts[0][0], water)], base, dark)
        x0, x1 = pts[0][0], pts[-1][0]

        def top(x):
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                if ax <= x <= bx:
                    return ay + (by - ay) * (x - ax) / max(1, bx - ax)
            return water
        for _ in range(int((x1 - x0) * 1.6)):
            x = self.u(x0, x1)
            t = top(x)
            if t >= water - 2:
                continue
            q = self.u(0, 1) ** 0.8
            y = t + (water - t) * q
            ln = self.u(8, 26)
            self.line([(x, y), (x + ln * 0.5, y + self.u(-1, 2)), (x + ln, min(water, y + self.u(-1, 4)))], base, 0.08 + q * 0.42 + self.u(-0.08, 0.1), 0.8)
        return top

    # --- buildings ----------------------------------------------------------
    def wall(self, x0, x1, y0, y1, base, kind, dark=0.0):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], base, 0.06 + dark)
        w = x1 - x0
        if kind == "shingle":
            y, row = y0, 0
            while y < y1:
                x = x0 - self.u(0, 9)
                while x < x1:
                    sw = self.u(4.5, 8)
                    a, b = max(x0, x), min(x1, x + sw)
                    if b > a:
                        t = self.u(0, 1) ** 2 * 0.15 + dark + 0.14 * math.exp(-(y - y0) / 14) + 0.10 * (a - x0) / w
                        self.poly([(a, y), (b, y), (b, min(y1, y + 9)), (a, min(y1, y + 9))], base, 0.05 + t)
                        self.line([(b, y), (b, min(y1, y + 9))], base, 0.30 + dark, 0.6)
                    x += sw
                if y > y0:
                    self.sketch(x0, y, x1, y, base, 0.48 + dark, 0.8, 0.6)
                y += 9
        else:
            step = 9 if kind == "board" else 7
            if kind == "board":
                x = x0
                while x < x1:
                    b = min(x1, x + step)
                    t = self.u(0, 0.22) + dark
                    self.poly([(x, y0), (b, y0), (b, y1), (x, y1)], base, 0.05 + t)
                    for _ in range(3):
                        gx, gy = self.u(x, b), self.u(y0, y1 - 20)
                        self.line([(gx, gy), (gx, min(y1, gy + self.u(20, 70)))], base, 0.3 + t, 0.6)
                    self.sketch(x, y0, x, y1, base, 0.55 + dark, 0.8, 0.5)
                    x += step
            else:
                y = y0
                while y < y1:
                    self.sketch(x0, y, x1, y, base, 0.30 + dark, 0.8, 0.5)
                    self.line([(x0, y + 1.6), (x1, y + 1.6)], base, 0.14 + dark, 0.8)
                    y += step
        for i in range(int(w * 1.1)):                          # the eave's shadow
            x = self.u(x0, x1)
            self.line([(x, y0), (min(x1, x + 4), y0 + self.u(8, 20))], base, 0.42 + dark, 0.8)
        self.line([(x0, y0), (x0, y1)], base, 0.7, 1.1)
        self.line([(x1, y0), (x1, y1)], base, 0.8, 1.2)

    def roof(self, pts, base, dark=0.0):
        """pts: bottom-left, top-left, top-right, bottom-right."""
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = pts
        self.poly(pts, base, 0.18 + dark)
        n = int((ay - by) / 8)
        for i in range(n):
            t, t2 = i / n, (i + 1) / n
            y, y2 = by + (ay - by) * t, by + (ay - by) * t2
            l, r = bx + (ax - bx) * t, cx + (dx - cx) * t
            x = l - self.u(0, 8)
            while x < r:
                sw = self.u(6, 11)
                a, b = max(l, x), min(r, x + sw)
                if b > a:
                    self.poly([(a, y), (b, y), (b, y2), (a, y2)], base, 0.08 + self.u(0, 0.4) ** 1.5 + dark + 0.08 * t)
                    self.line([(b, y), (b, y2)], base, 0.6 + dark, 0.7)
                x += sw
            self.sketch(l, y2, r, y2, base, 0.66 + dark, 0.9, 0.7)
        self.line(pts + [pts[0]], base, 0.82, 1.3)

    def window(self, x, y, w, h, cols=2, rows=3, shutters=None):
        if shutters:
            for sx in (x - w * 0.5 - 2, x + w + 2):
                self.poly([(sx, y), (sx + w * 0.5, y), (sx + w * 0.5, y + h), (sx, y + h)], shutters, 0.15)
                yy = y + 3
                while yy < y + h - 2:
                    self.line([(sx + 2, yy), (sx + w * 0.5 - 2, yy)], shutters, 0.55, 0.7)
                    yy += 3.6
        self.poly([(x - 3, y - 4), (x + w + 3, y - 4), (x + w + 3, y + h + 4), (x - 3, y + h + 4)], (240, 238, 232), 0.03)
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], (104, 118, 128), 0.42)
        self.poly([(x, y), (x + w * 0.7, y), (x, y + h * 0.6)], (150, 166, 176), 0.10)
        for c in range(1, cols):
            self.line([(x + w * c / cols, y), (x + w * c / cols, y + h)], (240, 238, 232), 0.05, 1.3)
        for r in range(1, rows):
            self.line([(x, y + h * r / rows), (x + w, y + h * r / rows)], (240, 238, 232), 0.05, 1.3)
        self.line([(x - 3, y - 4), (x + w + 3, y - 4), (x + w + 3, y + h + 4), (x - 3, y + h + 4), (x - 3, y - 4)], PAPER, 0.62, 0.8)
        self.line([(x - 5, y + h + 5), (x + w + 5, y + h + 5)], PAPER, 0.7, 1.4)

    def chimney(self, x, y, w, h):
        b = (168, 112, 94)
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], b, 0.15)
        yy, k = y, 0
        while yy < y + h:
            xx = x - (4 if k % 2 else 0)
            while xx < x + w:
                a, c = max(x, xx), min(x + w, xx + 8)
                if c > a:
                    self.poly([(a, yy), (c, yy), (c, min(y + h, yy + 4)), (a, min(y + h, yy + 4))], b, self.u(0.05, 0.35) + (a - x) / w * 0.25)
                xx += 8.8
            yy += 5
            k += 1
        self.poly([(x - 3, y - 5), (x + w + 3, y - 5), (x + w + 3, y + 1), (x - 3, y + 1)], b, 0.35)
        self.line([(x, y), (x, y + h)], b, 0.7, 1)
        self.line([(x + w, y), (x + w, y + h)], b, 0.8, 1.1)

    def house(self, x, g, w, h, wall, kind="shingle", roof=(128, 122, 118), shutters=None, door=(74, 98, 112), rh=None):
        rh = rh or h * 0.72
        top = g - h
        self.chimney(x + w * 0.44, top - rh - 26, 30, 60)
        self.wall(x, x + w, top, g, wall, kind)
        self.roof([(x - 12, top + 4), (x + 14, top - rh), (x + w - 14, top - rh), (x + w + 12, top + 4)], roof)
        n = max(2, int(w / 95))
        for i in range(n):
            cx = x + w * (i + 0.5) / n
            if n % 2 and i == n // 2:
                self.poly([(cx - 17, g - 74), (cx + 17, g - 74), (cx + 17, g), (cx - 17, g)], (238, 236, 230), 0.05)
                self.poly([(cx - 13, g - 70), (cx + 13, g - 70), (cx + 13, g), (cx - 13, g)], door, 0.15)
                for k in range(3):
                    self.line([(cx - 9, g - 64 + k * 21), (cx + 9, g - 64 + k * 21), (cx + 9, g - 48 + k * 21), (cx - 9, g - 48 + k * 21), (cx - 9, g - 64 + k * 21)], door, 0.6, 0.8)
            else:
                self.window(cx - 14, top + h * 0.28, 28, min(48, h * 0.44), shutters=shutters)

    def lighthouse(self, x, g, h):
        white = (238, 236, 230)
        b, t = h * 0.105, h * 0.068
        top = g - h * 0.80
        self.poly([(x - b, g), (x - t, top), (x + t, top), (x + b, g)], white, 0.03)
        for _ in range(int(h * 9)):
            v, q = self.u(0, 1), self.u(-1, 1)
            hw = b + (t - b) * v
            y = g + (top - g) * v
            dk = 0.02 + max(0, q + 0.25) ** 1.7 * 0.38 + (0.12 if q < -0.88 else 0)
            self.line([(x + q * hw, y), (x + q * hw, min(g, y + self.u(8, 26)))], white, dk + self.u(-0.03, 0.06), 0.8)
        for v in np.arange(0.06, 1, 0.075):
            hw = b + (t - b) * v
            y = g + (top - g) * v
            self.line([(x + hw * k, y + (1 - k * k) * 3) for k in np.linspace(-1, 1, 9)], white, 0.22, 0.8)
        self.line([(x - b, g), (x - t, top)], white, 0.6, 1.1)
        self.line([(x + b, g), (x + t, top)], white, 0.8, 1.3)
        for v, q in ((0.2, -0.1), (0.48, -0.1), (0.75, -0.1)):
            self.window(x + q * b - 6, g + (top - g) * v - 12, 13, 24, 2, 2)
        dk = (70, 74, 80)
        gw = t * 1.7
        self.poly([(x - gw, top), (x - t, top + 14), (x + t, top + 14), (x + gw, top)], dk, 0.3)
        self.poly([(x - gw, top - 5), (x + gw, top - 5), (x + gw, top + 1), (x - gw, top + 1)], dk, 0.45)
        for k in np.linspace(-1, 1, 11):
            self.line([(x + k * gw, top - 5), (x + k * gw, top - 24)], dk, 0.4, 0.9)
        self.line([(x - gw, top - 24), (x + gw, top - 24)], dk, 0.5, 1.5)
        lw, lh = t * 0.92, h * 0.095
        self.poly([(x - lw, top - 5), (x + lw, top - 5), (x + lw, top - 5 - lh), (x - lw, top - 5 - lh)], (226, 214, 168), 0.06)
        self.poly([(x + lw * 0.2, top - 5), (x + lw, top - 5), (x + lw, top - 5 - lh), (x + lw * 0.2, top - 5 - lh)], (190, 186, 164), 0.25)
        for k in (-1, -0.5, 0, 0.5, 1):
            self.line([(x + k * lw, top - 5), (x + k * lw, top - 5 - lh)], dk, 0.5, 1.3)
        ry = top - 5 - lh
        red = (158, 74, 62)
        dome = [(x + math.cos(a) * lw * 1.25, ry - math.sin(a) * lw * 1.0) for a in np.linspace(0, math.pi, 16)]
        self.poly(dome, red, 0.12)
        for a in np.linspace(0.05, math.pi - 0.05, 40):
            self.line([(x + math.cos(a) * lw * 1.22, ry), (x + math.cos(a) * lw * 0.5, ry - math.sin(a) * lw * 0.9)], red, 0.15 + max(0, math.cos(a)) * 0.45, 0.9)
        self.line(dome, red, 0.8, 1.1)
        self.poly([(x - 3, ry - lw * 1.2), (x + 3, ry - lw * 1.2), (x + 3, ry - lw * 0.95), (x - 3, ry - lw * 0.95)], dk, 0.5)

    def dock(self, x0, x1, y, water):
        wood = (164, 150, 132)
        x = x0 + 12
        while x < x1:
            self.poly([(x - 5, y - 14), (x + 5, y - 14), (x + 5, water + 4), (x - 5, water + 4)], wood, 0.28)
            for _ in range(26):
                q = self.u(-1, 1)
                yy = self.u(y - 14, water)
                self.line([(x + q * 5, yy), (x + q * 5, min(water + 4, yy + self.u(6, 18)))], wood, 0.35 + q * 0.28, 0.7)
            self.line([(x - 5, water - 10), (x + 5, water - 10)], (70, 82, 70), 0.4, 6)
            x += 62
        self.poly([(x0, y), (x1, y), (x1, y + 9), (x0, y + 9)], wood, 0.2)
        x = x0
        while x < x1:
            self.line([(x, y), (x, y + 8)], wood, 0.65, 0.8)
            x += self.u(9, 12)
        self.line([(x0, y), (x1, y)], wood, 0.5, 1.2)
        self.line([(x0, y + 10), (x1, y + 10)], wood, 0.9, 2)

    # --- finishing -------------------------------------------------------------
    def finish(self, water=None, reflect=0.0, depth=230):
        a = np.asarray(self.img, dtype=np.float32) / 255
        rgb, al = a[..., :3].copy(), a[..., 3].copy()
        rng = np.random.default_rng(self.seed)
        if water and reflect:
            wy = int(water * S)
            n = min(int(depth * S), a.shape[0] - wy)
            rows = np.arange(n)
            src = np.clip(wy - 1 - (rows * 1.25).astype(int), 0, wy - 1)
            rf_rgb, rf_a = rgb[src].copy(), al[src].copy()
            for j in range(n):
                sh = int(S * (1 + j * 0.018) * (math.sin(j / S * 0.62) * 2.6 + math.sin(j / S * 0.23 + 1.3) * 3.4))
                rf_rgb[j] = np.roll(rf_rgb[j], sh, axis=0)
                rf_a[j] = np.roll(rf_a[j], sh)
            im = Image.fromarray((np.dstack([rf_rgb, rf_a]) * 255).astype(np.uint8), "RGBA").filter(ImageFilter.BoxBlur(S * 1.1))
            rf = np.asarray(im, dtype=np.float32) / 255
            fade = (1 - rows / n)[:, None] ** 1.1
            seaw = np.array([0.66, 0.74, 0.77], dtype=np.float32)
            rr = rf[..., :3] * 0.62 + seaw * 0.38
            ra = rf[..., 3] * fade * reflect
            band = al[wy:wy + n]
            rgb[wy:wy + n] = np.where(band[..., None] > 0.5, rgb[wy:wy + n], rr)
            al[wy:wy + n] = np.maximum(band, ra)
        # graphite and watercolor grain, shared across the whole sheet
        h, w = al.shape
        fine = np.asarray(Image.fromarray((rng.random((h // 2, w // 2)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), dtype=np.float32) / 255
        big = np.asarray(Image.fromarray((rng.random((max(2, h // 130), max(2, w // 130))) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.float32) / 255
        lum = rgb.mean(axis=2)
        dark = 1 - lum
        lift = (fine - 0.42) * 0.34 * dark + (big - 0.5) * 0.10
        rgb = np.clip(rgb + lift[..., None], 0, 1)
        out = Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8), "RGBA")
        return out.resize((round(self.w * FINAL), round(H * FINAL)), Image.LANCZOS)


def save(im, name, tile=True, q=80):
    os.makedirs(OUT, exist_ok=True)
    tw = round(TILE * FINAL) if tile else im.width
    i = 0
    for x in range(0, im.width, tw):
        part = im.crop((x, 0, min(im.width, x + tw), im.height))
        dst = os.path.join(OUT, f"{name}-{i}.webp" if tile else f"{name}.webp")
        with tempfile.NamedTemporaryFile(suffix=".png") as t:
            part.save(t.name)
            subprocess.run(["cwebp", "-quiet", "-q", str(q), "-alpha_q", "80", "-m", "5", t.name, "-o", dst], check=True)
        print(os.path.basename(dst), os.path.getsize(dst) // 1024, "KB")
        i += 1


GREENS = [(128, 150, 112), (112, 140, 108), (142, 158, 116), (104, 132, 112)]
GOLDS = [(206, 158, 84), (196, 122, 72), (214, 176, 96), (176, 98, 68), (150, 146, 96)]
WATER = 640


def leafy(L, x):
    """Summer on the left; autumn arrives as the trip heads for New Hampshire."""
    t = (x - 4700) / 900
    return L.r.choice(GOLDS if L.r.random() < t else GREENS)


def shore():
    L = Layer(8000, 11)
    u = L.u
    # behind: woods standing back from the water
    for x0, x1, step in ((-60, 1500, 105), (3850, 8100, 100)):
        x = x0
        while x < x1:
            g = 575 + u(-6, 8)
            L.haze = 0.42
            L.tree(x, g, u(180, 270), leafy(L, x), spread=u(0.65, 0.9))
            x += u(step * 0.6, step * 1.4)
        x = x0
        while x < x1:
            L.bush(x, 584, u(26, 46), leafy(L, x), 0.12)
            x += u(26, 48)
    L.haze = 0.0
    sand, turf = (214, 202, 178), (150, 160, 122)
    b1 = [(-40, 560), (180, 552), (420, 566), (760, 560), (1100, 564), (1400, 576), (1620, 600), (1760, WATER)]
    L.bank(b1, WATER, turf)
    L.bank([(-40, 604), (400, 606), (900, 600), (1300, 610), (1700, 624), (1800, WATER)], WATER, sand, 0.02)
    L.tree(120, 572, 365, GREENS[1])
    L.cedar(300, 574, 250, (92, 116, 98))
    L.house(420, 580, 330, 118, (196, 184, 166), "shingle", (132, 124, 118), shutters=(86, 112, 126))
    L.bush(400, 588, 30, GREENS[2]); L.bush(780, 588, 34, GREENS[0]); L.bush(660, 590, 18, GREENS[3])
    L.tree(900, 578, 350, GREENS[0]); L.cedar(1040, 582, 200, (92, 116, 98)); L.cedar(1100, 584, 160, (98, 122, 100))
    # boathouse and dock
    L.house(1190, 604, 240, 104, (166, 104, 88), "board", (120, 114, 110), door=(120, 70, 60), rh=84)
    L.dock(1400, 1960, 596, WATER)
    L.grass(-20, 1700, lambda x: 612 + (x / 1700) * 10, 1500, (138, 150, 108))
    for x, w, h in ((40, 90, 34), (240, 60, 24), (840, 80, 32), (1000, 50, 22), (1650, 90, 30), (1735, 60, 22)):
        L.rock(x, WATER + 4, w, h)
    # the light on its point
    for x, w, h in ((2290, 150, 58), (2660, 170, 54), (2380, 190, 92), (2580, 200, 88), (2480, 240, 104)):
        L.rock(x, WATER + 5, w, h)
    L.lighthouse(2480, 548, 440)
    L.house(2540, 566, 128, 66, (236, 232, 224), "clap", (138, 92, 80), rh=48)
    for x, w, h in ((2330, 120, 40), (2430, 130, 46), (2560, 140, 48), (2650, 110, 38), (2215, 60, 20), (2760, 70, 22)):
        L.rock(x, WATER + 5, w, h)
    L.grass(2400, 2640, 578, 260, (140, 150, 106), (8, 20))
    # the village
    b2 = [(3700, WATER), (3860, 612), (4100, 584), (4500, 574), (5000, 570), (5600, 560), (6000, 556), (6900, 562), (7500, 554), (8040, 560)]
    L.bank(b2, WATER, turf)
    L.bank([(3720, WATER), (3900, 622), (4600, 612), (5400, 612), (6700, 606), (8040, 610)], WATER, sand, 0.02)
    L.tree(3990, 596, 250, GREENS[2])
    L.house(4080, 594, 200, 100, (228, 224, 214), "clap", (124, 120, 120), shutters=(70, 92, 84))
    church(L, 4420, 590)
    L.tree(4350, 594, 210, GREENS[1])
    L.house(4640, 592, 250, 112, (198, 186, 160), "shingle", (134, 122, 114), shutters=(110, 74, 64))
    L.tree(4950, 594, 300, (178, 164, 96)); L.dock(4700, 5060, 600, WATER)
    L.tree(5230, 592, 335, GOLDS[0]); L.tree(5450, 588, 300, GOLDS[1]); L.cedar(5580, 588, 230, (96, 116, 92))
    L.tree(5760, 586, 345, GOLDS[2]); L.tree(6010, 584, 330, GOLDS[3]); L.tree(6240, 582, 340, GOLDS[0])
    for x, h, c in ((6470, 300, 1), (6700, 345, 2), (7130, 330, 0), (7330, 290, 3), (7560, 345, 1), (7800, 320, 2)):
        L.tree(x, 584, h, GOLDS[c])
    L.cedar(6900, 590, 230, (96, 116, 92)); L.cedar(6965, 592, 170, (100, 118, 94))
    for x in range(4040, 5000, 118):
        L.bush(x + u(-20, 20), 602, u(14, 24), leafy(L, x))
    L.grass(3880, 8000, lambda x: 618, 3700, (150, 146, 100))
    x = 3800
    while x < 8000:
        L.rock(x, WATER + 4, u(40, 100), u(16, 36))
        x += u(120, 330)
    save(L.finish(WATER, 0.62), "shore")


def church(L, x, g):
    white = (238, 236, 230)
    L.wall(x, x + 170, g - 112, g, white, "clap")
    L.roof([(x - 10, g - 108), (x + 8, g - 186), (x + 162, g - 186), (x + 180, g - 108)], (116, 116, 122))
    for i in range(3):
        L.window(x + 62 + i * 36, g - 88, 16, 54, 2, 4)
    L.wall(x - 6, x + 46, g - 226, g, white, "clap", 0.02)
    L.poly([(x + 6, g - 56), (x + 34, g - 56), (x + 34, g), (x + 6, g)], (96, 70, 60), 0.3)
    L.window(x + 12, g - 128, 16, 34, 2, 3)
    L.wall(x + 2, x + 38, g - 272, g - 226, white, "clap", 0.03)
    L.poly([(x + 11, g - 262), (x + 29, g - 262), (x + 29, g - 234), (x + 11, g - 234)], (90, 98, 106), 0.45)
    sp = [(x - 2, g - 270), (x + 20, g - 356), (x + 42, g - 270)]
    L.poly(sp, (112, 116, 124), 0.2)
    for _ in range(420):
        v, q = L.u(0, 1), L.u(-1, 1)
        hw = 22 * (1 - v)
        y = g - 270 - 86 * v
        L.line([(x + 20 + q * hw, y), (x + 20 + q * hw, min(g - 270, y + 9))], (112, 116, 124), 0.18 + max(0, q) * 0.5, 0.8)
    L.line(sp, (112, 116, 124), 0.85, 1.2)
    L.line([(x + 20, g - 356), (x + 20, g - 376)], INK, 0.3, 1.4)
    L.line([(x + 13, g - 369), (x + 28, g - 369)], INK, 0.3, 1.4)


def far():
    L = Layer(4800, 23, haze=0.5)
    hills = [((150, 168, 172), 470, 34, 0.62), ((134, 156, 148), 520, 30, 0.5)]
    for (base, y0, amp, hz) in hills:
        L.haze = hz
        ph = L.u(0, 6)
        pts = [(x, y0 + math.sin(x / 410 + ph) * amp + math.sin(x / 150 + ph * 2) * amp * 0.35 + L.u(-2, 2)) for x in range(-20, 4840, 20)]
        L.poly(pts + [(4840, 606), (-20, 606)], base, 0.05)
        for _ in range(17000):
            x = L.u(0, 4800)
            i = int((x + 20) / 20)
            t = pts[min(i, len(pts) - 1)][1]
            q = L.u(0, 1) ** 1.6
            y = t + (606 - t) * q
            L.line([(x, y), (x + L.u(3, 9), y - L.u(4, 11))], base, 0.10 + q * 0.18 + L.u(-0.1, 0.18), 0.9)
    L.haze = 0.46
    x = -20
    while x < 4840:                                              # the opposite shore
        t = (x - 2100) / 900
        base = L.r.choice(GOLDS if L.r.random() < t else GREENS)
        r = L.u(13, 30)
        for _ in range(3):
            L.clump(x + L.u(-r, r), 600 - r * L.u(0.3, 1.2), r * L.u(0.6, 1), base, L.u(0.1, 0.35), leaf=2.4)
        x += r * L.u(0.7, 1.3)
    L.poly([(0, 598), (4800, 598), (4800, 606), (0, 606)], (206, 198, 178), 0.12)
    save(L.finish(605, 0.4, 90), "far")


def near():
    L = Layer(12800, 37)
    wood = (120, 110, 100)

    def piles(x, n):
        for i in range(n):
            px, top, w = x + i * 46 + L.u(-6, 6), L.u(790, 840), L.u(12, 16)
            L.poly([(px - w, top), (px + w, top), (px + w * 1.05, 1000), (px - w * 1.05, 1000)], wood, 0.35)
            for _ in range(240):
                q, y = L.u(-1, 1), L.u(top, 1000)
                L.line([(px + q * w, y), (px + q * w, min(1000, y + L.u(10, 34)))], wood, 0.42 + q * 0.3 + L.u(-0.1, 0.1), 1)
            L.poly([(px + math.cos(a) * w, top + math.sin(a) * 5) for a in np.linspace(0, math.tau, 18)], (176, 166, 150), 0.1)
            L.line([(px + math.cos(a) * w, top + math.sin(a) * 5) for a in np.linspace(0, math.tau, 18)], wood, 0.75, 1.2)
            for k in range(3):
                L.line([(px - w - 1, top + 34 + k * 5), (px, top + 39 + k * 5), (px + w + 1, top + 34 + k * 5)], (196, 184, 154), 0.25 + k * 0.12, 3)

    def reeds(x0, x1, n, gold=False):
        base = (186, 156, 96) if gold else (134, 142, 96)
        for _ in range(n):
            x = x0 + (x1 - x0) * (L.r.random() + L.r.random()) / 2
            hh, lean = L.u(70, 210), L.u(-0.25, 0.35)
            dk = L.u(0.15, 0.7)
            pts = [(x + lean * hh * t * t, 1004 - hh * t) for t in np.linspace(0, 1, 7)]
            L.line(pts, base, dk, L.u(1.2, 2.6))
            if L.r.random() < 0.12:
                ex, ey = pts[-1]
                L.line([(ex, ey), (ex + lean * 8, ey - 26)], (122, 88, 64), 0.4, 6)
                L.line([(ex + lean * 8, ey - 26), (ex + lean * 11, ey - 40)], base, dk, 1.2)
    reeds(-60, 380, 260)
    piles(1250, 3)
    reeds(2050, 2500, 240)
    for x, w, h in ((3300, 250, 90), (3480, 180, 60)):
        L.rock(x, 1006, w, h, (150, 148, 144))
    reeds(3340, 3620, 90)
    piles(4900, 2)
    reeds(5900, 6500, 300)
    reeds(7300, 7700, 200, True)
    for x, w, h in ((8350, 280, 100), (8560, 190, 66)):
        L.rock(x, 1006, w, h, (150, 146, 138))
    reeds(8700, 9300, 320, True)
    piles(10300, 3)
    reeds(11200, 11800, 300, True)
    save(L.finish(), "near")


def boat():
    """A gaff-rigged catboat with one man at the tiller; 620 x 1000 units, waterline at 820."""
    L = Layer(620, 5)
    wl, mx = 820, 208
    wood, cream, hullc = (158, 122, 86), (243, 237, 222), (238, 236, 230)
    # sail: tack, throat, peak, clew
    tack, throat, peak, clew = (mx + 8, 728), (mx + 8, 470), (mx + 196, 330), (mx + 322, 716)

    def q(a, b, t):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    leech = [(q(peak, clew, t)[0] + math.sin(t * math.pi) * 20, q(peak, clew, t)[1]) for t in np.linspace(0, 1, 16)]
    foot = [(q(clew, tack, t)[0], q(clew, tack, t)[1] + math.sin(t * math.pi) * 9) for t in np.linspace(0, 1, 12)]
    sail = [tack, throat] + leech + foot
    L.poly(sail, cream, 0.02)

    def on(s, t):
        a = q(throat, leech[int(t * 15)], s) if False else None
        l, r = q(throat, tack, t), leech[min(15, int(t * 15.99))]
        top = q(throat, peak, s)
        bot = q(tack, clew, s)
        x = (l[0] + (r[0] - l[0]) * s) * 0.5 + (top[0] + (bot[0] - top[0]) * t) * 0.5
        y = top[1] + (bot[1] - top[1]) * t
        return x, y
    for _ in range(9000):
        s, t = L.u(0, 1), L.u(0, 0.985)
        x, y = on(s, t)
        belly = math.sin(s * math.pi * 0.9)
        dk = 0.02 + (s ** 2.4) * 0.17 + (0.13 * math.exp(-s * 9)) + 0.07 * (1 - belly) + L.u(-0.02, 0.03)
        x2, y2 = on(min(1, s + 0.012), min(0.99, t + L.u(0.015, 0.05)))
        L.line([(x, y), (x2, y2)], cream, dk, 0.8)
    for k in range(1, 8):
        L.line([on(s, k / 8) for s in np.linspace(0, 1, 14)], cream, 0.22, 0.8)
    for k in range(1, 9):
        x, y = on(k / 9, 0.80)
        L.line([(x, y), (x + 1, y + 12)], cream, 0.5, 1)
    L.line(sail + [sail[0]], cream, 0.62, 1.2)
    # spars and rigging
    L.line([(mx, 760), (mx, 372)], wood, 0.30, 8); L.line([(mx + 3, 760), (mx + 3, 372)], wood, 0.65, 2.4)
    L.line([(mx - 2, 760), (mx - 2, 372)], wood, 0.02, 2)
    L.line([(mx + 2, 474), (peak[0] + 8, peak[1] - 8)], wood, 0.35, 6)
    L.line([(mx - 2, 734), (clew[0] + 18, clew[1] + 5)], wood, 0.35, 7)
    L.line([(mx - 2, 737), (clew[0] + 18, clew[1] + 8)], wood, 0.7, 2)
    for a, b in (((mx, 384), (mx + 108, 392)), ((mx, 378), (90, 768)), ((clew[0] - 30, clew[1] + 6), (478, 776))):
        L.line([a, b], INK, 0.25, 1)
    for k in range(7):
        y = 490 + k * 34
        L.line([(mx - 6, y), (mx + 8, y + 3)], wood, 0.6, 2)
    # the sailor
    coat, skin = (78, 96, 116), (214, 176, 150)
    L.poly([(430, 776), (424, 728), (434, 704), (452, 700), (466, 712), (470, 776)], coat, 0.12)
    for _ in range(260):
        x, y = L.u(428, 467), L.u(706, 774)
        L.line([(x, y), (x + 2, min(776, y + L.u(5, 14)))], coat, 0.12 + (x - 428) / 39 * 0.5 + L.u(-0.1, 0.1), 0.8)
    L.poly([(440, 716), (448, 712), (474, 748), (494, 754), (493, 762), (468, 760)], coat, 0.35)
    L.poly([(491, 752), (501, 753), (501, 762), (491, 763)], skin, 0.1)
    L.poly([(436, 702), (435, 686), (439, 676), (452, 674), (459, 682), (458, 698), (450, 704)], skin, 0.08)
    L.poly([(452, 676), (459, 682), (458, 698), (451, 703)], skin, 0.3)
    L.poly([(432, 681), (436, 668), (450, 665), (461, 671), (463, 681)], (232, 226, 210), 0.12)
    L.line([(424, 682), (463, 681)], (232, 226, 210), 0.6, 2.4)
    # hull
    sheer = [(66 + (548 - 66) * t, 758 + 26 * math.sin(t * math.pi) * 0.9 + t * 8) for t in np.linspace(0, 1, 24)]
    keel = [(536, 822), (480, 836), (300, 842), (150, 836), (84, 820)]
    L.poly(sheer + keel, hullc, 0.04)

    def top(x):
        t = (x - 66) / (548 - 66)
        return 758 + 23.4 * math.sin(t * math.pi) + t * 8
    for _ in range(5200):
        x = L.u(70, 544)
        t0 = top(x)
        y = t0 + (wl + 12 - t0) * L.u(0, 1)
        v = (y - t0) / (wl + 12 - t0)
        dk = 0.03 + v ** 1.8 * 0.36 + max(0, (x - 440) / 110) * 0.16 + L.u(-0.04, 0.05)
        L.line([(x, y), (min(544, x + L.u(8, 30)), y + 0.6)], hullc, dk, 0.8)
    for k in range(1, 5):
        L.line([(x, top(x) + (wl - top(x)) * k / 5) for x in range(76, 540, 20)], hullc, 0.32, 0.8)
    L.line([(x, top(x) + 5) for x in range(68, 548, 12)], (74, 104, 122), 0.12, 5)
    L.line(sheer, wood, 0.25, 6); L.line([(x, y - 2) for x, y in sheer], wood, 0.75, 1.3)
    L.line([(66, 758), (72, 790), (84, 820)], hullc, 0.8, 1.8)
    L.line([(548, 766), (542, 800), (536, 824)], hullc, 0.8, 1.8)
    L.poly([(548, 764), (556, 764), (550, 840), (534, 840)], wood, 0.35)
    L.poly([(470, 768), (548, 756), (549, 761), (470, 774)], wood, 0.3)
    # cabin
    L.poly([(222, 779), (230, 752), (366, 754), (372, 783)], hullc, 0.10)
    L.line([(222, 752), (374, 755)], wood, 0.4, 5)
    for x in (258, 300, 342):
        L.poly([(x + math.cos(a) * 8, 767 + math.sin(a) * 6) for a in np.linspace(0, math.tau, 16)], (96, 110, 120), 0.4)
        L.line([(x + math.cos(a) * 8, 767 + math.sin(a) * 6) for a in np.linspace(0, math.tau, 16)], wood, 0.5, 1.4)
    im = L.finish()
    cut = round((wl + 2) * FINAL)
    im = im.crop((0, round(300 * FINAL), im.width, cut)).transpose(Image.FLIP_LEFT_RIGHT)
    save(im, "boat", tile=False, q=86)


def sky():
    """Loose watercolor clouds. The noise is periodic, so the picture tiles sideways without a seam."""
    rng = np.random.default_rng(8)
    w, h = 2048, 760

    def noise(power, stretch, lo=0.0):
        fy, fx = np.fft.fftfreq(h * 2)[:, None] * h * 2, np.fft.fftfreq(w)[None, :] * w
        f = np.sqrt((fx * stretch) ** 2 + fy ** 2)
        amp = np.where(f > lo, 1 / np.maximum(f, 1) ** power, 0)
        n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((h * 2, w))) * amp))[:h]
        return (n - n.mean()) / n.std()
    n = noise(1.75, 2.1, 2.5)
    yy = np.linspace(0, 1, h)[:, None]
    cloud = 1 / (1 + np.exp(-(n - 0.15 + 0.35 * (yy - 0.5)) * 2.6))
    under = np.clip(np.roll(n, -26, axis=0) - n, -1, 1)          # soft shade on the undersides
    blue = np.array([136, 170, 192], np.float32) / 255
    warm = np.array([238, 216, 192], np.float32) / 255
    paper = np.array([247, 245, 240], np.float32) / 255
    wash = blue * (1 - yy[..., None] ** 1.2) + warm * yy[..., None] ** 1.2
    a = (0.84 - 0.34 * yy) * (1 - cloud * 0.92)
    rgb = paper * (1 - a[..., None]) + wash * a[..., None]
    rgb -= (np.clip(under, 0, 1) * cloud * 0.16)[..., None] * np.array([0.9, 0.72, 0.6])
    rgb += (noise(0.7, 1, 8) * 0.008)[..., None] + (rng.random((h, w, 1)) - 0.5) * 0.02      # pigment and paper
    save(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB"), "sky", tile=False, q=74)


def run(n):
    globals()[n]()


if __name__ == "__main__":
    with Pool(5) as p:
        p.map(run, sys.argv[1:] or ["shore", "near", "far", "boat", "sky"], chunksize=1)
