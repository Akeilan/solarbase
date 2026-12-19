#!/bin/bash
# Gives the login screen (slick-greeter) the SolarBase look.
# Run with: sudo bash ~/.local/share/retro-theme/install-login-theme.sh
# Undo with: sudo bash ~/.local/share/retro-theme/install-login-theme.sh --undo
set -e
# With the solarbase package installed, it gives the login screen its look (and owns
# /usr/share/themes/SolarBase): this older way would overwrite the package's files.
if dpkg-query -W -f='${Status}' solarbase 2>/dev/null | grep -q 'ok installed'; then
  echo "The solarbase package gives the login screen its look; nothing to do here."
  exit 0
fi
U=${SUDO_USER:-$(logname)}
H=$(getent passwd "$U" | cut -d: -f6)
CONF=/etc/lightdm/slick-greeter.conf
BACKUP=/etc/lightdm/slick-greeter.conf.before-mint-vision

if [ "$1" = "--undo" ]; then
  if [ -f "$BACKUP" ]; then mv -f "$BACKUP" "$CONF"; else rm -f "$CONF"; fi
  rm -rf /usr/share/themes/SolarBase /usr/share/icons/SolarBase
  rm -f /usr/share/backgrounds/mint-vision.png /usr/local/share/fonts/SolarBaseMono-Bold.ttf
  fc-cache -f /usr/local/share/fonts >/dev/null 2>&1 || true
  echo "Login screen restored."
  exit 0
fi

# the greeter runs as the lightdm user and cannot read your home folder, so copy what it needs
install -D -m 644 "$H/.local/share/retro-theme/wallpaper.png" /usr/share/backgrounds/mint-vision.png
rm -rf /usr/share/themes/SolarBase /usr/share/icons/SolarBase
cp -rL "$H/.themes/SolarBase" /usr/share/themes/SolarBase
cp -r "$H/.icons/SolarBase" /usr/share/icons/SolarBase
if [ -d "$H/.icons/SolarBase-Cursor" ]; then
  rm -rf /usr/share/icons/SolarBase-Cursor
  cp -r "$H/.icons/SolarBase-Cursor" /usr/share/icons/SolarBase-Cursor
  CURSOR=SolarBase-Cursor
else
  CURSOR=Bibata-Modern-Classic
fi
install -D -m 644 "$H/.local/share/fonts/SolarBaseMono-Bold.ttf" /usr/local/share/fonts/SolarBaseMono-Bold.ttf
fc-cache -f /usr/local/share/fonts >/dev/null 2>&1 || true
chmod -R a+rX /usr/share/themes/SolarBase /usr/share/icons/SolarBase*

[ -f "$CONF" ] && [ ! -f "$BACKUP" ] && cp "$CONF" "$BACKUP"
cat > "$CONF" <<EOF
[Greeter]
background=/usr/share/backgrounds/mint-vision.png
background-color=#0b0820
draw-user-backgrounds=false
draw-grid=false
theme-name=SolarBase
icon-theme-name=SolarBase
cursor-theme-name=$CURSOR
font-name=DejaVu Sans Mono Bold 11
clock-format=%H:%M  %a %-d %b
show-hostname=true
EOF
echo "Login screen themed. You'll see it next time you log out or restart."
