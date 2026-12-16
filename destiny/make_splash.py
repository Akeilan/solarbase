#!/usr/bin/env python3
"""Draws Solarpunk Destiny's boot splash (Plymouth): dawn on the forest river.
The sun rises behind the trees as the computer starts, the sky warms and its
light spreads on the water. Writes splash/ beside this file."""
import math, os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'splash')
FONT = os.path.join(HERE, '..', 'fonts', 'MintVisionMono-Bold.ttf')
W, H = 1920, 1080
WL = int(H * 0.56)                       # the waterline (the script uses 0.56 too)
GOLD = (255, 205, 110)
WATER = (14, 42, 52)
os.makedirs(OUT, exist_ok=True)
random.seed(7)

def grad(top, bottom, until):
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = min(1, y / until)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im
grad((8, 18, 30), (34, 58, 70), WL).save(os.path.join(OUT, 'sky-night.png'))
grad((26, 52, 70), (238, 178, 110), WL).save(os.path.join(OUT, 'sky-dawn.png'))

# the sun and its glow (the centre of the image is the sun's)
R, G = 130, 110
sun = Image.new('RGBA', (2 * (R + G),) * 2, (0, 0, 0, 0))
c = R + G
halo = Image.new('RGBA', sun.size, (0, 0, 0, 0))
ImageDraw.Draw(halo).ellipse([c - R - 40, c - R - 40, c + R + 40, c + R + 40], fill=(255, 190, 110, 150))
sun.alpha_composite(halo.filter(ImageFilter.GaussianBlur(50)))
ImageDraw.Draw(sun).ellipse([c - R, c - R, c + R, c + R], fill=(255, 216, 128, 255))
sun.save(os.path.join(OUT, 'sun.png'))

# the banks: trees in silhouette, two shades for depth, the water with their reflection
trees = Image.new('RGBA', (W, WL), (0, 0, 0, 0))
td = ImageDraw.Draw(trees)
def tree(x, base, h, r, col):
    td.rectangle([x - 6, base - h, x + 6, base], fill=col)
    for k in range(5):
        rx = r * random.uniform(0.6, 1.0); ox = random.uniform(-r * 0.6, r * 0.6); oy = random.uniform(-r * 0.4, r * 0.5)
        td.ellipse([x + ox - rx, base - h + oy - rx, x + ox + rx, base - h + oy + rx * 1.05], fill=col)
far, near = (30, 62, 58, 255), (12, 34, 30, 255)
for col, n, hmin, hmax, rmin, rmax in [(far, 34, 110, 230, 45, 80), (near, 30, 160, 380, 60, 120)]:
    for _ in range(n):
        side = random.random() < 0.5
        x = random.uniform(0, W * 0.36) if side else random.uniform(W * 0.64, W)
        edge = abs(x - W / 2) / (W / 2)                  # taller toward the edges
        tree(x, WL, (hmin + (hmax - hmin) * edge) * random.uniform(0.8, 1.1), random.uniform(rmin, rmax), col)
td.rectangle([0, WL - 14, W, WL], fill=far)            # the far bank's line
td.polygon([(0, WL - 14), (W * 0.30, WL - 26), (W * 0.42, WL - 14)], fill=far)
banks = Image.new('RGBA', (W, H), (0, 0, 0, 0))
banks.paste(trees, (0, 0), trees)
water = Image.new('RGBA', (W, H - WL), WATER + (255,))
ref = trees.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(4))
dark = Image.new('RGBA', ref.size, (8, 26, 28, 0)); dark.putalpha(ref.getchannel('A').point(lambda a: int(a * 0.8)))
water.alpha_composite(dark.crop((0, 0, W, H - WL)))
wd = ImageDraw.Draw(water)
for _ in range(160):                                     # small ripples
    y = random.uniform(10, H - WL); w = random.uniform(20, 120) * (0.4 + y / (H - WL)); x = random.uniform(0, W)
    wd.line([(x, y), (x + w, y)], fill=(60, 110, 120, 70), width=1)
banks.paste(water, (0, WL))
banks.save(os.path.join(OUT, 'banks.png'))

# the sun's path on the water, shimmering (frames); its top at the waterline
FR = 8
for f in range(FR):
    p = Image.new('RGBA', (360, H - WL), (0, 0, 0, 0)); pd = ImageDraw.Draw(p)
    rnd = random.Random(f)
    for i in range(26):
        y = 8 + i * i * 0.62
        if y > H - WL: break
        w = (150 - i * 3.5) * rnd.uniform(0.55, 1.0)
        o = rnd.uniform(-14, 14)
        pd.line([(180 - w + o, y), (180 + w + o, y)], fill=(255, 225, 150, int(255 - i * 6)), width=3 + (i < 8))
    p.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, 'path-%02d.png' % f))

# the dawn's warmth on the water (faded in with the sun)
wg = Image.new('RGBA', (W, H - WL), (0, 0, 0, 0))
ImageDraw.Draw(wg).ellipse([W / 2 - 700, -260, W / 2 + 700, 320], fill=(240, 170, 100, 110))
wg.filter(ImageFilter.GaussianBlur(90)).save(os.path.join(OUT, 'water-glow.png'))

# the name, the progress line
fn = ImageFont.truetype(FONT, 58)
text = 'SOLARPUNK DESTINY'
tw = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=fn))
t = Image.new('RGBA', (tw + 60, 120), (0, 0, 0, 0))
ImageDraw.Draw(t).text((30, 25), text, font=fn, fill=(240, 250, 235, 255))
g = t.filter(ImageFilter.GaussianBlur(8)); g.alpha_composite(t); g.save(os.path.join(OUT, 'title.png'))
Image.new('RGBA', (520, 5), (24, 64, 64, 255)).save(os.path.join(OUT, 'track.png'))
Image.new('RGBA', (520, 5), GOLD + (255,)).save(os.path.join(OUT, 'fill.png'))
e = Image.new('RGBA', (520, 54), (0, 0, 0, 0))
ImageDraw.Draw(e).rounded_rectangle([1, 1, 518, 52], 10, fill=(10, 30, 36, 235), outline=GOLD + (255,), width=2)
e.save(os.path.join(OUT, 'entry.png'))
b = Image.new('RGBA', (22, 22), (0, 0, 0, 0)); ImageDraw.Draw(b).ellipse([3, 3, 18, 18], fill=(130, 225, 150, 255))
b.save(os.path.join(OUT, 'bullet.png'))
print('splash written to', OUT)
