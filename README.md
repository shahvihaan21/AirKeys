# AirKeys

<div align="center">

### One keyboard. More ways to connect.

**Use your Windows laptop as a wireless Bluetooth keyboard for compatible devices.**

AirKeys forwards supported keystrokes from your laptop to phones, tablets, and other BLE HID hosts—without a separate physical keyboard.

[**Download for Windows**](https://github.com/shahvihaan21/AirKeys/releases/latest) · [Documentation](docs/README.md) · [Report an issue](https://github.com/shahvihaan21/AirKeys/issues)

<sub>Windows 10 / 11&nbsp; · &nbsp;Bluetooth Low Energy&nbsp; · &nbsp;HID over GATT</sub>

</div>

---

## At a glance

AirKeys makes the keyboard you already use available to another device. Start the service, pair a compatible receiver over Bluetooth, and type from your laptop.

| | |
|---|---|
| **Project** | AirKeys |
| **Latest release** | [v1.3.0](https://github.com/shahvihaan21/AirKeys/releases/tag/v1.2.0) |
| **Platform** | Windows 10 (version 1703+) and Windows 11 |
| **Runtime** | Python 3.10+ for source use; not required for the installer |
| **Connection** | Bluetooth Low Energy (BLE), HID over GATT (HOGP) |
| **Project status** | Experimental; hardware compatibility varies |

## What you can do

- **Use your laptop keyboard remotely** — send supported key presses to a paired BLE HID receiver.
- **Send shortcuts** — use combinations such as `Ctrl+C`, `Ctrl+V`, and `Alt+Tab`.
- **Send text** — type custom text or send plain-text clipboard contents.
- **Pause forwarding** — press `F12` to pause or resume keyboard forwarding.
- **Manage connected devices** — view subscribed receivers, assign local aliases, and broadcast input to multiple subscribers.
- **Choose a platform profile** — the Control Center provides Android and iPhone-specific guidance.
- **Use the command line** — check prerequisites, control the service, send supported input, and inspect status or logs.

AirKeys uses BLE HID over GATT through the Windows Bluetooth stack. It is not a Bluetooth Classic HID application.

## How AirKeys works

The keyboard remains connected to your Windows laptop. AirKeys captures supported key events, converts them into standard HID keyboard reports, and sends those reports to receivers subscribed to its BLE HID service.

```mermaid
flowchart LR
    A["Laptop keyboard"] --> B["AirKeys input capture"]
    B --> C["Key mapping and HID reports"]
    C --> D["BLE HID service"]
    D <-->|"Bluetooth LE / HOGP"| E["Windows Bluetooth stack"]
    E <-->|"HID notifications"| F["Paired receiver"]
```

The receiving device interprets HID usages using its active keyboard layout. AirKeys sends key usages, not arbitrary Unicode characters.

## Get started

<details open>
<summary><strong>Install AirKeys (recommended)</strong></summary>

### 1. Download

Get the latest Windows x64 installer:

[**Download AirKeys-Setup-x64.exe**](https://github.com/shahvihaan21/AirKeys/releases/latest)

You can also choose the [portable ZIP](https://github.com/shahvihaan21/AirKeys/releases/latest) from the same release. The release includes a `SHA256SUMS.txt` file for checking package integrity.

### 2. Install and launch

1. Run `AirKeys-Setup-x64.exe`.
2. Follow the installer. Python is not required.
3. Leave **Check Bluetooth compatibility now** selected at the end of setup.
4. Open **AirKeys Control Center** from the Start Menu.

The installer is per-user and does not require administrator privileges. It also creates shortcuts for common service and diagnostic actions.

### 3. Pair your phone or receiver

1. In the Control Center, choose the receiver profile: **Android** or **iPhone**.
2. Select **Start AirKeys** to begin BLE advertising.
3. Open Bluetooth settings on the receiving device.
4. Find and pair with the AirKeys keyboard.
5. Open a text field on the receiver and test typing from your laptop.

```mermaid
flowchart TD
    A["Install and launch AirKeys"] --> B["Choose Android or iPhone profile"]
    B --> C["Start AirKeys"]
    C --> D["AirKeys advertises as a BLE keyboard"]
    D --> E["Open Bluetooth settings on receiver"]
    E --> F["Pair with AirKeys"]
    F --> G["Open a text field and type"]
    G --> H{"Input received?"}
    H -->|"Yes"| I["Ready to use"]
    H -->|"No"| J["Run Bluetooth check and review troubleshooting"]
```

**Portable version:** download the portable ZIP, extract the entire folder, run `Check Bluetooth.bat`, then run `Start AirKeys.bat`. Keep all extracted files together.

> Download the installer or portable package from the Releases page. GitHub's **Source code** ZIP is not a packaged Windows application and does not include the bundled runtime.

</details>

<details>
<summary><strong>Run from source</strong></summary>

### Requirements

- Windows 10 version 1703 or later, or Windows 11
- Python 3.10 or later
- A Bluetooth adapter and driver supporting the BLE peripheral role
- A receiving device that supports BLE HID keyboards

A Python package cannot add BLE peripheral capability to an unsupported adapter or driver.

### Quick launch

From the repository root, double-click:

`Start AirKeys Control Center.bat`

On first launch, the script creates a local `.venv`, installs the required packages, starts the local bridge, and opens the Control Center in your browser.

### Manual setup

Open PowerShell in `Source Code/`:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python gui.py
```

Check Bluetooth capability:

```powershell
python cli.py check
```

Start and inspect AirKeys:

```powershell
python cli.py on
python cli.py status
```

Stop the service:

```powershell
python cli.py off
```

See the [CLI reference](docs/CLI.md) and [build guide](Source%20Code/BUILDING.md) for more.

</details>

## Control Center and device management

The Control Center is a browser-based interface served locally by the Python bridge. It provides the platform selection, service controls, feature guidance, and device manager.

### Multi-device behaviour

AirKeys can track multiple devices subscribed to the same BLE HID service. Each subscribed receiver receives the same keyboard reports.

```mermaid
flowchart TB
    K["Laptop keyboard"] --> A["AirKeys HID report"]
    A --> B["BLE HID service"]
    B --> C["Subscriber list"]
    C --> D["Receiver A"]
    C --> E["Receiver B"]
    C --> F["Receiver C"]
    D -.-> G["Same keystrokes"]
    E -.-> G
    F -.-> G
```

This is **broadcasting**, not independent per-device routing. There is no per-device input selector. The number of stable simultaneous connections depends on the Windows Bluetooth stack, adapter, driver, and receivers.

The device manager can show the active subscriber set and lets you save a local alias for each device. Aliases are stored on the Windows machine and restored when the corresponding Bluetooth device reconnects.

### Android and iPhone profiles

The Control Center presents platform-specific guidance for:

- On-screen keyboard
- Clipboard
- Voice input
- Emoji keyboard

Clipboard sending transfers plain text from Windows. The other entries provide guidance; generic BLE HID cannot reliably force a mobile operating system to open its on-screen keyboard, dictation interface, or emoji picker.

## Keyboard input and controls

AirKeys uses an eight-byte HID keyboard input report:

| Byte | Purpose |
|---|---|
| 0 | Modifier bitmap |
| 1 | Reserved |
| 2–7 | Up to six non-modifier keyboard usages |

Supported input includes letters, digits, US punctuation, common editing and navigation keys, function keys, and Ctrl/Shift/Alt/GUI modifiers.

| Control | Behaviour |
|---|---|
| `F12` | Pause or resume forwarding |
| `Scroll Lock` | Stop the keyboard listener and begin shutdown |
| `python cli.py off` | Request service shutdown |

AirKeys does not suppress local laptop keyboard input. Windows may receive the same keystrokes locally.

### Input processing

```mermaid
flowchart TD
    A["Keyboard event captured"] --> B{"Forwarding active?"}
    B -->|"No"| C["Do not forward"]
    B -->|"Yes"| D{"Key supported?"}
    D -->|"No"| E["Ignore unsupported input"]
    D -->|"Yes"| F["Map key to HID usage"]
    F --> G["Build 8-byte report"]
    G --> H["Notify subscribed BLE HID hosts"]
    H --> I["Receiver interprets key using active layout"]
```

HID reports represent key usages rather than arbitrary text. The receiving device's active keyboard layout determines the displayed character. Unsupported and non-ASCII characters may be ignored.

## Compatibility and known limitations

AirKeys is experimental. Bluetooth behaviour varies across Windows versions, adapters, drivers, and receiving devices.

- BLE peripheral-role support is required; not every adapter or driver supports it.
- Basic typing has been tested with an Android receiver.
- Basic connection and typing have also been observed on one iPhone. This does not mean every iOS feature is remotely controllable.
- Desktop-host interoperability is not certified.
- Bluetooth Classic HID is not supported.
- Arbitrary Unicode text, mouse input, media keys, keyboard LEDs, and host output reports are not implemented.
- A disconnect, crash, power loss, or forced termination may prevent a final key-release report from reaching the receiver.

### Security note

AirKeys captures global keyboard events while active. Use it only with devices you trust, and stop the service when you no longer need it. BLE pairing and encryption behaviour also depend on Windows and the receiving host; AirKeys does not maintain an independent bonded-device allowlist.

**Do not use AirKeys to transmit passwords, recovery phrases, payment details, or other sensitive information.**

## For developers

The root README is intentionally focused on evaluating, installing, and using AirKeys. Detailed implementation and contributor information is maintained separately.

### Architecture overview

```mermaid
flowchart TB
    subgraph Presentation["Presentation"]
        UI["Frontend/ui<br/>HTML · CSS · JavaScript"]
    end
    subgraph Local["Local application"]
        BR["Frontend/bridge.py<br/>Local HTTP server and API"]
        GUI["Source Code/gui.py<br/>Control Center entry point"]
        CLI["Source Code/cli.py<br/>Lifecycle and CLI"]
    end
    subgraph Core["Keyboard and BLE core"]
        MAIN["Source Code/src/main.py<br/>Capture and orchestration"]
        HID["Source Code/src/hid_report.py<br/>Key mapping and reports"]
        BLE["Source Code/src/ble_hid_service.py<br/>GATT, advertising, subscribers"]
    end
    subgraph Host["Windows and receivers"]
        WIN["Windows input hooks and Bluetooth stack"]
        DEV["Android · iPhone · compatible BLE HID hosts"]
    end
    UI <-->|"HTTP / JSON"| BR
    GUI --> BR
    BR -->|"service operations / status"| CLI
    CLI -->|"start / stop / IPC"| MAIN
    MAIN --> HID
    MAIN --> BLE
    MAIN <-->|"keyboard events / lifecycle"| WIN
    BLE <-->|"BLE HID GATT notifications"| DEV
```

### Repository map

```text
AirKeys/
├── .github/
│   ├── release.yml                  # Release configuration
│   └── workflows/
│       └── windows-build.yml        # Windows build and release workflow
├── Frontend/
│   ├── ui/
│   │   ├── assets/
│   │   │   └── airkeys-logo.webp
│   │   ├── app.js                   # Control Center frontend logic
│   │   ├── index.html               # Control Center page
│   │   └── styles.css               # Control Center styling
│   └── bridge.py                    # Local HTTP server and API bridge
├── Source Code/
│   ├── app/
│   │   ├── platforms/
│   │   │   ├── android.py           # Android guidance profile
│   │   │   └── ios.py               # iPhone guidance profile
│   │   └── gui.py
│   ├── scripts/
│   │   ├── off.bat
│   │   ├── on.bat
│   │   ├── status.bat
│   │   └── switch.bat               # Windows CLI shortcut scripts
│   ├── src/
│   │   ├── ble_hid_service.py       # BLE HID service and GATT handling
│   │   ├── hid_report.py            # Keyboard mapping and HID reports
│   │   ├── main.py                  # Keyboard capture and core orchestration
│   │   └── windows_input_lock.py    # Windows keyboard input handling
│   ├── tests/
│   │   ├── test_ble_hid_service.py
│   │   ├── test_bridge_device_manager.py
│   │   ├── test_cli.py
│   │   ├── test_hid_report.py
│   │   └── test_platform_profiles.py
│   ├── BUILDING.md                  # Build and packaging guide
│   ├── build.ps1                    # Windows packaging script
│   ├── cli.py                       # CLI and service lifecycle
│   ├── gui.py                       # Source Control Center entry point
│   ├── requirements-build.txt       # Build dependencies
│   ├── requirements.txt             # Runtime dependencies
│   └── setup.bat                    # Source environment setup
├── Installer/
│   └── AirKeys.iss                  # Inno Setup installer definition
├── Standalone Application/          # Standalone launcher and utility scripts
│   ├── AirKeys Status.bat
│   ├── Check Bluetooth.bat
│   ├── Start AirKeys.bat
│   ├── Stop AirKeys.bat
│   └── Switch AirKeys.bat
├── docs/
│   ├── assets/
│   │   └── control-center-overview.webp
│   ├── ARCHITECTURE.md
│   ├── CLI.md
│   ├── CONTRIBUTING.md
│   ├── README.md                   # Documentation index
│   └── TESTING.md
├── .gitignore
└── Start AirKeys Control Center.bat # Root Control Center launcher
```

### Documentation

| Guide | Covers |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | Components, boundaries, data flows, and security |
| [CLI reference](docs/CLI.md) | Commands, options, and runtime behaviour |
| [Testing](docs/TESTING.md) | Automated tests and physical-device validation |
| [Contributing](docs/CONTRIBUTING.md) | Development workflow and contribution expectations |
| [Build guide](Source%20Code/BUILDING.md) | Source setup, packaging, and installer generation |

### Tests

From `Source Code/`:

```powershell
python -m unittest discover -s tests -v
```

Automated tests cover HID report construction, CLI behaviour, bridge device-manager behaviour, platform profiles, and mocked BLE service lifecycle behaviour. Mocked tests do not prove that a physical adapter can advertise, pair, subscribe, deliver input, or reconnect.

### Release process

Version tags trigger the Windows release workflow. The workflow runs automated checks and packaging, then publishes the installer, portable package, and checksum file.

```mermaid
flowchart LR
    A["Commit changes to main"] --> B["Create version tag"]
    B --> C["GitHub Actions"]
    C --> D["Run automated tests"]
    D --> E["Build Windows packages"]
    E --> F["Generate SHA-256 checksums"]
    F --> G["Publish GitHub Release"]
```

A successful workflow confirms the checks and packaging steps completed; it is not certification of compatibility with every Bluetooth adapter or receiving device. Validate real hardware separately before distributing a release.

## Credits

AirKeys was conceptually inspired by [BT Remote by Atharok](https://gitlab.com/Atharok/BtRemote), an open-source Android application that uses Bluetooth HID to control Android TV devices.

AirKeys explores the reverse direction: using a Windows laptop as a BLE keyboard for compatible receivers. It is an independent project and is not affiliated with or endorsed by BT Remote or its author. This credit recognises the inspiration; it does not imply that BT Remote's source code or assets are included in AirKeys.

---

<div align="center">

**AirKeys** · Built with Python, Windows Bluetooth APIs, and BLE HID.

*Your laptop already has a keyboard. AirKeys gives it somewhere else to go.*

</div>
