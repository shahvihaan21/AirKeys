# Building AirKeys for Windows

## Run from the repository root

Double-click **Start AirKeys Control Center.bat**. On first launch it creates a local `.venv`, installs the Python requirements, starts the local HTTP server, and opens the HTML/CSS/JavaScript Control Center in your browser. Requires Windows 10/11 and Python 3.10+.

## End users

1. Download `AirKeys-Setup-x64.exe` from the [latest GitHub Release](https://github.com/shahvihaan21/AirKeys/releases/latest).
2. Run the installer; Python is not required.
3. Run the Bluetooth compatibility check when prompted.
4. Launch **AirKeys Control Center** from the Start Menu.

The portable ZIP is an alternative. Extract the complete archive and run `Start AirKeys.bat`; keep the bundled files together.

## Run or test manually

From `Source Code/`:

```powershell
py -m pip install -r requirements.txt
py gui.py
python -m unittest discover -s tests -v
```

The desktop UI is in the repository-root `Frontend/ui/` folder. `Frontend/bridge.py` serves it over local HTTP and exposes a narrow local API to the existing Python BLE/HID service in `Source Code/`. Tkinter is not used by the Control Center.

## Local build

Install Python 3.10+ and Inno Setup 6 (optional for a portable ZIP only). From the repository root:

```powershell
& ".\\Source Code\\build.ps1"
```

Use `-SkipInstaller` to build only the portable ZIP. The script creates an isolated build environment, installs runtime and build dependencies, runs unit tests, packages the CLI and WebView desktop app separately, and stages outputs under `artifacts/`.

## Validation boundary

CI verifies tests and packaging. It does not prove BLE advertising, pairing, GATT subscription, keystroke delivery, reconnect, clipboard delivery, or shutdown on physical hardware. Test those behaviours on the target Windows laptop and receiver before publishing a release.
