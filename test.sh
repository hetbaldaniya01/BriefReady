#!/bin/sh
# Run the tests and the end-to-end check. Run: ./test.sh   (on a Mac you can double-click test.command)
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
    echo "Python 3.10 or newer is needed. Run ./start.sh first for setup instructions."
    exit 1
}

"$PY" run.py test
status=$?
if [ "$status" -eq 0 ]; then
    echo "ALL TESTS PASSED"
else
    echo "SOME TESTS FAILED - read the messages above"
fi
exit "$status"
