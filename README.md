# Commodore Solar

The retro Commodore / solarpunk desktop for Linux Mint Cinnamon, packaged so it
can be switched off for another theme and brought back exactly as it was.
All artwork, sounds, icons, cursors and the font variant were made for it;
no third-party logos or wallpapers.

```bash
~/src/commodore-solar/commodore-solar status   # what is on
~/src/commodore-solar/commodore-solar save     # store tweaks made to the live look
~/src/commodore-solar/commodore-solar off      # back to the pre-theme look
~/src/commodore-solar/commodore-solar on       # Commodore Solar again
```

`off` saves first, so `on` restores exactly what you had. Both end with the
steps that need your password (packages, login screen); add `--no-system` to
skip those.

## What is in it

| Piece | Where it lives when on | In this package |
| --- | --- | --- |
| Desktop theme "Mint-Vision" (GTK, Cinnamon, window borders) | `~/.themes/Mint-Vision` | `themes/` |
| Icons and cursors | `~/.icons/Mint-Vision`, `~/.icons/Mint-Vision-Cursor` | `icons/` |
| All-capitals mono font | `~/.local/share/fonts/MintVisionMono-Bold.ttf` | `fonts/` |
| Wallpapers, live wallpaper, sounds, HUD, generators, login theme, Brave theme, banner | `~/.local/share/retro-theme` | `retro-theme/` |
| The desktop as it was before the theme (used by `off`) | | `retro-theme/backup/` |
| Desktop settings (theme names, wallpaper, sounds, screensaver, fonts, panel, terminal profile) | dconf | `state/dconf/on.ini` (`off.ini`, `off-reset.txt` for `off`) |
| Cairo-Dock theme, window-list applet, lock-screen glow, autostarts | `~/.config/...` | `state/files/` |
| cool-retro-term profile, Chordamp skin, Teams theme setting and tray icon | app settings | `state/files/` |
| App UI branches: Nemo, terminal, Cinnamon, Teams, Whatsie, Signal | `~/src/mint-vision-ui` | commit in `state/ui-branches-commit` |
| Claude app look (a mod) | | `claude-mod/retro-vision` |
| Firefox Glass: see-through web pages over the blurred desktop | menu entry; profile in `~/.local/share/mint-vision-firefox` | `firefox-glass/` |

## What off/on change

- **Your account:** settings, autostarts (dock, HUD, live wallpaper), shell
  banner, app settings, and the Teams/Whatsie/Signal launchers (UI branch or stock).
- **System (password):** Nemo and gnome-terminal swap between the Mint Vision
  builds and stock Mint; the login screen between themed and stock.
- **Not switched:** the Cinnamon UI branch stays installed in both modes. It only
  adds blur for windows that ask for it and fixes a crash; with stock apps
  nothing asks. The theme files also stay installed, just unused.
- **Manual:** Brave's theme (Settings > Appearance) and the Claude app mod.

The update watcher for the UI branches is turned off with the theme, so stock
Nemo and terminal don't get flagged for rebuilding while you try other themes.

## Firefox Glass

Mint's own Firefox in a separate profile (your normal Firefox profile is
untouched). Every page background is clear: the window shows the desktop,
blurred by the Cinnamon UI branch, through a light Mint Vision tint; text is
white, links cyan, images and video unchanged. Sites that break can keep their
normal look:

```bash
~/src/commodore-solar/firefox-glass/firefox-glass except add netflix.com
```

(restart Firefox Glass to apply; `except list`, `except remove`).

Blur is built in: `firefox-glass/blur/glass-blur.c`, a small helper Firefox
Glass loads at start, marks each Firefox window with the standard blur request
as it opens, and the Cinnamon UI branch blurs behind it. It is built on first
launch (needs gcc and libx11-dev). No Firefox
rebuild is involved, so Mint's Firefox updates keep coming; the look lives in
`firefox-glass/user.js` and `firefox-glass/chrome/`.
