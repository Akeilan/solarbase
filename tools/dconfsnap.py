#!/usr/bin/env python3
"""dconf part of a Commodore Solar snapshot.

  dconfsnap.py save CURRENT.ini PRETHEME.ini OUTDIR
writes OUTDIR/on.ini (the theme's values for every theme key), OUTDIR/off.ini
(the same keys as they were before the theme) and OUTDIR/off-reset.txt (keys
that did not exist before the theme, to reset). `dconf load /` only writes the
keys it is given, so applying either file leaves every other setting alone.
"""
import configparser, os, sys

# whole sections that belong to the look (minus EXCLUDE)
SECTIONS = [
    "org/cinnamon/theme",
    "org/cinnamon/desktop/background",
    "org/cinnamon/desktop/background/slideshow",
    "org/cinnamon/desktop/interface",
    "org/cinnamon/desktop/screensaver",
    "org/cinnamon/desktop/wm/preferences",
    "org/cinnamon/sounds",
    "org/gnome/desktop/interface",
    "org/gnome/desktop/wm/preferences",
    "org/gnome/terminal/legacy/profiles:",
    "org/nemo/desktop",
]
PREFIXES = ["org/gnome/terminal/legacy/profiles:/"]   # every terminal profile
KEYS = {"org/cinnamon": ["enabled-extensions", "enabled-applets", "panels-enabled",
                         "panels-autohide", "panels-height", "panel-zone-symbolic-icon-sizes",
                         "panel-zone-icon-sizes"]}
# personal settings that live in those sections but are not part of the look
EXCLUDE = {"scaling-factor", "text-scaling-factor", "clock-show-date", "clock-show-seconds",
           "clock-use-24h", "toolkit-accessibility", "lock-enabled", "lock-delay",
           "idle-activation-enabled", "ask-for-away-message", "allow-keyboard-shortcuts",
           "allow-media-control", "show-info-panel", "floating-widgets"}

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
        elif s in KEYS:
            for k in KEYS[s]:
                if cur.has_option(s, k):
                    yield s, k, cur.get(s, k)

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
        if pre.has_option(s, k):
            off.append((s, k, pre.get(s, k)))
        else:
            reset.append(f"/{s}/{k}")
    write(os.path.join(outdir, "off.ini"), off)
    with open(os.path.join(outdir, "off-reset.txt"), "w") as f:
        f.write("\n".join(reset) + ("\n" if reset else ""))
    print(f"dconf: {len(items)} theme keys, {len(reset)} new since before the theme")

if __name__ == "__main__":
    main()
