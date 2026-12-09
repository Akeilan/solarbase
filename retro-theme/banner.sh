# Retro boot banner for interactive GNOME Terminal sessions
if [[ $- == *i* && -n "$GNOME_TERMINAL_SCREEN" && -z "$RETRO_BANNER_SHOWN" ]]; then
  export RETRO_BANNER_SHOWN=1
  _mem=$(awk '/MemTotal/{printf "%d", $2/1024/1024+0.5}' /proc/meminfo)
  _free=$(df -h --output=avail "$HOME" | tail -1 | tr -d ' ')
  _w=$(tput cols 2>/dev/null || echo 80)
  _c() { printf "%*s\n" $(( (${#1} + _w) / 2 )) "$1"; }
  echo
  _c "**** MINT VISION BASIC V3 ****"
  echo
  _c "${_mem}G RAM SYSTEM  ${_free} BYTES FREE"
  echo
  echo "READY."
  unset _mem _free _w; unset -f _c
fi
