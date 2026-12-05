# Building and releasing AirKeys for Windows

## For end users

The recommended installation path is the GitHub Release installer:

1. Open the [AirKeys Releases page](https://github.com/shahvihaan21/AirKeys/releases/latest).
2. Download `AirKeys-Setup-x64.exe`.
3. Run the installer. Python is not required.
4. Run the Bluetooth compatibility check when prompted.
5. Launch **Start AirKeys** from the Start Menu. The Control Center asks whether the receiver is Android or iPhone before showing its four-item menu. Start the BLE service from the Control Center, then pair the receiving device.

The portable ZIP is an alternative for users who do not want an installer. Extract the complete ZIP and keep all files together. The primary **Start AirKeys.bat** launcher opens the Control Center and asks you to select Android or iPhone. You can also use **Start AirKeys Control Center.bat**; both launch the same interface.

## Local build

Requirements: Windows 10/11 x64, Python 3.10 or newer with the Python Launcher (`py`), internet access for first-time dependency installation, and Inno Setup 6 for the installer (optional for a portable ZIP only).

From the repository root, run:

    & ".\Source Code\build.ps1"

To build only the portable ZIP without Inno Setup:

    & ".\Source Code\build.ps1" -SkipInstaller

The local script creates a dedicated `.venv-build`, installs runtime and build dependencies, runs unit tests, creates the CLI and windowed Control Center PyInstaller one-folder bundles, smoke-tests the CLI executable, and stages both applications under `artifacts/`. The desktop presentation now lives in `Frontend/control_center.py`, separate from the BLE/HID engine and CLI. `app/gui.py` remains a compatibility export for existing imports and tests; platform-specific menus and guidance live in `app/platforms/android.py` and `app/platforms/ios.py`. The root `gui.py` remains the stable entry point for PyInstaller and existing launch paths. The Control Center is packaged separately under `ControlCenter/`.

## CI and release process

The GitHub Actions workflow:

1. Uses a pip cache keyed to the dependency files.
2. Installs runtime and build dependencies once.
3. Runs unit tests.
4. Reuses that same Python environment for PyInstaller packaging (no second venv or duplicate dependency install).
5. On every push to `main`, on manual workflow runs from `main`, and on version tags, installs or verifies Inno Setup and builds the installer plus SHA-256 checksums. Main-branch installers use a CI-only version and are uploaded as Actions artifacts; they are not published as GitHub Releases.
6. Only a version tag such as `v0.1.0` publishes a GitHub Release. The release-publishing job is separate and receives write permission only after the build job succeeds. It publishes:
   - `AirKeys-Setup-x64.exe` — recommended installer.
   - `AirKeys-portable-windows-x64.zip` — portable build.
   - `SHA256SUMS.txt` — file integrity hashes.

Release steps after the code is merged:

1. Confirm the Windows build workflow succeeds on `main`, including the Inno Setup compile.
2. Test the installer on a clean Windows x64 machine without Python.
3. Verify Bluetooth capability checks, pairing, ordinary typing, pause/resume, stop/status, and uninstall.
4. Only then create and push a version tag (for example `v0.1.0`). The tag triggers the release build and publication.

Do not create a public release just because the packaging job succeeds. A successful PyInstaller build is not proof that Windows Bluetooth works.

## Important limitations

- This build targets Windows x64 only. ARM64 is not claimed or tested.
- AirKeys still requires a Bluetooth adapter/driver that supports the BLE peripheral role and a receiving host that supports BLE HID keyboards.
- The installer does not install drivers, certificates, Windows SDK components, or elevate privileges by default.
- The installer is currently unsigned. Windows SmartScreen may show an unknown-publisher warning until a trusted code-signing certificate is configured.
- SHA-256 checksums detect file changes only when the checksum itself is obtained from a trusted release; they do not establish publisher identity.
- The packaged EXE smoke test checks CLI startup/help only. Physical BLE advertising, pairing, GATT subscription, input delivery, reconnect, and shutdown must still be tested on real hardware.
