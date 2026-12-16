"""Run the deterministic, synthetic-data TIA MVP acceptance sandbox.

This is a developer/test harness only. It does not start the API or workers,
connect external providers, or use production credentials or commercial data.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    command = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        "tests",
        "-p",
        "test_tia_request_to_report_acceptance.py",
        "-v",
    ]
    print("TIA MVP synthetic sandbox")
    print("Mode: deterministic test only; SQLite in-memory; fake adapters.")
    print("No live API, external provider, outbound message, or production data.")
    completed = subprocess.run(command, cwd=repository_root, check=False)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
