#!/usr/bin/env python3
"""Orchard road drift: a seamless-loop live wallpaper (original artwork).

A slow cart ride down a winding country road in late golden light: orchards
and fields on both sides, with people and friendly solar-powered robots
picking fruit and vegetables together. Painted the same way as the river
drift (make_wallpaper_river.py, whose brushes it borrows). Everything that
moves is periodic in the loop: the road and what lines it repeat every LOOP_M
metres and the cart travels exactly that far, so the last frame flows into
the first.

  make_wallpaper_orchard.py --still OUT.png [FRAME]
  make_wallpaper_orchard.py --video OUT.mp4        (pipes to ffmpeg)

Set ORCHARD_VIEW=back for the same ride seen looking back down the road: the
same fields, workers and moment in the loop, with the low sun behind you, for
a second screen.
"""
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_wallpaper_river import (blob, paint_clumps, shade, grain, Sprite, trunk,   # noqa: E402
                                  blades, make_cloud, PAL)

W, H = 1920, 1080
FPS = 30
SECONDS = 60
FRAMES = FPS * SECONDS
LOOP_M = 120.0            # metres per loop
Z_FAR = 110.0
F = 1300.0
CAM_H = 1.75              # eye height: sitting up on a cart
HORIZON = H * 0.40
TAU = 2 * math.pi
VIEW_DIR = -1 if os.environ.get("ORCHARD_VIEW") == "back" else 1   # 1: ahead, -1: looking back

# late-afternoon gold
SKY_TOP = (0.36, 0.58, 0.82)
SKY_MID = (0.66, 0.78, 0.86)
SKY_LOW = (0.98, 0.88, 0.70)
HAZE = (0.86, 0.80, 0.62)
LAND_FAR = (0.64, 0.68, 0.42)
LAND_NEAR = (0.36, 0.52, 0.22)
SOIL = (0.50, 0.36, 0.22)
ROAD_FAR = (0.80, 0.70, 0.52)
ROAD_NEAR = (0.62, 0.48, 0.32)

GPAL = {
    "orchard": ((0.10, 0.25, 0.14), (0.22, 0.45, 0.20), (0.50, 0.68, 0.26), (0.92, 0.90, 0.52)),
    "olive":   ((0.16, 0.27, 0.18), (0.32, 0.46, 0.28), (0.56, 0.66, 0.38), (0.90, 0.88, 0.58)),
    "hedge":   ((0.08, 0.21, 0.12), (0.18, 0.38, 0.17), (0.42, 0.60, 0.22), (0.86, 0.86, 0.46)),
    "wheat":   ((0.58, 0.44, 0.18), (0.80, 0.64, 0.28), (0.93, 0.80, 0.42), (1.0, 0.95, 0.68)),
    "grass":   ((0.16, 0.32, 0.14), (0.32, 0.52, 0.20), (0.58, 0.72, 0.28), (0.95, 0.92, 0.55)),
}
FRUIT = {"apple": [(0.82, 0.16, 0.14), (0.90, 0.30, 0.16), (0.78, 0.62, 0.16)],
         "peach": [(0.98, 0.58, 0.24), (0.96, 0.44, 0.22), (0.99, 0.74, 0.34)],
         "plum":  [(0.42, 0.18, 0.40), (0.54, 0.22, 0.46), (0.36, 0.16, 0.34)],
         "lemon": [(0.98, 0.86, 0.22), (0.95, 0.80, 0.18), (0.99, 0.92, 0.40)]}


# ----------------------------------------------------------------- road ---
def road_x(z):
    return 3.6 * math.sin(TAU * z / LOOP_M) + 1.3 * math.sin(2 * TAU * z / LOOP_M + 0.7)


ROAD_HALF = 1.9


def camera(u):
    zc = u * LOOP_M
    xc = road_x(zc) + 0.25 * math.sin(TAU * 3 * u)
    ahead = 16.0
    yaw = math.atan2(VIEW_DIR * (road_x(zc + VIEW_DIR * ahead) - xc), ahead)
    return zc, xc, yaw


class View:
    def __init__(self, u):
        self.u = u
        self.zc, self.xc, self.yaw = camera(u)
        self.cy, self.sy = math.cos(self.yaw), math.sin(self.yaw)

    def dist(self, z0):
        """How far ahead (in the view's direction) a point of the loop is, 0..LOOP_M."""
        return (VIEW_DIR * (z0 - self.zc)) % LOOP_M

    def rel(self, z0):
        d = self.dist(z0)
        return d, self.zc + VIEW_DIR * d

    def proj(self, x, y, zw):
        dx, dz = VIEW_DIR * (x - self.xc), VIEW_DIR * (zw - self.zc)
        xr = dx * self.cy - dz * self.sy
        zr = dx * self.sy + dz * self.cy
        if zr < 0.05:
            return None
        return W / 2 + F * xr / zr, HORIZON + F * (CAM_H - y) / zr, zr

    def ground(self, side, off, zw, y=0.0):
        return self.proj(road_x(zw) + side * off, y, zw)

    def span(self, z0, z1):
        """A stretch [z0, z1) of the loop as distances ahead, clipped to what's in view, or None."""
        d0 = (z0 - self.zc) % LOOP_M if VIEW_DIR > 0 else (self.zc - z1) % LOOP_M
        ln = (z1 - z0) % LOOP_M or LOOP_M
        if d0 + ln > LOOP_M:          # we're inside it
            d0 -= LOOP_M
        a, b = max(d0, .4), min(d0 + ln, Z_FAR)
        return (a, b) if b > a else None


def fog(zr):
    return .80 * (1 - math.exp(-zr / 70.0))


def dsteps(a, b, n=48):
    """Distances from a to b, denser near the camera."""
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(a + (b - a) * t ** 1.6)
    return out


def strip(ctx, v, side, o0, o1, a, b, n=48):
    """A ground band o0..o1 m from the road's middle on one side, a..b m ahead."""
    near = [v.ground(side, o0, v.zc + VIEW_DIR * d) for d in dsteps(a, b, n)]
    far = [v.ground(side, o1, v.zc + VIEW_DIR * d) for d in dsteps(a, b, n)]
    near = [p for p in near if p]
    far = [p for p in far if p]
    if len(near) < 2 or len(far) < 2:
        return False
    ctx.move_to(*near[0][:2])
    for p in near[1:]:
        ctx.line_to(*p[:2])
    for p in reversed(far):
        ctx.line_to(*p[:2])
    ctx.close_path()
    return True


# ------------------------------------------------------------- painting ---
def make_fruit_tree(rng, fruit):
    w, h = 640, 640
    ax, ay = 320, 625
    s = Sprite(w, h, ax, ay, 40)
    ctx = s.ctx()
    pal = GPAL["olive"] if fruit == "lemon" else GPAL["orchard"]
    cx, cy, rx, ry = ax + rng.uniform(-20, 20), rng.uniform(250, 285), rng.uniform(220, 260), rng.uniform(165, 195)
    trunk(ctx, ax, ay, ax + rng.uniform(-20, 20), cy + 70, rng.uniform(30, 40), 16,
          col=(.34, .25, .19), lightcol=(.62, .50, .38))
    for _ in range(rng.randint(3, 4)):
        bx, by = ax + rng.uniform(-8, 8), rng.uniform(cy + 110, cy + 190)
        ex, ey = cx + rng.uniform(-.8, .8) * rx, cy + rng.uniform(-.2, .4) * ry
        ctx.move_to(bx, by)
        ctx.curve_to(bx, by - 50, ex, ey + 70, ex, ey)
        ctx.set_source_rgb(.30, .22, .17)
        ctx.set_line_width(rng.uniform(7, 10))
        ctx.stroke()
    clumps = []
    for _ in range(rng.randint(18, 24)):
        a = rng.uniform(0, TAU)
        d = math.sqrt(rng.random()) * .8
        r = rng.uniform(52, 92) * (1.1 - .3 * d)
        clumps.append((cx + rx * d * math.cos(a), cy + ry * d * math.sin(a), r))
    clumps.sort(key=lambda c: c[1])
    paint_clumps(ctx, clumps, pal, rng, (cx, cy), (rx, ry))
    cols = FRUIT[fruit]
    for _ in range(rng.randint(55, 80)):              # the fruit
        a = rng.uniform(0, TAU)
        d = math.sqrt(rng.random()) * .74
        x, y = cx + rx * d * math.cos(a), cy + ry * d * math.sin(a) + 24
        r = rng.uniform(6.5, 8.5) if fruit != "lemon" else rng.uniform(6, 8)
        col = rng.choice(cols)
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(1, 1.15 if fruit == "lemon" else .95)
        ctx.arc(0, 0, r, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(*[c * .72 for c in col])
        ctx.fill()
        ctx.arc(x - r * .12, y - r * .12, r * .82, 0, TAU)
        ctx.set_source_rgb(*col)
        ctx.fill()
        ctx.arc(x - r * .38, y - r * .38, r * .26, 0, TAU)
        ctx.set_source_rgba(1, .97, .86, .75)
        ctx.fill()
    shade(ctx, w, h, .32)
    grain(s.surf, rng)
    return s


def make_hedge(rng):
    w, h = 620, 300
    ax, ay = 310, 288
    s = Sprite(w, h, ax, ay, 30)
    ctx = s.ctx()
    clumps = []
    for _ in range(rng.randint(14, 20)):
        x = rng.uniform(70, 550)
        r = rng.uniform(52, 86)
        clumps.append((x, rng.uniform(130, 220), r))
    clumps.sort(key=lambda c: c[1])
    paint_clumps(ctx, clumps, GPAL["hedge"], rng, (250, 150), (260, 90))
    if rng.random() < .7:
        col = rng.choice([(1, 1, .96), (1, .84, .90), (.98, .90, .50)])
        for _ in range(rng.randint(24, 44)):
            ctx.arc(rng.uniform(70, 550), rng.uniform(90, 230), rng.uniform(4, 7), 0, TAU)
            ctx.set_source_rgba(*col, .95)
            ctx.fill()
    shade(ctx, w, h, .28)
    grain(s.surf, rng)
    return s


def make_tuft(rng, pal=None, flowers=True):
    w, h = 320, 240
    ax, ay = 160, 232
    s = Sprite(w, h, ax, ay, 20)
    ctx = s.ctx()
    blades(ctx, rng, ax, ay, 46, 80, 205, 120, pal or GPAL["grass"])
    if flowers and rng.random() < .65:
        col = rng.choice([(1, 1, .95), (.98, .86, .40), (.80, .72, .98), (.98, .56, .42)])
        for _ in range(rng.randint(4, 9)):
            x, y = ax + rng.uniform(-90, 90), ay - rng.uniform(70, 170)
            for k in range(5):
                a = TAU * k / 5
                ctx.arc(x + 6 * math.cos(a), y + 6 * math.sin(a), 4.5, 0, TAU)
                ctx.set_source_rgba(*col, .95)
                ctx.fill()
            ctx.arc(x, y, 3, 0, TAU)
            ctx.set_source_rgb(.95, .70, .22)
            ctx.fill()
    grain(s.surf, rng, 8)
    return s


def make_wheat(rng):
    w, h = 360, 300
    ax, ay = 180, 292
    s = Sprite(w, h, ax, ay, 20)
    ctx = s.ctx()
    pal = GPAL["wheat"]
    blades(ctx, rng, ax, ay, 40, 150, 270, 140, pal, wmax=5)
    for _ in range(rng.randint(14, 22)):          # ears
        x, y = ax + rng.uniform(-120, 120), ay - rng.uniform(200, 280)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rng.uniform(-.35, .35))
        ctx.scale(1, 3.2)
        ctx.arc(0, 0, 6.5, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(*rng.choice(pal[1:]))
        ctx.fill()
    grain(s.surf, rng, 8)
    return s


def make_sunflower(rng):
    w, h = 260, 620
    ax, ay = 130, 608
    s = Sprite(w, h, ax, ay, 30)
    ctx = s.ctx()
    hx, hy = ax + rng.uniform(-20, 20), rng.uniform(90, 130)
    ctx.move_to(ax, ay)
    ctx.curve_to(ax, ay - 200, hx, hy + 200, hx, hy + 30)
    ctx.set_source_rgb(.24, .42, .18)
    ctx.set_line_width(12)
    ctx.stroke()
    for k in range(4):                           # leaves
        y = ay - 120 - k * 100
        sd = -1 if k % 2 else 1
        ctx.save()
        ctx.translate(ax + sd * 40, y)
        ctx.rotate(sd * .5)
        ctx.scale(1.8, .8)
        ctx.arc(0, 0, 30, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(*rng.choice([(.26, .48, .18), (.36, .58, .22)]))
        ctx.fill()
    for i in range(22):                          # petals
        a = TAU * i / 22
        ctx.save()
        ctx.translate(hx + 58 * math.cos(a), hy + 58 * math.sin(a) * .9)
        ctx.rotate(a)
        ctx.scale(1.9, .7)
        ctx.arc(0, 0, 18, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(*rng.choice([(.99, .78, .14), (.98, .70, .10), (1, .86, .30)]))
        ctx.fill()
    ctx.arc(hx, hy, 42, 0, TAU)
    ctx.set_source_rgb(.36, .22, .10)
    ctx.fill()
    ctx.arc(hx - 10, hy - 10, 24, 0, TAU)
    ctx.set_source_rgba(.52, .34, .16, .8)
    ctx.fill()
    grain(s.surf, rng, 8)
    return s


def make_barn(rng):
    """A red barn with a solar roof and a little greenhouse beside it."""
    w, h = 1300, 760
    ax, ay = 650, 740
    s = Sprite(w, h, ax, ay, 60)
    ctx = s.ctx()
    bx0, bx1, by = 250, 900, 740
    ctx.move_to(bx0, by)
    ctx.line_to(bx0, 380)
    ctx.line_to(575, 150)
    ctx.line_to(bx1, 380)
    ctx.line_to(bx1, by)
    ctx.close_path()
    ctx.set_source_rgb(.66, .22, .16)
    ctx.fill()
    for i in range(14):                         # boards
        x = bx0 + 20 + i * 46
        ctx.move_to(x, by)
        ctx.line_to(x, 250 + abs(x - 575) * .7 if x < 900 else 380)
        ctx.set_source_rgba(.40, .12, .08, .35)
        ctx.set_line_width(3)
        ctx.stroke()
    ctx.move_to(bx0 - 30, 395)                  # roof: solar panels
    ctx.line_to(575, 130)
    ctx.line_to(bx1 + 30, 395)
    ctx.line_to(bx1 + 30, 425)
    ctx.line_to(575, 165)
    ctx.line_to(bx0 - 30, 425)
    ctx.close_path()
    ctx.set_source_rgb(.18, .22, .32)
    ctx.fill()
    for i in range(1, 9):
        t = i / 9
        ctx.move_to(bx0 - 30 + (575 - bx0 + 30) * t, 395 - 265 * t)
        ctx.line_to(bx0 - 30 + (575 - bx0 + 30) * t, 425 - 260 * t)
        ctx.move_to(575 + (bx1 + 30 - 575) * t, 130 + 265 * t)
        ctx.line_to(575 + (bx1 + 30 - 575) * t, 165 + 260 * t)
    ctx.set_source_rgba(.70, .82, .92, .55)
    ctx.set_line_width(2.5)
    ctx.stroke()
    g = cairo.LinearGradient(bx0, 150, bx1, 420)
    g.add_color_stop_rgba(0, 1, .95, .80, .35)
    g.add_color_stop_rgba(.5, 1, .95, .80, 0)
    ctx.move_to(bx0 - 30, 395)
    ctx.line_to(575, 130)
    ctx.line_to(575, 165)
    ctx.line_to(bx0 - 30, 425)
    ctx.close_path()
    ctx.set_source(g)
    ctx.fill()
    ctx.rectangle(500, 520, 150, 220)           # doors
    ctx.set_source_rgb(.92, .88, .78)
    ctx.fill()
    ctx.rectangle(515, 535, 120, 205)
    ctx.set_source_rgb(.56, .18, .13)
    ctx.fill()
    ctx.move_to(515, 535)
    ctx.line_to(635, 740)
    ctx.move_to(635, 535)
    ctx.line_to(515, 740)
    ctx.set_source_rgb(.92, .88, .78)
    ctx.set_line_width(8)
    ctx.stroke()
    ctx.arc(575, 330, 40, 0, TAU)               # loft window
    ctx.set_source_rgb(.92, .88, .78)
    ctx.fill()
    ctx.arc(575, 330, 30, 0, TAU)
    ctx.set_source_rgb(.98, .86, .56)
    ctx.fill()
    gx0, gx1, gy = 930, 1260, 740               # greenhouse
    ctx.move_to(gx0, gy)
    ctx.line_to(gx0, 560)
    ctx.curve_to(gx0, 470, gx1, 470, gx1, 560)
    ctx.line_to(gx1, gy)
    ctx.close_path()
    ctx.set_source_rgba(.78, .90, .88, .85)
    ctx.fill_preserve()
    ctx.set_source_rgb(.85, .88, .84)
    ctx.set_line_width(5)
    ctx.stroke()
    for i in range(1, 6):
        x = gx0 + (gx1 - gx0) * i / 6
        ctx.move_to(x, gy)
        ctx.line_to(x, 505)
    ctx.set_line_width(3)
    ctx.stroke()
    clumps = [(gx0 + 40 + 50 * i + rng.uniform(-10, 10), 690 + rng.uniform(-20, 10), rng.uniform(28, 42)) for i in range(6)]
    paint_clumps(ctx, clumps, GPAL["grass"], rng, (1050, 640), (160, 60))
    hedge = [(rng.uniform(60, 1260), rng.uniform(700, 730), rng.uniform(30, 55)) for _ in range(18)]
    hedge = [c for c in hedge if not (480 < c[0] < 670)]
    hedge.sort(key=lambda c: c[1])
    paint_clumps(ctx, hedge, GPAL["hedge"], rng, (600, 680), (600, 60))
    shade(ctx, w, h, .30)
    grain(s.surf, rng, 7)
    return s


# ---------------------------------------------------------- the workers ---
SKINS = [(.96, .80, .66), (.86, .64, .46), (.70, .48, .32), (.52, .34, .22), (.38, .25, .17), (.92, .74, .58)]
SHIRTS = [(.90, .88, .80), (.36, .52, .70), (.82, .44, .32), (.56, .66, .42), (.94, .78, .40), (.70, .56, .76),
          (.86, .62, .62)]
PANTS = [(.28, .36, .52), (.42, .32, .24), (.36, .40, .30), (.22, .26, .34), (.56, .46, .34)]
HAIR = [(.18, .12, .08), (.32, .20, .12), (.08, .06, .05), (.62, .52, .40), (.80, .80, .78)]
STRAW = (.90, .78, .46)


def limb(ctx, pts, width, col):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.set_source_rgb(*col)
    ctx.set_line_width(width)
    ctx.stroke()


def basket(ctx, x, y, s, fruit_cols, rng):
    ctx.move_to(x - 46 * s, y - 40 * s)
    ctx.line_to(x + 46 * s, y - 40 * s)
    ctx.line_to(x + 36 * s, y + 10 * s)
    ctx.line_to(x - 36 * s, y + 10 * s)
    ctx.close_path()
    ctx.set_source_rgb(.66, .48, .26)
    ctx.fill()
    for k in range(3):
        yy = y - 28 * s + k * 14 * s
        ctx.move_to(x - 44 * s + k * 3 * s, yy)
        ctx.line_to(x + 44 * s - k * 3 * s, yy)
    ctx.set_source_rgba(.44, .30, .14, .8)
    ctx.set_line_width(3 * s)
    ctx.stroke()
    r = random.Random(int(x * 7 + y))
    for k in range(6):
        ctx.arc(x - 30 * s + k * 12 * s, y - 44 * s - r.uniform(0, 8) * s, 9 * s, 0, TAU)
        ctx.set_source_rgb(*r.choice(fruit_cols))
        ctx.fill()


def draw_person(ctx, look, pose, t):
    """A farm worker, about 600 px tall, feet at (0, 0). pose: reach | bend | kneel | carry.
    t in [0, 1): where in the picking motion."""
    skin, shirt, pants, hair, hat, dress, fruit = look
    sw = math.sin(TAU * t)
    br = 5 * math.sin(TAU * t + 1.0)                  # breathing sway of the upper body
    if pose == "reach":
        hip = (0, -300)
        sh = (4, -470 + br)
        legs = [((-22, -300), (-28, -150), (-30, 0)), ((22, -300), (26, -150), (30, 0))]
        up = .5 + .5 * sw
        arm_up = [(sh[0] + 26, sh[1] + 8), (sh[0] + 96 - 10 * up, sh[1] - 50 - 30 * up), (sh[0] + 84 + 14 * up, sh[1] - 170 - 60 * up)]
        arm_down = [(sh[0] - 22, sh[1] + 8), (sh[0] - 46, sh[1] + 100), (sh[0] - 40, sh[1] + 190)]
        head = (sh[0] + 6, sh[1] - 62)
        bask = (sh[0] - 48, sh[1] + 238)
        lean = 0
    elif pose == "bend":
        hip = (0, -290)
        sh = (120 + br, -400 + br * .6)
        legs = [((-18, -290), (-26, -140), (-34, 0)), ((18, -290), (28, -140), (36, 0))]
        reach = .5 + .5 * sw
        arm_up = [(sh[0] + 10, sh[1] + 10), (sh[0] + 50, sh[1] + 110), (sh[0] + 70 + 20 * reach, sh[1] + 230 + 50 * reach)]
        arm_down = [(sh[0] - 10, sh[1] + 10), (sh[0] + 20, sh[1] + 120), (sh[0] + 50 - 30 * reach, sh[1] + 220)]
        head = (sh[0] + 62, sh[1] - 26)
        bask = (-120, 0)
        lean = .9
    elif pose == "kneel":
        hip = (0, -170)
        sh = (40, -350 + br)
        legs = [((-14, -170), (80, -150), (70, 0)), ((14, -170), (-60, -40), (-150, 0))]
        reach = .5 + .5 * sw
        arm_up = [(sh[0] + 14, sh[1] + 8), (sh[0] + 90, sh[1] + 80), (sh[0] + 150 + 30 * reach, sh[1] + 200 + 40 * reach)]
        arm_down = [(sh[0] - 8, sh[1] + 8), (sh[0] + 50, sh[1] + 110), (sh[0] + 110, sh[1] + 200 - 30 * reach)]
        head = (sh[0] + 22, sh[1] - 62)
        bask = (230, 0)
        lean = .35
    else:   # carry: a crate on the shoulder, walking (one stride per cycle)
        bob = 10 * abs(math.cos(TAU * t))
        hip = (0, -300 + bob)
        sh = (8, -470 + bob)
        lift0, lift1 = max(0, math.cos(TAU * t)) * 26, max(0, -math.cos(TAU * t)) * 26
        legs = [((-14, -300 + bob), (-6 + 46 * sw, -150), (-10 + 74 * sw, -lift0)),
                ((14, -300 + bob), (14 - 46 * sw, -150), (10 - 74 * sw, -lift1))]
        arm_up = [(sh[0] + 22, sh[1] + 8), (sh[0] + 56, sh[1] - 40), (sh[0] + 50, sh[1] - 110)]
        arm_down = [(sh[0] - 14, sh[1] + 8), (sh[0] - 20 - 30 * sw, sh[1] + 100), (sh[0] - 10 - 56 * sw, sh[1] + 178)]
        head = (sh[0] - 8, sh[1] - 62)
        bask = None
        lean = 0
    # back arm and leg first, darker
    dk = lambda c, k=.78: tuple(x * k for x in c)     # noqa: E731
    limb(ctx, legs[1], 50, dk(pants))
    if pose != "kneel" or True:
        limb(ctx, arm_down[1:], 24, dk(skin))
        limb(ctx, arm_down[:2], 32, dk(shirt))
        ctx.arc(*arm_down[1], 17, 0, TAU)
        ctx.set_source_rgb(*dk(shirt, .9))
        ctx.fill()
        limb(ctx, [arm_down[-1], arm_down[-1]], 30, dk(skin))
    # torso
    ctx.save()
    hx, hy = hip
    sx, sy = sh
    ang = math.atan2(sx - hx, -(sy - hy))
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    L = math.hypot(sx - hx, sy - hy)
    ctx.move_to(-52, 10)
    ctx.curve_to(-64, -L * .5, -60, -L * .9, -42, -L - 10)
    ctx.line_to(42, -L - 10)
    ctx.curve_to(60, -L * .9, 64, -L * .5, 52, 10)
    ctx.close_path()
    ctx.set_source_rgb(*shirt)
    ctx.fill()
    if not dress:                                       # overall bib and straps
        ctx.rectangle(-30, -L * .55, 60, L * .55 + 10)
        ctx.set_source_rgb(*pants)
        ctx.fill()
        for sx_ in (-24, 24):
            ctx.move_to(sx_, -L * .55)
            ctx.line_to(sx_ * 1.1, -L - 4)
        ctx.set_line_width(10)
        ctx.stroke()
        ctx.rectangle(-16, -L * .48, 32, 26)             # bib pocket
        ctx.set_source_rgb(*dk(pants, .86))
        ctx.fill()
        for sx_ in (-24, 24):                           # buttons
            ctx.arc(sx_, -L * .55 + 2, 5.5, 0, TAU)
            ctx.set_source_rgb(.86, .74, .42)
            ctx.fill()
    ctx.move_to(-22, -L - 10)                           # collar
    ctx.line_to(0, -L + 16)
    ctx.line_to(22, -L - 10)
    ctx.set_source_rgb(*[min(1, c * 1.12) for c in shirt])
    ctx.set_line_width(8)
    ctx.stroke()
    ctx.restore()
    if dress:                                   # skirt hangs from the hips
        hx, hy = hip
        kx = (legs[0][1][0] + legs[1][1][0]) / 2
        ky = max(legs[0][1][1], legs[1][1][1]) + 30
        ctx.move_to(hx - 50, hy - 30)
        ctx.line_to(hx + 50, hy - 30)
        ctx.line_to(kx + 78, ky)
        ctx.curve_to(kx + 30, ky + 14, kx - 30, ky + 14, kx - 78, ky)
        ctx.close_path()
        ctx.set_source_rgb(*pants)
        ctx.fill()
    if not dress:
        limb(ctx, legs[0], 52, pants)
    else:
        limb(ctx, [(legs[0][1][0] * .6, legs[0][1][1] * .5), legs[0][2]], 30, skin)
        limb(ctx, [(legs[1][1][0] * .6, legs[1][1][1] * .5), legs[1][2]], 30, dk(skin))
    for lg in legs:                             # boots
        bx, by = lg[-1]
        ctx.save()
        ctx.translate(bx + 12, by - 8)
        ctx.scale(1.6, .8)
        ctx.arc(0, 0, 22, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(.26, .18, .12)
        ctx.fill()
    # head, hair, hat
    hx, hy = head
    ctx.arc(hx, hy + 30, 22, 0, TAU)            # neck
    ctx.set_source_rgb(*dk(skin, .9))
    ctx.fill()
    ctx.arc(hx, hy, 44, 0, TAU)
    ctx.set_source_rgb(*skin)
    ctx.fill()
    ctx.arc(hx - 16, hy + 2, 44, math.pi * .55, math.pi * 1.45)   # hair at the back
    ctx.set_source_rgb(*hair)
    ctx.fill()
    ctx.arc(hx + 24, hy + 14, 9, 0, TAU)        # cheek
    ctx.set_source_rgba(.92, .45, .40, .35)
    ctx.fill()
    ctx.arc(hx - 4, hy + 6, 10, 0, TAU)         # ear
    ctx.set_source_rgb(*dk(skin, .88))
    ctx.fill()
    ctx.arc(hx + 42, hy + 6, 8.5, 0, TAU)       # nose
    ctx.set_source_rgb(*dk(skin, .94))
    ctx.fill()
    ctx.arc(hx + 26, hy + 18, 9, math.pi * .2, math.pi * .8)    # a small smile
    ctx.set_source_rgb(*dk(skin, .55))
    ctx.set_line_width(3.2)
    ctx.stroke()
    if abs(t - .71) < .03:                      # blink
        ctx.move_to(hx + 16, hy - 3)
        ctx.line_to(hx + 28, hy - 3)
        ctx.set_source_rgb(.16, .10, .08)
        ctx.set_line_width(3)
        ctx.stroke()
    else:
        ctx.save()
        ctx.translate(hx + 22, hy - 4)
        ctx.scale(.85, 1.15)
        ctx.arc(0, 0, 5.5, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(.16, .10, .08)
        ctx.fill()
    ctx.move_to(hx + 14, hy - 16)               # brow
    ctx.curve_to(hx + 20, hy - 20, hx + 26, hy - 20, hx + 31, hy - 16)
    ctx.set_source_rgb(*dk(hair, .9))
    ctx.set_line_width(3.5)
    ctx.stroke()
    if hat == "straw":
        ctx.save()
        ctx.translate(hx, hy - 36)
        ctx.rotate(lean * .3)
        ctx.scale(2.2, .38)
        ctx.arc(0, 0, 44, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(*STRAW)
        ctx.fill()
        ctx.arc(hx, hy - 44, 32, math.pi, TAU)
        ctx.set_source_rgb(*dk(STRAW, .92))
        ctx.fill()
        ctx.rectangle(hx - 32, hy - 50, 64, 8)
        ctx.set_source_rgb(.70, .26, .20)
        ctx.fill()
    elif hat == "scarf":
        ctx.arc(hx - 4, hy - 8, 47, math.pi * .9, TAU * 1.02)
        ctx.set_source_rgb(*rng_scarf(look))
        ctx.fill()
    elif hat == "cap":
        ctx.arc(hx, hy - 10, 44, math.pi, TAU)
        ctx.set_source_rgb(.30, .44, .36)
        ctx.fill()
        ctx.save()
        ctx.translate(hx + 44, hy - 12)
        ctx.scale(1.6, .3)
        ctx.arc(0, 0, 22, 0, TAU)
        ctx.restore()
        ctx.fill()
    else:   # bun
        ctx.arc(hx - 6, hy - 40, 20, 0, TAU)
        ctx.set_source_rgb(*hair)
        ctx.fill()
        ctx.arc(hx, hy - 6, 44, math.pi * 1.02, TAU * .99)
        ctx.fill()
    # front arm, sleeve rolled to the elbow
    limb(ctx, arm_up[1:], 26, skin)
    limb(ctx, arm_up[:2], 34, shirt)
    ctx.arc(*arm_up[1], 18, 0, TAU)
    ctx.set_source_rgb(*[min(1, c * 1.12) for c in shirt])
    ctx.fill()
    hxy = arm_up[-1]
    ctx.arc(hxy[0], hxy[1], 17, 0, TAU)
    ctx.set_source_rgb(*skin)
    ctx.fill()
    if pose in ("reach", "kneel", "bend") and (sw > .2):
        ctx.arc(hxy[0] + 4, hxy[1] - 6, 13, 0, TAU)  # a picked fruit in hand
        ctx.set_source_rgb(*fruit[0])
        ctx.fill()
    if pose == "carry":
        ctx.translate(sh[0] - 8, sh[1] + 470)
        ctx.rectangle(-30, -700, 150, 100)
        ctx.set_source_rgb(.70, .52, .30)
        ctx.fill()
        r = random.Random(7)
        for k in range(7):
            ctx.arc(-14 + k * 20, -706 - r.uniform(0, 10), 14, 0, TAU)
            ctx.set_source_rgb(*r.choice(fruit))
            ctx.fill()
    if bask:
        basket(ctx, bask[0], bask[1], 1.3, fruit, None)


def rng_scarf(look):
    return [(.86, .40, .34), (.40, .60, .76), (.94, .80, .36), (.58, .44, .70)][hash(look[1]) % 4]


def draw_picker_bot(ctx, look, t):
    """Tall orchard robot: a parasol of solar cells, a round head with one warm eye,
    one long arm reaching into the tree, a basket on its chest; three wheels."""
    body, trim, fruit = look
    sw = .5 + .5 * math.sin(TAU * t)
    # wheels and base
    for x in (-70, 70):
        ctx.arc(x, -36, 36, 0, TAU)
        ctx.set_source_rgb(.24, .24, .26)
        ctx.fill()
        ctx.arc(x, -36, 16, 0, TAU)
        ctx.set_source_rgb(*trim)
        ctx.fill()
    ctx.move_to(-100, -60)
    ctx.curve_to(-100, -120, 100, -120, 100, -60)
    ctx.close_path()
    ctx.set_source_rgb(*[c * .85 for c in body])
    ctx.fill()
    ctx.save()
    ctx.translate(0, 4 * math.sin(TAU * t + 2.0))
    # mast and body (a rounded barrel)
    ctx.rectangle(-14, -260, 28, 180)
    ctx.set_source_rgb(.55, .50, .44)
    ctx.fill()
    ctx.save()
    ctx.translate(0, -360)
    ctx.scale(1, 1.25)
    ctx.arc(0, 0, 92, 0, TAU)
    ctx.restore()
    ctx.set_source_rgb(*body)
    ctx.fill()
    ctx.save()
    ctx.translate(-26, -390)
    ctx.scale(1, 1.25)
    ctx.arc(0, 0, 56, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(1, 1, .96, .45)
    ctx.fill()
    ctx.rectangle(-92, -340, 184, 14)           # trim band
    ctx.set_source_rgb(*trim)
    ctx.fill()
    basket(ctx, 0, -250, 1.25, fruit, None)
    # head
    ctx.arc(0, -520, 62, 0, TAU)
    ctx.set_source_rgb(*body)
    ctx.fill()
    ctx.arc(-14, -536, 38, 0, TAU)
    ctx.set_source_rgba(1, 1, .96, .5)
    ctx.fill()
    ctx.arc(18, -520, 22, 0, TAU)                # the eye
    ctx.set_source_rgb(.20, .22, .24)
    ctx.fill()
    eg = cairo.RadialGradient(18, -520, 2, 18, -520, 18)
    eg.add_color_stop_rgb(0, 1, .96, .70)
    eg.add_color_stop_rgb(1, .96, .70, .30)
    if abs(t - .4) < .03:                       # blink
        ctx.rectangle(4, -522, 28, 4)
        ctx.set_source(eg)
        ctx.fill()
    else:
        ctx.arc(18, -520, 15, 0, TAU)
        ctx.set_source(eg)
        ctx.fill()
    k = .5 + .5 * math.sin(TAU * t)              # status light
    ctx.arc(52, -380, 9, 0, TAU)
    ctx.set_source_rgba(.50, .90, .55, .45 + .5 * k)
    ctx.fill()
    # parasol of solar cells
    ctx.move_to(0, -580)
    ctx.line_to(0, -660)
    ctx.set_source_rgb(.45, .42, .38)
    ctx.set_line_width(8)
    ctx.stroke()
    ctx.move_to(-170, -640)
    ctx.curve_to(-90, -700, 90, -700, 170, -640)
    ctx.line_to(150, -620)
    ctx.curve_to(80, -664, -80, -664, -150, -620)
    ctx.close_path()
    ctx.set_source_rgb(.16, .22, .34)
    ctx.fill_preserve()
    ctx.set_source_rgb(*trim)
    ctx.set_line_width(5)
    ctx.stroke()
    for i in range(-3, 4):
        ctx.move_to(i * 44, -690 + abs(i) * 9)
        ctx.line_to(i * 40, -650 + abs(i) * 8)
    ctx.set_source_rgba(.70, .84, .94, .5)
    ctx.set_line_width(2.5)
    ctx.stroke()
    ctx.move_to(-130, -650)
    ctx.curve_to(-60, -686, 0, -690, 40, -688)
    ctx.set_source_rgba(1, .96, .80, .45)
    ctx.set_line_width(5)
    ctx.stroke()
    # a sprig on top
    ctx.move_to(0, -690)
    ctx.curve_to(4, -720, 16, -730, 20, -740)
    ctx.set_source_rgb(.30, .52, .22)
    ctx.set_line_width(5)
    ctx.stroke()
    for sx_, sy_ in ((12, -728), (26, -744)):
        ctx.save()
        ctx.translate(sx_, sy_)
        ctx.rotate(-.6)
        ctx.scale(1.8, .9)
        ctx.arc(0, 0, 8, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(.44, .70, .28)
        ctx.fill()
    # the long arm, reaching up into the tree
    shx, shy = 80, -420
    el = (shx + 90, shy - 90 - 40 * sw)
    hd = (el[0] + 40 + 30 * sw, el[1] - 150 - 60 * sw)
    limb(ctx, [(shx, shy), el, hd], 30, (.66, .62, .56))
    ctx.arc(el[0], el[1], 16, 0, TAU)
    ctx.set_source_rgb(*trim)
    ctx.fill()
    for a in (-.5, .5):                           # soft two-finger grip
        ctx.move_to(*hd)
        ctx.line_to(hd[0] + 26 * math.sin(a), hd[1] - 26 * math.cos(a))
    ctx.set_source_rgb(.40, .38, .36)
    ctx.set_line_width(9)
    ctx.stroke()
    if sw < .5:
        ctx.arc(hd[0], hd[1] - 20, 13, 0, TAU)
        ctx.set_source_rgb(*fruit[0])
        ctx.fill()
    # the other arm, holding the basket rim
    limb(ctx, [(-80, -410), (-110, -330), (-60, -280)], 18, (.62, .58, .52))
    ctx.restore()


def draw_rover(ctx, look, t):
    """Low field rover: four wheels, a flat solar roof, a crate of vegetables,
    a small arm dipping down to the row."""
    body, trim, veg = look
    sw = .5 + .5 * math.sin(TAU * t)
    for x in (-150, -60, 60, 150):
        ctx.arc(x, -40, 40, 0, TAU)
        ctx.set_source_rgb(.22, .22, .24)
        ctx.fill()
        ctx.arc(x, -40, 18, 0, TAU)
        ctx.set_source_rgb(*trim)
        ctx.fill()
    ctx.move_to(-200, -70)
    ctx.line_to(200, -70)
    ctx.curve_to(220, -70, 220, -170, 190, -180)
    ctx.line_to(-190, -180)
    ctx.curve_to(-220, -170, -220, -70, -200, -70)
    ctx.close_path()
    ctx.set_source_rgb(*body)
    ctx.fill()
    ctx.rectangle(-190, -120, 380, 12)
    ctx.set_source_rgb(*trim)
    ctx.fill()
    ctx.arc(170, -140, 16, 0, TAU)               # eye
    ctx.set_source_rgb(.20, .22, .24)
    ctx.fill()
    if abs(t - .6) < .03:
        ctx.rectangle(160, -142, 20, 4)
    else:
        ctx.arc(170, -140, 10, 0, TAU)
    ctx.set_source_rgb(1, .90, .55)
    ctx.fill()
    ctx.rectangle(-170, -250, 220, 75)           # crate
    ctx.set_source_rgb(.70, .52, .30)
    ctx.fill()
    r = random.Random(3)
    for k in range(9):
        x = -155 + k * 24
        ctx.arc(x, -258 - r.uniform(0, 12), 16, 0, TAU)
        ctx.set_source_rgb(*r.choice(veg))
        ctx.fill()
    for x in (-160, 160):                        # roof posts and the solar roof
        ctx.rectangle(x - 6, -330, 12, 150)
        ctx.set_source_rgb(.50, .46, .40)
        ctx.fill()
    ctx.move_to(-230, -320)
    ctx.line_to(230, -320)
    ctx.line_to(210, -350)
    ctx.line_to(-210, -350)
    ctx.close_path()
    ctx.set_source_rgb(.16, .22, .34)
    ctx.fill()
    for i in range(1, 8):
        x = -230 + 460 * i / 8
        ctx.move_to(x, -320)
        ctx.line_to(x * .93, -350)
    ctx.set_source_rgba(.70, .84, .94, .5)
    ctx.set_line_width(2)
    ctx.stroke()
    ctx.move_to(-200, -347)
    ctx.line_to(60, -347)
    ctx.set_source_rgba(1, .96, .80, .5)
    ctx.set_line_width(4)
    ctx.stroke()
    # the arm, dipping to the plants and up again
    base = (120, -180)
    el = (200, -230 + 30 * sw)
    hd = (250, -60 + 40 * (1 - sw))
    limb(ctx, [base, el, hd], 16, (.62, .58, .52))
    ctx.arc(el[0], el[1], 12, 0, TAU)
    ctx.set_source_rgb(*trim)
    ctx.fill()
    if sw > .5:
        ctx.arc(hd[0], hd[1] - 14, 14, 0, TAU)
        ctx.set_source_rgb(*veg[0])
        ctx.fill()


def _shifted(a, ox, oy):
    h, w = a.shape
    out = np.zeros_like(a)
    out[max(0, -oy):h - max(0, oy), max(0, -ox):w - max(0, ox)] = a[max(0, oy):h - max(0, -oy), max(0, ox):w - max(0, -ox)]
    return out


def rim_light(surf, col=(1.0, .86, .56), k=.8, lx=1.0, ly=-.55):
    """Warm light on the edges that face the low sun (screen right, a little up)."""
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    arr = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w]
    a = arr[..., 3].astype(np.float32) / 255
    acc = np.zeros_like(a)
    ds = (2, 4, 7, 11, 16)
    for d in ds:
        acc += _shifted(a, int(round(lx * d)), int(round(ly * d)))
    r = a * np.clip(1 - acc / len(ds), 0, 1) ** 1.4 * k
    for c, v in ((2, col[0]), (1, col[1]), (0, col[2])):      # BGRA, premultiplied
        ch = arr[..., c].astype(np.float32)
        arr[..., c] = np.clip(ch * (1 - r) + v * 255 * a * r, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def make_figure(rng, kind, frames=24):
    """A worker's motion as `frames` sprites, for each facing: {False: [...], True: [...]}
    (True = mirrored). The light is put on after mirroring, so it always comes from the sun."""
    out = []
    if kind in ("reach", "bend", "kneel", "carry"):
        look = (rng.choice(SKINS), rng.choice(SHIRTS), rng.choice(PANTS), rng.choice(HAIR),
                rng.choice(["straw", "straw", "scarf", "cap", "bun"]), rng.random() < .35,
                FRUIT[rng.choice(list(FRUIT))])
        w, h, ax, ay, top = 720, 820, 300, 790, 70
        draw = lambda ctx, t: draw_person(ctx, look, kind, t)   # noqa: E731
    elif kind == "picker":
        look = (rng.choice([(.94, .92, .86), (.86, .90, .84), (.95, .88, .78)]),
                rng.choice([(.30, .58, .44), (.80, .50, .30), (.36, .56, .70)]), FRUIT[rng.choice(list(FRUIT))])
        w, h, ax, ay, top = 760, 900, 300, 880, 130
        draw = lambda ctx, t: draw_picker_bot(ctx, look, t)   # noqa: E731
    else:   # rover
        look = (rng.choice([(.92, .90, .84), (.84, .88, .80)]),
                rng.choice([(.30, .58, .44), (.80, .50, .30)]),
                [(.40, .66, .28), (.86, .36, .20), (.95, .62, .20), (.56, .30, .50), (.70, .80, .36)])
        w, h, ax, ay, top = 620, 420, 300, 400, 30
        draw = lambda ctx, t: draw_rover(ctx, look, t)   # noqa: E731
    seed = rng.randrange(1 << 30)
    out = {}
    for mirror in (False, True):
        out[mirror] = []
        for i in range(frames):
            x0 = w - ax if mirror else ax
            s = Sprite(w, h, x0, ay, top)
            ctx = s.ctx()
            ctx.translate(x0, ay)
            if mirror:
                ctx.scale(-1, 1)
            draw(ctx, i / frames)
            ctx = s.ctx()                       # light in sprite (screen) space: sun to the right
            g = cairo.LinearGradient(w, 0, 0, h) if VIEW_DIR > 0 else cairo.LinearGradient(0, 0, w, h)
            g.add_color_stop_rgba(0, 1, .95, .80, .08)
            g.add_color_stop_rgba(.5, 0, 0, 0, 0)
            g.add_color_stop_rgba(1, .04, .06, .10, .24)
            ctx.set_operator(cairo.OPERATOR_ATOP)
            ctx.set_source(g)
            ctx.paint()
            if VIEW_DIR > 0:
                rim_light(s.surf)                   # backlit by the sun ahead-right
            else:
                rim_light(s.surf, k=.35, lx=-1.0, ly=-.3)   # lit from behind you, on the left
            grain(s.surf, random.Random(seed), 6)
            out[mirror].append(s)
    return out


# -------------------------------------------------------------- backdrop ---
BW = W + 1400
BH = int(HORIZON) + 40
TURBINES = []      # (x in the backdrop, y base, height px)


def ridge(ctx, rng, ybase, amp, col, lowcol, step=6, scallop=0.0, lit=0.0):
    ph = [rng.uniform(0, TAU) for _ in range(4)]
    fr = [rng.uniform(.6, 1.4) * f for f in (1 / 900, 1 / 420, 1 / 190, 1 / 70)]
    ctx.save()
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
    if lit:                                         # slopes turned toward the sun catch light
        def yat(x):
            y = ybase - amp * (.55 * math.sin(x * TAU * fr[0] + ph[0]) + .3 * math.sin(x * TAU * fr[1] + ph[1])
                               + .12 * math.sin(x * TAU * fr[2] + ph[2]) + .5)
            return y - (scallop * abs(math.sin(x * TAU * fr[3] + ph[3])) if scallop else 0)
        x = 0
        while x < BW:
            y0 = yat(x)
            slope = (yat(x + 14) - yat(x - 14)) / 28        # (smoothed, so no combing)
            if slope * VIEW_DIR > .02:
                k = min(1.0, abs(slope) * 1.4) * lit
                g = cairo.LinearGradient(0, y0 - 1, 0, y0 + amp * .8)
                g.add_color_stop_rgba(0, 1, .93, .78, .5 * k)
                g.add_color_stop_rgba(.35, 1, .93, .78, .22 * k)
                g.add_color_stop_rgba(1, 1, .93, .78, 0)
                ctx.rectangle(x, y0 - 1, 1.2, amp * .8 + 1)
                ctx.set_source(g)
                ctx.fill()
            x += 1
    ctx.restore()


def dither(surf, rng, amount):
    """Fine static noise on an opaque surface, so smooth gradients don't band in video."""
    import numpy as np
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    a = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w]
    n = np.random.default_rng(rng.randrange(1 << 30)).normal(0, amount, (h, w, 1))
    a[..., :3] = np.clip(a[..., :3].astype(np.float32) + n, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def make_backdrop():
    rng = random.Random(11 if VIEW_DIR > 0 else 12)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, BW, BH)
    ctx = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, HORIZON)
    g.add_color_stop_rgb(0, *SKY_TOP)
    g.add_color_stop_rgb(.55, *SKY_MID)
    g.add_color_stop_rgb(1, *SKY_LOW)
    ctx.set_source(g)
    ctx.paint()
    if VIEW_DIR > 0:
        sx = BW * .5 + 650                          # low sun, ahead-right
        sun = cairo.RadialGradient(sx, HORIZON - 120, 30, sx, HORIZON - 120, 1400)
        sun.add_color_stop_rgba(0, 1, .97, .82, 1)
        sun.add_color_stop_rgba(.06, 1, .93, .70, .85)
        sun.add_color_stop_rgba(.35, 1, .84, .56, .30)
        sun.add_color_stop_rgba(1, 1, .84, .56, 0)
        ctx.set_source(sun)
        ctx.paint()
    else:                                           # the sun behind you: the sky opposite it
        g = cairo.LinearGradient(0, 0, 0, HORIZON)
        g.add_color_stop_rgba(0, .30, .50, .78, .35)
        g.add_color_stop_rgba(.55, .30, .50, .78, 0)
        g.add_color_stop_rgba(.78, .98, .76, .72, .45)  # a rosy band above the hills
        g.add_color_stop_rgba(1, .98, .84, .70, .25)
        ctx.set_source(g)
        ctx.paint()
        sun = cairo.RadialGradient(BW * .5 - 900, HORIZON, 50, BW * .5 - 900, HORIZON, 1500)
        sun.add_color_stop_rgba(0, 1, .90, .70, .35)    # warmth from the sun off to the left behind
        sun.add_color_stop_rgba(1, 1, .90, .70, 0)
        ctx.set_source(sun)
        ctx.paint()
    for _ in range(8):
        x, y = rng.uniform(0, BW), rng.uniform(40, HORIZON * .40)
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(rng.uniform(180, 360), rng.uniform(6, 12))
        ctx.arc(0, 0, 1, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(1, .98, .92, .35)
        ctx.fill()
    for cx, base, cw in ((BW * .15, HORIZON * .58, 620), (BW * .42, HORIZON * .46, 760),
                         (BW * .80, HORIZON * .54, 560), (BW * .97, HORIZON * .34, 360),
                         (BW * .30, HORIZON * .76, 400), (BW * .62, HORIZON * .80, 340),
                         (BW * .04, HORIZON * .30, 300)):
        make_cloud(ctx, rng, cx, base, cw)
    ctx.set_source_rgba(1, .86, .62, .22 if VIEW_DIR > 0 else .34)   # warm the clouds
    ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ridge(ctx, rng, HORIZON - 64, 110, (.62, .70, .80), (.80, .82, .78), lit=.8)
    for i in range(7):                              # wind turbines on the far hills (blades drawn per frame)
        x = BW * (.08 + .13 * i) + rng.uniform(-60, 60)
        TURBINES.append((x, HORIZON - 40 - rng.uniform(0, 40), rng.uniform(70, 110)))
        _, yb, hgt = TURBINES[-1]
        ctx.move_to(x, yb)
        ctx.line_to(x, yb - hgt)
        ctx.set_source_rgba(.92, .94, .96, .85)
        ctx.set_line_width(3)
        ctx.stroke()
    ridge(ctx, rng, HORIZON - 26, 70, (.52, .64, .60), (.74, .76, .62), scallop=5, lit=.6)
    ridge(ctx, rng, HORIZON + 6, 40, (.50, .62, .42), HAZE, step=4, scallop=9, lit=.4)
    dither(s, rng, 2.2)                             # (no banding in the sky)
    return s


# ------------------------------------------------------------ the world ---
SPR = {}
FIG = {}          # kind -> list of frame lists
OBJS = []         # (kind, index, side, off, z0, height_m, extra)
FIELDS = []       # (side, z0, z1, kind)
PLANTS = []       # (side, off, z0, kind, size)
FLOWERS = []
FALLEN = []
PATCHES = []
PEBBLES = []
BACK = None


def build():
    global BACK
    rng = random.Random(2027)
    SPR["tree"] = {f: [make_fruit_tree(rng, f) for _ in range(4)] for f in FRUIT}
    SPR["hedge"] = [make_hedge(rng) for _ in range(6)]
    SPR["tuft"] = [make_tuft(rng) for _ in range(7)]
    SPR["wheat"] = [make_wheat(rng) for _ in range(5)]
    SPR["sun"] = [make_sunflower(rng) for _ in range(5)]
    SPR["barn"] = [make_barn(rng)]
    BACK = make_backdrop()

    def add(kind, side, off, z0, hm, idx=None, extra=None):
        pool = SPR[kind] if kind in SPR else FIG[kind]
        OBJS.append((kind, rng.randrange(len(pool)) if idx is None else idx, side, off, z0 % LOOP_M, hm, extra))

    # what lines each side of the road, one loop's worth (z0, z1, kind)
    FIELDS.extend([(-1, 0, 30, "orchard:apple"), (-1, 30, 36, "meadow"), (-1, 36, 66, "veg"),
                   (-1, 66, 72, "meadow"), (-1, 72, 98, "wheat"), (-1, 98, 120, "orchard:plum"),
                   (1, 0, 22, "veg"), (1, 22, 26, "meadow"), (1, 26, 60, "orchard:peach"),
                   (1, 60, 64, "meadow"), (1, 64, 84, "sunflowers"), (1, 84, 88, "meadow"),
                   (1, 88, 120, "orchard:lemon")])

    # the workers: (field, side, off, z, kind, cycles per loop)
    crew = [(-1, 5.6, 8, "reach"), (-1, 9.8, 20, "picker"), (-1, 4.6, 27, "carry"),
            (-1, 5.3, 44, "bend"), (-1, 7.5, 52, "rover"), (-1, 5.0, 60, "kneel"),
            (-1, 5.8, 104, "reach"), (-1, 9.8, 112, "picker"), (-1, 4.8, 80, "carry"),
            (1, 5.0, 6, "kneel"), (1, 8.0, 14, "rover"), (1, 5.6, 31, "reach"),
            (1, 9.8, 40, "picker"), (1, 5.8, 52, "reach"), (1, 4.6, 74, "carry"),
            (1, 5.6, 94, "picker"), (1, 9.8, 104, "reach"), (1, 5.3, 116, "bend"),
            (1, 14.0, 46, "reach"), (-1, 14.0, 14, "reach"), (-1, 6.2, 36, "bend"), (1, 7.0, 20, "kneel")]
    for kind in ("reach", "bend", "kneel", "carry", "picker", "rover"):
        FIG[kind] = [make_figure(rng, kind) for _ in range(3 if kind in ("reach", "picker") else 2)]
    for side, off, z, kind in crew:
        hm = {"reach": 1.70, "bend": 1.45, "kneel": 1.10, "carry": 2.10, "picker": 2.45, "rover": 1.05}[kind]
        if kind == "carry":     # 36 strides a loop, 4 trips out and back of 2.4 m: a slow stroll
            add(kind, side, off, z, hm, extra=(36, rng.uniform(0, 1), 4, 2.4))
        else:
            add(kind, side, off, z, hm, extra=(rng.randint(4, 8), rng.uniform(0, 1)))

    for side, z0, z1, kind in FIELDS:
        ln = (z1 - z0) % LOOP_M or LOOP_M
        if kind.startswith("orchard"):
            fruit = kind.split(":")[1]
            for row in range(9):
                off = 6.0 + row * 4.2 + (2.1 if row % 2 else 0)
                z = z0 + 2.0 + (1.6 if row % 2 else 0)
                while z < z0 + ln - 1.5:
                    OBJS.append(("tree", fruit, side, off + rng.uniform(-.3, .3), z % LOOP_M,
                                 rng.uniform(3.6, 4.6), (rng.randrange(4),)))
                    if row < 3:
                        for _ in range(rng.randint(1, 4)):
                            FALLEN.append((side, off + rng.uniform(-1.4, 1.4), (z + rng.uniform(-1.4, 1.4)) % LOOP_M,
                                           rng.choice(FRUIT[fruit])))
                    z += rng.uniform(3.6, 4.4)
        elif kind == "veg":
            for row in range(16):
                off = 4.8 + row * 1.1
                if off > 14:
                    break
                z = z0 + rng.uniform(.5, 1.0)
                vk = rng.choice(["cabbage", "lettuce", "lettuce", "squash", "tomato"]) if row % 3 == 0 else (
                    "cabbage" if row % 3 == 1 else "lettuce")
                while z < z0 + ln - .5:
                    PLANTS.append((side, off, z % LOOP_M, vk, rng.uniform(.8, 1.15)))
                    z += rng.uniform(.55, .75)
        elif kind == "wheat":
            z = z0 + .5
            while z < z0 + ln - .5:
                for off in (4.4, 5.2, 6.0):
                    add("wheat", side, off + rng.uniform(-.3, .3), z + rng.uniform(-.3, .3), rng.uniform(.95, 1.2))
                z += rng.uniform(.9, 1.3)
        elif kind == "sunflowers":
            for row in range(6):
                off = 5.0 + row * 1.4
                z = z0 + rng.uniform(.2, .8)
                while z < z0 + ln - .4:
                    add("sun", side, off + rng.uniform(-.2, .2), z, rng.uniform(1.6, 2.1))
                    z += rng.uniform(.7, 1.0)
        else:   # meadow: a hedge between fields
            z = z0 + .8
            while z < z0 + ln - .5:
                add("hedge", side, rng.uniform(5, 20), z, rng.uniform(1.3, 2.0))
                z += rng.uniform(1.5, 2.5)
    # the barn, out across the fields
    add("barn", 1, 48, 70, 9.5, idx=0)
    add("barn", -1, 60, 10, 9.5, idx=0)
    # the verges: grass, flowers, and a post-and-rail fence in stretches
    for side in (-1, 1):
        z = rng.uniform(0, 1)
        while z < LOOP_M:
            add("tuft", side, rng.uniform(2.2, 3.4), z, rng.uniform(.45, .8))
            z += rng.uniform(.8, 1.8)
        for _ in range(520):
            FLOWERS.append((side, rng.uniform(2.0, 3.8), rng.uniform(0, LOOP_M),
                            rng.choice([(1, 1, .95), (1, .9, .45), (1, .78, .86), (.82, .76, 1), (.98, .56, .40)])))
    for side, z0, z1, kind in FIELDS:
        if kind.startswith("orchard") or kind == "meadow":
            ln = (z1 - z0) % LOOP_M or LOOP_M
            for _ in range(int(ln * 9)):
                PATCHES.append((side, rng.uniform(4.4, 40), (z0 + rng.uniform(0, ln)) % LOOP_M, rng.uniform(.6, 2.0),
                                rng.choice([(.30, .48, .18), (.50, .66, .28), (.60, .72, .32), (.26, .42, .18)])))
    for _ in range(1400):
        PEBBLES.append((rng.uniform(-ROAD_HALF + .1, ROAD_HALF - .1), rng.uniform(0, LOOP_M), rng.uniform(.018, .045),
                        rng.choice([(.86, .78, .62), (.70, .58, .42), (.56, .44, .32), (.92, .86, .72)])))
    z = rng.uniform(0, 2)
    while z < LOOP_M:
        add("tuft", -1, rng.uniform(-.25, .1), z, rng.uniform(.14, .26))
        z += rng.uniform(2.0, 4.5)
    for side in (-1, 1):
        for _ in range(300):
            PATCHES.append((side, rng.uniform(2.2, 4.0), rng.uniform(0, LOOP_M), rng.uniform(.3, .8),
                            rng.choice([(.30, .48, .18), (.50, .66, .28), (.26, .42, .18)])))


FENCES = [(-1, 30, 36), (-1, 66, 72), (1, 60, 64), (1, 84, 88), (1, 22, 26), (-1, 98, 104)]
VEG_COL = {"cabbage": ((.36, .56, .34), (.58, .76, .52)), "lettuce": ((.40, .62, .22), (.66, .82, .34)),
           "squash": ((.24, .44, .18), (.96, .62, .18)), "tomato": ((.26, .46, .18), (.84, .30, .18))}


def draw_sprite(ctx, spr, sx, sy, s, fogamt, alpha=1.0, flip=False):
    ctx.save()
    ctx.translate(sx, sy)
    ctx.scale(-s if flip else s, s)
    pat = cairo.SurfacePattern(spr.surf)
    pat.set_filter(cairo.FILTER_GOOD if s < .5 else cairo.FILTER_BILINEAR)
    pat.set_matrix(cairo.Matrix(x0=spr.ax, y0=spr.ay))
    ctx.set_source(pat)
    ctx.paint_with_alpha(alpha)
    if fogamt > .01:
        ctx.set_source_rgba(*HAZE, fogamt * alpha)
        ctx.mask(pat)
    ctx.restore()


def draw_blend(ctx, sa, sb, f, sx, sy, s, fogamt, alpha=1.0):
    """Two neighbouring motion frames cross-dissolved (alpha adds to exactly one where they
    overlap), so a worker's motion flows instead of stepping."""
    w, h = sa.surf.get_width() * s, sa.surf.get_height() * s
    ctx.save()
    ctx.rectangle(sx - sa.ax * s - 2, sy - sa.ay * s - 2, w + 4, h + 4)
    ctx.clip()
    ctx.push_group()
    for spr, k, op in ((sa, 1 - f, cairo.OPERATOR_OVER), (sb, f, cairo.OPERATOR_ADD)):
        ctx.save()
        ctx.set_operator(op)
        ctx.translate(sx, sy)
        ctx.scale(s, s)
        pat = cairo.SurfacePattern(spr.surf)
        pat.set_filter(cairo.FILTER_GOOD if s < .5 else cairo.FILTER_BILINEAR)
        pat.set_matrix(cairo.Matrix(x0=spr.ax, y0=spr.ay))
        ctx.set_source(pat)
        ctx.paint_with_alpha(k)
        ctx.restore()
    grp = ctx.pop_group()
    ctx.set_source(grp)
    ctx.paint_with_alpha(alpha)
    if fogamt > .01:
        ctx.set_source_rgba(*HAZE, fogamt * alpha)
        ctx.mask(grp)
    ctx.restore()


def shadow(ctx, p, rw, fa):
    ctx.save()
    ctx.translate(p[0] - rw * .35 if VIEW_DIR > 0 else p[0] + rw * .2, p[1] - (0 if VIEW_DIR > 0 else rw * .05))
    ctx.scale(rw, max(1.0, rw * CAM_H / p[2] * .9))
    ctx.arc(0, 0, 1, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(.10, .14, .06, .22 * fa)
    ctx.fill()


def render(ctx, frame):
    u = frame / FRAMES
    v = View(u)
    bob = 2.2 * math.sin(TAU * 8 * u) + 1.0 * math.sin(TAU * 13 * u + 1)
    roll = .004 * math.sin(TAU * 5 * u + 1) + .002 * math.sin(TAU * 11 * u)

    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.rotate(roll)
    ctx.scale(1.025, 1.025)
    ctx.translate(-W / 2, -H / 2 + bob)

    # sky, hills, turbines (at infinity)
    bx = (W - BW) / 2 - F * math.tan(v.yaw)
    ctx.set_source_surface(BACK, bx, -30)
    ctx.rectangle(-60, -60, W + 120, HORIZON + 96)
    ctx.fill()
    for i, (tx, ty, th) in enumerate(TURBINES):
        x, y = bx + tx, ty - 30 - th
        a0 = TAU * (2 + i % 3) * u / 3 + i
        for k in range(3):
            a = a0 + TAU * k / 3
            ctx.move_to(x, y)
            ctx.line_to(x + th * .55 * math.cos(a), y + th * .55 * math.sin(a))
        ctx.set_source_rgba(.94, .95, .96, .85)
        ctx.set_line_width(2.2)
        ctx.stroke()

    g = cairo.LinearGradient(0, HORIZON, 0, H)
    g.add_color_stop_rgb(0, *LAND_FAR)
    g.add_color_stop_rgb(.35, *LAND_NEAR)
    g.add_color_stop_rgb(1, .30, .46, .18)
    ctx.set_source(g)
    ctx.rectangle(-60, HORIZON + 2, W + 120, H)
    ctx.fill()

    # the fields' ground, far stretches first
    for side, z0, z1, kind in FIELDS:
        sp = v.span(z0, z1)
        if not sp:
            continue
        a, b = sp
        if kind == "veg":
            if strip(ctx, v, side, 4.2, 60, a, b):
                ctx.set_source_rgba(*SOIL, 1 - fog(a + 8) * .6)
                ctx.fill()
            for row in range(40):
                off = 4.8 + row * 1.1
                if strip(ctx, v, side, off - .3, off + .3, a, b, 32):
                    ctx.set_source_rgba(.32, .52, .20, (1 - fog(a + 10)) * .9)
                    ctx.fill()
        elif kind == "wheat":
            if strip(ctx, v, side, 4.0, 70, a, b):
                ctx.set_source_rgba(*GPAL["wheat"][1], 1)
                ctx.fill()
            for k in range(3):                           # wind running through the wheat
                c = (z0 + (k / 3 + 2 * u) * LOOP_M) % LOOP_M
                ws = v.span(c, c + 4.0)
                if ws:
                    wa, wb = max(ws[0], a), min(ws[1], b)
                    if wb > wa and strip(ctx, v, side, 4.0, 70, wa, wb, 12):
                        ctx.set_source_rgba(1, .94, .70, .25)
                        ctx.fill()
            for row in range(0, 60, 3):
                off = 4.5 + row
                if strip(ctx, v, side, off, off + .25, a, b, 24):
                    ctx.set_source_rgba(.70, .54, .22, .25)
                    ctx.fill()
        elif kind == "sunflowers":
            if strip(ctx, v, side, 4.2, 40, a, b):
                ctx.set_source_rgb(.36, .50, .20)
                ctx.fill()
            for row in range(6, 30):
                off = 5.0 + row * 1.4
                if strip(ctx, v, side, off - .45, off + .45, a, b, 24):
                    ctx.set_source_rgba(.96, .74, .14, .85 * (1 - fog(a + off)))
                    ctx.fill()
        elif kind.startswith("orchard"):
            if strip(ctx, v, side, 4.2, 48, a, b):
                ctx.set_source_rgb(.42, .58, .24)
                ctx.fill()
            for row in range(9):                          # mown lanes between the tree rows
                off = 8.1 + row * 4.2
                if strip(ctx, v, side, off - .9, off + .9, a, b, 24):
                    ctx.set_source_rgba(.56, .70, .30, .45)
                    ctx.fill()

    # the road: dirt, two wheel ruts, grass down the middle
    if strip(ctx, v, -1, -ROAD_HALF, ROAD_HALF, .4, Z_FAR, 80):
        g = cairo.LinearGradient(0, HORIZON, 0, H)
        g.add_color_stop_rgb(0, *ROAD_FAR)
        g.add_color_stop_rgb(1, *ROAD_NEAR)
        ctx.set_source(g)
        ctx.fill()
    for o in (-1.15, .65):
        for w_, al in ((.55, .07), (.30, .09)):
            c = o + .25
            if strip(ctx, v, -1, c - w_ / 2, c + w_ / 2, .4, Z_FAR, 80):
                ctx.set_source_rgba(.48, .36, .24, al)
                ctx.fill()
    for w_, al in ((.5, .14), (.26, .18)):
        if strip(ctx, v, -1, -.07 - w_ / 2, -.07 + w_ / 2, .4, Z_FAR, 80):
            ctx.set_source_rgba(.42, .56, .24, al)
            ctx.fill()
    for side in (-1, 1):                              # soft grass edge
        if strip(ctx, v, side, ROAD_HALF - .15, ROAD_HALF + .35, .4, Z_FAR, 80):
            ctx.set_source_rgba(.42, .58, .24, .8)
            ctx.fill()

    # grass texture
    for side, off, z0, size, col in PATCHES:
        dz, zw = v.rel(z0)
        if dz > 70 or dz < .6:
            continue
        p = v.ground(side, off, zw)
        if not p or not (-300 < p[0] < W + 300):
            continue
        rx = F * size / p[2]
        ctx.save()
        ctx.translate(p[0], p[1])
        ctx.scale(rx, max(.5, rx * CAM_H / p[2] * 1.3))
        ctx.arc(0, 0, 1, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(*col, .30 * (1 - fog(p[2])))
        ctx.fill()

    # pebbles on the road
    for lat, z0, size, col in PEBBLES:
        dz, zw = v.rel(z0)
        if dz > 28 or dz < .6:
            continue
        p = v.proj(road_x(zw) + lat, 0, zw)
        if not p:
            continue
        rx = F * size / p[2]
        if rx < .6:
            continue
        ctx.save()
        ctx.translate(p[0], p[1])
        ctx.scale(rx, max(.4, rx * CAM_H / p[2] * 1.6))
        ctx.arc(0, 0, 1, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(*col, .6 * (1 - fog(p[2])))
        ctx.fill()

    # fallen fruit and the vegetable rows' plants, near ones only
    for side, off, z0, col in FALLEN:
        dz, zw = v.rel(z0)
        if dz > 35 or dz < 1:
            continue
        p = v.ground(side, off, zw)
        if not p or not (-20 < p[0] < W + 20):
            continue
        r = max(.8, F * .045 / p[2])
        ctx.save()
        ctx.translate(p[0], p[1])
        ctx.scale(1, .8)
        ctx.arc(0, 0, r, 0, TAU)
        ctx.restore()
        ctx.set_source_rgba(*col, 1 - fog(p[2]))
        ctx.fill()
    veg = []
    for side, off, z0, kind, size in PLANTS:
        dz, zw = v.rel(z0)
        if dz > 40 or dz < .8:
            continue
        p = v.ground(side, off, zw)
        if not p or not (-60 < p[0] < W + 60):
            continue
        veg.append((p, kind, size))
    veg.sort(key=lambda it: -it[0][2])
    for p, kind, size in veg:
        dark, light = VEG_COL[kind]
        r = F * .22 * size / p[2]
        fa = 1 - fog(p[2])
        ctx.save()
        ctx.translate(p[0], p[1] - r * .45)
        ctx.scale(1, .62)
        ctx.arc(0, 0, r, 0, TAU)
        ctx.set_source_rgba(*[c * .8 for c in VEG_COL[kind][0]], fa)
        ctx.fill()
        ctx.arc(-r * .18, -r * .25, r * .68, 0, TAU)
        ctx.set_source_rgba(*(dark if kind in ("squash", "tomato") else light), fa)
        ctx.fill()
        if kind in ("squash", "tomato"):
            for k in range(3 if kind == "tomato" else 1):
                ctx.arc(r * (.35 - .3 * k), r * (.05 - .25 * k), r * (.14 if kind == "tomato" else .42), 0, TAU)
                ctx.set_source_rgba(*light, fa)
                ctx.fill()
        ctx.restore()

    # flowers on the verges
    for side, off, z0, col in FLOWERS:
        dz, zw = v.rel(z0)
        if dz > 30 or dz < .5:
            continue
        p = v.ground(side, off, zw, .05)
        if not p or not (-20 < p[0] < W + 20):
            continue
        r = min(7.0, max(.8, F * .035 / p[2]))
        fa = .95 * (1 - fog(p[2]))
        if r < 2.2:
            ctx.arc(p[0], p[1], r, 0, TAU)
            ctx.set_source_rgba(*col, fa)
            ctx.fill()
            continue
        ctx.move_to(p[0], p[1] + r * 3)                 # stem
        ctx.line_to(p[0], p[1])
        ctx.set_source_rgba(.30, .50, .20, fa)
        ctx.set_line_width(max(1, r * .25))
        ctx.stroke()
        for k in range(5):
            a = TAU * k / 5 + z0
            ctx.save()
            ctx.translate(p[0] + r * .62 * math.cos(a), p[1] + r * .5 * math.sin(a))
            ctx.rotate(a)
            ctx.scale(1, .62)
            ctx.arc(0, 0, r * .55, 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(*col, fa)
            ctx.fill()
        ctx.arc(p[0], p[1], r * .3, 0, TAU)
        ctx.set_source_rgba(.96, .74, .26, fa)
        ctx.fill()

    # everything standing, far to near
    items = []
    for kind, idx, side, off, z0, hm, extra in OBJS:
        flip = False
        if kind == "carry":
            trips, dist = extra[2], extra[3]
            w_ = (trips * u + extra[1]) % 1
            outward = w_ < .5
            off = off + dist * (2 * w_ if outward else 2 - 2 * w_)
            flip = (side * VIEW_DIR * (1 if outward else -1)) < 0
        elif kind in FIG:
            flip = side * VIEW_DIR > 0
        dz, zw = v.rel(z0)
        if dz > Z_FAR or dz < .3:
            continue
        p = v.ground(side, off, zw)
        if not p or p[2] < .35:
            continue
        if kind == "tree":
            spr = SPR["tree"][idx][extra[0]]
        elif kind in FIG:
            cyc, ph = extra[:2]
            frames = FIG[kind][idx][flip]
            fpos = ((cyc * u + ph) % 1) * len(frames)
            i0 = int(fpos)
            spr = (frames[i0], frames[(i0 + 1) % len(frames)], fpos - i0)
        else:
            spr = SPR[kind][idx]
        s0 = spr[0] if isinstance(spr, tuple) else spr
        s = F * hm / p[2] / s0.hpx
        hw = s0.surf.get_width() * s
        if p[0] + hw < -40 or p[0] - hw > W + 40:
            continue
        items.append((p[2], kind, spr, p, s, flip))
    for side, z0, z1 in FENCES:                     # fence posts, drawn with the rail to the next
        sp = v.span(z0, z1)
        if not sp:
            continue
        d = sp[0] - ((sp[0] - v.dist(z0)) % 2.4)
        while d < sp[1]:
            if d > .5:
                p = v.ground(side, 3.6, v.zc + VIEW_DIR * d)
                if p:
                    items.append((p[2], "post", None, (side, d), 0, False))
            d += 2.4
    items.sort(key=lambda it: -it[0])
    for zr, kind, spr, p, s, flip in items:
        if kind == "post":
            side, d = p
            fa = 1 - fog(zr)
            b0 = v.ground(side, 3.6, v.zc + VIEW_DIR * d)
            t0 = v.ground(side, 3.6, v.zc + VIEW_DIR * d, 1.1)
            n0 = v.ground(side, 3.6, v.zc + VIEW_DIR * (d + 2.4), 0)
            if not (b0 and t0):
                continue
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            if n0:
                for hgt in (.55, .95):
                    a1 = v.ground(side, 3.6, v.zc + VIEW_DIR * d, hgt)
                    a2 = v.ground(side, 3.6, v.zc + VIEW_DIR * (d + 2.4), hgt)
                    ctx.move_to(*a1[:2])
                    ctx.line_to(*a2[:2])
                    ctx.set_source_rgba(.52, .40, .28, fa)
                    ctx.set_line_width(max(1, F * .05 / zr))
                    ctx.stroke()
            ctx.move_to(*b0[:2])
            ctx.line_to(*t0[:2])
            ctx.set_source_rgba(.42, .32, .22, fa)
            ctx.set_line_width(max(1.2, F * .11 / zr))
            ctx.stroke()
            continue
        fa = 1 - fog(zr)
        a = 1.0 if zr < Z_FAR - 14 else max(0.0, (Z_FAR - zr) / 14)
        if kind in FIG:
            sa, sb, f = spr
            shadow(ctx, p, sa.surf.get_width() * s * .3, fa * a)
            draw_blend(ctx, sa, sb, f, p[0], p[1], s, fog(zr), a)
            continue
        if kind in ("tree", "barn"):
            shadow(ctx, p, spr.surf.get_width() * s * (.42 if kind == "tree" else .3), fa * a)
        draw_sprite(ctx, spr, p[0], p[1], s, fog(zr), a, flip)

    # golden light from the low sun, ahead-right (none looking back: it's behind you)
    for i in range(7 if VIEW_DIR > 0 else 0):
        k = .6 + .4 * math.sin(TAU * 2 * u + i * 1.9)
        a0 = math.pi - .22 - i * .10
        ox, oy = W + 260, -300
        ctx.move_to(ox, oy)
        ctx.line_to(ox + 3400 * math.cos(a0), oy + 3400 * math.sin(a0))
        ctx.line_to(ox + 3400 * math.cos(a0 - .04), oy + 3400 * math.sin(a0 - .04))
        ctx.close_path()
        g = cairo.LinearGradient(ox, oy, 600, 900)
        g.add_color_stop_rgba(0, 1, .90, .62, .13 * k)
        g.add_color_stop_rgba(1, 1, .90, .62, 0)
        ctx.set_source(g)
        ctx.fill()
    g = cairo.LinearGradient(0, 0, W, H)
    g.add_color_stop_rgba(0, 1, .80, .50, .0)
    g.add_color_stop_rgba(1, 1, .80, .50, .0)
    ctx.set_source_rgba(1, .82, .52, .07)
    ctx.paint()

    ctx.restore()

    vg = cairo.RadialGradient(W / 2, H * .45, H * .35, W / 2, H * .5, H * 1.1)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, .10, .06, .02, .30)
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
    if len(sys.argv) == 5 and sys.argv[1] == "--clip":      # a short test: --clip OUT.mp4 FIRST COUNT
        a, n = int(sys.argv[3]), int(sys.argv[4])
        ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
                               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20",
                               "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
            for b in pool.imap(frame_bytes, [(a + i) % FRAMES for i in range(n)], chunksize=2):
                ff.stdin.write(b)
        ff.stdin.close()
        sys.exit(ff.wait())
    if len(sys.argv) == 3 and sys.argv[1] == "--video":
        ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
                               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                               "-crf", "17", "-tune", "animation", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[2]],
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
