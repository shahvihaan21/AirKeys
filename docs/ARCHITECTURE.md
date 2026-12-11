# AirKeys architecture

## 1. System overview

AirKeys is a Windows application that captures supported keyboard input and exposes it to compatible receivers as a Bluetooth Low Energy Human Interface Device (BLE HID) keyboard. The desktop Control Center is a web frontend served locally by a Python bridge; it is not the BLE implementation itself.

```mermaid
flowchart TB
    subgraph Presentation["Presentation layer"]
      UI["Frontend/ui<br/>HTML · CSS · JavaScript"]
    end
    subgraph LocalApp["Local application boundary"]
      Bridge["Frontend/bridge.py<br/>HTTP server · API · UI serving"]
      GUI["Source Code/gui.py<br/>source entry point"]
      CLI["Source Code/cli.py<br/>service lifecycle · commands"]
    end
    subgraph Core["Keyboard and BLE core"]
      Main["Source Code/src/main.py<br/>capture · orchestration"]
      HID["Source Code/src/hid_report.py<br/>key mapping · HID reports"]
      BLE["Source Code/src/ble_hid_service.py<br/>GATT · advertising · subscribers"]
    end
    subgraph Platform["Windows and receiver"]
      Win["Windows input hooks and Bluetooth stack"]
      Phones["Android · iPhone · other BLE HID hosts"]
    end
    UI <-->|HTTP / JSON API| Bridge
    GUI --> Bridge
    Bridge -->|service operations / status| CLI
    CLI -->|start / stop / IPC| Main
    Main --> HID
    Main --> BLE
    Main <-->|keyboard events / lifecycle| Win
    BLE <-->|BLE HID GATT notifications| Phones
```

## 2. Architectural layers

### Presentation — `Frontend/ui/`

- `index.html`: Control Center structure and semantic UI elements.
- `styles.css`: visual system, layout, responsive behaviour and interaction states.
- `app.js`: client-side navigation, rendering and API requests.
- `assets/`: frontend visual assets.

The browser UI communicates with the local bridge. It should not implement Bluetooth operations or directly manage Python service processes.

### Local bridge — `Frontend/bridge.py`

The bridge serves the static frontend and exposes a narrow local JSON API. It imports the existing CLI/backend modules from `Source Code/`, presents platform feature profiles, manages device aliases and translates UI operations into backend calls.

The bridge binds to loopback by default (`127.0.0.1:8765`). Keep it local; do not expose the control API to a network interface without a deliberate security review.

### Application control — `Source Code/cli.py` and `Source Code/gui.py`

- `gui.py` is the source Control Center entry point and delegates to `Frontend.bridge.main`.
- `cli.py` owns service lifecycle operations, environment checks, process validation, runtime status and command-line actions.
- The bridge reuses these operations instead of maintaining a second service manager.

### BLE/HID core — `Source Code/src/`

| Module | Responsibility |
|---|---|
| `main.py` | Runtime orchestration, keyboard capture, forwarding state and shutdown |
| `hid_report.py` | Key mapping and construction/state of HID keyboard reports |
| `ble_hid_service.py` | BLE HID GATT service, advertising, subscriber tracking and notifications |
| `windows_input_lock.py` | Windows-specific input handling support |

The service uses the Windows Bluetooth stack and HID-over-GATT. It is not Bluetooth Classic HID.

### Platform profiles — `Source Code/app/platforms/`

Android and iPhone profiles provide platform-specific feature descriptions and guidance to the Control Center. A profile is not proof that the operating system permits every listed action to be triggered remotely. Generic BLE HID cannot directly open arbitrary system keyboard, dictation or emoji interfaces.

## 3. Key data flows

### Keyboard forwarding

1. The keyboard listener captures supported key events while AirKeys is active.
2. The application maps events to HID keyboard usages.
3. The HID report layer creates the keyboard input report.
4. The BLE HID service notifies subscribed hosts.
5. Every active subscriber receives the same keyboard reports.

Multi-device operation is broadcast to subscribed clients. It is not per-device routing.

### Control Center operations

1. The browser sends a local HTTP request to the bridge.
2. The bridge validates and dispatches the requested operation.
3. The bridge calls the existing CLI/service operation or reads runtime state.
4. A JSON result is returned to the browser for display.

### Persistent local device aliases

The bridge stores device aliases in `%LOCALAPPDATA%/AirKeys/devices.json` (falling back to the user's home directory when LOCALAPPDATA is unavailable). This is separate from the browser's localStorage, which is used for frontend preferences such as the welcome name.

## 4. Runtime and packaging boundaries

- **Source execution:** Python 3.10+ and dependencies from `Source Code/requirements.txt` are required.
- **Control Center:** the root-level launcher starts the local bridge and opens the browser UI.
- **Standalone distribution:** `Source Code/build.ps1` builds the packaged application; `Installer/AirKeys.iss` defines the Windows installer.
- **CI/release:** `.github/workflows/windows-build.yml` runs tests and packaging, then publishes release assets for version tags.

Generated artifacts are outputs, not source-of-truth files. See the [build guide](../Source%20Code/BUILDING.md).

## 5. Design constraints

- Keep UI rendering separate from BLE and keyboard logic.
- Keep the bridge as a small local adapter, not a second backend implementation.
- Keep CLI/service lifecycle logic centralized in `cli.py`.
- Keep HID report formatting independent from the BLE transport.
- Treat OS-specific receiver guidance as guidance, not guaranteed automation.
- Do not claim physical-device compatibility from mocked tests or successful packaging alone.

## 6. Security and trust boundaries

AirKeys captures global keyboard events while active. The Control Center bridge exposes local control operations and should remain loopback-only unless reviewed and intentionally redesigned. BLE pairing and encryption behaviour also depend on Windows and the receiving host. AirKeys does not maintain an independent bonded-device allowlist.

Never use this experimental tool to transmit passwords, recovery phrases, payment details or other sensitive information.
