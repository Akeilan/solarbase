#!/bin/bash
# Prints one value for the satellite-feed HUD. Usage: sensors.sh cpu|igpu|nvme|wifi|gpu
export LC_ALL=C
case "$1" in
  cpu)  sensors 2>/dev/null | awk '/^Tctl:/{gsub(/[+°C]/,"",$2); printf "%.1f", $2; exit}' ;;
  igpu) sensors 2>/dev/null | awk '/^edge:/{gsub(/[+°C]/,"",$2); printf "%.1f", $2; exit}' ;;
  nvme) sensors 2>/dev/null | awk '/^Composite:/{gsub(/[+°C]/,"",$2); printf "%.1f", $2; exit}' ;;
  wifi) sensors 2>/dev/null | awk '/^mt7921/{f=1} f&&/^temp1:/{gsub(/[+°C]/,"",$2); printf "%.1f", $2; exit}' ;;
  gpu)  nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,power.draw --format=csv,noheader,nounits 2>/dev/null \
          | awk -F', ' '{printf "%2d°C  LOAD %3d%%  %5.1fW", $1, $2, $3}' ;;
esac
