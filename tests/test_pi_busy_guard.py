"""pi.sh refuses restart-type commands while a print runs. ssh is stubbed. Run: python -m pytest tests"""
import os
import shutil
import stat
import subprocess

import pytest

BASH = shutil.which("bash")
PI_SH = os.path.join(os.path.dirname(__file__), "..", "scripts", "pi.sh")
pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")

# The stub answers the state probe with $STUB_STATE and records every other command in $STUB_LOG.
STUB = """#!/bin/sh
for last; do :; done
case "$last" in
  *print_stats*) echo "$STUB_STATE" ;;
  *) echo "$last" >> "$STUB_LOG"; echo "ran" ;;
esac
"""


def run_pi(tmp_path, command, state="idle", extra_env=None):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    ssh = bin_dir / "ssh"
    ssh.write_text(STUB, encoding="utf-8", newline="\n")
    ssh.chmod(ssh.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", PI_HOST="u@h", PI_KEY="k",
               PI_LOG_DIR=str(tmp_path / "logs"), STUB_STATE=state, STUB_LOG=str(tmp_path / "ran.txt"))
    (tmp_path / "ran.txt").unlink(missing_ok=True)
    env.pop("PI_UNCHECKED_RESTART", None)
    env.update(extra_env or {})
    proc = subprocess.run([BASH, PI_SH, command], env=env, capture_output=True, text=True)
    ran = (tmp_path / "ran.txt").read_text().split("\n") if (tmp_path / "ran.txt").exists() else []
    return proc, [c for c in ran if c]


RESTARTS = [
    "sudo systemctl restart klipper",
    "sudo systemctl restart KlipperScreen",
    "systemctl stop moonraker",
    "curl -s -X POST localhost:7125/printer/restart",
    "curl -s -X POST localhost:7125/printer/firmware_restart",
    "curl -s -X POST localhost:7125/server/restart",
    "curl -s -X POST 'http://localhost:7125/machine/services/restart?service=KlipperScreen'",
    "curl -s 'localhost:7125/printer/gcode/script?script=FIRMWARE_RESTART'",
    "curl -s 'localhost:7125/printer/gcode/script?script=SAVE_CONFIG'",
    "sudo reboot",
    "cd ~/klipper-ui && git checkout dev && ./install.sh",
]


@pytest.mark.parametrize("command", RESTARTS)
@pytest.mark.parametrize("state", ["busy", "unreachable", ""])
def test_refused_unless_idle(tmp_path, command, state):
    proc, ran = run_pi(tmp_path, command, state=state)
    assert proc.returncode == 3 and "Refused" in proc.stderr
    assert ran == []  # the command itself never reached the Pi


@pytest.mark.parametrize("command", RESTARTS)
@pytest.mark.parametrize("state", ["idle", "notready"])
def test_allowed_when_idle(tmp_path, command, state):
    proc, ran = run_pi(tmp_path, command, state=state)
    assert proc.returncode == 0 and ran == [command]


def test_reads_are_never_checked(tmp_path):
    for command in ["tail -n 50 ~/printer_data/logs/klippy.log", "systemctl status klipper",
                    "grep SAVE_CONFIG ~/printer_data/config/printer.cfg",
                    "curl -s localhost:7125/printer/info"]:
        proc, ran = run_pi(tmp_path, command, state="busy")
        assert proc.returncode == 0 and ran == [command]


def test_user_override(tmp_path):
    proc, ran = run_pi(tmp_path, "sudo systemctl restart klipper", state="unreachable",
                       extra_env={"PI_UNCHECKED_RESTART": "1"})
    assert proc.returncode == 0 and ran == ["sudo systemctl restart klipper"]
