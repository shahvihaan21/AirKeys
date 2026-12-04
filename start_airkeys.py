#!/usr/bin/env python3
"""Launch the AirKeys Control Center from the repository root on Windows.

On first run, this launcher creates Source Code/.venv and installs the
project dependencies. Later runs only reinstall dependencies if
Source Code/requirements.txt has changed.
"""

from __future__ import annotations

import hashlib
import os
import platform
import subprocess
import sys
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "Source Code"
REQUIREMENTS = SOURCE_DIR / "requirements.txt"
VENV_DIR = SOURCE_DIR / ".venv"
DEPENDENCY_STAMP = VENV_DIR / ".airkeys-requirements.sha256"
GUI_ENTRY = SOURCE_DIR / "gui.py"


def stop(message: str, exit_code: int = 1) -> int:
    print(f"\nAirKeys: {message}", file=sys.stderr)
    if os.name == "nt" and sys.stdin and sys.stdin.isatty():
        input("\nPress Enter to close...")
    return exit_code


def run(command: list[str], *, cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def main() -> int:
    if os.name != "nt":
        return stop("AirKeys currently runs on Windows only.")

    if sys.version_info < (3, 10):
        return stop(
            "Python 3.10 or newer is required. Install a supported 64-bit "
            "Python version, then run this file again."
        )

    missing = [path for path in (SOURCE_DIR, REQUIREMENTS, GUI_ENTRY) if not path.exists()]
    if missing:
        return stop(
            "The project files are incomplete. Missing: "
            + ", ".join(str(path.relative_to(ROOT)) for path in missing)
        )

    python = VENV_DIR / "Scripts" / "python.exe"

    try:
        if not python.exists():
            print("AirKeys: creating its virtual environment...")
            venv.create(VENV_DIR, with_pip=True)

        requirements_hash = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
        installed_hash = (
            DEPENDENCY_STAMP.read_text(encoding="utf-8").strip()
            if DEPENDENCY_STAMP.exists()
            else ""
        )

        if installed_hash != requirements_hash:
            print("AirKeys: checking and installing required packages...")
            run(
                [
                    str(python),
                    "-m",
                    "pip",
                    "install",
                    "--disable-pip-version-check",
                    "-r",
                    str(REQUIREMENTS),
                ],
                cwd=SOURCE_DIR,
            )
            DEPENDENCY_STAMP.write_text(requirements_hash + "\n", encoding="utf-8")

        print("AirKeys: starting Control Center...")
        return subprocess.run([str(python), str(GUI_ENTRY)], cwd=SOURCE_DIR).returncode

    except subprocess.CalledProcessError as exc:
        return stop(
            f"A setup command failed (exit code {exc.returncode}). "
            "Check your internet connection and Python installation."
        )
    except (OSError, venv.EnvBuilder) as exc:
        return stop(f"Could not prepare or start AirKeys: {exc}")


if __name__ == "__main__":
    raise SystemExit(main())
