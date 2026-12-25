#!/bin/sh
# Builds build/solarbase_<v>_all.deb, build/solarpunk-destiny_<v>_all.deb and
# build/solarbase-system_<v>_all.deb (its own version: package/solarbase-system/VERSION)
# from this repository (committed or not).
set -e
cd "$(dirname "$0")/.."
VERSION=$(cat package/VERSION)
T=retro-theme
mkdir -p build

finish() {   # $1 the package, $2 its root: control, scripts, docs, permissions, the .deb
    P=package/$1; R=$2
    V=$VERSION; [ -f $P/VERSION ] && V=$(cat $P/VERSION)
    mkdir -p $R/DEBIAN $R/usr/share/doc/$1
    cp $P/copyright $R/usr/share/doc/$1/
    gzip -9n -c $P/changelog > $R/usr/share/doc/$1/changelog.gz
    cp $P/postinst $P/prerm $P/postrm $R/DEBIAN/
    [ -f $P/conffiles ] && cp $P/conffiles $R/DEBIAN/
    [ -f $P/triggers ] && cp $P/triggers $R/DEBIAN/
    SIZE=$(du -sk --exclude=DEBIAN $R | cut -f1)
    sed -e "s/@VERSION@/$V/g" -e "s/@SIZE@/$SIZE/" $P/control > $R/DEBIAN/control
    find $R -type d -exec chmod 755 {} +; find $R -type f -exec chmod 644 {} +
    chmod 755 $R/DEBIAN/postinst $R/DEBIAN/prerm $R/DEBIAN/postrm
    [ -d $R/usr/share/solarpunk-destiny/hud ] && chmod 755 $R/usr/share/solarpunk-destiny/hud/sensors.sh
    [ -f $R/usr/libexec/solarbase/solarbase-dock ] && chmod 755 $R/usr/libexec/solarbase/solarbase-dock
    for x in split-apt-suites install-deb no-release-upgrade drop-mmdebstrap-apt-conf; do
        if [ -f $R/usr/libexec/solarbase/$x ]; then chmod 755 $R/usr/libexec/solarbase/$x; fi
    done
    fakeroot dpkg-deb --build -Zxz $R build/$1_${V}_all.deb
}

# ---- SolarBase: the app theme, icons, cursors, font, neon backgrounds, sounds, splash
R=build/solarbase; rm -rf $R; S=$R/usr/share
mkdir -p $S/themes/SolarBase $S/icons
cp -r themes/SolarBase/gtk-3.0 themes/SolarBase/index.theme $S/themes/SolarBase/
cp -r icons/SolarBase icons/SolarBase-Cursor $S/icons/
gtk-update-icon-cache -q -f $S/icons/SolarBase
mkdir -p $S/fonts/truetype/solarbase
cp fonts/SolarBaseMono-Bold.ttf $S/fonts/truetype/solarbase/
B=$S/backgrounds/solarbase; mkdir -p $B
cp $T/wallpaper-neon.mp4 $B/neon.mp4; cp $T/wallpaper-neon.png $B/neon.png
cp $T/alt/1-sunset.png $B/sunset.png; cp $T/alt/2-tunnel.png $B/tunnel.png
cp $T/alt/3-blue-screen.png $B/blue-screen.png; cp $T/alt/4-planet.png $B/planet.png
mkdir -p $S/sounds/solarbase; cp $T/sounds/*.wav $S/sounds/solarbase/
mkdir -p $S/plymouth/themes/solarbase
cp splash/*.png splash/solarbase.plymouth splash/solarbase.script $S/plymouth/themes/solarbase/
mkdir -p $S/glib-2.0/schemas; cp package/solarbase/zz_solarbase.gschema.override $S/glib-2.0/schemas/
# the dock: its default settings and icons, the start script, the session's autostart
mkdir -p $S/solarbase/dock/icons $R/usr/libexec/solarbase $R/etc/xdg/autostart
cp -r package/solarbase/dock/theme $S/solarbase/dock/
cp $T/dock-icons/*.svg $S/solarbase/dock/icons/
cp package/solarbase/dock/solarbase-dock $R/usr/libexec/solarbase/
cp package/solarbase/dock/cairo-dock.desktop $R/etc/xdg/autostart/
finish solarbase $R

# ---- Solarpunk Destiny: the river, orchard and solar backgrounds, the monitor card, Atlas's defaults, splash
R=build/solarpunk-destiny; rm -rf $R; S=$R/usr/share; P=package/solarpunk-destiny
B=$S/backgrounds/solarpunk-destiny; mkdir -p $B
cp $T/wallpaper-river.mp4 $B/river.mp4; cp $T/wallpaper-river.png $B/river.png
cp $T/wallpaper-river-back.mp4 $B/river-back.mp4; cp $T/wallpaper-river-back.png $B/river-back.png
cp $T/wallpaper-orchard.mp4 $B/orchard.mp4; cp $T/wallpaper-orchard.png $B/orchard.png
cp $T/wallpaper-orchard-back.mp4 $B/orchard-back.mp4; cp $T/wallpaper-orchard-back.png $B/orchard-back.png
cp $T/wallpaper-solar.mp4 $B/solar.mp4; cp $T/solar.png $B/solar.png; cp $T/solar-mix.png $B/solar-mix.png
mkdir -p $S/solarpunk-destiny/hud; cp destiny/hud/hud.conf destiny/hud/hud.lua destiny/hud/sensors.sh $S/solarpunk-destiny/hud/
mkdir -p $R/etc/xdg/autostart $R/etc/xdg/atlas
cp $P/hud.desktop $R/etc/xdg/autostart/solarpunk-destiny-hud.desktop
cp $P/atlas-layout $R/etc/xdg/atlas/layout; cp $P/atlas-look $R/etc/xdg/atlas/look
mkdir -p $S/plymouth/themes/solarpunk-destiny
cp destiny/splash/*.png destiny/splash/solarpunk-destiny.plymouth destiny/splash/solarpunk-destiny.script $S/plymouth/themes/solarpunk-destiny/
mkdir -p $S/glib-2.0/schemas; cp $P/zz_solarpunk-destiny.gschema.override $S/glib-2.0/schemas/
finish solarpunk-destiny $R

# ---- SolarBase system settings: no Snap, Electron sandbox, shutdown timeout, NetworkManager,
# os-prober, package cache cleanup, daily Flatpak updates, the .deb double-click, the source-line mend
R=build/solarbase-system; rm -rf $R; mkdir -p $R
cp -r package/solarbase-system/etc package/solarbase-system/usr $R/
finish solarbase-system $R
