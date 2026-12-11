# CLI reference

Run commands from the `Source Code/` directory unless using the packaged executable. In source mode, use `python cli.py`; in a packaged installation, use `AirKeys.exe`.

## Commands

| Command | Purpose |
|---|---|
| `python cli.py check` | Check Windows, Python dependencies and Bluetooth capability prerequisites. |
| `python cli.py on` | Start the AirKeys service in the background. |
| `python cli.py on --foreground` | Run the service in the current console. |
| `python cli.py off` | Request a graceful shutdown; verified termination is used if needed. |
| `python cli.py switch` | Toggle the service on or off. |
| `python cli.py restart` | Restart the service. |
| `python cli.py status` | Display service and connection status. |
| `python cli.py logs` | Display recent diagnostic logs. |
| `python cli.py shortcut <keys>` | Send a supported keyboard shortcut. |
| `python cli.py type <text>` | Send text through the keyboard input path. |
| `python cli.py type --clipboard` | Send plain-text clipboard contents. |

## Examples

```powershell
python cli.py check
python cli.py on
python cli.py status
python cli.py shortcut ctrl+c
python cli.py type "Hello from AirKeys"
python cli.py type --clipboard
python cli.py off
```

## Runtime behaviour

- The service runs in the background by default. Use `--foreground` for console diagnostics.
- `F12` pauses or resumes forwarding while the service is active.
- Runtime state and logs are written to the AirKeys runtime directory. Packaged mode uses `%LOCALAPPDATA%\AirKeys`; source mode uses the source directory.
- `Scroll Lock` requests service shutdown in the keyboard listener.

## Input limitations

HID sends key usages, not arbitrary Unicode text. The receiver's active keyboard layout determines the resulting characters. Unsupported and non-ASCII characters may be ignored. See [Architecture](ARCHITECTURE.md) for the keyboard/report flow.
