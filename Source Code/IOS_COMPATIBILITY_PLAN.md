# iOS Compatibility & Productivity Plan

**Status:** Control Center implementation added on a feature branch; Windows packaging and physical-device validation are pending.  
**Scope:** Windows AirKeys sender experience when the receiving host is an iPhone or iPad.  
**Principle:** Preserve the existing Android experience. Do not advertise Android keyboard-menu features as available on iOS unless they are verified on a real iPhone.

## 1. Problem statement

Basic Bluetooth HID typing has been tested successfully with an iPhone receiver. The iPhone experience is nevertheless less convenient than Android because the Android keyboard environment exposes a productivity menu with items such as:

- Settings
- Keyboard shortcuts
- Clipboard
- Translate
- Emoji keyboard
- On-screen keyboard
- Voice input
- Symbols keyboard
- Toolbar orientation

That menu belongs to the Android keyboard/IME. It is not part of the Bluetooth HID keyboard standard and cannot be recreated on iOS by changing the Windows BLE service alone.

## 2. Product direction

Add a distinct **iOS Compatibility Profile** to AirKeys. The profile should explain which actions are available, provide verified iOS-compatible shortcuts, and avoid sending unsupported key combinations.

The control surface belongs on the Windows sender because AirKeys runs on Windows. It must not imply that AirKeys can open arbitrary iPhone settings, read the iPhone clipboard, or launch Apple's keyboard UI remotely.

Android behaviour must remain unchanged.

## 3. Feature feasibility

| Android menu item | iOS approach | Initial status |
|---|---|---|
| Settings | Show concise instructions for relevant iOS Settings pages; do not claim remote navigation | Guidance only |
| Keyboard shortcuts | Offer a small, tested set of iOS-supported external-keyboard shortcuts | Validate first |
| Clipboard | Explain iOS clipboard restrictions; do not promise clipboard-panel invocation or remote clipboard read | Not equivalent |
| Translate | Provide guidance to use iOS Translate or the active app; investigate app-assisted workflow separately | Guidance only |
| Emoji keyboard | Document the supported iOS keyboard-switching shortcut for the tested iOS version and keyboard configuration | Validate first |
| On-screen keyboard | Explain how iOS exposes/controls its software keyboard with an external keyboard; do not promise a universal HID trigger | Guidance only |
| Voice input | Document tested dictation activation path/shortcut, if available for the tested configuration | Validate first |
| Symbols keyboard | Use iOS keyboard layout/switching behaviour; do not implement a fake symbol panel | Guidance only |
| Toolbar orientation | Not applicable to a standard external keyboard; omit | Not planned |

**Important:** iOS behaviour can vary by iOS version, keyboard language, accessibility settings, and active app. Every shortcut must be tested on a physical iPhone before being presented as supported.

## 4. Proposed user experience

Add an explicit receiver profile selector to the Windows-side AirKeys control surface:

- **Automatic / Generic HID** — current default; no assumptions about the receiver OS.
- **Android** — preserve current behaviour and existing shortcuts.
- **iOS** — enable only verified iOS-compatible shortcuts and show iOS-specific help.

The desktop Control Center now asks the user to choose Android or iPhone at launch. Both profiles expose the same four entries, in the same order:

1. **On-screen keyboard** — iOS-specific guidance; no unsupported remote trigger.
2. **Clipboard** — send plain text from the Windows clipboard to the iPhone (one-way only).
3. **Voice input** — explain iPhone Dictation setup; no remote microphone activation.
4. **Emoji keyboard** — explain the iPhone keyboard switch; no shortcut is sent until it is physically verified.

The selected profile controls the descriptions and platform-specific guidance. Clipboard sending uses the shared Windows-to-device text IPC for both profiles. The selected profile is user-chosen; it is not inferred from the Bluetooth connection.

## 5. Technical boundaries

- Keep the BLE HID-over-GATT service standards-based.
- Do not add a custom iOS Bluetooth app as a prerequisite for basic typing.
- Do not assume an HID keyboard can read or write the iPhone clipboard.
- Do not assume Android IME commands map to iOS system actions.
- Avoid injecting long or synthetic shortcut sequences. Send only direct, user-initiated, tested key combinations.
- Keep platform-specific shortcut definitions separate from generic HID key mapping.
- Never infer the receiver OS from a Bluetooth device name. Let the user choose the profile unless reliable identification is available.

## 6. Implementation phases

### Phase 0 — Verify the baseline

- Record iPhone model and exact iOS version used for testing.
- Record Windows version, Bluetooth adapter, and driver.
- Verify pairing, reconnect, ordinary typing, modifiers, and key release.
- Test the candidate iOS shortcuts manually with a physical iPhone and external keyboard.
- Maintain a table of tested shortcuts, expected result, observed result, and iOS version.

**Exit condition:** a reproducible iOS compatibility matrix exists. No shortcut is marked supported based only on documentation or assumption.

### Phase 1 — Separate platform profiles

- Introduce a small platform-profile/configuration layer.
- Keep the current Android/default shortcut mappings unchanged.
- Add an iOS profile with only verified shortcuts.
- Add unit tests for profile selection and shortcut mapping.

**Exit condition:** Android tests remain unchanged and iOS mappings are independently testable.

### Phase 2 — Add the iOS control experience

- Add the lightweight Tkinter Control Center with a startup Android/iPhone selector.
- Keep the four menu entries consistent across both platform profiles.
- Isolate Android and iOS copy, descriptions, and guidance in separate modules under `app/platforms/`.
- Connect Clipboard in both profiles to the existing Windows-to-device text IPC.
- Keep on-screen keyboard, voice input, and emoji keyboard actions as honest platform-specific guidance until verified HID actions are available.

**Exit condition:** an iPhone user can understand connection state and available controls without consulting Android instructions.

### Phase 3 — Real-device validation

- Test at least one current iPhone/iOS combination and, where possible, a second iOS version.
- Test common apps (Notes, Safari search, and a messaging text field).
- Verify typing, modifiers, tested shortcuts, pause/resume, disconnect/reconnect, and key release.
- Record known limitations in the README.

**Exit condition:** release notes accurately describe tested iOS support and remaining restrictions.

## 7. Acceptance criteria

- Existing Android behaviour is not regressed.
- iOS mode is opt-in and clearly labelled.
- No unsupported iOS feature is represented as working.
- Every exposed shortcut has a physical-device test result and an iOS version noted.
- Connection and forwarding state are understandable.
- Basic BLE typing continues to work without installing a companion iOS app.

## 8. Out of scope for the first iteration

- Building an iOS companion app.
- Reading or synchronising the iPhone clipboard.
- Remotely opening arbitrary iOS Settings pages.
- Recreating the Android IME menu pixel-for-pixel.
- Mouse, media, or arbitrary Unicode input unless separately designed and validated.

## 9. Immediate next actions

1. Capture the exact iPhone model and iOS version used in the successful test.
2. Build a manual shortcut test matrix before writing platform-specific code.
3. Identify which missing Android menu actions have genuine iOS equivalents.
4. Implement the profile/configuration layer only after the test matrix is complete.

This plan is intentionally conservative: a smaller set of dependable iOS controls is better than a large menu of buttons that cannot work on Apple's platform.
