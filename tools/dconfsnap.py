#!/usr/bin/env python3
"""dconf part of a Commodore Solar snapshot.

  dconfsnap.py save CURRENT.ini PRETHEME.ini OUTDIR
  dconfsnap.py mirror OUTDIR      (adds Orrery's copies to files saved before)
writes OUTDIR/on.ini (the theme's values for every theme key), OUTDIR/off.ini
(the same keys as they were before the theme) and OUTDIR/off-reset.txt (keys
that did not exist before the theme, to reset). `dconf load /` only writes the
keys it is given, so applying either file leaves every other setting alone.

Orrery keeps its own copies of the desktop settings (org/orrery/..., the same
keys as Cinnamon's). Every look key of a mirrored Cinnamon section is written
there too, when Orrery's schema has it, so the look switches in either session.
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

# Cinnamon sections Orrery has its own copy of
MIRROR = ["org/cinnamon/desktop/interface", "org/cinnamon/desktop/screensaver",
          "org/cinnamon/desktop/background", "org/cinnamon/desktop/background/slideshow",
          "org/cinnamon/desktop/wm/preferences", "org/cinnamon/sounds"]

def orrery_keys():
    """the keys of Orrery's schemas, by path (none when Orrery isn't installed)"""
    import xml.etree.ElementTree as ET
    f = os.path.expanduser("~/.local/share/glib-2.0/schemas/org.orrery.gschema.xml")
    keys = {}
    if os.path.exists(f):
        for sc in ET.parse(f).getroot().findall("schema"):
            keys[sc.get("path").strip("/")] = {k.get("name") for k in sc.findall("key")}
    return keys

def mirrored(items, okeys):
    for s, k, v in items:
        if s in MIRROR:
            o = "org/orrery" + s[len("org/cinnamon"):]
            if k in okeys.get(o, ()):
                yield s, o, k, v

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

def mirror(outdir):
    """adds Orrery's copies to on.ini, off.ini and off-reset.txt saved before"""
    okeys = orrery_keys()
    on, off = load(os.path.join(outdir, "on.ini")), load(os.path.join(outdir, "off.ini"))
    on_items = [(s, k, v) for s in on.sections() if not s.startswith("org/orrery") for k, v in on.items(s)]
    off_items = [(s, k, v) for s in off.sections() if not s.startswith("org/orrery") for k, v in off.items(s)]
    rf = os.path.join(outdir, "off-reset.txt")
    resets = [l.strip() for l in open(rf) if l.strip() and not l.startswith("/org/orrery/")]
    mir_on = [(o, k, v) for _, o, k, v in mirrored(on_items, okeys)]
    mir_off = [(o, k, v) for _, o, k, v in mirrored(off_items, okeys)]
    mir_reset = []
    for r in resets:                           # /org/cinnamon/<section>/<key>
        sec, key = r.strip("/").rsplit("/", 1)
        if sec in MIRROR:
            o = "org/orrery" + sec[len("org/cinnamon"):]
            if key in okeys.get(o, ()): mir_reset.append(f"/{o}/{key}")
    write(os.path.join(outdir, "on.ini"), on_items + mir_on)
    write(os.path.join(outdir, "off.ini"), off_items + mir_off)
    with open(rf, "w") as f:
        f.write("".join(r + "\n" for r in resets + mir_reset))
    print(f"dconf: {len(mir_on)} of Orrery's keys added to on.ini, {len(mir_off)} to off.ini, {len(mir_reset)} to reset")

def main():
    if sys.argv[1:2] == ["mirror"]:
        return mirror(sys.argv[2])
    _, cmd, current, pretheme, outdir = sys.argv
    cur, pre = load(current), load(pretheme)
    items = list(wanted(cur))
    os.makedirs(outdir, exist_ok=True)
    okeys = orrery_keys()
    mir = list(mirrored(items, okeys))
    write(os.path.join(outdir, "on.ini"), items + [(o, k, v) for _, o, k, v in mir])
    off, reset = [], []
    for s, k, _ in items:
        if pre.has_option(s, k):
            off.append((s, k, pre.get(s, k)))
        else:
            reset.append(f"/{s}/{k}")
    for s, o, k, _ in mir:                     # (before the theme: what Cinnamon's key held)
        if pre.has_option(s, k): off.append((o, k, pre.get(s, k)))
        else: reset.append(f"/{o}/{k}")
    write(os.path.join(outdir, "off.ini"), off)
    with open(os.path.join(outdir, "off-reset.txt"), "w") as f:
        f.write("\n".join(reset) + ("\n" if reset else ""))
    print(f"dconf: {len(items)} theme keys, {len(reset)} new since before the theme")

if __name__ == "__main__":
    main()
