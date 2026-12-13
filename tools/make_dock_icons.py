#!/usr/bin/env python3
"""Commodore Solar dock icons: original, debranded, one per job.

Each icon is a dark Mint Vision glass tile with a neon line glyph that shows
what the app does (browse, chat, play music...), not who made it.

    make_dock_icons.py [OUT_DIR]      default ~/.local/share/retro-theme/dock-icons
"""
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/.local/share/retro-theme/dock-icons")

CYAN, GREEN, MINT, PINK, LILAC, AMBER = (
    "#4fe3ff", "#39ff14", "#33f2bf", "#ff4fd8", "#b2abe6", "#ffb84f")

TILE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
 <defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0" stop-color="#2c2361"/><stop offset="1" stop-color="#120e2c"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0" stop-color="#ffffff" stop-opacity=".16"/>
   <stop offset=".5" stop-color="#ffffff" stop-opacity="0"/>
  </linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
   <feGaussianBlur stdDeviation="3.2" result="b"/>
   <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
 </defs>
 <rect x="6" y="6" width="116" height="116" rx="28" fill="url(#bg)"/>
 <rect x="6" y="6" width="116" height="116" rx="28" fill="url(#sheen)"/>
 <rect x="7" y="7" width="114" height="114" rx="27" fill="none" stroke="{c}" stroke-opacity=".45" stroke-width="2"/>
 <g filter="url(#glow)" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">
{g}
 </g>
</svg>
"""

GLYPHS = {
    # show the desktop: a screen with its windows going down out of the way
    "desktop": (LILAC, """
  <rect x="26" y="30" width="76" height="52" rx="7"/>
  <path d="M52 98h24M64 82v16"/>
  <path d="M64 42v24M54 56l10 10 10-10"/>"""),
    # files: a folder
    "files": (AMBER, """
  <path d="M24 42v46a6 6 0 0 0 6 6h68a6 6 0 0 0 6-6V52a6 6 0 0 0-6-6H62l-8-10H30a6 6 0 0 0-6 6z"/>
  <path d="M24 58h80"/>"""),
    # terminal: a command prompt
    "terminal": (GREEN, """
  <path d="M32 44l18 18-18 18"/>
  <path d="M60 84h34"/>"""),
    # AI assistant: a spark of ideas
    "assistant": (PINK, """
  <path d="M58 26c3 20 10 27 30 30-20 3-27 10-30 30-3-20-10-27-30-30 20-3 27-10 30-30z"/>
  <path d="M92 78c1 7 4 10 11 11-7 1-10 4-11 11-1-7-4-10-11-11 7-1 10-4 11-11z" stroke-width="5"/>"""),
    # web browser: a globe
    "browser": (CYAN, """
  <circle cx="64" cy="64" r="36"/>
  <ellipse cx="64" cy="64" rx="15" ry="36"/>
  <path d="M30 52h68M30 76h68"/>"""),
    # documents: a page with writing
    "documents": (CYAN, """
  <path d="M38 22h36l20 20v58a6 6 0 0 1-6 6H38a6 6 0 0 1-6-6V28a6 6 0 0 1 6-6z"/>
  <path d="M74 22v20h20"/>
  <path d="M46 62h36M46 76h36M46 90h22"/>"""),
    # music: two notes
    "music": (PINK, """
  <path d="M50 88V36l44-10v52"/>
  <path d="M50 50l44-10"/>
  <circle cx="40" cy="88" r="10"/>
  <circle cx="84" cy="78" r="10"/>"""),
    # messages: two chat bubbles
    "messages": (GREEN, """
  <path d="M24 34a8 8 0 0 1 8-8h40a8 8 0 0 1 8 8v24a8 8 0 0 1-8 8H46l-14 12V66a8 8 0 0 1-8-8z"/>
  <path d="M88 50h8a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8v12L82 88H62a8 8 0 0 1-8-8v-2"/>"""),
    # secure messages: the chat bubbles with a padlock in the front one
    "secure-messages": (GREEN, """
  <path d="M24 34a8 8 0 0 1 8-8h40a8 8 0 0 1 8 8v24a8 8 0 0 1-8 8H46l-14 12V66a8 8 0 0 1-8-8z"/>
  <path d="M88 50h8a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8v12L82 88H62a8 8 0 0 1-8-8v-2"/>
  <path d="M46 45v-5a6 6 0 0 1 12 0v5" stroke-width="4.5"/>
  <rect x="41" y="45" width="22" height="14" rx="3" stroke-width="4.5"/>"""),
    # Atlas, the file landscape: blocks standing on a platform, linked to one behind
    "atlas": (CYAN, """
  <path d="M22 92l14-12h56l14 12z" stroke-width="5"/>
  <path d="M40 84V62h12v22M58 84V46h12v38M76 84V68h12v16" stroke-width="5"/>
  <path d="M64 46V30M50 30h28" stroke-width="4" stroke-opacity=".7"/>"""),
    # games: a game controller
    "games": (MINT, """
  <path d="M40 42h48c12 0 20 10 22 26l2 14c1 10-10 16-17 8l-9-10H42l-9 10c-7 8-18 2-17-8l2-14c2-16 10-26 22-26z"/>
  <path d="M42 56v16M34 64h16"/>
  <circle cx="82" cy="58" r="2" stroke-width="6"/>
  <circle cx="92" cy="68" r="2" stroke-width="6"/>"""),
    # settings: sliders
    "settings": (LILAC, """
  <path d="M30 40h68M30 64h68M30 88h68" stroke-opacity=".5"/>
  <circle cx="48" cy="40" r="8"/>
  <circle cx="82" cy="64" r="8"/>
  <circle cx="58" cy="88" r="8"/>"""),
    # trash, empty
    "trash": (MINT, """
  <path d="M30 38h68M54 38v-8h20v8"/>
  <path d="M38 38l5 60a6 6 0 0 0 6 6h30a6 6 0 0 0 6-6l5-60"/>
  <path d="M56 54v34M72 54v34"/>"""),
    # trash, with something in it
    "trash-full": (AMBER, """
  <path d="M30 46h68"/>
  <path d="M38 46l5 52a6 6 0 0 0 6 6h30a6 6 0 0 0 6-6l5-52"/>
  <path d="M46 36l6-14 16 4-4 10M72 36l8-14 12 8-6 6" stroke-width="5"/>
  <path d="M56 62v26M72 62v26"/>"""),
}

os.makedirs(OUT, exist_ok=True)
for name, (colour, glyph) in GLYPHS.items():
    with open(os.path.join(OUT, name + ".svg"), "w") as f:
        f.write(TILE.replace("{c}", colour).replace("{g}", glyph.strip("\n")))
print(OUT)
