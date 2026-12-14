#!/usr/bin/env python3
"""Play a looping video as the desktop background on every monitor (X11/Cinnamon).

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

GLib.set_prgname("retro-live-wallpaper")

VIDEO = os.path.expanduser("~/.local/share/retro-theme/wallpaper.mp4")
procs = []


def make_window(geom):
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

    def start_mpv():
        xid = area.get_window().get_xid()
        procs.append(subprocess.Popen([
            "mpv", f"--wid={xid}", "--loop-file=inf", "--no-audio", "--no-osc",
            "--no-osd-bar", "--no-input-default-bindings", "--input-vo-keyboard=no",
            "--cursor-autohide=no", "--hwdec=auto-safe", "--panscan=1.0",
            "--really-quiet", "--no-terminal", VIDEO]))
        return False
    GLib.timeout_add(300, start_mpv)
    return win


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
    wins = [make_window(display.get_monitor(i).get_geometry())
            for i in range(display.get_n_monitors())]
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
