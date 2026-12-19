# Builds "SolarBase Mono": DejaVu Sans Mono Bold with every lowercase letter drawn as its capital.
# DejaVu's licence allows modified copies under a new name.
import sys, unicodedata
from fontTools.ttLib import TTFont

src, out = sys.argv[1], sys.argv[2]
f = TTFont(src)
for t in f["cmap"].tables:
    if not t.isUnicode():
        continue
    m = t.cmap
    for cp in list(m):
        ch = chr(cp)
        if unicodedata.category(ch) != "Ll":
            continue
        up = ch.upper()
        if len(up) == 1 and ord(up) in m:
            m[cp] = m[ord(up)]

names = {1: "SolarBase Mono", 4: "SolarBase Mono Bold", 16: "SolarBase Mono",
         6: "SolarBaseMono-Bold", 3: "SolarBaseMono-Bold;derived from DejaVu Sans Mono Bold"}
for rec in f["name"].names:
    if rec.nameID in names:
        rec.string = names[rec.nameID]
f.save(out)
print("saved", out)
