#!/usr/bin/env python3
"""BriefReady launcher for Windows, macOS and Linux.

  python run.py          install what is needed, start the site, open the browser
  python run.py stop     stop the running site
  python run.py test     run the automated tests, then an end-to-end check on a temporary server

The server listens on 0.0.0.0, so phones on the same Wi-Fi can open the address shown in the window.
Only standard library modules are used by this file.
"""

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / ".venv"
ENV_FILE = BACKEND / ".env"
PID_FILE = BACKEND / ".server.pid"
DIST_INDEX = FRONTEND / "dist" / "index.html"
REQUIREMENTS = BACKEND / "requirements-dev.txt"
HOST = "0.0.0.0"
TEST_PORT = 8765
STARTUP_SECONDS = 60
IS_WINDOWS = os.name == "nt"


def say(message: str = "") -> None:
    print(message, flush=True)


def port() -> int:
    raw = os.environ.get("PORT", "8000")
    try:
        return int(raw)
    except ValueError:
        sys.exit(f"PORT must be a number. It is set to: {raw}")


def venv_python() -> str:
    return str(VENV / ("Scripts/python.exe" if IS_WINDOWS else "bin/python"))


def check_python() -> None:
    if sys.version_info < (3, 10):
        sys.exit(f"BriefReady needs Python 3.10 or newer. This is Python {sys.version.split()[0]}.")


def ensure_venv() -> None:
    if os.path.exists(venv_python()):
        return
    say("Creating the Python environment (first run only)...")
    try:
        venv.create(VENV, with_pip=True)
    except Exception as exc:
        sys.exit(f"Could not create the virtual environment: {exc}")


def ensure_dependencies() -> None:
    marker = VENV / ".requirements-hash"
    wanted = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(BACKEND.glob("requirements*.txt")))).hexdigest()
    if marker.exists() and marker.read_text().strip() == wanted:
        return
    say("Installing the Python packages (the first run can take a few minutes)...")
    result = subprocess.run(
        [venv_python(), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(REQUIREMENTS)]
    )
    if result.returncode != 0:
        sys.exit("Installing the Python packages failed. Check your internet connection, then run start.bat again.")
    marker.write_text(wanted)


def ensure_env_file() -> None:
    if ENV_FILE.exists():
        return
    say("Creating backend\\.env with a private sign-in key (first run only)...")
    ENV_FILE.write_text(
        "# Created by BriefReady. Keep this file private.\n"
        f"JWT_SECRET={secrets.token_urlsafe(48)}\n"
        "APP_ENV=development\n"
        "# Optional: add LLM_API_KEY=your-key to turn on AI analysis.\n",
        encoding="utf-8",
    )


def ensure_website() -> None:
    if DIST_INDEX.exists():
        return
    npm = shutil.which("npm")
    if npm is None:
        sys.exit(
            "The website files are missing (frontend\\dist). Re-download the BriefReady zip, "
            "or install Node.js LTS and run start.bat again."
        )
    say("Building the website (first run only)...")
    for args in (["install", "--no-audit", "--no-fund"], ["run", "build"]):
        if subprocess.run([npm, *args], cwd=FRONTEND, shell=IS_WINDOWS).returncode != 0:
            sys.exit("Building the website failed. Read the messages above.")


def health(p: int, timeout: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{p}/api/health", timeout=timeout) as resp:
            return resp.status == 200 and json.loads(resp.read()).get("status") == "ok"
    except (OSError, ValueError):
        return False


def port_busy(p: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", p)) == 0


def lan_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))  # no packets are sent; this only picks the outgoing interface
            return sock.getsockname()[0]
    except OSError:
        return None


def stop_process(pid: int) -> bool:
    if IS_WINDOWS:
        return subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True).returncode == 0
    try:
        os.kill(pid, signal.SIGTERM)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def _windows_listeners(p: int) -> list[int]:
    """Windows: PIDs of python processes listening on the port (never kills other programs).

    Reads the columns instead of the word LISTENING, so it also works when Windows
    prints netstat in another language. A listening socket has remote port 0."""
    output = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True).stdout
    pids = set()
    for line in output.splitlines():
        parts = line.split()
        if len(parts) != 5 or parts[0].upper() != "TCP":
            continue
        local, remote, pid_text = parts[1], parts[2], parts[4]
        if not local.endswith(f":{p}") or not remote.endswith(":0"):
            continue
        if not pid_text.isdigit() or pid_text == "0":
            continue
        check = subprocess.run(["tasklist", "/FI", f"PID eq {pid_text}", "/FO", "CSV", "/NH"],
                               capture_output=True, text=True).stdout.lower()
        if "python" in check:
            pids.add(int(pid_text))
    return sorted(pids)


# Our server, as its command line starts: "<path to python> -m uvicorn app.main:app ...".
# Anchored at the start, so a shell that merely mentions the command is never matched.
SERVER_COMMAND = re.compile(r"\S*python\S*\s+-m\s+uvicorn\s+app\.main:app")


def _is_our_server(pid: int, p: int) -> bool:
    args = subprocess.run(["ps", "-p", str(pid), "-o", "args="], capture_output=True, text=True).stdout.strip()
    return bool(SERVER_COMMAND.match(args)) and f"--port {p}" in args


def _posix_listeners(p: int) -> list[int]:
    """macOS and Linux: PIDs of uvicorn servers listening on the port (never other programs)."""
    pids: set[int] = set()
    if shutil.which("lsof"):
        out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{p}", "-sTCP:LISTEN"],
                             capture_output=True, text=True).stdout
        pids.update(int(token) for token in out.split() if token.isdigit())
    elif shutil.which("ss"):
        out = subprocess.run(["ss", "-ltnpH"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[3].endswith(f":{p}"):
                found = re.search(r"pid=(\d+)", line)
                if found:
                    pids.add(int(found.group(1)))
    if not pids:  # no lsof or ss, or nothing listening: look for our server in the process list
        out = subprocess.run(["ps", "-eo", "pid=,args="], capture_output=True, text=True).stdout
        for line in out.splitlines():
            fields = line.strip().split(None, 1)
            if len(fields) == 2 and fields[0].isdigit() and SERVER_COMMAND.match(fields[1]):
                pids.add(int(fields[0]))
    return sorted(pid for pid in pids if _is_our_server(pid, p))


def listeners_on_port(p: int) -> list[int]:
    """PIDs of BriefReady servers listening on the port. Other programs are never returned."""
    return _windows_listeners(p) if IS_WINDOWS else _posix_listeners(p)


def stop_script() -> str:
    return "stop.bat" if IS_WINDOWS else "stop.sh (or stop.command on a Mac)"


def print_addresses(p: int) -> None:
    ip = lan_ip()
    say("")
    say("BriefReady is running.")
    say(f"  On this computer:    http://localhost:{p}")
    if ip:
        say(f"  On your phone:       http://{ip}:{p}   (phone must be on the same Wi-Fi)")
    if IS_WINDOWS:
        say("  If the phone cannot connect, double-click allow-mobile-access.bat once.")
    else:
        say("  If the phone cannot connect, allow incoming connections for Python in the firewall prompt.")
    say("  Keep this window open while you use the site.")
    say(f"  To stop: press Ctrl+C in this window, or run {stop_script()}.")
    say("")


def start(open_browser: bool = True) -> int:
    check_python()
    p = port()
    url = f"http://localhost:{p}"
    if health(p):
        say(f"BriefReady is already running at {url}")
        if open_browser:
            webbrowser.open(url)
        return 0
    if port_busy(p):
        say(f"Port {p} is used by another program. Close that program, or set PORT to another number.")
        return 1

    ensure_venv()
    ensure_dependencies()
    ensure_env_file()
    ensure_website()

    say("\nStarting BriefReady...")
    proc = subprocess.Popen(
        [venv_python(), "-m", "uvicorn", "app.main:app", "--host", HOST, "--port", str(p)], cwd=BACKEND
    )
    PID_FILE.write_text(str(proc.pid))
    try:
        deadline = time.monotonic() + STARTUP_SECONDS
        while not health(p):
            if proc.poll() is not None:
                say("The server stopped while starting. Read the messages above.")
                return 1
            if time.monotonic() > deadline:
                say(f"The server did not answer within {STARTUP_SECONDS} seconds. Read the messages above.")
                stop_process(proc.pid)
                return 1
            time.sleep(0.5)
        print_addresses(p)
        if open_browser:
            webbrowser.open(url)
        proc.wait()
    except KeyboardInterrupt:
        say("\nStopping BriefReady...")
        stop_process(proc.pid)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    finally:
        if PID_FILE.exists():
            PID_FILE.unlink()
    say("BriefReady has stopped.")
    return 0


def stop() -> int:
    p = port()
    stopped = False
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
        except ValueError:
            pid = None
        if pid is not None and stop_process(pid):
            stopped = True
        PID_FILE.unlink(missing_ok=True)
    if port_busy(p):
        for pid in listeners_on_port(p):
            if stop_process(pid):
                stopped = True
        time.sleep(1)
    if port_busy(p):
        say(f"Port {p} is still in use. Close the BriefReady window to finish stopping.")
        return 1
    say("BriefReady has been stopped." if stopped else "BriefReady was not running.")
    return 0


def run_tests() -> int:
    check_python()
    ensure_venv()
    ensure_dependencies()
    say("Running the automated tests...")
    code = subprocess.run([venv_python(), "-m", "pytest", "-q"], cwd=BACKEND).returncode
    if code != 0:
        say("The automated tests failed. Read the messages above.")
        return code

    say("\nRunning the end-to-end check on a temporary server (your real data is not touched)...")
    temp_dir = tempfile.mkdtemp(prefix="briefready-test-")
    env = dict(os.environ)
    env.update({
        "DATABASE_URL": "sqlite:///" + Path(temp_dir, "check.db").as_posix(),
        "APP_ENV": "development",
        "LLM_API_KEY": "",
        "JWT_SECRET": "test-only-secret-with-more-than-thirty-two-bytes",
    })
    server = subprocess.Popen(
        [venv_python(), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(TEST_PORT)],
        cwd=BACKEND, env=env,
    )
    try:
        deadline = time.monotonic() + STARTUP_SECONDS
        while not health(TEST_PORT):
            if server.poll() is not None or time.monotonic() > deadline:
                say("The temporary test server did not start. Read the messages above.")
                return 1
            time.sleep(0.5)
        code = subprocess.run(
            [venv_python(), str(ROOT / "scripts" / "smoke_test.py"), f"http://127.0.0.1:{TEST_PORT}"]
        ).returncode
    finally:
        stop_process(server.pid)
        server.wait()
        shutil.rmtree(temp_dir, ignore_errors=True)
    return code


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="BriefReady launcher")
    parser.add_argument("command", nargs="?", default="start", choices=["start", "stop", "test"])
    parser.add_argument("--test", action="store_true", help="same as the test command")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args(argv)
    if args.test:
        args.command = "test"
    if args.command == "stop":
        return stop()
    if args.command == "test":
        return run_tests()
    return start(open_browser=not args.no_browser)


if __name__ == "__main__":
    sys.exit(main())
