"""iPhone receiver profile for the AirKeys Control Center."""

PLATFORM_NAME = "iPhone"

FEATURES = (
    {
        "id": "onscreen",
        "title": "On-screen keyboard",
        "description": "Return to the iPhone software keyboard while AirKeys is connected.",
        "button": "Keyboard help",
        "help_title": "On-screen keyboard · iPhone",
        "help_text": (
            "iOS controls the software keyboard when a Bluetooth keyboard is connected. "
            "Use the keyboard control offered by iOS when it is visible, or temporarily "
            "disconnect the external keyboard to return to the software keyboard.\n\n"
            "A standard Bluetooth HID keyboard cannot force the iPhone software keyboard "
            "to appear."
        ),
    },
    {
        "id": "clipboard",
        "title": "Clipboard",
        "description": "Send plain text from the Windows clipboard to the connected iPhone.",
        "button": "Send clipboard",
        "help_title": None,
        "help_text": None,
    },
    {
        "id": "voice",
        "title": "Voice input",
        "description": "Use Apple's Dictation from the iPhone software keyboard.",
        "button": "Dictation help",
        "help_title": "Voice input · iPhone",
        "help_text": (
            "On your iPhone, open Settings → General → Keyboard and enable Enable "
            "Dictation. Then show the software keyboard and tap its microphone button.\n\n"
            "AirKeys cannot remotely activate the iPhone microphone, Siri, or Dictation."
        ),
    },
    {
        "id": "emoji",
        "title": "Emoji keyboard",
        "description": "Switch to Emoji using the iPhone keyboard's own controls.",
        "button": "Emoji help",
        "help_title": "Emoji keyboard · iPhone",
        "help_text": (
            "Show the iPhone software keyboard, then tap the Emoji key or the Globe "
            "key to switch keyboards. The exact key depends on the keyboards enabled "
            "in iOS.\n\n"
            "AirKeys does not send an unverified shortcut to open the emoji panel."
        ),
    },
)
