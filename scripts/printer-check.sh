#!/usr/bin/env bash
# Confirm a printer answers at its network name and is the one you mean, by the hostname Moonraker reports.
# Usage: scripts/printer-check.sh <hostname>   e.g. starstack-s1, starstack-s1-prototype, starstack-s1-bench-test-1
# Exit 0 only when the hostname matches. 1 = wrong printer or no answer, 2 = bad arguments.
# Prints the Orca printer preset for that name: a name containing "prototype" is a prototype, any other
# starstack-s1 or starstack-s1-<name> is a production S1 (D-203).
# Read-only: one GET of /printer/info. Used by the print-job skill before slicing, uploading or starting.
set -u
NAME="${1:-}"; NAME="${NAME%.local}"
usage() { echo "usage: printer-check.sh <hostname>   (starstack-s1 or starstack-s1-<name>)" >&2; exit 2; }
case "$NAME" in *$'\n'*) usage ;; esac
printf '%s' "$NAME" | grep -Eq '^starstack-s1(-[a-z0-9]+)*$' || usage
case "$NAME" in *prototype*) PRESET="StarStack S1 Prototype" ;; *) PRESET="StarStack S1" ;; esac
if ! REPLY=$(curl -s -m 5 "http://$NAME.local:7125/printer/info") || [ -z "$REPLY" ]; then
  echo "NO ANSWER from $NAME.local: it may be off, on another network, or its name didn't resolve. Ask the user."; exit 1
fi
GOT=$(printf '%s' "$REPLY" | grep -o '"hostname": *"[^"]*"' | head -1 | sed 's/.*: *"\(.*\)"$/\1/')
if [ "$GOT" = "$NAME" ]; then echo "ok: $NAME.local is $GOT, preset: $PRESET"; exit 0; fi
echo "WRONG PRINTER: $NAME.local says '${GOT:-no hostname}', wanted '$NAME'. Ask the user."; exit 1
