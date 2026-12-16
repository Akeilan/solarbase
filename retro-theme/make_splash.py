#!/usr/bin/env python3
"""Draws the boot splash (Plymouth): a striped sun rising over a neon grid that
rolls toward you, with the name and a thin progress line. Writes ../splash/."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'splash')
FONT = os.path.join(HERE, '..', 'fonts', 'MintVisionMono-Bold.ttf')
W, H = 1920, 1080
HZ = int(H * 0.62)                 # the horizon (the script places it at 0.62 of the screen too)
FRAMES = 12                        # the ground's rolling loop
CYAN = (60, 240, 255)
os.makedirs(OUT, exist_ok=True)

def glowed(layer, r, strength=1):
    out = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    g = layer.filter(ImageFilter.GaussianBlur(r))
    for _ in range(strength): out.alpha_composite(g)
    out.alpha_composite(layer)
    return out

# the sky: the whole screen (the ground covers its foot)
sky = Image.new('RGB', (W, H))
d = ImageDraw.Draw(sky)
for y in range(H):
    t = min(1, y / HZ)
    d.line([(0, y), (W, y)], fill=(int(10 + 34 * t), int(6 + 6 * t), int(28 + 46 * t)))
sky.save(os.path.join(OUT, 'sky.png'))

# the sun, with its glow; its centre is the image's centre
R, G = 200, 60
sun = Image.new('RGBA', (2 * (R + G), 2 * (R + G)), (0, 0, 0, 0))
sd = ImageDraw.Draw(sun)
c = R + G
for y in range(c - R, c + R):
    dy = y - c
    dx = int(math.sqrt(max(0, R * R - dy * dy)))
    t = (y - (c - R)) / (2 * R)
    if y - (c - R) > R * 0.55 and (y // 11) % 3 == 0: continue        # the stripes, lower half
    sd.line([(c - dx, y), (c + dx, y)], fill=(255, int(222 - 150 * t), int(70 + 120 * t), 255))
glowed(sun, 28, 2).save(os.path.join(OUT, 'sun.png'))

# the ground: the horizon's glow above it (transparent), then the grid, rolling
TOP = 24                                   # rows of glow above the horizon
for f in range(FRAMES):
    gh = H - HZ + TOP
    img = Image.new('RGBA', (W, gh), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle([0, TOP, W, gh], fill=(6, 4, 18, 255))
    lines = Image.new('RGBA', (W, gh), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    cx = W // 2
    for i in range(-24, 25):                                     # toward the vanishing point
        ld.line([(cx + i * 46, TOP), (cx + i * 300, gh + 40)], fill=CYAN + (170,), width=2)
    phase = f / FRAMES                                           # across, nearer each frame
    for k in range(1, 22):
        z = k - phase
        if z <= 0.15: continue
        y = TOP + (H - HZ) * 0.9 / z ** 1.0
        if y > gh: continue
        a = int(min(220, 60 + 900 / (z + 3)))
        ld.line([(0, y), (W, y)], fill=CYAN + (a,), width=2)
    ld.line([(0, TOP), (W, TOP)], fill=CYAN + (255,), width=3)
    img.alpha_composite(glowed(lines, 6))
    img.save(os.path.join(OUT, 'ground-%02d.png' % f))

# the name, spaced, with a glow
fn = ImageFont.truetype(FONT, 46)
text = 'C O M M O D O R E   S O L A R'
tw = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=fn))
t = Image.new('RGBA', (tw + 60, 110), (0, 0, 0, 0))
ImageDraw.Draw(t).text((30, 25), text, font=fn, fill=(200, 250, 255, 255))
glowed(t, 9).save(os.path.join(OUT, 'title.png'))

# the progress line, the password box, its dots
Image.new('RGBA', (480, 6), (40, 30, 70, 255)).save(os.path.join(OUT, 'track.png'))
bar = Image.new('RGBA', (480, 6), CYAN + (255,)); bar.save(os.path.join(OUT, 'fill.png'))
e = Image.new('RGBA', (480, 52), (0, 0, 0, 0))
ImageDraw.Draw(e).rounded_rectangle([1, 1, 478, 50], 8, fill=(12, 8, 30, 235), outline=CYAN + (255,), width=2)
e.save(os.path.join(OUT, 'entry.png'))
b = Image.new('RGBA', (22, 22), (0, 0, 0, 0))
ImageDraw.Draw(b).rectangle([3, 3, 18, 18], fill=(80, 255, 140, 255))
b.save(os.path.join(OUT, 'bullet.png'))
print('splash written to', os.path.normpath(OUT))
