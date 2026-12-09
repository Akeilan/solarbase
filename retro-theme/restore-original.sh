#!/bin/bash
# Undo the retro desktop theme and put back the settings saved on 2026-12-08.
B=~/.local/share/retro-theme/backup
pkill -x cairo-dock; pkill -x mpv
pkill -f 'python3 .*/retro-theme/live-wallpaper[.]py'
pkill -x conky
rm -f ~/.config/autostart/retro-hud.desktop
rm -f ~/.config/autostart/retro-live-wallpaper.desktop ~/.config/autostart/cairo-dock.desktop
dconf reset -f /org/cinnamon/
dconf load /org/cinnamon/ < "$B/cinnamon.ini"
dconf write /org/gnome/terminal/legacy/profiles:/default "'b1dcc9dd-5262-4d8d-a863-c897e6d979b9'"
sed -i '/Retro desktop theme banner/d; /retro-theme\/banner.sh/d' ~/.bashrc
cp ~/.local/share/retro-theme/backup/gwl-2.json ~/.config/cinnamon/spices/grouped-window-list@cinnamon.org/2.json
dbus-send --session --dest=org.Cinnamon --type=method_call /org/Cinnamon org.Cinnamon.ReloadXlet string:grouped-window-list@cinnamon.org string:APPLET
sed -i "/==== Retro theme/,/==== end retro theme ====/d" ~/.config/gtk-3.0/gtk.css 2>/dev/null
echo "Restored. Log out and back in to finish."

# remove the all-capitals sidebar font
rm -f ~/.local/share/fonts/MintVisionMono-Bold.ttf && fc-cache -f ~/.local/share/fonts

# file browser see-through: remove the launch overrides that start it with GTK_CSD=1
rm -f ~/.local/share/applications/nemo.desktop ~/.local/share/dbus-1/services/nemo.service ~/.local/share/dbus-1/services/nemo.FileManager1.service
dbus-send --session --dest=org.freedesktop.DBus --type=method_call /org/freedesktop/DBus org.freedesktop.DBus.ReloadConfig

# desktop theme build-out: cursor setting outside /org/cinnamon (the rest is covered by the dconf reset above)
gsettings reset org.gnome.desktop.interface cursor-theme 2>/dev/null || true
# the login screen is separate and needs your password:
echo "To restore the login screen too, run: sudo bash ~/.local/share/retro-theme/install-login-theme.sh --undo"
