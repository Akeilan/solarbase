#!/usr/bin/env python3
"""Solarpunk take on the neon-grid wallpaper (original artwork), seamless loop.

Raw BGRA frames to stdout for ffmpeg, or --still PATH for one frame.
"""
import math
import random
import sys

import cairo

W, H = 1920, 1080
FPS = 30
SECONDS = 12
FRAMES = FPS * SECONDS
HZ = H * 0.60
FOCAL = 520.0
CELLS_PER_LOOP = 4

TAU = 2 * math.pi
import os
MIX = os.environ.get("SOLAR_MIX", "1") == "1"  # 1 = purple sky kept, 0 = full solarpunk
GRID = (.2, .95, .75) if MIX else (.25, 1, .6)
rng = random.Random(42)
STARS = [(rng.uniform(0, W), rng.uniform(0, HZ * .45), rng.uniform(.4, 1.3), rng.uniform(0, TAU)) for _ in range(120)]
POLLEN = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.2, 3.2), rng.uniform(0, TAU), rng.choice([1, 2]),
           rng.uniform(20, 60)) for _ in range(70)]
FLARES = [(rng.uniform(0, TAU), rng.uniform(.3, .6), rng.uniform(120, 240), rng.choice([1, 2, 3]), rng.uniform(0, 1)) for _ in range(7)]
TURBINES = [(260, .55), (470, .8), (1440, .7), (1650, .5), (1760, .9)]

p = (1 + 5 ** .5) / 2
VERTS = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p),
         (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
EDGES = sorted({tuple(sorted((a, b))) for a in range(12) for b in range(12)
                if a != b and abs(sum((VERTS[a][i] - VERTS[b][i]) ** 2 for i in range(3)) - 4) < 1e-6})


def glow(ctx, segs, rgb, width, alpha=1.0):
    for wm, am in ((7, .06), (4, .12), (2, .35), (1, 1.0)):
        ctx.set_line_width(width * wm)
        ctx.set_source_rgba(*rgb, alpha * am)
        for (x1, y1), (x2, y2) in segs:
            ctx.move_to(x1, y1)
            ctx.line_to(x2, y2)
        ctx.stroke()


def glow_path(ctx, draw, rgb, width, alpha=1.0, fill=None):
    if fill:
        draw()
        ctx.set_source_rgba(*fill)
        ctx.fill()
    for wm, am in ((6, .06), (3, .15), (1, 1.0)):
        draw()
        ctx.set_line_width(width * wm)
        ctx.set_source_rgba(*rgb, alpha * am)
        ctx.stroke()


def leaf(ctx, x, y, length, angle, width_ratio=.32):
    """Pointed leaf from base (x, y) along angle."""
    def draw():
        ca, sa = math.cos(angle), math.sin(angle)
        tip = (x + ca * length, y + sa * length)
        nx, ny = -sa * length * width_ratio, ca * length * width_ratio
        mx, my = x + ca * length * .45, y + sa * length * .45
        ctx.move_to(x, y)
        ctx.curve_to(mx + nx, my + ny, tip[0] - ca * length * .15 + nx * .3, tip[1] - sa * length * .15 + ny * .3, *tip)
        ctx.curve_to(tip[0] - ca * length * .15 - nx * .3, tip[1] - sa * length * .15 - ny * .3, mx - nx, my - ny, x, y)
        ctx.close_path()
    return draw


def frond(ctx, base, angle, length, sway, side_leaves=9, rgb=(.45, 1, .55)):
    """A fern frond: curved stem with paired leaflets."""
    pts = []
    for i in range(side_leaves + 1):
        t = i / side_leaves
        a = angle + sway * t * t + .35 * t
        if not pts:
            pts.append(base)
        else:
            px, py = pts[-1]
            seg = length / side_leaves
            pts.append((px + math.cos(a) * seg, py + math.sin(a) * seg))
    stem = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    glow(ctx, stem, rgb, 1.6, .9)
    for i in range(1, len(pts)):
        t = i / len(pts)
        a = angle + sway * t * t + .35 * t
        ll = length * .28 * (1 - t * .7)
        for s in (-1, 1):
            glow_path(ctx, leaf(ctx, *pts[i], ll, a + s * 1.0), rgb, 1.0, .85, fill=(.02, .12, .07, .92))


def turbine(ctx, x, scale, phase):
    hub = (x, HZ - 150 * scale)
    glow(ctx, [((x - 3 * scale, HZ), hub), ((x + 3 * scale, HZ), hub)], (.95, .95, .85), 1.0, .55)
    blades = []
    for k in range(3):
        a = TAU * k / 3 + phase
        blades.append((hub, (hub[0] + math.cos(a) * 70 * scale, hub[1] + math.sin(a) * 70 * scale)))
    glow(ctx, blades, (1, 1, .9), 1.2, .7)


def render(ctx, t):
    ph = t / FRAMES

    # Dawn sky: deep teal to warm gold
    g = cairo.LinearGradient(0, 0, 0, HZ)
    if MIX:  # keep the purple night sky, warm gold dawn at the horizon
        g.add_color_stop_rgb(0, .02, .01, .09)
        g.add_color_stop_rgb(.5, .10, .04, .26)
        g.add_color_stop_rgb(.82, .36, .15, .38)
        g.add_color_stop_rgb(1, .78, .42, .40)
    else:
        g.add_color_stop_rgb(0, .01, .07, .10)
        g.add_color_stop_rgb(.45, .03, .22, .26)
        g.add_color_stop_rgb(.8, .30, .45, .32)
        g.add_color_stop_rgb(1, .98, .72, .32)
    ctx.set_source(g)
    ctx.rectangle(0, 0, W, HZ)
    ctx.fill()

    for x, y, r, ph0 in STARS:
        a = (.35 + .4 * (.5 + .5 * math.sin(TAU * ph + ph0))) * (1 - y / (HZ * .45))
        ctx.set_source_rgba(.9, 1, .95, a)
        ctx.arc(x, y, r, 0, TAU)
        ctx.fill()

    # (no radial glow on the horizon: it read as a second sun about to rise)

    # Rolling hills on the horizon
    def hills():
        ctx.move_to(0, HZ)
        for x in range(0, W + 1, 20):
            ctx.line_to(x, HZ - 22 - 18 * math.sin(x / 210) - 12 * math.sin(x / 77 + 1))
        ctx.line_to(W, HZ)
        ctx.close_path()
    glow_path(ctx, hills, (.55, 1, .6), 1.1, .6, fill=(.05, .22, .14, 1))

    for x, s in TURBINES:
        turbine(ctx, x, s, TAU / 3 * ph * (2 if s > .6 else 1) + x)

    # Floor
    g = cairo.LinearGradient(0, HZ, 0, H)
    g.add_color_stop_rgb(0, *((.08, .10, .18) if MIX else (.05, .20, .13)))
    g.add_color_stop_rgb(1, *((.01, .01, .05) if MIX else (.01, .05, .04)))
    ctx.set_source(g)
    ctx.rectangle(0, HZ, W, H - HZ)
    ctx.fill()

    ctx.save()
    ctx.rectangle(0, HZ, W, H - HZ)
    ctx.clip()
    off = (ph * CELLS_PER_LOOP) % 1
    rows = []
    for k in range(60):
        z = .35 + k - off
        if z <= .05:
            continue
        y = HZ + FOCAL / z
        if y < H + 10:
            rows.append((((0, y), (W, y)), max(0, min(1, (y - HZ) / 140))))
    for seg, f in rows:
        glow(ctx, [seg], GRID, 1.3, .85 * f)
    cols = [((W / 2 + FOCAL * i * .9 / 60, HZ + FOCAL / 60), (W / 2 + FOCAL * i * .9 / .35, HZ + FOCAL / .35))
            for i in range(-40, 41)]
    glow(ctx, cols, GRID, 1.3, .7)
    hz = cairo.LinearGradient(0, HZ, 0, HZ + 90)
    hz.add_color_stop_rgba(0, *((.5, .3, .4) if MIX else (.55, .55, .3)), 1)
    hz.add_color_stop_rgba(1, *((.5, .3, .4) if MIX else (.55, .55, .3)), 0)
    ctx.set_source(hz)
    ctx.rectangle(0, HZ, W, 90)
    ctx.fill()
    ctx.restore()
    glow(ctx, [((0, HZ), (W, HZ))], (1, .9, .55), 1.5, .9)

    # Golden crystal with leaf sprouts on a few vertices
    ang = TAU * ph
    tilt = .45
    cx, cy, sc = W / 2, HZ - 300 + 10 * math.sin(TAU * ph), 95
    proj = []
    for x, y, z in VERTS:
        x, z = x * math.cos(ang) + z * math.sin(ang), -x * math.sin(ang) + z * math.cos(ang)
        y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
        d = 6 / (6 + z)
        proj.append((cx + x * sc * d, cy - y * sc * d, z))

    # Far edges first, so the sun sits inside the wireframe (z > 0 is away from the viewer)
    back = [(a, b) for a, b in EDGES if proj[a][2] + proj[b][2] > 0]
    front = [(a, b) for a, b in EDGES if proj[a][2] + proj[b][2] <= 0]
    glow(ctx, [(proj[a][:2], proj[b][:2]) for a, b in back], (1, .8, .35), 1.6, .75)

    # Miniature sun inside the crystal: pulsing core, rotating corona rays
    pulse = .5 + .5 * math.sin(TAU * 3 * ph)
    rg = cairo.RadialGradient(cx, cy, 0, cx, cy, 230)
    rg.add_color_stop_rgba(0, 1, .85, .45, .35 + .1 * pulse)
    rg.add_color_stop_rgba(.4, 1, .55, .2, .12)
    rg.add_color_stop_rgba(1, 1, .4, .1, 0)
    ctx.set_source(rg)
    ctx.arc(cx, cy, 230, 0, TAU)
    ctx.fill()
    nrays = 18
    for k in range(nrays):
        a = TAU * k / nrays + TAU / nrays * ph
        ln = 70 + 22 * math.sin(TAU * (2 * ph) + k * 1.7) + 10 * pulse
        g = cairo.LinearGradient(cx, cy, cx + math.cos(a) * ln, cy + math.sin(a) * ln)
        g.add_color_stop_rgba(0, 1, .9, .55, .5)
        g.add_color_stop_rgba(1, 1, .6, .2, 0)
        ctx.set_source(g)
        ctx.move_to(cx + math.cos(a - .06) * 30, cy + math.sin(a - .06) * 30)
        ctx.line_to(cx + math.cos(a) * ln, cy + math.sin(a) * ln)
        ctx.line_to(cx + math.cos(a + .06) * 30, cy + math.sin(a + .06) * 30)
        ctx.close_path()
        ctx.fill()
    core_r = 34 + 3 * pulse
    rg = cairo.RadialGradient(cx - 8, cy - 8, 2, cx, cy, core_r)
    rg.add_color_stop_rgb(0, 1, 1, .9)
    rg.add_color_stop_rgb(.5, 1, .85, .45)
    rg.add_color_stop_rgb(1, 1, .5, .15)
    ctx.set_source(rg)
    ctx.arc(cx, cy, core_r, 0, TAU)
    ctx.fill()

    # Solar flares: prominence loops that erupt from the core, arc out and fade
    for i, (a0, span, hmax, k, off) in enumerate(FLARES):
        life = (ph * k + off) % 1.0
        e = math.sin(math.pi * life)
        if e < .02:
            continue
        h = core_r + hmax * (life ** .6)
        a1, a2 = a0 + TAU * ph * .1, a0 + span + TAU * ph * .1
        p1 = (cx + math.cos(a1) * core_r, cy + math.sin(a1) * core_r)
        p2 = (cx + math.cos(a2) * core_r, cy + math.sin(a2) * core_r)
        am = (a1 + a2) / 2
        c1 = (cx + math.cos(am - span) * h * 1.25, cy + math.sin(am - span) * h * 1.25)
        c2 = (cx + math.cos(am + span) * h * 1.25, cy + math.sin(am + span) * h * 1.25)

        def arc_path(p1=p1, p2=p2, c1=c1, c2=c2):
            ctx.move_to(*p1)
            ctx.curve_to(*c1, *c2, *p2)
        glow_path(ctx, arc_path, (1, .45 + .4 * (1 - life), .15), 2.8, min(1, e * 1.3))

    glow(ctx, [(proj[a][:2], proj[b][:2]) for a, b in front], (1, .85, .4), 1.8)
    for i, (px, py, z) in enumerate(proj):
        ctx.set_source_rgba(.9, 1, .8, .95)
        ctx.arc(px, py, 2.6, 0, TAU)
        ctx.fill()



def main():
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    if len(sys.argv) == 3 and sys.argv[1] == "--still":
        render(ctx, int(FRAMES * .1))
        surf.write_to_png(sys.argv[2])
        return
    out = sys.stdout.buffer
    for t in range(FRAMES):
        render(ctx, t)
        surf.flush()
        out.write(bytes(surf.get_data()))


if __name__ == "__main__":
    main()
