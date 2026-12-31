# Macro Safety Review: `macros/starstack_macros.cfg` v1.1

**Date:** 2026-10-04 · **Reviewer:** Claude (for user sign-off) · **Status:** approved and released; on the S1 since 2026-10-08. Updated 2026-10-08 for the S1 filament values (D-081) and the S1's own macros (below); v1.1 adds `PRINT_START` (D-089)

## Global checks

| Check | Result | Evidence |
|---|---|---|
| No macro changes `max_temp`, `min_temp`, `min_extrude_temp`, `verify_heater`, endstops or kinematics | ✅ | The file contains no `SET_HEATER`/`verify`/`SET_KINEMATIC_POSITION`. `FORCE_MOVE` and `SET_STEPPER_ENABLE` only on the extruder, plus one exact 10 mm slow Z lift when Z is not homed, (walk-away load grabs 15 mm cold, well short of the hot end; motor off so the gear turns by hand) and one exact 10 mm slow Z lift when Z is not homed (`_SS_FIL_LIFT`: idle only, never printing or paused; once until Z is homed again and not after a homed lift in the same change; Z stays unhomed; direction up, confirmed by the user 2026-12-15), checked by `tools/check_macros.py` (D-116). `SET_VELOCITY_LIMIT` and `M204` appear only in the Silent wrappers, which can only lower the limits (v1.2, D-101) |
| Highest temperature any macro requests | ✅ 240 °C nozzle / 80 °C bed | `_SS.materials`. Klipper rejects anything above `max_temp` anyway |
| No blocking heat waits (M109, M190, TEMPERATURE_WAIT) | ✅ | Cold nozzle → start heating + message, never a stuck queue. `PRINT_START` waits with the file paused and a 1 s timer, so Cancel always runs at once (D-089). Exceptions, all in `config/s1_common.cfg` and idle only: `NOZZLE_CLEAN` by hand (`M109`), `_PROBE_HOT` (`TEMPERATURE_WAIT` for a steady 150 °C before idle Z homing, or the material's smush temp before an idle bed mesh, B-19) and `NOZZLE_SMUSH` (waits at Z3 until a nozzle hotter than 200 °C is under it; only when the target is already 200 °C or lower, so it can't wait for a heater that is held hot); all skip the wait during a print or pause |
| Heater that never gets to temperature | ✅ | Each `PRINT_START` heating step has 10 min (`start_heat_timeout`), then the print is canceled with a message. Klipper's `verify_heater` still catches real faults sooner |
| Macro names Klipper can call | ✅ | `check_macros.py` rejects names like `_S1_X` (letters then a digit), which Klipper reads as command `_S1` (D-089) |
| Cold extrusion | ✅ | `LOAD`/`UNLOAD` only extrude when within 5 °C of target. `PURGE_MORE` checks `can_extrude`. Klipper's `min_extrude_temp` still applies underneath |
| Filament moves while printing | ✅ blocked | `print_stats.state == 'printing'` → error. Allowed when **paused** (runout / colour change) |
| Heater left on after an abandoned filament change | ✅ | `_SS_FIL_TIMEOUT` turns the nozzle off after 300 s unless printing/paused. `FILAMENT_DONE` and `COOL_DOWN` cancel it. `[idle_timeout]` is a second layer |
| Max extrude length per move | ✅ 100 mm | Unload 100 mm, load 50 + purge 60 (two moves). Below `max_extrude_only_distance` (S1: 500, bench: 150) |
| Flow limits | ✅ 40–120 % | `SET_FLOW` clamps. `FLOW_ADJUST` goes through `SET_FLOW` |
| Speed presets | ✅ | `M220` (50/100/125/150 %). Silent also caps velocity, acceleration and corner speed below the config values; the others restore the config values, never above them (D-101) |
| Preheat / cool down during a print | ✅ blocked | Prevents a mis-tap from changing or killing a running print (use Tune instead) |
| G-code state left changed | ✅ | Every extrude is wrapped in `SAVE_GCODE_STATE`/`RESTORE_GCODE_STATE` (relative E mode doesn't leak into prints) |
| Runout | ✅ | `pause_on_runout` pauses first (Klipper), then `_SS_RUNOUT` records "NONE" loaded and shows a message |

## Per macro

| Macro | Button | What it can do | Risk | Mitigation |
|---|---|---|---|---|
| `SPEED_SILENT/NORMAL/FAST/DRAFT` | Speed chips | M220 50–150 %; Silent caps velocity/accel/corners (D-101) | Low | Machine limits still apply; caps only lower them |
| `SET_FLOW`, `FLOW_ADJUST` | Flow ±1/±5 | M221 | Low | Clamped 40–120 % |
| `PREHEAT[_PLA/_PETG/_TPU]` | Preheat | M104/M140 ≤ 240/80 (TPU bed 50, D-082) | Low | Blocked while printing. idle_timeout |
| `COOL_DOWN` | Cool down | Heaters + fan off | Low | Blocked while printing |
| `_Z_NEAR_BED` | `PRINT_START` before `G28 Z`, `scripts/probe_check.py` | With X, Y and Z homed and Z above 10: moves over the homing spot, then down to Z10 | Medium | Does nothing when a height is unknown; goes down at the homing spot (the self-check: mid-bed), so the bed must be clear: the move does not probe and would not stop on a part |
| `_HOME_ONCE` (read by `[homing_override]`) | `scripts/probe_check.py` before `G28` | Moves the next Z home to another Y (the self-check: Y90, mid-bed), then clears itself | Medium | One-shot; X stays the homing spot's; a normal G28 and prints home at `_HOME_SPOT` |
| `LOAD_FILAMENT` | Load | Heat + 110 mm extrude (50 + 60 purge); when idle, first lifts Z by 10 mm via `_SS_FIL_LIFT`: Z homed, capped at Z max, 10 mm/s, G-code state restored; Z not homed, `FORCE_MOVE` 10 mm at 5 mm/s with no top check, once until Z is homed again (risk: near the top it can stall the Z motor; the once-only flag limits it) | Medium | Temperature gate, state gate, timeout |
| `PURGE_MORE` | Purge more | 60 mm extrude | Low | `can_extrude`, state gate |
| `UNLOAD_FILAMENT` | Unload | Heat, tip forming (`_SS_FORM_TIP`, D-125), 100 mm retract | Medium | Temperature gate, state gate, timeout |
| `FILAMENT_DONE` | Done | Nozzle heater off (unless paused) | Low | — |
| `_SS_RUNOUT` | (sensor) | Records state, message | Low | Klipper already paused |
| `PRINT_START` (+ `_SS_START_STEP`, `_SS_START_MESH`, `_SS_START_TICK`) | Slicer start G-code | Bed/nozzle to the slicer's temperatures, home, `NOZZLE_CLEAN WAIT=0`, bed mesh, park at X0 Y0 Z15 | Medium | Only runs inside a print file. Needs both temperatures (else the print stops with an error); the clean step reads `NOZZLE_CLEAN.smush_temp` with a default, so a Pi whose printer.cfg has not been deployed yet still starts prints (release review). Pauses with `PAUSE_BASE` (no moves); resumes in place (`PAUSE_STATE` re-saved, so no move back to the pre-homing position). Time limit per heating step. Cancel works at any step |
| `_SS_RESUME_GUARD` | RESUME (via the printer's resume macro) | Refuses RESUME while `PRINT_START` is getting ready | Low | Stops a resume into an unhomed, cold start |
| `M600` | (slicer color change) | Calls Mainsail's `PAUSE` (retract + park) | Low | No heating or extrusion of its own. Ignored if already paused. Resume reheats via the UI or Mainsail's RESUME |

## Things to tune/verify on the real printer (Phase 3.5)
- ✅ `load_mm` 50, `purge_mm` 60, `unload_mm` 100: the values from the S1's old working macros (D-081).
- ✅ `max_extrude_only_distance` 500 in the S1 config.
- TPU load speed (120 mm/min): not tried with TPU yet.

## S1 printer macros (`config/s1_common.cfg`, D-081, D-174)

Since D-174 these macros live once in `config/s1_common.cfg`, shared by every S1; each printer's `printer.cfg` (`config/s1/` standard, `config/s1-proto/` prototype) sets only its coordinates: `NOZZLE_CLEAN` brush and park, `_CLIENT_VARIABLE` park, and the new `_HOME_SPOT` (Z homing spot and the box inside which Z homes in place, read by `[homing_override]`; values only, no commands). Coordinates below are the prototype's; the standard's are all measured (Run 26 parts 6 and 7): homing spot X60 Y186 (D-186), clean spot X131 Y186, brush X92 Y188.5 Z2.0. The split was checked against v1.6: all 185 options equal except the homing rewrite, and `[homing_override]` renders the same G-code in 700 states.

These live in the printer config, not in the StarStack macros, because they are specific to the S1's hardware.
`NOZZLE_CLEAN` may wait for heat (`M109`) when run by hand; `PRINT_START` calls it with `WAIT=0` and waits without blocking.
`_PROBE_HOT` may wait for heat only when no print is running or paused (B-19, D-131).

| Macro | Called by | What it can do | Risk | Mitigation |
|---|---|---|---|---|
| `[homing_override]` | G28 | Lift 3 mm, sensorless X/Y, move to the printer's `_HOME_SPOT` (prototype X45 Y185, was X133 Y185, D-143; standard X60 Y182 since 2026-12-14, was Y186 and X56), Z on the PZ probe | Medium | User's macro; changed only as noted here. Z motor current lowered while probing (probe `activate_gcode`). Z homing calls `_PROBE_HOT` first and `_PROBE_HOT_END` after (D-131); when idle and the heater isn't holding steady at `clean_temp` or hotter, it sets `clean_temp` (`M104`, no wait) before homing X and Y, so the nozzle gets there meanwhile, and then calls `_PROBE_HOT FORCE=1` so the full wait and 15 s hold run even if the nozzle just arrived (D-180). Both 3 mm lifts at 5 mm/s (F300), like D-109's Z lifts (D-142). `G28 Z` alone homes where the head is inside the `_HOME_SPOT` box, or within 2 mm in X and Y of the homing spot or `NOZZLE_CLEAN`'s park spot (both on the new S1's back flanges, outside its 180 x 180 box, user); anywhere else, on a full `G28`, when X or Y homes in the same command (`G28 X Z`: the head position is read before X homes, so it would have probed at X193, past the plate; review 2026-12-05, user), or with X/Y unhomed it goes to the homing spot first (user). `NOZZLE_CLEAN` sets `stay_down` for its re-home; this macro clears the flag first thing and then skips its final lift to Z3, so the tip stays on the bed to cool (user 2026-12-14). Rendered for 13 head positions; the prototype (both spots inside its box) is unchanged |
| `_PROBE_HOT` / `_PROBE_HOT_END` | Z homing, `BED_MESH_CALIBRATE` | Idle: nozzle to `clean_temp` 150 °C (or `TEMP=`: the bed mesh passes the material's smush temp with `FORCE=1`, so it cools even from a steady hotter nozzle), wait for 148 to 152 °C, hold 15 s, then put the old target back. Does nothing when the heater holds steady (within 2 °C) at a target of 150 °C or hotter: no cooling a preheat. Hot but cooling or still heating gets the 150 °C wait (D-180: a home while cooling set Z0 about 0.18 mm off) | Low | Never while printing or paused. Highest target it sets is 150 °C from homing, or the material's smush temp from the bed mesh (PETG 180 °C). If homing or the smush fails, `_PROBE_HOT_END` doesn't run and the nozzle stays at that temperature until `[idle_timeout]` (15 min). `verify_heater` still applies |
| `BED_MESH_CALIBRATE` (wraps `BED_MESH_CALIBRATE_BASE`) | Touchscreen, Mainsail, `PRINT_START` | Same mesh. Idle: `M104` to the material's smush temp first, then `NOZZLE_SMUSH REST=1` (a tip hotter than 200 °C waits at Z3 until it is under 200 °C, then rests on the bed), `_PROBE_HOT TEMP=` the loaded material's `smush_temp` `FORCE=1` (cools to it, overriding D-180's probe-as-it-is for the mesh only), `NOZZLE_SMUSH`, then the mesh; adds `PROBE_COUNT` from `mesh_points`; `METHOD=manual` passes straight through | Low | Passes every parameter on (`rawparams`), so `ADAPTIVE=1` still works. Idle it sets the nozzle target (and restores it after the mesh). Inside a print it adds no heating or smush (D-131, `PRINT_START` does them). A failed smush stops the mesh before it starts |
| `NOZZLE_CLEAN` | `PRINT_START` (`WAIT=0`), or by hand | Wipe on the brush at Z 1.2, re-home Z at the park spot (new S1 X131 Y182, prototype X133 Y185; was X45 Y185, D-143), park at Z 0, wait for 150 °C or `TEMP=` (`PRINT_START` passes the material's `smush_temp`) (not with `WAIT=0`) | Medium | User's working macro; only the `WAIT` option added (D-089). Homes first if needed. Brush position confirmed by the user. The re-home leaves the tip on the bed (`stay_down`, one-shot: `[homing_override]` skips its Z3 lift and clears the flag first, so a failed home can't leave it set), so the nozzle doesn't lift and drop while it oozes and cools (user 2026-12-14) |
| `NOZZLE_SMUSH` (+ `_SMUSH`, `_SMUSH_POINT`, `_SMUSH_RECORD`, `_SMUSH_END`) | `PRINT_START` (before the mesh), idle `BED_MESH_CALIBRATE` | Lift 3 mm, go to `NOZZLE_CLEAN`'s park spot, tip down to Z0 to cool on the bed; then up to 10 single probes 2.5 mm apart to the right of it (same farthest point as 5 at 5 mm), lifting 3 mm between points, until 3 readings in a row agree within 0.05 mm; stops before the brush when it lies to the right, else 5 mm before the bed edge (`_HOME_SPOT.bed_x_max`). `REST=1` only rests the tip on the bed | Medium | Refused while printing (`PRINT_START` runs it with the print paused). Homes first if needed. Probes along the park spot's Y: new S1 X133.5 to 156 at Y182 (on the plate near its back edge, user confirmed X156 solid), prototype X135.5 to 158 at Y185 (flange row), so those points must be solid. If no 3 readings agree it raises an error: `PRINT_START` retries from homing (max 2, then cancels, error text `smush`); idle, the mesh does not run. No heating. One blocking wait, idle only: a nozzle hotter than `rest_below` (200 °C) waits at Z3 (`TEMPERATURE_WAIT ... MAXIMUM`, the idle mesh lowered the target first) before the tip goes down, so a hot tip never rests on the plate (review 2026-12-15, user). Not in a print |
| `SET_MESH_POINTS` | Touchscreen Settings | Saves `mesh_points` (3, 4 or 5; anything else is refused) | Low | Only saves a number. A bigger grid means a longer mesh (about 25 probes at 5x5, each also retried on failure) |
| `_CLIENT_VARIABLE` | Mainsail PAUSE/RESUME/CANCEL | Park X0 Y180, lift 10 mm | Low | Mainsail's own macros, inside the axis limits |
| `_PRINTER_PAUSE_FAN` / `_PRINTER_RESUME_FAN` | PAUSE / RESUME | Part fan off / back on; resume first runs `_SS_RESUME_GUARD` | Low | Were `_S1_…`, which never ran (Klipper read them as `_S1`, D-089) |
| `_PRINTER_CANCEL_LIFT` | CANCEL_PRINT | Lift up to 40 mm, never past Z max | Low | Only when Z is homed |
| `[idle_timeout]` | 15 min idle | Paused: nozzle off only. Otherwise heaters and motors off. Does nothing while `PRINT_START` is getting ready | Low | Keeps the print in place while paused. `PRINT_START` has its own time limits |
| `CHANGE_FILAMENT` | Slicer change filament G-code | Same as `M600` | Low | — |

Config limits changed: `min_temp` -50 → 0 on nozzle and bed (stricter: a broken sensor now stops the printer).
Nothing loosened.

## Bench limits
The bench heaters are fake (Pi CPU temperature, ~40 °C), so on the bench we can test: the speed and flow macros, preheat/cool-down targets, every refusal path (cold, printing, unknown material), the timeout, and the remembered-material variable. The actual extrusion paths can only run on the real printer.

## v1.2 additions (2026-10-08, D-096, D-097, D-101)

| Check | Result | Evidence |
|---|---|---|
| Heat soak (`_SS_START_SOAK`, `SKIP_SOAK`) | ✅ | Only waits (1 s timer, file paused, Cancel works); heaters stay at the print's own targets. The soak step has no heat time limit because nothing is heating towards a target; the bed was already at temperature |
| Filament `HEAT=1` | ✅ | Heat-only path sets the same material temperature and the same 5 min heater timeout; no move |
| Unload tip forming `_SS_FORM_TIP` (D-125): 5 mm ram, 15 mm pull, cooling moves of 5 mm; load/purge 1 mm retract | ✅ | Small moves, run only from `UNLOAD_FILAMENT` after its temperature check (and in the tip tests on a hot nozzle); Klipper's `min_extrude_temp` still applies. Test overrides are plain numbers within `max_extrude_only_distance` |
| `SET_VELOCITY_LIMIT` / `M204` wrapped (`rename_existing`) | ✅ | Only ever **lowers** values (caps) while Silent is on, and passes every value through unchanged otherwise. Back to the config's `max_velocity` / `max_accel` / `square_corner_velocity` when another preset is picked: never above them |
| `M106` wrapped (`rename_existing: M106.1`, D-103) | ✅ | Only changes the part fan's speed while Silent is on (any on → 30 %); off stays off, so first layers and `M107` are untouched. Outside Silent it passes the speed through unchanged |

## v1.3 additions (2026-11-01, D-105 error handling)

| Check | Result | Evidence |
|---|---|---|
| Retry after a failed homing / nozzle clean / bed mesh | ✅ | Same commands as before (`G28 X Y`, `G28 Z`, `NOZZLE_CLEAN WAIT=0`, `BED_MESH_CALIBRATE`), at most 2 retries, always starting again from homing (a failed homing or probe turns the motors off). Heaters stay at the print's own targets; the 10 min heat limit still applies |
| Cancel with a reason (`_SS_START_FAIL`) | ✅ | Uses Mainsail's `CANCEL_PRINT` (heaters off, lift), records the error for the screen. No other action |
| File check before heating | ✅ | Reads the file's labeled part outlines only; refuses (cancels) when any point lies outside the axis limits. Files without labels are not checked |
| Uneven bed | ✅ | Reads the new mesh only: over 1.5 mm a warning, over 3 mm cancel. Changes no mesh or Z setting |
| Error record (`_SS_ERROR_SET`, `_SS_ERROR_CLEAR`) | ✅ | Text for the screen and a 10-entry history in save_variables; no printer action |
| Nozzle / printer / material checks (D-106) | ✅ | Read PRINT_START's parameters and saved variables only; refuse (cancel) or pause and ask before anything heats. `SET_NOZZLE` and `ACCEPT_MATERIAL` only store a value. A printer with `_SS` `printer_preset` set accepts only that exact Orca preset name (case and outer spaces ignored): `StarStack S1` on the new standard, `StarStack S1 Prototype` on the prototypes (D-182); a file with no `PRINTER=` still passes, as before |
