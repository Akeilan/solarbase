#!/usr/bin/env python3
"""Builds the Mint-Vision-Cursor theme in ~/.icons (original artwork).

Neon outlines on ink-dark fills: teal arrow and text beam, gold pointing hand,
spinning teal/gold busy ring, pink "not allowed". Anything not drawn here
(resize arrows and the like) comes from Bibata-Modern-Classic.
"""
import math
import os
import shutil
import subprocess
import tempfile

import cairo

OUT = os.path.expanduser("~/.icons/Mint-Vision-Cursor")
SIZES = (24, 32, 48, 64)
INK = (11 / 255, 8 / 255, 32 / 255)
TEAL = (.2, .95, .75)
GOLD = (1, .85, .4)
PINK = (1, .31, .43)
FRAMES = 16


def neon(c, path, col, lw, fill=True):
    if fill:
        path()
        c.set_source_rgba(*INK, .93)
        c.fill()
    for w, a in ((lw * 3.2, .18), (lw * 2, .3), (lw, 1)):
        path()
        c.set_line_width(w)
        c.set_source_rgba(*col, a)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.stroke()


def arrow(c):
    def p():
        c.move_to(3, 2); c.line_to(3, 24); c.line_to(8.8, 18.6); c.line_to(12.8, 27.2)
        c.line_to(16.6, 25.6); c.line_to(12.7, 17.2); c.line_to(20.6, 17.2); c.close_path()
    neon(c, p, TEAL, 1.5)


def hand(c):
    def p():
        c.move_to(11, 16); c.line_to(11, 5)
        c.curve_to(11, 2.6, 15.5, 2.6, 15.5, 5); c.line_to(15.5, 12)
        c.curve_to(16.4, 10.8, 19, 11.2, 19, 13)
        c.curve_to(20, 11.8, 22.6, 12.3, 22.6, 14.6); c.line_to(22.6, 21)
        c.curve_to(22.6, 25.2, 20, 28, 16, 28); c.line_to(13.2, 28)
        c.curve_to(10.2, 28, 8.6, 26.2, 7.6, 24.2); c.line_to(5.2, 19.6)
        c.curve_to(4.4, 18, 6, 16.4, 7.5, 17.6); c.close_path()
    neon(c, p, GOLD, 1.4)


def text(c):
    def p():
        c.move_to(12.5, 5); c.curve_to(14.5, 5, 16, 5.5, 16, 7.5); c.line_to(16, 24.5)
        c.curve_to(16, 26.5, 14.5, 27, 12.5, 27)
        c.move_to(19.5, 5); c.curve_to(17.5, 5, 16, 5.5, 16, 7.5)
        c.move_to(19.5, 27); c.curve_to(17.5, 27, 16, 26.5, 16, 24.5)
        c.move_to(13.5, 16); c.line_to(18.5, 16)
    neon(c, p, TEAL, 1.5, fill=False)


def ring(c, cx, cy, r, f, lw):
    c.arc(cx, cy, r + lw, 0, 2 * math.pi)
    c.set_source_rgba(*INK, .85)
    c.fill()
    c.set_line_width(lw * .8)
    c.set_source_rgba(*TEAL, .25)
    c.arc(cx, cy, r, 0, 2 * math.pi)
    c.stroke()
    a0 = 2 * math.pi * f / FRAMES
    for w, al in ((lw * 2.4, .25), (lw, 1)):
        c.set_line_width(w)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*TEAL, al)
        c.arc(cx, cy, r, a0, a0 + 4.2)
        c.stroke()
    gx, gy = cx + math.cos(a0 + 4.2) * r, cy + math.sin(a0 + 4.2) * r
    c.set_source_rgba(*GOLD, 1)
    c.arc(gx, gy, lw * 1.1, 0, 2 * math.pi)
    c.fill()


def wait(c, f):
    ring(c, 16, 16, 9, f, 2.2)


def progress(c, f):
    arrow(c)
    ring(c, 23, 23, 5, f, 1.6)


def crosshair(c):
    def p():
        for a, b in (((16, 3), (16, 12.5)), ((16, 19.5), (16, 29)), ((3, 16), (12.5, 16)), ((19.5, 16), (29, 16))):
            c.move_to(*a); c.line_to(*b)
        c.new_sub_path(); c.arc(16, 16, 1.2, 0, 2 * math.pi)
    neon(c, p, TEAL, 1.4, fill=False)


def not_allowed(c):
    def p():
        c.new_sub_path(); c.arc(16, 16, 10, 0, 2 * math.pi)
        c.move_to(9, 9); c.line_to(23, 23)
    c.arc(16, 16, 10, 0, 2 * math.pi)
    c.set_source_rgba(*INK, .8)
    c.fill()
    neon(c, p, PINK, 1.8, fill=False)


CURSORS = {
    # name: (draw, hotspot in 32-grid, animated, aliases)
    "left_ptr": (arrow, (3, 2), False, ["default", "arrow", "top_left_arrow", "context-menu", "copy", "alias", "dnd-move", "dnd-copy", "dnd-link", "move"]),
    "pointer": (hand, (13, 3), False, ["hand2", "hand1", "pointing_hand", "9d800788f1b08800ae810202380a0822",
                                       "e29285e634086352946a0e7090d73106"]),
    "text": (text, (16, 16), False, ["xterm", "ibeam"]),
    "wait": (wait, (16, 16), True, ["watch"]),
    "progress": (progress, (3, 2), True, ["left_ptr_watch", "08e8e1c95fe2fc01f976f1e063a24ccd",
                                          "3ecb610c1bf2410f44200f48c40d3599"]),
    "crosshair": (crosshair, (16, 16), False, ["cross", "tcross"]),
    "not-allowed": (not_allowed, (16, 16), False, ["no-drop", "forbidden", "crossed_circle", "circle", "dnd-none",
                                                  "dnd_no_drop", "03b6e0fcb3499374a867c041f52298f0"]),
}


def render(draw, size, frame=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surf)
    c.scale(size / 32, size / 32)
    if frame is None:
        draw(c)
    else:
        draw(c, frame)
    return surf


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "cursors"))
    tmp = tempfile.mkdtemp()
    for name, (draw, (hx, hy), animated, aliases) in CURSORS.items():
        lines = []
        for size in SIZES:
            frames = range(FRAMES) if animated else [None]
            for f in frames:
                png = os.path.join(tmp, f"{name}-{size}-{f}.png")
                render(draw, size, f).write_to_png(png)
                line = f"{size} {round(hx * size / 32)} {round(hy * size / 32)} {png}"
                lines.append(line + (" 45" if animated else ""))
        cfg = os.path.join(tmp, name + ".cfg")
        open(cfg, "w").write("\n".join(lines) + "\n")
        subprocess.run(["xcursorgen", cfg, os.path.join(OUT, "cursors", name)], check=True)
        for a in aliases:
            os.symlink(name, os.path.join(OUT, "cursors", a))
    open(os.path.join(OUT, "index.theme"), "w").write(
        "[Icon Theme]\nName=Mint-Vision-Cursor\nComment=Neon wireframe cursors\nInherits=Bibata-Modern-Classic\n")
    open(os.path.join(OUT, "cursor.theme"), "w").write("[Icon Theme]\nInherits=Mint-Vision-Cursor\n")
    shutil.rmtree(tmp)
    # preview sheet for a quick look
    sheet = cairo.ImageSurface(cairo.FORMAT_ARGB32, 64 * 7 + 16, 80)
    c = cairo.Context(sheet)
    c.set_source_rgb(.25, .2, .45)
    c.paint()
    for i, (name, (draw, _, animated, _)) in enumerate(CURSORS.items()):
        c.set_source_surface(render(draw, 64, 3 if animated else None), 8 + i * 64, 8)
        c.paint()
    sheet.write_to_png(os.path.join(os.path.dirname(OUT), "Mint-Vision-Cursor-preview.png"))
    print("built", OUT)


if __name__ == "__main__":
    main()
