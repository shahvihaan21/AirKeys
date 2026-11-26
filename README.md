# AirKeys

### Your laptop keyboard. A wireless keyboard for your other devices.

AirKeys turns a Windows laptop into a **Bluetooth Low Energy (BLE) HID keyboard**. It captures supported keystrokes from your laptop and forwards them to a compatible phone, tablet, or other BLE HID host—without a separate physical keyboard.

Built with Python and Windows Bluetooth APIs, AirKeys combines a BLE HID-over-GATT service with a lightweight command-line controller.

> **Project status — experimental:** The source code and automated tests are available. Real-world discovery, pairing, GATT subscription, keyboard delivery, and reconnection depend on the Windows Bluetooth adapter, its driver, and the receiving device. Compatibility is not certified across devices.

---

## What you can do

- **Use your laptop as a wireless keyboard** — send supported keystrokes to a paired BLE HID host.
- **Send shortcuts** — trigger combinations such as `Ctrl+C`, `Ctrl+V`, and `Alt+Tab`.
- **Type text remotely** — send custom text or clipboard contents.
- **Pause forwarding instantly** — use `F12` to mute or resume keyboard forwarding.
- **Control the service from the command line** — start, stop, restart, inspect status, check Bluetooth capability, and view logs.

AirKeys is designed around the existing Windows Bluetooth stack. It does not implement Bluetooth Classic HID.

## How it works

```mermaid
flowchart LR
    A[Your laptop keyboard] --> B[pynput listener]
    B --> C[Key mapping and HID reports]
    C --> D[AirKeys BLE HID service]
    D --> E[Windows Bluetooth GATT]
    E --> F[Compatible paired device]
```

AirKeys captures supported key events, maps them to USB HID keyboard usages, builds standard eight-byte keyboard reports, and sends them through a local HID-over-GATT (HOGP) service to a subscribed host.

## Choose how to run AirKeys

AirKeys is organised into two separate folders so that using the application and developing it do not interfere with each other.

| Folder | Intended for | Python required? |
|---|---|---|
| `Standalone Application/` | Running a packaged Windows build | No, when a complete build is present |
| `Source Code/` | Developing, testing, and running from source | Yes |

### Option 1 — Standalone application

If you have received a complete AirKeys standalone build:

1. Open `Standalone Application/`.
2. Run **Check Bluetooth.bat**.
3. Confirm that the Bluetooth peripheral-role and local GATT HID-service checks pass.
4. Run **Start AirKeys.bat**.
5. Open Bluetooth settings on the receiving device and pair with the AirKeys service as presented by Windows.
6. Open a text field on the receiving device and test typing.

Use the other batch files to stop, switch, or inspect AirKeys.

**Repository note:** The executable and PyInstaller's `_internal/` runtime directory are build artefacts and are excluded from Git. A normal repository clone may therefore contain the standalone launch scripts without containing a complete runnable distribution. You need a release package or a locally generated build to run this option.

### Option 2 — Run from source

#### Requirements

- Windows 10 version 1703 or later, or Windows 11
- Python 3.10 or later
- A Bluetooth adapter and driver that support the BLE peripheral role
- A receiving device that supports BLE HID keyboards

Installing Python dependencies cannot add BLE peripheral support to an unsupported adapter or driver.

#### Set up

Open a terminal in `Source Code/` and run:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run the Bluetooth capability check before starting:

```powershell
python cli.py check
```

#### Start and control

```powershell
python cli.py on
python cli.py status
python cli.py off
```

Add `--foreground` to `on` to run the service in the current console.

| Command | Action |
|---|---|
| `python cli.py check` | Check dependencies and Bluetooth capabilities |
| `python cli.py on` | Start AirKeys in the background |
| `python cli.py off` | Request a graceful shutdown |
| `python cli.py switch` | Toggle AirKeys on or off |
| `python cli.py restart` | Restart the service |
| `python cli.py status` | Show process and service status |
| `python cli.py logs` | Display recent diagnostic logs |
| `python cli.py shortcut ctrl+c` | Send a keyboard shortcut |
| `python cli.py type "Hello"` | Send custom text |
| `python cli.py type --clipboard` | Send clipboard contents |

The interactive menu is available with:

```powershell
python run.py
```

Common Windows batch shortcuts are available in `Source Code/scripts/`.

## Keyboard behaviour

AirKeys sends an eight-byte keyboard input report:

| Bytes | Meaning |
|---|---|
| 0 | Modifier bitmap |
| 1 | Reserved |
| 2–7 | Up to six non-modifier keyboard usages |

Supported input includes letters, digits, US punctuation, common editing and navigation keys, function keys, and Ctrl/Shift/Alt/GUI modifiers.

HID reports represent key usages, not arbitrary Unicode characters. The receiving device's active keyboard layout determines the character displayed. Unsupported and non-ASCII characters are ignored.

| Key / action | Behaviour |
|---|---|
| `F12` | Pause or resume forwarding; muting attempts to release held keys |
| `Scroll Lock` | Stop the listener and begin shutdown |
| `Ctrl+C` in the service console | Request shutdown |
| `cli.py off` | Request shutdown through the CLI |

AirKeys does not suppress local laptop keyboard input. The laptop's operating system may receive the same keystrokes.

## Project structure

```text
AirKeys/
├── Source Code/
│   ├── src/
│   │   ├── main.py
│   │   ├── hid_report.py
│   │   └── ble_hid_service.py
│   ├── tests/
│   ├── scripts/
│   ├── cli.py
│   ├── run.py
│   ├── requirements.txt
│   └── setup.bat
│
├── Standalone Application/
│   ├── Start AirKeys.bat
│   ├── Stop AirKeys.bat
│   ├── AirKeys Status.bat
│   ├── Check Bluetooth.bat
│   └── Switch AirKeys.bat
│
├── README.md
└── .gitignore
```

The standalone executable and bundled runtime are generated build outputs and are not committed to the repository.

## Under the hood

| Component | Responsibility |
|---|---|
| `cli.py` | Command-line controls, capability checks, process management, and diagnostics |
| `src/main.py` | Keyboard capture, forwarding state, HID report flow, and shutdown |
| `src/hid_report.py` | HID report format, key mappings, and report state |
| `src/ble_hid_service.py` | BLE HID GATT service, advertising, subscriber tracking, and notifications |
| `tests/` | Unit tests and mocked BLE lifecycle tests |

The Windows Bluetooth APIs are accessed through Python WinRT packages. The project does not list a Windows SDK installation as an application runtime requirement; packaged builds still need to be validated on a clean Windows machine.

## Security and limitations

AirKeys captures global keyboard events while it is active. Use it only with a device you trust, and stop it when you no longer need it.

HID GATT characteristics request authenticated and encrypted access. Pairing, bonding, and encryption behaviour also depend on Windows and the receiving host. AirKeys does not maintain its own bonded-device allowlist or independent peer-identity system.

**Do not use this experimental project to send passwords, recovery phrases, payment details, or other sensitive information.**

Known limitations:

- BLE peripheral-role support is adapter- and driver-dependent.
- Android compatibility is a candidate, not a universal guarantee.
- iOS/iPadOS and desktop-host interoperability are not certified.
- Bluetooth Classic HID is not supported.
- Arbitrary Unicode text, mouse input, media keys, keyboard LEDs, and host output reports are not implemented.
- A disconnect, crash, power loss, or forced termination can prevent a final key-release report from reaching the receiving device.

## Tests and verification

Run the automated tests from `Source Code/`:

```powershell
python -m unittest discover tests
```

The test suite covers HID report construction and mappings, CLI helper behaviour, and mocked BLE-service lifecycle behaviour. Mocked tests do **not** prove that a physical Bluetooth adapter can advertise, pair, subscribe, or deliver input to a real host.

For hardware validation, record:

- Windows version and build
- Bluetooth adapter and driver
- Receiving device and operating-system version
- Output from `python cli.py check` or `AirKeys.exe check`

Then test discovery, pairing, ordinary typing, modifiers, shortcuts, F12 pause/resume, disconnect and reconnect, and graceful shutdown.

---

## Project direction

The immediate focus is dependable Windows BLE HID behaviour and a repeatable standalone distribution. A packaged build should be considered ready only after it has been tested independently of the development environment and verified with real Bluetooth hardware.

**AirKeys is an experiment in making the keyboard you already own useful beyond the computer in front of you.**

---

<sub>Built with Python · Windows · Bluetooth Low Energy · HID-over-GATT</sub>
