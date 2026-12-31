"""check_macros.py FORBIDDEN: the one exact unhomed Z lift passes, every other FORCE_MOVE on X, Y or Z is flagged."""
import ast
import os
import re

SRC = os.path.join(os.path.dirname(__file__), "..", "tools", "check_macros.py")


def forbidden():
    # check_macros.py runs its checks on import, so take only the FORBIDDEN pattern out of it
    tree = ast.parse(open(SRC, encoding="utf-8").read())
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "FORBIDDEN")
    return eval(compile(ast.Expression(node.value), SRC, "eval"), {"re": re})


def test_force_move_rules():
    bad = forbidden()
    ok = ["FORCE_MOVE STEPPER=stepper_z DISTANCE=10 VELOCITY=5", "  FORCE_MOVE STEPPER=extruder DISTANCE=15 VELOCITY=5"]
    flagged = [
        "FORCE_MOVE STEPPER=stepper_z DISTANCE=11 VELOCITY=5",
        "FORCE_MOVE STEPPER=stepper_z DISTANCE=10 VELOCITY=50",
        "FORCE_MOVE STEPPER=stepper_z DISTANCE=10 VELOCITY=5 ACCEL=1",
        "FORCE_MOVE STEPPER=stepper_x DISTANCE=10 VELOCITY=5",
        "FORCE_MOVE STEPPER=stepper_z DISTANCE=-10 VELOCITY=5",
    ]
    assert not any(bad.search(line) for line in ok)
    assert all(bad.search(line) for line in flagged)
