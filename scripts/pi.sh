#!/usr/bin/env bash
# Run a command on the BTT Pi over SSH and append the command + reply to a local log.
# Usage: scripts/pi.sh '<command>'
# Log: logs/ssh-YYYY-MM-DD.log (git-ignored: contains network details; PI_LOG_DIR overrides the folder)
# Busy guard: a command that restarts Klipper, Moonraker or KlipperScreen, reboots the Pi, runs
# install.sh or moves a repo's checkout is refused (exit 3) while a print is printing or paused, or when
# the print state can't be read. Only the user sets PI_UNCHECKED_RESTART=1, when Moonraker itself is down.
set -o pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# No default: the router can move both printers, so a default would silently reach the wrong one.
HOST="${PI_HOST:?set PI_HOST, e.g. PI_HOST=biqu@192.168.0.124 (new S1) or biqu@192.168.0.117 (prototype); confirm with curl http://<ip>:7125/printer/info}"
KEY="${PI_KEY:-$HOME/.ssh/klipper_ui_ed25519}"
LOGDIR="${PI_LOG_DIR:-$ROOT/logs}"
LOG="$LOGDIR/ssh-$(date +%F).log"
mkdir -p "$LOGDIR"

# Case-insensitive: Klipper upper-cases G-code, so script=restart is a restart too. Deliberately not matched:
# printer/emergency_stop, which must work during a print, and reads such as machine/update/status or cat install.sh.
# Where a command starts: line start, after ; & | ( {, after then/do/else or the quote of a shell -c string; sudo (with options), nohup, env, setsid,
# time, nice, timeout and VAR=1 may come first. A guard against accidents, not a security boundary: exotic wrappers can still slip by.
CMDPOS='(^|[;&|({]| then| do| else|(ba|z|da)?sh +(-[A-Za-z]+ +)*-[A-Za-z]*c +["'"'"']) *(((/usr/bin/)?sudo( +(-u +[A-Za-z0-9_.-]+|-[A-Za-z]+|--[A-Za-z-]+(=[^ ]*)?|--))*|nohup|exec|command|env|setsid|time|nice( +-n +[0-9]+)?|timeout +[0-9]+|[A-Za-z_]+=[^ ;&|]*) +)*'
RESTARTISH='systemctl[^;&|]*(restart|stop|reload|reboot|poweroff|kill)|(^|[;&| ])(sudo +)?service +[^;&|]*(restart|stop)|script[^;|]*(FIRMWARE_RESTART|RESTART|SAVE_CONFIG)|printer/(firmware_)?restart|server/restart|machine/(reboot|shutdown)|machine/update/(full|system|klipper|moonraker|client|refresh|recover|rollback)|services/(restart|stop)|'"$CMDPOS"'(/usr)?(/s?bin/)?(reboot|shutdown|poweroff|halt)( |;|&|\)|"|'"'"'|$)|'"$CMDPOS"'((((/[^ ;&|]*/)?(ba|z)?sh|source|\.) +[^;&|]*)|(\./|[^ ;&|]*/)?)install\.sh|git[^;&|]* (checkout|switch|reset|pull)( |$)'
# Prints busy (printing or paused), idle (a known idle state), notready (Moonraker's 503: Klipper isn't up, so nothing can
# be printing), unreachable, httpNNN or unknown. Only idle and notready let a restart through.
PROBE='r=$(curl -s -m 5 -w "\n%{http_code}" "http://localhost:7125/printer/objects/query?print_stats") || { echo unreachable; exit 0; }; code=$(echo "$r" | tail -n 1); if [ "$code" = 503 ]; then echo notready; elif [ "$code" != 200 ]; then echo "http$code"; elif echo "$r" | grep -Eq "\"state\": ?\"(printing|paused)\""; then echo busy; elif echo "$r" | grep -Eq "\"state\": ?\"(standby|complete|cancelled|error)\""; then echo idle; else echo unknown; fi'
# bash -n install.sh only syntax-checks, so it is not a restart. Only a one-line command counts: grep reads a second
# line (bash -n x, newline, sudo reboot) as a separate command, so a multi-line command is never exempt.
SYNTAX_ONLY=0
case "$1" in
  *$'\n'*) ;;
  *) if printf '%s' "$1" | grep -Eq '^(ba)?sh +-n +[^;&|]*( +2>&1)?$'; then SYNTAX_ONLY=1; fi ;;
esac
if printf '%s' "$1" | grep -Eiq "$RESTARTISH" && [ "$SYNTAX_ONLY" = 0 ] && [ -z "${PI_UNCHECKED_RESTART:-}" ]; then
  STATE=$(ssh -n -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$HOST" "$PROBE" 2>/dev/null | tr -d '[:space:]')
  if [ "$STATE" != idle ] && [ "$STATE" != notready ]; then
    MSG="Refused: this command restarts or changes something on the Pi and the print state is '${STATE:-unreadable}', not idle. Wait for the print to end."
    { echo "===== $(date '+%F %T')  >>> REFUSED for $HOST"; echo "$1"; echo "----- $MSG"; } >> "$LOG"
    echo "$MSG" >&2
    exit 3
  fi
fi
{
  echo "===== $(date '+%F %T')  >>> SENT to $HOST"
  echo "$1"
  echo "----- <<< REPLY"
} >> "$LOG"
ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$HOST" "$1" 2>&1 | tee -a "$LOG"
rc=${PIPESTATUS[0]}
echo "----- exit code: $rc" >> "$LOG"
exit $rc
