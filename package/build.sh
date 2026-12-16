#!/bin/sh
# Builds build/commodore-solar_<v>_all.deb and build/solarpunk-destiny_<v>_all.deb
# from this repository (committed or not).
set -e
cd "$(dirname "$0")/.."
VERSION=$(cat package/VERSION)
T=retro-theme
mkdir -p build

finish() {   # $1 the package, $2 its root: control, scripts, docs, permissions, the .deb
    P=package/$1; R=$2
    mkdir -p $R/DEBIAN $R/usr/share/doc/$1
    cp $P/copyright $R/usr/share/doc/$1/
    gzip -9n -c $P/changelog > $R/usr/share/doc/$1/changelog.gz
    cp $P/postinst $P/prerm $P/postrm $R/DEBIAN/
    [ -f $P/conffiles ] && cp $P/conffiles $R/DEBIAN/
    SIZE=$(du -sk --exclude=DEBIAN $R | cut -f1)
    sed -e "s/@VERSION@/$VERSION/g" -e "s/@SIZE@/$SIZE/" $P/control > $R/DEBIAN/control
    find $R -type d -exec chmod 755 {} +; find $R -type f -exec chmod 644 {} +
    chmod 755 $R/DEBIAN/postinst $R/DEBIAN/prerm $R/DEBIAN/postrm
    [ -d $R/usr/share/solarpunk-destiny/hud ] && chmod 755 $R/usr/share/solarpunk-destiny/hud/sensors.sh
    fakeroot dpkg-deb --build -Zxz $R build/$1_${VERSION}_all.deb
}

# ---- Commodore Solar: the app theme, icons, cursors, font, neon backgrounds, sounds, splash
R=build/commodore-solar; rm -rf $R; S=$R/usr/share
mkdir -p $S/themes/Commodore-Solar $S/icons
cp -r themes/Mint-Vision/gtk-3.0 $S/themes/Commodore-Solar/    # (its gtk-2.0 is a link to Mint's: not packaged)
sed -e 's/Mint-Vision/Commodore-Solar/g' themes/Mint-Vision/index.theme > $S/themes/Commodore-Solar/index.theme
sed -i 's/Mint Vision Mono/Commodore Solar Mono/g' $S/themes/Commodore-Solar/gtk-3.0/gtk.css $S/themes/Commodore-Solar/gtk-3.0/gtk-dark.css
cp -r icons/Mint-Vision $S/icons/Commodore-Solar
cp -r icons/Mint-Vision-Cursor $S/icons/Commodore-Solar-Cursor
sed -i 's/^Name=Mint-Vision/Name=Commodore-Solar/' $S/icons/Commodore-Solar/index.theme $S/icons/Commodore-Solar-Cursor/index.theme
sed -i 's/Mint-Vision/Commodore-Solar/g' $S/icons/Commodore-Solar-Cursor/cursor.theme
gtk-update-icon-cache -q -f $S/icons/Commodore-Solar
mkdir -p $S/fonts/truetype/commodore-solar
python3 -I - fonts/MintVisionMono-Bold.ttf $S/fonts/truetype/commodore-solar/CommodoreSolarMono-Bold.ttf <<'PY'
import sys
from fontTools.ttLib import TTFont
f = TTFont(sys.argv[1])
for r in f['name'].names:
    r.string = r.toUnicode().replace('Mint Vision Mono', 'Commodore Solar Mono').replace('MintVisionMono', 'CommodoreSolarMono')
f.save(sys.argv[2])
PY
B=$S/backgrounds/commodore-solar; mkdir -p $B
cp $T/wallpaper-neon.mp4 $B/neon.mp4; cp $T/wallpaper-neon.png $B/neon.png
cp $T/alt/1-sunset.png $B/sunset.png; cp $T/alt/2-tunnel.png $B/tunnel.png
cp $T/alt/3-blue-screen.png $B/blue-screen.png; cp $T/alt/4-planet.png $B/planet.png
mkdir -p $S/sounds/commodore-solar; cp $T/sounds/*.wav $S/sounds/commodore-solar/
mkdir -p $S/plymouth/themes/commodore-solar
cp splash/*.png splash/commodore-solar.plymouth splash/commodore-solar.script $S/plymouth/themes/commodore-solar/
mkdir -p $S/glib-2.0/schemas; cp package/commodore-solar/zz_commodore-solar.gschema.override $S/glib-2.0/schemas/
finish commodore-solar $R

# ---- Solarpunk Destiny: the river and solar backgrounds, the monitor card, Atlas's defaults, splash
R=build/solarpunk-destiny; rm -rf $R; S=$R/usr/share; P=package/solarpunk-destiny
B=$S/backgrounds/solarpunk-destiny; mkdir -p $B
cp $T/wallpaper-river.mp4 $B/river.mp4; cp $T/wallpaper-river.png $B/river.png
cp $T/wallpaper-river-back.mp4 $B/river-back.mp4; cp $T/wallpaper-river-back.png $B/river-back.png
cp $T/wallpaper-solar.mp4 $B/solar.mp4; cp $T/solar.png $B/solar.png; cp $T/solar-mix.png $B/solar-mix.png
mkdir -p $S/solarpunk-destiny/hud; cp destiny/hud/hud.conf destiny/hud/hud.lua destiny/hud/sensors.sh $S/solarpunk-destiny/hud/
mkdir -p $R/etc/xdg/autostart $R/etc/xdg/atlas
cp $P/hud.desktop $R/etc/xdg/autostart/solarpunk-destiny-hud.desktop
cp $P/atlas-layout $R/etc/xdg/atlas/layout; cp $P/atlas-look $R/etc/xdg/atlas/look
mkdir -p $S/plymouth/themes/solarpunk-destiny
cp destiny/splash/*.png destiny/splash/solarpunk-destiny.plymouth destiny/splash/solarpunk-destiny.script $S/plymouth/themes/solarpunk-destiny/
mkdir -p $S/glib-2.0/schemas; cp $P/zz_solarpunk-destiny.gschema.override $S/glib-2.0/schemas/
finish solarpunk-destiny $R
