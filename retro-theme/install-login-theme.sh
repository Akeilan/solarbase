#!/bin/bash
# Gives the login screen (slick-greeter) the Mint Vision look.
# Run with: sudo bash ~/.local/share/retro-theme/install-login-theme.sh
# Undo with: sudo bash ~/.local/share/retro-theme/install-login-theme.sh --undo
set -e
U=${SUDO_USER:-$(logname)}
H=$(getent passwd "$U" | cut -d: -f6)
CONF=/etc/lightdm/slick-greeter.conf
BACKUP=/etc/lightdm/slick-greeter.conf.before-mint-vision

if [ "$1" = "--undo" ]; then
  if [ -f "$BACKUP" ]; then mv -f "$BACKUP" "$CONF"; else rm -f "$CONF"; fi
  rm -rf /usr/share/themes/Mint-Vision /usr/share/icons/Mint-Vision
  rm -f /usr/share/backgrounds/mint-vision.png /usr/local/share/fonts/MintVisionMono-Bold.ttf
  fc-cache -f /usr/local/share/fonts >/dev/null 2>&1 || true
  echo "Login screen restored."
  exit 0
fi

# the greeter runs as the lightdm user and cannot read your home folder, so copy what it needs
install -D -m 644 "$H/.local/share/retro-theme/wallpaper.png" /usr/share/backgrounds/mint-vision.png
rm -rf /usr/share/themes/Mint-Vision /usr/share/icons/Mint-Vision
cp -rL "$H/.themes/Mint-Vision" /usr/share/themes/Mint-Vision
cp -r "$H/.icons/Mint-Vision" /usr/share/icons/Mint-Vision
if [ -d "$H/.icons/Mint-Vision-Cursor" ]; then
  rm -rf /usr/share/icons/Mint-Vision-Cursor
  cp -r "$H/.icons/Mint-Vision-Cursor" /usr/share/icons/Mint-Vision-Cursor
  CURSOR=Mint-Vision-Cursor
else
  CURSOR=Bibata-Modern-Classic
fi
install -D -m 644 "$H/.local/share/fonts/MintVisionMono-Bold.ttf" /usr/local/share/fonts/MintVisionMono-Bold.ttf
fc-cache -f /usr/local/share/fonts >/dev/null 2>&1 || true
chmod -R a+rX /usr/share/themes/Mint-Vision /usr/share/icons/Mint-Vision*

[ -f "$CONF" ] && [ ! -f "$BACKUP" ] && cp "$CONF" "$BACKUP"
cat > "$CONF" <<EOF
[Greeter]
background=/usr/share/backgrounds/mint-vision.png
background-color=#0b0820
draw-user-backgrounds=false
draw-grid=false
theme-name=Mint-Vision
icon-theme-name=Mint-Vision
cursor-theme-name=$CURSOR
font-name=DejaVu Sans Mono Bold 11
clock-format=%H:%M  %a %-d %b
show-hostname=true
EOF
echo "Login screen themed. You'll see it next time you log out or restart."
