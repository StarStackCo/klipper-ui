"""pi.sh refuses restart-type commands while a print runs. ssh is stubbed. Run: python -m pytest tests"""
import os
import shutil
import stat
import subprocess

import pytest

BASH = shutil.which("bash")
PI_SH = os.path.join(os.path.dirname(__file__), "..", "scripts", "pi.sh")
pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")

# The ssh stub runs the state probe (the real PROBE text) against a fake curl, and records every other command.
STUB = """#!/bin/sh
for last; do :; done
case "$last" in
  "r=\\$(curl"*) sh -c "$last" ;;
  *) echo "$last" >> "$STUB_LOG"; echo "ran" ;;
esac
"""
# The fake curl prints $STUB_BODY, then the HTTP code the way `curl -w "\\n%{http_code}"` does; "FAIL" is a timeout.
CURL = """#!/bin/sh
[ "$STUB_BODY" = FAIL ] && exit 28
printf '%s\\n%s' "$STUB_BODY" "$STUB_CODE"
"""


def _state(name):
    return ("""{"result": {"status": {"print_stats": {"state": "%s"}}}}""" % name, "200")


IDLES = [_state(n) for n in ("standby", "complete", "cancelled", "error")]
IDLE = IDLES[0]
NOTREADY = ('{"error": {"code": 503, "message": "Klippy Host not connected"}}', "503")
BUSY = _state("printing")
PAUSED = _state("paused")
DOWN = ("FAIL", "")
BAD = [("<html>502 Bad Gateway print_stats</html>", "502"), ("""{"error": "print_stats broke"}""", "200"),
       ("", "200"), _state("weird")]


def run_pi(tmp_path, command, state=IDLE, extra_env=None):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    ssh = bin_dir / "ssh"
    ssh.write_text(STUB, encoding="utf-8", newline="\n")
    ssh.chmod(ssh.stat().st_mode | stat.S_IEXEC)
    curl = bin_dir / "curl"
    curl.write_text(CURL, encoding="utf-8", newline="\n")
    curl.chmod(curl.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", PI_HOST="u@h", PI_KEY="k",
               PI_LOG_DIR=str(tmp_path / "logs"), STUB_BODY=state[0], STUB_CODE=state[1], STUB_LOG=str(tmp_path / "ran.txt"))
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
    "curl -s -X POST localhost:7125/machine/reboot",
    "curl -s -X POST localhost:7125/machine/shutdown",
    "curl -s -X POST 'localhost:7125/machine/update/klipper'",
    "sudo service klipper restart",
    "/sbin/reboot",
    "curl -s 'localhost:7125/printer/gcode/script?script=restart'",
    "curl -s 'localhost:7125/printer/gcode/script?script=G28%0ARESTART'",
    "curl -s -X POST localhost:7125/printer/gcode/script -d '{\"script\": \"RESTART\"}'",
    "curl -s -X POST 'http://localhost:7125/machine/services/restart?service=KlipperScreen'",
    "curl -s 'localhost:7125/printer/gcode/script?script=FIRMWARE_RESTART'",
    "curl -s 'localhost:7125/printer/gcode/script?script=SAVE_CONFIG'",
    "sudo reboot",
    "sudo -n shutdown -h now",
    "echo x | sudo poweroff",
    "sudo systemctl kill klipper",
    "bash ~/klipper-ui/install.sh --printer=s1",
    "sudo ./install.sh",
    "sudo -n bash ~/klipper-ui/install.sh",
    "cd ~/klipper-ui && sudo -n ./install.sh",
    "sudo -E ./install.sh",
    "nohup bash install.sh",
    "FOO=1 ./install.sh",
    "env X=1 ./install.sh",
    "/bin/bash install.sh",
    "source install.sh",
    "timeout 60 sudo reboot",
    "sudo reboot;",
    "reboot&",
    "(reboot)",
    "{ reboot; }",
    "if true; then reboot; fi",
    "sudo bash -c 'reboot'",
    'bash -c "reboot"',
    'sudo sh -c "sleep 1; reboot"',
    "sudo -u root reboot",
    "sudo -u root -n reboot",
    "sudo -- reboot",
    "sudo --non-interactive reboot",
    "sudo -n -- ./install.sh",
    "/usr/bin/sudo reboot",
    "sudo nice reboot",
    "setsid reboot",
    "time reboot",
    "sudo /usr/bin/reboot",
    'bash -lc "sudo reboot"',
    "bash -n install.sh\nsudo reboot",
    "sh -n x\nsystemctl restart klipper",
    "bash -n install.sh && bash install.sh",
    "curl -s -X POST 'localhost:7125/machine/update/client?name=mainsail'",
    "cd ~/klipper-ui && git checkout dev && ./install.sh",
]


@pytest.mark.parametrize("command", RESTARTS)
@pytest.mark.parametrize("state", [BUSY, PAUSED, DOWN] + BAD)
def test_refused_unless_idle(tmp_path, command, state):
    proc, ran = run_pi(tmp_path, command, state=state)
    assert proc.returncode == 3 and "Refused" in proc.stderr
    assert ran == []  # the command itself never reached the Pi


@pytest.mark.parametrize("command", RESTARTS)
@pytest.mark.parametrize("state", IDLES + [NOTREADY])
def test_allowed_when_idle(tmp_path, command, state):
    proc, ran = run_pi(tmp_path, command, state=state)
    assert proc.returncode == 0 and "\n".join(ran) == command  # a multi-line command is logged line by line


def test_emergency_stop_is_never_blocked(tmp_path):
    proc, ran = run_pi(tmp_path, "curl -s -X POST localhost:7125/printer/emergency_stop", state=BUSY)
    assert proc.returncode == 0 and len(ran) == 1


def test_reads_are_never_checked(tmp_path):
    for command in ["tail -n 50 ~/printer_data/logs/klippy.log", "systemctl status klipper",
                    "grep SAVE_CONFIG ~/printer_data/config/printer.cfg",
                    "curl -s localhost:7125/printer/info", "curl -s localhost:7125/machine/update/status",
                    "cat ~/klipper-ui/install.sh", "grep -n halt ~/printer_data/logs/klippy.log",
                    "dmesg | grep -i reboot", "echo reboot", "echo pseudo reboot", "ls ~/klipper-ui/install.sh",
                    "tail -n 5 ~/klipper-ui/install.sh", "grep -n 'reboot' ~/printer_data/logs/klippy.log",
                    "undo reboot", "bash -n ~/klipper-ui/install.sh", "bash -n install.sh 2>&1", "sh -n install.sh", "journalctl -u klipper | grep -i restart"]:
        proc, ran = run_pi(tmp_path, command, state=BUSY)
        assert proc.returncode == 0 and ran == [command]


def test_user_override(tmp_path):
    proc, ran = run_pi(tmp_path, "sudo systemctl restart klipper", state=DOWN,
                       extra_env={"PI_UNCHECKED_RESTART": "1"})
    assert proc.returncode == 0 and ran == ["sudo systemctl restart klipper"]
