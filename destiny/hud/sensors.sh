#!/bin/sh
# Prints one value for the system monitor, or nothing if this computer hasn't it.
# Usage: sensors.sh cpu|igpu|nvme|gpu|wifi <interface>
export LC_ALL=C
first() { sensors 2>/dev/null | awk -v re="$1" '$0 ~ re {for (i = 2; i <= NF; i++) if ($i ~ /^[+-]?[0-9.]+/) {gsub(/[+°C]/, "", $i); printf "%.1f", $i; exit}}'; }
case "$1" in
  cpu)  v=$(first '^(Tctl|Package id 0|Tdie|CPU):'); [ -n "$v" ] && echo "$v" ;;
  igpu) first '^edge:' ;;
  nvme) first '^Composite:' ;;
  gpu)  command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,power.draw --format=csv,noheader,nounits 2>/dev/null \
          | awk -F', ' 'NR == 1 {printf "%2d°C  LOAD %3d%%  %5.1fW", $1, $2, $3}' ;;
  wifi) for t in /sys/class/net/"$2"/phy80211/hwmon*/temp1_input /sys/class/net/"$2"/device/hwmon/hwmon*/temp1_input; do
          [ -r "$t" ] && awk '{printf "%.1f", $1 / 1000}' "$t" && break
        done ;;
esac
