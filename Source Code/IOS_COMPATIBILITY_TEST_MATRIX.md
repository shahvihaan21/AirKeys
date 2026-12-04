# iOS Compatibility Test Matrix

**Status:** Phase 0 — prepared for physical-device testing  
**Purpose:** Record real iPhone behaviour before adding iOS-specific shortcut mappings or UI.  
**Rule:** Nothing in this document is a supported feature until it has been tested on a physical iPhone and the result recorded.

## Test environment

| Item | Value |
|---|---|
| iPhone model | iPhone 13 |
| iOS version/build | Not recorded yet |
| Windows version/build | Not recorded yet |
| Bluetooth adapter | Not recorded yet |
| Bluetooth driver version | Not recorded yet |
| AirKeys version/commit | Not recorded yet |
| Receiver keyboard language/layout | Not recorded yet |
| Test date | Not recorded yet |

## Baseline connection and typing

| Test | Procedure | Expected observation | Result | Notes |
|---|---|---|---|---|
| Pairing | Pair AirKeys from iPhone Bluetooth settings | iPhone recognises a Bluetooth keyboard | Pass (user-reported) | iPhone 13 connected successfully; iOS version/build not recorded. |
| Reconnect | Disconnect/reconnect after pairing | AirKeys returns to a usable state | Pending | |
| Ordinary typing | Type letters, numbers, punctuation in Notes | Supported keys appear correctly | Pass (basic typing) | User confirmed basic typing on iPhone 13; detailed key/app coverage remains unrecorded. |
| Modifier keys | Test Shift, Control, Alt and GUI/Command individually | Behaviour is recorded without assuming desktop semantics | Pending | |
| Key release | Press and release keys, then disconnect | No key remains logically held | Pending | |
| Pause/resume | Toggle AirKeys forwarding with F12 | Forwarding stops and resumes predictably | Pending | |
| App coverage | Repeat basic typing in Notes, Safari search and a messaging text field | Differences between apps are recorded | Pending | |

## Candidate shortcut tests

These are **test candidates, not promised features**. Test each with the iPhone's active keyboard configuration. Record the exact action and result; do not add an item to the product UI until it passes.

| Candidate | HID combination to test | Test location | Result | iOS version / notes |
|---|---|---|---|---|
| Select all | GUI/Command + A | Notes text field | Not tested | |
| Copy | GUI/Command + C | Selected text in Notes | Not tested | |
| Paste | GUI/Command + V | Notes text field | Not tested | |
| Cut | GUI/Command + X | Selected text in Notes | Not tested | |
| Undo | GUI/Command + Z | Notes text field | Not tested | |
| Find/search | GUI/Command + F | Notes and Safari | Not tested | |
| Keyboard switching / emoji | Test only the shortcut exposed by the tested iOS configuration | Text field | Not tested | |
| Dictation | Test documented iOS external-keyboard/dictation path for this exact configuration | Text field | Not tested | |
| Software keyboard visibility | Test iOS behaviour when an external keyboard is connected | Text field | Not tested | |

## Android regression checks

After any profile or mapping change, repeat these checks on the Android receiver used for the existing baseline.

| Test | Result | Notes |
|---|---|---|
| Pair and connect | Pending | |
| Ordinary typing | Pending | |
| Existing Ctrl-based shortcuts | Pending | |
| Text forwarding | Pending | |
| Pause/resume | Pending | |
| Disconnect/reconnect | Pending | |

## Recording rules

For every test, record:

1. Exact iPhone model and iOS version.
2. Active keyboard language/layout and relevant accessibility settings.
3. The exact key combination sent by AirKeys.
4. The app and text-field context.
5. Expected result and observed result.
6. Whether the result was repeatable after disconnect/reconnect.

Use these result labels:

- **Pass** — works repeatedly as expected.
- **Partial** — works only in a particular app, setting, or context.
- **Fail** — does not produce the expected result.
- **Not applicable** — iOS does not expose an equivalent action for this setup.
- **Not tested** — no physical-device result yet.

## Phase 0 exit criteria

- [ ] Device and OS details are recorded.
- [ ] Baseline pairing, typing, modifier, release, pause/resume and reconnect tests are recorded.
- [ ] Candidate shortcuts have observed results (including failures).
- [ ] Android regression baseline is recorded.
- [ ] Only verified shortcuts are approved for the iOS profile.

**Do not implement assumed shortcut support.** Once this matrix is filled, Phase 1 can add a separate profile/configuration layer with unit tests while leaving Android defaults unchanged.
