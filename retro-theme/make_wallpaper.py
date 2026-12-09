#!/usr/bin/env python3
"""Render a seamless looping retro wireframe wallpaper (original artwork).

Writes raw RGB frames to stdout; pipe into ffmpeg. Also writes a still PNG
(frame 0) when called with --still PATH.
"""
import math
import random
import sys

import cairo

W, H = 1920, 1080
FPS = 30
SECONDS = 12
FRAMES = FPS * SECONDS
HORIZON = H * 0.60
CELLS_PER_LOOP = 6          # grid rows that scroll past per loop (keeps it seamless)
SPACING = 1.0               # world units between grid rows
CAM_H = 1.0
FOCAL = 520.0

rng = random.Random(64)
STARS = [(rng.uniform(0, W), rng.uniform(0, HORIZON - 20), rng.uniform(0.4, 1.6),
          rng.uniform(0, 2 * math.pi), rng.choice([1, 2, 3])) for _ in range(260)]

# Icosahedron
p = (1 + 5 ** 0.5) / 2
VERTS = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0),
         (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p),
         (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
EDGES = sorted({tuple(sorted((a, b))) for a in range(12) for b in range(12)
                if a != b and abs(sum((VERTS[a][i] - VERTS[b][i]) ** 2 for i in range(3)) - 4) < 1e-6})


def glow_line(ctx, pts_list, rgb, width, alpha):
    """Draw line segments with a soft neon glow."""
    for w_mul, a_mul in ((7, 0.06), (4, 0.12), (2, 0.35), (1, 1.0)):
        ctx.set_line_width(width * w_mul)
        ctx.set_source_rgba(*rgb, alpha * a_mul)
        for (x1, y1), (x2, y2) in pts_list:
            ctx.move_to(x1, y1)
            ctx.line_to(x2, y2)
        ctx.stroke()


def render(ctx, t):
    phase = t / FRAMES  # 0..1 over the loop

    # Sky gradient
    g = cairo.LinearGradient(0, 0, 0, HORIZON)
    g.add_color_stop_rgb(0, 0.02, 0.01, 0.09)
    g.add_color_stop_rgb(0.65, 0.07, 0.03, 0.22)
    g.add_color_stop_rgb(1, 0.24, 0.07, 0.42)
    ctx.set_source(g)
    ctx.rectangle(0, 0, W, HORIZON)
    ctx.fill()

    # Floor gradient
    g = cairo.LinearGradient(0, HORIZON, 0, H)
    g.add_color_stop_rgb(0, 0.10, 0.02, 0.20)
    g.add_color_stop_rgb(1, 0.01, 0.00, 0.05)
    ctx.set_source(g)
    ctx.rectangle(0, HORIZON, W, H - HORIZON)
    ctx.fill()

    # Stars (twinkle loops with the animation)
    for x, y, r, ph, k in STARS:
        a = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(2 * math.pi * k * phase + ph))
        ctx.set_source_rgba(0.85, 0.9, 1.0, a * (0.4 + 0.6 * (1 - y / HORIZON)))
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()

    # Horizon sun glow
    rg = cairo.RadialGradient(W / 2, HORIZON, 0, W / 2, HORIZON, 520)
    rg.add_color_stop_rgba(0, 1.0, 0.35, 0.75, 0.55)
    rg.add_color_stop_rgba(0.4, 0.6, 0.15, 0.85, 0.18)
    rg.add_color_stop_rgba(1, 0.2, 0.0, 0.5, 0.0)
    ctx.set_source(rg)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    # Floor grid
    ctx.save()
    ctx.rectangle(0, HORIZON, W, H - HORIZON)
    ctx.clip()
    offset = (phase * CELLS_PER_LOOP * SPACING) % SPACING
    rows = []
    for k in range(60):
        z = 0.35 + k * SPACING - offset
        if z <= 0.05:
            continue
        y = HORIZON + FOCAL * CAM_H / z
        if y > H + 10:
            continue
        fade = max(0.0, min(1.0, (y - HORIZON) / 140))
        rows.append((((0, y), (W, y)), fade))
    for seg, fade in rows:
        glow_line(ctx, [seg], (0.75, 0.30, 1.0), 1.4, 0.9 * fade)
    cols = []
    for i in range(-40, 41):
        X = i * 0.9
        x_far = W / 2 + FOCAL * X / 60.0
        y_far = HORIZON + FOCAL * CAM_H / 60.0
        x_near = W / 2 + FOCAL * X / 0.35
        y_near = HORIZON + FOCAL * CAM_H / 0.35
        cols.append(((x_far, y_far), (x_near, y_near)))
    glow_line(ctx, cols, (0.75, 0.30, 1.0), 1.4, 0.8)
    # fade grid into the horizon haze
    hz = cairo.LinearGradient(0, HORIZON, 0, HORIZON + 90)
    hz.add_color_stop_rgba(0, 0.24, 0.07, 0.42, 1.0)
    hz.add_color_stop_rgba(1, 0.24, 0.07, 0.42, 0.0)
    ctx.set_source(hz)
    ctx.rectangle(0, HORIZON, W, 90)
    ctx.fill()
    ctx.restore()

    # Horizon line
    glow_line(ctx, [((0, HORIZON), (W, HORIZON))], (1.0, 0.5, 0.9), 1.5, 0.9)

    # Rotating wireframe icosahedron (one full turn per loop)
    ang = 2 * math.pi * phase
    tilt = 0.45
    bob = 10 * math.sin(2 * math.pi * phase)
    cx, cy, scale = W / 2, HORIZON - 300 + bob, 95
    proj = []
    for x, y, z in VERTS:
        x, z = x * math.cos(ang) + z * math.sin(ang), -x * math.sin(ang) + z * math.cos(ang)
        y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
        d = 6.0 / (6.0 + z)
        proj.append((cx + x * scale * d, cy - y * scale * d))
    glow_line(ctx, [(proj[a], proj[b]) for a, b in EDGES], (0.35, 0.9, 1.0), 1.8, 1.0)
    for px, py in proj:
        ctx.set_source_rgba(0.8, 1.0, 1.0, 0.9)
        ctx.arc(px, py, 2.6, 0, 2 * math.pi)
        ctx.fill()


def main():
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    if len(sys.argv) == 3 and sys.argv[1] == "--still":
        render(ctx, 0)
        surf.write_to_png(sys.argv[2])
        return
    out = sys.stdout.buffer
    for t in range(FRAMES):
        render(ctx, t)
        surf.flush()
        out.write(bytes(surf.get_data()))  # BGRA little-endian


if __name__ == "__main__":
    main()
