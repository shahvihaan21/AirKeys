<div align="center">

# AirKeys

### One keyboard. More ways to connect.

**Use your Windows laptop as a wireless Bluetooth keyboard for your phone or tablet.**

AirKeys forwards supported laptop keystrokes to compatible devices through Bluetooth Low Energy (BLE) HID.

[![Latest Release](https://img.shields.io/github/v/release/shahvihaan21/AirKeys?display_name=tag&style=flat-square)](https://github.com/shahvihaan21/AirKeys/releases/latest)
[![Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4?style=flat-square&logo=windows)](#requirements)
[![Python](https://img.shields.io/badge/source-Python%203.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#run-from-source)
[![Build](https://img.shields.io/github/actions/workflow/status/shahvihaan21/AirKeys/windows-build.yml?branch=main&style=flat-square&label=build)](https://github.com/shahvihaan21/AirKeys/actions/workflows/windows-build.yml)

[**Download for Windows**](https://github.com/shahvihaan21/AirKeys/releases/latest/download/AirKeys-Setup-x64.exe) · [All releases](https://github.com/shahvihaan21/AirKeys/releases) · [Documentation](docs/README.md)

</div>

---

## Overview

AirKeys turns a Windows laptop into a BLE HID keyboard. It captures supported keyboard events, converts them into standard HID reports and sends those reports to paired devices.

| Capability | Description |
|---|---|
| Wireless keyboard | Type on a compatible Android phone, iPhone or tablet. |
| Keyboard shortcuts | Forward supported combinations such as `Ctrl+C`, `Ctrl+V` and `Alt+Tab`. |
| Text sending | Send custom text or plain-text clipboard contents. |
| Pause and resume | Press `F12` to pause or resume keyboard forwarding. |
| Control Center | Manage the service through a local browser-based desktop interface. |
| Device manager | View subscribed devices, assign aliases and broadcast input to connected receivers. |
| Command-line interface | Start, stop, restart, inspect and diagnose the service. |

AirKeys uses the Windows Bluetooth stack and a BLE HID-over-GATT (HOGP) service. It does not implement Bluetooth Classic HID.

## Quick start

### Install AirKeys

1. Download the [latest Windows installer](https://github.com/shahvihaan21/AirKeys/releases/latest/download/AirKeys-Setup-x64.exe).
2. Run the installer. Python is not required for the packaged application.
3. Run the Bluetooth compatibility check.
4. Open **Start AirKeys** from the Start Menu.
5. Select the Android or iPhone receiver profile.
6. Select **Start AirKeys** in the Control Center.
7. On your phone, open Bluetooth settings and pair with **AirKeys**.
8. Open a text field and test typing from your laptop.

The installer is per-user and does not require administrator privileges.

<details>
<summary><strong>Portable version</strong></summary>

1. Download `AirKeys-portable-windows-x64.zip` from the [latest release](https://github.com/shahvihaan21/AirKeys/releases/latest).
2. Extract the complete archive.
3. Run `Check Bluetooth.bat`.
4. Run `Start AirKeys.bat`.

Keep the extracted folder intact. The executable uses runtime files bundled alongside it.

</details>

## Control Center

The Control Center is the desktop interface for operating AirKeys.

- **Receiver profile:** select Android or iPhone to view platform-specific guidance.
- **Clipboard:** send plain-text clipboard contents from Windows to a connected receiver.
- **Devices:** view active BLE HID subscribers and assign local aliases.
- **Multi-device mode:** broadcast the same keyboard reports to every subscribed receiver.
- **F12:** pause or resume keyboard forwarding.

The Android and iPhone profiles provide platform guidance; they do not bypass operating-system restrictions. Generic BLE HID cannot reliably open iOS system keyboard, dictation or emoji interfaces.

## Architecture

AirKeys follows a layered architecture. Each layer has a defined responsibility: the frontend handles presentation, the bridge exposes local application operations, the control layer manages the service lifecycle, and the core handles keyboard and BLE functionality.

### System architecture

```mermaid
flowchart TB
    subgraph PRESENTATION["1. Presentation layer"]
        UI["Control Center<br/>Frontend/ui<br/>HTML · CSS · JavaScript"]
    end

    subgraph APPLICATION["2. Local application layer"]
        BRIDGE["Local bridge<br/>Frontend/bridge.py<br/>HTTP server · JSON API"]
        GUI["Source entry point<br/>Source Code/gui.py"]
        CLI["Service controller<br/>Source Code/cli.py<br/>Lifecycle · status · commands"]
    end

    subgraph CORE["3. Keyboard and BLE core"]
        INPUT["Windows keyboard input<br/>Event capture"]
        REPORT["HID report engine<br/>Key mapping · report state"]
        SERVICE["BLE HID service<br/>GATT · advertising · subscribers"]
    end

    subgraph EXTERNAL["4. External platform layer"]
        WINDOWS["Windows Bluetooth stack"]
        RECEIVERS["Android · iPhone · compatible BLE HID hosts"]
    end

    UI <-->|"Local HTTP / JSON"| BRIDGE
    GUI --> BRIDGE
    BRIDGE -->|"Validated service operations"| CLI
    CLI -->|"Start · stop · status"| INPUT
    INPUT --> REPORT
    REPORT --> SERVICE
    SERVICE <--> WINDOWS
    WINDOWS <-->|"Bluetooth LE / HID-over-GATT"| RECEIVERS
```

### Layer responsibilities

| Layer | Main files | Responsibility |
|---|---|---|
| Presentation | `Frontend/ui/index.html`, `styles.css`, `app.js` | Renders the Control Center, handles navigation and sends API requests. |
| Local bridge | `Frontend/bridge.py` | Serves the frontend and provides a local HTTP/JSON interface to application operations. |
| Application control | `Source Code/gui.py`, `Source Code/cli.py` | Provides the source entry point and centralizes service lifecycle, checks, status and CLI commands. |
| Keyboard/HID core | `Source Code/src/main.py`, `hid_report.py` | Captures supported input, maps keys to HID usages and builds keyboard reports. |
| BLE transport | `Source Code/src/ble_hid_service.py` | Exposes the BLE HID GATT service, manages advertising/subscribers and sends reports. |
| Platform profiles | `Source Code/app/platforms/` | Supplies Android and iPhone feature guidance to the Control Center. |

### Keyboard data flow

1. **Capture:** the Windows input layer receives supported keyboard events while AirKeys is active.
2. **Map:** the application translates supported keys and modifiers into USB HID keyboard usages.
3. **Build:** the HID report engine creates the keyboard input report.
4. **Transmit:** the BLE HID service sends reports through the Windows Bluetooth stack.
5. **Receive:** paired BLE HID hosts interpret the reports as input from a physical keyboard.

### Control Center data flow

1. The browser sends a request to the local bridge.
2. The bridge validates and dispatches the requested operation.
3. The bridge calls the existing service-control functions rather than implementing a second service manager.
4. The result is returned to the browser as JSON and displayed in the interface.

### Architectural boundaries

- **Frontend is not the backend.** The browser interface does not implement Bluetooth or manage the BLE service directly.
- **Bridge is an adapter.** It connects the UI to existing application operations; it should not duplicate core service logic.
- **CLI owns lifecycle operations.** Starting, stopping and checking the service should remain centralized.
- **HID is separate from transport.** Key mapping and report construction are kept distinct from BLE GATT communication.
- **Platform profiles are guidance.** They describe platform-specific workflows but cannot override Android or iOS restrictions.
- **Local API stays local.** The bridge is intended to bind to loopback (`127.0.0.1:8765`). Do not expose it to a network without a security review.

Multi-device mode sends the same keyboard reports to all subscribed receivers. It is broadcast behaviour, not independent per-device routing.

For detailed implementation notes, module boundaries, persistence and security considerations, see [Architecture documentation](docs/ARCHITECTURE.md).

## Keyboard behaviour

AirKeys sends an eight-byte keyboard input report.

| Byte(s) | Meaning |
|---|---|
| 0 | Modifier bitmap |
| 1 | Reserved |
| 2–7 | Up to six non-modifier keyboard usages |

Supported input includes letters, digits, US punctuation, common editing/navigation keys, function keys and Ctrl/Shift/Alt/GUI modifiers.

HID reports represent key usages, not arbitrary Unicode characters. The receiving device's active keyboard layout determines the character displayed. Unsupported and non-ASCII characters are ignored.

| Key or action | Behaviour |
|---|---|
| `F12` | Pause or resume forwarding; muting attempts to release held keys. |
| `Scroll Lock` | Stop the listener and begin shutdown. |
| `Ctrl+C` in service console | Request shutdown. |
| `python cli.py off` | Request shutdown through the CLI. |

AirKeys does not suppress local laptop keyboard input. Windows may receive the same keystrokes locally.

## Requirements

- Windows 10 version 1703 or later, or Windows 11.
- A Bluetooth adapter and driver that support the **BLE peripheral** role.
- A receiving device that supports BLE HID keyboards.
- Python 3.10 or later only when running from source.

Installing Python dependencies cannot add BLE peripheral support to an unsupported adapter or driver.

## Limitations and security

- Bluetooth Classic HID is not supported.
- Mouse input, media keys, keyboard LEDs and arbitrary Unicode text are not implemented.
- Multi-device stability depends on the Windows Bluetooth stack, adapter, driver and receiving devices.
- A disconnect, crash, power loss or forced termination can prevent a final key-release report from reaching the receiver.
- Physical-device compatibility is not guaranteed by successful builds or mocked tests.

**Security notice:** AirKeys captures global keyboard events while active. Use it only with devices you trust, and stop it when finished. Avoid sending passwords, recovery phrases, payment details or other sensitive information through this experimental project.

HID GATT characteristics request authenticated and encrypted access. Pairing, bonding and encryption behaviour also depend on Windows and the receiving host. AirKeys does not maintain its own bonded-device allowlist or independent peer-identity system.

## Run from source

### Requirements

- Windows 10 version 1703 or later, or Windows 11.
- Python 3.10 or later.
- A BLE peripheral-capable Bluetooth adapter and driver.

### One-click launch

Run **[Start AirKeys Control Center.bat](Start%20AirKeys%20Control%20Center.bat)** from the repository root. On first launch, it creates a local virtual environment and installs the required packages.

### Manual setup

Open PowerShell in `Source Code/`:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python gui.py
```

Check Bluetooth support and start the service:

```powershell
python cli.py check
python cli.py on
python cli.py status
```

Stop the service:

```powershell
python cli.py off
```

### CLI reference

| Command | Action |
|---|---|
| `python cli.py check` | Check dependencies and Bluetooth capabilities. |
| `python cli.py on` | Start AirKeys in the background. |
| `python cli.py on --foreground` | Run the service in the current console. |
| `python cli.py off` | Request a graceful shutdown. |
| `python cli.py switch` | Toggle AirKeys on or off. |
| `python cli.py restart` | Restart the service. |
| `python cli.py status` | Show process and connection status. |
| `python cli.py logs` | Display recent diagnostic logs. |
| `python cli.py shortcut ctrl+c` | Send a keyboard shortcut. |
| `python cli.py type "Hello"` | Send custom text. |
| `python cli.py type --clipboard` | Send clipboard contents. |

## Repository structure

The application folders remain separated by responsibility. The frontend, local bridge, service core, installer and documentation each have a defined place.

```text
AirKeys/
├── .github/
│   └── workflows/
│       └── windows-build.yml       # CI, packaging and release workflow
├── Frontend/
│   ├── bridge.py                   # Local HTTP server and API bridge
│   └── ui/
│       ├── index.html              # Control Center structure
│       ├── styles.css              # UI styling and layout
│       ├── app.js                  # Frontend behaviour and API calls
│       └── assets/                 # Frontend assets
├── Installer/
│   └── AirKeys.iss                 # Windows installer definition
├── Source Code/
│   ├── app/
│   │   └── platforms/              # Android/iPhone feature profiles
│   ├── src/
│   │   ├── main.py                 # Runtime orchestration and input capture
│   │   ├── hid_report.py           # HID mapping and report generation
│   │   ├── ble_hid_service.py      # BLE HID GATT service
│   │   └── windows_input_lock.py   # Windows input handling support
│   ├── tests/                      # Automated tests
│   ├── scripts/                    # Windows CLI helper scripts
│   ├── cli.py                      # Service lifecycle and CLI
│   ├── gui.py                      # Source Control Center entry point
│   ├── build.ps1                   # Standalone packaging script
│   ├── requirements.txt
│   └── BUILDING.md                 # Build and packaging guide
├── Standalone Application/         # Packaged application layout
├── docs/
│   ├── README.md                   # Documentation index
│   ├── ARCHITECTURE.md              # Detailed system architecture
│   ├── CLI.md                       # CLI reference
│   ├── TESTING.md                   # Test and hardware validation
│   └── CONTRIBUTING.md              # Contribution workflow
├── Start AirKeys Control Center.bat
└── README.md
```

## Build and test

The Windows build pipeline packages the application and creates the installer. For local packaging, install Python 3.10+ and Inno Setup 6, then run from the repository root:

```powershell
& ".\Source Code\build.ps1"
```

Use `-SkipInstaller` to build the portable ZIP without compiling the installer. Read the [build guide](Source%20Code/BUILDING.md) before making packaging changes.

Run automated tests from `Source Code/`:

```powershell
python -m unittest discover tests
```

Automated tests cover code behaviour and mocked BLE lifecycle paths. They do not prove that a physical adapter can advertise, pair, subscribe or deliver input to every host. See [Testing and validation](docs/TESTING.md).

## Documentation

| Document | Contents |
|---|---|
| [Documentation index](docs/README.md) | Guide to project documentation. |
| [Architecture](docs/ARCHITECTURE.md) | Detailed components, data flow, runtime boundaries and security. |
| [CLI reference](docs/CLI.md) | Command-line operations and options. |
| [Testing and validation](docs/TESTING.md) | Automated test coverage and real-device validation. |
| [Contributing](docs/CONTRIBUTING.md) | Development setup and contribution workflow. |
| [Build guide](Source%20Code/BUILDING.md) | Local Windows builds and packaging. |

## Credits

AirKeys was conceptually inspired by [BT Remote](https://gitlab.com/Atharok/BtRemote), an open-source Android application by [Atharok](https://gitlab.com/Atharok). BT Remote explores using a phone as a Bluetooth remote; AirKeys explores the reverse direction by using a Windows laptop as a BLE keyboard.

AirKeys is an independent project and is not affiliated with or endorsed by BT Remote or its author. This attribution recognises conceptual inspiration and does not imply that BT Remote source code or assets are included here.

---

<div align="center">

**Built with Python · Windows · Bluetooth Low Energy · HID-over-GATT**

*Your laptop already has a keyboard. AirKeys gives it somewhere else to go.*

</div>
