# SolarBase

The retro 8-bit / solarpunk look for the Orrery desktop, packaged so it
can be switched off for another theme and brought back exactly as it was.
All artwork, sounds, icons, cursors and the font variant were made for it;
no third-party logos or wallpapers. The app theme is built from Linux Mint's
Mint-L-Dark-Purple (GPL-3+, copy in `themes/upstream`); icons and cursors not
drawn here come from Papirus-Dark and Bibata, installed from Ubuntu.

```bash
~/src/solarbase/solarbase status   # what is on
~/src/solarbase/solarbase save     # store tweaks made to the live look
~/src/solarbase/solarbase off      # back to the pre-theme look
~/src/solarbase/solarbase on       # SolarBase again
```

`off` saves first, so `on` restores exactly what you had. Both end with the
steps that need your password (packages, login screen); add `--no-system` to
skip those.

## What is in it

| Piece | Where it lives when on | In this package |
| --- | --- | --- |
| Desktop theme "SolarBase" (GTK, Cinnamon, window borders) | `~/.themes/SolarBase` | `themes/` |
| Icons and cursors | `~/.icons/SolarBase`, `~/.icons/SolarBase-Cursor` | `icons/` |
| All-capitals mono font | `~/.local/share/fonts/SolarBaseMono-Bold.ttf` | `fonts/` |
| Wallpapers, live wallpaper, sounds, HUD, generators, login theme, Brave theme, banner | `~/.local/share/retro-theme` | `retro-theme/` |
| The desktop as it was before the theme (used by `off`) | | `retro-theme/backup/` |
| Desktop settings (theme names, wallpaper, sounds, screensaver, fonts, panel, terminal profile) | dconf | `state/dconf/on.ini` (`off.ini`, `off-reset.txt` for `off`) |
| Cairo-Dock theme, window-list applet, lock-screen glow, autostarts | `~/.config/...` | `state/files/` |
| cool-retro-term profile, Chordamp skin, Teams theme setting and tray icon | app settings | `state/files/` |
| App UI branches: terminal, Teams, Whatsie, Signal (Nemo and Cinnamon were removed from the system) | `~/src/mint-vision-ui` | commit in `state/ui-branches-commit` |

`retro-theme/backup/` and `state/` hold one computer's own settings and the
desktop as it was there, so they're kept beside the repository but not in it
(see `.gitignore`); `on`, `off` and `save` use them where they exist.
| Claude app look (a mod) | | `claude-mod/retro-vision` |

## What off/on change

- **Your account:** settings, autostarts (dock, HUD, live wallpaper), shell
  banner, app settings, and the Teams/Whatsie/Signal launchers (UI branch or stock).
- **System (password):** gnome-terminal swaps between the SolarBase build and
  stock; the login screen between themed and stock. (Nemo and Cinnamon are gone:
  Atlas is the file manager and Orrery the desktop.)
- **Not switched:** the theme files stay installed, just unused.
- **Manual:** Brave's theme (Settings > Appearance) and the Claude app mod.

The update watcher for the UI branches is turned off with the theme, so the stock
terminal doesn't get flagged for rebuilding while you try other themes.

## The packages: `solarbase` and `solarpunk-destiny`

For the Orrery desktop (not Cinnamon), `package/build.sh` builds two Debian
packages into `build/`:

- **solarbase**: the app theme (GTK 3), icons, cursors and the mono font,
  installed under the SolarBase name; the neon grid and other retro
  backgrounds; the sounds; the login screen's look; Orrery's defaults for all
  of these; and the boot splash, a striped sun rising over a neon grid
  (`splash/`, drawn by `retro-theme/make_splash.py`).
- **solarpunk-destiny**, which builds on it: the forest river videos (a second
  take on the other screens) and the solar backgrounds; the system monitor card
  in the main screen's top-right corner (`destiny/hud/`, which finds the
  computer's sensors and network itself); Atlas's Radial layout and Solar look
  (`/etc/xdg/atlas/`); and the boot splash, dawn on the forest river
  (`destiny/splash/`, drawn by `destiny/make_splash.py`).

Their defaults are GSettings overrides, so each user's own choices still win.
The boot splash is the computer's: each package adds its own as a
`default.plymouth` choice (Solarpunk Destiny's ranks highest) and rebuilds the
startup image. Removing a package gives back the one before.
