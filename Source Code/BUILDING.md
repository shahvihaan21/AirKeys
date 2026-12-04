# Building and releasing AirKeys for Windows

## For end users

The recommended installation path is the GitHub Release installer:

1. Open the [AirKeys Releases page](https://github.com/shahvihaan21/AirKeys/releases/latest).
2. Download `AirKeys-Setup-x64.exe`.
3. Run the installer. Python is not required.
4. Run the Bluetooth compatibility check when prompted.
5. Launch **Start AirKeys** from the Start Menu. The desktop Control Center opens with service controls, live connection status, text/clipboard/shortcut tools, an emoji picker, platform-specific phone guidance, and recent logs. Pair the receiving device from its Bluetooth settings.

The portable ZIP is an alternative for users who do not want an installer. Extract the complete ZIP and keep all files together. The primary **Start AirKeys.bat** launcher opens the Control Center. You can also use **Start AirKeys Control Center.bat**; both launch the same interface.

## Local build

Requirements: Windows 10/11 x64, Python 3.10 or newer with the Python Launcher (`py`), internet access for first-time dependency installation, and Inno Setup 6 for the installer (optional for a portable ZIP only).

From the repository root, run:

    & ".\Source Code\build.ps1"

To build only the portable ZIP without Inno Setup:

    & ".\Source Code\build.ps1" -SkipInstaller

The local script creates a dedicated `.venv-build`, installs runtime and build dependencies, runs unit tests, creates the CLI and windowed Control Center PyInstaller one-folder bundles, smoke-tests the CLI executable, and stages both applications under `artifacts/`. The shared GUI implementation lives in `app/gui.py`; platform-specific menus and guidance live in `app/platforms/android.py` and `app/platforms/ios.py`. The root `gui.py` remains a small stable entry point for PyInstaller and existing launch paths. The Control Center is packaged separately under `ControlCenter/`.

## CI and semi-automatic release process

The GitHub Actions workflow now separates continuous validation from public releases.

### Every push to main

1. Checks out the full Git history and version tags.
2. Installs dependencies and runs the unit tests.
3. Builds the standalone application, installer, and SHA-256 checksums.
4. Calculates a **suggested next version** from commit messages since the latest stable tag.
5. Uploads the Windows build and `VERSION-SUGGESTION.txt` as a 14-day Actions artifact.
6. Does **not** create or publish a GitHub Release.

Version suggestion rules:

- `BREAKING CHANGE:` in a commit body, or a breaking-change subject such as `feat!:`, increments the major version.
- `feat:` or `feat(scope):` increments the minor version.
- Other commits (including fixes, maintenance, documentation, and unclassified messages) increment the patch version.

Use Conventional Commit prefixes when possible. For example: `fix: prevent stale HID state`, `feat: add reconnect control`, or `feat!: change configuration format`. When a push contains multiple commits, the highest applicable bump wins. Unclassified commits default to a patch bump.

### Approve and prepare a release

1. Open the successful [Windows build workflow](https://github.com/shahvihaan21/AirKeys/actions/workflows/windows-build.yml) run for your push to `main`.
2. Read the suggested version in the run summary or download `VERSION-SUGGESTION.txt` from its artifacts.
3. Confirm the tests and Windows packaging completed successfully. Test the installer on a clean Windows x64 machine and perform the required Bluetooth hardware checks.
4. Open **Actions → Windows build and release → Run workflow**. Select the `main` branch and enter the version you approve (for example, `1.1.0`).
5. The workflow validates that the version is a plain `MAJOR.MINOR.PATCH` value and that the corresponding `vX.Y.Z` tag does not already exist. It then rebuilds and tests that exact version.
6. If the build succeeds, GitHub creates a **draft release** with the installer, portable ZIP, checksums, and generated release notes.
7. Review the draft release and publish it manually when ready.

The workflow creates a version tag only as part of creating the draft release. Publishing the draft is your final approval. The workflow no longer publishes releases automatically from pushed tags, so pushing a tag by itself will not trigger a public release.

Existing tags and releases are never intentionally overwritten. If a version already exists, choose the next unused version. Keep the existing `v1.0.0` release intact.

### Version bump examples

Assuming the latest stable release is `v1.0.0`:

| Commit type | Suggested version |
|---|---:|
| `fix: resolve reconnect issue` | `1.0.1` |
| `feat: add device status panel` | `1.1.0` |
| `feat!: replace pairing protocol` | `2.0.0` |

The version suggestion is based on commit messages, not an AI assessment of the code diff. Use clear commit messages; review the suggestion rather than treating it as infallible.

## Important limitations

- This build targets Windows x64 only. ARM64 is not claimed or tested.
- AirKeys still requires a Bluetooth adapter/driver that supports the BLE peripheral role and a receiving host that supports BLE HID keyboards.
- The installer does not install drivers, certificates, Windows SDK components, or elevate privileges by default.
- The installer is currently unsigned. Windows SmartScreen may show an unknown-publisher warning until a trusted code-signing certificate is configured.
- SHA-256 checksums detect file changes only when the checksum itself is obtained from a trusted release; they do not establish publisher identity.
- The packaged EXE smoke test checks CLI startup/help only. Physical BLE advertising, pairing, GATT subscription, input delivery, reconnect, and shutdown must still be tested on real hardware.
