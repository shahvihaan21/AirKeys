# AirKeys

<div align="center">

### One keyboard. More ways to connect.

**Turn your Windows laptop into a wireless Bluetooth keyboard for your other devices.**

AirKeys transforms supported keystrokes from your laptop into Bluetooth Low Energy (BLE) HID keyboard input—so you can type on a compatible phone, tablet, or other host without reaching for another keyboard.

*Your laptop already has a keyboard. AirKeys gives it somewhere else to go.*

</div>

---

> <strong>AirKeys v1.2.0 is available</strong> — The latest Windows x64 release is published. AirKeys remains experimental: discovery, pairing, GATT subscription, input delivery, and reconnection depend on the Bluetooth adapter, its driver, and the receiving device. A successful build does not certify compatibility across hardware.

## ✨ What AirKeys brings to the table

| Capability | What it means |
|---|---|
| **Wireless keyboard** | Forward supported laptop keystrokes to a compatible BLE HID host. |
| **Keyboard shortcuts** | Send combinations such as `Ctrl+C`, `Ctrl+V`, and `Alt+Tab`. |
| **Text sending** | Send custom text or clipboard contents to the connected device. |
| **Instant pause / resume** | Press `F12` to mute or resume forwarding. |
| **Desktop Control Center** | A modern HTML/CSS/JavaScript interface served by a one-click local server in your browser, with Android/iPhone profiles. |
| **Multi-device manager** | Track multiple phones subscribed to the same BLE HID service, rename connected devices, and broadcast keyboard input to all of them concurrently. |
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
    E --> F[📱 Phone A]\n    E --> G[📱 Phone B / other subscribed hosts]
```

AirKeys captures supported key events, maps them to USB HID keyboard usages, builds standard eight-byte keyboard reports, and sends them through a local HID-over-GATT service to a subscribed host.

## 🚀 Get started

AirKeys keeps the application and development environment separate:

| Folder | For | Python needed? |
|---|---|---|
| `Standalone Application/` | Running a packaged Windows build | No, if the complete build is present |
| `Source Code/` | Developing, testing, or running from source | Yes |

### Control Center

When you launch **Start AirKeys**, the Control Center first asks whether the receiver is an **Android device** or an **iPhone**. It then displays the same four-item functionality menu for either platform: On-screen keyboard, Clipboard, Voice input, and Emoji keyboard. Clipboard sends Windows text to the phone; the other three entries provide OS-specific instructions because generic BLE HID cannot reliably open system keyboard, dictation, or emoji UI. Use the Control Center's Start AirKeys button to begin BLE advertising.

### Multi-device manager

The Control Center includes a **Devices** page. Start AirKeys once, then pair each phone with the laptop from that phone's Bluetooth settings. Windows exposes each subscribed host through the same BLE HID characteristic; AirKeys tracks the full subscriber list instead of treating the first phone as the only connection.

**Keyboard reports are broadcast to every subscribed phone at the same time.** For example, if two phones are connected, typing on the laptop sends the same keystrokes to both. The manager shows the live connected set and lets you save a local alias for each device; aliases are restored when that Bluetooth device reconnects.

This is simultaneous multi-client HID, not independent per-phone routing. There is no per-device input selector yet. The maximum number of stable simultaneous connections depends on the Windows Bluetooth stack, adapter, driver, and receiving devices, so test with the actual hardware you intend to use.

### Option 1 — Install AirKeys (recommended)

**Download AirKeys v1.2.0:** [Latest release — v1.2.0](https://github.com/shahvihaan21/AirKeys/releases/tag/v1.2.0) · [All releases](https://github.com/shahvihaan21/AirKeys/releases)

The release includes three verified upload assets:

- [`AirKeys-Setup-x64.exe`](https://github.com/shahvihaan21/AirKeys/releases/download/v1.2.0/AirKeys-Setup-x64.exe) — recommended installer.
- [`AirKeys-portable-windows-x64.zip`](https://github.com/shahvihaan21/AirKeys/releases/download/v1.2.0/AirKeys-portable-windows-x64.zip) — portable build.
- [`SHA256SUMS.txt`](https://github.com/shahvihaan21/AirKeys/releases/download/v1.2.0/SHA256SUMS.txt) — SHA-256 checksums.

### Install AirKeys v1.2.0

1. Download `AirKeys-Setup-x64.exe` from the latest release.
2. Run the installer. **Python is not required.**
3. Leave **Check Bluetooth compatibility now** selected at the end of setup.
4. Open **Start AirKeys** from the Start Menu and choose Android or iPhone.
5. Select **Start AirKeys** inside the Control Center to begin BLE advertising.
6. On your phone, open Bluetooth settings and pair with the AirKeys keyboard.
7. Open a text field and test typing.

The installer is per-user and does not require administrator privileges. It adds Start Menu shortcuts for starting AirKeys, checking Bluetooth, stopping the service, viewing status, and uninstalling.

**Portable alternative:** Download `AirKeys-portable-windows-x64.zip`, extract the entire folder, run `Check Bluetooth.bat`, then run `Start AirKeys.bat` and choose the receiver platform. Keep the extracted folder intact; the EXE depends on the bundled runtime files beside it.

> Future version tags (`v*`) trigger the GitHub Actions release workflow. Download the installer or portable package from the Releases page rather than using GitHub's **Source code** ZIP; the source archive does not contain the packaged Windows runtime.

### Option 2 — Run from source

#### Requirements

- Windows 10 version 1703 or later, or Windows 11
- Python 3.10 or later
- A Bluetooth adapter and driver that support the BLE peripheral role
- A receiving device that supports BLE HID keyboards

Installing Python dependencies cannot add BLE peripheral support to an unsupported adapter or driver.

#### Install

The Control Center runs a lightweight local HTTP server (`Frontend/bridge.py`) and opens the HTML/CSS/JavaScript interface in your default browser.

**Quick launch:** double-click `Start AirKeys Control Center.bat` in the repository root. On first run it creates a local `.venv` and installs the required Python packages automatically. Python 3.10+ is required for this source-code launcher.

For manual setup, open a terminal in `Source Code/`:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Launch the desktop Control Center:

```powershell
python gui.py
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

Command-line controls remain available through `python cli.py` and the Windows batch shortcuts in `Source Code/scripts/`.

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
├── Frontend/
│   ├── bridge.py                  # One-click local HTTP server & API bridge
│   └── ui/                        # HTML, CSS and JavaScript interface
├── Start AirKeys Control Center.bat # One-click source launcher
├── Source Code/
│   ├── app/                       # Platform profiles and compatibility exports
│   ├── src/                       # BLE service and HID implementation
│   ├── tests/                     # Automated tests
│   ├── scripts/                   # CLI batch shortcuts
│   ├── cli.py
│   ├── gui.py                     # Desktop app entry point
│   ├── requirements.txt
│   └── build.ps1
├── Installer/
├── Standalone Application/        # Packaged Windows launchers
└── README.md
```

The standalone executable and bundled runtime are generated build outputs and are not committed. The web interface is kept separate from the Python service: the root-level `Frontend/ui/` contains the presentation, `Frontend/bridge.py` serves it over local HTTP and exposes a narrow local API, and `Source Code/src/` remains responsible for BLE/HID operations. Tkinter is not used.

## 📦 Build a standalone Windows package

The repository includes a Windows packaging pipeline that bundles Python and the required runtime dependencies. End users should not need to install Python to run a completed package.

- **Recommended download:** `AirKeys-Setup-x64.exe` — one installer, no separate Python installation.
- **Portable option:** `AirKeys-portable-windows-x64.zip` — extract and run; keep the complete folder together.
- **Integrity file:** `SHA256SUMS.txt` — SHA-256 hashes for the installer and ZIP.
- **Automated releases:** pushing a version tag (`v*`) after merging to `main` runs tests, builds both packages, calculates checksums, and publishes all three files on the GitHub Release page.

CI reuses its already-installed, pip-cached Python environment for packaging rather than creating a second virtual environment and reinstalling dependencies. Local builds remain isolated in `.venv-build`.

To build locally, install Python 3.10+ and Inno Setup 6, then run `& ".\Source Code\build.ps1"` from the repository root in PowerShell. Use `-SkipInstaller` for the portable ZIP only. Full instructions and validation requirements are in [`Source Code/BUILDING.md`](Source%20Code/BUILDING.md).

AirKeys v1.2.0 (`v1.2.0`) packages the updated one-click Control Center server and UI after the GitHub Actions workflow completes successfully. CI validates the automated test suite, standalone packaging, Inno Setup compilation, and checksum generation. **CI success is not a substitute for independent testing on a clean Windows machine or proof of compatibility with every Bluetooth adapter and receiving device.** The installer is unsigned; Windows may show an unknown-publisher warning.

## 🔧 Under the hood

| Component | Responsibility |
|---|---|
| `cli.py` | Command-line controls, capability checks, process management, and diagnostics |
| `gui.py` / `Frontend/bridge.py` | Control Center entry point, local HTTP server, and service API bridge |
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
