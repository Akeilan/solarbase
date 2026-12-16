#!/usr/bin/env python3
"""Lazy river drift: a seamless-loop live wallpaper (original artwork).

A slow float down a meandering river between painterly summer woodland.
Everything that moves is periodic in the loop: the river and its banks
repeat every LOOP_M metres and the camera travels exactly that far, so the
last frame flows straight into the first.

  make_wallpaper_river.py --still OUT.png [FRAME]
  make_wallpaper_river.py --video OUT.mp4        (pipes to ffmpeg)

Set RIVER_VIEW=back for the same float seen looking back upstream: the
same river, banks and moment in the loop, for a second screen.
"""
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

W, H = 1920, 1080
FPS = 30
SECONDS = 60
FRAMES = FPS * SECONDS
LOOP_M = 96.0             # metres per loop; the world repeats with this period
Z_NEAR, Z_FAR = 0.6, 88.0
F = 1300.0                # focal length, px
CAM_H = 1.05              # eye height above the water, m
HORIZON = H * 0.44
TAU = 2 * math.pi
DIR = -1 if os.environ.get("RIVER_VIEW") == "back" else 1   # 1: looking downstream, -1: back upstream

SKY_TOP = (0.30, 0.56, 0.84)
SKY_LOW = (0.78, 0.88, 0.92)
HAZE = (0.62, 0.75, 0.70)
LAND_FAR = (0.50, 0.66, 0.50)
LAND_NEAR = (0.30, 0.52, 0.22)
WATER_FAR = (0.66, 0.80, 0.82)
WATER_NEAR = (0.14, 0.34, 0.38)

PAL = {
    "summer": ((0.08, 0.21, 0.16), (0.17, 0.39, 0.21), (0.42, 0.62, 0.24), (0.74, 0.84, 0.42)),
    "deep":   ((0.05, 0.16, 0.15), (0.12, 0.31, 0.22), (0.29, 0.49, 0.26), (0.58, 0.72, 0.38)),
    "young":  ((0.14, 0.29, 0.13), (0.31, 0.51, 0.19), (0.59, 0.74, 0.29), (0.87, 0.91, 0.52)),
    "cedar":  ((0.04, 0.14, 0.15), (0.09, 0.26, 0.23), (0.20, 0.41, 0.30), (0.44, 0.60, 0.40)),
    "cloud":  ((0.68, 0.79, 0.91), (0.90, 0.94, 0.98), (1.0, 1.0, 0.99), (1.0, 0.99, 0.94)),
}


# ---------------------------------------------------------------- river ---
def river_x(z):
    return 4.2 * math.sin(TAU * z / LOOP_M) + 1.5 * math.sin(2 * TAU * z / LOOP_M + 1.1)


def river_half(z):
    return 9.5 + 1.4 * math.sin(3 * TAU * z / LOOP_M + 2.0)


def camera(u):
    zc = u * LOOP_M
    xc = river_x(zc) + 0.7 * math.sin(TAU * 2 * u + 0.4)
    ahead = 14.0
    yaw = math.atan2(river_x(zc + DIR * ahead) - xc, DIR * ahead)
    return zc, xc, yaw


class View:
    def __init__(self, u):
        self.u = u
        self.zc, self.xc, self.yaw = camera(u)
        self.cy, self.sy = math.cos(self.yaw), math.sin(self.yaw)

    def rel(self, z0):
        """How far ahead (the way we look) a world point repeating every LOOP_M lies, and its z."""
        d = (z0 - self.zc) % LOOP_M
        if DIR < 0:
            d = (LOOP_M - d) % LOOP_M
        return d, self.zc + DIR * d

    def proj(self, x, y, zw):
        dx, dz = x - self.xc, zw - self.zc
        xr = dx * self.cy - dz * self.sy
        zr = dx * self.sy + dz * self.cy
        if zr < 0.05:
            return None
        return W / 2 + F * xr / zr, HORIZON + F * (CAM_H - y) / zr, zr


def fog(zr):
    return .88 * (1 - math.exp(-zr / 58.0))


# -------------------------------------------------------------- painting ---
def blob(ctx, cx, cy, r, rng, amp=0.09, ry=None):
    """Cloud-like scalloped round shape (Ghibli-style foliage edge)."""
    ry = r if ry is None else ry
    k = rng.randint(7, 12)
    ph = rng.uniform(0, TAU)
    n = 72
    for i in range(n + 1):
        a = TAU * i / n
        m = 1 - amp + amp * abs(math.sin(k * a / 2 + ph))
        x, y = cx + r * m * math.cos(a), cy + ry * m * math.sin(a)
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.close_path()


def paint_clumps(ctx, clumps, pal, rng, center, extent, glints=True, dabs=True):
    dark, mid, light, glint = pal
    cxm, cym = center
    rx, ry = extent
    for cx, cy, r in clumps:            # back mass first, so no gaps show
        ctx.set_source_rgb(*dark)
        blob(ctx, cx, cy, r * 1.04, rng)
        ctx.fill()
    for cx, cy, r in clumps:
        lit = -((cx - cxm) / rx + (cy - cym) / ry)        # >0 toward upper-left
        ctx.set_source_rgb(*dark)
        blob(ctx, cx, cy, r, rng)
        ctx.fill()
        ctx.set_source_rgb(*mid)
        blob(ctx, cx - .16 * r, cy - .20 * r, r * .80, rng)
        ctx.fill()
        a = max(0.0, min(1.0, 0.55 + 0.6 * lit))
        if a > 0.05:
            ctx.set_source_rgba(*light, a)
            blob(ctx, cx - .30 * r, cy - .36 * r, r * .52, rng, amp=.12)
            ctx.fill()
        if not dabs:
            continue
        # leaf dabs: bright on the lit arc, dark ones ragging the shadow edge
        for _ in range(int(10 + r / 6)):
            ang = rng.uniform(-2.9, -0.9)
            d = r * rng.uniform(.55, .95)
            x, y = cx - .1 * r + d * math.cos(ang), cy - .1 * r + d * math.sin(ang)
            ctx.save()
            ctx.translate(x, y)
            ctx.rotate(rng.uniform(0, math.pi))
            ctx.scale(1, rng.uniform(.45, .7))
            ctx.arc(0, 0, rng.uniform(.05, .11) * r, 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(*(glint if (glints and rng.random() < a * .5) else light), .55 + .4 * a)
            ctx.fill()
        for _ in range(int(6 + r / 10)):
            ang = rng.uniform(0.2, 2.9)
            d = r * rng.uniform(.85, 1.08)
            ctx.arc(cx + d * math.cos(ang), cy + d * math.sin(ang), rng.uniform(.05, .1) * r, 0, TAU)
            ctx.set_source_rgba(*dark, .9)
            ctx.fill()


def shade(ctx, w, h, strength=.38):
    """Soft light falloff toward lower-right, only on what's already painted."""
    g = cairo.LinearGradient(w * .15, h * .05, w * .95, h * .9)
    g.add_color_stop_rgba(0, 1, .97, .85, .10)
    g.add_color_stop_rgba(.45, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, .02, .06, .10, strength)
    ctx.set_operator(cairo.OPERATOR_ATOP)
    ctx.set_source(g)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)


def grain(surf, rng, amount=10):
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    a = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w]
    nrng = np.random.default_rng(rng.randrange(1 << 30))
    small = nrng.normal(0, 1, (h // 24 + 3, w // 24 + 3))
    yi, xi = np.arange(h) / 24, np.arange(w) / 24          # smooth (bilinear) low-frequency mottling
    y0, x0 = yi.astype(int), xi.astype(int)
    fy, fx = (yi - y0)[:, None], (xi - x0)[None, :]
    low = (small[y0][:, x0] * (1 - fy) * (1 - fx) + small[y0 + 1][:, x0] * fy * (1 - fx)
           + small[y0][:, x0 + 1] * (1 - fy) * fx + small[y0 + 1][:, x0 + 1] * fy * fx)
    n = nrng.normal(0, 1, (h, w)) * .35 + low * .8
    alpha = a[..., 3:4].astype(np.float32) / 255
    rgb = a[..., :3].astype(np.float32) + n[..., None] * amount * alpha
    a[..., :3] = np.clip(np.minimum(rgb, a[..., 3:4]), 0, 255).astype(np.uint8)
    surf.mark_dirty()


class Sprite:
    def __init__(self, w, h, ax, ay, top):
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        self.ax, self.ay = ax, ay          # ground anchor, px
        self.hpx = ay - top                # anchor to top, px

    def ctx(self):
        return cairo.Context(self.surf)


def trunk(ctx, x0, y0, x1, y1, w0, w1, col=(.28, .22, .19), lightcol=(.52, .44, .36)):
    mx = (x0 + x1) / 2 + (x1 - x0) * .3
    ctx.move_to(x0 - w0 * 1.5, y0)
    ctx.curve_to(x0 - w0 * .6, y0 - 12, x0 - w0 / 2, y0 - 30, x0 - w0 / 2, y0 - 40)
    ctx.curve_to(mx - (w0 + w1) / 4, (y0 + y1) / 2, x1 - w1 / 2, y1 + 40, x1 - w1 / 2, y1)
    ctx.line_to(x1 + w1 / 2, y1)
    ctx.curve_to(x1 + w1 / 2, y1 + 40, mx + (w0 + w1) / 4, (y0 + y1) / 2, x0 + w0 / 2, y0 - 40)
    ctx.curve_to(x0 + w0 / 2, y0 - 30, x0 + w0 * .6, y0 - 12, x0 + w0 * 1.5, y0)
    ctx.close_path()
    ctx.set_source_rgb(*col)
    ctx.fill()
    ctx.move_to(x0 - w0 * .25, y0 - 20)
    ctx.curve_to(mx - (w0 + w1) / 6, (y0 + y1) / 2, x1 - w1 / 4, y1 + 40, x1 - w1 / 4, y1)
    ctx.set_source_rgba(*lightcol, .7)
    ctx.set_line_width(max(2, w1 * .35))
    ctx.stroke()


def make_broadleaf(rng, lean=0.0, pal=None):
    w, h = 760, 900
    ax, ay = 380, 880
    s = Sprite(w, h, ax, ay, 40)
    ctx = s.ctx()
    pal = pal or PAL[rng.choice(["summer", "summer", "deep", "young"])]
    top_x = ax + lean * 160
    cx, cy, rx, ry = top_x, rng.uniform(300, 340), rng.uniform(250, 310), rng.uniform(220, 260)
    trunk(ctx, ax, ay, ax + lean * 120, cy + 60, rng.uniform(34, 46), 16)
    for _ in range(rng.randint(3, 5)):          # branches into the crown
        bx = ax + lean * 70 + rng.uniform(-6, 6)
        by = rng.uniform(cy + 120, cy + 260)
        ex, ey = cx + rng.uniform(-.7, .7) * rx, cy + rng.uniform(-.3, .4) * ry
        ctx.move_to(bx, by)
        ctx.curve_to(bx, by - 60, ex, ey + 80, ex, ey)
        ctx.set_source_rgb(.26, .21, .18)
        ctx.set_line_width(rng.uniform(7, 11))
        ctx.stroke()
    clumps = []
    for _ in range(rng.randint(22, 30)):
        a = rng.uniform(0, TAU)
        d = math.sqrt(rng.random()) * .78
        r = rng.uniform(62, 118) * (1.1 - .35 * d)
        x = cx + rx * d * math.cos(a)
        y = cy + ry * d * math.sin(a) * .95
        clumps.append((min(max(x, r * 1.1), w - r * 1.1), max(y, r * 1.1 + 10), r))
    clumps.sort(key=lambda c: c[1])
    paint_clumps(ctx, clumps, pal, rng, (cx, cy), (rx, ry))
    shade(ctx, w, h)
    grain(s.surf, rng)
    return s


def make_conifer(rng):
    w, h = 460, 1040
    ax, ay = 230, 1025
    s = Sprite(w, h, ax, ay, 40)
    ctx = s.ctx()
    pal = PAL["cedar"] if rng.random() < .7 else PAL["deep"]
    trunk(ctx, ax, ay, ax, 120, 26, 6, col=(.30, .20, .16), lightcol=(.55, .40, .32))
    clumps = []
    top, bot = 60, 860
    y = top
    while y < bot:
        t = (y - top) / (bot - top)
        half = 18 + 175 * t ** .85
        n = 1 + int(half / 55)
        for i in range(n):
            x = ax + (i - (n - 1) / 2) * (2 * half / max(n, 1)) * .8 + rng.uniform(-10, 10)
            r = 26 + 46 * t + rng.uniform(-6, 10)
            clumps.append((x, y + rng.uniform(-8, 8), r))
        y += 26 + 34 * t
    clumps.sort(key=lambda c: c[1])
    paint_clumps(ctx, clumps, pal, rng, (ax, (top + bot) / 2), (190, (bot - top) / 2), glints=False)
    shade(ctx, w, h, .3)
    grain(s.surf, rng)
    return s


def make_shrub(rng):
    w, h = 560, 340
    ax, ay = 280, 322
    s = Sprite(w, h, ax, ay, 30)
    ctx = s.ctx()
    pal = PAL[rng.choice(["summer", "young", "deep"])]
    cx, cy, rx, ry = 280, 210, 210, 105
    clumps = []
    for _ in range(rng.randint(12, 18)):
        a = rng.uniform(math.pi, TAU) if rng.random() < .7 else rng.uniform(0, math.pi)
        d = math.sqrt(rng.random()) * .8
        r = rng.uniform(48, 84)
        clumps.append((cx + rx * d * math.cos(a), min(cy + ry * d * math.sin(a), ay - r * .7), r))
    clumps.sort(key=lambda c: c[1])
    paint_clumps(ctx, clumps, pal, rng, (cx, cy), (rx, ry))
    if rng.random() < .5:                       # a scatter of small flowers
        col = rng.choice([(1, 1, .96), (1, .86, .90), (1, .93, .55)])
        for _ in range(rng.randint(20, 40)):
            x, y = rng.uniform(90, 470), rng.uniform(80, 250)
            ctx.arc(x, y, rng.uniform(4, 7), 0, TAU)
            ctx.set_source_rgba(*col, .95)
            ctx.fill()
    shade(ctx, w, h, .3)
    grain(s.surf, rng)
    return s


def blades(ctx, rng, ax, ay, n, hmin, hmax, spread, pal, wmax=7):
    dark, mid, light, glint = pal
    for i in range(n):
        t = rng.random()
        hgt = rng.uniform(hmin, hmax)
        bx = ax + rng.uniform(-spread, spread) * .4
        tx = bx + rng.uniform(-spread, spread) * (hgt / hmax)
        bw = rng.uniform(3, wmax)
        cx1 = bx + (tx - bx) * .2
        ctx.move_to(bx - bw, ay)
        ctx.curve_to(cx1 - bw * .7, ay - hgt * .5, tx, ay - hgt * .8, tx, ay - hgt)
        ctx.curve_to(tx, ay - hgt * .8, cx1 + bw * .7, ay - hgt * .5, bx + bw, ay)
        ctx.close_path()
        col = [dark, mid, mid, light, light, glint][min(5, int(t * 6))]
        ctx.set_source_rgba(*col, .95)
        ctx.fill()


def make_tuft(rng):
    w, h = 320, 240
    ax, ay = 160, 232
    s = Sprite(w, h, ax, ay, 20)
    ctx = s.ctx()
    blades(ctx, rng, ax, ay, 46, 80, 205, 120, PAL[rng.choice(["summer", "young"])])
    if rng.random() < .6:
        col = rng.choice([(1, 1, .95), (.98, .86, .40), (.80, .72, .98)])
        for _ in range(rng.randint(4, 9)):
            x, y = ax + rng.uniform(-90, 90), ay - rng.uniform(70, 170)
            for k in range(5):
                a = TAU * k / 5
                ctx.arc(x + 6 * math.cos(a), y + 6 * math.sin(a), 4.5, 0, TAU)
                ctx.set_source_rgba(*col, .95)
                ctx.fill()
            ctx.arc(x, y, 3, 0, TAU)
            ctx.set_source_rgb(.95, .75, .25)
            ctx.fill()
    grain(s.surf, rng, 8)
    return s


def make_reeds(rng):
    w, h = 300, 560
    ax, ay = 150, 548
    s = Sprite(w, h, ax, ay, 30)
    ctx = s.ctx()
    pal = ((.10, .24, .14), (.24, .43, .20), (.46, .60, .26), (.70, .76, .40))
    blades(ctx, rng, ax, ay, 34, 220, 510, 110, pal, wmax=5)
    for _ in range(rng.randint(2, 5)):              # cattail heads
        x, top = ax + rng.uniform(-70, 70), ay - rng.uniform(360, 500)
        ctx.move_to(x, ay)
        ctx.curve_to(x, ay - 100, x + 4, top + 80, x + 2, top - 30)
        ctx.set_source_rgb(.22, .36, .18)
        ctx.set_line_width(4)
        ctx.stroke()
        ctx.save()
        ctx.translate(x + 2, top + 30)
        ctx.scale(1, 4.2)
        ctx.arc(0, 0, 11, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(.42, .27, .17)
        ctx.fill()
        ctx.save()
        ctx.translate(x - 2, top + 22)
        ctx.scale(1, 3.6)
        ctx.arc(0, 0, 4, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(.70, .52, .36, .8)
        ctx.fill()
    grain(s.surf, rng, 8)
    return s


def make_rock(rng):
    w, h = 340, 200
    ax, ay = 170, 186
    s = Sprite(w, h, ax, ay, 40)
    ctx = s.ctx()
    rw, rh = rng.uniform(120, 150), rng.uniform(90, 130)
    cy = ay - rh * .55
    ctx.set_source_rgba(.05, .1, .08, .35)
    ctx.save()
    ctx.translate(ax, ay - 6)
    ctx.scale(rw * 1.1, 14)
    ctx.arc(0, 0, 1, 0, TAU)
    ctx.restore()
    ctx.fill()
    blob(ctx, ax, cy, rw, rng, amp=.05, ry=rh * .62)
    g = cairo.LinearGradient(ax - rw, cy - rh * .6, ax + rw * .6, ay)
    g.add_color_stop_rgb(0, .66, .66, .62)
    g.add_color_stop_rgb(.5, .46, .48, .47)
    g.add_color_stop_rgb(1, .26, .29, .30)
    ctx.set_source(g)
    ctx.fill()
    moss = [(ax + rng.uniform(-.7, .5) * rw, cy - rh * rng.uniform(.25, .55), rng.uniform(22, 44)) for _ in range(6)]
    moss.sort(key=lambda c: c[1])
    ctx.save()
    blob(ctx, ax, cy, rw, rng, amp=.05, ry=rh * .62)
    ctx.clip()
    paint_clumps(ctx, moss, PAL["young"], rng, (ax - rw * .3, cy - rh * .4), (rw, rh))
    ctx.restore()
    grain(s.surf, rng, 9)
    return s


def make_overhang(rng):
    """Backlit leafy branch reaching in from the top-left corner."""
    w, h = 1150, 560
    s = Sprite(w, h, 0, 0, 0)
    ctx = s.ctx()
    pal = ((.05, .15, .11), (.12, .29, .17), (.33, .52, .21), (.70, .82, .38))
    ctx.move_to(-20, 60)
    ctx.curve_to(300, 40, 600, 150, 1000, 250)
    ctx.set_source_rgb(.10, .08, .07)
    ctx.set_line_width(26)
    ctx.stroke()
    clumps = []
    for i in range(36):
        t = i / 35
        x = -40 + 1030 * t + rng.uniform(-30, 30)
        y = 50 + 210 * t ** 1.3 + rng.uniform(-50, 120) * (1 - .4 * t)
        r = rng.uniform(55, 100) * (1.15 - .55 * t)
        clumps.append((x, y, r))
    clumps.sort(key=lambda c: c[1])
    paint_clumps(ctx, clumps, pal, rng, (300, 60), (600, 300))
    for _ in range(14):                            # hanging leaf strands
        x0 = rng.uniform(80, 900)
        y0 = 120 + 200 * (x0 / 1000) ** 1.3
        for k in range(rng.randint(3, 6)):
            y = y0 + k * rng.uniform(22, 30)
            ctx.save()
            ctx.translate(x0 + rng.uniform(-6, 6), y)
            ctx.rotate(rng.uniform(-.5, .5))
            ctx.scale(1, .55)
            ctx.arc(0, 0, rng.uniform(6, 10), 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(*(pal[3] if rng.random() < .3 else pal[2]), .9)
            ctx.fill()
    grain(s.surf, rng, 7)
    return s


# -------------------------------------------------------------- backdrop ---
BW = W + 1300
BH = int(HORIZON) + 40


def make_cloud(ctx, rng, cx, base, cw):
    clumps = []
    n = int(cw / 38)
    for i in range(n):
        t = i / max(1, n - 1)
        hump = math.sin(math.pi * t) ** .8
        r = (26 + 96 * hump) * rng.uniform(.8, 1.15) * cw / 520
        x = cx - cw / 2 + cw * t + rng.uniform(-20, 20)
        y = base - r * .35 - hump * cw * .12 * rng.uniform(.6, 1.1)
        clumps.append((x, y, r))
    for _ in range(n // 2):                         # puffs on top
        t = rng.uniform(.2, .8)
        r = rng.uniform(40, 80) * cw / 520
        clumps.append((cx - cw / 2 + cw * t, base - cw * .22 - r * rng.uniform(.2, 1.0), r))
    clumps.sort(key=lambda c: c[1])
    ctx.push_group()
    ctx.rectangle(cx - cw, base - cw, 2 * cw, cw + 2)
    ctx.clip()
    paint_clumps(ctx, clumps, PAL["cloud"], rng, (cx - cw * .2, base - cw * .3), (cw * .6, cw * .3), dabs=False)
    ctx.pop_group_to_source()
    g = cairo.LinearGradient(0, base - 46, 0, base)          # soft, flat underside
    g.add_color_stop_rgba(0, 0, 0, 0, 1)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(g)


def ridge(ctx, rng, ybase, amp, col, lowcol, step=6, scallop=0.0):
    ph = [rng.uniform(0, TAU) for _ in range(4)]
    fr = [rng.uniform(.6, 1.4) * f for f in (1 / 900, 1 / 420, 1 / 190, 1 / 70)]
    ctx.move_to(0, BH)
    x = 0
    while x <= BW:
        y = ybase - amp * (.55 * math.sin(x * TAU * fr[0] + ph[0]) + .3 * math.sin(x * TAU * fr[1] + ph[1])
                           + .12 * math.sin(x * TAU * fr[2] + ph[2]) + .5)
        if scallop:
            y -= scallop * abs(math.sin(x * TAU * fr[3] + ph[3]))
        ctx.line_to(x, y)
        x += step
    ctx.line_to(BW, BH)
    ctx.close_path()
    g = cairo.LinearGradient(0, ybase - amp, 0, HORIZON)
    g.add_color_stop_rgb(0, *col)
    g.add_color_stop_rgb(1, *lowcol)
    ctx.set_source(g)
    ctx.fill()


def make_backdrop():
    rng = random.Random(7 if DIR > 0 else 8)
    sx = BW * .5 - 1100 if DIR > 0 else BW * .5 + 1100     # the sun: ahead-left, so behind-right
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, BW, BH)
    ctx = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, HORIZON)
    g.add_color_stop_rgb(0, *SKY_TOP)
    g.add_color_stop_rgb(.65, .52, .74, .90)
    g.add_color_stop_rgb(1, *SKY_LOW)
    ctx.set_source(g)
    ctx.paint()
    sun = cairo.RadialGradient(sx, -260, 40, sx, -260, 1300)
    sun.add_color_stop_rgba(0, 1, .98, .88, .85)
    sun.add_color_stop_rgba(.4, 1, .96, .84, .25)
    sun.add_color_stop_rgba(1, 1, .96, .84, 0)
    ctx.set_source(sun)
    ctx.paint()
    for _ in range(9):                              # thin high streaks
        x, y = rng.uniform(0, BW), rng.uniform(40, HORIZON * .45)
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(rng.uniform(160, 340), rng.uniform(6, 12))
        ctx.arc(0, 0, 1, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(1, 1, 1, .35)
        ctx.fill()
    for cx, base, cw in ((BW * .18, HORIZON * .62, 640), (BW * .47, HORIZON * .52, 820),
                         (BW * .78, HORIZON * .66, 600), (BW * .95, HORIZON * .40, 380),
                         (BW * .33, HORIZON * .80, 420), (BW * .63, HORIZON * .84, 360),
                         (BW * .05, HORIZON * .36, 300)):
        make_cloud(ctx, rng, cx, base, cw)
    ridge(ctx, rng, HORIZON - 70, 120, (.56, .69, .80), (.66, .78, .84))
    ridge(ctx, rng, HORIZON - 32, 80, (.47, .62, .66), (.60, .73, .74), scallop=6)
    ridge(ctx, rng, HORIZON + 4, 46, (.43, .58, .55), HAZE, step=4, scallop=10)
    return s


# ------------------------------------------------------------ the world ---
SPR = {}
OBJS = []        # (kind, index, side, off, z0, height_m)
RIPPLES, SPARKS, PETALS, PATCHES, FLOWERS, POLLEN = [], [], [], [], [], []
BACK = None


def build():
    global BACK
    rng = random.Random(2026)
    SPR["broad"] = [make_broadleaf(rng) for _ in range(9)]
    SPR["leanL"] = [make_broadleaf(rng, lean=-.6) for _ in range(3)]   # leaning left, for the right bank
    SPR["leanR"] = [make_broadleaf(rng, lean=.6) for _ in range(3)]
    SPR["cedar"] = [make_conifer(rng) for _ in range(5)]
    SPR["shrub"] = [make_shrub(rng) for _ in range(7)]
    SPR["tuft"] = [make_tuft(rng) for _ in range(7)]
    SPR["reeds"] = [make_reeds(rng) for _ in range(4)]
    SPR["rock"] = [make_rock(rng) for _ in range(5)]
    make_overhang(rng)      # no longer drawn (it distracted); kept so the woods below stay the same
    BACK = make_backdrop()

    def add(kind, side, off, z0, hm):
        OBJS.append((kind, rng.randrange(len(SPR[kind])), side, off, z0 % LOOP_M, hm))

    for side in (-1, 1):
        lean = "leanR" if side < 0 else "leanL"
        z = rng.uniform(0, 4)
        while z < LOOP_M:                           # water's edge
            r = rng.random()
            if r < .45:
                add("tuft", side, rng.uniform(-.2, .5), z, rng.uniform(.5, .9))
            elif r < .70:
                add("reeds", side, rng.uniform(-.4, .3), z, rng.uniform(1.3, 1.9))
            elif r < .82:
                add("rock", side, rng.uniform(-.6, .2), z, rng.uniform(.35, .9))
            else:
                add("shrub", side, rng.uniform(.2, 1.2), z, rng.uniform(1.2, 2.2))
            z += rng.uniform(1.0, 2.4)
        z = rng.uniform(0, 20)
        while z < LOOP_M:                           # trees leaning over the water
            add(lean, side, rng.uniform(.8, 2.0), z, rng.uniform(9, 13))
            z += rng.uniform(16, 30)
        for lo, hi, step, cedar in ((3, 6, 5.5, .15), (6.5, 11, 4.4, .3), (10, 17, 4.2, .35),
                                    (17, 27, 4.8, .4), (27, 42, 5.5, .45)):
            z = rng.uniform(0, step)
            while z < LOOP_M:
                if rng.random() < cedar:
                    add("cedar", side, rng.uniform(lo, hi), z, rng.uniform(15, 22))
                else:
                    add("broad", side, rng.uniform(lo, hi), z, rng.uniform(10, 16))
                if rng.random() < .35:
                    add("shrub", side, rng.uniform(lo, hi), z + rng.uniform(0, step), rng.uniform(1.3, 2.6))
                z += step * rng.uniform(.7, 1.3)
    for _ in range(520):
        RIPPLES.append((rng.uniform(-.95, .95), rng.uniform(0, LOOP_M), rng.uniform(.25, 1.1),
                        rng.uniform(0, TAU), rng.randint(2, 7)))
    for _ in range(260):
        SPARKS.append((rng.uniform(-.9, .9), rng.uniform(0, LOOP_M), rng.uniform(0, TAU), rng.randint(5, 13)))
    for _ in range(90):
        PETALS.append((rng.uniform(-.92, .92), rng.uniform(0, LOOP_M), rng.uniform(0, math.pi),
                       rng.choice([(1, .88, .92), (1, 1, .96), (.98, .9, .5), (.45, .62, .25), (.62, .70, .30)]),
                       rng.uniform(.05, .11)))
    for side in (-1, 1):
        for _ in range(700):
            PATCHES.append((side, rng.uniform(0, 34), rng.uniform(0, LOOP_M), rng.uniform(.6, 2.2),
                            rng.choice([(.24, .44, .18), (.40, .60, .24), (.52, .70, .30), (.20, .38, .20)])))
        for _ in range(450):
            FLOWERS.append((side, rng.uniform(.3, 9), rng.uniform(0, LOOP_M),
                            rng.choice([(1, 1, .95), (1, .9, .45), (1, .8, .88), (.82, .76, 1)])))
    for _ in range(46):
        POLLEN.append((rng.uniform(0, W + 120), rng.uniform(60, H - 120), rng.uniform(1.2, 2.6),
                       rng.uniform(0, TAU), rng.randint(1, 3), rng.uniform(10, 40)))


def edge_pts(v, side, extra, n=140):
    """Screen points along one bank, far to near, `extra` m outward from the water's edge."""
    pts = []
    for i in range(n + 1):
        dz = Z_FAR * (1 - i / n) ** 2.2 + .35
        zw = v.zc + DIR * dz
        p = v.proj(river_x(zw) + side * (river_half(zw) + extra), 0, zw)
        if p:
            pts.append(p)
    return pts


def draw_sprite(ctx, spr, sx, sy, s, fogamt, alpha=1.0, mirror=False, tint=None):
    ctx.save()
    ctx.translate(sx, sy)
    ctx.scale(s, -s * .96 if mirror else s)
    pat = cairo.SurfacePattern(spr.surf)
    pat.set_filter(cairo.FILTER_GOOD if s < .5 else cairo.FILTER_BILINEAR)
    m = cairo.Matrix(x0=spr.ax, y0=spr.ay)
    pat.set_matrix(m)
    ctx.set_source(pat)
    ctx.paint_with_alpha(alpha)
    if tint:
        ctx.set_source_rgba(*tint[0], tint[1] * alpha)
        ctx.mask(pat)
    if fogamt > .01:
        ctx.set_source_rgba(*HAZE, fogamt * alpha)
        ctx.mask(pat)
    ctx.restore()


def render(ctx, frame):
    u = frame / FRAMES
    v = View(u)
    bob = 3.0 * math.sin(TAU * 6 * u) + 1.5 * math.sin(TAU * 11 * u + 1)
    roll = .006 * math.sin(TAU * 4 * u + 1) + .003 * math.sin(TAU * 9 * u)

    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.rotate(roll)
    ctx.scale(1.025, 1.025)
    ctx.translate(-W / 2, -H / 2 + bob)

    # sky, clouds, hills (at infinity: they only turn with the river)
    ctx.set_source_surface(BACK, (W - BW) / 2 - F * math.tan(v.yaw), -30)
    ctx.rectangle(-60, -60, W + 120, HORIZON + 96)
    ctx.fill()

    g = cairo.LinearGradient(0, HORIZON, 0, H)
    g.add_color_stop_rgb(0, *LAND_FAR)
    g.add_color_stop_rgb(.35, *LAND_NEAR)
    g.add_color_stop_rgb(1, .22, .42, .16)
    ctx.set_source(g)
    ctx.rectangle(-60, HORIZON + 2, W + 120, H)
    ctx.fill()

    # grass patches on the banks
    for side, off, z0, size, col in PATCHES:
        dz, zw = v.rel(z0)
        if dz > Z_FAR * .7 or dz < .5:
            continue
        p = v.proj(river_x(zw) + side * (river_half(zw) + off), 0, zw)
        if not p or not (-300 < p[0] < W + 300):
            continue
        rx = F * size / p[2]
        ctx.save()
        ctx.translate(p[0], p[1])
        ctx.scale(rx, max(.5, rx * CAM_H / p[2] * 1.4))
        ctx.arc(0, 0, 1, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(*col, .35 * (1 - fog(p[2])))
        ctx.fill()

    # the water
    left, right = edge_pts(v, -1, 0), edge_pts(v, 1, 0)
    def water_path():
        ctx.move_to(*left[0][:2])
        for p in left[1:]:
            ctx.line_to(*p[:2])
        ctx.line_to(left[-1][0] - 4000, H + 4000)
        ctx.line_to(right[-1][0] + 4000, H + 4000)
        for p in reversed(right):
            ctx.line_to(*p[:2])
        ctx.close_path()
    water_path()
    g = cairo.LinearGradient(0, HORIZON, 0, H)
    g.add_color_stop_rgb(0, *WATER_FAR)
    g.add_color_stop_rgb(.25, .40, .60, .64)
    g.add_color_stop_rgb(1, *WATER_NEAR)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()

    # which bank things are in view, far to near
    items = []
    for kind, idx, side, off, z0, hm in OBJS:
        dz, zw = v.rel(z0)
        if dz > Z_FAR or dz < .3:
            continue
        p = v.proj(river_x(zw) + side * (river_half(zw) + off), 0, zw)
        if not p or p[2] < .4:
            continue
        spr = SPR[kind][idx]
        s = F * hm / p[2] / spr.hpx
        half_w = spr.surf.get_width() * s
        if p[0] + half_w < -40 or p[0] - half_w > W + 40:
            continue
        items.append((p[2], spr, p, s, off))
    items.sort(key=lambda it: -it[0])

    # reflections
    for zr, spr, p, s, off in items:
        if off > 14 or zr > 75:
            continue
        drop = F * CAM_H / zr * .0      # mirror about the bank line
        draw_sprite(ctx, spr, p[0], p[1] + drop, s, fog(zr) * .6, .45, mirror=True,
                    tint=((.12, .30, .32), .45))
    # water tint over the reflections, and the shade under the left bank
    g = cairo.LinearGradient(0, HORIZON, 0, H)
    g.add_color_stop_rgba(0, *WATER_FAR, .35)
    g.add_color_stop_rgba(1, *WATER_NEAR, .30)
    ctx.set_source(g)
    ctx.paint()
    sh = edge_pts(v, -1, -3.2)
    ctx.move_to(*left[0][:2])
    for p in left[1:]:
        ctx.line_to(*p[:2])
    for p in reversed(sh):
        ctx.line_to(*p[:2])
    ctx.close_path()
    ctx.set_source_rgba(.03, .12, .14, .12)
    ctx.fill()

    # ripples, glints, floating petals
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for lat, z0, ln, ph, k in RIPPLES:
        dz, zw = v.rel(z0)
        if dz > 70 or dz < 1.5:
            continue
        cx = river_x(zw) + lat * river_half(zw)
        ln = min(ln, 140 * dz / F)
        a = v.proj(cx - ln / 2, 0, zw)
        b = v.proj(cx + ln / 2, 0, zw)
        if not a or not b:
            continue
        tw = .5 + .5 * math.sin(TAU * k * u + ph)
        fa = 1 - fog(a[2])
        lw = max(.7, F * .010 / a[2])
        ctx.move_to(a[0], a[1] + lw * 1.4)
        ctx.line_to(b[0], b[1] + lw * 1.4)
        ctx.set_source_rgba(.04, .16, .18, .16 * fa)
        ctx.set_line_width(lw)
        ctx.stroke()
        ctx.move_to(a[0], a[1])
        ctx.line_to(b[0], b[1])
        ctx.set_source_rgba(.92, .97, .96, (.06 + .22 * tw) * fa)
        ctx.set_line_width(lw)
        ctx.stroke()
    for lat, z0, ph, k in SPARKS:
        tw = math.sin(TAU * k * u + ph)
        if tw < .55:
            continue
        dz, zw = v.rel(z0)
        if dz > 60 or dz < .6:
            continue
        p = v.proj(river_x(zw) + lat * river_half(zw), 0, zw)
        if not p:
            continue
        r = max(1.2, F * .03 / p[2]) * (tw - .5) * 2
        gl = cairo.RadialGradient(p[0], p[1], 0, p[0], p[1], r * 3)
        gl.add_color_stop_rgba(0, 1, 1, .95, .9 * (1 - fog(p[2]) * .7))
        gl.add_color_stop_rgba(1, 1, 1, .95, 0)
        ctx.set_source(gl)
        ctx.arc(p[0], p[1], r * 3, 0, TAU)
        ctx.fill()
    for lat, z0, ang, col, size in PETALS:
        dz, zw = v.rel(z0)
        if dz > 45 or dz < 2.5:
            continue
        p = v.proj(river_x(zw) + lat * river_half(zw), 0, zw)
        if not p:
            continue
        rx = F * size / p[2]
        ctx.save()
        ctx.translate(p[0], p[1])
        ctx.scale(1, max(.18, CAM_H / p[2] * 1.3))
        ctx.rotate(ang + .4 * math.sin(TAU * 3 * u + z0))
        ctx.scale(1, .55)
        ctx.arc(0, 0, rx, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(*col, .9 * (1 - fog(p[2])))
        ctx.fill()
    ctx.restore()      # end water clip

    # banks: a dark wet lip and a light line where they meet the water
    for side, pts in ((-1, left), (1, right)):
        outer = edge_pts(v, side, .55)
        ctx.move_to(*pts[0][:2])
        for p in pts[1:]:
            ctx.line_to(*p[:2])
        for p in reversed(outer):
            ctx.line_to(p[0], p[1] - F * .12 / p[2])
        ctx.close_path()
        g = cairo.LinearGradient(0, HORIZON, 0, H)
        g.add_color_stop_rgba(0, *HAZE, 1)
        g.add_color_stop_rgba(.3, .20, .26, .16, 1)
        g.add_color_stop_rgba(1, .16, .20, .12, 1)
        ctx.set_source(g)
        ctx.fill()
        ctx.move_to(*pts[0][:2])
        for p in pts[1:]:
            ctx.line_to(*p[:2])
        ctx.set_source_rgba(.85, .93, .90, .35)
        ctx.set_line_width(1.6)
        ctx.stroke()

    # little flowers in the grass
    for side, off, z0, col in FLOWERS:
        dz, zw = v.rel(z0)
        if dz > 30 or dz < .5:
            continue
        p = v.proj(river_x(zw) + side * (river_half(zw) + off), .05, zw)
        if not p or not (-20 < p[0] < W + 20):
            continue
        ctx.arc(p[0], p[1], max(.8, F * .045 / p[2]), 0, TAU)
        ctx.set_source_rgba(*col, .9 * (1 - fog(p[2])))
        ctx.fill()

    # trees, shrubs, reeds, far to near, fading into the haze
    for zr, spr, p, s, off in items:
        a = 1.0 if zr < Z_FAR - 14 else max(0.0, (Z_FAR - zr) / 14)
        draw_sprite(ctx, spr, p[0], p[1], s, fog(zr), a)

    # sun through the trees
    for i in range(6):
        k = .65 + .35 * math.sin(TAU * 2 * u + i * 1.7)
        a0 = .30 + i * .11
        ctx.move_to(-300, -420)
        ctx.line_to(-300 + 3200 * math.cos(a0), -420 + 3200 * math.sin(a0))
        ctx.line_to(-300 + 3200 * math.cos(a0 + .035), -420 + 3200 * math.sin(a0 + .035))
        ctx.close_path()
        g = cairo.LinearGradient(-300, -420, 900, 900)
        g.add_color_stop_rgba(0, 1, .97, .82, .10 * k)
        g.add_color_stop_rgba(1, 1, .97, .82, 0)
        ctx.set_source(g)
        ctx.fill()

    # drifting seed fluff
    for x0, y0, r, ph, k, amp in POLLEN:
        x = (x0 + u * (W + 120)) % (W + 120) - 60
        y = y0 + amp * math.sin(TAU * k * u + ph)
        gl = cairo.RadialGradient(x, y, 0, x, y, r * 3.5)
        gl.add_color_stop_rgba(0, 1, 1, .92, .85)
        gl.add_color_stop_rgba(.35, 1, 1, .92, .35)
        gl.add_color_stop_rgba(1, 1, 1, .92, 0)
        ctx.set_source(gl)
        ctx.arc(x, y, r * 3.5, 0, TAU)
        ctx.fill()

    ctx.restore()

    vg = cairo.RadialGradient(W / 2, H * .45, H * .35, W / 2, H * .5, H * 1.1)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, .02, .05, .08, .32)
    ctx.set_source(vg)
    ctx.paint()


# ---------------------------------------------------------------- output ---
_surf = None


def frame_bytes(t):
    global _surf
    if _surf is None:
        _surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(_surf)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    render(ctx, t)
    _surf.flush()
    return bytes(_surf.get_data())


def main():
    build()
    if len(sys.argv) >= 3 and sys.argv[1] == "--still":
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        render(cairo.Context(surf), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
        surf.write_to_png(sys.argv[2])
        return
    if len(sys.argv) == 3 and sys.argv[1] == "--video":
        ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
                               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                               "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[2]],
                              stdin=subprocess.PIPE)
        with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
            for i, b in enumerate(pool.imap(frame_bytes, range(FRAMES), chunksize=2)):
                ff.stdin.write(b)
                if i % 150 == 0:
                    print(f"frame {i}/{FRAMES}", file=sys.stderr, flush=True)
        ff.stdin.close()
        sys.exit(ff.wait())
    print(__doc__)


if __name__ == "__main__":
    main()
