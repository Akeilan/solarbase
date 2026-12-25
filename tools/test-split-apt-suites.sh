#!/bin/sh
# Tests solarbase-system's split-apt-suites (the ubuntu.list mend in its postinst) on sample
# files in a temporary directory. Nothing outside it is touched.
set -u
S="$(cd "$(dirname "$0")/.." && pwd)/package/solarbase-system/usr/libexec/solarbase/split-apt-suites"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T"
fails=0
check() {   # $1 name, $2 expected exit, $3 expected content (file), file is $1
    sh "$S" "$T/$1" >/dev/null; got=$?
    if [ "$got" != "$2" ]; then echo "FAIL $1: exit $got, wanted $2"; fails=$((fails+1)); return; fi
    if ! cmp -s "$1" "$3"; then echo "FAIL $1: content"; diff "$3" "$1"; fails=$((fails+1)); return; fi
    if [ "$2" = 0 ] && ! cmp -s "$1.solarbase.bak" "$1.orig"; then echo "FAIL $1: backup"; fails=$((fails+1)); return; fi
    if [ "$2" = 1 ] && [ -e "$1.solarbase.bak" ]; then echo "FAIL $1: backup made though nothing to mend"; fails=$((fails+1)); return; fi
    sh "$S" "$T/$1" >/dev/null; again=$?
    if [ "$again" != 1 ] || ! cmp -s "$1" "$3"; then echo "FAIL $1: second run changed it"; fails=$((fails+1)); return; fi
    echo "ok   $1"
}
case_() { cat > "$1"; cp -p "$1" "$1.orig"; }

# the file Solar's ISO wrote (orrery distro/live/customize.sh)
case_ iso.list <<'E'
deb http://archive.ubuntu.com/ubuntu noble noble-updates noble-backports main restricted universe multiverse
deb http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
deb-src http://archive.ubuntu.com/ubuntu noble noble-updates noble-backports main restricted universe multiverse
deb-src http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
E
cat > iso.want <<'E'
deb http://archive.ubuntu.com/ubuntu noble main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-updates main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-backports main restricted universe multiverse
deb http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
deb-src http://archive.ubuntu.com/ubuntu noble main restricted universe multiverse
deb-src http://archive.ubuntu.com/ubuntu noble-updates main restricted universe multiverse
deb-src http://archive.ubuntu.com/ubuntu noble-backports main restricted universe multiverse
deb-src http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
E
chmod 640 iso.list; cp -p iso.list iso.list.orig
check iso.list 0 iso.want
[ "$(stat -c %a iso.list)" = 640 ] && echo "ok   iso.list keeps its mode" || { echo "FAIL iso.list mode"; fails=$((fails+1)); }

case_ correct.list <<'E'
deb http://archive.ubuntu.com/ubuntu noble main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-updates main restricted universe multiverse
deb http://archive.ubuntu.com/ubuntu noble-backports main restricted universe multiverse
deb http://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
E
check correct.list 1 correct.list.orig

case_ deb822.sources <<'E'
Types: deb
URIs: http://archive.ubuntu.com/ubuntu
Suites: noble noble-updates noble-backports
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
E
check deb822.sources 1 deb822.sources.orig

printf '%s\n' "# deb http://archive.ubuntu.com/ubuntu noble noble-updates noble-backports main" \
  "   #deb-src http://archive.ubuntu.com/ubuntu noble noble-updates main" "" \
  "deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://de.archive.ubuntu.com/ubuntu/ noble noble-updates main universe # German mirror" \
  "	deb	https://mirror.example.org/ubuntu	noble-updates noble-backports	main restricted" \
  "deb [trusted=yes] file:/srv/repo ./" | case_ mixed.list
printf '%s\n' "# deb http://archive.ubuntu.com/ubuntu noble noble-updates noble-backports main" \
  "   #deb-src http://archive.ubuntu.com/ubuntu noble noble-updates main" "" \
  "deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://de.archive.ubuntu.com/ubuntu/ noble main universe # German mirror" \
  "deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] http://de.archive.ubuntu.com/ubuntu/ noble-updates main universe" \
  "deb https://mirror.example.org/ubuntu noble-updates main restricted" \
  "deb https://mirror.example.org/ubuntu noble-backports main restricted" \
  "deb [trusted=yes] file:/srv/repo ./" > mixed.want
check mixed.list 0 mixed.want

printf '%s\n' "# only comments" "#deb http://archive.ubuntu.com/ubuntu noble noble-updates main" | case_ comments.list
check comments.list 1 comments.list.orig

printf '%s\n' "deb http://archive.ubuntu.com/ubuntu noble noble-updates main restricted" \
  "deb http://archive.ubuntu.com/ubuntu noble-updates main restricted" | case_ dup.list
printf '%s\n' "deb http://archive.ubuntu.com/ubuntu noble main restricted" \
  "deb http://archive.ubuntu.com/ubuntu noble-updates main restricted" > dup.want
check dup.list 0 dup.want

printf '%s\n' "deb http://deb.debian.org/debian bookworm bookworm-updates main contrib" \
  "deb http://archive.ubuntu.com/ubuntu noble noble-updates" | case_ other.list
printf '%s\n' "deb http://deb.debian.org/debian bookworm main contrib" \
  "deb http://deb.debian.org/debian bookworm-updates main contrib" \
  "deb http://archive.ubuntu.com/ubuntu noble noble-updates" > other.want
check other.list 0 other.want

sh "$S" "$T/missing.list"; [ $? = 1 ] && echo "ok   missing file" || { echo "FAIL missing file"; fails=$((fails+1)); }
left=$(ls -a | grep -c 'solarbase-new' || true)
[ "$left" = 0 ] && echo "ok   no temporary files left" || { echo "FAIL temporary files left"; fails=$((fails+1)); }
echo "$fails failed"; [ "$fails" = 0 ]
