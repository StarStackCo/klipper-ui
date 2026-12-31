#!/usr/bin/env bash
# Runs ON the Pi. Prints the IDs that identify one S1 for the unit register (S1 Unit Register.xlsx).
#   unit-id.sh              print the serial and every ID that survives updates, plus the versions
#   unit-id.sh --set S1-10001   write the serial once (refuses to change an existing one)
# From the PC (serial first time): PI_HOST=biqu@<ip> scripts/pi.sh "set -- --set S1-10001; $(cat scripts/unit-id.sh)"
# The serial lives in $STATE/serial, outside the git config, so updates and deploy-cfg.sh never touch it.
STATE="${STARSTACK_STATE:-/var/lib/starstack}"
FILE="$STATE/serial"

if [ "$1" = "--set" ]; then
  new="$2"
  case "$new" in S1-[0-9][0-9][0-9][0-9][0-9]) ;; *) echo "Serial must look like S1-10001" >&2; exit 2 ;; esac
  if [ -s "$FILE" ]; then
    old=$(cat "$FILE")
    [ "$old" = "$new" ] && { echo "Serial already $old"; exit 0; }
    echo "Refused: this unit already has serial $old. Never change a serial; if it is truly wrong, edit $FILE by hand and log it." >&2
    exit 3
  fi
  mkdir -p "$STATE" && printf '%s\n' "$new" > "$FILE" || { echo "Could not write $FILE" >&2; exit 1; }
  echo "Serial set to $new"
  exit 0
fi

val() { [ -n "$2" ] && echo "$1: $2" || echo "$1: (not found)"; }
# SoC chip ID: the device tree's serial-number (BTT CB1, read 2026-12-15); /proc/cpuinfo has none there
soc=$(tr -d '\0' < /proc/device-tree/serial-number 2>/dev/null)
[ -z "$soc" ] && soc=$(sed -n 's/^Serial[^:]*: *//p' /proc/cpuinfo 2>/dev/null | head -n1)
# Board ID: the USB serial the RP2040 reports (from its flash chip), read from the by-id name Klipper uses
board=$(ls /dev/serial/by-id 2>/dev/null | sed -n 's/^usb-[A-Za-z0-9]*_rp2040_\(.*\)-if00$/\1/p' | head -n1)
cfgrepo=$(readlink -f ~/printer_data/config/starstack_s1_common.cfg 2>/dev/null | sed 's|/config/[^/]*$||')
mcuver=$(curl -s -m 5 'http://localhost:7125/printer/objects/query?mcu' 2>/dev/null | sed -n 's/.*"mcu_version": *"\([^"]*\)".*/\1/p' | head -n1)

val serial "$(cat "$FILE" 2>/dev/null)"
val soc_id "$soc"
val board_id "$board"
val board_firmware "$mcuver"
val machine_id "$(cut -c1-12 /etc/machine-id 2>/dev/null)"
val mac_eth "$(cat /sys/class/net/end0/address /sys/class/net/eth0/address 2>/dev/null | head -n1)"
val mac_wlan0 "$(cat /sys/class/net/wlan0/address 2>/dev/null)"
val hostname "$(hostname)"
val printer_type "$(cat "$STATE/printer" 2>/dev/null)"
val klipper_ui "$([ -n "$cfgrepo" ] && git -C "$cfgrepo" describe --tags --always --dirty 2>/dev/null)"
val klipper "$(git -C ~/klipper describe --tags --always 2>/dev/null)"
