# Building AirKeys for Windows

The standalone build bundles the Python interpreter and runtime dependencies. End users should not need to install Python.

## Local build

Requirements: Windows 10/11 x64, Python 3.10 or newer with the Python Launcher (py), internet access for first-time dependency installation, and Inno Setup 6 for the installer (optional for a portable ZIP only).

From the repository root, run:

    & ".\Source Code\build.ps1"

To build only the portable ZIP without Inno Setup:

    & ".\Source Code\build.ps1" -SkipInstaller

The script creates a dedicated .venv-build, installs runtime and build dependencies, runs unit tests, creates a PyInstaller one-folder bundle, and stages the result under artifacts/. The one-folder layout is intentional: it is easier to diagnose and less fragile than forcing WinRT into a single-file executable.

## Release process

1. Merge reviewed changes into main.
2. Update the version in Installer/AirKeys.iss.
3. Create and push a version tag, for example v0.1.0.
4. The Windows workflow runs unit tests, builds the portable ZIP and installer, calculates SHA-256 checksums, and attaches the files to a GitHub Release.
5. Verify the release assets and test the installer on a clean Windows x64 machine that has no Python installation.

A successful PyInstaller build is not proof that Windows Bluetooth works. The packaged app must still be tested for WinRT imports, BLE advertising, pairing, GATT subscription, key delivery, disconnect/reconnect, and graceful shutdown on physical hardware.

## Important limitations

- This build targets Windows x64 only. ARM64 is not claimed or tested.
- AirKeys still requires a Bluetooth adapter/driver that supports the BLE peripheral role and a receiving host that supports BLE HID keyboards.
- The installer does not install drivers, certificates, Windows SDK components, or elevate privileges by default.
- The installer is currently unsigned. Windows SmartScreen may show an unknown-publisher warning until a trusted code-signing certificate is configured.
- SHA-256 checksums detect file changes only when the checksum itself is obtained from a trusted release; they do not establish publisher identity.
