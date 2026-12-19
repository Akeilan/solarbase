#!/usr/bin/env python3
"""dconf part of a SolarBase snapshot.
  dconfsnap.py save CURRENT.ini PRETHEME.ini OUTDIR
writes OUTDIR/on.ini (the theme's values for every theme key), OUTDIR/off.ini
(the same keys as they were before the theme) and OUTDIR/off-reset.txt (keys
that did not exist before the theme, to reset). `dconf load /` only writes the
keys it is given, so applying either file leaves every other setting alone.
The before-the-theme snapshot was taken on Cinnamon, so for an Orrery key it
doesn't have, the value of Cinnamon's matching key (org/cinnamon/...) is used.
"""
import configparser, os, sys
# whole sections that belong to the look (minus EXCLUDE)
SECTIONS = [
    "org/orrery/desktop/background",
    "org/orrery/desktop/background/slideshow",
    "org/orrery/wallpaper",
    "org/orrery/desktop/interface",
    "org/orrery/desktop/screensaver",
    "org/orrery/desktop/wm/preferences",
    "org/orrery/sounds",
    "org/gnome/desktop/interface",
    "org/gnome/desktop/wm/preferences",
    "org/gnome/terminal/legacy/profiles:",
]
PREFIXES = ["org/gnome/terminal/legacy/profiles:/"]   # every terminal profile
# personal settings that live in those sections but are not part of the look
EXCLUDE = {"scaling-factor", "text-scaling-factor", "clock-show-date", "clock-show-seconds",
           "clock-use-24h", "toolkit-accessibility", "lock-enabled", "lock-delay",
           "idle-activation-enabled", "ask-for-away-message", "allow-keyboard-shortcuts",
           "allow-media-control", "show-info-panel", "floating-widgets"}

def before(pre, s, k):
    """the value before the theme: the key itself, or Cinnamon's copy of an Orrery key"""
    if pre.has_option(s, k):
        return pre.get(s, k)
    if s.startswith("org/orrery/"):
        c = "org/cinnamon/" + s[len("org/orrery/"):]
        if pre.has_option(c, k):
            return pre.get(c, k)
    return None

def load(p):
    c = configparser.RawConfigParser(strict=False, interpolation=None)
    c.optionxform = str
    c.read(p)
    return c

def wanted(cur):
    for s in cur.sections():
        if s in SECTIONS or any(s.startswith(p) for p in PREFIXES):
            for k, v in cur.items(s):
                if k not in EXCLUDE:
                    yield s, k, v

def write(path, items):
    out = configparser.RawConfigParser(interpolation=None)
    out.optionxform = str
    for s, k, v in items:
        if not out.has_section(s):
            out.add_section(s)
        out.set(s, k, v)
    with open(path, "w") as f:
        out.write(f)

def main():
    _, cmd, current, pretheme, outdir = sys.argv
    cur, pre = load(current), load(pretheme)
    items = list(wanted(cur))
    os.makedirs(outdir, exist_ok=True)
    write(os.path.join(outdir, "on.ini"), items)
    off, reset = [], []
    for s, k, _ in items:
        v = before(pre, s, k)
        if v is not None:
            off.append((s, k, v))
        else:
            reset.append(f"/{s}/{k}")
    write(os.path.join(outdir, "off.ini"), off)
    with open(os.path.join(outdir, "off-reset.txt"), "w") as f:
        f.write("\n".join(reset) + ("\n" if reset else ""))
    print(f"dconf: {len(items)} theme keys, {len(reset)} new since before the theme")

if __name__ == "__main__":
    main()
