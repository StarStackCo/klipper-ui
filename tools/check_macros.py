#!/usr/bin/env python3
"""CI check for macros/*.cfg: parses like Klipper and compiles every gcode template with Klipper's
Jinja settings ('{' '}' expressions, '{% %}' blocks), checks variable_* values are valid literals,
and enforces the safety rules from docs/macro-safety-review.md (no limit/protection overrides).
Macro names in macros/*.cfg, config/*/printer.cfg and config/*.cfg (shared S1 settings) must be names Klipper can call: a name like
_S1_PAUSE (letters, then a digit, not plain G-code like M600) is read as command "_S1" (D-089)."""
import ast
import configparser
import glob
import os
import re
import sys

import jinja2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = jinja2.Environment("{%", "%}", "{", "}")          # same delimiters as Klipper
# FORCE_MOVE and SET_STEPPER_ENABLE are allowed on the extruder only (walk-away load, hand-turning
# the gear, D-116), plus one exact unhomed Z lift (FORCE_MOVE STEPPER=stepper_z DISTANCE=10 VELOCITY=5,
# filament change): never on X, Y or Z otherwise, where they would lose the position or drop the bed.
FORBIDDEN = re.compile(r"^\s*(SET_HEATER_TEMPERATURE\s+.*TARGET=\s*[3-9]\d\d|"
                       r"FORCE_MOVE(?!\s+STEPPER=extruder\s|\s+STEPPER=stepper_z\s+DISTANCE=10\s+VELOCITY=5\s*$)|SET_KINEMATIC_POSITION|"
                       r"SET_STEPPER_ENABLE(?!\s+STEPPER=extruder\s)|SET_VELOCITY_LIMIT|M109|M190|"
                       r"TEMPERATURE_WAIT)", re.I | re.M)
TRADITIONAL = re.compile(r"^[A-Z]\d+(\.\d+)?$")    # G28, M600, T0: Klipper's classic G-code
MISREAD = re.compile(r"^[A-Z_]+\d")                 # letters then a digit: Klipper splits it there
errors = []
SAFETY_LIMITS = {"max_temp", "min_temp", "min_extrude_temp", "max_extrude_only_distance", "max_power",
                 "max_velocity", "max_accel", "max_z_velocity", "max_z_accel"}


def check_name(name, sec):
    """Klipper parses a command line as letters + number (G-code style) when it can."""
    macro = sec.split(None, 1)[1].upper()
    if not TRADITIONAL.match(macro) and MISREAD.match(macro):
        cut = MISREAD.match(macro).group(0)
        errors.append(f"{name} [{sec}]: Klipper reads this name as command \"{cut}\": rename it")


for path in sorted(glob.glob(os.path.join(ROOT, "config", "*", "printer.cfg")) + glob.glob(os.path.join(ROOT, "config", "*.cfg"))):
    name = os.path.relpath(path, ROOT)
    cp = configparser.RawConfigParser(strict=False, inline_comment_prefixes=(";", "#"))
    with open(path, encoding="utf-8") as f:
        text = "".join(ln for ln in f if not ln.startswith("#*#"))   # SAVE_CONFIG block
    try:
        cp.read_string(text, source=name)
    except configparser.Error as e:
        errors.append(f"{name}: parse error: {e}")
        continue
    macros = [sec for sec in cp.sections() if sec.startswith("gcode_macro ")]
    for sec in macros:
        check_name(name, sec)
    for sec in cp.sections():  # templates must compile (M109/TEMPERATURE_WAIT allowed here: PRINT_START flow)
        for key, value in cp.items(sec):
            if key == "gcode" or key.endswith("_gcode"):
                try:
                    ENV.from_string(value)
                except jinja2.TemplateSyntaxError as e:
                    errors.append(f"{name} [{sec}] {key} line {e.lineno}: {e.message}")
            elif key.startswith("variable_"):
                try:
                    ast.literal_eval(value)
                except (ValueError, SyntaxError) as e:
                    errors.append(f"{name} [{sec}] {key}: not a valid literal ({e})")
    # D-174: a printer.cfg on the shared file must not override its safety limits
    if "[include starstack_s1_common.cfg]" in text:
        for sec in cp.sections():
            for key in SAFETY_LIMITS & set(cp.options(sec)):
                errors.append(f"{name} [{sec}] {key}: safety limit set per printer; change it in config/s1_common.cfg")
    print(f"{name}: {len(macros)} macro names checked")

for path in sorted(glob.glob(os.path.join(ROOT, "macros", "*.cfg"))):
    name = os.path.relpath(path, ROOT)
    cp = configparser.RawConfigParser(strict=False, inline_comment_prefixes=(";", "#"))
    try:
        cp.read_string(open(path, encoding="utf-8").read(), source=name)
    except configparser.Error as e:
        errors.append(f"{name}: parse error: {e}")
        continue
    for sec in cp.sections():
        if not sec.startswith(("gcode_macro ", "delayed_gcode ")):
            continue
        if sec.startswith("gcode_macro "):
            check_name(name, sec)
            renamed = cp.get(sec, "rename_existing", fallback="").strip().upper()
            macro = sec.split(None, 1)[1].upper()
            if renamed and bool(TRADITIONAL.match(macro)) != bool(TRADITIONAL.match(renamed)):
                # Klipper refuses to start: "G-Code macro rename of different types" (M204 -> M204.1)
                errors.append(f"{name} [{sec}]: rename_existing '{renamed}' must be the same kind of "
                              f"name as {macro} (classic G-code like M204.1, or a plain name)")
        for key, value in cp.items(sec):
            if key.startswith("variable_"):
                try:
                    ast.literal_eval(value)
                except (ValueError, SyntaxError) as e:
                    errors.append(f"{name} [{sec}] {key}: not a valid literal ({e})")
        gcode = cp.get(sec, "gcode", fallback="")
        try:
            ENV.from_string(gcode)
        except jinja2.TemplateSyntaxError as e:
            errors.append(f"{name} [{sec}] gcode line {e.lineno}: {e.message}")
        bad = FORBIDDEN.search(gcode)
        if bad:
            errors.append(f"{name} [{sec}]: forbidden command (safety review): {bad.group(1).strip()}")
    print(f"{name}: {len([s for s in cp.sections() if s.startswith('gcode_macro')])} macros checked")

if errors:
    print("\n".join("ERROR " + e for e in errors))
    sys.exit(1)
print("macros OK")
