#!/bin/sh
# Tests solarbase-system's drop-mmdebstrap-apt-conf (in its postinst) on sample files in a
# temporary directory. Nothing outside it is touched.
set -u
S="$(cd "$(dirname "$0")/.." && pwd)/package/solarbase-system/usr/libexec/solarbase/drop-mmdebstrap-apt-conf"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T"
fails=0
check() {   # $1 name, $2 expected exit, $3 "gone" or "kept"
    rm -f "$1.orig"; [ -e "$1" ] && cp -p "$1" "$1.orig"
    sh "$S" "$T/$1" >/dev/null 2>&1; got=$?
    if [ "$got" != "$2" ]; then echo "FAIL $1: exit $got, wanted $2"; fails=$((fails+1)); return; fi
    if [ "$3" = gone ] && [ -e "$1" ]; then echo "FAIL $1: still there"; fails=$((fails+1)); return; fi
    if [ "$3" = kept ] && [ -e "$1.orig" ] && ! cmp -s "$1" "$1.orig"; then echo "FAIL $1: changed"; fails=$((fails+1)); return; fi
    if [ "$3" = kept ] && [ -e "$1.orig" ] && [ ! -e "$1" ]; then echo "FAIL $1: removed"; fails=$((fails+1)); return; fi
    echo "ok   $1"
}
# what the ISO build wrote (orrery distro/build-iso.sh's two --aptopt options)
printf 'Apt::Install-Recommends "true";\nAcquire::Languages "none";\n' > build
check build 0 gone
# a second run finds nothing
check build 1 kept
# changed by someone: kept
printf 'Apt::Install-Recommends "true";\nAcquire::Languages "none";\nAcquire::http::Proxy "http://p:3128";\n' > extra
check extra 1 kept
printf 'Acquire::Languages "none";\n' > one-line
check one-line 1 kept
printf 'Apt::Install-Recommends "true";\nAcquire::Languages "none";' > no-newline
check no-newline 1 kept
printf 'Acquire::Languages "none";\nApt::Install-Recommends "true";\n' > swapped
check swapped 1 kept
: > empty
check empty 1 kept
# a link to the build's content is left alone (not the build's file)
printf 'Apt::Install-Recommends "true";\nAcquire::Languages "none";\n' > target
ln -s target link
check link 1 kept
[ -e target ] && echo "ok   link target kept" || { echo "FAIL link target removed"; fails=$((fails+1)); }
check missing 1 kept
[ "$fails" = 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
