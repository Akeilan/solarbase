#!/usr/bin/env python3
"""Original retro wallpaper options (stills). Usage: make_alt_wallpapers.py OUTDIR"""
import math
import os
import random
import sys

import cairo

W, H = 1920, 1080


def glow(ctx, segs, rgb, width, alpha=1.0):
    for wm, am in ((7, .06), (4, .12), (2, .35), (1, 1.0)):
        ctx.set_line_width(width * wm)
        ctx.set_source_rgba(*rgb, alpha * am)
        for (x1, y1), (x2, y2) in segs:
            ctx.move_to(x1, y1)
            ctx.line_to(x2, y2)
        ctx.stroke()


def stars(ctx, n, ymax, seed=7):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.uniform(0, W), r.uniform(0, ymax)
        ctx.set_source_rgba(.85, .9, 1, r.uniform(.3, .9))
        ctx.arc(x, y, r.uniform(.5, 1.7), 0, 2 * math.pi)
        ctx.fill()


def vgrad(ctx, y0, y1, stops):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for o, c in stops:
        g.add_color_stop_rgb(o, *c)
    ctx.set_source(g)
    ctx.rectangle(0, y0, W, y1 - y0)
    ctx.fill()


def floor_grid(ctx, hz, rgb, focal=520, offset=0.0):
    ctx.save()
    ctx.rectangle(0, hz, W, H - hz)
    ctx.clip()
    rows = []
    for k in range(60):
        z = .35 + k - offset
        if z <= .05:
            continue
        y = hz + focal / z
        if y < H + 10:
            rows.append(((0, y), (W, y)))
    glow(ctx, rows, rgb, 1.3, .8)
    cols = [((W / 2 + focal * i * .9 / 60, hz + focal / 60), (W / 2 + focal * i * .9 / .35, hz + focal / .35))
            for i in range(-40, 41)]
    glow(ctx, cols, rgb, 1.3, .7)
    ctx.restore()


def sunset(ctx):
    hz = H * .62
    vgrad(ctx, 0, hz, [(0, (.04, .01, .12)), (.6, (.25, .04, .35)), (1, (.85, .25, .45))])
    vgrad(ctx, hz, H, [(0, (.12, .02, .18)), (1, (.02, 0, .05))])
    stars(ctx, 160, hz * .55)
    # striped sun
    cx, cy, R = W / 2, hz - 40, 300
    ctx.save()
    ctx.arc(cx, cy, R, 0, 2 * math.pi)
    ctx.clip()
    g = cairo.LinearGradient(0, cy - R, 0, cy + R)
    g.add_color_stop_rgb(0, 1, .9, .3)
    g.add_color_stop_rgb(.55, 1, .4, .45)
    g.add_color_stop_rgb(1, .85, .1, .6)
    ctx.set_source(g)
    ctx.paint()
    vgrad_cut = [cy + R * f for f in (.15, .3, .43, .55, .66, .76, .85, .93)]
    for i, y in enumerate(vgrad_cut):
        ctx.set_source_rgb(.25, .04, .35) if y < hz else ctx.set_source_rgb(.12, .02, .18)
        ctx.rectangle(cx - R, y, 2 * R, 4 + i * 2.2)
        ctx.fill()
    ctx.restore()
    # wireframe mountains
    r = random.Random(3)
    for side in (-1, 1):
        pts = []
        x = W / 2 + side * 380
        while 0 <= x <= W:
            pts.append((x, hz - r.uniform(20, 170) * (abs(x - W / 2) / (W / 2)) ** .6 - 10))
            x += side * r.uniform(50, 110)
        pts = [(W / 2 + side * 380, hz)] + pts + [(0 if side < 0 else W, hz)]
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source_rgb(.06, .01, .12)
        ctx.fill()
        segs = list(zip(pts[:-1], pts[1:])) + [((p[0], p[1]), (p[0] + side * 30, hz)) for p in pts[1:-1]]
        glow(ctx, segs, (.3, .9, 1), 1.4, .9)
    floor_grid(ctx, hz, (1, .3, .8))
    glow(ctx, [((0, hz), (W, hz))], (1, .6, .9), 1.6)


def tunnel(ctx):
    vgrad(ctx, 0, H, [(0, (.01, .0, .06)), (1, (.03, .01, .1))])
    stars(ctx, 300, H, seed=11)
    cx, cy = W / 2, H / 2
    rg = cairo.RadialGradient(cx, cy, 0, cx, cy, 500)
    rg.add_color_stop_rgba(0, .7, .3, 1, .35)
    rg.add_color_stop_rgba(1, .1, 0, .3, 0)
    ctx.set_source(rg)
    ctx.paint()
    sides = 12
    rings = []
    for k in range(1, 26):
        z = k * .6
        s = 900 / z
        pts = [(cx + s * 1.6 * math.cos(2 * math.pi * i / sides + .13 * k), cy + s * math.sin(2 * math.pi * i / sides + .13 * k))
               for i in range(sides)]
        rings.append((pts, max(.15, 1 - k / 26)))
    for (pts, a), (nxt, _) in zip(rings, rings[1:]):
        segs = [(pts[i], pts[(i + 1) % sides]) for i in range(sides)] + [(pts[i], nxt[i]) for i in range(sides)]
        col = (.35, .9, 1) if rings.index((pts, a)) % 2 == 0 else (.8, .35, 1)
        glow(ctx, segs, col, 1.4, a)


def screen64(ctx):
    ctx.set_source_rgb(0x70 / 255, 0x64 / 255, 0xd6 / 255)  # light-blue border
    ctx.paint()
    bx, by = 150, 110
    ctx.set_source_rgb(0x40 / 255, 0x31 / 255, 0x8d / 255)
    ctx.rectangle(bx, by, W - 2 * bx, H - 2 * by)
    ctx.fill()
    # scanlines
    ctx.set_source_rgba(0, 0, 0, .12)
    for y in range(0, H, 4):
        ctx.rectangle(0, y, W, 1.5)
    ctx.fill()
    ctx.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(44)
    lines = ["", "    **** MINT VISION BASIC V3 ****", "", " 64K RAM SYSTEM  38911 BASIC BYTES FREE", "", "READY."]
    for i, t in enumerate(lines):
        for blur, a in ((6, .08), (3, .18), (0, 1)):
            ctx.set_source_rgba(.65, .62, 1, a)
            ctx.move_to(bx + 30 + blur * .3, by + 70 + i * 62)
            ctx.show_text(t)
    ctx.rectangle(bx + 30, by + 70 + 6 * 62 - 40, 28, 46)
    ctx.set_source_rgb(.65, .62, 1)
    ctx.fill()
    vg = cairo.RadialGradient(W / 2, H / 2, 300, W / 2, H / 2, 1200)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, 0, 0, 0, .45)
    ctx.set_source(vg)
    ctx.paint()


def planet(ctx):
    vgrad(ctx, 0, H, [(0, (.01, .01, .07)), (1, (.06, .02, .14))])
    for cx, cy, r, c in ((400, 300, 600, (.5, .1, .7)), (1500, 800, 700, (.1, .3, .7))):
        rg = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
        rg.add_color_stop_rgba(0, *c, .3)
        rg.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(rg)
        ctx.paint()
    stars(ctx, 350, H, seed=21)
    cx, cy, R = W * .62, H * .48, 300
    tilt = .35
    segs = []
    for lat in range(-75, 90, 15):
        y0 = R * math.sin(math.radians(lat))
        rr = R * math.cos(math.radians(lat))
        pts = [(cx + rr * math.cos(t), cy - y0 * math.cos(tilt) + rr * math.sin(t) * math.sin(tilt))
               for t in [i * 2 * math.pi / 72 for i in range(73)]]
        segs += list(zip(pts[:-1], pts[1:]))
    for lon in range(0, 180, 15):
        a = math.radians(lon + 10)
        pts = []
        for i in range(73):
            t = i * 2 * math.pi / 72
            x, y, z = R * math.cos(t) * math.cos(a), R * math.sin(t), R * math.cos(t) * math.sin(a)
            pts.append((cx + x, cy - (y * math.cos(tilt) - z * math.sin(tilt))))
        segs += list(zip(pts[:-1], pts[1:]))
    ctx.arc(cx, cy, R, 0, 2 * math.pi)
    ctx.set_source_rgb(.03, .02, .1)
    ctx.fill()
    glow(ctx, segs, (.35, .9, 1), 1.1, .8)
    ring = []
    for k, rr in enumerate((430, 470, 500)):
        pts = [(cx + rr * math.cos(t), cy + rr * .22 * math.sin(t)) for t in [i * 2 * math.pi / 120 for i in range(121)]]
        ring += [s for s in zip(pts[:-1], pts[1:])]
    glow(ctx, ring, (.85, .4, 1), 1.3, .85)


SCENES = {"1-sunset": sunset, "2-tunnel": tunnel, "3-blue-screen": screen64, "4-planet": planet}

if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in SCENES.items():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        fn(cairo.Context(s))
        s.write_to_png(os.path.join(out, f"{name}.png"))
