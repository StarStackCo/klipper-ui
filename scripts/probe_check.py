#!/usr/bin/env python3
"""Z homing check for the S1 (B-24).
Runs ON THE PI: scripts/pi.sh 'python3 -' < scripts/probe_check.py
Self-test (any PC): python scripts/probe_check.py --selftest
Touchscreen (KlipperScreen fork, ss_probe_check): --json, no prompt, last line is
{"ok": bool, "reason": str}; the screen then asks the user whether the nozzle touched the bed.

One full home with Z at the homing spot's X and Y CHECK_Y (mid-bed), through the one-time Y of
[homing_override] (_HOME_ONCE). Only a person can see that the nozzle reached the bed.

--repeat N (bench, someone watching, hand near STOP): the same home N times. After each one the
Z motor's step count is read at the same Klipper height, so the trigger height is compared with
the first run's; stops at a Klipper error or a difference over LIMIT_MM. --lift Z first raises the
head to Z before each home (when Z is homed), so each round travels there and back. --long skips
_Z_NEAR_BED, so the probe works over the whole way down (bench: does the PZ still fire early?).
Never runs while printing."""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request

API = "http://localhost:7125"
CHECK_Y = 90  # mid-bed, not _HOME_SPOT's back edge (user 2026-12-15)
LIMIT_MM = 0.1  # Run 23: good homes 0.000 to 0.025 apart; bad ones 0.3 to 1.1 or a miss
HOME = "SET_GCODE_VARIABLE MACRO=_HOME_ONCE VARIABLE=y VALUE=%d\n_Z_NEAR_BED\nG28" % CHECK_Y

# same wording as the touchscreen's (fork ks_includes/ss_probe_check.py FIX); keep them matched
FAIL_TEXT = [
    "1. Ensure the nozzle and bed are clean.",
    "2. Ensure the toolhead wire is tightly secured at both ends.",
]


def drift(first, steps, spm):
    """How far this home's trigger sits from the first one's, in mm (motor steps at the same Z)."""
    return round(abs(steps - first) / spm, 3)


def selftest():
    assert drift(10000, 10000, 1600) == 0.0
    assert drift(10000, 10000 - 320, 1600) == 0.2
    assert drift(10000, 10016, 1600) <= LIMIT_MM < drift(10000, 10320, 1600)
    print("selftest ok")


def get(path):
    with urllib.request.urlopen(API + path, timeout=30) as r:
        return json.load(r)["result"]


def status(obj, field):
    return get("/printer/objects/query?%s=%s" % (obj, field))["status"][obj][field]


def gcode(script):
    """Runs G-code and waits for it to finish. Returns None or Klipper's error message.
    Sends nothing once a print has started: its G-code would mix with ours (M104 S0 included)."""
    try:
        state = status("print_stats", "state")
    except Exception:
        state = ""
    if state in ("printing", "paused"):
        print("!!! a print started: probe check stopped", flush=True)
        return "A print started, so the probe check stopped."
    print(">>> " + script.replace("\n", " | "), flush=True)
    req = urllib.request.Request(
        API + "/printer/gcode/script?script=" + urllib.parse.quote(script), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            r.read()
        return None
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get("error", {}).get("message", "HTTP %s" % e.code)
        except ValueError:
            msg = "HTTP %s" % e.code
    except Exception as e:  # Moonraker down or a timeout: report it, never crash past cleanup
        msg = "Moonraker: %s" % e
    print("!!! " + msg, flush=True)
    return msg


def z_steps():
    """stepper_z step count from GET_POSITION's reply in Moonraker's G-code store."""
    t = time.time() - 0.5
    # M400 first: Moonraker returns once a move is queued, and the step count lags until it runs
    if gcode("M400\nGET_POSITION"):
        raise RuntimeError("GET_POSITION failed")
    text = "\n".join(m["message"] for m in get("/server/gcode_store?count=30")["gcode_store"]
                     if m["time"] >= t)
    return int(re.findall(r"mcu: .*stepper_z:(-?\d+)", text)[-1])


def prompt_fail(reason):
    # RESPOND MSG is double quoted: keep double quotes and | out of the text
    reason = reason.replace('"', "'").replace("|", "/")
    lines = ["action:prompt_begin Probe check failed", "action:prompt_text " + reason]
    lines += ["action:prompt_text " + t for t in FAIL_TEXT]
    lines += ["action:prompt_footer_button OK|RESPOND TYPE=command MSG=action:prompt_end|error",
              "action:prompt_show"]
    gcode("\n".join('RESPOND TYPE=command MSG="%s"' % l for l in lines))


def run(times, lift=None, long=False):
    """Home `times` times. Returns (ok, reason)."""
    spm = first = None
    worst = 0.0
    if times > 1:
        cfg = status("configfile", "settings")["stepper_z"]
        spm = cfg["microsteps"] * cfg.get("full_steps_per_rotation", 200) / cfg["rotation_distance"]
    for i in range(1, times + 1):
        up = lift is not None and "z" in status("toolhead", "homed_axes")
        home = HOME.replace("_Z_NEAR_BED\n", "") if long else HOME
        err = gcode("G0 Z%d F300\n" % lift + home if up else home)  # D-109: Z up at 5 mm/s
        if err:
            return False, "Run %d of %d: %s" % (i, times, err)
        if times > 1:
            steps = z_steps()
            first = steps if first is None else first
            d = drift(first, steps, spm)
            worst = max(worst, d)
            print("run %d of %d: trigger %.3f mm from run 1" % (i, times, d), flush=True)
            if d > LIMIT_MM:
                return False, "Run %d of %d: the trigger moved %.3f mm" % (i, times, d)
    if times > 1:
        return True, "%d homes, at most %.3f mm apart from the first" % (times, worst)
    return True, "Homed at Y%d" % CHECK_Y


def main():
    state = status("print_stats", "state")
    if state in ("printing", "paused"):
        reason = "Printer is %s: run the probe check when it is idle." % state
        if "--json" in sys.argv:
            print(json.dumps({"ok": False, "reason": reason}), flush=True)
        sys.exit(reason)
    times = int(sys.argv[sys.argv.index("--repeat") + 1]) if "--repeat" in sys.argv else 1
    lift = int(sys.argv[sys.argv.index("--lift") + 1]) if "--lift" in sys.argv else None
    t0 = time.time()
    try:
        ok, reason = run(times, lift, "--long" in sys.argv)
    except Exception as e:  # GET_POSITION or the store failed: a failed check, still cleaned up
        ok, reason = False, "stopped: %s" % e
    if ok:
        gcode("G0 Z10 F300")  # D-109: Z moves up at 5 mm/s
    gcode("M104 S0")
    print("%s in %d s: %s" % ("PASS" if ok else "FAIL", time.time() - t0, reason), flush=True)
    if "--json" in sys.argv:
        print(json.dumps({"ok": ok, "reason": reason}), flush=True)
    elif not ok:
        prompt_fail(reason)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
