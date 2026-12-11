# Testing and hardware validation

## Automated tests

From `Source Code/`, run:

```powershell
python -m unittest discover -s tests -v
```

The current test modules cover:

| Test module | Focus |
|---|---|
| `test_hid_report.py` | HID report construction and key mappings |
| `test_cli.py` | CLI helper and lifecycle behaviour |
| `test_ble_hid_service.py` | BLE service lifecycle behaviour using test doubles/mocks |
| `test_bridge_device_manager.py` | Local bridge device-manager behaviour |
| `test_platform_profiles.py` | Android and iPhone profile definitions |

Automated tests are useful for regression detection. Mocked tests do not prove that a physical adapter can advertise, pair, subscribe, deliver input or reconnect successfully.

## Hardware validation checklist

Record the following for each test run:

- Windows edition, version and build.
- Bluetooth adapter model and driver version.
- Receiver model and OS version.
- Output from `python cli.py check`.
- AirKeys version/commit and whether it was source or packaged.

Then test:

1. BLE peripheral capability detection.
2. Receiver discovery and pairing.
3. GATT subscription and ordinary typing.
4. Letters, digits, punctuation and keyboard layouts.
5. Modifier combinations and shortcuts.
6. F12 pause/resume and release of held keys.
7. Multiple simultaneous subscribers, if relevant.
8. Disconnect and reconnect.
9. Graceful stop and recovery after an interrupted session.
10. Clipboard delivery separately from ordinary HID typing.

## Reporting a reproducible issue

Include the environment details above, the exact steps, expected behaviour, actual behaviour and relevant log excerpt. Remove personal information and never include passwords or sensitive clipboard contents.

## CI boundary

The Windows Actions workflow validates automated tests and packaging. A green workflow is not a certification of BLE compatibility across hardware. Record real-device results separately.
