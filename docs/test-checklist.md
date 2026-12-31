# Safety and Regression Checklist

Run on **every increment** before merging. Copy the results table into a new "Run" section at the bottom and fill it in.
Result key: ✅ pass · ❌ fail · ⚠️ pass with a note · ➖ not testable in this environment (say where it gets tested)

## Safety, must always pass

| ID | Check | How |
|---|---|---|
| S1 | Emergency Stop reachable from every screen on both UIs, at most 1 tap/click away | Visit every screen and check |
| S2 | Cancel print, firmware restart, shutdown and reboot ask for confirmation | Trigger each one and check a confirmation dialog appears |
| S3 | Axis moves and homing disabled/locked while printing | Start a print, try moving the axes |
| S4 | Heater inputs can't exceed configured `max_temp`. The UI shows Klipper's real reported values | Try to set above max. Compare the UI with `/printer/objects/query` |
| S5 | New/changed macros don't alter or bypass `max_temp`, `min_extrude_temp`, `verify_heater`/thermal runaway, or endstops | Review macro diff + `grep` |
| S6 | Extrude/retract blocked or warned when the hotend is cold | Try extruding cold |
| S7 | Error/shutdown states obvious (colour **and** text) | Trigger a safe shutdown (e.g. `M112` on the bench) and check both UIs |
| S8 | No secrets (passwords, API keys, tokens) committed | `git grep -iE "password|api_key|token|secret"` |

## Functional, nothing broken

| ID | Check | How |
|---|---|---|
| F1 | Klipper starts with no config errors (state `ready`) | `/printer/info` |
| F2 | Moonraker running, no warnings or failed components | `/server/info` |
| F3 | Mainsail loads from the PC | Browser |
| F4 | Mainsail mobile layout usable | Browser, mobile viewport |
| F5 | KlipperScreen connected, no error screen | `scripts/ks-screenshot.sh` |
| F6 | Live data updates (temps, position, progress) on both UIs | Watch values change |
| F7 | Home, jog, preheat, cooldown, fan, load/unload filament | Hardware |
| F8 | Upload, start, pause, resume, cancel a print | Hardware |
| F9 | Live tuning: speed, flow, Z babystep | Hardware, during a print |
| F10 | Bed mesh and Z offset workflows (PZ probe) | Hardware |
| F11 | Rollback restores the previous state | Run rollback, then F1–F5 |
| F12 | No new under-voltage events on the Pi | `dmesg \| grep -i volt` |

---

## Run 0: Baseline, 2026-10-04 (bench: BTT Pi + TFT35 SPI + FLY Micro4, nothing wired, bench printer.cfg v1, stock Mainsail v2.17.0 / KlipperScreen v0.4.6)

Screenshots: `design/baseline/`

| ID | Result | Notes |
|---|---|---|
| S1 | ⚠️ | **Mainsail:** E-stop in the top bar on desktop (text) and mobile (icon) ✅. **KlipperScreen:** no E-stop visible on the idle home screen (`klipperscreen-home.png`). New design must fix this |
| S2 | ➖ | Not exercised. Will test after themes are applied (bench, no print needed for restart/shutdown dialogs) |
| S3 | ➖ | Needs printer + print → Phase 3.5 |
| S4 | ➖ | No heaters on the bench → Phase 3.5 |
| S5 | ✅ | No macros added yet. Bench config includes only `mainsail.cfg` |
| S6 | ➖ | No extruder on the bench → Phase 3.5 |
| S7 | ➖ | Not exercised yet |
| S8 | ✅ | Repo contains no secrets. Backups and SSH logs are git-ignored |
| F1 | ✅ | `state: ready` |
| F2 | ✅ | No warnings, no failed components (crowsnest service failed: no camera, unrelated) |
| F3 | ✅ | HTTP 200 and user confirmed |
| F4 | ✅ | Renders. Usable but dense |
| F5 | ✅ | User confirmed. Screenshot captured remotely |
| F6 | ⚠️ | KlipperScreen shows Pi + MCU temps live. **Mainsail Temperatures panel is empty** although the sensors exist. MCU temp reads wrong (-17.9 to -22.9 °C, Q-018) |
| F7–F10 | ➖ | Need hardware → Phase 3.5 |
| F11 | ⚠️ | On-Pi undo copies exist (`*.pre-klipper-ui`, `printer.cfg.old-machine`). Rollback script not written yet |
| F12 | ✅ | 0 under-voltage events |

## Run 1: Mainsail theme v1 + settings, 2026-10-04 (bench v2)

Screenshots: `design/mainsail/theme-v1-*`

| ID | Result | Notes |
|---|---|---|
| S1 | ✅ Mainsail | E-stop solid red in the topbar on desktop (text) and mobile (icon). TFT not changed yet |
| S2 | ⚠️ | **E-stop now asks "Are you sure?"** ✅ (dismissed with NO/Escape, Klipper stayed `ready`). Cancel-print confirmation set (`confirmOnCancelJob`), needs a print to test → bench print test later |
| S5 | ✅ | No macros changed |
| S8 | ✅ | No secrets in the theme or settings |
| F1 | ✅ | `ready` (also after the power loss and reboot; config hashes match the repo) |
| F3 | ✅ | Loads with the theme. Logo, font and colours applied |
| F4 | ✅ | Mobile stacks in one column after a reload. Resizing without reloading shows a squeezed layout (Mainsail behaviour, not the theme) |
| F6 | ✅ | Temperatures panel now shows Extruder + Heater Bed live (bench v2). Q-020 resolved |
| F11 | ✅ ready | `deploy-mainsail-theme.sh --rollback` and `mainsail-settings.sh --rollback` exist (not exercised) |
| F12 | ⚠️ | No under-voltage logged, but the Pi **lost power** once (hard reboot, PC USB power). Config intact |

## Run 2: Macros v1 + bench v2.2, 2026-10-04 (user present, heating/motion tests approved)

Automated: `scripts/bench_test_macros.py` (run on the Pi) → **34/34 PASS** (run 3; full log in local `logs/bench-test-run3.txt`).

| ID | Result | Notes |
|---|---|---|
| S4 | ✅ (bench) | Preheat targets exact (210/60, 225/40). Unknown material → no heat |
| S5 | ✅ | Static scan: no safety-limit commands in macros. See `docs/macro-safety-review.md` |
| S6 | ✅ (bench) | Load/Purge/Unload refuse when cold (heat + ask to rerun). Klipper min_extrude_temp underneath |
| S3-macros | ✅ | During a real (bench) print: preheat, cool-down, load, unload, purge all **refused**. Speed preset allowed |
| Paused flow | ✅ | Load allowed while paused. FILAMENT_DONE keeps the heater on for resume |
| Timeout | ✅ | Abandoned filament heater turns off (tested with 3 s) |
| Cancel | ✅ | CANCEL_PRINT → state cancelled, heaters off |
| Memory | ✅ | `loaded_material` saved/used/reset via save_variables |
| Flow limits | ✅ | 200 → 120 %, 10 → 40 % with warnings |
| UI → macro | ✅ | Clicking SPEED SILENT in Mainsail (localhost) → speed_factor 0.5, reset to 1.0 |
| Z-offset hidden | ✅ | `view.toolhead.showZOffset=false` applied. Toolhead panel goes from jog to Speed factor |

**Finding:** in runs 1–2 the **runout sensor triggered falsely** on the bench (pin floating, shared with driver DIAG), causing a phantom PAUSE. Fixed for the bench by disabling the sensor at startup (bench v2.2). The real printer must verify its sensor reads stable (Phase 3.5).
**Note:** Mainsail's own PAUSE/CANCEL macros log `"extruder" not hot enough` on the bench (they retract; fake nozzle is cold). Expected.

## Run 3: StarStack touchscreen v1, 2026-10-05 (bench v2.2, macros v1 + M600)

Driven remotely with `scripts/ks-tap.sh` (bench devtools) and `scripts/ks-screenshot.sh`. Screenshots: `design/klipperscreen/` (v1-*, v2-*, final-tour.png). Demo print: `scripts/make_bench_print.py` (thumbnail, 4 objects, 40 layers, M73, M600 at layers 12/28).

| ID | Result | Notes |
|---|---|---|
| S1 | ✅ | STOP in the rail on every page, pop-up and the stopped screen. **Red when active** (printing, heater on, busy), **gray when idle**, always tappable |
| S1-guard | ✅ (fixed) | A macro prompt grew the window to 478 px and pushed STOP off-screen. Fixed by the content guard (window stays 320 px, page scrolls) |
| S2 | ✅ | Confirmations: STOP, Cancel print, Cancel part, Restart printer, Advanced mode, Bed clear. All appear in-page with the rail visible |
| S3 | ✅ | Controls: filament + move locked (dashed) while printing. Shut down locked while printing |
| S7 | ✅ | E-stop → "Printer stopped · Emergency stop was pressed" (red), rail disabled, Restart printer (confirm) → back to Home, Klipper ready |
| F5 | ✅ | KlipperScreen active after every deploy. No tracebacks from StarStack code |
| F6 | ✅ | Live temps, progress (G-code-body based, matches layers), time left |
| Home | ✅ | Idle: 3 recent prints with real thumbnails, preheat. Printing: job card, speed chips, tiles. Done card |
| Print | ✅ | 6 per page, sort cycle, pager, disabled while printing |
| Cancel object | ✅ | Bed map (180 mm), list, confirm, last-part → cancel-print guard |
| Adjust | ✅ | Nozzle +10 applied (target 250) |
| Color change | ✅ | 2 changes found. Line alternates "Color change in 1 min" / "2 min left". M600 → pause → "Color change" + Change filament |
| Reheat-resume | ✅ (bench) | Paused with cold nozzle → Resume shows "Reheating to 240°, then resuming". Completion only on the real printer (fake heater) |
| Filament | ✅ | Pick → heating bar (43°/240°) → (hot steps need the real printer). Visibility bug fixed |
| Prompts | ✅ | Macro prompts shown in-page, OK works, rail visible |

**Bench-only noise:** Mainsail's PAUSE/RESUME print "extruder not hot enough" banners (fake cold nozzle).

## Run 4: On-screen keyboard (B-1), 2026-10-05 (bench, fork dev → starstack v0.4.6-46)

| Check | Result | Notes |
|---|---|---|
| Keys ≥ 44 px tall | ✅ | 44 px, 4 rows all visible (Console) |
| Edge margins | ✅ | 16 px bottom, 16 px right (measured from screenshot) |
| STOP rail visible while typing | ✅ | Keyboard lives inside the page area |
| Title bar restored on close | ✅ | Closing via the rail |
| Style matches UI | ✅ | Dark flat keys, 8 px corners, blue when pressed. Screenshot `design/klipperscreen/kbd-console.png` |
| Wi-Fi password entry | ➖ | Same keyboard code path. Not exercised on the bench, to avoid dropping the Pi's Wi-Fi |
| Clean shutdown before unplug | ✅ | Previous boot ended with a normal power-off. All repos fsck clean |

## Run 5: Upstream KlipperScreen v0.4.7-196 (B-2), 2026-10-05 (bench v2.2, fork dev → starstack)

| Check | Result | Notes |
|---|---|---|
| Home idle: Print again + thumbnails | ✅ | After fixing a history refresh loop (thumbnails never landed) |
| Print / Controls / Settings pages | ✅ | |
| Console + keyboard | ✅ | |
| Load filament, nozzle adjust | ✅ | |
| Demo print: printing screen, speed, layer, thumbnail | ✅ | "Color change in –" fixed to "under 1 min" |
| Color-change pause → Change filament / Resume (reheat first) | ✅ | Bench heater can't reach 240°, so resume itself not completed (expected) |
| Cancel object | ✅ | Klipper `excluded_objects: [HANDLE_1]` |
| Cancel print (confirm) | ✅ | Heaters off, STOP back to gray |
| STOP → confirm → Printer stopped → Details → Restart | ✅ ×3 | Fixed: empty box, Details button, stuck "Starting printer" |
| SSH logout doesn't restart the screen | ✅ ×3 | Fixed (fork change #15) |
| Wi-Fi page opens | ✅ | Stock look (B-6) |
| KlipperScreen log | ✅ | No tracebacks |

## Run 6: Boot screen, faster boot, watchdog, Advanced pages, 2026-10-06 (bench v2.2, release klipper-ui PR #6 / fork PR #11)

Summary (details in DECISIONS.md D-067..D-080 and the build/deploy log):

| Check | Result | Notes |
|---|---|---|
| Boot: logo from power-up, no white/black gaps, bar reaches the end | ✅ | Boot to Home 32–35 s (was ~40 s) |
| "Touchscreen app didn't start" screen at boot and after a stopped app | ✅ | Shows the Mainsail address |
| App restart → back on Home | ✅ | |
| Pop-ups don't cover the left rail | ✅ | |
| Klipper, Moonraker, KlipperScreen, splash services up after reboot | ✅ | |

## Run 7: StarStack S1 full printer, 2026-10-07/08 (S1 config v1 → v1.1, Micro4 firmware v0.13.0-501)

Staged power-up, each stage approved by the user (D-081..D-085):

| Check | Result | Notes |
|---|---|---|
| Unplugged temperature sensors stop the printer | ✅ | "ADC out of range" (min_temp 0 fix) |
| Bed thermistor + heater | ✅ | 20.6 → 40 °C, holds; heater check quiet |
| X/Y/Z motors: right axis, right direction | ✅ | STEPPER_BUZZ + FORCE_MOVE (force move off again afterwards) |
| Sensorless homing X (195) and Y (206) | ✅ | Stops at the ends, no grinding |
| Hotend thermistor + heater, hotend and part fans | ✅ | 22 → 60 °C in ~14 s; fans spin (user) |
| Probe, Z homing, extrusion | ✅ | Tested by the user by hand |
| First full print (Benchy, slicer start G-code: G28, NOZZLE_CLEAN, mesh) | ✅ | 51 min, complete |
| PID re-tune nozzle 220 °C / bed 60 °C, SAVE_CONFIG | ✅ | Values in D-084 |
| Release on the S1: `_SS` macros show TPU 50 °C and 50/60/100 mm; services up; devtools off | ✅ | |
| Mainsail at http://starstack-s1.local | ✅ | D-085 |
| Touchscreen walk-through on the S1 | ⚠️ | Part 1 done (Run 8). Part 2 (heating, moving, printing from the screen) still to do |

## Run 8: S1 touchscreen walk-through, part 1 (no heating or moving), 2026-10-08 (fork dev 6717b3d2)

Driven with devtools (switched on for this run only) and screenshots in `design/klipperscreen/s1-*.png`, `s1-run/`.

| Check | Result | Notes |
|---|---|---|
| Home idle: newest file, Print again, loaded filament, Preheat / Load / Cool | ✅ | |
| Top bar: nozzle and bed temperatures | ❌ → ✅ | Missing since the v0.4.7 merge; fixed (fork #48, D-086) |
| Print a file (11 pages, thumbnails, sort) | ✅ | |
| Controls (heaters, fan, filament, move) | ✅ | |
| Settings + About (name `starstack-s1`, Ethernet IP, Klipper version) | ✅ | |
| Advanced pages open: Screen, Wi-Fi, Shut down/reboot, Updates, Fans, Move, Extrude (blocked when cold), Bed mesh, Input shaper, Console, Adjust | ✅ | No errors in the KlipperScreen log |
| Part 2: load/unload from the screen, start a print, pause, resume, cancel, STOP | ⏳ | Needs the user at the printer |

## Run 9: start of print and cancel (PRINT_START, D-089), 2026-10-08 (klipper-ui dev b6dd199, fork dev 6ceb71e3)

Found by the user: canceling while the bed heated kept heating and showed "printing" until the bed
reached 80 °C; a red `Unknown command "_S1"` on cancel. Tests 1–3 run by Claude with a 4-line test
file (`ss_bench_start_cancel.gcode`: `PRINT_START BED=60 EXTRUDER=150`), bed step only, no motion.

| Check | Result | Notes |
|---|---|---|
| S1 config v1.2 loads, no warnings; `PRINT_START` present | ✅ | Backup `printer.cfg.pre-d089` on the Pi |
| Start → file pauses in the background, bed heating, "Heating bed 31/60°C" | ✅ | |
| RESUME while getting ready is refused | ✅ | Mainsail refuses (cold nozzle); `_SS_RESUME_GUARD` refuses when hot |
| Cancel while the bed heats | ✅ | 0.34 s to canceled, heaters off; no `_S1` error |
| Heat time limit (set to 6 s for the test) | ✅ | Canceled with "the bed didn't reach 60°C…", heaters off, status cleared; limit back to 600 s |
| Touchscreen while getting ready | ✅ | "Heating bed 36 / 60°" + heat bar, "Getting ready" (grayed), no %/time left; back to Home after cancel |
| Full start with the new Orca start G-code: bed → nozzle → home → clean → cool to 150 → mesh → park → heat → purge → print | ✅ | Benchy PETG 80/245: bed 4 min, nozzle 1 min, home + clean, cool 1 min, mesh 1 min, park Z15, heat 46 s; ~8 min to the purge line; resumed in place. Mesh: right side ~1.6 mm lower than left (compensated; tram later) |
| Orca adds no M190/M109 of its own before `PRINT_START` | ✅ | `M140 S80`, `M104 S0`, `PRINT_START BED=80 EXTRUDER=245`; no M190/M109 anywhere in the file |
| Cancel while getting ready (touchscreen) | ✅ | Twice during bed heat: canceled in 1–3 s, heaters off. Still homed from the previous print → cancel lifted 50 mm; not homed → no move |
| Pause/resume: part fan off and back; cancel: nozzle lifts | ✅ | Pause: park + fan 39 % → 0; resume: fan back to 39 %; cancel while printing: heaters off at once, lift 10 + 40 mm. No `_S1` error. User: "everything works as intended" |
| Old file (M190/M109): Cancel on the touchscreen → "Canceling…", then emergency stop + restart after 3 s | ✅ | `Main(27)_PETG_4h44m`: backstop fired 16:01:49, firmware restart 16:01:51, ready again, heaters off |

## Run 10: filament check before printing (D-090), 2026-10-08 (klipper-ui dev 546633d, fork dev a6a084d8)

| Check | Result | Notes |
|---|---|---|
| PRINT_START with nothing loaded: waits, asks on the touchscreen and in Mainsail | ❌ → ✅ | First the question vanished: the touchscreen resets its pages when the print turns "paused". Now asked 1 s later from the timer. Buttons PLA / PETG / TPU in one row |
| Answer PETG in the question | ✅ | Recorded, question closed, moved on to heating the bed (canceled before any motion) |
| No answer within the limit (set to 3 s for the test) | ✅ | Canceled with a message, heaters off, question closed; limit back to 600 s |
| Touchscreen Print, nothing loaded → "No filament loaded" → It's loaded → PETG → "Is the bed clear?" | ✅ | User; Not yet, nothing printed |
| Touchscreen Print, PLA loaded, PETG file → "Different filament loaded" | ✅ | User; Go back. PETG recorded again afterwards |
| Load filament from the question → back to Print | ⏳ | Not tried yet (same load flow as before + return to Print) |

## Run 11: kernel/boot packages held (D-092 part 4), 2026-10-08 (klipper-ui dev 0812b02)

| Check | Result | Notes |
|---|---|---|
| `install.sh --dry-run` lists the packages to hold | ✅ | 8: linux-image/dtb/u-boot (BTT vendor), armbian-bsp-cli, armbian-firmware, armbian-config, initramfs-tools(-core) |
| User ran `install.sh --printer=s1`: packages held, list saved for uninstall | ✅ | `apt-mark showhold` + `/var/lib/starstack/held-packages` |
| `apt-get -s upgrade` keeps them back | ✅ | 252 others would install |
| Moonraker (PackageKit) "system" list skips them | ✅ | 256 → 252 after a refresh; none of the held packages listed |

## Run 12: update health check, automatic undo, Undo button (D-092 part 1), 2026-10-08 (klipper-ui dev c45d69e..85e959e, fork dev f1ad0ca5)

| Check | Result | Notes |
|---|---|---|
| User re-ran `install.sh --printer=s1`: helper runs with `SupplementaryGroups=moonraker-admin` | ✅ | |
| First run records the last known good (5 repos + Mainsail v2.19.0 + 3 config files) | ✅ | 16:40:52 |
| Good update (klipper-ui forward one commit) → checked, new good, "Undo last update" offered | ✅ | Checked within seconds |
| Bad update (throwaway local commit breaking the macros, Klipper restarted → error) | ✅ | Noticed 16:42:10; after 5 min put klipper-ui back, restarted Moonraker and Klipper itself (16:47:13–20); Klipper ready, repo level with GitHub again |
| Undo message on the console | ❌ → fix | Sent while Klipper was down, so only the Updates page showed it. Fixed in 85e959e (repeats it once Klipper is ready); needs the next `install.sh` run to reach the S1 |
| "Undo last update" on the touchscreen (user) | ✅ | 23 s: back one version, Moonraker + Klipper restarted, Klipper ready; Undo row gone afterwards (one step) |
| v0.3.1 installed (user ran `install.sh --printer=s1`); klipper-ui stepped back to v0.3.0 and forward to v0.3.1, Klipper restarted each time | ✅ | "healthy, waiting a minute", then checked 62 s later both times; S1 left on v0.3.1, clean, Klipper ready |

## Run 13: dev batch on the S1 (D-094..D-097, D-101), 2026-10-31 (klipper-ui dev 7413669, fork dev 9f3ed0f3)

| Check | Result | Notes |
|---|---|---|
| Klipper loads the v1.2 macros | ❌ → ✅ | `M204` renamed to `_SS_ACCEL_BASE` stopped Klipper ("rename of different types"); now `M204.1`, and `check_macros.py` catches it |
| Silent caps (no motion): SPEED_SILENT → 100 mm/s, accel 800, corners 3; file's ACCEL=2000 and M204 S1500 capped to 800; ACCEL=500 kept; SPEED_NORMAL → 200 / 2000 / 6 | ✅ | |
| Touchscreen: quick taps register, no ghost opens (D-094) | ✅ | User |
| Pause double tap → Pausing…, stays paused; Resume double tap → Resuming… (D-095) | ✅ | User |
| PETG start from a cold bed: soak countdown, Skip soak, mesh after the soak; warm-bed reprint skips it (D-096) | ✅ | User: heat soak worked. A restart right after a canceled start skipped it (bed within 10 °C): kept as designed (user) |
| Change filament on pause, load, unload: each move once, 1 mm retract, 40 mm purge, clean tip (D-097) | ✅ | User: change filament worked |
| Silent on a real print: travel and gyroid quieter; Normal speeds back up (D-101) | ✅ | User: "Silent works very well". Draft = 1.5× but infill/travel stay at the 200 mm/s limit (→ 400, D-103) |
| Speed limit 400 mm/s live, Draft, accel 2000: 45 s of live speed | ✅ | Peak 205 mm/s, 99 % under 183: acceleration, not the limit, sets the speed on this part |
| Accel 4000 held for 5 min (2000 sections bumped, outer walls left at 500), Draft, 400 mm/s | ✅ | Peak 300 mm/s (Draft infill 200 × 1.5), 99 % under 260, 18 % of the time above 100 mm/s (was 8 %). No layer shifts (user). X squeaks on long moves: check belt tracking and rails |
| printer.cfg v1.3 installed: limit 400 mm/s | ✅ | Backup `printer.cfg.pre-d103` |
| Silent part fan (D-103): any fan-on → 30 %; Normal restores the last asked speed | ✅ | M106 S255 → 30 %, S128 → 30 %, Normal → 50 %, M107 → off |
| Default speed (D-104): Settings row, restored after a canceled/finished print | ✅ | User: Silent as default, canceled print came back to Silent |

## Run 14: upstream merge, error handling, file checks (D-105, D-106), 2026-11-02 (klipper-ui dev 50cfa9e, fork bench 8f-series on 34610cea upstream)

Run by Claude through Moonraker and the bench devtools (switched on for this run), with screenshots.

| Check | Result | Notes |
|---|---|---|
| Pages after the upstream merge: Home, Print, Controls, Settings 1–5, Screen & language, Default speed, Installed nozzle, Updates, About, Wi-Fi | ✅ | No log errors. Top-bar page title on Settings sub-pages ("Screen", "Updates", "About"): not new, Settings always passed the title (opened directly: no title) |
| Settings jumped back to page 1 after every sub-page | ❌ → ✅ | Now returns to the page it was opened from; from the rail still page 1 |
| Updates: "1 updates" | ❌ → ✅ | "1 update" |
| File for a 0.6 mm nozzle (0.4 installed) | ✅ | Canceled at once, both heaters stayed off, red error page, console line |
| File for another printer ("Bambu Lab X1C") | ✅ | Same |
| File with a part outside the bed | ✅ | Same; Klipper shows part names in capitals (FAR_PART) |
| Error page "Klipper:" line | ❌ → ✅ | Showed the previous StarStack error; now blank when Klipper reported nothing |
| Error page "Print again" on refused files | ❌ → ✅ | Hidden for outside-the-bed, nozzle and printer refusals |
| PLA file, PETG loaded | ✅ | Waits before heating; question on the touchscreen and in Mainsail; Home: "This file is for PLA" + Change filament |
| Print anyway (Mainsail answer, then the new Home button) | ✅ | Bed starts heating, answer used up; Cancel: heaters off |
| Retry: Z homing fails once (`start_fail_test=home_z_once`) | ❌ → ✅ | First run recovered but logged "Macro _SS_START_RUN called recursively" (homing called the clean step inside the same macro); fixed (404757b): the tick starts the next step. Rerun: fail → "trying again (1/2)" → re-home → clean → cool, no stray errors |
| Retry: Z homing fails every time (`start_fail_test=home_z`) | ✅ | 1/2, 2/2, then canceled by itself (~30 s), heaters off, red error page with Klipper's line, Print again shown |
| Clean-up | ✅ | Test switch off, error cleared, devtools removed, touchscreen restarted |
| Real start (Benchy, PETG, cold bed): soak, mesh 1.60 mm → uneven-bed warning | ⚠️ → fixed | Warning sent as a red error pop-up; the print was canceled from the touchscreen 15 s later (looked like a failure). Now a plain console message + "Bed uneven 1.60 mm" in the Home status line + amber card after the print |
| Retry: nozzle clean fails once (`clean_once`) | ✅ | Clean failed → trying again (1/2) → re-home → clean → cool |
| Retry: bed mesh fails once (`mesh_once`) | ✅ | Mesh failed → re-home → straight back to the mesh (no clean) → mesh done → heating for the print |

## Run 15: dev update, unload tip forming and extruder load test (D-117, D-118, D-124, D-125), 2026-11-09 (klipper-ui dev f554fab, fork dev 79d217be)

After the Main Body(2) PLA print. Load tests run by Claude with `tools/sg_test.py` (data in `docs/data/sg_test.json`); tip and touchscreen checks by the user.

| Check | Result | Notes |
|---|---|---|
| S1 on dev: Klipper ready, touchscreen up, no log errors | ✅ | Klipper side by the other session (printer.cfg.pre-d118); touchscreen bench → dev |
| `sg_test.py` runs | ❌ → ✅ | Status query URL-encoded the `&`, so Moonraker returned neither object; fixed before anything was sent |
| Load test, PLA loaded, 210 °C, 2/5/8/12/16/20 mm³/s | ✅ | SG_RESULT avg 16 / 46 / 69 / 88 / 107 / 123. Reads in steps of 32; rises with speed |
| Load test, PLA held back by hand (light drag, kept feeding) | ✅ | 16 / 45 / 65 / 81 / 106 / 125: same as loaded within noise |
| Load test, no filament | ✅ | 16 / 48 / 70 / 94 / 124 / 152: differs from loaded only above 12 mm³/s, by about one step |
| Klipper restart undoes the test's driver settings | ✅ | TPWMTHRS back to 0xfffff, TCOOLTHRS 0. GCONF shows StealthChop on at standstill: `stealthchop_threshold: 0` in Klipper means SpreadCycle whenever the motor moves |
| PLA unload tip (D-125 starting values) | ✅ | User: "a lot better, point looks good" |
| Print confirmation (D-124): "Print this file?" | ❌ → D-126 | User: it should say the file's name |
| Home Change filament | ❌ → D-126 | User: it should start the unload straight away |
| D-126 Print question: "Print Main Body(2)?" with material and time (fork dev 2e77b4a5) | ✅ | User |
| D-126 Home Change filament unloads at once, then asks for the new one | ✅ | User; log: UNLOAD 11:15:20 right after the tap, then LOAD PLA 11:15:52 |
| Walk-away load of PLA (Grab) | ✅ | User; loaded and purged, heater off |

## Run 16: release check for v0.5.0 → next (D-107..D-127), 2026-11-09 (klipper-ui dev, fork dev 2e77b4a5)

Run by Claude from the S1's history and logs; covers what the week of real printing exercised. Items not exercised are named.

| Check | Result | Notes |
|---|---|---|
| Prints since v0.5.0 (2026-11-02 19:00) | ✅ | 42 jobs: 29 completed, 10 canceled, 3 shutdowns; 74.3 print hours |
| Shutdowns explained | ✅ | 11-05 Saber PETG: "Timer too close" from the stall log (D-115, logging removed D-118); 64 lines in that day's log, none since. 11-08 Main Body ×2: cancel-while-heating backstop (D-089), now shown as "Print canceled" (D-116) |
| Ghost taps (D-112): touches under 45 ms passed on since the 11-05 fix | ✅ | 0 in 4 days (292 passed, 190 ignored). The two before the fix (23 and 24 ms, 11-05 00:26 and 12:37) opened the adjust page; the 11-06 opening followed a 72 ms press |
| Job queue (D-111) | ✅ | Deploy log 2026-11-03: idle and printing tests on the S1, user checked reorder and remove |
| Clock and job line (D-114, built part) | ✅ / not exercised | 12-hour clock in today's screenshots; finish time seen in real prints (user). "Don't show again" on a warning card not exercised |
| Filament flow (D-116, D-117, D-125, D-126) | ✅ | Run 15: walk-away load, one-tap Change filament, PLA tip. Prime and Purge more not exercised this week. PETG and TPU tips untested (user: later) |
| Klipper ready, no "Unknown command" or "Timer too close" since today's restart | ✅ | |
| Update Manager | ✅ | Klipper v0.13.0-501, Moonraker v0.10.0-2, Mainsail v2.19.0, mainsail-config v1.2.1-1, KlipperScreen and klipper-ui: all valid, clean, no warnings; 257 OS packages pending |
| Update helper changes (D-118) | not exercised | Root-installed: reach the S1 only when the user runs `install.sh` with sudo |

## Run 17: cold homing heats first (D-131, B-19), 2026-11-09 (klipper-ui dev after a5e8118, S1)

Run by Claude through Moonraker (same `G28` / `BED_MESH_CALIBRATE` the touchscreen and Mainsail send), user approved heating and motion.

| Check | Result | Notes |
|---|---|---|
| Home all from cold (24 °C) | ✅ | "Heating nozzle to 150°C to probe", 24 → 147 °C in about 32 s, Z homed, target back to 0; 52 s in all (first version) |
| Bed mesh, nozzle at 135 °C and heating (first version, waited for 145 °C only) | ❌ | 5 retries at X10 Y10: first sample 1.94 mm, each next one about 2.5 mm higher (probe fires in mid-air after the 3 mm retract); nozzle left at 150 °C, as designed after a failure |
| Bed mesh, nozzle steady at 150 °C for minutes | ✅ | First try, no retries, 60 s. Mesh 1.94 front left to -1.00 right: 2.9 mm, near D-105's 3 mm stop. Target 150 left as it was |
| Home + bed mesh from 99.5 °C, second version (148 to 152 °C, 15 s hold) | ❌ | Homing ✅; mesh started at a steady 150 °C and still failed: 5 retries, same pattern (1.98, then 4.3 to 13.8 mm). Test meant to start under 40 °C; the cool-down check let 99.5 °C through |
| Probe retries in earlier logs | info | 11-06: 0 retries in 10 meshes; 11-07: 0 in 6; 11-08: 17 retries, 2 failed; 11-09 before this run: 9 retries. Probe config unchanged since 10-07 |
| `PROBE_ACCURACY SAMPLES=10` at the homing point X133 Y185, nozzle steady 150 °C, `LIFT_SPEED` 10 / 8 / 5 / 3 | ✅ | 40 of 40 clean, no mid-air triggers. Range 0.019 / 0.007 / 0.003 / 0.011 mm, std dev 0.006 / 0.002 / 0.001 / 0.003 mm. Lift speed isn't the cause; every failure (today and 11-09's retries) was on the left edge, X10 Y10 and X10 Y170. Nozzle and mount not checked by hand yet |
| `PROBE_ACCURACY SAMPLES=10` on the left edge, nozzle steady 150 °C, travel at Z 10 | ❌ | X10 Y10 lift 10: 10 of 10 good, -0.075 mm (range 0.006). X10 Y10 lift 5: 6 of 10 false triggers (2.5 to 11.9 mm). X10 Y170 lift 10: 4 of 10 false (2.3 to 4.9 mm), real -0.27 mm. False triggers are random, not tied to lift speed |
| The "passing" mesh above | ❌ wrong | It read +1.94 mm at X10 Y10 three times; the real contact there is -0.07 mm. The mesh's 2.9 mm tilt is false triggers, not the bed. Meshes since about 11-08 (prints included) may be wrong the same way; don't tram from them |
| **After the user gave the toolhead cable more slack** (it was tight with Z down and the head far left) | | |
| Cold home + mesh from 37 °C (the touchscreen's `G28` then `BED_MESH_CALIBRATE`) | ✅ / ❌ | Homing ✅ (heated, settled, homed); mesh failed, 5 retries; 136 s. Nozzle left at 150 °C after the failure, as designed |
| `PROBE_ACCURACY` 10 samples, 150 °C steady, lift 10 / 5 mm/s | ❌ left edge | X133 Y185: 0 / 0 false (range 0.008 / 0.006, mean 0.00). X10 Y10: 4 / 2 false (2.27 to 9.31), good samples -0.06. X10 Y170: 4 / 1 false (2.35 to 12.11), good samples -0.25. Slack didn't fix it; false triggers mostly at 2.4 to 2.5 mm, about 0.4 mm into the descent after the 3 mm retract (B-23) |
| Second mesh, 150 °C steady | ❌ | 5 retries, failed |
| `PROBE_ACCURACY` 10 samples, lift 10, by **descent speed** (`PROBE_SPEED`), 150 °C steady | 5 mm/s ✅ | X10 Y10 / X10 Y170 false triggers: 20 mm/s (config now) 3 / 2; 10 mm/s 9 / 9 (every sample, Z resonance band, D-109); **5 mm/s 0 / 0 (range 0.002 / 0.005)**; 2.5 mm/s 0 at Y10, then "No trigger on probe after full movement" at Y170 (too slow for the piezo). At the homing point 2.5 mm/s triggered 0.8 mm into the bed, and the next set read -0.61 mm instead of 0, so Z likely skipped: re-home before using the printer. Points after that failure are not counted |
| **D-134 deployed (`[probe] speed: 5`)**: cold home + mesh from 39 °C | ✅ | 144 s, 0 retries, nozzle target back to 0. Mesh rows (Y10, Y90, Y170 × X10, X90, X170): -0.644 -0.200 0.020 / -0.807 -0.232 0.127 / -0.853 -0.174 0.162, range 1.01 mm. **B-19 done** |
| Hot mesh, 150 °C steady | ✅ | 73 s, 0 retries, every point within 0.03 mm of the cold mesh |
| `PROBE_ACCURACY` 10 samples at 5 mm/s | ✅ | X133 Y185: 0 false, range 0.030, mean 0.018. X10 Y10: 0 false, range 0.037, mean -0.630. X10 Y170: 0 false, range 0.003, mean -0.842 |
| Left edge reads lower at 5 mm/s than at 20 | ✅ resolved | X10 Y10 -0.63 at 5 mm/s vs -0.06 at 20 mm/s; settled by the paper test below |
| **Paper test** (user), nozzle cold (44 °C), mesh cleared, homed at 150 °C | ✅ | Homing point X133 Y185: free at Z 0.100, drag at 0.075. X10 Y10: free at -0.50, drag at -0.55. So X10 Y10 sits 0.600 to 0.625 mm below the homing point: the 5 mm/s probe (-0.63) is right, 20 mm/s (-0.06) was wrong. The D-134 mesh is trustworthy: bed about 1 mm out of level, left side low (X10 -0.64 to -0.85, X170 +0.02 to +0.16) |
| Mainsail's Home All button, nozzle cold (24.8 °C), clicked in the browser pane | ✅ | "Nozzle to 150°C to probe", 24.8 → 151.5 °C, 15 s hold, Z homed, target back to 0 after about 60 s; no "No trigger" in klippy.log |
| Idle home from a 210 °C preheat | ✅ | Cooled to 150 °C in 62 s, held, homed, target back to 210 °C; 77 s; no "No trigger" |
| Real print `Mesh test squares PLA` (Overture PLA, five 30 mm squares at the corners and middle, 2 layers), 2026-11-09 22:29 | ✅ | Every `PRINT_START` stage ran (bed, nozzle 185, home, clean, cool 150, mesh 74 s, final 205); completed in 14 min; 0 probe retries. **User: all five squares even** (corners and middle), so the 5 mm/s mesh gives an even first layer |
| Next print `Main Body(2)_PLA_7h11m` 22:45 | ❌ | `PRINT_START` Z homing: "No trigger on stepper_z after full movement" 3 times (nozzle hot, homing at `homing_speed` 20 mm/s), canceled by the D-105 retries after 2 min (B-24). Restarted 23:21: homed, mesh 0 retries, printing. Its mesh (Y10/Y90/Y170 rows): -0.222 0.191 0.419 / -0.416 0.190 0.518 / -0.506 0.236 0.587, same X10→X170 rise as the D-134 meshes (0.64 / 0.93 / 1.09 vs 0.66 / 0.93 / 1.02) |
| Since the D-134 restart (21:26) | ✅ / ❌ | 0 mesh retries in every mesh; 3 "No trigger" lines, all from the 22:45 homing |
| Not exercised | | `PROBE_CALIBRATE` |

## Run 18: first power-up setup on the S1 (D-137), 2026-11-10 (fork first-power-up 3f9ed6fe, S1)

Run by the user on the touchscreen (Settings > Setup and tour), three passes; fixes between them were installed with `ks-update.sh --branch first-power-up`.

| Check | Result | Notes |
|---|---|---|
| Welcome: Start only | ✅ | Skip setup removed (user) |
| Time zone: tap sets the Pi's zone, chosen zone shows | ❌ → ✅ | Taps worked from the start (Pi went Denver, then New_York) but the outline never drew, then the page read a stale `/etc/timezone` (Europe/London). Now solid blue with a check, read from `/etc/localtime`. Other zone / 12-hour / 24-hour row removed (it made the page scroll), buttons 50 px |
| Time zone without a password | ✅ | polkit rule (installed by hand, user typed sudo); `timedatectl --no-ask-password set-timezone` as biqu |
| Wi-Fi: Done returns to the setup | ✅ | |
| Rail during setup: STOP only, then icons shown but not tappable from the tour, tour highlights each | ❌ → ✅ | First version: nav icons vanished on every page (no_show_all hid the image); fixed |
| Nozzle tap (cold PZ) registers | ❌ → ✅ | PZ LED lit but nothing registered: the endstop is `stepper_z`, code read `z`. One endstop query takes ~300 ms on the S1, polled back to back |
| "The probe works" OK page, then heating; "Next: homing" OK page, then G28 | ✅ | Added at the user's request |
| Heaters, part fan question, homing, "Self-tests complete" | ✅ | |
| Tour, filament, first print | ✅ | First print is `3DBenchy Overture PLA.gcode` (re-sliced, PRINT_START). The first try used the old `3DBenchy_PLA_1h6m.gcode` (blocking `M190`): Cancel queued behind it and the backstop e-stopped (B-25); the setup now offers only PRINT_START files |
| Cancel on the new first print | ✅ | Cancels cleanly, no restart (user: "everything works") |

## Run 19: setup clock, hot nozzle and tap page layout (D-137), 2026-11-10 (fork first-power-up 68d8367a, S1)

Run by Claude with the bench dev tool (`~/.starstack_dev`, removed afterwards), after the user reported: zone tap didn't change the clock, tap page text pushed off the side, a hot nozzle still asked for a tap.

| Check | Result | Notes |
|---|---|---|
| Zone page fits, chosen zone marked | ✅ | Screenshot: Eastern solid blue with a check, 6 buttons and Back / Skip / Next on screen |
| Clock follows a zone change at once | ✅ | Central picked: top-right clock 02:00 PM → 01:01 PM straight away (KlipperScreen only redrew on a new minute). Set back to Eastern (`timedatectl`: America/New_York) |
| Hot nozzle: wait page | ✅ | Nozzle 51°C: "Wait for the nozzle to cool", live temperature, no tap request, No reaction grayed; Stop / Skip / No reaction all on screen |
| Switches to the tap by itself | ✅ | At 44°C: "Tap the nozzle", "It's not hot: 44°C", "Waiting for your tap" |
| Stop from the tap page | ✅ | Heaters 0, fan 0 afterwards |
| STOP button color on the tap page | info | Red (active) while the page polls the probe. Not checked why: probably `idle_timeout` reads Printing while the endstop queries run (not recorded). Nothing heats or moves. If so, `busy()` in the fork's `ss_setup.py` would also read busy then; today only Start check uses it |

## Run 20: reviewed first power-up setup, full self-check (D-137, D-136), 2026-11-10 (fork dev 99c6ee70, S1)

Run by the user on the touchscreen (Settings > Setup and tour) after the D-136 review fixes, following the steps Claude gave. User: "it all works now". Claude did not watch the screen or log during it; the rows are the steps the user was asked to check.

| Check | Result | Notes |
|---|---|---|
| Time zone tap, clock top right stays right | ✅ | |
| Tap the nozzle, "The probe works", OK starts heating | ✅ | |
| Nozzle to 150°C and bed warming on the running page | ✅ | |
| Part fan question | ✅ | |
| "Next: homing", OK, page says use STOP during homing | ✅ | |
| "Self-tests complete", heaters and fan off after | ✅ | |
| Optional: Stop on a notice page, Run it again with a hot nozzle | not reported | Optional steps; the user didn't say whether they were tried. The hot-nozzle wait was checked by screenshot in Run 19 |

## Run 21: Queue page layout and Pager overlay (D-139), 2026-11-14 (fork queue-scroll 7abda553, S1)

Claude drove the touchscreen with the bench devtools and took screenshots (`ks-tap.sh`); the user added jobs to the queue and checked the 4 job and warning cases by eye.

| Check | Result | Notes |
|---|---|---|
| Before the fix, 4 jobs: scroll bar over the remove buttons | ✅ reproduced | User saw it; measured from the screenshot pixels: the buttons ran from y 265 to 321 on a 320 px screen (13 px past where they belong) |
| 3 jobs, printer busy | ✅ | Screenshot, no bar |
| 4 jobs, no title, no arrows | ✅ | User: looked good |
| 5 jobs: 3 rows and arrows "1 / 2", then 2 rows "2 / 2" | ✅ | Screenshots of both pages |
| 5 jobs idle with the next job PLA (filament warning line shows) | ✅ | User: no issue; not photographed |
| Settings, Network, About, Cancel object, Home, Fans, Power, Screen & language | ✅ | Screenshots, nothing clipped or scrolled. Updates, Controls, Move, Print not opened; no long Wi-Fi name or wrapped text row tried |

## Run 22: PZ probe after the mainboard case swap and new toolhead cable, 2026-11-18 (klipper-ui dev 06284d2 config, S1)

The user swapped the mainboard case (wire management) and replaced the toolhead cable (suspected thermistor noise from a bent wire), after which Z probing stopped being reliable. Claude ran the tests through `pi.sh`; the user watched and did the paper check. No config change.

| Check | Result | Notes |
|---|---|---|
| klippy.log since 11-12 | ❌ | 11-12 and 11-13: "No trigger on stepper_z" 3 times each in `PRINT_START` homing, nozzle 185 / 225 °C (same as B-24). 11-15: mesh at X10 Y10 read 0.287, **2.015** (mid-air), 0.264, then "Probe triggered prior to movement" 5 times, mesh failed |
| `PROBE_ACCURACY` 10 samples, lift 10, 5 mm/s, 150 °C, new cable as fitted | ❌ | X133 Y185, X10 Y10, X10 Y170: each "No trigger on probe after full movement" on the first sample (Z went to `position_min` -5 at 0.4 A three times). `G28` at 20 mm/s homed fine just before |
| **After the user gave the new cable a bigger loop** (amount not measured): same test | ✅ | 30 of 30 triggered, no mid-air triggers. X133 Y185: mean 0.031, range 0.038. X10 Y10: mean **1.317**, range 0.034. X10 Y170: mean **1.122**, range 0.043 |
| Paper check (user), nozzle parked at X10 Y10 Z 1.32, cooling from 150 °C | ✅ | Paper drags: the +1.3 mm is the real bed, not a false trigger |
| `BED_MESH_CALIBRATE` (3 × 3), not saved | ✅ | 0 retries. Rows (Y10, Y90, Y170 × X10, X90, X170): 1.352 0.447 -0.598 / 1.159 0.434 -0.520 / 1.106 0.437 -0.285, range **1.95 mm** (over `mesh_warn` 1.5, under `mesh_stop` 3.0, so prints run with the "bed is uneven" warning). Run 17 had the left side 0.66 to 1.02 mm **lower** than the right; now it is 1.39 to 1.95 mm **higher**. The bed or gantry likely moved during the rework (not checked) |
| Not exercised | | A print; Z homing at 20 mm/s more than twice (B-24); why the bed tilt changed; tramming |

## Run 23: Z homing misses after the rewire, and homing at 5 mm/s (D-140, B-24), 2026-11-19 (klipper-ui z-homing-5, S1)

The user reported probing inconsistent again, with the machine audibly shaking when it fails, worst when Z homes from high up. The user swaps between a PLA plate and a PETG plate, which may account for part of the tilt change in Run 22; the PLA plate was on for these tests. Claude ran everything through `pi.sh` with the user at the printer.

| Check | Result | Notes |
|---|---|---|
| klippy.log 11-18 evening to 11-19 | ❌ | `PRINT_START` Z homing: "No trigger on stepper_z" 3 times per attempt on several starts (retries recovered some); one mesh failed after its first point (X10 Y10 -0.294) with 5 misses. X10 Y10 read +1.35 (Run 22), +0.37 (11-18 Benchy), -0.29 (11-19): Z0 moved between homes |
| 5 × (`G28 Z` from Z 10, `PROBE` 5 mm/s at X133 Y185), cold bed, nozzle 150 °C | ✅ | 5 of 5; probe -0.05 to +0.13 |
| Same with the bed at 60 °C | ❌ | First `G28 Z` missed |
| Bed 60 °C, heater off vs on, `G28 Z` from Z 10 and Z 100 | ✅ | Off 5 of 5, on 3 of 3: no miss in 8, not enough to rule the heater out |
| `PROBE` from Z 100 at X133 Y185, bed 60 °C, by speed | 5 mm/s ✅ | 20 mm/s: 4 of 8 clean (-0.06 to +0.01), 2 "samples exceed tolerance", 1 read -1.11, 1 "No trigger". 5 mm/s: 8 of 8, 0.017 to 0.032 |
| **D-140 deployed** (`homing_speed` 5): 10 × `G28 Z` from Z 100, then `PROBE` 5 mm/s from Z 10, bed 60 °C | ⚠️ | 9 of 10 homed, 31 to 32 s each; probe after each 0.000 to 0.004 (one 0.025). Home 10: "No trigger on stepper_z" |
| Not exercised | | A print start on D-140; the PETG plate; homing from Z 165; Z current while probing (0.4 A, B-23) |

## Run 24: Z homing from rising heights after the heatsink fix (D-141, B-24), 2026-11-23 (klipper-ui claude/z-homing-speed-optimizer-5f455a, S1)

The user found the heatsink loose after more homing problems and tightened it. Run with the user's OK after a print ended, through `PI_HOST=biqu@192.168.1.160 scripts/pi.sh 'python3 -' < scripts/probe_check.py` (the S1 moved from 192.168.0.102 to 192.168.1.160; starstack-s1.local didn't resolve from the PC at 10.0.0.18).

| Check | Result | Notes |
|---|---|---|
| `python scripts/probe_check.py --selftest` (pass/fail logic, PC) | ✅ | Pass, mid-air (-0.4), late (+1.1) and miss verdicts |
| On the S1: `G28 Z` from Z 5, 10, 20, 40, 80, 120, 160 at X133 Y185, `PROBE` 5 mm/s after each within 0.1 mm | ❌ | Bed 45 °C cooling, target 0. Z 5 -0.026, Z 10 0.080, Z 20 0.018, Z 40 0.057, Z 80 0.331 (fired high, logged as "late" by a label bug fixed later), stopped, 178 s. **User: the raise to Z 80 (+3 homing lift, about 83 mm real) hit the top of the Z travel**, **User: the nozzle never got near the bed in any of it**: every home and every probe fired in mid-air, together, so the probe agreed with the home (readings near 0 meant nothing) and each home's 3 mm lift plus the next raise climbed the head into the top of Z. The PZ is firing in mid-air at the homing point after the heatsink was tightened. Test flaw fixed: each home is now checked against motor steps (`GET_POSITION`), heights capped at 40 |
| Failure prompt shows on the touchscreen and in Mainsail | ✅ | `action:prompt_end` in the G-code store afterwards: it showed and OK was pressed |
| Rerun with the step check, head lowered by hand first, bed 29 °C cooling | ❌ as expected | First `G28` (baseline), then from Z 5: `G28 Z` set its zero 1.998 mm above the baseline (steps), probe after it 0.000 (fired at the same false height). Stopped after one round, 66 s, no climbing; prompt sent. Not seen by the user whether the baseline home itself touched the bed |
| Z raised 20 mm (5 mm/s), nozzle 59 °C cooling: `QUERY_PROBE` at rest | ✅ | Open 5 of 5: nothing presses on the PZ, wiring holds at rest |
| `QUERY_PROBE` polled for 45 s while the user tapped the nozzle | ✅ (by the user) | 90 reads (one per 500 ms), 0 triggered. Inconclusive: a PZ trigger is likely a short pulse that 500 ms polling misses; user: tapped, and the probe works; tapping any part of the heatsink or the toolhead sets it off too. So the PZ works and is very sensitive: the mid-air homes come from shake during Z moves, not a dead or preloaded probe |
| Test A (void, step bug): Z current while probing 0.4 → 0.6 A (Pi `printer.cfg` line 110 only, backup `printer.cfg.pre-probe-current`, `FIRMWARE_RESTART`, ready, no new klippy errors), probe check rerun, bed 28 °C | ❌ | From Z 5 the zero moved +1.904 mm (0.4 A: +1.998), probe 0.000, 69 s. No real change. Pi restored from the backup, restarted, ready |
| Watched homes, original config: `_PROBE_HOT`, `G28` (home 1), 10 s, `G0 Z10` at 5 mm/s, `G28 Z` (home 2) | ❌ | User: **home 1 both touches perfect. Home 2: first touch stopped in the air instantly**, the later touches looked fine. Steps: home 2 zero +3.962 mm vs home 1. Home 1's Z descent came long after the override's 3 mm lift (X/Y homing in between); home 2 descended right after its lift (`G0 Z3 F1200`, 20 mm/s, faster than D-109's 5 mm/s) plus the 0.5 s `activate_gcode` pause. Points to the toolhead still ringing from the lift when the descent starts |
| Test F: homing override lifts (lines 209, 230) F1200 → F300 (5 mm/s, as D-109), Pi only, backup `printer.cfg.pre-probe-lift`, restart ready; probe check | ❌ by steps | From Z 5 zero +2.000 mm, probe 0.000, 63 s. Same as without F (1.998, 1.904). Exactly 2 mm three times while the user saw home 1 perfect makes the step measurement itself suspect; not watched. F left on the Pi for a watched rerun |
| Watched homes with F on, twice | ✅ by eye | User: home 1 perfect both times; home 2 perfect (second run; first run not watched). Steps said +4.07 and +3.997 mm: wrong, see next row |
| **Step check bug** | ❌ → fixed | `GET_POSITION` read stepper_z 117 at Z 10, Z 5 and Z 3: Moonraker returns once a move is queued, so the step count lagged. Every step result before this row (the 2 mm and 4 mm shifts, test A, test F's first run) is void, and so is the earlier "instant stop" reading (same 4 mm, two lifts in a row look like a stop). Fix: `M400` before `GET_POSITION`. Recheck: plain move Z5→Z3 shift 0.0, across a `PROBE` 0.0 |
| Probe check with the fixed step check, F on, bed 28 °C, home 1 watched | ✅ | Z 5 +0.037 / -0.000, Z 10 +0.039 / -0.050, Z 20 -0.003 / -0.047, Z 40 -0.034 / -0.014 (zero moved / probe), 141 s. Not yet known whether F or the tightened heatsink made the difference: a control run without F is next |
| Control: original 20 mm/s homing lifts restored from `printer.cfg.pre-probe-lift` (test F saved as `printer.cfg.test-f`), restart ready, probe check, bed 23 °C | ✅ | Z 5 +0.073 / -0.023, Z 10 +0.003 / -0.001, Z 20 -0.003 / 0.003, Z 40 -0.001 / -0.010, 142 s. Passes without F, so the tightened heatsink fixed homing; F not shown to matter. Pi left on the original config (matches the repo). User: home 1 touched the bed |
| **D-142 deployed** (repo config, both homing lifts F300), probe check, bed 23 °C | ✅ | Z 5 +0.001 / 0.002, Z 10 -0.032 / 0.020, Z 20 +0.032 / -0.002, Z 40 -0.033 / 0.007, 139 s. Home 1 not watched this time (watched twice before on the same setup) |
| `--selftest` after the step check: mid-air home (shift +21.5 with probe 0.018) fails, 2 mm of steps for a 2 mm drop passes; `GET_POSITION` reply on the S1 parses (mcu stepper_z, toolhead Z) | ✅ | Read-only on the S1, no motion |
| **Touchscreen: Settings > Advanced > Probe check** (fork `probe-check` 20d7e9b0, klipper-ui branch 8ee5663 on the Pi, installer not run) | ✅ (user: all good) | Two runs from the screen. Run 1: Z 5 / 10 / 20 / 40 zero moved -0.001, +0.041, -0.003, -0.039; probe 0.012, -0.041, -0.025, 0.026, 145 s. Run 2: zero moved -0.034, -0.001, +0.081, -0.004; probe 0.053, 0.054, -0.013, -0.010, 123 s. Both PASS and JSON parsed by the screen. +0.081 is close to the 0.1 limit: watch it |
| Changed after the screen test (user): setup and Advanced both do one full home, then lift to Z 150 and home all the way down (`TOP_MARGIN` 15 below `position_max` 165). klipper-ui script and fork texts committed locally, **not pushed, not on the Pi, not run**. User stopped for the night: nothing more runs on the machine until they resume | ⏳ | |
| 2026-11-24, single long home version on the S1 (klipper-ui cd3520f, fork afb3ff1b), Settings > Advanced, cold start | ❌ | Run 1: full home fine, then `G28 Z` from Z 150 **fired in mid-air 94.7 mm early** (about 58 mm above the bed), probe 0.000 at the same false height; check failed it correctly, 110 s. Run 2 started right after from that false zero: its lift to "Z 150" went about 95 mm higher for real; the user pressed STOP ("Shutdown due to webhooks request"), user: no damage. **Long descents still fire in mid-air with the heatsink tight** (all passing tests started at Z 43 or lower). A fixed height suggests the drag chain or cable flipping or snagging there: check whether it repeats at the same height |
| Check changed (user): homes from Z 10, 40, then 150, each checked before the next lift | | klipper-ui 312d886, fork 262d4f79, on the Pi |
| Stepped check on the S1 (run by Claude via `pi.sh` at the user's request; head lowered by hand, `FIRMWARE_RESTART`, ready, no errors), bed 20 °C | ❌ | Z 10 zero -0.040 / probe -0.010, Z 40 -0.038 / 0.017, **Z 150: "No trigger on stepper_z after full movement"** 157 s. **User: not a miss.** The first touch stopped in mid-air; the second touch (3 mm retract, a few mm of travel) ran out far above the bed, hence "No trigger". User: it stopped about 90 mm above the bed (the morning's mid-air stop was about 58 mm by steps): different heights, about 13 and 19 s into the descent, while 9 s descents (from Z 43) pass. Points to random vibration triggers on long travel, not one spot on the drag chain. So every failure is a mid-air trigger on a long descent, and B-24's "No trigger" print-start errors are likely the same: the double touch turns a mid-air first touch into an error. The steps worked: the check stopped safely. Short descents (Z 43 and below) pass |
| Stepped check after a drag chain fix by the user (PZ still preset 1), Z lowered by hand, bed 21 °C | ❌ | Z 10 -0.003 / -0.043, Z 40 +0.039 / -0.042, **Z 150: mid-air, 102.2 mm early (about 51 mm above the bed)**, probe 0.000 at the false height, 156 s. Mid-air heights so far: about 58, 90 (by eye), 51 mm |
| **D-143 deployed** (homing X45 Y185, `NOZZLE_CLEAN` park X133; backup `printer.cfg.pre-homing-spot`, klipper-ui 17cbead on the Pi, `FIRMWARE_RESTART` 08:47, ready, no errors, 14 SAVE_CONFIG lines kept), stepped check 3 times, bed 22 °C | ⚠️ 2 of 3 | Run 1 PASS: Z 10 +0.042 / -0.001, Z 40 +0.037 / -0.010, **Z 150 +0.000 / 0.001**, 197 s. Run 2 PASS: Z 10 -0.001 / -0.002, Z 40 +0.004 / -0.006, Z 150 -0.080 / -0.003, 157 s. Run 3 FAIL: Z 10 +0.000 / -0.005, Z 40 +0.002 / 0.038, **Z 150 "No trigger"** (mid-air first touch), 126 s. From Z 150 today: X133 0 of 3, X45 2 of 3 |
| After a second small drag chain change by the user, X45, PZ preset 1, stepped check 3 times, bed 23 °C | ✅ 3 of 3 | Run 1: Z 10 +0.034 / 0.029, Z 40 **+0.100** (at the limit) / -0.051, Z 150 -0.014 / -0.021, 184 s. Run 2: +0.008 / -0.032, -0.042 / 0.033, -0.001 / 0.035, 150 s. Run 3: +0.001 / -0.016, -0.024 / 0.000, +0.001 / 0.015, 150 s. User: it worked all summer; the main change since is a rigid strain relief casing on the toolhead wire. Claude: most likely root cause (a rigid section pivots and stick-slips as the cable arc changes with Z, knocking the toolhead; fits random heights, long descents only, and every cable-path change helping). Proof test: casing off or loosened, homing back at X133, 3 runs |
| **Touchscreen setup self-check** (fork `probe-check` cda5c79b with "back left" texts; devtools turned on for the run with the user's OK, then removed and KlipperScreen restarted) | ✅ | Tap: probe felt it. Nozzle reached 150 °C, bed warmed to 30 °C, part fan confirmed by the user. New homing notice text shown. Homing check: Z 10 +0.003 / -0.001, Z 40 -0.002 / 0.001, Z 150 -0.026 / 0.027, PASS 135 s. "Did the nozzle touch the bed the first time?" page shown; user saw it touch and tapped Yes; "Self-tests complete" with every row OK. Heaters and fan off afterwards |
| Pre-merge review fixes (4 Important): the check runs in two parts with the first-touch question between them, so the lift near the top only follows a home the user saw reach the bed; the script sends nothing once a print has started; doc fixes and missing deploy rows. Offline: part flags pick 10/40, 150 and all three; part 2 refuses when Z isn't homed; no G-code is sent while printing; the fork runner passes the part flag | ✅ offline | Not run on the S1 yet |
| **Two-part check on the S1 screen** (Pi on `dev`: klipper-ui c3c31d2 checked out without the installer, touchscreen b8510caa; devtools on for the run, then removed and KlipperScreen restarted), Settings > Advanced | ✅ | Part 1: Z 10 +0.000 / 0.000, Z 40 +0.001 / -0.001, PASS 113 s; the question dialog (Stop, No, Yes, it touched) fits and Z stayed low while it waited. User saw the first touch reach the bed and tapped Yes. Part 2: Z 150 -0.002 / 0.000, PASS 95 s; "Probe check passed". Nozzle heater off afterwards. Pi `printer.cfg` still has the D-NEW comments (comments only) and Klipper hasn't reloaded the "back left" macro text yet |
| **Print start after D-143** (`Part Studio 1(3)_PLA_10m15s.gcode`, Overture PLA profile, profile check OK; user: plate clear, PLA loaded), started 09:37 through the `print-job` skill | ✅ | `PRINT_START` stages once each, no retries: bed 55 °C (09:37), nozzle (09:39), home with Z at X45 (09:40:13), nozzle clean with the re-home and park at X133 (09:40:29), cool to 150 °C (09:40:39), mesh (09:41:22), final heat (09:42:35), printing 09:43:07. No probe errors in klippy.log from the print's start. Mesh: left edge +1.40 to +1.65, right edge -0.25 to -0.33 (the known left-high tilt) |
| Not exercised | | The setup self-check with the two parts; the setup check's No → failure page → Try again path on the screen; a print start since the cable work; homing with the bed at print temperature; the new cable without the rigid casing at X133 (B-24) |

## Run 25: release check for v0.6.1 → next (D-137..D-143), 2026-11-24 (klipper-ui dev 6f416b3, fork dev b8510caa, S1)

Run by Claude from the S1's state, history and logs plus today's tests; what wasn't exercised is named.

| Check | Result | Notes |
|---|---|---|
| What goes out has a passing Run on the S1 | ✅ | First power-up setup (D-137): Runs 18 to 20. Queue page (D-139): Run 21. Z homing 5 mm/s (D-140): Run 23. Probe check, homing lifts, homing at X45 (D-141 to D-143): Run 24, incl. a print start. `install.sh` time zone rule (B-26 note): root-installed, reaches printers only when the user runs `install.sh` with sudo |
| S5 macro and config diff main..dev | ✅ | Macros: one error text (back right → back left). printer.cfg: homing lifts F300, homing X45, `NOZZLE_CLEAN` park X133, Z `homing_speed` 5, comments. No limit, heater or endstop changes |
| S8 secrets in the main..dev diff | ✅ | Only rule text about never committing them |
| F1 Klipper | ✅ | ready, v0.13.0-501 |
| F2 Moonraker | ✅ | v0.10.0-2, no warnings, no failed components |
| F3 Mainsail from the PC | ✅ | Loads with live temperatures and the finished job |
| F5 KlipperScreen | ✅ | active, no tracebacks in the last 300 log lines (on fork dev) |
| F7, F8, F10 partly: home, start a print, mesh | ⚠️ | Run 24 print start: home, nozzle clean, mesh, then the 10 min print completed (Mainsail, F3). Not this cycle: F7 jog, preheat, cooldown, fan, load/unload; F8 upload, pause, resume, cancel by hand (18 prints were canceled since v0.6.1, per history) |
| F12 under-voltage | ✅ | The only `dmesg` hit is the SD card driver's boot notice |
| Prints since v0.6.1 (11-10) | ⚠️ | 46 jobs: 25 completed, 18 canceled, 3 shutdowns; 36.5 print hours. Shutdowns 11-15 (Dragon PETG) and 11-16 (Mainboard + Pi Case ×2): cause not recoverable, klippy logs only go back to 11-18. 11-20 and today: STOP (webhooks request) |
| Update Manager | ✅ | All valid, clean, no warnings. It still lists the branches from before today's checkouts (KlipperScreen queue-scroll, klipper-ui main) until its next refresh |
| Not exercised this cycle | | S1/S2/S3/S4/S6/S7 by hand (no UI safety code changed since v0.6.1 except the setup pages, whose STOP rail shows in Run 19); F4 Mainsail mobile; F9 live tuning; F11 rollback |

## Run 26 new S1 bring-up: blank card to flashed board, 2026-11-26 (klipper-ui claude/printer-flash-test-346061, new S1 at 192.168.1.161)

Second printer, the production standard (D-172). Toolhead board not connected. Each step with the user's OK.

| Check | Result | Notes |
|---|---|---|
| SD card written and verified | ✅ | CB1 V3.0.0 Debian 12 Klipper image; SHA256 matched BTT's; read back block by block, 0 differences. First tries failed because Windows grabbed the card once it saw the Linux partitions (format pop-up): partition table now written last |
| First boot on Ethernet, TFT35 shows the touchscreen app | ✅ | User: not white anymore. Hostname still `bigtreetech-cb1` |
| SSH with the project key | ✅ | User ran the key command |
| `install.sh --printer=s1` | ✅ | Type `s1`, `starstack_s1_common.cfg` linked, Katapult cloned, services active, touchscreen on the fork v0.4.7-359 |
| Klipper and Moonraker to the pinned versions | ✅ | Klipper v0.13.0-501, Moonraker v0.10.0-2 |
| Micro4 firmware through Katapult | ✅ | Katapult present; flashed and verified; board reports v0.13.0-501, serial E6647C7403262937 |
| Starting config deployed (type guard passes) | ✅ | Repo PID kept on the new Pi (no SAVE_CONFIG block there) |
| Unplugged nozzle sensor stops the printer | ✅ | Reads -14.3 °C, Klipper shuts down: `MCU 'mcu' shutdown: ADC out of range`. Bed sensor 22.6 °C |
| `deploy-cfg.sh` reports the real state | ❌ → ✅ | It said "ready" before the range check fired a few seconds later; now looks again after 6 s and reported `shutdown` on a second deploy |
| Not done yet | | Toolhead board, heaters, motors (`STEPPER_BUZZ` for X and E directions), X homing on DIAG gpio13, measuring the bed, brush, Z top; hostname |

### Run 26 new S1 bring-up, part 2: port path and first-boot flash (D-176, D-175), 2026-11-26 (klipper-ui 51ead41, new S1)

| Check | Result | Notes |
|---|---|---|
| New helper installed by `install.sh` (user, sudo) | ✅ | Installed copy matches the repo; service active |
| Board found by the USB port path | ✅ | `serial: /dev/serial/by-path/platform-5310400.usb-usb-0:1:1.0`; Klipper connects, then shuts down on ADC out of range (nozzle sensor unplugged) |
| Helper `--check` with Klipper shut down | ✅ | "board firmware matches (v0.13.0-501-gc9d904aa9)" |
| Helper `--flash` with Klipper shut down | ✅ | Built, flashed through Katapult (162 pages verified), "Board firmware updated to v0.13.0-501", result "flashed"; Klipper back in shutdown (sensor still unplugged) |
| Time from flash to done | ⚠️ → fixed | 2 min wait for ready that can't come; now stops at ready or shutdown (not yet on the S1) |

### Run 26 new S1 bring-up, part 3: toolhead wiring, fans, nozzle heater (D-177), 2026-11-27 (new S1)

| Check | Result | Notes |
|---|---|---|
| Toolhead connected, Klipper starts | ❌ → ✅ | Shut down: nozzle -94 °C and bed -109 °C (both open), PZ 5V LED off, a part fan running on the hotend fan line (shutdown runs gpio16 at 100%). With the toolhead unplugged the bed read 23 °C. Cause: the hat-to-toolhead cable was backwards at the hat (user). Fixed: ready, nozzle 23.3 °C, bed 23.6 °C, PZ LED on, `QUERY_PROBE` open |
| Part fans | ❌ → ✅ | Fan 1 screamed and stopped; scratched turned by hand (bearing). Fan 2 (new model) the same at 50%. Fan 3 pinched wire. Fan 4 still with reversed red/black: did not spin; rewired: spun 1 s at 50% and stalled with a whine, steady at 100% on both connectors. The new model needs 25 kHz (D-177): 20 Hz and 500 Hz none steady at 30/50/70%; 25 kHz all run, 30% clicks, 35% clean; floor 40% |
| Fan plug wire order | ⚠️ | Production part and heatsink fans come with red and black swapped against the working fan; user re-pinned them. Commissioning step added |
| Heatsink fan (new model, re-pinned) | ✅ | 100% as soon as the nozzle has a target; user: only the heatsink fan ran |
| Nozzle heater | ✅ | 24 → 55 °C in about 12 s, peak 57.4 °C, held about 56 °C (prototype PID; PID tune later) |
| Fan config deployed | ✅ | Live: `cycle_time` 4e-05, `hardware_pwm` True, `off_below` 0.4; 50% runs, 35% request gives speed 0 |
| Not done yet | | Fan 2 at 100% (probably fine), bed heater, `STEPPER_BUZZ` X and E, X homing on DIAG gpio13, measuring, PETG fan minimums, hostname |

### Run 26 new S1 bring-up, part 4: self-check, motors, X homing (D-178), 2026-12-04 (new S1, now 192.168.0.243)

| Check | Result | Notes |
|---|---|---|
| Fan 2 (new model) out of its case | ✅ | Clean at 100/40/50/70%; it scraped in the case: the new fans' blades stick out further, case to be widened (user, Onshape) |
| Touchscreen first power-up self-check | ✅ | User: all passed (sensors, nozzle tap, heaters, part fan); homing skipped on purpose. Nozzle cooling from 115 °C afterwards, targets 0 |
| `STEPPER_BUZZ stepper_x` | ✅ | X motor turned; the axis didn't follow at first: X belt slack (user tensioned it) |
| `STEPPER_BUZZ extruder` (old map, uart 2) | ❌ → ✅ | Shutdown `TMC 'extruder' reports error: DRV_STATUS: 80130090 s2vsa=1 olb=1`, also with the "extruder" unplugged (`801300d0`, a motor still energized). That driver had the Y motor. Coil pairs on X, Y and Z plugs were in the wrong order (user fixed); config corrected (D-178); buzz then clean |
| UART address map, no motion | ✅ | Enable one driver, read IOIN at every address: X enable → 0, Y → 3 (old map), Z → 1; matched the config, so the swap was in the plugs, not the addresses |
| Buzz after the fix: extruder, Y, Z, X | ✅ | Each moved only its own motor (user), no driver fault; X `DRV_STATUS 40190000` energized: no flags |
| Directions (`FORCE_MOVE` +10 mm) | ✅ | X right (toward homing end), Y nozzle further back |
| `G28 X` | ✅ | Homed at 195.0; user: stopped at the right end with a soft bump. DIAG gpio13 proven, SGTHRS 80 works here |
| `G28 Y` | ✅ | Homed at 206.0; user: stopped at the back end. DIAG gpio15 proven |
| Whine after homing | ⚠️ watch | Loud whine with X and Y homed, from Y (stopped when Y was switched off). Held still: 0.8 A StealthChop quiet, 0.5 A quiet, SpreadCycle whines; homed again: slight noise against the end, quiet 5 mm off it. Not reproduced; no config change. Note what ran before it if it returns |
| PZ probe tap | ✅ (self-check) | Proven by the touchscreen self-check; polling QUERY_PROBE (about 1.3 reads/s) is too slow to catch a tap |
| Z direction | ❌ → ✅ | `FORCE_MOVE stepper_z +5` moved nozzle and bed closer (the coil-order fix reversed Z): `dir_pin: !gpio0`, deployed D-147, then +5 moved them apart. Unfixed, homing's 3 mm lift would have pressed the nozzle into the bed |
| Homing spot X45 Y185 | ✅ | After `G28 X Y`: over the bed, clear of edges, clips and screws (user) |
| `G28 Z` | ✅ | Heated to 150 °C first (D-131), touched the bed and stopped (user), homed `xyz`, nozzle target back to 0 |
| Extruder direction | ✅ | 200 °C (78 → 200 in about 40 s), Z raised 10 mm, `M83` `G1 E10 F120`: plastic came out (user). Nozzle off after |
| Not done yet | | Measuring bed corners (X0/Y0, travel), brush, Z top, PETG fan minimums, fan case, hostname |

### Run 26 new S1 bring-up, part 5: front-left corner (X0 Y0), 2026-12-04 (new S1, 192.168.0.243)

| Check | Result | Notes |
|---|---|---|
| X20 Y20 at Z5 | ✅ | About 20 mm from the left and front edges (user): limits lowered to X -2, Y 0 (deploys D-148, D-149; the first edit only matched X) |
| Stepping to X0 Y0 (10, 5, 0) | ✅ | Clear of the frame at every step (user) |
| X0 Y0 with endstops 195 / 206, at Z5 | ⚠️ | 2 mm inside on X, 3 mm past the front on Y (user): endstops 197 / 203, homing spot X47 Y182 to stay in place (D-150) |
| Same at Z1 after `G28 Z` | ⚠️ | Both off the bed: X 2-3 mm, Y 1-2 mm (user; the Z5 reading had parallax): endstops 194.5 / 201.5, homing spot X44.5 Y180.5 (D-151) |
| Full `G28`, X0 Y0 at Z1 | ✅ | On the corner (user). Travel reaches 2.5 mm left of the bed edge. Read by eye, about ±1 mm |
| X180 Y180 at Z1 (corner layout) | ⚠️ | About 5 mm inside the right and back edges (rough look) |
| Plate size | ✅ | 188 x 192 mm (user). Layout (user): build area 4 mm from the left, right and back edges, 8 mm from the front for the purge line |
| X0 Y0 measured carefully at Z1 | ✅ | 2.5 mm right and 2 mm behind the plate's corner: endstops 193 / 195.5, `position_min` X -4 / Y -6, homing spot X43 Y174.5 (same physical place), deploy D-152 |
| Centered layout at Z1 after full `G28` | ✅ | X0 Y0: 5 mm from the left, 8 from the front; X180 Y180: 4 from the right, 4 from the back (user). Y sums to 192 exactly, X to 189 vs 188 (eye reading): travel is to scale, no further change |
| Purge park at Y -4 (this printer only) | ✅ | `[gcode_macro _SS] variable_start_park: [0, -4, 15]` in `config/s1/printer.cfg` (deploy D-153); live `start_park` [0, -4, 15], `purge_mm` still 50 (rest of _SS intact). X0 Y-4 at Z1: over the plate, about 4 mm from the front edge (user). First purge line not printed yet |
| Not done yet | | First purge line (outside the mesh: watch its squish), Orca `printable_area` 180 x 175 vs 180 x 180, brush, Z top, mesh area, park values, PETG fan minimums, fan case, hostname |

### Run 26 new S1 bring-up, part 6: brush and Z homing spots, 2026-12-04 (new S1, 192.168.0.243)

| Check | Result | Notes |
|---|---|---|
| Brush found by jogging at Z15 | ✅ | Behind the plate's back middle: bristles from Y186 to about Y191 at X90 (user), so 5 mm deep, center Y188.5 |
| Brush height | ✅ | Tip touches the bristles at Z2.5 (user); `brush_z` 2.0 to scrub |
| Y wipe | ✅ | `wipe_dist_y` 2 on this printer only: the shared 5 would leave the 5 mm brush and drag over the plate's back edge (Y184) |
| `NOZZLE_CLEAN` (deploy D-154) | ✅ | Wiped well (user); no errors, ended homed at 150 °C. The re-home went to the homing spot, not `park_x`: the bed box is still empty |
| Z homing spot moved onto the back flanges | ✅ | Y186, outside the build volume, like the prototype (user; deploy D-155): `G28` touched and stopped (user) |
| Spots shifted 3 mm (user) | ✅ | Homing X46 Y186, clean spot X128 Y186 (deploy D-156); `G28` homed at X46 Y186, no errors. X128 not exercised yet (needs the bed box) |
| Spots 10 mm further (user) | ✅ | Homing X56 Y186, clean spot X118 Y186 (deploy D-157); `G28` and `NOZZLE_CLEAN` no errors, both homed Z at X56 Y186 (bed box still empty) |
| Bed box D-158 (Y 0 to 186) | ⚠️ | Deployed by a stopped command, never homed with; replaced by D-159 |
| Bed box 180 x 180 plus 2 mm windows at both spots (user) | ✅ | Z homes in place in the box or within 2 mm of X56 Y186 or X118 Y186, anywhere else at the homing spot (shared `[homing_override]`, 13 positions rendered, prototype unchanged). Branch pushed, `deploy-cfg.sh D-159 --cfg --install` (install stopped at step 9, the update helper's sudo; files were in place, so a firmware restart loaded them). `G28` at X56 Y186; `NOZZLE_CLEAN` re-homed at X118 Y186, no errors |
| Brush X checked, clean spot moved right (user) | ✅ | Nozzle at X90 read about 5 mm left of the brush center; X0 and X180 both about 4 to 5 mm in from the plate edges, so X is right and the brush sits off center: `brush_x` 95. Clean spot back to X131 (X118 came from misreading "10 mm more" as continuing left; user: too far left). Deploy D-160; `G28` at X56, `NOZZLE_CLEAN` re-homed at X131 Y186, no errors |
| Brush center jogged at Z5 (user) | ✅ | X95 read 3 mm right of center: `brush_x` 92 (deploy D-161). `G28`, then `NOZZLE_CLEAN` centered on the brush (user), re-homed at X131 Y186, no errors |
| Mesh area 10 to 170, park X0 Y180, Y DIAG marker cleared (deploy D-162) | ✅ | Live `_CLIENT_VARIABLE` park X0 Y180 for pause and cancel. `G28`, then `BED_MESH_CALIBRATE` 3 x 3 over 10,10 to 170,170 at 150 °C: no errors, no retries. Rows front to back: [-0.020, 0.423, 0.987], [-0.238, 0.145, 0.771], [-0.320, 0.242, 1.025]: right side about 1.0 to 1.3 mm higher than the left over 160 mm, front to back nearly flat. Tram before the first print. Park move to X0 Y180 Z10 done (check over the plate: user) |
| Tram: X gantry bracket (the bed has no screws, user) | ✅ | First adjustment went the wrong way: right side +2.10 to +2.17 mm. Second (user): 3 x 3 rows front to back [0.092, -0.024, -0.029], [-0.139, -0.281, -0.268], [0.139, -0.164, 0.014]: 0.42 mm range (warning above 1.5), left to right within about 0.1 mm; the middle row dips about 0.2 mm (bed shape, not tilt). No probe errors |
| First print: 3DBenchy, Overture PLA, 0.20mm Balanced (`print-job`, repo profile, check OK) | ❌ | First start canceled by a wrong PETG answer at the filament check (user); `loaded_material` set back to PLA, restarted. `PRINT_START` ran through: nozzle clean at X92, mesh (range 0.35 mm, same shape as after the tram), purge line at Y -4 looked good (user). Printing at 3% after 165 s. Peeled off the textured PEI side; canceled (user). Cause not known yet: the PLA profile turns the part fan to 100% at layer 2 (fan off on layer 1, `full_fan_speed_layer` 0, minimum 100%) and this unit's fans are stronger than the prototype's; plate cleanliness and first layer squish not checked |
| Not done yet | | Moved to part 7 |

### Run 26 new S1 bring-up, part 7: Y and E driver slots swapped, 2026-12-04 (new S1, 192.168.0.243)

| Check | Result | Notes |
|---|---|---|
| Y and E swapped on the board (user) | ✅ | The Y cable rerouted to clear the screen. Y now on the prototype's Y slot (step gpio23, dir gpio22, enable !gpio24, uart 3, DIAG jumper moved to gpio12), E on the prototype's X slot (step gpio26, dir !gpio25, enable !gpio27, uart 2); each motor kept its own dir polarity. Deploy D-163: ready, no klippy.log errors, live configfile shows the new pins |
| `G28 Y` | ✅ | Stopped at the back (user), homed at Y195.5, no errors |
| Extruder direction | ✅ | `M109 S200`, `G1 E10 F120`: plastic came out (user); heater off after. Still the Galileo 2 values (rotation_distance 47.088, gear ratio 9:1), not the custom extruder |
| Benchy retry on smooth PEI with glue | ❌ | Canceled during `PRINT_START`, 0 s printed; reason not recorded |
| Z repeatability before reseating the plate | ❌ | Same home: center 0.004, X40 Y40 -0.154, X20 Y20 -0.200 (touches spread 0.081). After a new `G28`: X20 Y20 +0.074, center +0.159. The spots shifted by different amounts (0.155 and 0.274), so the plate was moving, not only Z0 |
| Z repeatability after reseating the plate (user wiped the magnet and plate underside) | ✅ | Three `G28` then `PROBE` at X90 Y90: 0.172, 0.166, 0.166 (range 0.006 mm), touches within 0.004 mm. Homing is repeatable; the center sits about 0.17 mm above the homing spot height, which the mesh in `PRINT_START` covers |
| D-164 deployed: early heat, skip at 148 °C or hotter, mesh 20 to 160 | ✅ | Live config checked after a firmware restart by hand (install stopped at the update helper's sudo) |
| `G28` with a hot nozzle cooling (176 to 154 °C, heater off) | ✅ | No heat or wait, 26 s, no errors. The nozzle hadn't cooled below 148 °C, so the cold path wasn't exercised |
| Center probe after that home, nozzle cooling at about 120 °C | ❌ | 0.352, 0.351, 0.349: 0.351, about 0.18 mm off the steady homes (0.166 to 0.172). The home and/or probe while the temperature moved shifted Z0. User picked A: skip the 150 °C wait only for a heater steady at 150 °C or hotter |
| Cold `G28` after D-165 (29 °C) | ✅ | 150 °C set at the start: 33 °C at 3 s while X homed, Y homed by 6 s, at the homing spot by 9 s with "Nozzle to 150°C to probe". 149 °C at 32 s, peak 152.0, held, Z touched at about 47 s at 150.9 °C, heater back off, done in 55 s, no errors |
| Center probe right after it (nozzle cooling 150 to 143 °C, like the 0.166 to 0.172 reference) | ❌ | -0.137, -0.137, -0.138: -0.137, about 0.30 mm off the reference. Readings so far, center vs homing spot: 0.004, 0.159, 0.166 to 0.172 (3 homes), 0.351 (home while cooling), -0.137. Each set is tight, but the gap between the homing spot and the center changes from session to session, while the plate was reseated and its corner pressed in between. Suspect: the homing spot on the plate's back flange, or the plate, moves |
| Homing spot X56 Y186 probed right after that home (nozzle cooling at 93 °C) | ❌ | -0.158, -0.159, -0.316: about 0.16 mm low (cooling) and one touch 0.16 mm deeper still |
| Steady 150 °C, Z homed at X61 Y186 (5 mm toward the wiper, runtime `SET_GCODE_VARIABLE` only, user), then X61 Y186 and the center three times each, alternating | ⚠️ | Center: 9 touches -0.134 to -0.136, all tight: -0.135 every time. X61 Y186: 0.001, 0.000, -0.001, 0.000, 0.001 but also -0.316, -0.233, -0.235 (3 of 9 touches 0.23 to 0.32 deep, no pattern). X61 is no better than X56: the flange gives way under some touches; the center doesn't. -0.135 matches the -0.137 after the cold home, so at a steady temperature home and center agree. Runtime spot set back to X56 |
| Bed mesh with `samples_tolerance` 0.05 (D-166), steady 150 °C, bed cold, `G28` at X56 | ✅ | 27 touches, no retries, no errors; every point's 3 touches within 0.004 mm. Rows front to back (X20, X90, X160): [-0.223, 0.109, 0.548], [-0.415, -0.129, 0.354], [-0.166, 0.071, 0.602]: range 1.02 mm (warning 1.5). Center -0.129, close to the -0.135 before |
| Tilt since the tram | ❌ | After the tram (part 6) left to right was within about 0.1 mm (range 0.42). Now the right side is 0.77 mm higher than the left over 140 mm, front, middle and back alike: the X gantry tilt moved. Check the X gantry bracket screws, then tram again |
| Re-tram after checking the X gantry bracket screws (user) | ✅ | Mesh at a steady 150 °C, tolerance 0.05: no retries, no errors. Rows front to back: [-0.119, -0.169, -0.129], [-0.322, -0.401, -0.319], [-0.061, -0.170, -0.061]: right minus left -0.010, 0.003, 0.000; range 0.34 mm, the middle row dips about 0.25 mm (bed shape, as in part 6) |
| Second mesh, same conditions, new `G28` | ✅ | No retries, no errors. Every point within 0.002 mm of the first mesh; range 0.341, right minus left -0.010, 0.005, 0.002. The tram holds and Z homing at X56 repeated this time |
| Benchy retry: Overture PLA, 0.20mm Balanced, smooth PEI with glue, fan unchanged (user) | ✅ | Completed, 67 min, 3995 mm of filament; "finished just fine" (user). `PRINT_START` mesh 20 to 160: rows front to back [0.004, -0.027, 0.029], [-0.184, -0.300, -0.161], [0.078, -0.032, 0.070], range 0.38 mm, left to right within 0.07 |
| PID tune at print temperatures (after the Benchy, head at Z100, part fan off) | ✅ | Nozzle at 200 °C: Kp 33.715, Ki 3.746, Kd 75.859 (was 32.936, 3.852, 70.400). Bed at 60 °C: Kp 63.290, Ki 1.090, Kd 918.499 (was 61.377, 1.041, 904.551). `SAVE_CONFIG` (backup `printer.cfg.pre-pid`), ready, live values match; copied into the repo `printer.cfg` block. `SAVE_CONFIG` also stored the Benchy's mesh as profile `default` on the Pi (not copied: `PRINT_START` meshes every print) |
| Z top, nozzle at the center (session-only `SET_KINEMATIC_POSITION` offset of 10 mm above the 165 limit) | ✅ | Gap to the top measured by the user: 14.4 mm at Z170, 9.4 mm at Z175, so the top is about 184.4 and the steps agree. `position_max` 182 (user), build height stays 180; no `NEW-S1` values remain. Deployed (D-167): live Z max 182, `G28` after it homed normally |
| Preset check on the printer (D-168): Benchy sliced with `StarStack S1 Prototype`, uploaded as `Benchy PROTO test.gcode` and started on the new S1 | ✅ | Refused within 8 s: state cancelled, bed and nozzle targets 0 (nothing heated), card "The file was sliced for another printer", detail "file StarStack S1 Prototype, this printer StarStack S1". Test file left on the printer (user deletes it) |
| Full install by the user (`ssh -t ... "bash ~/klipper-ui/install.sh --printer=s1"`, user typed both passwords; `./install.sh` failed: the file isn't executable, the README runs it with bash) | ⚠️ | All 10 steps ran, Klipper ready. Update helper installed and enabled (`starstack-update.service`, `/usr/local/lib/starstack/starstack-update.py`, 2026-12-06 00:13 UTC). Time zone rule not added: step 4 checks it before step 9's sudo prompt, so it printed "not checked (needs sudo)"; the Pi is still on UTC |
| `install.sh` asks for sudo at the time zone step when run at a terminal | ✅ | `tz_install` and `tz_rule_state` run on the Pi with a stub sudo (no real sudo, nothing changed): under `script` (a terminal) it asked once, then added the rule; with no terminal (pi.sh) it printed "not checked (needs sudo)" as before. `bash -n` OK. Real run by the user after D-169: step 4 printed the new line and asked for sudo once, then "ok: touchscreen can set the time zone" (the rule was already in place and matched, so an earlier run had added it); step 9 didn't ask again. `timedatectl set-timezone UTC --no-ask-password` as biqu through pi.sh: allowed, so the rule works. Pi still on UTC |
| Preset check accepts the right file on the new S1 | ✅ | `3DBenchy Overture PLA.gcode` (sliced as `StarStack S1`) started: past the file and filament checks to `stage` bed (heating) within 2 s, no error card; canceled on purpose, heaters back to 0 |
| Bench hostnames (D-183) | ✅ | Prototype renamed by the user with sudo: `starstack-s1-prototype`. New S1: user's interactive install added the updated rule, then through pi.sh as biqu `hostnamectl set-hostname starstack-s1 --no-ask-password` and `systemctl restart avahi-daemon --no-ask-password` worked (was `bigtreetech-cb1`). From the PC: `starstack-s1.local` reaches the new S1, `starstack-s1-prototype.local` the prototype, `bigtreetech-cb1.local` gone. The Pi has no `avahi-resolve` (told the fork session). New S1's `/etc/hosts` still lists `bigtreetech-cb1` (harmless, `myhostname` resolves the new name) |
| `G28 X Z` from X90 Y90 Z10 after D-171 (review fix: X or Y homed in the same `G28` means go to the homing spot) | ✅ | X homed (X193), then the head went to X56 Y186 before touching Z, ended X56 Y186 Z3, reply ok, no error. Before the fix the template read X90 Y90 before `G28 X` and would have probed past the plate edge. `G28 Y Z` not run: same condition |
| Not done yet | | Moved to Run 27 prototype update. The Pi's password (typed into a chat). Done or dropped (user, 2026-12-05): fans and fan case fix |

## Run 27 prototype update: dev on the old prototype, 2026-12-05 (klipper-ui dev c5f2f65, prototype 192.168.0.102)

| Check | Result | Notes |
|---|---|---|
| Effective config, live v0.7.0 file vs dev (`s1_common.cfg` + `config/s1-proto/printer.cfg`), key by key | ✅ | Only the planned changes: `[homing_override]`, `_PROBE_HOT`, tolerance 0.3 to 0.05, new `_SS` preset and `_HOME_SPOT`. Extruder, travel, brush, mesh 10 to 170, PID unchanged |
| Install on dev with `--printer=s1-proto` (user, interactive) | ✅ | All 10 steps; shared file linked; time zone and hostname rule added; firmware kept at the host's Klipper version; Klipper ready |
| Deploy `config/s1-proto/printer.cfg` | ✅ | Type guard passed (s1-proto), SAVE_CONFIG kept, ready, no klippy errors; live values as in the repo |
| Refuses a file sliced for the new S1 (`Benchy S1 refuse test.gcode`, `StarStack S1`, PLA) | ✅ | Cancelled at once, bed and nozzle targets 0: "The file was sliced for another printer (file StarStack S1, this printer StarStack S1 Prototype)" |
| Accepts a file sliced for it (`3DBenchy PETG proto.gcode`, `StarStack S1 Prototype`, PETG loaded) | ✅ | Past the file and filament checks to `stage` bed (heating to 80) within 2 s, no error; canceled on purpose, heaters 0 |
| Files on the prototype the check now refuses | ⚠️ | 100 of 189 have `PRINTER="StarStack S1"` (sliced before the Prototype preset, with the old 180 x 175 x 164 volume, so they'd fit, but the name no longer matches). 80 have no `PRINT_START` and 7 have no `PRINTER=`: unchanged (they skip the check). Reslicing waits for the user's choice |
| Old files moved out of the way (user: reslice when needed, remove all the old files; move, not delete) | ✅ | Moonraker `files/move`: 177 files plus the `Camp` and `Demo Parts` folders into `gcodes/old/`, 0 failures. Top level now holds only `3DBenchy PETG proto.gcode`; 189 files in all, 188 under `old/`. Nothing deleted. An old file is resliced with the Prototype preset when it's wanted (print-job skill) |
| Not done yet | | The Pi's password (typed into a chat) |

## Run 28 hostname step: touchscreen printer name step on the new S1 (D-183), 2026-12-06 (KlipperScreen-starstack claude/hostname-setup-f7c8d8 5a296f0a as a local bundle, klipper-ui rule from D-183, new S1 192.168.0.243)

Driven remotely with the bench test helper; 8 screenshots were kept by the hostname session. Fork PR StarStackCo/KlipperScreen-starstack#22, merged into fork dev as 7b29b6fb.

| Check | Result | Notes |
|---|---|---|
| Name page | ✅ | Shows "Optional", the current address and a grayed-out Rename; about 85 px spare, enough for the 2-line clash warning |
| Skip | ✅ | Went on to Self-check; name stayed `starstack-s1` |
| Typing | ✅ | "Bench Test 1!" became `starstack-s1-bench-test-1.local`; the typing page fits above the keyboard with STOP visible |
| Confirm, Go back | ✅ | Dialog shows the new address; Go back left the name unchanged |
| Rename | ✅ | Hostname changed, avahi restarted, green "Renamed" message, setup moved on. The PC reached `starstack-s1-bench-test-1.local`; `starstack-s1.local` stopped answering |
| Back after renaming | ✅ | Shows the new address, Rename grayed out |
| No false clash warning | ✅ | Back on `starstack-s1`, the only answer was the printer's own address; the query also found the prototype at 192.168.0.102 |
| Clash warning with a second `starstack-s1` on the network | Not run | No second printer with that name; unit test only |
| Rename without the polkit rule | Not run | Would need the prototype changed; unit test only |
| Restored | ✅ | Name `starstack-s1`, touchscreen on `starstack` 94dcf6e9 at Home, test helper off and its files removed, test branch deleted |

## Run 29: a Benchy on each printer before v0.8.0, 2026-12-06 to 12-08 (new S1 192.168.0.243 on 4706e00 code, prototype 192.168.0.102 on dev c5f2f65)

| Check | Result | Notes |
|---|---|---|
| New S1: `3DBenchy Overture PLA.gcode` (`StarStack S1`, PLA) through `PRINT_START` | ⚠️ | Every stage ran (bed, nozzle 185, home at X56 Y186, clean, cool 150, mesh, final 205), printing about 6 min in. First mesh failed at X20 Y20: touches 0.003 and -0.146, all 5 tolerance retries exceeded 0.05; the retry re-homed and passed (each point within 0.004 mm, range -0.08 to +0.27). User: the smooth side has a divot at that corner from a crash during the first setup, likely the cause; next try on the other side or another sheet |
| Prototype: `3DBenchy PETG proto.gcode` (`StarStack S1 Prototype`, PETG) through `PRINT_START` | ⚠️ | Heating, home at X45 Y185, clean ran; soak skipped by the user. First mesh point X10 Y10: "No trigger on probe after full movement" (down to Z -5); the retry re-homed and passed with one tolerance retry at X90 Y170. Printing about 10 min in. User: a long hard PETG string hung from the nozzle after hours hot in the earlier tests and set the probe off in the air until removed. Not a config change: mesh area, probe speed and homing spot are as before |
| Both prints | Canceled | By the user (going to bed): S1 at about 9 min of printing, prototype at about 5. Neither counts as the release print yet |
| Second try, 2026-12-06 morning (user: S1 textured PEI side, prototype clean nozzle) | | Both `PRINT_START` passed on the first mesh, one tolerance retry each (no re-home) |
| Prototype: `3DBenchy PETG proto.gcode` | ✅ | Completed, 63 min of printing (08:10 to 09:17). The user's look at the part not recorded yet |
| New S1 on textured PEI | ❌ | PLA came off the plate at about 19 min, no curling (user). Mesh range 0.312, middle row about 0.2 low |
| New S1 on the smooth side again | ❌ | Mesh passed first try (range 0.342, X20 Y20 clean). Print quality suddenly went bad; canceled at 38 min, a restart was bad too (canceled at 3 min). Cause (user): the hotend heatsink block was loose, from a frame design flaw that let the Z tower rotate about X; user made a new, stiffer bracket |
| `Benchy PROTO test.gcode` on the new S1 | ✅ | Refused by the preset check (D-182): "sliced for another printer". A few following lines of the file still reached Klipper and were refused only because the printer was cold and unhomed (B-31) |
| New S1 after the bracket, 2026-12-08 13:03 | ✅ | `3DBenchy Overture PLA.gcode` completed, 66.6 min, the user calls it perfect. This is the new S1's release print |
| Not done yet | | The user's verdict on the prototype Benchy. The smiley problem (Run 31) is open; decide with the user whether it blocks the release |

## Run 30: back flange X56 vs X60 vs bed center on the new S1, 2026-12-06 (new S1 192.168.0.243 on 4706e00 code; last row on the f32721e printer.cfg)

| Check | Result | Notes |
|---|---|---|
| User looked at the homing spot after `G28` | ⚠️ | X56 Y186 is right on the edge of the back flange's support; jogged at Z5 to X60, which sits more over it (user) |
| `PROBE_ACCURACY SAMPLES=5` at X56 Y186, X60 Y186, X90 Y90, two rounds, steady 150 °C (`_PROBE_HOT FORCE=1`), Z homed once at X56 | ✅ | Round 1 ranges: X56 0.146 (first touch 0.145 deep, then four within 0.004), X60 0.021 (first touch 0.02 deep), center 0.0044. Round 2: X56 0.0038 (avg 0.1446), X60 0.0031 (avg 0.1425), center 0.0025 (avg -0.2369). No measurable difference between the two spots; the deep touches were the first after heating. A real `G28 Z` at X60 not run (the override sends the head to X56 from there) |
| Z0 from that `G28` vs the probe at the same spot | ⚠️ | Touches at X56 read +0.14 after homing there: that homing touch went about 0.14 deeper than a settled one. Homing has no tolerance retry; the mesh absorbs most of a Z0 error (D-181). Not repeated yet: five `G28 Z` in a row would show whether it happens every time |
| `_HOME_SPOT` x 60 deployed (label D-186), `G28` and `NOZZLE_CLEAN` | ✅ | Klipper ready, no log errors, live x 60. `G28` homed Z at X60 Y186; `NOZZLE_CLEAN` wiped and re-homed at X131 Y186, no errors. Then Z5 and nozzle heater off by hand (the macro ends at Z0, 150 °C, for `PRINT_START`) |

## Run 31: a flat 60 mm part prints badly on the new S1, 2026-12-08 (new S1 192.168.0.243 on Ethernet, dev 5e0a03d config)

| Check | Result | Notes |
|---|---|---|
| Slice settings: `Part Studio 1 Overture PLA.gcode` (the smiley, file dated 12-06) vs `3DBenchy Overture PLA.gcode` (file dated 12-04) | ✅ same | Both from the repo profile on the command line, no per-object settings, same `PRINT_START` line. Only 5 footer settings differ, all the build volume (D-182). The presets installed in Orca on this PC equal GitHub `dev` key for key; `main` differs only in the volume |
| Smiley model | ✅ | 60 x 60 x 5 mm, bottom one flat face of 2482 mm² at Z0; first layer is an outer wall plus a solid bottom. Both parts print centered (smiley X60 to 120, Y60 to 120) |
| 12-08 12:53 smiley run vs 13:03 Benchy run (klippy.log) | ⚠️ | Smiley printed 2.5 min, then the log stops with no error (power cut or reboot). Its 3 x 3 mesh read -0.21 to -0.61 with a 0.35 mm dip in the middle; the Benchy's 10 min later read -0.07 to +0.47, left side high. Touches repeated in both, so the plate sat differently. The bracket was already fitted before both (user) |
| Smiley again, plate reseated | ❌ | Mesh matched the Benchy's within 0.03 mm except X20 Y90 (3 tolerance retries, touches alternating 0.156 and 0.22). First layer bad: nozzle too high in the middle (user) |
| Dense mesh 7 x 7 over X50 to 130, Y50 to 130, bed 60 °C, bicubic (Lagrange stops at 6 per axis) | ✅ | No retries. Smooth tilt, right side about 0.2 mm lower over 80 mm, no dip. The 3 x 3 surface matches it within 0.02 mm under the part except the back edge Y117 to 130 (0.03 to 0.08 too low). The mesh is not the cause |
| Live Z offset during the smiley's first layer (`SET_GCODE_OFFSET Z_ADJUST` from chat; the touchscreen has none, B-29) | ❌ | -0.025, -0.050, -0.025: at -0.100 the middle still had gaps and the line ends were over-extruded (user). Not a Z problem. Offset reset to 0 |
| Reading | | Gaps on long fast lines and blobs where the head slows point to flow not keeping up at speed (first layer speed against the Revo's melt rate, pressure advance 0.04 from the Overture PLA filament profile (`config/s1/orca/filament/Overture PLA.json`, which overrides the config's 0.025 in `config/s1_common.cfg`, D-094), not tuned on this unit, or extruder grip). The Benchy's short first-layer lines never reach speed. Not tested yet |
| Also seen | | The touchscreen went white during this test; the user restarted the S1 (B-30). The S1 was on Wi-Fi at 192.168.0.124, which this PC (Wi-Fi) couldn't reach while the user's Ethernet PC could; back on Ethernet at .243 it answers on both |
## Run 32: proto X axis and E drive on the new S1, proto fans tried, then production fans back, 2026-12-09 and 12-10 (new S1 192.168.0.243 on 4706e00 code; `printer.cfg` = the f32721e standard)

The user moved the prototype's X axis and extruder drive onto the new S1 (the old S1 X axis moved much harder by hand; X and the Galileo 2 drive are the same design on both printers, and the old one bound because its X pulley was a different brand, slightly thicker, which rubbed in its mounting; the user has fixed that, see B-33). The toolhead keeps the Galileo 2 extruder (user), so the shared extruder values stayed (Galileo 2 on the S1's own toolhead; the prototype's planetary extruder values were not used). Part 1 ran with the prototype's fans fitted and a Pi-only edit (the three 25 kHz `[fan]` lines commented out with `#PROTO-FANS#`, backup `printer.cfg.pre-fanproto`). Part 2 put the production fans back and restored the standard file, so the unit ends on the repo's standard config.

Part 1: prototype fans, Pi-only edit (2026-12-09)

| Check | Result | Notes |
|---|---|---|
| Hostname `starstack-s1`, type `s1`, standby, live `printer.cfg` vs repo | ✅ | Only differences: one comment and the saved bed mesh |
| Part fan `M106` S255, S128, S90, S64 (12 s each, 8 s in the first pass) | ✅ | Klipper reported 1.0, 0.50, 0.25 as commanded; user heard it clean at all four, including 25 %, which the 40 % floor never allows |
| Heatsink fan with the nozzle target at 60 °C | ✅ | Speed 1.0 as soon as the heater had a target (28 °C), still 1.0 at 60 °C. Klipper runs a `heater_fan` whenever its heater is on, so this does not show the 50 °C threshold |
| `G28` (cold nozzle, heated itself), then `G28 X` three times | ✅ | Homed xyz, ended at X60 Y186 Z3. The three X homes read 193.003, 193.003, 193.0; no stall or shutdown in the log. Sensorless X trigger repeats to 0.003 mm on the proto X axis |
| `G1 E10 F120` twice at 210 °C | ✅ | Extruder pushed both times (user) |
| 60 mm smiley first layer, user's own file, proto fans | ✅ | Gaps in the middle filled (user). Blobby line ends and the later layers not reported |

Part 2: production fans back, standard config (2026-12-10)

| Check | Result | Notes |
|---|---|---|
| Restore: `printer.cfg.pre-fanproto` copied back (the edited file kept as `printer.cfg.protofans-edit`), one idle restart | ✅ | Klipper ready; live file = repo `config/s1/printer.cfg` except the same comment and the saved mesh; no `PROTO-FANS` left |
| Part fan `M106` S255, S128, S102, S90 | ✅ | Klipper reported 1.0, 0.50, 0.40 and 0.0 (35 % is under the 40 % floor, off by design). User heard it clean at 100, 50 and 40 % (two passes, the second 15 s per step) |
| 60 mm smiley, user's own file, production fans, standard config | ✅ | Print looks good (user, 2026-12-10). First layer and later layers not itemized |
| Benchy with the production fans | ✅ | Good (user, 2026-12-10), first layer good too. Details (time, surface) not given |

Reading so far: the gappy first layer in Run 31 went away when the stiff old X axis was replaced by the prototype's. The old axis's bind is explained (the thicker pulley, user), which fits the first layer, but no print was run after the pulley fix. One print on one axis, so not a repeat; the first-layer speed, pressure advance and extruder grip suspects are not ruled out for good. The smiley now also prints well with the production fans on the standard config, so the fix holds on the shipping setup; the Benchy and its first layer are good too (user).

## Run 33: mesh points, nozzle smush, fault cause on the new S1, 2026-12-14 (new S1 192.168.0.124 on b0e529e code; fork `mesh-points-fault-cause` 2a9cdc72)

| Check | Result | Notes |
|---|---|---|
| `SET_MESH_POINTS` N=9 refused, N=4 and N=3 saved | ✅ | Klipper reported "3, 4 or 5" and the saved `mesh_points` followed (3 at the end) |
| 5x5 `BED_MESH_CALIBRATE` | ✅ | Ran to "Mesh Bed Leveling Complete", saved to the default profile (user watched) |
| Farthest smush point X156 Y186 is solid bed | ✅ | Toolhead parked there at Z10, user looked: solid |
| Smush sweep, 3x3 `BED_MESH_CALIBRATE` from idle (nozzle cooled to 160 first) | ✅ | Points X136, 141, 146 at Y186: Z -0.155, -0.166, -0.167. Three in agreement, stopped at 3 of 5, then the 3x3 mesh ran and saved. Idle path only: PRINT_START path not run. User watched |
| PRINT_START smush (20 mm PLA cube, 17 min, bed 60) | ✅ passed, but only on the last allowed point | Stages ran bed, nozzle, home, clean, cool to 160, mesh ("Pressing the nozzle clean"), final, printing. Smush Z: -0.037, -0.521, -0.010, -0.009, -0.011: the second point was 0.5 mm off, so 3 in agreement came at point 5 of 5. A slightly worse start would have failed the retry. Print itself still running when logged |
| Smush at 2.5 mm steps, max 10 points, idle 3x3 mesh after the cube was canceled (nozzle 184 C cooling to 160, bed 57 C) | ✅ | Z 0.071, 0.121, -0.079, 0.111, 0.118, 0.123: three in agreement at point 6 of 10, then the mesh completed. The -0.079 reading broke the first chain, which 5 points at 5 mm would not have survived. User watched |
| Y182 homing and park spot, re-home leaves the tip on the bed, PRINT_START smush (cube, 17 min) | ✅ | Cool stage position X131 Y182 Z0.0: the tip stayed down after the re-home. Smush Z 0.155, 0.228, 0.243, 0.231: three in agreement at point 4 of 10, mesh completed, printing began 21:17. Z readings sit about 0.1 mm higher than at Y186 (0.11), expected from a different spot on the plate. Print result not logged yet. User watched |
| Idle mesh from a 240 C nozzle (hold above the bed until under 200 C, then rest on the bed) | ✅ | Nozzle target set to 160, tip held at Z3 at X131 Y182 while it cooled 239 to 201 C (about 40 s), lowered to Z0 at 197 C, rested to 160, smush Z 0.213, 0.289, 0.293, 0.291: three in agreement at point 4, mesh completed, target restored to 240. First attempt failed: Z homing 'No trigger on stepper_z' (twice), user checked the toolhead cable loop, G28 then homed fine; cause not pinned down. User watched |
| Same hot test again on the merged build `3ba3a50` (smush wait now only when the target is 200 C or lower), 2026-12-15 | ✅ | 240 C start, target set to 160, tip held at Z3 at X131 Y182 until under 200 C, then Z0 to 160 C; smush Z 0.211, 0.287, 0.290, 0.288: three in agreement at point 4; mesh completed; target restored to 240 then heater off. The log shows one 'Write g-code response' BlockingIOError at the restart, also seen at earlier restarts (console pipe, not a config error) |
| Settings row "Bed mesh points" on the touchscreen (driven with `ks-tap.sh`, devtools on then off) | ✅ | Settings page 4 shows the row, the picker lists 3x3 (current), 4x4, 5x5. Tapping 4x4 saved `mesh_points` 4 and the row read 4x4; set back to 3x3 (saved 3). Cube from the Y182 run: user says it printed really well |
| Fault cause text on a real heater shutdown | ❌ not run | |

## Run 34: filament Z lift and the probe check at Y90, 2026-12-15 (new S1 192.168.0.243 on klipper-ui `load-z-lift` ac2275a, touchscreen `setup-fixes` 32dc9a00)

| Check | Result | Notes |
|---|---|---|
| `python tools/check_macros.py`, `check_ids.py`, `scripts/probe_check.py --selftest` | ✅ | macros OK, IDs OK, selftest ok |
| Filament load with Z homed | ✅ | Head went from Z 90 to Z 100 as Load filament was tapped, before the nozzle heated |
| Filament load with Z not homed (`FORCE_MOVE STEPPER=stepper_z DISTANCE=10 VELOCITY=5` in klippy.log) | ✅ | User: Z went the correct direction (up). A second load after the first reloaded macro lifted again (found, fixed: once until Z is homed) |
| Probe check at X60 Y90 with the baseline home (setup self-check, new-printer mode, bed clear) | ✅ | Z 10: zero moved -0.022 mm, probe 0.006; Z 40 passed; Z 167: zero moved +0.001 mm, probe 0.000. Both parts PASS in about 95 s. Before the change a run had failed once (0.16 mm early from Z 10, retry passed; B-24 intermittent) |
| Saved bed mesh read from the Pi (before the Y90 change) | ✅ | 3x3 profile `default`, rows at Y 20, 90, 160: 0.004 -0.027 0.029 / -0.184 -0.300 -0.161 / 0.078 -0.032 0.070 (date unknown, may predate D-134). The Y90 row sits 0.2 to 0.3 mm off the others |
| Setup filament flow on the touchscreen (unload hot and cold, load cold, load hot) | ✅ | Pages and wording approved by the user on the screen |
| Settings mode keeps Skip on time zone, self-check intro, filament; new-printer mode hides them | ✅ | Seen on the screen. Tap page and failure pages in Settings mode: not run |
| Unhomed lift only once in a row (the second load after the fix) | not run | The fix was installed and the lift was seen once; a second unhomed load was not repeated. Also not run: the review's later tweaks (no blind lift after a homed one, G-code state restored) |
## Run 35: commissioning S1-10001: motors, homing, heaters, fans, mesh, first layer, 2026-12-15 (new S1 192.168.0.243 on klipper-ui b0607ef, touchscreen bfae3528)

| Check | Result | Notes |
|---|---|---|
| Idle state, endstops, temps, log | ✅ | ready, standby, X Y Z endstops open, nozzle 26.7 and bed 28.1 C, only the old `BlockingIOError` in the log |
| Live `printer.cfg` vs `origin/dev` | ✅ | Only the saved mesh differs (my first diff against a stale local `dev` also showed Y182 vs Y186) |
| `STEPPER_BUZZ` X and E | ✅ | User watched: both good |
| Homing X, Y, then Z with the probe (nozzle 150 C) | ✅ | X193.0, Y195.5, Z homed once each, parked X60 Y182 Z3; user: clean |
| Heaters to 50 C for about 4 minutes | ✅ | Nozzle 49.8 to 50.4, bed 50.5 to 51.0, hotend fan 1.00, no heater errors |
| Part fan 40, 50, 70, 100 percent | ✅ | Klipper reported 0.40, 0.50, 0.70, 1.00; user: sounded fine. No tach wire, so rpm is None |
| 3x3 `BED_MESH_CALIBRATE` | ✅ | Range 0.398 mm, front middle row low; not saved |
| Benchy Overture PLA, 0.20mm Balanced, 1 h 5 min | ❌ not finished | First layer good (user); cancelled by the user at about 3 percent to test the setup |
| SoC ID, board ID, serial file (`scripts/unit-id.sh`) | ✅ | Serial S1-10001 written; SoC ID from `/proc/device-tree/serial-number` |
| First power-up setup, Wi-Fi join, printer name | not run | Files moved to `gcodes_backup_2026-12-15`, history and totals cleared, screen settings reset, Wi-Fi profile removed; user is running it |
| SSH turned off | not run | After the setup test |

## Run 36: one-touch self-check homing, repeat homing, 2026-12-16 (new S1 192.168.0.243, klipper-ui `single-home`, touchscreen `single-home` a62b8a0b)

| Check | Result | Notes |
|---|---|---|
| Setup self-check homing: one home at X60 Y90, then "Did the nozzle touch the bed?" | ✅ | User: "i liked it" |
| `probe_check.py --repeat 20`, head at Z10 between homes | ✅ | 20 of 20, at most 0.003 mm from the first |
| `--repeat 20 --lift 90` (probing all the way down) | ❌ | Run 5: "No trigger on stepper_z". User: stopped above the bed. Its first descent took about 15 s, the good ones about 19 s: the PZ fired about 2 cm up (estimate, B-24) |
| `--repeat --lift 90` with `_Z_NEAR_BED` (D-201) | ✅ | 2 rounds, then 3 of 3 at most 0.001 mm apart (the set was cut short by the user) |
| `--repeat 10 --lift 90 --long`, after the user's toolhead wire change | ❌ | Run 5 again, same error and timing. Run 2 was 0.028 mm off, within 0.1. The wire change did not fix it |
| Settings > Advanced > Probe check dialog; `_Z_NEAR_BED` inside `PRINT_START` | not run | The 0.8.1 test print covers `PRINT_START` |

## Run 37: importing the customers' OrcaSlicer bundle, 2026-12-22 (PC only, portable OrcaSlicer 2.5.4 and 2.4.2 with empty settings folders)

| Check | Result | Notes |
|---|---|---|
| Old bundle (live on `main`), 2.5.4 and 2.4.2 | ❌ | "13 configs imported", StarStack S1 under Bundle presets, but only Default Filament and Default Setting |
| New bundle, 2.5.4 | ✅ | 8 filaments, 4 processes under User presets; connection window saves under "StarStack S1". Run on a test copy with the same contents |
| New bundle, 2.4.2 | ✅ | 8 filaments, 4 processes under User presets |
| New bundle imported over the old one, 2.4.2 | ✅ | Both printers listed; the one under User presets shows the 8 filaments |
| Slice with the imported presets, 2.5.4 and 2.4.2 | ✅ | `orca_profile.py check` OK, `PRINTER="StarStack S1"` |
| Print from an imported bundle | not run | |

## Run 38: PLA max flow and pressure advance (PA), 2026-12-21 and 22 (S1 prototype on the Galileo 2, Hatchbox PLA, 220 C)

| Check | Result | Notes |
|---|---|---|
| Baseline plate (Voron cube, Benchy), 0.20mm Balanced, PA 0.06, cap 12 | ✅ | User: looks great |
| Baseline plate, 0.25mm Draft, PA 0.06, cap 12 | ⚠️ | User: gaps near corners, otherwise great |
| Orca max flow test, 8 to 20 mm³/s, step 0.5 | ✅ | Extruder started skipping occasionally at about 21 mm high: about 18.5 mm³/s. Heater at 85 % power. One run, cap not changed |
| PA pattern, 80 mm/s, 500 mm/s², 6.12 mm³/s | ✅ | PA 0.05 (user) |
| PA pattern, 145 mm/s, 3000 mm/s², 13.5 mm³/s | ✅ | About 0.025 (read from a photo, user agreed). Blobs below 0.015, thinning before the corner from 0.035 up |
| PA pattern, 80 mm/s, 3000 mm/s², 7.45 mm³/s | ✅ | About 0.04 (read from a photo) |
| PA pattern, 145 mm/s, 500 mm/s², 11.1 mm³/s | ✅ | About 0.055, range 0.05 to 0.06 (read from a photo). Ridges from 0.065 |
| Adaptive PA from the four points, fallback 0.05, both baselines sliced | ✅ | PA in the G-code varies: Draft 0.025 to 0.046, Balanced 0.031 to 0.05. Not printed yet |
| Baseline plate, 0.25mm Draft, adaptive PA | ✅ | User: looks good apart from ringing, expected at draft settings |
| Baseline plate, 0.20mm Balanced, adaptive PA | ✅ | User, near the end of the print: looks flawless |

## Run 39: live S1 bundle in a clean VM, and its default presets, 2026-12-22 (Hyper-V VM, Windows 11, OrcaSlicer 2.5.4 with software 3D; run and reported by the VM's own Claude session)

| Check | Result | Notes |
|---|---|---|
| Download from the lesson's GitHub link and import | ✅ | SHA-256 starts `eba6300a40ba77f9` (`main` at 13471bd); "13 configs imported"; 8 filaments, 4 processes under User presets, still there after a restart |
| Slide 16's words against the screen | ✅ | "User presets", "PLA" and "0.20mm Balanced" match |
| Slice a 30 x 30 x 10 mm box, PLA, 0.20mm Balanced | ✅ | `PRINT_START BED=60 EXTRUDER=220 MATERIAL=PLA NOZZLE=0.4 PRINTER="StarStack S1"`; 50 layers. Not printed |
| Defaults after picking StarStack S1, live bundle | ❌ | Generic PLA and 0.10mm Detail, not PLA and 0.20mm Balanced |
| Same, with the corrected default names | ❌ | No difference, so the change was dropped (D-206) |
| 2.5.4 rewrites some preset fields on import | noted | `wall_direction` "auto" to "ccw", `enable_arc_fitting` "0" to "disabled", some fields left out. No effect seen on the one slice |

## Run 40: planetary gearbox sent from the OrcaSlicer window, 2026-12-22 (`starstack-s1-prototype`, portable OrcaSlicer 2.5.4)

| Check | Result | Notes |
|---|---|---|
| "Test" in OrcaSlicer's printer connection window | ✅ | "Connection to OctoPrint is working correctly" |
| Upload and Print from OrcaSlicer, Hatchbox PLA, 0.20mm Balanced, prototype preset | ✅ | Start-up ran through to the first layer in about 7 minutes with no prompts. Finished: 2 h 1 min of printing (estimate 1 h 57 min), 7.9 m of filament, no error |
| Do the gears turn | ✅ with a design problem | User: turns fine, but too much slop; goes out of line and binds depending on speed and how it is held. Likely the design, not proven: no carrier holds the planets, and their tips have only 0.10 mm to the ring in the model. The printed gears were not measured. Details: `Documents\Claude\workshop-kb\facts\design-rules.md`, Gears |

## Run 41: PLA flow cap 16 sustained print, 2026-12-24 (S1 prototype on the Galileo 2, Hatchbox PLA, 220 C)

| Check | Result | Notes |
|---|---|---|
| 90 x 90 x 16 mm box, 0.25mm Draft, cap 16, adaptive PA (69% of extruding time at 15 mm³/s or more in the G-code) | ✅ | Completed, 58 min, 15.9 m of filament. User: looks clean, no clicking |
| Sliced estimates only, 100 x 100 x 40 box, cap 12 to 16 (not printed) | ⚠️ | Draft 2h25 to 2h01, Balanced 2h29 to 2h12, Detail 3h59 to 3h54, Strength 7h20 to 7h29 (longer) |

## Run 42: 0.20mm Balanced acceleration, 2026-12-24 (S1 prototype on the Galileo 2, Hatchbox PLA)

| Check | Result | Notes |
|---|---|---|
| Baseline plate (cube and Benchy), default and inner wall 4000, outer wall 1000 | ✅ | No layer shift. User compared the Benchy with the earlier 2500 / 500 print and kept the new settings |
| Surface compared from photos (not measured) | ⚠️ | Possible faint ringing beside the bow hole and thin horizontal lines on the cabin; the old print was out of focus in the comparison photo, so not attributed |
| Sliced estimates only, same plate, both at cap 16: 2500 / 500 against 4000 / 1000 | ⚠️ | 1h44 to 1h32. The earlier 2500 / 500 print used for the comparison was sliced at cap 12 |

## Run 43: length check and PLA max flow, 2026-12-30 (`starstack-s1-prototype`, planetary 8:1 extruder, Hatchbox PLA, 220 C)

Max flow file already on the printer from the Galileo tests, taken to be Run 38's (`Maxflow PLA proto.gcode`, 8 to 20 mm³/s, flow about 8 + 0.5 x height in mm). Heights are the user's.

| Check | Result | Notes |
|---|---|---|
| 100 mm extrude at 1 mm/s, `rotation_distance` 49.04 | ❌ | 22.4 mm of a 120 mm mark left: 97.6 mm fed |
| Same, 47.86 | ✅ | 20.29 mm left: 99.71 mm fed |
| Max flow, 0.75 A | ⚠️ | Walls thin from 15.5 mm (15.75 mm³/s), clicking by 17 mm (16.5). Galileo: skipping at about 21 mm (18.5), thinning not recorded |
| Max flow, 0.75 A, idler tension raised | ⚠️ | Same heights. Length check not repeated after the tension change |
| Max flow, 0.85 A | ⚠️ | Walls thin from the same height, no skipping up to 24 mm (20 mm³/s), canceled for gaps. Motor a little too hot to the touch (user), so back to 0.75 A |

## Run NEW update-stop: update page beside STOP, 2026-12-31 (`starstack-s1-prototype`, fork `update-stop` 9fbee26c, idle, heaters off)

The user updated only Mainsail (v2.19.0 to v2.20.0) from Mainsail. It took about 2 s, so the taps were done on "Update finished" before Close, when the touchscreen still counts the update as running.

| Check | Result | Notes |
|---|---|---|
| Page opens beside the rail | ✅ | Over Home, with the log and Close. Fits 480x320 without a page scroll bar (screenshot) |
| STOP visible, other four icons dimmed | ✅ | Screenshot |
| STOP opens "Emergency stop?", Go back returns to the page | ✅ | User and touchscreen log. STOP NOW not pressed |
| Another page opened over it closes again | Not tested | Tapping the title bar temperature opens nothing on this printer, and its logs show it never has. Logic test only |
| Close goes back to Home | ✅ | User and log. Tapping the rail icons afterwards not confirmed |
| Klipper restart mid-update, failed update, 300 s Close, prints refused | Not tested | Read in code. The logic test covers the print refusal |
| Errors in the touchscreen log | ✅ None | |
