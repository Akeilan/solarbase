#!/usr/bin/env python3
"""Build the "SolarBase" icon theme: neon wireframe folders, file types, drives and
devices, dialog, session and emblem icons, and the one-colour symbolic icons for places
and drives (original art; the rest is in make_icons_more.py).

Inherits Papirus-Dark (Ubuntu's papirus-icon-theme) for everything not drawn here
(mostly programs' own icons).
Output: ~/.icons/SolarBase, or the folder given as the first argument.
"""
import math
import os
import shutil
import sys

import cairo

import make_icons_more as more

OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.expanduser("~/.icons/SolarBase")
SIZES = [16, 22, 24, 32, 48, 64, 96, 128, 256]

GOLD = (1.0, 0.85, 0.40)
GOLD_HI = (1.0, 0.95, 0.75)
TEAL = (0.30, 0.95, 0.80)
GREEN = (0.30, 1.0, 0.35)
CORAL = (1.0, 0.50, 0.40)
LAV = (0.78, 0.72, 1.0)
FILL = (0.07, 0.04, 0.18, 0.88)

FOLDER_NAMES = {
    None: ["folder", "inode-directory", "gtk-directory", "stock_folder"],
    "open": ["folder-open", "folder-drag-accept"],
    "doc": ["folder-documents"],
    "down": ["folder-download"],
    "note": ["folder-music", "library-music"],
    "image": ["folder-pictures"],
    "play": ["folder-videos"],
    "ruler": ["folder-templates"],
    "share": ["folder-publicshare"],
    "net": ["folder-remote"],
    "clock": ["folder-recent"],
    "search": ["folder-saved-search"],
    "home": ["user-home", "folder_home", "gnome-fs-home"],
    "screen": ["user-desktop", "gnome-fs-desktop"],
    "star": ["user-bookmarks"],
}
TRASH_NAMES = {"empty": ["user-trash"], "full": ["user-trash-full"]}
FILE_NAMES = {
    ("lines", LAV): ["text-x-generic", "text-plain", "text", "text-x-readme", "text-markdown", "text-x-generic-template",
                     "empty", "text-x-changelog", "text-x-copying", "text-x-authors", "text-x-install"],
    ("doc", GOLD_HI): ["x-office-document", "application-msword", "application-vnd.ms-word", "wordprocessing", "document",
                       "application-vnd.openxmlformats-officedocument.wordprocessingml.document",
                       "application-vnd.oasis.opendocument.text", "application-rtf", "x-office-document-template"],
    ("grid", GREEN): ["x-office-spreadsheet", "office-spreadsheet", "application-vnd.ms-excel", "text-csv", "text-spreadsheet",
                      "application-vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                      "application-vnd.oasis.opendocument.spreadsheet", "x-office-spreadsheet-template"],
    ("bars", CORAL): ["x-office-presentation", "application-vnd.ms-powerpoint",
                      "application-vnd.openxmlformats-officedocument.presentationml.presentation",
                      "application-vnd.oasis.opendocument.presentation", "x-office-presentation-template"],
    ("pdf", CORAL): ["application-pdf"],
    ("image", GOLD): ["image-x-generic", "image", "image-x-svg+xml", "image-x-xcf"],
    ("note", TEAL): ["audio-x-generic", "audio-mpeg", "audio-x-mp3-playlist", "audio-x-playlist", "audio-x-mpegurl"],
    ("play", CORAL): ["video-x-generic", "media-video", "application-x-matroska", "application-x-flash-video"],
    ("zip", GOLD): ["package-x-generic", "package", "application-x-java-archive", "application-x-compressed-tar"],
    ("code", GREEN): ["application-x-shellscript", "shellscript", "text-x-script", "text-x-python", "text-x-python3",
                      "text-x-source", "text-html", "text-x-csrc", "text-x-c++src", "application-json", "application-javascript",
                      "application-x-executable", "exec", "text-css", "text-xml", "application-xml", "text-x-sql"],
    ("disc", TEAL): ["application-x-cd-image"],
    ("binary", LAV): ["unknown", "application-octet-stream", "binary"],
}


def glow_stroke(cr, rgb, w, alpha=1.0, halo=True):
    """Stroke the current path with a soft neon halo."""
    path = cr.copy_path()
    if halo:
        for k, a in ((4.0, 0.08), (2.4, 0.16)):
            cr.new_path()
            cr.append_path(path)
            cr.set_line_width(w * k)
            cr.set_source_rgba(*rgb, a * alpha)
            cr.stroke()
    cr.new_path()
    cr.append_path(path)
    cr.set_line_width(w)
    cr.set_source_rgba(*rgb, alpha)
    cr.stroke()


def emblem(cr, kind, cx, cy, s, rgb, w):
    """Small symbol centred at (cx, cy), roughly s across."""
    h = s / 2
    cr.new_path()
    if kind == "doc" or kind == "lines":
        for i, f in enumerate((1.0, .8, 1.0, .6)):
            y = cy - h * .7 + i * h * .47
            cr.move_to(cx - h * .8, y)
            cr.line_to(cx - h * .8 + h * 1.6 * f, y)
    elif kind == "down":
        cr.move_to(cx, cy - h)
        cr.line_to(cx, cy + h * .5)
        cr.move_to(cx - h * .6, cy - h * .05)
        cr.line_to(cx, cy + h * .55)
        cr.line_to(cx + h * .6, cy - h * .05)
        cr.move_to(cx - h * .8, cy + h)
        cr.line_to(cx + h * .8, cy + h)
    elif kind == "note":
        cr.arc(cx - h * .35, cy + h * .55, h * .32, 0, 2 * math.pi)
        cr.move_to(cx - h * .03, cy + h * .55)
        cr.line_to(cx - h * .03, cy - h * .9)
        cr.line_to(cx + h * .7, cy - h * .6)
    elif kind == "image":
        cr.arc(cx + h * .45, cy - h * .45, h * .25, 0, 2 * math.pi)
        cr.move_to(cx - h, cy + h * .7)
        cr.line_to(cx - h * .3, cy - h * .15)
        cr.line_to(cx + h * .15, cy + h * .35)
        cr.line_to(cx + h * .45, cy + h * .05)
        cr.line_to(cx + h, cy + h * .7)
        cr.close_path()
    elif kind == "play":
        cr.move_to(cx - h * .5, cy - h * .75)
        cr.line_to(cx + h * .75, cy)
        cr.line_to(cx - h * .5, cy + h * .75)
        cr.close_path()
    elif kind == "ruler":
        cr.move_to(cx - h * .8, cy - h * .8)
        cr.line_to(cx - h * .8, cy + h * .8)
        cr.line_to(cx + h * .8, cy + h * .8)
        cr.close_path()
        cr.move_to(cx - h * .4, cy)
        cr.line_to(cx - h * .4, cy + h * .4)
        cr.line_to(cx, cy + h * .4)
        cr.close_path()
    elif kind in ("share", "net"):
        pts = [(cx - h * .7, cy), (cx + h * .6, cy - h * .65), (cx + h * .6, cy + h * .65)] if kind == "share" else \
              [(cx, cy - h * .7), (cx - h * .75, cy + h * .6), (cx + h * .75, cy + h * .6)]
        for a in range(3):
            for b in range(a + 1, 3):
                cr.move_to(*pts[a])
                cr.line_to(*pts[b])
        glow_stroke(cr, rgb, w)
        for (px, py) in pts:
            cr.arc(px, py, h * .2, 0, 2 * math.pi)
            cr.set_source_rgba(*rgb, 1)
            cr.fill()
        return
    elif kind == "clock":
        cr.arc(cx, cy, h * .85, 0, 2 * math.pi)
        cr.move_to(cx, cy - h * .55)
        cr.line_to(cx, cy)
        cr.line_to(cx + h * .4, cy + h * .25)
    elif kind == "search":
        cr.arc(cx - h * .2, cy - h * .2, h * .55, 0, 2 * math.pi)
        cr.move_to(cx + h * .2, cy + h * .2)
        cr.line_to(cx + h * .85, cy + h * .85)
    elif kind == "home":
        cr.move_to(cx - h * .9, cy - h * .05)
        cr.line_to(cx, cy - h * .85)
        cr.line_to(cx + h * .9, cy - h * .05)
        cr.move_to(cx - h * .65, cy - h * .25)
        cr.line_to(cx - h * .65, cy + h * .8)
        cr.line_to(cx + h * .65, cy + h * .8)
        cr.line_to(cx + h * .65, cy - h * .25)
        cr.move_to(cx - h * .18, cy + h * .8)
        cr.line_to(cx - h * .18, cy + h * .25)
        cr.line_to(cx + h * .18, cy + h * .25)
        cr.line_to(cx + h * .18, cy + h * .8)
    elif kind == "screen":
        cr.rectangle(cx - h * .9, cy - h * .7, h * 1.8, h * 1.15)
        cr.move_to(cx - h * .4, cy + h * .85)
        cr.line_to(cx + h * .4, cy + h * .85)
        cr.move_to(cx, cy + h * .45)
        cr.line_to(cx, cy + h * .85)
    elif kind == "star":
        for i in range(5):
            a = -math.pi / 2 + i * 4 * math.pi / 5
            (cr.move_to if i == 0 else cr.line_to)(cx + h * .9 * math.cos(a), cy + h * .9 * math.sin(a))
        cr.close_path()
    elif kind == "grid":
        cr.rectangle(cx - h * .85, cy - h * .75, h * 1.7, h * 1.5)
        for f in (-.25, .25):
            cr.move_to(cx - h * .85, cy + h * f * 2 - h * .0)
            cr.line_to(cx + h * .85, cy + h * f * 2)
        cr.move_to(cx - h * .25, cy - h * .75)
        cr.line_to(cx - h * .25, cy + h * .75)
    elif kind == "bars":
        for i, f in enumerate((.45, .9, .65)):
            x = cx - h * .7 + i * h * .6
            cr.rectangle(x, cy + h * .75 - h * 1.5 * f, h * .4, h * 1.5 * f)
        cr.move_to(cx - h * .9, cy + h * .78)
        cr.line_to(cx + h * .9, cy + h * .78)
    elif kind == "pdf":
        cr.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(h * .9)
        ext = cr.text_extents("PDF")
        cr.move_to(cx - ext.width / 2 - ext.x_bearing, cy + ext.height / 2)
        cr.text_path("PDF")
        cr.set_source_rgba(*rgb, 1)
        cr.fill()
        return
    elif kind == "zip":
        cr.move_to(cx, cy - h)
        cr.line_to(cx, cy + h * .2)
        for i in range(4):
            y = cy - h * .9 + i * h * .3
            cr.move_to(cx - h * .2, y)
            cr.line_to(cx + h * .2, y)
        cr.rectangle(cx - h * .3, cy + h * .25, h * .6, h * .55)
    elif kind == "code":
        cr.move_to(cx - h * .3, cy - h * .6)
        cr.line_to(cx - h * .85, cy)
        cr.line_to(cx - h * .3, cy + h * .6)
        cr.move_to(cx + h * .3, cy - h * .6)
        cr.line_to(cx + h * .85, cy)
        cr.line_to(cx + h * .3, cy + h * .6)
        cr.move_to(cx + h * .12, cy - h * .7)
        cr.line_to(cx - h * .12, cy + h * .7)
    elif kind == "disc":
        cr.arc(cx, cy, h * .9, 0, 2 * math.pi)
        cr.new_sub_path()
        cr.arc(cx, cy, h * .25, 0, 2 * math.pi)
    elif kind == "binary":
        cr.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(h * .62)
        for i, t in enumerate(("0101", "1100", "?")):
            ext = cr.text_extents(t)
            cr.move_to(cx - ext.width / 2 - ext.x_bearing, cy - h * .45 + i * h * .62 + ext.height / 2)
            cr.text_path(t)
        cr.set_source_rgba(*rgb, 1)
        cr.fill()
        return
    glow_stroke(cr, rgb, w)


def folder(cr, n, kind, open_=False):
    small = n <= 24
    w = max(1.0, n / 34) * (1.3 if small else 1)
    m = n * .06
    x0, x1 = m, n - m
    top, bottom = n * .18, n - n * .14
    depth = n * .07
    # back panel with tab
    cr.new_path()
    cr.move_to(x0, bottom - depth)
    cr.line_to(x0, top + n * .06)
    cr.line_to(x0 + n * .05, top)
    cr.line_to(x0 + n * .34, top)
    cr.line_to(x0 + n * .40, top + n * .08)
    cr.line_to(x1 - depth, top + n * .08)
    cr.line_to(x1 - depth, bottom - depth)
    cr.close_path()
    cr.set_source_rgba(*FILL)
    cr.fill_preserve()
    glow_stroke(cr, GOLD, w * .8, .75, halo=not small)
    # front panel, offset for a wireframe-depth look
    fy = top + n * (.30 if open_ else .22)
    fx0 = x0 + depth + (n * .05 if open_ else 0)
    front = [(fx0, fy), (x1, fy), (x1 - (n * .05 if open_ else 0), bottom), (x0 + depth, bottom)]
    # depth struts (teal) joining back and front corners
    if not small:
        cr.new_path()
        cr.move_to(x0, bottom - depth)
        cr.line_to(x0 + depth, bottom)
        cr.move_to(x1 - depth, bottom - depth)
        cr.line_to(x1 - (n * .05 if open_ else 0), bottom)
        cr.move_to(x1 - depth, top + n * .08)
        cr.line_to(x1, fy)
        glow_stroke(cr, TEAL, w * .6, .7, halo=False)
    cr.new_path()
    cr.move_to(*front[0])
    for p in front[1:]:
        cr.line_to(*p)
    cr.close_path()
    cr.set_source_rgba(0.12, 0.06, 0.30, 0.92)
    cr.fill_preserve()
    glow_stroke(cr, GOLD, w, 1.0, halo=not small)
    # top edge highlight
    cr.new_path()
    cr.move_to(fx0 + n * .03, fy + w)
    cr.line_to(x1 - n * .03, fy + w)
    glow_stroke(cr, GOLD_HI, w * .5, .6, halo=False)
    if kind and n >= 32:
        ecx, ecy = (fx0 + x1) / 2, (fy + bottom) / 2 + n * .01
        emblem(cr, kind, ecx, ecy, (bottom - fy) * .55, TEAL if kind not in ("home", "star") else GREEN, w * .9)


def trash(cr, n, full):
    small = n <= 24
    w = max(1.0, n / 34) * (1.3 if small else 1)
    cx = n / 2
    top, bottom = n * .26, n * .92
    tw, bw = n * .62, n * .48
    cr.new_path()
    cr.move_to(cx - tw / 2, top)
    cr.line_to(cx + tw / 2, top)
    cr.line_to(cx + bw / 2, bottom)
    cr.line_to(cx - bw / 2, bottom)
    cr.close_path()
    cr.set_source_rgba(*FILL)
    cr.fill_preserve()
    glow_stroke(cr, GOLD, w, 1, halo=not small)
    cr.new_path()
    cr.move_to(cx - tw / 2 - n * .05, top - n * .05)
    cr.line_to(cx + tw / 2 + n * .05, top - n * .05)
    cr.move_to(cx - n * .1, top - n * .05)
    cr.line_to(cx - n * .1, top - n * .12)
    cr.line_to(cx + n * .1, top - n * .12)
    cr.line_to(cx + n * .1, top - n * .05)
    glow_stroke(cr, GOLD, w, 1, halo=not small)
    if not small:
        cr.new_path()
        for f in (-.5, 0, .5):
            cr.move_to(cx + f * tw * .55, top + n * .08)
            cr.line_to(cx + f * bw * .55, bottom - n * .06)
        glow_stroke(cr, TEAL, w * .7, .8, halo=False)
    if full:
        for (dx, dy, r) in ((-.12, -.02, .07), (.08, -.06, .06), (0, .05, .05)):
            cr.new_path()
            cr.arc(cx + dx * n, top + dy * n - n * .02, r * n, 0, 2 * math.pi)
            glow_stroke(cr, GREEN, w * .8, 1, halo=not small)


def page(cr, n, kind, rgb):
    small = n <= 24
    w = max(1.0, n / 34) * (1.3 if small else 1)
    x0, x1 = n * .17, n * .83
    y0, y1 = n * .07, n * .93
    ear = n * .2
    cr.new_path()
    cr.move_to(x0, y0)
    cr.line_to(x1 - ear, y0)
    cr.line_to(x1, y0 + ear)
    cr.line_to(x1, y1)
    cr.line_to(x0, y1)
    cr.close_path()
    cr.set_source_rgba(*FILL)
    cr.fill_preserve()
    glow_stroke(cr, TEAL, w, 1, halo=not small)
    cr.new_path()
    cr.move_to(x1 - ear, y0)
    cr.line_to(x1 - ear, y0 + ear)
    cr.line_to(x1, y0 + ear)
    glow_stroke(cr, TEAL, w * .8, .8, halo=False)
    if n >= 22:
        emblem(cr, kind, n / 2, n * .58, n * (.42 if n >= 32 else .5), rgb, w * .9)


CONTEXTS = {"places": "Places", "mimetypes": "MimeTypes", "devices": "Devices", "status": "Status",
            "actions": "Actions", "emblems": "Emblems"}


def render(draw, n, scale):
    px = n * scale
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px)
    cr = cairo.Context(s)
    cr.scale(scale, scale)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    draw(cr, n)
    return s


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    dirs = []
    jobs = []
    for kind, names in FOLDER_NAMES.items():
        jobs.append(("places", names, lambda cr, n, k=kind: folder(cr, n, None if k == "open" else k, open_=(k == "open"))))
    for kind, names in TRASH_NAMES.items():
        jobs.append(("places", names, lambda cr, n, f=(kind == "full"): trash(cr, n, f)))
    for (kind, rgb), names in FILE_NAMES.items():
        jobs.append(("mimetypes", names, lambda cr, n, k=kind, c=rgb: page(cr, n, k, c)))
    for ctx, names, draw in more.COLOUR:
        jobs.append((ctx, names, draw))
    for ctx in CONTEXTS:
        for n in SIZES:
            for scale in (1, 2):
                d = f"{ctx}/{n}" + ("@2x" if scale == 2 else "")
                os.makedirs(os.path.join(OUT, d), exist_ok=True)
                dirs.append((d, ctx, n, scale))
    for ctx, names, draw in jobs:
        for n in SIZES:
            for scale in (1, 2):
                d = f"{ctx}/{n}" + ("@2x" if scale == 2 else "")
                surf = render(draw, n, scale)
                first = os.path.join(OUT, d, names[0] + ".png")
                surf.write_to_png(first)
                for alias in names[1:]:
                    os.symlink(names[0] + ".png", os.path.join(OUT, d, alias + ".png"))
    os.makedirs(os.path.join(OUT, "symbolic"))
    for names, sym in more.symbolic_set():
        with open(os.path.join(OUT, "symbolic", names[0] + ".svg"), "w") as f:
            f.write(sym.svg())
        for alias in names[1:]:
            os.symlink(names[0] + ".svg", os.path.join(OUT, "symbolic", alias + ".svg"))
    with open(os.path.join(OUT, "index.theme"), "w") as f:
        f.write("[Icon Theme]\nName=SolarBase\nComment=Neon wireframe folders and files for the retro desktop\n")
        f.write("Inherits=Papirus-Dark,Adwaita,hicolor\n")
        f.write("Directories=" + ",".join(d for d, *_ in dirs) + ",symbolic\n\n")
        for d, ctx, n, scale in dirs:
            f.write(f"[{d}]\nSize={n}\n" + (f"Scale={scale}\n" if scale == 2 else "") +
                    f"Context={CONTEXTS[ctx]}\nType=Fixed\n\n")
        f.write("[symbolic]\nSize=16\nMinSize=8\nMaxSize=512\nContext=Places\nType=Scalable\n\n")
    # contact sheet for checking
    names = [v[0] for v in FOLDER_NAMES.values()] + [v[0] for v in TRASH_NAMES.values()] + [v[0] for v in FILE_NAMES.values()]
    sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, 10 * 110, ((len(names) + 9) // 10) * 110 + 120)
    cr = cairo.Context(sheet)
    cr.set_source_rgb(0x40 / 255, 0x31 / 255, 0x8d / 255)
    cr.paint()
    for i, nm in enumerate(names):
        ctx = "places" if (nm in sum(FOLDER_NAMES.values(), []) or nm in sum(TRASH_NAMES.values(), [])) else "mimetypes"
        img = cairo.ImageSurface.create_from_png(os.path.join(OUT, ctx, "96", nm + ".png"))
        cr.set_source_surface(img, (i % 10) * 110 + 7, (i // 10) * 110 + 7)
        cr.paint()
    for j, n in enumerate((16, 24, 32, 48)):
        img = cairo.ImageSurface.create_from_png(os.path.join(OUT, "places", str(n), "folder.png"))
        cr.set_source_surface(img, 20 + j * 70, ((len(names) + 9) // 10) * 110 + 30)
        cr.paint()
    sheet.write_to_png(os.path.join(os.path.dirname(OUT), "SolarBase-preview.png"))
    more_sheet(os.path.join(os.path.dirname(OUT), "SolarBase-preview-more.png"))


def more_sheet(path):
    """the new ones at 96, then 48, 24 and 16, and the symbolic ones as GTK tints them"""
    import gi
    gi.require_version("Rsvg", "2.0")
    from gi.repository import Rsvg
    cols, cell = 12, 110
    rows = (len(more.COLOUR) + cols - 1) // cols
    syms = more.symbolic_set()
    small_rows = (len(more.COLOUR) + 29) // 30
    sheet = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cell, rows * cell + small_rows * 70 + 140)
    cr = cairo.Context(sheet)
    cr.set_source_rgb(0x40 / 255, 0x31 / 255, 0x8d / 255)
    cr.paint()
    for i, (ctx, names, _) in enumerate(more.COLOUR):
        img = cairo.ImageSurface.create_from_png(os.path.join(OUT, ctx, "96", names[0] + ".png"))
        cr.set_source_surface(img, (i % cols) * cell + 7, (i // cols) * cell + 7)
        cr.paint()
    y0 = rows * cell + 10
    for i, (ctx, names, _) in enumerate(more.COLOUR):
        x = (i % 30) * 40 + 10
        y = y0 + (i // 30) * 70
        for j, (n, dx) in enumerate(((24, 0), (16, 26))):
            img = cairo.ImageSurface.create_from_png(os.path.join(OUT, ctx, str(n), names[0] + ".png"))
            cr.set_source_surface(img, x + (0 if j == 0 else 4), y + (0 if j == 0 else 30))
            cr.paint()
    y = y0 + small_rows * 70 + 10
    for i, (names, _) in enumerate(syms):
        for j, size in enumerate((16, 32)):
            h = Rsvg.Handle.new_from_file(os.path.join(OUT, "symbolic", names[0] + ".svg"))
            m = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
            mc = cairo.Context(m)
            mc.scale(size / 16, size / 16)
            r = Rsvg.Rectangle()
            r.x, r.y, r.width, r.height = 0, 0, 16, 16
            h.render_document(mc, r)
            cr.set_source_rgb(*more.GOLD_HI)
            cr.mask_surface(m, i * 40 + 10 + (0 if j else 8), y + (0 if j == 0 else 24))
    sheet.write_to_png(path)


if __name__ == "__main__":
    main()
