#!/usr/bin/env python3
"""Builds the "Mint-Vision" desktop theme in ~/.themes from Linux Mint's Mint-L-Dark-Purple.

- gtk-3.0: every app (and window frames). Mint's greys are remapped onto the night-purple
  ramp of the wallpaper, purples onto a C64 blue-violet accent, then neon overrides are added:
  ink-dark title bars with a teal edge, gold mono titles, ring-style neon window buttons.
- cinnamon: the panel, menus, popups, notifications, Alt-Tab and calendar: translucent night
  glass with teal edges, a neon-green bar on the hovered menu row, gold headings.
- gtk-2.0 links to Mint's (only a few old apps use it).

Run again to rebuild; it only writes inside ~/.themes/Mint-Vision.
"""
import colorsys
import math
import os
import re
import shutil

import cairo

SRC = "/usr/share/themes/Mint-L-Dark-Purple"
OUT = os.path.expanduser("~/.themes/Mint-Vision")

# night-purple ramp: (grey lightness in, colour out)
RAMP = [
    (0.00, "#05031a"), (0.09, "#0b0820"), (0.125, "#120e2c"), (0.16, "#181337"),
    (0.19, "#1d1740"), (0.22, "#251d52"), (0.25, "#2c2361"), (0.32, "#3a2f7a"),
    (0.40, "#4d4196"), (0.55, "#7469b8"), (0.73, "#a69ee0"), (0.85, "#d0caf5"),
    (0.94, "#ebe7ff"), (0.995, "#f5f3ff"), (1.00, "#ffffff"),
]
TEAL, GOLD, GREEN, PINK, BLUE = "#33f2bf", "#ffd966", "#39ff14", "#ff4f6d", "#40318D"


def hx(c):
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def tohex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in rgb)


def ramp(l):
    for (l0, c0), (l1, c1) in zip(RAMP, RAMP[1:]):
        if l <= l1:
            f = 0 if l1 == l0 else (l - l0) / (l1 - l0)
            a, b = hx(c0), hx(c1)
            return tuple(a[i] + (b[i] - a[i]) * f for i in range(3))
    return hx(RAMP[-1][1])


def remap_rgb(rgb):
    r, g, b = rgb
    if max(rgb) - min(rgb) <= 14:               # grey
        return ramp(((r + g + b) / 3) / 255)
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if 0.66 <= h <= 0.80 and s > 0.15:          # Mint purples -> C64 blue-violet accent
        nr, ng, nb = colorsys.hls_to_rgb(0.69, min(.82, l * 1.02), min(.72, s * 1.25 + .1))
        return (nr * 255, ng * 255, nb * 255)
    return rgb                                   # reds, greens, oranges keep their meaning


def remap_css(css):
    css = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", lambda m: tohex(remap_rgb(hx(m.group(0)))), css)

    def rgba(m):
        r, g, b = (float(v) for v in m.group(2).split(",")[:3])
        rest = m.group(2).split(",")[3:]
        if (r, g, b) in ((0, 0, 0), (255, 255, 255)):
            return m.group(0)
        nr, ng, nb = remap_rgb((r, g, b))
        inner = ", ".join(["%d" % round(nr), "%d" % round(ng), "%d" % round(nb)] + [x.strip() for x in rest])
        return "%s(%s)" % (m.group(1), inner)
    return re.sub(r"\b(rgba?)\(([^()]*)\)", rgba, css)


# ---------- neon window buttons (ring + glyph), drawn at 1x and 2x ----------
def titlebutton(path, kind, state, scale):
    s = 16 * scale
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, s, s)
    c = cairo.Context(surf)
    c.scale(scale, scale)
    col = {"close": PINK, "max": TEAL, "min": GOLD}[kind]
    r, g, b = (v / 255 for v in hx(col))
    if state == "backdrop":
        r, g, b = (.55, .5, .78)
    alpha = {"normal": .95, "backdrop": .55, "hover": 1, "active": 1}[state]
    cx = cy = 8
    if state in ("hover", "active"):
        grd = cairo.RadialGradient(cx, cy, 2, cx, cy, 8)
        grd.add_color_stop_rgba(0, r, g, b, .55 if state == "active" else .38)
        grd.add_color_stop_rgba(1, r, g, b, 0)
        c.set_source(grd)
        c.arc(cx, cy, 8, 0, 2 * math.pi)
        c.fill()
    c.set_line_width(1.4)
    c.set_source_rgba(r, g, b, alpha)
    c.arc(cx, cy, 6.3, 0, 2 * math.pi)
    c.stroke()
    c.set_line_width(1.5)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    if kind == "close":
        c.move_to(5.6, 5.6); c.line_to(10.4, 10.4)
        c.move_to(10.4, 5.6); c.line_to(5.6, 10.4)
    elif kind == "max":
        c.rectangle(5.4, 5.4, 5.2, 5.2)
    else:
        c.move_to(5.4, 10.2); c.line_to(10.6, 10.2)
    c.stroke()
    surf.write_to_png(path)


def make_buttons(assets):
    names = {"normal": "", "backdrop": "-backdrop", "hover": "-hover", "active": "-active"}
    for kind in ("close", "max", "min"):
        for state, suf in names.items():
            for variant in ("-dark", ""):
                base = f"titlebutton-{kind}{suf}{variant}"
                titlebutton(os.path.join(assets, base + ".png"), kind, state, 1)
                titlebutton(os.path.join(assets, base + "@2.png"), kind, state, 2)


GTK_OVERRIDES = f"""
/* ===================== Mint Vision overrides ===================== */
@define-color retro_teal {TEAL};
@define-color retro_gold {GOLD};
@define-color retro_green {GREEN};
@define-color retro_pink {PINK};
@define-color retro_blue {BLUE};

/* window frames and header bars: ink-dark, teal horizon line, gold mono title */
headerbar, .titlebar:not(headerbar) {{
  background-color: #0b0820;
  background-image: none;
  border-color: alpha(@retro_teal, 0.55);
  box-shadow: inset 0 -1px alpha(@retro_teal, 0.18);
  color: #d0caf5;
}}
headerbar:backdrop, .titlebar:not(headerbar):backdrop {{
  background-color: #120e2c;
  border-color: alpha(@retro_teal, 0.22);
  box-shadow: none;
}}
headerbar .title, .titlebar .title, .titlebar.default-decoration .title {{
  font-family: "Mint Vision Mono", "DejaVu Sans Mono";
  font-weight: bold;
  letter-spacing: 1px;
  color: @retro_gold;
}}
headerbar .title:backdrop, .titlebar .title:backdrop {{ color: alpha(@retro_gold, 0.5); }}
headerbar .subtitle, .titlebar .subtitle {{ color: alpha(@retro_teal, 0.8); }}
.titlebar.default-decoration {{ min-height: 30px; }}

/* focus: a thin teal glow instead of a dotted outline */
entry:focus, spinbutton:focus:not(.vertical), textview:focus {{
  border-color: @retro_teal;
  box-shadow: 0 0 0 1px alpha(@retro_teal, 0.35);
}}
button:focus {{ outline-color: alpha(@retro_teal, 0.6); }}

/* buttons: hover lights the edge teal */
button:hover:not(.titlebutton):not(.flat) {{ border-color: alpha(@retro_teal, 0.7); }}
button.suggested-action {{ background-color: #1f8f74; border-color: @retro_teal; color: #f5f3ff; }}
button.suggested-action:hover {{ background-color: #26a888; }}
button.destructive-action {{ background-color: #a3283f; border-color: @retro_pink; color: #ffffff; }}

/* switches, checks, progress: neon */
switch:checked {{ background-color: #1f8f74; border-color: @retro_teal; }}
progressbar progress, scale highlight, levelbar block.filled {{ background-color: @retro_teal; border-color: @retro_teal; }}
scale slider:hover {{ box-shadow: 0 0 4px alpha(@retro_teal, 0.8); }}

/* selection: C64 blue */
*:selected, .view:selected, treeview.view:selected, row:selected, iconview:selected,
textview text selection, entry selection, flowbox flowboxchild:selected {{
  background-color: #4b3aa8;
  color: #ffffff;
}}

/* menus and popovers: night glass with a teal edge */
menu, .menu, .context-menu, popover, popover.background {{
  border: 1px solid alpha(@retro_teal, 0.45);
}}
menu menuitem:hover, .menu menuitem:hover, popover modelbutton:hover {{
  background-color: #2c2361;
  box-shadow: inset 3px 0 @retro_green;
  color: #ffffff;
}}

/* sidebars and notebooks */
.sidebar, stacksidebar, placessidebar {{ background-color: #120e2c; }}
notebook > header tab:checked {{ box-shadow: inset 0 -2px @retro_teal; }}
notebook > header tab:checked label {{ color: @retro_gold; }}

/* scrollbars: thin teal sliders */
scrollbar slider {{ background-color: alpha(#a69ee0, 0.45); }}
scrollbar slider:hover {{ background-color: alpha(@retro_teal, 0.7); }}

/* links and tooltips */
*:link, button:link {{ color: @retro_teal; }}
tooltip, tooltip.background {{
  background-color: rgba(11, 8, 32, 0.95);
  border: 1px solid alpha(@retro_teal, 0.5);
  color: #ebe7ff;
}}
"""

CINNAMON_OVERRIDES = f"""
/* ===================== Mint Vision overrides ===================== */
/* panel: translucent night glass with a teal horizon line */
.panel-top, .panel-bottom, .panel-left, .panel-right {{
  background-color: rgba(11, 8, 32, 0.78);
  background-gradient-direction: none;
  background-image: none;
}}
.panel-top {{ border-bottom: 1px solid rgba(51, 242, 191, 0.55); box-shadow: 0 1px 6px rgba(51, 242, 191, 0.18); }}
.panel-bottom {{ border-top: 1px solid rgba(51, 242, 191, 0.55); }}
#panel {{ font-family: "Mint Vision Mono", "DejaVu Sans Mono"; }}

/* menus and popups */
.menu, .popup-combo-menu {{
  background-color: rgba(14, 10, 36, 0.94);
  border: 1px solid rgba(51, 242, 191, 0.5);
  color: #ebe7ff;
}}
.popup-menu-boxpointer {{
  -arrow-background-color: rgba(14, 10, 36, 0.94);
  -arrow-border-color: rgba(51, 242, 191, 0.5);
}}
.popup-sub-menu, .popup-menu .popup-sub-menu {{ background-color: rgba(29, 23, 64, 0.9); }}
.popup-menu-item:active, .popup-menu .popup-menu-item:active {{
  background-color: rgba(64, 49, 141, 0.95);
  box-shadow: inset 3px 0 0 0 {GREEN};
  color: #ffffff;
  border-color: transparent;
}}
.popup-menu-item:checked {{ color: {GOLD}; }}

/* app menu */
.menu-favorites-box, .menu-places-box, .menu-applications-outer-box, .menu-categories-box {{ color: #ebe7ff; }}
.menu-category-button-selected, .menu-category-button:hover {{
  background-color: rgba(64, 49, 141, 0.95);
  box-shadow: inset 3px 0 0 0 {GREEN};
  color: #ffffff;
}}
.menu-application-button-selected {{
  background-color: rgba(64, 49, 141, 0.95);
  box-shadow: inset 3px 0 0 0 {GREEN};
}}
.menu-search-box, #menu-search-entry {{
  background-color: rgba(5, 3, 26, 0.9);
  border: 1px solid rgba(51, 242, 191, 0.45);
  color: #ffffff;
  caret-color: {TEAL};
  font-family: "DejaVu Sans Mono";
}}
#menu-search-entry:focus {{ border-color: {TEAL}; }}
.menu-selected-app-title {{ color: {GOLD}; font-family: "Mint Vision Mono", "DejaVu Sans Mono"; }}
.menu-selected-app-description {{ color: #a69ee0; }}

/* notifications */
#notification {{
  background-color: rgba(14, 10, 36, 0.94);
  border: 1px solid rgba(51, 242, 191, 0.5);
  color: #ebe7ff;
}}
#notification .notification-header, .notification-title, #notification-title {{ color: {GOLD}; }}

/* Alt-Tab and workspace switcher */
.switcher-list, .workspace-switcher-group {{
  background-color: rgba(14, 10, 36, 0.92);
  border: 1px solid rgba(51, 242, 191, 0.5);
  color: #ebe7ff;
}}
.switcher-list .item-box:selected, .switcher-list .item-box:outlined {{
  background-color: rgba(64, 49, 141, 0.9);
  border: 1px solid {TEAL};
}}
.switcher-list .item-box:selected StLabel {{ color: {GOLD}; }}

/* window list in the panel: active window gets a gold underline */
.window-list-item-box:active, .window-list-item-box:checked, .window-list-item-box:focus {{
  border-color: {GOLD};
  color: #ffffff;
}}
.window-list-item-box:hover {{ color: {TEAL}; }}

/* calendar */
.calendar-today, .calendar-day-base.calendar-today {{
  background-color: rgba(64, 49, 141, 0.95);
  border: 1px solid {TEAL};
  color: #ffffff;
}}
.calendar-month-label, .calendar-today-day-label {{ color: {GOLD}; font-family: "Mint Vision Mono", "DejaVu Sans Mono"; }}
.calendar-today-date-label {{ color: {TEAL}; }}

/* tooltips and on-screen displays */
.tooltip, #Tooltip {{
  background-color: rgba(11, 8, 32, 0.95);
  border: 1px solid rgba(51, 242, 191, 0.5);
  color: #ebe7ff;
}}
.osd-window, .info-osd {{
  background-color: rgba(14, 10, 36, 0.9);
  border: 1px solid rgba(51, 242, 191, 0.5);
  color: #ebe7ff;
}}
.osd-window .level-bar {{ background-color: {TEAL}; }}

/* dialogs (log out, run) */
.modal-dialog {{
  background-color: rgba(14, 10, 36, 0.95);
  border: 1px solid rgba(51, 242, 191, 0.55);
  color: #ebe7ff;
}}
.modal-dialog-button:hover, .modal-dialog-button:focus {{ border-color: {TEAL}; color: #ffffff; }}
"""


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    # gtk-3.0
    shutil.copytree(os.path.join(SRC, "gtk-3.0"), os.path.join(OUT, "gtk-3.0"))
    for name in ("gtk.css", "gtk-dark.css"):
        p = os.path.join(OUT, "gtk-3.0", name)
        css = open(p).read()
        open(p, "w").write(remap_css(css) + GTK_OVERRIDES)
    make_buttons(os.path.join(OUT, "gtk-3.0", "assets"))

    # gtk-2.0: reuse Mint's
    os.symlink(os.path.join(SRC, "gtk-2.0"), os.path.join(OUT, "gtk-2.0"))

    # cinnamon
    shutil.copytree(os.path.join(SRC, "cinnamon"), os.path.join(OUT, "cinnamon"))
    p = os.path.join(OUT, "cinnamon", "cinnamon.css")
    css = open(p).read()
    open(p, "w").write(remap_css(css) + CINNAMON_OVERRIDES)

    open(os.path.join(OUT, "index.theme"), "w").write(
        "[Desktop Entry]\nType=X-GNOME-Metatheme\nName=Mint-Vision\n"
        "Comment=Retro-futurist night purple with neon teal and gold\nEncoding=UTF-8\n\n"
        "[X-GNOME-Metatheme]\nGtkTheme=Mint-Vision\nMetacityTheme=Mint-Vision\n"
        "IconTheme=Mint-Vision\nCursorTheme=Mint-Vision-Cursor\nButtonLayout=:minimize,maximize,close\n")
    print("built", OUT)


if __name__ == "__main__":
    main()
