"""Mint-Vision, the rest: devices, status, session actions and emblems in full colour,
and the one-colour "symbolic" icons GTK uses in file dialogs, menus and the panel
(places and drives). Original drawings in the same neon wireframe style as
make_icons.py, which imports this.

Symbolic icons are SVG made only of filled shapes: GTK recolours them by setting
the fill of every path, so a line is drawn as its outline (a capsule), never as a
stroke."""
import math

GOLD = (1.0, 0.85, 0.40)
GOLD_HI = (1.0, 0.95, 0.75)
TEAL = (0.30, 0.95, 0.80)
GREEN = (0.30, 1.0, 0.35)
CORAL = (1.0, 0.50, 0.40)
LAV = (0.78, 0.72, 1.0)
FILL = (0.07, 0.04, 0.18, 0.88)
FILL2 = (0.12, 0.06, 0.30, 0.92)


def glow(cr, rgb, w, alpha=1.0, halo=True):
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


class P:
    """A drawing at size n: coordinates are fractions of the icon."""

    def __init__(self, cr, n):
        self.cr, self.n = cr, n
        self.small = n <= 24
        self.w = max(1.0, n / 34) * (1.3 if self.small else 1)

    def xy(self, x, y):
        return x * self.n, y * self.n

    def poly(self, pts, close=True):
        self.cr.new_path()
        self.cr.move_to(*self.xy(*pts[0]))
        for p in pts[1:]:
            self.cr.line_to(*self.xy(*p))
        if close:
            self.cr.close_path()

    def rect(self, x0, y0, x1, y1, r=0):
        if not r:
            return self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        cr, n = self.cr, self.n
        cr.new_path()
        cr.arc((x1 - r) * n, (y0 + r) * n, r * n, -math.pi / 2, 0)
        cr.arc((x1 - r) * n, (y1 - r) * n, r * n, 0, math.pi / 2)
        cr.arc((x0 + r) * n, (y1 - r) * n, r * n, math.pi / 2, math.pi)
        cr.arc((x0 + r) * n, (y0 + r) * n, r * n, math.pi, 1.5 * math.pi)
        cr.close_path()

    def circle(self, x, y, r):
        self.cr.new_path()
        self.cr.arc(x * self.n, y * self.n, r * self.n, 0, 2 * math.pi)

    def arc(self, x, y, r, a0, a1):
        self.cr.new_path()
        self.cr.arc(x * self.n, y * self.n, r * self.n, math.radians(a0), math.radians(a1))

    def lines(self, *segs):
        self.cr.new_path()
        for s in segs:
            self.cr.move_to(*self.xy(*s[0]))
            for p in s[1:]:
                self.cr.line_to(*self.xy(*p))

    def body(self, rgb=GOLD, fill=FILL, k=1.0):
        """fill the current path dark, outline it in neon"""
        self.cr.set_source_rgba(*fill)
        self.cr.fill_preserve()
        glow(self.cr, rgb, self.w * k, 1, halo=not self.small)

    def line(self, rgb=TEAL, k=.8, alpha=.9, halo=False):
        glow(self.cr, rgb, self.w * k, alpha, halo=halo and not self.small)

    def dot(self, x, y, r, rgb=GREEN):
        self.circle(x, y, r)
        self.cr.set_source_rgba(*rgb, 1)
        self.cr.fill()

    def detail(self):
        return not self.small


# ---- devices ----------------------------------------------------------------------

def slab(p, x0, y0, x1, y1, d=.08):
    """a box seen from a little above: front, top and side, in wireframe"""
    p.poly([(x0, y0), (x0 + d, y0 - d), (x1 + d, y0 - d), (x1, y0)])
    p.body(GOLD, FILL2, .8)
    p.poly([(x1, y0), (x1 + d, y0 - d), (x1 + d, y1 - d), (x1, y1)])
    p.body(GOLD, FILL, .8)
    p.rect(x0, y0, x1, y1)
    p.body(GOLD)


def harddisk(cr, n):
    p = P(cr, n)
    slab(p, .1, .42, .82, .82, .1)
    if p.detail():
        cr.save()
        cr.translate(*p.xy(.51, .37))
        cr.scale(1, .32)
        cr.translate(*p.xy(-.51, -.37))
        p.circle(.51, .37, .27)
        p.line(TEAL, .9)
        p.circle(.51, .37, .06)
        p.line(TEAL, .9)
        cr.restore()
        p.lines([(.18, .7), (.56, .7)])
        p.line(TEAL, .7, .7)
    p.dot(.72, .7 if p.detail() else .62, .045)


def optical_drive(cr, n):
    p = P(cr, n)
    slab(p, .08, .36, .82, .7, .1)
    p.lines([(.16, .5), (.74, .5)])
    p.line(TEAL, .8)
    if p.detail():
        p.poly([(.36, .64), (.45, .56), (.54, .64)])
        p.line(GREEN, .8)
        p.lines([(.36, .67), (.54, .67)])
        p.line(GREEN, .8)
    p.dot(.72, .61, .035)


def usb_stick(cr, n):
    p = P(cr, n)
    p.rect(.37, .06, .63, .3)
    p.body(TEAL, FILL2, .8)
    if p.detail():
        p.rect(.42, .13, .47, .19)
        p.line(TEAL, .7)
        p.rect(.53, .13, .58, .19)
        p.line(TEAL, .7)
    p.rect(.27, .3, .73, .92, .08)
    p.body(GOLD)
    if p.detail():                       # the trident
        p.lines([(.5, .44), (.5, .82)], [(.5, .52), (.39, .6), (.39, .66)], [(.5, .58), (.61, .64), (.61, .7)])
        p.line(TEAL, .8)
        p.dot(.5, .44, .035, TEAL)
        p.dot(.39, .68, .03, TEAL)
        p.rect(.585, .7, .635, .75)
        p.line(TEAL, .7)
        p.dot(.5, .84, .04, TEAL)
    else:
        p.dot(.5, .62, .07, TEAL)


def sd_card(cr, n):
    p = P(cr, n)
    p.poly([(.24, .08), (.62, .08), (.78, .24), (.78, .92), (.24, .92)])
    p.body(GOLD)
    if p.detail():
        p.lines(*[[(x, .14), (x, .3)] for x in (.33, .42, .51, .6)])
        p.line(TEAL, .9)
        p.rect(.32, .5, .7, .82)
        p.line(TEAL, .7, .7)
    else:
        p.lines([(.36, .2), (.36, .36)], [(.52, .2), (.52, .36)])
        p.line(TEAL, .9)


def disc(cr, n):
    p = P(cr, n)
    p.circle(.5, .5, .43)
    p.body(GOLD)
    if p.detail():
        p.arc(.5, .5, .33, 200, 250)
        p.line(GOLD_HI, .8, .7)
        p.arc(.5, .5, .25, 20, 70)
        p.line(TEAL, .8, .8)
    p.circle(.5, .5, .13)
    p.line(TEAL, .9, 1)
    p.dot(.5, .5, .04, TEAL)


def floppy(cr, n):
    p = P(cr, n)
    p.poly([(.1, .1), (.78, .1), (.9, .22), (.9, .9), (.1, .9)])
    p.body(GOLD)
    p.rect(.28, .1, .66, .36)
    p.line(TEAL, .8)
    if p.detail():
        p.rect(.52, .15, .6, .31)
        p.line(TEAL, .7)
        p.rect(.22, .52, .78, .9)
        p.line(LAV, .7, .8)
        p.lines([(.3, .64), (.7, .64)], [(.3, .76), (.62, .76)])
        p.line(LAV, .6, .6)


def monitor(p, x0, y0, x1, y1):
    p.rect(x0, y0, x1, y1, .03)
    p.body(GOLD)
    m = .05
    p.rect(x0 + m, y0 + m, x1 - m, y1 - m)
    p.body(TEAL, (0.02, 0.10, 0.14, 0.9), .6)
    if p.detail():
        rows = 4
        for i in range(rows):
            y = y0 + m + (y1 - y0 - 2 * m) * (i + 1) / (rows + 1)
            p.lines([(x0 + m * 1.8, y), (x0 + m * 1.8 + (x1 - x0 - 3.6 * m) * (.9, .6, .75, .4)[i], y)])
            p.line(TEAL, .5, .6)
    cx = (x0 + x1) / 2
    p.lines([(cx, y1), (cx, y1 + .1)], [(cx - .14, y1 + .12), (cx + .14, y1 + .12)])
    p.line(GOLD, 1, 1)


def computer(cr, n):
    p = P(cr, n)
    monitor(p, .06, .16, .7, .64)
    p.rect(.76, .22, .95, .88, .02)
    p.body(GOLD)
    if p.detail():
        p.lines([(.8, .34), (.91, .34)], [(.8, .42), (.91, .42)])
        p.line(TEAL, .6)
    p.dot(.855, .76, .03)


def display(cr, n):
    p = P(cr, n)
    monitor(p, .08, .14, .92, .7)


def server(cr, n):
    p = P(cr, n)
    for i in range(3):
        y = .12 + i * .27
        p.rect(.16, y, .84, y + .22, .03)
        p.body(GOLD)
        if p.detail():
            p.lines([(.24, y + .11), (.56, y + .11)])
            p.line(TEAL, .7, .7)
        p.dot(.74, y + .11, .035)


def workgroup(cr, n):
    p = P(cr, n)
    pts = [(.5, .2), (.18, .76), (.82, .76)]
    p.lines([pts[0], pts[1]], [pts[1], pts[2]], [pts[2], pts[0]])
    p.line(TEAL, 1, .9, True)
    for (x, y) in pts:
        p.rect(x - .13, y - .1, x + .13, y + .08, .02)
        p.body(GOLD, FILL2, .9)
        if p.detail():
            p.lines([(x - .06, y + .14), (x + .06, y + .14)])
            p.line(GOLD, .8)


def wired(cr, n):
    p = P(cr, n)
    p.rect(.24, .3, .76, .78, .04)
    p.body(GOLD)
    p.poly([(.34, .44), (.66, .44), (.66, .64), (.58, .64), (.58, .7), (.42, .7), (.42, .64), (.34, .64)])
    p.line(TEAL, .9)
    p.lines([(.5, .3), (.5, .08)])
    p.line(GOLD, 1.1, 1, True)


def wireless(cr, n, off=False):
    p = P(cr, n)
    c = (.5, .8)
    for r, a in ((.62, 1), (.43, 1), (.24, 1)):
        p.arc(*c, r, 225, 315)
        p.line(LAV if off else TEAL, 1.5 if p.small else 1.3, .45 if off else a, True)
    p.dot(*c, .07, LAV if off else TEAL)
    if off:
        p.lines([(.2, .2), (.8, .8)])
        p.line(CORAL, 1.4, 1, True)


def printer(cr, n):
    p = P(cr, n)
    p.rect(.28, .08, .72, .36)
    p.body(LAV, FILL2, .8)
    p.rect(.1, .32, .9, .72, .04)
    p.body(GOLD)
    p.rect(.26, .6, .74, .92)
    p.body(LAV, FILL2, .8)
    if p.detail():
        p.lines([(.34, .72), (.66, .72)], [(.34, .8), (.58, .8)])
        p.line(LAV, .6, .7)
    p.dot(.78, .45, .035)


def camera(cr, n):
    p = P(cr, n)
    p.poly([(.34, .3), (.4, .18), (.6, .18), (.66, .3)])
    p.body(GOLD, FILL2, .8)
    p.rect(.08, .3, .92, .8, .05)
    p.body(GOLD)
    p.circle(.5, .55, .19)
    p.body(TEAL, FILL2, .9)
    if p.detail():
        p.circle(.5, .55, .1)
        p.line(TEAL, .7)
    p.dot(.8, .4, .03, CORAL)


def phone(cr, n):
    p = P(cr, n)
    p.rect(.27, .06, .73, .94, .07)
    p.body(GOLD)
    p.rect(.32, .16, .68, .8)
    p.body(TEAL, (0.02, 0.10, 0.14, 0.9), .6)
    p.dot(.5, .87, .03, GOLD)


def mouse(cr, n):
    p = P(cr, n)
    p.rect(.27, .1, .73, .9, .22)
    p.body(GOLD)
    p.lines([(.27, .42), (.73, .42)], [(.5, .1), (.5, .42)])
    p.line(TEAL, .8)
    p.rect(.47, .2, .53, .32, .03)
    p.line(GREEN, .8)


def keyboard(cr, n):
    p = P(cr, n)
    p.rect(.05, .26, .95, .76, .04)
    p.body(GOLD)
    if p.detail():
        for r, (y, k) in enumerate(((.36, 8), (.48, 7))):
            for i in range(k):
                x = .13 + i * .1 + r * .05
                p.rect(x, y, x + .06, y + .07)
                p.line(TEAL, .6, .8)
    p.lines([(.28, .64), (.72, .64)])
    p.line(TEAL, .9)


def gamepad(cr, n):
    p = P(cr, n)
    cr.new_path()
    cr.move_to(*p.xy(.22, .3))
    cr.line_to(*p.xy(.78, .3))
    cr.curve_to(*p.xy(.98, .3), *p.xy(1.0, .86), *p.xy(.84, .84))
    cr.line_to(*p.xy(.68, .66))
    cr.line_to(*p.xy(.32, .66))
    cr.line_to(*p.xy(.16, .84))
    cr.curve_to(*p.xy(.0, .86), *p.xy(.02, .3), *p.xy(.22, .3))
    cr.close_path()
    p.body(GOLD)
    p.lines([(.18, .48), (.34, .48)], [(.26, .4), (.26, .56)])
    p.line(TEAL, 1)
    p.dot(.7, .42, .035, CORAL)
    p.dot(.78, .52, .035, GREEN)


def headphones(cr, n):
    p = P(cr, n)
    p.arc(.5, .56, .36, 180, 360)
    p.line(GOLD, 1.3, 1, True)
    for x in (.1, .74):
        p.rect(x, .52, x + .16, .86, .04)
        p.body(TEAL, FILL2, .9)


def speaker(cr, n):
    p = P(cr, n)
    p.rect(.22, .06, .78, .94, .04)
    p.body(GOLD)
    p.circle(.5, .27, .1)
    p.line(TEAL, .8)
    p.circle(.5, .64, .19)
    p.body(TEAL, FILL2, .8)
    p.dot(.5, .64, .05, TEAL)


def microphone(cr, n):
    p = P(cr, n)
    p.rect(.37, .06, .63, .58, .13)
    p.body(GOLD)
    if p.detail():
        p.lines([(.4, .24), (.6, .24)], [(.4, .34), (.6, .34)], [(.4, .44), (.6, .44)])
        p.line(TEAL, .6, .7)
    p.arc(.5, .42, .26, 0, 180)
    p.line(TEAL, 1)
    p.lines([(.5, .68), (.5, .86)], [(.34, .88), (.66, .88)])
    p.line(GOLD, 1)


# ---- status, session and emblems -----------------------------------------------------

def mark(p, kind, cx, cy, s, rgb):
    """a sign drawn in lines: i ! ? x check"""
    h = s / 2
    k = 1.6 if p.small else 1.4
    if kind == "i":
        p.lines([(cx, cy - h * .1), (cx, cy + h * .75)])
        p.line(rgb, k, 1)
        p.dot(cx, cy - h * .55, h * .14, rgb)
    elif kind == "!":
        p.lines([(cx, cy - h * .8), (cx, cy + h * .25)])
        p.line(rgb, k, 1)
        p.dot(cx, cy + h * .7, h * .14, rgb)
    elif kind == "?":
        p.cr.new_path()
        p.cr.arc(cx * p.n, (cy - h * .35) * p.n, h * .42 * p.n, math.pi * 1.05, math.pi * 2.35)
        p.cr.line_to(cx * p.n, (cy + h * .3) * p.n)
        p.line(rgb, k, 1)
        p.dot(cx, cy + h * .72, h * .13, rgb)
    elif kind == "x":
        p.lines([(cx - h * .55, cy - h * .55), (cx + h * .55, cy + h * .55)], [(cx + h * .55, cy - h * .55), (cx - h * .55, cy + h * .55)])
        p.line(rgb, k, 1)
    elif kind == "check":
        p.lines([(cx - h * .6, cy), (cx - h * .15, cy + h * .45), (cx + h * .65, cy - h * .5)])
        p.line(rgb, k, 1)


def badge(kind, rgb, shape="circle"):
    def draw(cr, n):
        p = P(cr, n)
        if shape == "triangle":
            p.poly([(.5, .08), (.94, .88), (.06, .88)])
            p.body(rgb, FILL, 1.1)
            mark(p, kind, .5, .6, .44, rgb)
        else:
            p.circle(.5, .5, .42)
            p.body(rgb, FILL, 1.1)
            mark(p, kind, .5, .5, .52, rgb)
    return draw


def image_missing(cr, n):
    p = P(cr, n)
    p.rect(.1, .16, .9, .84, .03)
    p.body(GOLD)
    p.poly([(.18, .74), (.38, .5), (.52, .64), (.62, .56), (.82, .74)])
    p.line(GOLD, .8, .6)
    mark(p, "x", .64, .38, .26, CORAL)


def power(cr, n):
    p = P(cr, n)
    p.arc(.5, .54, .34, -60, 240)
    p.line(CORAL, 1.5 if p.small else 1.4, 1, True)
    p.lines([(.5, .1), (.5, .48)])
    p.line(CORAL, 1.5 if p.small else 1.4, 1, True)


def reboot(cr, n):
    p = P(cr, n)
    p.arc(.5, .52, .34, -40, 260)
    p.line(TEAL, 1.5 if p.small else 1.4, 1, True)
    a = math.radians(-40)
    x, y = .5 + .34 * math.cos(a), .52 + .34 * math.sin(a)
    p.poly([(x - .16, y - .04), (x + .06, y - .14), (x + .05, y + .1)])
    p.cr.set_source_rgba(*TEAL, 1)
    p.cr.fill()


def log_out(cr, n):
    p = P(cr, n)
    p.lines([(.56, .3), (.56, .1), (.12, .1), (.12, .9), (.56, .9), (.56, .7)])
    p.line(GOLD, 1.2, 1, True)
    p.lines([(.34, .5), (.9, .5)], [(.74, .34), (.9, .5), (.74, .66)])
    p.line(TEAL, 1.3, 1, True)


def padlock(cr, n):
    p = P(cr, n)
    p.arc(.5, .34, .2, 180, 360)
    p.cr.line_to(*p.xy(.7, .46))
    p.cr.move_to(*p.xy(.3, .34))
    p.cr.line_to(*p.xy(.3, .46))
    p.line(GOLD, 1.3, 1, True)
    p.rect(.18, .46, .82, .9, .04)
    p.body(GOLD)
    p.dot(.5, .63, .06, TEAL)
    p.lines([(.5, .66), (.5, .78)])
    p.line(TEAL, 1.2)


def moon(cr, n, z=False):
    """a crescent: the big circle's arc outside the small one, back along the small one"""
    p = P(cr, n)
    (x1, y1, r1), (x2, y2, r2) = (.46, .56, .36), (.66, .38, .3)
    d = math.hypot(x2 - x1, y2 - y1)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(r1 * r1 - a * a)
    mx, my = x1 + a * (x2 - x1) / d, y1 + a * (y2 - y1) / d
    pa = (mx + h * (y2 - y1) / d, my - h * (x2 - x1) / d)
    pb = (mx - h * (y2 - y1) / d, my + h * (x2 - x1) / d)
    ang = lambda c, q: math.atan2(q[1] - c[1], q[0] - c[0])
    cr.new_path()
    cr.arc(x1 * n, y1 * n, r1 * n, ang((x1, y1), pb), ang((x1, y1), pa) + 2 * math.pi * (ang((x1, y1), pa) < ang((x1, y1), pb)))
    cr.arc_negative(x2 * n, y2 * n, r2 * n, ang((x2, y2), pa), ang((x2, y2), pb))
    cr.close_path()
    p.body(LAV)
    if z:
        p.lines([(.7, .08), (.9, .08), (.7, .26), (.9, .26)])
        p.line(TEAL, 1, 1)


def stop(cr, n):
    p = P(cr, n)
    p.poly([(.5 + .42 * math.cos(math.radians(22.5 + 45 * i)), .5 + .42 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)])
    p.body(CORAL, FILL, 1.1)
    p.lines([(.3, .5), (.7, .5)])
    p.line(CORAL, 1.6, 1)


def emblem_round(inner):
    def draw(cr, n):
        p = P(cr, n)
        p.circle(.5, .5, .42)
        p.body(LAV, FILL, .9)
        inner(p)
    return draw


def em_link(p):
    p.cr.new_path()
    p.cr.arc(*p.xy(.62, .62), .26 * p.n, math.pi, math.pi * 1.5)
    p.cr.line_to(*p.xy(.72, .36))
    p.line(TEAL, 1.5, 1)
    p.poly([(.66, .24), (.8, .36), (.66, .48)])
    p.cr.set_source_rgba(*TEAL, 1)
    p.cr.fill()


def em_readonly(p):
    p.poly([(.32, .72), (.36, .6), (.64, .32), (.72, .4), (.44, .68)])
    p.line(GOLD, 1.1, 1)
    p.lines([(.24, .24), (.76, .76)])
    p.line(CORAL, 1.4, 1)


def em_unreadable(p):
    p.lines([(.3, .5), (.7, .5)])
    p.line(CORAL, 2, 1)


def em_check(p):
    mark(p, "check", .5, .52, .5, GREEN)


def em_star(p):
    p.poly([(.5 + (.3 if i % 2 == 0 else .13) * math.cos(-math.pi / 2 + i * math.pi / 5),
             .52 + (.3 if i % 2 == 0 else .13) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)])
    p.cr.set_source_rgba(*GOLD, 1)
    p.cr.fill()


def em_shared(p):
    pts = [(.32, .5), (.68, .3), (.68, .7)]
    p.lines([pts[0], pts[1]], [pts[0], pts[2]])
    p.line(TEAL, 1)
    for x, y in pts:
        p.dot(x, y, .07, TEAL)


def em_important(p):
    mark(p, "!", .5, .5, .5, CORAL)


def em_sync(p):
    p.arc(.5, .5, .22, 200, 340)
    p.line(TEAL, 1.2)
    p.arc(.5, .5, .22, 20, 160)
    p.line(TEAL, 1.2)
    p.poly([(.66, .38), (.78, .48), (.62, .5)])
    p.cr.set_source_rgba(*TEAL, 1)
    p.cr.fill()
    p.poly([(.34, .62), (.22, .52), (.38, .5)])
    p.cr.fill()


# ---- names --------------------------------------------------------------------------
# (context, names, draw): the first name gets the picture, the rest link to it

COLOUR = [
    ("devices", ["drive-harddisk", "gnome-dev-harddisk", "gtk-harddisk", "harddrive", "hdd_unmount", "drive-harddisk-system",
                 "drive-harddisk-solidstate", "drive-harddisk-ieee1394", "gnome-dev-harddisk-1394", "drive-multidisk", "yast_HD"], harddisk),
    ("devices", ["drive-removable-media", "drive-removable-media-usb", "drive-harddisk-usb", "gnome-dev-harddisk-usb",
                 "media-removable", "drive-removable-media-usb-pendrive", "media-flash-memory-stick"], usb_stick),
    ("devices", ["media-flash", "media-flash-sd-mmc", "media-flash-smart-media", "media-flash-cf"], sd_card),
    ("devices", ["drive-optical", "drive-cdrom", "gnome-dev-cdrom", "gnome-dev-dvd"], optical_drive),
    ("devices", ["media-optical", "media-cdrom", "media-cdr", "media-cdrw", "media-dvd", "media-dvdrw", "media-optical-cd",
                 "media-optical-cd-audio", "media-cdrom-audio", "media-optical-dvd", "media-optical-bd", "media-optical-video",
                 "media-optical-cd-video", "media-optical-dvd-video", "media-optical-copy", "media-optical-recordable",
                 "media-optical-blu-ray", "gnome-dev-disc-cdr", "gnome-dev-disc-dvdr"], disc),
    ("devices", ["media-floppy", "gnome-dev-floppy"], floppy),
    ("devices", ["computer", "gnome-dev-computer", "computer-desktop", "user-desktop-computer"], computer),
    ("devices", ["video-display", "display", "cs-screen", "xfce4-display", "gnome-dev-display"], display),
    ("devices", ["network-server", "gnome-fs-server", "gtk-network-server"], server),
    ("devices", ["network-workgroup", "gtk-network", "gnome-fs-network", "network", "folder-network"], workgroup),
    ("devices", ["network-wired", "gnome-dev-ethernet", "nm-device-wired", "notification-network-ethernet-connected",
                 "notification-network-wired"], wired),
    ("devices", ["network-wireless", "nm-device-wireless", "gnome-dev-wavelan", "notification-network-wireless",
                 "notification-wifi-enabled"], wireless),
    ("devices", ["printer", "printer1", "printer-remote", "cups", "printmgr", "stock_printers", "xfce-printer",
                 "yast_printer", "printer-network"], printer),
    ("devices", ["camera-photo", "camera", "camera_unmount", "gnome-dev-media-cf", "camera-web", "camera-video"], camera),
    ("devices", ["phone", "multimedia-player", "pda", "gnome-dev-ipod", "phone-apple-iphone"], phone),
    ("devices", ["input-mouse", "mouse", "gnome-dev-mouse-ball", "gnome-dev-mouse-optical", "xfce4-mouse", "yast_mouse",
                 "input-touchpad", "input-tablet"], mouse),
    ("devices", ["input-keyboard", "gnome-dev-keyboard"], keyboard),
    ("devices", ["input-gaming", "joystick"], gamepad),
    ("devices", ["audio-headphones", "audio-headset"], headphones),
    ("devices", ["audio-speakers", "audio-card", "gnome-dev-speakers"], speaker),
    ("devices", ["audio-input-microphone", "input-audio-microphone", "gnome-stock-mic", "stock_mic"], microphone),
    ("status", ["dialog-information", "dialog-info", "gtk-dialog-info", "info", "help-info", "messagebox_info",
                "stock_dialog-info"], badge("i", TEAL)),
    ("status", ["dialog-warning", "gtk-dialog-warning", "messagebox_warning", "stock_dialog-warning", "important"],
     badge("!", GOLD, "triangle")),
    ("status", ["dialog-error", "gtk-dialog-error", "error", "messagebox_critical", "stock_dialog-error", "aptdaemon-error",
                "network-error"], badge("x", CORAL)),
    ("status", ["dialog-question", "gtk-dialog-question", "stock_dialog-question", "help-faq"], badge("?", LAV)),
    ("status", ["image-missing", "gtk-missing-image", "image-x-missing"], image_missing),
    ("status", ["network-offline", "nm-no-connection", "notification-network-wireless-disconnected",
                "notification-network-ethernet-disconnected"], lambda cr, n: wireless(cr, n, True)),
    ("actions", ["system-shutdown", "xfsm-shutdown", "gnome-logout", "application-exit"], power),
    ("actions", ["system-reboot", "xfsm-reboot", "view-refresh"], reboot),
    ("actions", ["system-log-out", "xfsm-logout", "gnome-session-logout"], log_out),
    ("actions", ["system-lock-screen", "xfsm-lock", "changes-prevent"], padlock),
    ("actions", ["system-suspend", "gnome-session-suspend", "gnome-session-sleep", "gnome-panel-suspend", "xfsm-suspend"],
     lambda cr, n: moon(cr, n)),
    ("actions", ["system-hibernate", "system-suspend-hibernate", "gnome-session-hibernate", "gnome-panel-hibernate",
                 "xfsm-hibernate"], lambda cr, n: moon(cr, n, True)),
    ("actions", ["process-stop", "gtk-stop", "stop", "stock_stop", "gtk-cancel"], stop),
    ("emblems", ["emblem-symbolic-link"], emblem_round(em_link)),
    ("emblems", ["emblem-readonly", "emblem-noread", "emblem-nowrite"], emblem_round(em_readonly)),
    ("emblems", ["emblem-unreadable"], emblem_round(em_unreadable)),
    ("emblems", ["emblem-default", "emblem-ok"], emblem_round(em_check)),
    ("emblems", ["emblem-favorite", "emblem-favourite"], emblem_round(em_star)),
    ("emblems", ["emblem-shared"], emblem_round(em_shared)),
    ("emblems", ["emblem-important", "emblem-urgent"], emblem_round(em_important)),
    ("emblems", ["emblem-synchronizing"], emblem_round(em_sync)),
]


# ---- symbolic: one colour, 16 x 16, made only of filled shapes ------------------------

class S:
    """A symbolic icon. Lines become capsules, rings become even-odd paths."""

    def __init__(self, w=1.5):
        self.parts = []
        self.w = w

    def _f(self, v):
        return f"{v:.3f}".rstrip("0").rstrip(".")

    def seg(self, a, b, w=None):
        r = (w or self.w) / 2
        (x0, y0), (x1, y1) = a, b
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-6
        nx, ny = -dy / L * r, dx / L * r
        f = self._f
        self.parts.append(f'<path d="M{f(x0 + nx)} {f(y0 + ny)}L{f(x1 + nx)} {f(y1 + ny)}'
                          f'A{f(r)} {f(r)} 0 0 0 {f(x1 - nx)} {f(y1 - ny)}'
                          f'L{f(x0 - nx)} {f(y0 - ny)}A{f(r)} {f(r)} 0 0 0 {f(x0 + nx)} {f(y0 + ny)}Z"/>')

    def line(self, *pts, close=False, w=None):
        pts = list(pts) + ([pts[0]] if close else [])
        for a, b in zip(pts, pts[1:]):
            self.seg(a, b, w)

    def rect(self, x0, y0, x1, y1, w=None):
        self.line((x0, y0), (x1, y0), (x1, y1), (x0, y1), close=True, w=w)

    def arc(self, cx, cy, r, a0, a1, w=None, steps=None):
        steps = steps or max(4, int(abs(a1 - a0) / 15))
        pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
                cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]
        self.line(*pts, w=w)

    def ring(self, cx, cy, r, w=None):
        w = w or self.w
        ro, ri = r + w / 2, r - w / 2
        f = self._f
        self.parts.append(f'<path fill-rule="evenodd" d="M{f(cx - ro)} {f(cy)}A{f(ro)} {f(ro)} 0 1 0 {f(cx + ro)} {f(cy)}'
                          f'A{f(ro)} {f(ro)} 0 1 0 {f(cx - ro)} {f(cy)}Z'
                          f'M{f(cx - ri)} {f(cy)}A{f(ri)} {f(ri)} 0 1 0 {f(cx + ri)} {f(cy)}'
                          f'A{f(ri)} {f(ri)} 0 1 0 {f(cx - ri)} {f(cy)}Z"/>')

    def dot(self, cx, cy, r):
        self.parts.append(f'<circle cx="{self._f(cx)}" cy="{self._f(cy)}" r="{self._f(r)}"/>')

    def fill(self, *pts):
        self.parts.append('<path d="M' + "L".join(f"{self._f(x)} {self._f(y)}" for x, y in pts) + 'Z"/>')

    def svg(self):
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">\n'
                '<g fill="#bebebe">\n' + "\n".join(self.parts) + "\n</g>\n</svg>\n")


def s_folder(s, emblem=None, open_=False):
    s.line((1.25, 13.5), (1.25, 3.0), (2.0, 2.25), (5.75, 2.25), (6.75, 3.5), (13.25, 3.5), (13.25, 6.0))
    if open_:
        s.line((1.25, 13.5), (3.5, 7.0), (15.0, 7.0), (12.75, 13.5), close=True)
    else:
        s.line((1.25, 13.5), (1.25, 6.0), (14.75, 6.0), (14.75, 13.5), close=True)
        if emblem:
            emblem(s, 8.0, 9.75)


def e_doc(s, x, y):
    s.line((x - 2.5, y - 1.25), (x + 2.5, y - 1.25), w=1.0)
    s.line((x - 2.5, y + 1.25), (x + 1.0, y + 1.25), w=1.0)


def e_down(s, x, y):
    s.line((x, y - 2.25), (x, y + 1.25), w=1.25)
    s.line((x - 1.75, y - 0.25), (x, y + 1.5), (x + 1.75, y - 0.25), w=1.25)


def e_note(s, x, y):
    s.dot(x - 1.0, y + 1.25, 1.1)
    s.line((x - 0.1, y + 1.25), (x - 0.1, y - 2.0), (x + 1.75, y - 1.25), w=1.1)


def e_image(s, x, y):
    s.fill((x - 2.75, y + 2.0), (x - 0.75, y - 0.75), (x + 0.5, y + 0.75), (x + 1.25, y), (x + 2.75, y + 2.0))
    s.dot(x + 1.5, y - 1.5, 0.8)


def e_play(s, x, y):
    s.fill((x - 1.5, y - 2.0), (x + 2.25, y), (x - 1.5, y + 2.0))


def e_ruler(s, x, y):
    s.line((x - 2.25, y - 2.0), (x - 2.25, y + 2.0), (x + 2.25, y + 2.0), close=True, w=1.0)


def e_share(s, x, y):
    s.line((x + 1.75, y - 1.75), (x - 1.75, y), (x + 1.75, y + 1.75), w=1.0)
    for px, py in ((x + 1.75, y - 1.75), (x - 1.75, y), (x + 1.75, y + 1.75)):
        s.dot(px, py, 1.0)


def e_net(s, x, y):
    pts = [(x, y - 1.9), (x - 2.25, y + 1.75), (x + 2.25, y + 1.75)]
    s.line(*pts, close=True, w=1.0)
    for px, py in pts:
        s.dot(px, py, 1.0)


def e_clock(s, x, y):
    s.ring(x, y, 2.25, 1.0)
    s.line((x, y - 1.25), (x, y), (x + 1.0, y + 0.6), w=1.0)


def e_search(s, x, y):
    s.ring(x - 0.6, y - 0.6, 1.6, 1.0)
    s.line((x + 0.6, y + 0.6), (x + 2.25, y + 2.25), w=1.25)


def s_home(s):
    s.line((1.0, 8.0), (8.0, 1.75), (15.0, 8.0))
    s.line((3.0, 6.5), (3.0, 14.25), (13.0, 14.25), (13.0, 6.5))
    s.line((6.5, 14.25), (6.5, 10.0), (9.5, 10.0), (9.5, 14.25))


def s_desktop(s):
    s.rect(1.25, 2.25, 14.75, 11.25)
    s.line((8.0, 11.25), (8.0, 14.0))
    s.line((5.0, 14.25), (11.0, 14.25))


def s_star(s):
    pts = [(8 + (6.5 if i % 2 == 0 else 2.75) * math.cos(-math.pi / 2 + i * math.pi / 5),
            8.4 + (6.5 if i % 2 == 0 else 2.75) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
    s.line(*pts, close=True, w=1.25)


def s_trash(s, full=False):
    s.line((3.0, 4.25), (4.0, 14.5), (12.0, 14.5), (13.0, 4.25))
    s.line((1.5, 3.75), (14.5, 3.75))
    s.line((6.0, 3.5), (6.0, 1.5), (10.0, 1.5), (10.0, 3.5))
    if full:
        s.dot(6.25, 8.0, 1.25)
        s.dot(9.75, 9.25, 1.25)
        s.dot(7.75, 11.75, 1.25)
    else:
        s.line((6.5, 6.75), (6.75, 12.0), w=1.0)
        s.line((9.5, 6.75), (9.25, 12.0), w=1.0)


def s_computer(s):
    s.rect(1.0, 2.0, 11.0, 10.5)
    s.line((6.0, 10.5), (6.0, 13.0))
    s.line((3.5, 14.0), (8.5, 14.0))
    s.rect(12.75, 3.0, 15.0, 14.0, w=1.25)


def s_harddisk(s):
    s.rect(1.25, 6.0, 14.75, 13.25)
    s.line((2.75, 6.0), (4.25, 2.75), (11.75, 2.75), (13.25, 6.0))
    s.dot(11.75, 9.75, 1.1)
    s.line((3.75, 9.75), (8.5, 9.75), w=1.0)


def s_usb(s):
    s.rect(5.0, 1.0, 11.0, 5.0, w=1.25)
    s.line((3.75, 5.25), (12.25, 5.25), (12.25, 15.0), (3.75, 15.0), close=True)
    s.dot(6.75, 3.0, 0.75)
    s.dot(9.25, 3.0, 0.75)
    s.line((8.0, 8.0), (8.0, 12.0), w=1.0)
    s.dot(8.0, 12.5, 1.0)


def s_sd(s):
    s.line((3.0, 1.25), (10.0, 1.25), (13.0, 4.25), (13.0, 14.75), (3.0, 14.75), close=True)
    for x in (5.5, 7.75, 10.0):
        s.line((x, 3.0), (x, 5.5), w=1.0)


def s_disc(s):
    s.ring(8.0, 8.0, 6.25)
    s.ring(8.0, 8.0, 1.75, 1.25)


def s_optical_drive(s):
    s.rect(1.25, 5.0, 14.75, 12.5)
    s.line((2.75, 8.0), (13.25, 8.0), w=1.0)
    s.fill((5.5, 11.0), (8.0, 9.0), (10.5, 11.0))


def s_floppy(s):
    s.line((1.5, 1.5), (12.0, 1.5), (14.5, 4.0), (14.5, 14.5), (1.5, 14.5), close=True)
    s.rect(4.5, 1.5, 10.5, 5.5, w=1.25)
    s.rect(4.0, 9.0, 12.0, 14.5, w=1.25)


def s_server(s):
    for y in (1.5, 6.25, 11.0):
        s.rect(1.75, y, 14.25, y + 3.5, w=1.25)
        s.dot(11.5, y + 1.75, 0.9)


def s_workgroup(s):
    pts = [(8.0, 2.5), (2.5, 12.5), (13.5, 12.5)]
    s.line(*pts, close=True, w=1.0)
    for x, y in pts:
        s.fill((x - 2.25, y - 1.75), (x + 2.25, y - 1.75), (x + 2.25, y + 1.75), (x - 2.25, y + 1.75))


def s_wired(s):
    s.rect(3.0, 5.0, 13.0, 14.25)
    s.line((5.5, 8.0), (10.5, 8.0), (10.5, 11.0), (5.5, 11.0), close=True, w=1.0)
    s.line((8.0, 5.0), (8.0, 1.0))


def s_phone(s):
    s.rect(4.0, 1.0, 12.0, 15.0)
    s.line((4.0, 12.0), (12.0, 12.0), w=1.0)
    s.dot(8.0, 13.5, 0.75)


def s_camera(s):
    s.rect(1.25, 4.5, 14.75, 13.5)
    s.line((5.0, 4.5), (6.0, 2.5), (10.0, 2.5), (11.0, 4.5))
    s.ring(8.0, 9.0, 2.5)


def s_recent(s):
    s.ring(8.0, 8.0, 6.25)
    s.line((8.0, 4.0), (8.0, 8.0), (11.0, 10.0))


def s_display(s):
    s.rect(1.25, 2.25, 14.75, 11.25)
    s.line((8.0, 11.25), (8.0, 14.0))
    s.line((5.0, 14.25), (11.0, 14.25))
    s.line((3.5, 5.0), (9.5, 5.0), w=1.0)
    s.line((3.5, 7.5), (7.5, 7.5), w=1.0)


def symbolic_set():
    """[(names, S)]"""
    out = []

    def add(names, fn):
        s = S()
        fn(s)
        out.append((names, s))

    add(["folder-symbolic", "inode-directory-symbolic"], lambda s: s_folder(s))
    add(["folder-open-symbolic", "folder-drag-accept-symbolic"], lambda s: s_folder(s, open_=True))
    for names, em in ((["folder-documents-symbolic"], e_doc), (["folder-download-symbolic"], e_down),
                      (["folder-music-symbolic"], e_note), (["folder-pictures-symbolic"], e_image),
                      (["folder-videos-symbolic"], e_play), (["folder-templates-symbolic"], e_ruler),
                      (["folder-publicshare-symbolic"], e_share), (["folder-remote-symbolic"], e_net),
                      (["folder-recent-symbolic"], e_clock), (["folder-saved-search-symbolic"], e_search)):
        add(names, lambda s, em=em: s_folder(s, em))
    add(["user-home-symbolic", "go-home-symbolic"], s_home)
    add(["user-desktop-symbolic"], s_desktop)
    add(["user-bookmarks-symbolic", "starred-symbolic", "xapp-user-favorites-symbolic", "emblem-favorite-symbolic"], s_star)
    add(["user-trash-symbolic"], lambda s: s_trash(s))
    add(["user-trash-full-symbolic"], lambda s: s_trash(s, True))
    add(["computer-symbolic"], s_computer)
    add(["drive-harddisk-symbolic", "drive-harddisk-system-symbolic", "drive-harddisk-solidstate-symbolic",
         "drive-multidisk-symbolic"], s_harddisk)
    add(["drive-removable-media-symbolic", "drive-removable-media-usb-symbolic", "drive-harddisk-usb-symbolic",
         "media-removable-symbolic"], s_usb)
    add(["media-flash-symbolic"], s_sd)
    add(["media-optical-symbolic", "media-optical-cd-audio-symbolic", "media-optical-dvd-symbolic",
         "media-optical-bd-symbolic"], s_disc)
    add(["drive-optical-symbolic"], s_optical_drive)
    add(["media-floppy-symbolic"], s_floppy)
    add(["network-server-symbolic"], s_server)
    add(["network-workgroup-symbolic"], s_workgroup)
    add(["network-wired-symbolic"], s_wired)
    add(["phone-symbolic", "multimedia-player-symbolic"], s_phone)
    add(["camera-photo-symbolic"], s_camera)
    add(["document-open-recent-symbolic"], s_recent)
    add(["video-display-symbolic"], s_display)
    return out
