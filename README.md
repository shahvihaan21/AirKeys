<div align="center">

# AirKeys

### One keyboard. More ways to connect.

**Turn your Windows laptop into a wireless Bluetooth Low Energy keyboard for your phone or tablet.**

AirKeys forwards supported laptop keystrokes to compatible devices over Bluetooth LE HID.

[![Latest Release](https://img.shields.io/github/v/release/shahvihaan21/AirKeys?display_name=tag&style=flat-square)](https://github.com/shahvihaan21/AirKeys/releases/latest)
[![Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4?style=flat-square&logo=windows)](#requirements)
[![Python](https://img.shields.io/badge/source-Python%203.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#run-from-source)
[![Build](https://img.shields.io/github/actions/workflow/status/shahvihaan21/AirKeys/windows-build.yml?branch=main&style=flat-square&label=build)](https://github.com/shahvihaan21/AirKeys/actions/workflows/windows-build.yml)

[**Download for Windows**](https://github.com/shahvihaan21/AirKeys/releases/latest/download/AirKeys-Setup-x64.exe) · [All releases](https://github.com/shahvihaan21/AirKeys/releases) · [Documentation](docs/README.md)

</div>

<p align="center">
  <img src="docs/assets/control-center-overview.webp" alt="AirKeys Control Center dashboard showing the service controls, phone-only mode, receiver profile and live connection diagnostics" width="100%">
  <br>
  <em>AirKeys Control Center — overview dashboard</em>
</p>

---

## What you can do

| Feature | Description |
|---|---|
| Wireless keyboard | Type on a paired Android phone, iPhone or compatible tablet. |
| Keyboard shortcuts | Forward supported combinations such as `Ctrl+C`, `Ctrl+V` and `Alt+Tab`. |
| Send text | Send custom text or plain-text clipboard contents. |
| Quick mute | Press `F12` to pause or resume keyboard forwarding. |
| Control Center | Manage AirKeys from a modern browser-based desktop interface. |
| Device manager | View connected receivers, assign aliases and broadcast to subscribed devices. |
| CLI | Start, stop, inspect and diagnose the service from a terminal. |

## Quick start

1. **[Download AirKeys Setup](https://github.com/shahvihaan21/AirKeys/releases/latest/download/AirKeys-Setup-x64.exe).**
2. Run the installer. Python is not required for the packaged application.
3. Run the Bluetooth compatibility check when prompted.
4. Open **AirKeys Control Center** or **Start AirKeys** from the Start Menu.
5. Choose the Android or iPhone profile and start the service.
6. On your phone, open Bluetooth settings and pair with **AirKeys**.
7. Open a text field and try typing from your laptop.

> The installer is per-user and does not require administrator privileges. If the direct download is unavailable, open the [latest release page](https://github.com/shahvihaan21/AirKeys/releases/latest) and download the Windows x64 installer there.

<details>
<summary><strong>Portable version (without installation)</strong></summary>

1. Download `AirKeys-portable-windows-x64.zip` from the [latest release](https://github.com/shahvihaan21/AirKeys/releases/latest).
2. Extract the complete archive to a folder.
3. Run `Check Bluetooth.bat`.
4. Run `Start AirKeys.bat` and follow the prompts.

Keep the extracted folder intact. The executable depends on runtime files bundled beside it.

</details>

## Using the Control Center

- **Android / iPhone profiles:** choose the receiver profile to see the relevant feature guidance. The profile menu does not make all operating-system features remotely controllable.
- **Clipboard:** sends plain-text clipboard contents from Windows to a connected receiver.
- **Devices:** shows active subscribed devices and lets you assign local aliases.
- **Multi-device broadcast:** keyboard reports are sent to all subscribed receivers simultaneously. This is broadcast, not independent per-device routing.
- **F12:** pauses or resumes forwarding while the service is active.

## Requirements and limitations

- Windows 10 (version 1703 or later) or Windows 11.
- A Bluetooth adapter and driver that support the **BLE peripheral** role.
- A receiver that supports BLE HID keyboards.
- For source runs only: Python 3.10 or later.

Current limitations:

- Bluetooth Classic HID is not supported.
- Mouse input, media keys, keyboard LEDs and arbitrary Unicode text are not implemented.
- The receiver's active keyboard layout determines the characters produced by HID key usages.
- iOS/iPadOS system keyboard, dictation and emoji interfaces cannot be opened generically through BLE HID.
- Multi-device capacity and reliability depend on the Windows Bluetooth stack, adapter, driver and receiving devices.
- The project is experimental. Automated tests and successful builds do not guarantee compatibility with every hardware combination.

**Security:** AirKeys captures global keyboard events while active. Use it only with devices you trust, and stop it when finished. **Do not send passwords, recovery phrases, payment details or other sensitive information through this experimental project.**

## Run from source

For contributors who want to launch the source version, use the repository-root **[Start AirKeys Control Center.bat](Start%20AirKeys%20Control%20Center.bat)**. It creates a local virtual environment on first run and starts the local Control Center. Python 3.10+ is required.

For manual setup, packaging and development workflow, see the [developer documentation](docs/README.md) and [build guide](Source%20Code/BUILDING.md).

## Project layout

The existing application layout is intentionally retained. The documentation is separated into `docs/`; runtime components remain in their current locations.

```text
AirKeys/
├── .github/
│   └── workflows/
│       └── windows-build.yml       # CI, Windows packaging and release workflow
├── docs/                           # Project and developer documentation
│   └── assets/                     # Documentation screenshots
├── Frontend/
│   ├── bridge.py                   # Local HTTP server and UI/API bridge
│   └── ui/                         # HTML, CSS, JavaScript and visual assets
├── Installer/
│   └── AirKeys.iss                 # Inno Setup installer definition
├── Source Code/
│   ├── app/                        # Application profiles and UI entry support
│   ├── src/                        # BLE HID service and keyboard pipeline
│   ├── tests/                      # Automated tests
│   ├── scripts/                    # Windows CLI helper scripts
│   ├── cli.py                      # Service and command-line control
│   ├── gui.py                      # Source Control Center entry point
│   ├── build.ps1                   # Standalone packaging script
│   ├── requirements.txt
│   └── BUILDING.md                 # Build and source-run instructions
├── Standalone Application/         # Packaged launchers / distribution structure
├── Start AirKeys Control Center.bat
└── README.md
```

## Documentation

| Document | Contents |
|---|---|
| [Documentation index](docs/README.md) | Where to start and documentation map |
| [Architecture](docs/ARCHITECTURE.md) | Components, responsibilities, data flow and boundaries |
| [CLI reference](docs/CLI.md) | Available terminal commands and options |
| [Testing and validation](docs/TESTING.md) | Automated tests and real-device verification |
| [Contributing](docs/CONTRIBUTING.md) | Development setup and contribution workflow |
| [Build guide](Source%20Code/BUILDING.md) | Local Windows builds and packaging |

## Credits

AirKeys was conceptually inspired by [BT Remote](https://gitlab.com/Atharok/BtRemote), an open-source Android application by [Atharok](https://gitlab.com/Atharok). BT Remote explores using a phone as a Bluetooth remote; AirKeys explores the reverse direction by using a Windows laptop as a BLE keyboard.

AirKeys is an independent project and is not affiliated with or endorsed by BT Remote or its author. This attribution recognises inspiration and does not imply that BT Remote source code or assets are included here.

---

<div align="center">

**Built with Python · Windows · Bluetooth Low Energy · HID-over-GATT**

*Your laptop already has a keyboard. AirKeys gives it somewhere else to go.*

</div>
