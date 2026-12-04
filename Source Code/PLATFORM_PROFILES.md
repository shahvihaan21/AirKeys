# AirKeys platform profiles

The Control Center asks which receiver is being used each time it opens. The selected
profile controls the four-item functionality menu.

## Shared menu

1. On-screen keyboard
2. Clipboard
3. Voice input
4. Emoji keyboard

Both profiles expose the same four entries in the same order. The action behind each
entry is platform-specific. Clipboard sends plain text from the Windows clipboard to
the receiver by typing it through the active BLE HID connection; it is one-way and
does not read the phone clipboard.

## Code ownership

- `app/platforms/android.py` — Android descriptions and Android-specific guidance.
- `app/platforms/ios.py` — iPhone descriptions and iOS-specific guidance.
- `app/gui.py` — shared desktop UI, platform chooser, status, and common clipboard
  transport.
- `gui.py` — stable PyInstaller/source entry point. Keep this shim at the existing
  path because build scripts and launchers depend on it.
- `cli.py` and `src/` — existing BLE service, keyboard capture, IPC, and CLI. These
  remain platform-neutral and are not moved by this UI refactor.

## Capability boundary

The four menu entries are feature parity at the interface level, not a promise that
Android and iOS expose identical system APIs. Generic BLE HID cannot force either
phone to display its software keyboard, start dictation, or open an emoji panel on
every device. Those entries therefore provide OS-specific instructions. Clipboard
sending is functional for both platforms, subject to the phone's active keyboard
layout and the existing HID text-mapping limitations.

Do not add a direct system shortcut until it has been tested on a physical device
and the exact OS version has been recorded.
