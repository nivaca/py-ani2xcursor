#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Corre las pruebas en paralelo: cada archivo de tests/ en un proceso
propio, tantos a la vez como procesadores haya.
"""

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if sys.version_info < (3, 14):
    sys.exit("tools/test.py needs Python 3.14 or later.")

TESTS = Path(__file__).resolve().parent.parent / "tests"


def run(path: Path) -> tuple[Path, int, str, float]:
    """Run one test file; return its result and output."""
    start = time.monotonic()
    proc = subprocess.run([sys.executable, "-m", "unittest", "-q", path.stem],
                          cwd=TESTS, capture_output=True, text=True)
    return path, proc.returncode, proc.stderr + proc.stdout, time.monotonic() - start


def main() -> None:
    # Los más grandes primero (suelen ser los más lentos)
    files = sorted(TESTS.glob("test_*.py"), key=lambda p: p.stat().st_size, reverse=True)
    failed = 0
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
        for path, code, output, secs in pool.map(run, files):
            status = "ok" if code == 0 else "FAILED"
            print(f"{path.name:24} {status:6} {secs:5.1f} s")
            if code:
                failed += 1
                print(output)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
