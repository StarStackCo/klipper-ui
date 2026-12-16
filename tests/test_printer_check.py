"""printer-check.sh: only the right hostname passes. curl is stubbed. Run: python -m pytest tests"""
import os
import shutil
import stat
import subprocess

import pytest

BASH = shutil.which("bash")
SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "printer-check.sh")
pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")


def run(tmp_path, ip, want, reply=None, curl_fails=False):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    curl = bin_dir / "curl"
    curl.write_text("#!/bin/sh\n" + ("exit 28\n" if curl_fails else f"printf '%s' '{reply}'\n"),
                    encoding="utf-8", newline="\n")
    curl.chmod(curl.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    p = subprocess.run([BASH, SCRIPT, ip, want], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def info(name):
    return '{"result": {"state": "ready", "hostname": "%s", "software_version": "v0"}}' % name


def test_right_printer_passes(tmp_path):
    assert run(tmp_path, "192.168.0.124", "new", info("starstack-s1"))[0] == 0
    assert run(tmp_path, "192.168.0.117", "prototype", info("starstack-s1-prototype"))[0] == 0


def test_other_printer_fails(tmp_path):
    code, out = run(tmp_path, "192.168.0.124", "new", info("starstack-s1-prototype"))
    assert code == 1 and "WRONG PRINTER" in out
    assert run(tmp_path, "192.168.0.117", "prototype", info("starstack-s1"))[0] == 1  # not a prefix match


def test_no_answer_or_no_hostname_fails(tmp_path):
    assert run(tmp_path, "192.168.0.124", "new", curl_fails=True)[0] == 1
    assert run(tmp_path, "192.168.0.124", "new", '{"result": {"state": "ready"}}')[0] == 1


@pytest.mark.parametrize("ip,want", [("starstack-s1.local", "new"), ("1.2.3.4; id", "new"), ("192.168.0.1", "both")])
def test_bad_arguments(tmp_path, ip, want):
    assert run(tmp_path, ip, want, info("starstack-s1"))[0] == 2
