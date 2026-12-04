# AirKeys

<div align="center">

### One keyboard. More ways to connect.

**Turn your Windows laptop into a wireless Bluetooth keyboard for your other devices.**

AirKeys transforms supported keystrokes from your laptop into Bluetooth Low Energy (BLE) HID keyboard input—so you can type on a compatible phone, tablet, or other host without reaching for another keyboard.

*Your laptop already has a keyboard. AirKeys gives it somewhere else to go.*

</div>

---

> <strong>AirKey 1.0 is available</strong> — The first public Windows x64 release is published. AirKeys remains experimental: discovery, pairing, GATT subscription, input delivery, and reconnection depend on the Bluetooth adapter, its driver, and the receiving device. A successful build does not certify compatibility across hardware.

## ✨ What AirKeys brings to the table

| Capability | What it means |
|---|---|
| **Wireless keyboard** | Forward supported laptop keystrokes to a compatible BLE HID host. |
| **Keyboard shortcuts** | Send combinations such as `Ctrl+C`, `Ctrl+V`, and `Alt+Tab`. |
| **Text sending** | Send custom text or clipboard contents to the connected device. |
| **Instant pause / resume** | Press `F12` to mute or resume forwarding. |
| **Desktop Control Center** | A Windows interface that asks you to choose Android or iPhone, then loads the matching functionality menu. |
| **Command-line control** | Start, stop, restart, inspect status, check Bluetooth capability, and view logs. |

AirKeys uses the Windows Bluetooth stack and a BLE HID-over-GATT (HOGP) service. It does not implement Bluetooth Classic HID.

## 💡 The idea behind AirKeys

AirKeys was inspired by **[BT Remote by Atharok](https://gitlab.com/Atharok/BtRemote)**, an open-source Android application that turns a smartphone into a Bluetooth remote for Android TV, including keyboard and mouse input.

That project sparked an interesting question:

**What if the direction were reversed? What if a laptop could become the Bluetooth keyboard?**

That's the idea behind AirKeys. While BT Remote uses an Android phone as the controller, AirKeys explores using a Windows laptop as a BLE keyboard for compatible receiving devices.

BT Remote deserves clear credit for the inspiration. AirKeys is a separate project with a different platform, direction, and implementation.

## ⚡ How it works

```mermaid
flowchart LR
    A[⌨️ Laptop keyboard] --> B[Keyboard capture]
    B --> C[Key mapping and HID reports]
    C --> D[AirKeys BLE HID service]
    D --> E[Windows Bluetooth GATT]
    E --> F[📱 Compatible receiving device]
```

AirKeys captures supported key events, maps them to USB HID keyboard usages, builds standard eight-byte keyboard reports, and sends them through a local HID-over-GATT service to a subscribed host.

## 🚀 Get started

AirKeys keeps the application and development environment separate:

| Folder | For | Python needed? |
|---|---|---|
| `Standalone Application/` | Running a packaged Windows build | No, if the complete build is present |
| `Source Code/` | Developing, testing, or running from source | Yes |

### Control Center

When you launch **Start AirKeys**, the desktop Control Center asks whether the receiver is an **Android device** or an **iPhone**. Its tabs provide an overview with service controls and live connection status, a typing workspace for custom text, Windows clipboard transfer, quick keyboard shortcuts and an in-app emoji picker, platform-specific phone guidance, and recent service logs. Start and stop actions run in the background so the window remains responsive. Generic BLE HID still cannot reliably force a phone's software keyboard, dictation or native emoji panel to open; those controls remain device-side.

### Option 1 — Install AirKeys (recommended)

**Download AirKey 1.0:** [Latest release — v1.0.0](https://github.com/shahvihaan21/AirKeys/releases/tag/v1.0.0) · [All releases](https://github.com/shahvihaan21/AirKeys/releases)

The release includes three verified upload assets:

- [`AirKeys-Setup-x64.exe`](https://github.com/shahvihaan21/AirKeys/releases/download/v1.0.0/AirKeys-Setup-x64.exe) — recommended installer.
- [`AirKeys-portable-windows-x64.zip`](https://github.com/shahvihaan21/AirKeys/releases/download/v1.0.0/AirKeys-portable-windows-x64.zip) — portable build.
- [`SHA256SUMS.txt`](https://github.com/shahvihaan21/AirKeys/releases/download/v1.0.0/SHA256SUMS.txt) — SHA-256 checksums.

### Install AirKey 1.0

1. Download `AirKeys-Setup-x64.exe` from the latest release.
2. Run the installer. **Python is not required.**
3. Leave **Check Bluetooth compatibility now** selected at the end of setup.
4. Open **Start AirKeys** from the Start Menu and choose Android or iPhone.
5. Select **Start AirKeys** inside the Control Center to begin BLE advertising.
6. On your phone, open Bluetooth settings and pair with the AirKeys keyboard.
7. Open a text field and test typing.

The installer is per-user and does not require administrator privileges. It adds Start Menu shortcuts for starting AirKeys, checking Bluetooth, stopping the service, viewing status, and uninstalling.

**Portable alternative:** Download `AirKeys-portable-windows-x64.zip`, extract the entire folder, run `Check Bluetooth.bat`, then run `Start AirKeys.bat` and choose the receiver platform. Keep the extracted folder intact; the EXE depends on the bundled runtime files beside it.

> New pushes to `main` run the Windows validation and packaging workflow and produce a suggested next version. Releases require your approval and are created as drafts before you publish them. See [Building and releasing AirKeys](Source%20Code/BUILDING.md) for the process. Download the installer or portable package from the Releases page rather than using GitHub's **Source code** ZIP; the source archive does not contain the packaged Windows runtime.

### Option 2 — Run from source

#### Requirements

- Windows 10 version 1703 or later, or Windows 11
- Python 3.10 or later
- A Bluetooth adapter and driver that support the BLE peripheral role
- A receiving device that supports BLE HID keyboards

Installing Python dependencies cannot add BLE peripheral support to an unsupported adapter or driver.

#### Install

Open a terminal in `Source Code/`:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Check your Bluetooth capabilities before starting:

```powershell
python cli.py check
```

#### Start AirKeys

```powershell
python cli.py on
python cli.py status
```

To stop the service:

```powershell
python cli.py off
```

Add `--foreground` to `on` to run the service in the current console.

#### Command reference

| Command | Action |
|---|---|
| `python cli.py check` | Check dependencies and Bluetooth capabilities |
| `python cli.py on` | Start AirKeys in the background |
| `python cli.py off` | Request a graceful shutdown |
| `python cli.py switch` | Toggle AirKeys on or off |
| `python cli.py restart` | Restart the service |
| `python cli.py status` | Show process and connection status |
| `python cli.py logs` | Display recent diagnostic logs |
| `python cli.py shortcut ctrl+c` | Send a keyboard shortcut |
| `python cli.py type "Hello"` | Send custom text |
| `python cli.py type --clipboard` | Send clipboard contents |

#### Launch the desktop Control Center

The graphical interface is the recommended way to operate AirKeys:

```powershell
python gui.py
```

Use the Control Center to start or stop the BLE service, check connection status, send text or clipboard contents, use shortcuts and emoji, select Android/iPhone guidance, and inspect recent logs.

The command-line interface remains available for diagnostics and automation. Common Windows batch shortcuts are available in `Source Code/scripts/`.

## ⌨️ Keyboard behaviour

AirKeys sends an eight-byte keyboard input report:

| Byte(s) | Meaning |
|---|---|
| 0 | Modifier bitmap |
| 1 | Reserved |
| 2–7 | Up to six non-modifier keyboard usages |

Supported input includes letters, digits, US punctuation, common editing and navigation keys, function keys, and Ctrl/Shift/Alt/GUI modifiers.

HID reports represent key usages—not arbitrary Unicode characters. The receiving device's active keyboard layout determines the character displayed. Unsupported and non-ASCII characters are ignored.

| Key / action | Behaviour |
|---|---|
| `F12` | Pause or resume forwarding; muting attempts to release held keys |
| `Scroll Lock` | Stop the listener and begin shutdown |
| `Ctrl+C` in the service console | Request shutdown |
| `cli.py off` | Request shutdown through the CLI |

AirKeys does not suppress local laptop keyboard input. Windows may receive the same keystrokes locally.

## 🧩 Project structure

```text
AirKeys/
├── Source Code/
│   ├── app/
│   │   ├── gui.py                 # Shared Control Center UI
│   │   └── platforms/
│   │       ├── android.py         # Android menu and guidance
│   │       └── ios.py             # iPhone menu and guidance
│   ├── src/                       # BLE service and HID implementation
│   ├── tests/
│   ├── scripts/
│   ├── cli.py
│   ├── gui.py                     # Stable GUI entry point
│   ├── PLATFORM_PROFILES.md        # Platform feature ownership and constraints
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

The standalone executable and bundled runtime are generated build outputs and are not committed to the repository. Platform-specific Control Center behaviour is kept out of the BLE service: `app/platforms/android.py` and `app/platforms/ios.py` own receiver-specific menu content, while the shared GUI and clipboard transport live in `app/gui.py`.

## 📦 Build a standalone Windows package

The repository includes a Windows packaging pipeline that bundles Python and the required runtime dependencies. End users should not need to install Python to run a completed package.

- **Recommended download:** `AirKeys-Setup-x64.exe` — one installer, no separate Python installation.
- **Portable option:** `AirKeys-portable-windows-x64.zip` — extract and run; keep the complete folder together.
- **Integrity file:** `SHA256SUMS.txt` — SHA-256 hashes for the installer and ZIP.
- **Automated versioning:** every push to `main` runs tests and packaging, then suggests a SemVer increment based on commit messages. No public release is made automatically. To release, manually run the workflow with the approved version; it builds the packages and creates a draft GitHub Release for your final review.

CI reuses its already-installed, pip-cached Python environment for packaging rather than creating a second virtual environment and reinstalling dependencies. Local builds remain isolated in `.venv-build`.

To build locally, install Python 3.10+ and Inno Setup 6, then run `& ".\Source Code\build.ps1"` from the repository root in PowerShell. Use `-SkipInstaller` for the portable ZIP only. Full instructions and validation requirements are in [`Source Code/BUILDING.md`](Source%20Code/BUILDING.md).

AirKeys v1.0.0 was built and published before the semi-automatic versioning workflow was introduced. It remains available as the original release. CI validates the automated test suite, standalone packaging, Inno Setup compilation, and checksum generation. **CI success is not a substitute for independent testing on a clean Windows machine or proof of compatibility with every Bluetooth adapter and receiving device.** The installer is unsigned; Windows may show an unknown-publisher warning.

## 🔧 Under the hood

| Component | Responsibility |
|---|---|
| `cli.py` | Command-line controls, capability checks, process management, and diagnostics |
| `gui.py` / `app/gui.py` | Stable Control Center entry point and shared desktop interface |
| `app/platforms/android.py` | Android-specific feature descriptions and guidance |
| `app/platforms/ios.py` | iPhone-specific feature descriptions and guidance |
| `src/main.py` | Keyboard capture, forwarding state, HID report flow, and shutdown |
| `src/hid_report.py` | HID report format, key mappings, and report state |
| `src/ble_hid_service.py` | BLE HID GATT service, advertising, subscriber tracking, and notifications |
| `tests/` | Unit tests and mocked BLE lifecycle tests |

Windows Bluetooth APIs are accessed through Python WinRT packages. The project does not list a Windows SDK installation as an application runtime requirement; packaged builds still need validation on a clean Windows machine.

## 🛡️ Security, compatibility & limitations

AirKeys captures global keyboard events while it is active. Use it only with a device you trust, and stop it when you no longer need it.

HID GATT characteristics request authenticated and encrypted access. Pairing, bonding, and encryption behaviour also depend on Windows and the receiving host. AirKeys does not maintain its own bonded-device allowlist or independent peer-identity system.

**Avoid sending passwords, recovery phrases, payment details, or other sensitive information through this experimental project.**

Current limitations:

- BLE peripheral-role support depends on the adapter and driver.
- Basic typing has been tested with an Android receiver.
- Basic connection and typing have also been observed on one iPhone; the Control Center exposes matching menu entries for Android and iPhone, but the underlying OS actions are not identical or remotely triggerable through generic BLE HID.
- Desktop-host interoperability is not certified.
- Bluetooth Classic HID is not supported.
- Arbitrary Unicode text, mouse input, media keys, keyboard LEDs, and host output reports are not implemented.
- A disconnect, crash, power loss, or forced termination can prevent a final key-release report from reaching the receiving device.

## 🧪 Tests & real-device verification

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

## 🗺️ What's next

The next development priorities are improving connection reliability, expanding real-device compatibility testing, and addressing the documented iOS/iPadOS functionality gaps. Contributions and reproducible hardware reports are especially useful.

AirKeys is a small experiment with a simple goal: **make the keyboard you already own useful beyond the computer in front of you.**

## 🙌 Credits & inspiration

A special thank-you to **[Atharok](https://gitlab.com/Atharok)** for creating **[BT Remote](https://gitlab.com/Atharok/BtRemote)**. Its concept of using Bluetooth HID to turn an everyday device into a useful controller helped inspire the direction of AirKeys.

Please visit the original project and give it the recognition it deserves:

- **Original project:** [Atharok / BT Remote on GitLab](https://gitlab.com/Atharok/BtRemote)
- **Original author:** [Atharok](https://gitlab.com/Atharok)

AirKeys is an independent project and is not affiliated with or endorsed by BT Remote or its author. This credit recognises conceptual inspiration; it does not imply that BT Remote's source code or assets are included in AirKeys.

---

<div align="center">

**Built with Python · Windows · Bluetooth Low Energy · HID-over-GATT**

*Inspired by open source. Built to explore a different direction.*

</div>
