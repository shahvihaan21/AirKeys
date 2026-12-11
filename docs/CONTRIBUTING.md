# Contributing to AirKeys

Thanks for considering a contribution. AirKeys is an experimental Windows BLE HID project; small, well-scoped changes with reproducible validation are more useful than broad refactors.

## Development setup

1. Use Windows 10 (version 1703 or later) or Windows 11.
2. Install Python 3.10+ and a Bluetooth adapter/driver that supports the BLE peripheral role.
3. Clone the repository.
4. Run `Start AirKeys Control Center.bat` from the repository root, or follow the manual setup in [BUILDING.md](../Source%20Code/BUILDING.md).
5. Run the tests from `Source Code/`:

```powershell
python -m unittest discover -s tests -v
```

## Where changes belong

- Frontend presentation: `Frontend/ui/`.
- Local HTTP/API integration: `Frontend/bridge.py`.
- Service lifecycle and CLI: `Source Code/cli.py`.
- BLE/HID runtime: `Source Code/src/`.
- Platform-specific feature guidance: `Source Code/app/platforms/`.
- Automated regression tests: `Source Code/tests/`.
- Installer definition: `Installer/AirKeys.iss`.
- Build and release automation: `Source Code/build.ps1` and `.github/workflows/windows-build.yml`.

Read [Architecture](ARCHITECTURE.md) before changing cross-layer behaviour. Preserve the existing folder layout unless a change has a concrete technical reason and updates all imports, packaging rules and documentation.

## Pull request expectations

- Explain the problem and intended behaviour.
- Keep changes focused and avoid unrelated formatting churn.
- Add or update tests for behavioural changes.
- Run the full test suite.
- For Bluetooth changes, include real-device validation details where possible.
- Update documentation when commands, architecture or user-visible limitations change.
- Never include logs containing sensitive clipboard or keyboard content.

## Release discipline

Version tags trigger the release workflow. Do not create a release tag until tests and Windows packaging are expected to pass. A successful build is not evidence of physical-device interoperability; document hardware validation separately.
