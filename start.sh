#!/bin/sh
# BriefReady for macOS and Linux. Run: ./start.sh   (on a Mac you can double-click start.command)
cd "$(dirname "$0")" || exit 1

find_python() {
    for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
        if command -v "$candidate" >/dev/null 2>&1 &&
           "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
            echo "$candidate"
            return 0
        fi
    done
    return 1
}

PY=$(find_python) || {
    echo "Python 3.10 or newer is needed but was not found."
    echo "macOS: install it from https://www.python.org/downloads/ or run: brew install python@3.12"
    echo "Ubuntu/Debian: sudo apt install python3 python3-venv"
    echo "Then run ./start.sh again. Details: HOW-TO-RUN-MAC-LINUX.txt"
    exit 1
}

"$PY" run.py "$@"
status=$?
if [ "$status" -ne 0 ]; then
    echo "BriefReady could not start. Read the message above."
    echo "Press Enter to close."
    read -r _
fi
exit "$status"
