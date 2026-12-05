# Building AirKeys for Windows

## End users

1. Download `AirKeys-Setup-x64.exe` from the [latest GitHub Release](https://github.com/shahvihaan21/AirKeys/releases/latest).
2. Run the installer; Python is not required.
3. Run the Bluetooth compatibility check when prompted.
4. Launch **Start AirKeys** from the Start Menu.
5. Select Android or iPhone, start the service, then pair the phone in Bluetooth settings.

The portable ZIP is an alternative. Extract the entire ZIP and run `Start AirKeys.bat`; keep the bundled files together.

## Run from source

Requirements: Windows 10/11 x64, Python 3.10+, and the Microsoft Edge WebView2 Runtime. From `Source Code/`:

```powershell
py -m pip install -r requirements.txt
py gui.py
```

The desktop UI is HTML, CSS and JavaScript in `Frontend/ui/`. `Frontend/bridge.py` hosts it in WebView2 and exposes a narrow local API to the existing Python BLE/HID service. Tkinter is not used by the Control Center.

## Local build

Install Python 3.10+ and Inno Setup 6 (optional for a portable ZIP only). From the repository root:

```powershell
& ".\Source Code\build.ps1"
```

Use `-SkipInstaller` to build only the portable ZIP. The script creates an isolated build environment, installs runtime and build dependencies, runs unit tests, packages the CLI and WebView desktop app separately, and stages outputs under `artifacts/`.

## Validation boundary

CI verifies tests and packaging. It does not prove BLE advertising, pairing, GATT subscription, keystroke delivery, reconnect, clipboard delivery, or shutdown on physical hardware. Test those behaviours on the target Windows laptop and receiver before publishing a release.
