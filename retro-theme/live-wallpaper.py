#!/usr/bin/env python3
"""Play a looping video as the desktop background on every monitor (X11/Cinnamon).

The main monitor plays wallpaper.mp4. Each other monitor, left to right,
plays wallpaper-screen2.mp4, wallpaper-screen3.mp4 ... when that file
exists (the river's view looking back, say), else wallpaper.mp4 too. All
the players start together, so loops of the same length stay in step.

One borderless desktop-type window per monitor, each with mpv embedded.
nemo-desktop is restarted afterwards so its icons stack above the video,
unless Nemo isn't drawing the desktop (org.nemo.desktop show-desktop-icons
off: Atlas draws it, as `atlas --desktop`). The windows are lowered every few
seconds, so either one's icons stay above the video.
"""
import os
import subprocess
import sys
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gdk, GdkX11, Gio, GLib, Gtk  # noqa: F401

# In an Orrery session orrery-wallpaper plays the video itself (one process, pictures and
# videos alike: Settings › Desktop); this script is for Cinnamon.
if os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")[0] == "Orrery" and any(
        os.access(os.path.join(d, "orrery-wallpaper"), os.X_OK) for d in os.environ.get("PATH", "").split(":")):
    sys.exit(0)

GLib.set_prgname("retro-live-wallpaper")

DIR = os.path.expanduser("~/.local/share/retro-theme")
VIDEO = os.path.join(DIR, "wallpaper.mp4")
procs = []
players = []        # (drawing area, video), started together once every window is up


def video_for(n):
    """The movie for the n-th other monitor (n = 2, 3, ...), or the main one's."""
    v = os.path.join(DIR, f"wallpaper-screen{n}.mp4")
    return v if os.path.exists(v) else VIDEO


def make_window(geom, video):
    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.set_title("retro-live-wallpaper")
    win.set_wmclass("retro-live-wallpaper", "retro-live-wallpaper")
    win.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
    win.set_decorated(False)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_accept_focus(False)
    win.set_keep_below(True)
    win.stick()
    win.move(geom.x, geom.y)
    win.set_default_size(geom.width, geom.height)
    area = Gtk.DrawingArea()
    win.add(area)
    win.show_all()
    win.move(geom.x, geom.y)
    win.resize(geom.width, geom.height)

    players.append((area, video))
    return win


def start_players():
    for area, video in players:
        xid = area.get_window().get_xid()
        procs.append(subprocess.Popen([
            "mpv", f"--wid={xid}", "--loop-file=inf", "--no-audio", "--no-osc",
            "--no-osd-bar", "--no-input-default-bindings", "--input-vo-keyboard=no",
            "--cursor-autohide=no", "--hwdec=auto-safe", "--panscan=1.0",
            "--really-quiet", "--no-terminal",
            "--stop-screensaver=no",   # (a wallpaper, not a film: the screen may still blank and sleep)
            video]))
    return False


def nemo_draws_desktop():
    src = Gio.SettingsSchemaSource.get_default()
    if not src or not src.lookup("org.nemo.desktop", True):
        return False
    return Gio.Settings.new("org.nemo.desktop").get_boolean("show-desktop-icons")


def restart_nemo_desktop():
    # nemo-desktop must ignore our window (see org.nemo.desktop
    # ignored-desktop-handlers) and be mapped after it, so its icons stay on top.
    if not nemo_draws_desktop():
        return False            # another program draws the desktop: leave it be
    subprocess.run(["pkill", "-x", "nemo-desktop"])
    time.sleep(0.5)
    subprocess.run(["sh", "-c", "setsid nemo-desktop >/dev/null 2>&1 </dev/null &"])
    return False


def quit_all(*_):
    for p in procs:
        p.terminate()
    Gtk.main_quit()


def main():
    if not os.path.exists(VIDEO):
        sys.exit(f"missing {VIDEO}")
    display = Gdk.Display.get_default()
    mons = [display.get_monitor(i) for i in range(display.get_n_monitors())]
    main_mon = display.get_primary_monitor() or mons[0]
    others = sorted((m for m in mons if m != main_mon), key=lambda m: m.get_geometry().x)
    wins = [make_window(main_mon.get_geometry(), VIDEO)]
    wins += [make_window(m.get_geometry(), video_for(k + 2)) for k, m in enumerate(others)]
    GLib.timeout_add(300, start_players)
    GLib.timeout_add(1500, restart_nemo_desktop)

    def lower_all():
        for w in wins:
            w.get_window().lower()
        return True
    GLib.timeout_add(4000, lambda: (lower_all(), False)[1])
    GLib.timeout_add_seconds(5, lower_all)  # keeps desktop icons and the HUD above the video
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, quit_all)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 2, quit_all)
    for w in wins:
        w.connect("destroy", quit_all)
    Gtk.main()


if __name__ == "__main__":
    main()
