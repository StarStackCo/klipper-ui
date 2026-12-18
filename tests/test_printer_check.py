"""printer-check.sh: only the right hostname passes. curl is stubbed. Run: python -m pytest tests"""
import os
import shutil
import stat
import subprocess

import pytest

BASH = shutil.which("bash")
SCRIPT = os.path.join(os.path.dirname(__file__), "..", "scripts", "printer-check.sh")
pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")


def run(tmp_path, name, reply=None, curl_fails=False):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    curl = bin_dir / "curl"
    curl.write_text("#!/bin/sh\n" + ("exit 28\n" if curl_fails else f"printf '%s' '{reply}'\n"),
                    encoding="utf-8", newline="\n")
    curl.chmod(curl.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    p = subprocess.run([BASH, SCRIPT, name], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def info(name):
    return '{"result": {"state": "ready", "hostname": "%s", "software_version": "v0"}}' % name


@pytest.mark.parametrize("name,preset", [
    ("starstack-s1", "StarStack S1"),
    ("starstack-s1-bench-test-1", "StarStack S1"),
    ("starstack-s1-prototype", "StarStack S1 Prototype"),
    ("starstack-s1-prototype-2", "StarStack S1 Prototype"),
])
def test_right_printer_passes_with_its_preset(tmp_path, name, preset):
    code, out = run(tmp_path, name, info(name))
    assert code == 0 and out.strip().endswith(f"preset: {preset}")


def test_local_suffix_is_accepted(tmp_path):
    assert run(tmp_path, "starstack-s1.local", info("starstack-s1"))[0] == 0


def test_other_printer_fails(tmp_path):
    code, out = run(tmp_path, "starstack-s1", info("starstack-s1-prototype"))
    assert code == 1 and "WRONG PRINTER" in out
    assert run(tmp_path, "starstack-s1-prototype", info("starstack-s1"))[0] == 1  # not a prefix match


def test_no_answer_or_no_hostname_fails(tmp_path):
    assert run(tmp_path, "starstack-s1", curl_fails=True)[0] == 1
    assert run(tmp_path, "starstack-s1", '{"result": {"state": "ready"}}')[0] == 1


@pytest.mark.parametrize("name", ["192.168.0.124", "1.2.3.4; id", "printer", "starstack-s1_x", "", "starstack-s1\n; id"])
def test_bad_arguments(tmp_path, name):
    assert run(tmp_path, name, info("starstack-s1"))[0] == 2
