# Commissioning a printer (staged power-up)

How the S1 was brought up in Phase 3.5 (PLAN, D-081 to D-084, test-checklist Run 7). Use it for a new
unit, a replaced board, or rewiring. Each stage needs the user's OK before the next one.

1. **Config review before power.** Pins, thermistor types, heater pins, steppers, probe and homing checked
   against the hardware and the board's docs. `min_temp` 0 on nozzle and bed, so an unplugged sensor stops
   the printer (D-081). Macro safety review updated.
   **Wiring, power off:** the hat-to-toolhead cable sits the same way round as on a working unit (the new
   S1's was backwards at the hat: no 5V at the PZ board, both sensors read open, fans on the wrong lines),
   and every fan plug has red on the same pin as a working fan (the production fans come with red and black
   swapped; swap the pins in the housing). Wrong polarity: the fan just stays still (Run 26 part 3).
2. **Board firmware matches the host's Klipper.** On a unit installed with `install.sh --printer=s1` the
   update helper does it by itself once Klipper has seen the board, even when Klipper then shuts down on an
   unplugged sensor, or when the board waits in Katapult (D-175). By hand: build with the
   Katapult 16 KiB offset and flash with `flashtool.py` (D-083, `config/README.md`). The standard config
   finds the board by its Pi USB port (`/dev/serial/by-path/...`, D-176): plug the Micro4 into
   the same port on every unit. A board **without Katapult** (the helper reports it; the RP2040 shows as
   `2e8a:0003`) needs Katapult put on once through its BOOT button: steps not written yet (B-28).
3. **Klipper connects, no errors.** Unplugged sensors must stop it with "ADC out of range".
4. **Heaters at low targets.** Bed and hotend to about 40 to 60 °C; watch that they reach and hold the
   target with no heater check errors. Heatsink fan runs while the nozzle has a target. Part fans: each
   at 40%, 50%, 70% and 100%, steady and quiet (the production fans need the 25 kHz `[fan]` settings in
   `config/s1/printer.cfg` and stop below 40%, D-177).
5. **Motors.** With power off, move the X gantry by hand end to end: it must glide as freely as a known-good
   unit, with no drag or binding (a thicker X pulley of another brand rubbed in its mounting and gapped the
   first layer, B-NEW x-axis bind). Then `STEPPER_BUZZ` for the right axis and direction (needs `[force_move]`, off again
   afterwards). Then sensorless homing of X and Y one axis at a time, ready to press STOP.
6. **Probe and Z.** Probe reads open at rest and triggers on touch; Z homing; extrusion by hand.
7. **First print**, then PID tune nozzle and bed at print temperatures and copy the `SAVE_CONFIG` values
   into the repo (D-084).
8. **UI checks**: the touchscreen walk-through and the full test checklist.

Before a unit ships to a customer, also do the open items in BACKLOG B-13 (image, per-unit setup, network
access rules, v1.0.0).
