#!/usr/bin/env python3
"""Build "Mint Vision", a Chordamp skin matching the solarpunk-retro desktop.

It takes Chordamp's own skin drawing code (folio_chord/skin.py), swaps its palette for
purple / gold / teal, adds a sun-in-crystal badge and a neon grid strip, and draws a gold
pixel font for the scrolling title. Output: a .wsz in Chordamp's skins folder.
"""
import math
import os
import re
import sys
import zipfile

import gi
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
sys.path.insert(0, "/usr/lib/folio-chord")
import cairo  # noqa: E402
from gi.repository import Gdk  # noqa: E402

import folio_chord.skin as base  # noqa: E402

SRC = open(base.__file__).read()
start = SRC.index("# ---------------------------------------------------------------- Chordamp's own skin")
end = SRC.index("def skins_dir():")
code = SRC[start:end]

GOLD = "(1.0, 0.85, 0.40)"
TEAL = "(0.20, 0.95, 0.75)"
swaps = [
    ("BODY1, BODY2 = (0.20, 0.20, 0.24), (0.11, 0.11, 0.14)", "BODY1, BODY2 = (0.20, 0.10, 0.36), (0.08, 0.04, 0.17)"),
    ("EDGE_HI, EDGE_LO = (0.42, 0.42, 0.48), (0.04, 0.04, 0.05)", "EDGE_HI, EDGE_LO = (0.50, 0.36, 0.78), (0.02, 0.01, 0.06)"),
    ("LCD = (1.0, 0.31, 0.78)", "LCD = " + GOLD),
    ("LCD_DIM = (0.36, 0.08, 0.27)", "LCD_DIM = (0.30, 0.21, 0.08)"),
    ("ACCENT = (0.85, 0.16, 0.6)", "ACCENT = " + TEAL),
    ("(0.30, 0.30, 0.36)", "(0.30, 0.15, 0.48)"),
    ("(0.22, 0.22, 0.26)", "(0.19, 0.10, 0.31)"),
    ("(0.18, 0.18, 0.22)", "(0.11, 0.05, 0.21)"),
    ("((0.36, 0.36, 0.42), (0.20, 0.20, 0.24))", "((0.36, 0.24, 0.56), (0.17, 0.09, 0.31))"),
    ("((0.16, 0.16, 0.19), (0.27, 0.27, 0.31))", "((0.11, 0.06, 0.21), (0.25, 0.15, 0.40))"),
    ("(0.02, 0.02, 0.03)", "(0.03, 0.02, 0.09)"),
    ("(0.03, 0.03, 0.04)", "(0.03, 0.02, 0.09)"),
    ("(0.04, 0.04, 0.05)", "(0.03, 0.02, 0.09)"),
    ("(0.05, 0.05, 0.06)", "(0.04, 0.02, 0.10)"),
    ("(0.88, 0.88, 0.92)", "(1.0, 0.92, 0.70)"),
    ("(0.9, 0.9, 0.95)", "(1.0, 0.92, 0.70)"),
    ("(0.6, 0.6, 0.66)", "(0.72, 0.66, 0.90)"),
    ("(0.65, 0.65, 0.7)", "(0.72, 0.66, 0.90)"),
    ("(0.6, 0.6, 0.65)", "(0.72, 0.66, 0.90)"),
    ("(0.7, 0.7, 0.75)", "(0.66, 0.60, 0.84)"),
    ("(0.75, 0.75, 0.8)", "(0.76, 0.70, 0.92)"),
    # equalizer slider fills: teal at the bottom, gold at the top
    ("cr.set_source_rgb(0.3 + 0.6 * f, 0.15, 0.3 + 0.4 * f)", "cr.set_source_rgb(0.2 + 0.8 * f, 0.62 + 0.23 * f, 0.6 - 0.35 * f)"),
    # volume / balance fills
    ("col = (0.25 + 0.75 * f * ACCENT[0], 0.2 + 0.1 * (1 - f), 0.25 + 0.6 * f * ACCENT[2])",
     "col = (0.2 + 0.8 * f, 0.55 + 0.35 * (1 - abs(f - 0.5)), 0.65 - 0.45 * f)"),
    ('sk = Skin("Folio")', 'sk = Skin("Mint Vision")'),
]
for a, b in swaps:
    if a not in code:
        sys.exit("palette anchor not found: " + a)
    code = code.replace(a, b)

# the music-note badge becomes a tiny sun inside a wireframe crystal
badge_old = '''    cr.set_source_rgba(*ACCENT, 0.55)
    cr.rectangle(253, 91, 13, 13)
    cr.fill()
    _text(cr, "♪", 255, 102, 11, (1, 1, 1))
'''
badge_new = '''    _badge(cr, 259.5, 97.5)
    _grid_strip(cr)
'''
if badge_old not in code:
    sys.exit("badge anchor not found")
code = code.replace(badge_old, badge_new)

# titlebar stripes in a gold-to-coral dawn gradient instead of flat accent
code = code.replace('''        cr.set_source_rgba(*ACCENT, 0.85 if focused else 0.35)
        for i in range(4):
            cr.rectangle(27 + 92, y + 3 + i * 2, 160, 1)
        cr.fill()''', '''        for i in range(4):
            cr.set_source_rgba(1.0, 0.85 - 0.12 * i, 0.40 + 0.05 * i, 0.9 if focused else 0.35)
            cr.rectangle(27 + 92, y + 3 + i * 2, 160, 1)
            cr.fill()''')

# visualizer: dark sky, then bars from coral peak through gold to teal base; playlist colours
code = re.sub(r"    sk\.vis = \[.*?\n    sk\.pl = \{.*?\}\n", '''    sk.vis = [(0.02, 0.01, 0.07), (0.16, 0.10, 0.28)] + \\
        [(1.0, 0.42 + 0.03 * i, 0.30) if i < 6 else (1.0 - 0.08 * (i - 6), 0.85, 0.40 + 0.035 * (i - 6)) for i in range(16)] + \\
        [(0.20, 0.95, 0.75)] * 5 + [(1.0, 0.95, 0.80)]
    sk.pl = {"normal": (1.0, 0.85, 0.40), "current": (1, 1, 1), "normalbg": (0.03, 0.02, 0.09),
             "selectedbg": (0.23, 0.07, 0.40), "font": "Sans"}
''', code, flags=re.S)


def _badge(cr, cx, cy):
    """Sun inside a tiny icosahedron outline, 13x13."""
    cr.save()
    cr.set_source_rgb(0.03, 0.02, 0.09)
    cr.rectangle(cx - 6.5, cy - 6.5, 13, 13)
    cr.fill()
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, 6)
    g.add_color_stop_rgba(0, 1, 0.95, 0.7, 1)
    g.add_color_stop_rgba(0.45, 1, 0.65, 0.25, 0.9)
    g.add_color_stop_rgba(1, 1, 0.5, 0.1, 0)
    cr.set_source(g)
    cr.arc(cx, cy, 6, 0, 2 * math.pi)
    cr.fill()
    cr.set_line_width(0.8)
    cr.set_source_rgb(1, 0.85, 0.4)
    pts = [(cx + 5.6 * math.cos(math.pi / 6 + k * math.pi / 3), cy + 5.6 * math.sin(math.pi / 6 + k * math.pi / 3)) for k in range(6)]
    cr.move_to(*pts[0])
    for p in pts[1:]:
        cr.line_to(*p)
    cr.close_path()
    for k in range(0, 6, 2):
        cr.move_to(*pts[k])
        cr.line_to(*pts[(k + 2) % 6])
    cr.stroke()
    cr.restore()


def _grid_strip(cr):
    """A thin neon floor along the bottom of the main window."""
    hz, bottom = 107, 115
    cr.save()
    cr.rectangle(1, hz, 273, bottom - hz)
    cr.clip()
    cr.set_source_rgb(0.04, 0.02, 0.10)
    cr.paint()
    cr.set_line_width(1)
    cr.set_source_rgba(0.2, 0.95, 0.75, 0.35)
    for i in range(-14, 15):
        cr.move_to(137.5 + i * 9, hz)
        cr.line_to(137.5 + i * 60, bottom + 30)
    cr.stroke()
    cr.set_source_rgba(0.2, 0.95, 0.75, 0.3)
    for y in (hz + 2.5, hz + 6.5):
        cr.move_to(0, y)
        cr.line_to(275, y)
    cr.stroke()
    cr.set_source_rgba(1, 0.85, 0.4, 0.9)
    cr.rectangle(0, hz, 275, 1)
    cr.fill()
    cr.restore()


# ---- 4x5 pixel font for text.bmp (each cell 5x6)
FONT = {
    "a": ".##.#..######..##..#", "b": "###.#..####.#..####.", "c": ".####...#...#....###", "d": "###.#..##..##..####.",
    "e": "#####...###.#...####", "f": "#####...###.#...#...", "g": ".####...#.###..#.###", "h": "#..##..######..##..#",
    "i": "###..#...#...#..###.", "j": "..##...#...##..#.##.", "k": "#..##.#.##..#.#.#..#", "l": "#...#...#...#...####",
    "m": "#..######..##..##..#", "n": "#..###.##.###..##..#", "o": ".##.#..##..##..#.##.", "p": "###.#..####.#...#...",
    "q": ".##.#..##..##.##.###", "r": "###.#..####.#.#.#..#", "s": ".####....##....####.", "t": "####.#...#...#...#..",
    "u": "#..##..##..##..#.##.", "v": "#..##..##..#.##..##.", "w": "#..##..##..######..#", "x": "#..#.##..##..##.#..#",
    "y": "#..##..#.###...#.##.", "z": "####..#..#..#...####",
    "0": ".##.#.###.###..#.##.", "1": ".#..##...#...#..###.", "2": ".##.#..#..#..#..####", "3": "###....#.##....####.",
    "4": "#..##..#####...#...#", "5": "#####...###....####.", "6": ".##.#...###.#..#.##.", "7": "####...#..#..#...#..",
    "8": ".##.#..#.##.#..#.##.", "9": ".##.#..#.###...#.##.",
    '"': "#.#.#.#.............", "@": ".##.#.###.###...###.", "…": "................#.#.", ".": "..............#.....",
    ":": ".....#.......#......", "(": "..#..#...#...#....#.", ")": ".#....#...#...#..#..", "-": "........###.........",
    "'": ".#...#..............", "!": ".#...#...#.......#..", "_": "................####", "+": ".....#..###..#......",
    "\\": "#....#....#....#....", "/": "...#..#..#..#..#....", "[": ".##..#...#...#...##.", "]": ".##...#...#...#..##.",
    "^": ".#..#.#.............", "&": ".#..#.#..#..#.#..#.#", "%": "#..#..#..#..#..#..#.", ",": ".............#..#...",
    "=": "....###.....###.....", "$": ".####.#..##...#####.", "#": ".#.##########.#.#.#.", "?": "###....#.##.....#...",
    "*": "#.#..#..#.#.........", "å": ".#..#.#.#..######..#", "ö": "#..#.##.#..#.##.....", "ä": "#..#.##.######..#..#",
}


def text_sheet():
    rows = ['abcdefghijklmnopqrstuvwxyz"@   ', "0123456789….:()-'!_+\\/[]^&%,=$#", "åöä?*"]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 155, 18)
    cr = cairo.Context(s)
    cr.set_source_rgb(0.03, 0.02, 0.09)
    cr.paint()
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            pat = FONT.get(ch)
            if not pat:
                continue
            for i, px in enumerate(pat):
                if px == "#":
                    cr.set_source_rgb(1.0, 0.85, 0.40)
                    cr.rectangle(c * 5 + i % 4, r * 6 + i // 4, 1, 1)
                    cr.fill()
    return s


ns = dict(vars(base))
ns.update(_badge=_badge, _grid_strip=_grid_strip, math=math)
exec(compile(code, "mint_vision_skin", "exec"), ns)
sk = ns["folio"]()
sk.sheets["text"] = text_sheet()

out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.local/share/folio-chord/skins/Mint Vision.wsz")
os.makedirs(os.path.dirname(out), exist_ok=True)
with zipfile.ZipFile(out, "w") as z:
    for name, s in sk.sheets.items():
        pb = Gdk.pixbuf_get_from_surface(s, 0, 0, s.get_width(), s.get_height())
        ok, data = pb.save_to_bufferv("png", [], [])
        z.writestr(name + ".png", bytes(data))
    z.writestr("viscolor.txt", "\n".join("%d,%d,%d," % tuple(int(c * 255) for c in v) for v in sk.vis))
    z.writestr("pledit.txt", "[Text]\nNormal=#FFC933\nCurrent=#FFF0B0\nNormalBG=#080517\nSelectedBG=#3B1266\nFont=DejaVu Sans Bold\n")
print(out)
