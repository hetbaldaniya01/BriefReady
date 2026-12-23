"""Tests for the Windows-specific parts of run.py and the .bat wrappers.

They run on any system: the Windows branches are exercised with fake command output,
and the batch files are checked for structure. Real Windows behaviour is confirmed by test.bat.
"""

import importlib.util
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("briefready_run", ROOT / "run.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

NETSTAT_ENGLISH = """
Active Connections

  Proto  Local Address          Foreign Address        State           PID
  TCP    0.0.0.0:8000           0.0.0.0:0              LISTENING       4321
  TCP    [::]:8000              [::]:0                 LISTENING       4321
  TCP    127.0.0.1:8000         127.0.0.1:55555        ESTABLISHED     4321
  TCP    0.0.0.0:18000          0.0.0.0:0              LISTENING       555
  TCP    0.0.0.0:8000           0.0.0.0:0              LISTENING       777
  TCP    127.0.0.1:8000         127.0.0.1:60000        TIME_WAIT       0
"""

NETSTAT_GERMAN = """
Aktive Verbindungen

  Proto  Lokale Adresse         Remoteadresse          Status          PID
  TCP    0.0.0.0:8000           0.0.0.0:0              ABHÖREN         4321
"""

BAT_FILES = ["start.bat", "stop.bat", "test.bat", "allow-mobile-access.bat"]


def _completed(stdout=""):
    return subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")


def _fake_windows_tools(netstat_text, python_pids):
    def fake_run(args, **kwargs):
        if args[0] == "netstat":
            return _completed(netstat_text)
        if args[0] == "tasklist":
            pid = args[args.index("/FI") + 1].split()[-1]
            name = "python.exe" if pid in python_pids else "chrome.exe"
            return _completed(f'"{name}","{pid}","Console","1","10,000 K"\n')
        raise AssertionError(f"unexpected command: {args}")
    return fake_run


def test_finds_only_python_listeners_on_the_port_english(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", True)
    # 555 is python but on port 18000; 4321 appears twice (IPv4 and IPv6) and must be reported once
    monkeypatch.setattr(launcher.subprocess, "run", _fake_windows_tools(NETSTAT_ENGLISH, {"4321", "555", "777"}))
    assert launcher.listeners_on_port(8000) == [777, 4321]


def test_finds_listeners_when_windows_is_not_in_english(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", True)
    monkeypatch.setattr(launcher.subprocess, "run", _fake_windows_tools(NETSTAT_GERMAN, {"4321"}))
    assert launcher.listeners_on_port(8000) == [4321]


def test_other_programs_on_the_port_are_never_returned(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", True)
    monkeypatch.setattr(launcher.subprocess, "run", _fake_windows_tools(NETSTAT_ENGLISH, set()))
    assert launcher.listeners_on_port(8000) == []


def test_stop_uses_taskkill_with_the_process_tree_on_windows(monkeypatch):
    calls = []
    monkeypatch.setattr(launcher, "IS_WINDOWS", True)
    monkeypatch.setattr(launcher.subprocess, "run", lambda args, **kw: calls.append(args) or _completed())
    launcher.stop_process(1234)
    assert calls == [["taskkill", "/PID", "1234", "/T", "/F"]]


def test_windows_virtualenv_python_path(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", True)
    assert launcher.venv_python().replace("\\", "/").endswith("/Scripts/python.exe")


def test_server_listens_on_all_network_interfaces():
    assert launcher.HOST == "0.0.0.0"


def test_env_file_gets_a_long_secret_and_is_never_overwritten(tmp_path, monkeypatch):
    target = tmp_path / ".env"
    monkeypatch.setattr(launcher, "ENV_FILE", target)
    launcher.ensure_env_file()
    secret = next(line.split("=", 1)[1] for line in target.read_text(encoding="utf-8").splitlines()
                  if line.startswith("JWT_SECRET="))
    assert len(secret) >= 48
    target.write_text("JWT_SECRET=mine\n", encoding="utf-8")
    launcher.ensure_env_file()
    assert target.read_text(encoding="utf-8") == "JWT_SECRET=mine\n"


def test_batch_files_are_ascii_crlf_and_jump_only_to_real_labels():
    for name in BAT_FILES:
        raw = (ROOT / name).read_bytes()
        assert raw.isascii(), f"{name} contains non-ASCII characters"
        assert raw.count(b"\n") == raw.count(b"\r\n"), f"{name} has bare LF line endings"
        text = raw.decode("ascii")
        assert "python3" not in text, f"{name} calls python3, which does not exist on Windows"
        labels = {m.group(1).lower() for m in re.finditer(r"(?m)^:(\w+)", text)}
        referenced = {m.group(2).lower() for m in re.finditer(r"(?i)\b(goto|call)\s+:(\w+)", text)}
        missing = referenced - labels - {"eof"}
        assert not missing, f"{name} jumps to labels that do not exist: {missing}"
        if name != "allow-mobile-access.bat":  # this one uses no relative paths
            assert 'cd /d "%~dp0"' in text, f"{name} must run from its own folder"


def test_wrappers_call_the_launcher_commands():
    assert "run.py stop" in (ROOT / "stop.bat").read_bytes().decode("ascii")
    assert "run.py test" in (ROOT / "test.bat").read_bytes().decode("ascii")
    start = (ROOT / "start.bat").read_bytes().decode("ascii")
    assert "%PY% run.py" in start and "pause" in start
    mobile = (ROOT / "allow-mobile-access.bat").read_bytes().decode("ascii")
    assert "localport=8000" in mobile and "profile=private" in mobile


def test_macos_and_linux_find_only_uvicorn_listeners_with_lsof(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", False)
    monkeypatch.setattr(launcher.shutil, "which", lambda name: "/usr/bin/lsof" if name == "lsof" else None)

    def fake_run(args, **kwargs):
        if args[0] == "lsof":
            return _completed("4321\n555\n4321\n")
        if args[0] == "ps":
            pid = args[args.index("-p") + 1]
            return _completed("python -m uvicorn app.main:app --host 0.0.0.0 --port 8000\n" if pid == "4321"
                              else "python other_script.py\n")
        raise AssertionError(f"unexpected command: {args}")

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    assert launcher.listeners_on_port(8000) == [4321]


def test_linux_falls_back_to_ss_when_lsof_is_missing(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", False)
    monkeypatch.setattr(launcher.shutil, "which", lambda name: "/usr/bin/ss" if name == "ss" else None)
    ss_output = ('LISTEN 0 2048 0.0.0.0:8000 0.0.0.0:* users:(("python",pid=4321,fd=3))\n'
                 'LISTEN 0 128 127.0.0.1:18000 0.0.0.0:* users:(("python",pid=999,fd=3))\n')

    def fake_run(args, **kwargs):
        if args[0] == "ss":
            return _completed(ss_output)
        if args[0] == "ps":
            pid = args[args.index("-p") + 1]
            return _completed("python -m uvicorn app.main:app --port 8000\n" if pid == "4321" else "python other.py\n")
        raise AssertionError(f"unexpected command: {args}")

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    assert launcher.listeners_on_port(8000) == [4321]


def test_macos_and_linux_stop_sends_sigterm(monkeypatch):
    sent = []
    monkeypatch.setattr(launcher, "IS_WINDOWS", False)
    monkeypatch.setattr(launcher.os, "kill", lambda pid, sig: sent.append((pid, sig)))
    assert launcher.stop_process(4321) is True
    assert sent == [(4321, launcher.signal.SIGTERM)]


SHELL_FILES = ["start.sh", "stop.sh", "test.sh", "start.command", "stop.command", "test.command"]


def test_shell_scripts_have_unix_line_endings_and_valid_syntax():
    for name in SHELL_FILES:
        raw = (ROOT / name).read_bytes()
        assert b"\r" not in raw, f"{name} has Windows line endings and will not run on macOS or Linux"
        assert raw.startswith(b"#!/bin/sh"), f"{name} needs a #!/bin/sh first line"
        if os.name != "nt" and shutil.which("sh"):
            result = subprocess.run(["sh", "-n", str(ROOT / name)], capture_output=True, text=True)
            assert result.returncode == 0, f"{name}: {result.stderr}"


def test_shell_scripts_are_executable_on_unix():
    if os.name == "nt":
        return
    for name in SHELL_FILES:
        assert os.access(ROOT / name, os.X_OK), f"{name} is not executable; run: chmod +x *.sh *.command"


def test_a_shell_that_mentions_the_server_is_never_stopped(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", False)
    monkeypatch.setattr(launcher.shutil, "which", lambda name: None)
    shell_line = "/bin/bash -c sh start.sh; echo python -m uvicorn app.main:app --port 8000"

    def fake_run(args, **kwargs):
        if args[:2] == ["ps", "-eo"]:
            return _completed(f"5555 {shell_line}\n4321 python -m uvicorn app.main:app --port 8000\n")
        if args[0] == "ps":
            pid = args[args.index("-p") + 1]
            return _completed((shell_line if pid == "5555" else "python -m uvicorn app.main:app --port 8000") + "\n")
        raise AssertionError(f"unexpected command: {args}")

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    assert launcher.listeners_on_port(8000) == [4321]


def test_macos_and_linux_fall_back_to_the_process_list(monkeypatch):
    monkeypatch.setattr(launcher, "IS_WINDOWS", False)
    monkeypatch.setattr(launcher.shutil, "which", lambda name: None)  # neither lsof nor ss

    def fake_run(args, **kwargs):
        if args[:2] == ["ps", "-eo"]:
            return _completed("4321 python -m uvicorn app.main:app --host 0.0.0.0 --port 8000\n"
                              "555 python other_script.py --port 8000\n"
                              "777 python -m uvicorn app.main:app --port 8765\n")
        if args[0] == "ps":
            pid = args[args.index("-p") + 1]
            return _completed("python -m uvicorn app.main:app --port 8000\n" if pid == "4321" else "python other.py\n")
        raise AssertionError(f"unexpected command: {args}")

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    assert launcher.listeners_on_port(8000) == [4321]
