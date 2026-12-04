"""Android receiver profile for the AirKeys Control Center."""

PLATFORM_NAME = "Android"

FEATURES = (
    {
        "id": "onscreen",
        "title": "On-screen keyboard",
        "description": "Show the Android software keyboard while AirKeys is connected.",
        "button": "Keyboard help",
        "help_title": "On-screen keyboard · Android",
        "help_text": (
            "Android controls whether its software keyboard appears while a physical "
            "Bluetooth keyboard is connected.\n\n"
            "Open Android Settings and search for “Physical keyboard” or “Show virtual "
            "keyboard”. Enable the option if your device provides it. The exact menu "
            "name and location vary by manufacturer.\n\n"
            "AirKeys cannot force Android to open its software keyboard through a "
            "generic Bluetooth HID command."
        ),
    },
    {
        "id": "clipboard",
        "title": "Clipboard",
        "description": "Send plain text from the Windows clipboard to the connected Android device.",
        "button": "Send clipboard",
        "help_title": None,
        "help_text": None,
    },
    {
        "id": "voice",
        "title": "Voice input",
        "description": "Use your Android keyboard's microphone for speech-to-text.",
        "button": "Voice input help",
        "help_title": "Voice input · Android",
        "help_text": (
            "Open your software keyboard and tap the microphone in Gboard (or your "
            "keyboard app). If it is missing, check the keyboard's voice-typing setting "
            "and Android microphone permission.\n\n"
            "AirKeys cannot remotely open the microphone or start dictation."
        ),
    },
    {
        "id": "emoji",
        "title": "Emoji keyboard",
        "description": "Switch to the emoji panel using your Android keyboard.",
        "button": "Emoji help",
        "help_title": "Emoji keyboard · Android",
        "help_text": (
            "Open the software keyboard and tap its Emoji key. In Gboard, the key may "
            "also be available by long-pressing the comma or Enter key, depending on "
            "your layout and settings.\n\n"
            "There is no universal Bluetooth HID shortcut for opening the emoji panel "
            "on every Android keyboard."
        ),
    },
)
