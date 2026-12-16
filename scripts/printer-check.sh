#!/usr/bin/env bash
# Confirm the printer at an address is the one you mean, by the hostname Moonraker reports.
# Usage: scripts/printer-check.sh <ip> new|prototype     (also starstack-s1 or starstack-s1-prototype)
# Exit 0 only when the hostname matches. 1 = wrong printer or no answer, 2 = bad arguments.
# Read-only: one GET of /printer/info. Used by the print-job skill before slicing, uploading or starting.
set -u
IP="${1:-}"; WANT="${2:-}"
usage() { echo "usage: printer-check.sh <ip> new|prototype" >&2; exit 2; }
printf '%s' "$IP" | grep -Eq '^[0-9]{1,3}(\.[0-9]{1,3}){3}$' || usage
case "$WANT" in
  new|starstack-s1) NAME=starstack-s1 ;;
  prototype|proto|starstack-s1-prototype) NAME=starstack-s1-prototype ;;
  *) usage ;;
esac
if ! REPLY=$(curl -s -m 5 "http://$IP:7125/printer/info") || [ -z "$REPLY" ]; then
  echo "NO ANSWER from $IP: the router may have moved the printer. Ask the user for its address."; exit 1
fi
GOT=$(printf '%s' "$REPLY" | grep -o '"hostname": *"[^"]*"' | head -1 | sed 's/.*: *"\(.*\)"$/\1/')
if [ "$GOT" = "$NAME" ]; then echo "ok: $IP is $GOT"; exit 0; fi
echo "WRONG PRINTER: $IP says '${GOT:-no hostname}', wanted '$NAME'. Ask the user for the current address."; exit 1
