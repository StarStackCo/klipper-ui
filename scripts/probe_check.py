#!/usr/bin/env python3
"""Z homing check for the S1 (D-141, B-24).
Runs ON THE PI: scripts/pi.sh 'python3 -' < scripts/probe_check.py
Self-test of the pass/fail logic (any PC): python scripts/probe_check.py --selftest
Touchscreen (KlipperScreen fork, ss_probe_check): --json, no prompt, last line is
{"ok": bool, "reason": str} and the screen shows its own page and fix steps (same wording).
Parts: --part1 is the full home, a baseline home at the check spot (X of _HOME_SPOT, Y CHECK_Y) and the homes from Z 10 and 40; --part2 is the home from near the
top, run only after the user said the first touch reached the bed (D-141 review: if the first
home fired in mid-air and the next ones fired at the same height, the top lift would hit the top).
With neither, both run back to back: only with someone watching the first touch, hand near STOP.

Nozzle at a steady clean_temp (_PROBE_HOT), a full home, then at the check spot (_HOME_SPOT's X, Y CHECK_Y) Z homes once more as the baseline and
then from Z 10, 40 and TOP_MARGIN below position_max (user: long descents caused misses and mid-air
triggers, D-134, D-140). Each home must travel as far down as the motor steps say the head went up,
so its zero lands within LIMIT_MM of the one before: a mid-air trigger stops short. The steps keep
the lifts small until the first home is confirmed (Run 24: lifts from false, mid-air zeros drove
the head into the top, and a probe agrees with a home that fired at the same height).
After each home a PROBE at 5 mm/s must also read Z 0 within LIMIT_MM. Stops at the first failure
and shows the user a prompt on the touchscreen and Mainsail. Uses the configured homing_speed; never runs
while printing. The first home is the baseline: only a person can see that it touched the bed."""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request

API = "http://localhost:7125"
STEPS = [10, 40]  # checked homes before the top one; each lift starts from a home already checked
TOP_MARGIN = 15  # top home from 15 below position_max (165 → Z 150, + the override's 3 mm lift)
LIMIT_MM = 0.1  # Run 23: good homes at 5 mm/s 0.000 to 0.025 apart; bad ones 0.3 to 1.1 or a miss
CHECK_Y = 90  # the checks run mid-bed, not at _HOME_SPOT's back edge (user 2026-12-15)
LIFT = "F300"  # D-109: Z moves up at 5 mm/s, faster hits the frame resonance

# same wording as the touchscreen's (fork ks_includes/ss_probe_check.py FIX); keep them matched
FAIL_TEXT = [
    "1. Ensure the nozzle and bed are clean.",
    "2. Ensure the toolhead wire is tightly secured at both ends.",
]


def judge(results):
    """results: list of (height, probe z, zero shift, error or None). Returns (ok, reason).
    shift: how far this home's zero sits above the last one, from motor steps (+ = fired early)."""
    for h, z, shift, err in results:
        if err:
            return False, "From Z %d: %s" % (h, err)
        if abs(shift) > LIMIT_MM:
            kind = "in mid-air, %.2f mm early" % shift if shift > 0 else "%.2f mm late" % -shift
            return False, "From Z %d the nozzle homed %s" % (h, kind)
        if abs(z) > LIMIT_MM:
            # last_z_result is where it fired: a mid-air trigger reads high, a late one low (B-23)
            kind = "triggered %.2f mm above the bed" % z if z > 0 else "triggered %.2f mm late" % -z
            return False, "From Z %d the probe %s" % (h, kind)
    return True, "Homed from %s mm, probe read %s" % (
        ", ".join(str(r[0]) for r in results), ", ".join("%.3f" % r[1] for r in results))


def shift_mm(before, after, spm, sign):
    """(Z, steps) before and after a home: real move from the steps minus the move Klipper reports."""
    return round(sign * (after[1] - before[1]) / spm - (after[0] - before[0]), 3)


def selftest():
    assert judge([(5, 0.02, 0.01, None), (10, -0.03, -0.02, None)])[0]
    assert not judge([(5, 0.02, 0.0, None), (10, 0.4, 0.0, None)])[0]  # probe fired early
    assert "above the bed" in judge([(10, 0.4, 0.0, None)])[1]
    assert "late" in judge([(10, -1.1, 0.0, None)])[1]  # Run 23: one read -1.11
    assert not judge([(40, 0.0, None, "No trigger on stepper_z after full movement")])[0]
    # Run 24: home and probe both fired in the air, so the probe alone read 0.018
    assert "mid-air" in judge([(20, 0.018, 21.5, None)])[1]
    # override lifts 3 then homes, ends at Z 3: from Z 5 that is 2 mm down
    assert shift_mm((5.0, 10000), (3.0, 10000 + 3200), 1600, -1) == 0.0  # 2 mm of steps: on the bed
    assert shift_mm((5.0, 10000), (3.0, 10000 - 1600), 1600, -1) == 3.0  # went up 1 mm: fired early
    print("selftest ok")


def get(path):
    with urllib.request.urlopen(API + path, timeout=30) as r:
        return json.load(r)["result"]


def gcode(script):
    """Runs G-code and waits for it to finish. Returns None or Klipper's error message.
    Sends nothing once a print has started: its G-code would mix with ours (M104 S0 included)."""
    try:
        state = get("/printer/objects/query?print_stats=state")["status"]["print_stats"]["state"]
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


def pos():
    """(toolhead Z, stepper_z step count) from GET_POSITION's reply in Moonraker's G-code store."""
    t = time.time() - 0.5
    # M400 first: Moonraker returns once a move is queued, and the step count lags until it runs
    if gcode("M400\nGET_POSITION"):
        raise RuntimeError("GET_POSITION failed")
    text = "\n".join(m["message"] for m in get("/server/gcode_store?count=30")["gcode_store"]
                     if m["time"] >= t)
    return (float(re.findall(r"toolhead: X:\S+ Y:\S+ Z:(-?[\d.]+)", text)[-1]),
            int(re.findall(r"mcu: .*stepper_z:(-?\d+)", text)[-1]))


def status(obj, field):
    return get("/printer/objects/query?%s=%s" % (obj, field))["status"][obj][field]


def prompt_fail(reason):
    # RESPOND MSG is double quoted: keep double quotes and | out of the text
    reason = reason.replace('"', "'").replace("|", "/")
    lines = ["action:prompt_begin Probe check failed", "action:prompt_text " + reason]
    lines += ["action:prompt_text " + t for t in FAIL_TEXT]
    lines += ["action:prompt_footer_button OK|RESPOND TYPE=command MSG=action:prompt_end|error",
              "action:prompt_show"]
    gcode("\n".join('RESPOND TYPE=command MSG="%s"' % l for l in lines))


def main():
    state = status("print_stats", "state")
    if state in ("printing", "paused"):
        reason = "Printer is %s: run the probe check when it is idle." % state
        if "--json" in sys.argv:
            print(json.dumps({"ok": False, "reason": reason}), flush=True)
        sys.exit(reason)
    bed = get("/printer/objects/query?heater_bed")["status"]["heater_bed"]
    print("Bed %.0f °C, target %.0f (a heating bed caused a miss in Run 23)" % (
        bed["temperature"], bed["target"]), flush=True)
    cfg = status("configfile", "settings")["stepper_z"]
    spm = cfg["microsteps"] * cfg.get("full_steps_per_rotation", 200) / cfg["rotation_distance"]
    t0 = time.time()
    part = "1" if "--part1" in sys.argv else "2" if "--part2" in sys.argv else ""
    top = [int(cfg["position_max"]) - TOP_MARGIN]
    if part == "2" and "z" not in status("toolhead", "homed_axes"):
        err = "Z isn't homed: run part 1 first"
    else:  # part 2 keeps part 1's zero: no full home, only back to the check spot
        # X of this printer's homing spot (printer.cfg _HOME_SPOT, D-174), Y CHECK_Y. The bed is
        # not flat (a saved mesh: center 0.2 to 0.3 mm off the edges, limit 0.1), so the baseline
        # home is repeated here: the shift check compares homes at the same place
        spot = get("/printer/objects/query?gcode_macro%20_HOME_SPOT")["status"].get("gcode_macro _HOME_SPOT") or {}
        first = part != "2"
        err = gcode("_PROBE_HOT\n" + ("G28\n" if first else "") + "G90\nG0 X%s Y%s F6000" % (
            spot.get("x", 45), CHECK_Y) + ("\nG28 Z" if first else ""))
    results = [(0, 0.0, 0.0, ("first home: " if part != "2" else "") + err)] if err else []
    try:
        check_heights(results, spm, err, {"1": STEPS, "2": top}.get(part, STEPS + top))
    except Exception as e:  # GET_POSITION or the store failed: a failed check, still cleaned up
        results.append((0, 0.0, 0.0, "stopped: %s" % e))
    ok, reason = judge(results)
    if ok:
        gcode("G0 Z10 %s" % LIFT)
    gcode("M104 S0")
    print("%s in %d s: %s" % ("PASS" if ok else "FAIL", time.time() - t0, reason), flush=True)
    if "--json" in sys.argv:
        print(json.dumps({"ok": ok, "reason": reason}), flush=True)
    elif ok:
        print("Only a pass if you saw the nozzle touch the bed on the first home.", flush=True)
        gcode('RESPOND MSG="Probe check passed: %s"' % reason)
    else:
        prompt_fail(reason)
    sys.exit(0 if ok else 1)


def check_heights(results, spm, err, heights):
    for h in heights if not err else []:
        p0 = pos()
        err = gcode("G0 Z%d %s" % (h, LIFT))
        p1 = pos()
        sign = 1 if (p1[1] - p0[1]) * (p1[0] - p0[0]) > 0 else -1  # stepper count direction vs +Z
        err = err or gcode("G28 Z")
        shift = 0.0 if err else shift_mm(p1, pos(), spm, sign)
        if not err and abs(shift) <= LIMIT_MM:
            err = gcode("PROBE")
        z = float(status("probe", "last_z_result")) if not err and abs(shift) <= LIMIT_MM else 0.0
        results.append((h, z, shift, err))
        print("    Z %d: %s" % (h, err or "zero moved %+.3f mm, probe %.3f" % (shift, z)), flush=True)
        if not judge(results)[0]:
            break  # a miss leaves Z unhomed; after a mid-air home every lift would go too high


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
