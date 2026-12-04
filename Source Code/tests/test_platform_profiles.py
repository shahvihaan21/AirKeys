"""Contract tests for Android/iPhone Control Center parity."""

import unittest

from app.platforms import android, ios
from app.gui import PROFILES


class TestPlatformProfiles(unittest.TestCase):
    def test_both_profiles_expose_the_same_four_features_in_order(self):
        expected = ("onscreen", "clipboard", "voice", "emoji")
        self.assertEqual(tuple(item["id"] for item in android.FEATURES), expected)
        self.assertEqual(tuple(item["id"] for item in ios.FEATURES), expected)

    def test_both_profiles_have_complete_feature_descriptions(self):
        for profile in (android, ios):
            with self.subTest(platform=profile.PLATFORM_NAME):
                self.assertEqual(len(profile.FEATURES), 4)
                for feature in profile.FEATURES:
                    self.assertTrue(feature["title"])
                    self.assertTrue(feature["description"])
                    self.assertTrue(feature["button"])
                    if feature["id"] == "clipboard":
                        self.assertIsNone(feature["help_text"])
                    else:
                        self.assertTrue(feature["help_title"])
                        self.assertTrue(feature["help_text"])

    def test_gui_registers_both_platform_profiles(self):
        self.assertEqual(set(PROFILES), {"Android", "iPhone"})
        self.assertIs(PROFILES["Android"], android)
        self.assertIs(PROFILES["iPhone"], ios)

    def test_clipboard_is_the_only_shared_transfer_action(self):
        self.assertEqual(android.FEATURES[1]["id"], "clipboard")
        self.assertEqual(ios.FEATURES[1]["id"], "clipboard")


if __name__ == "__main__":
    unittest.main()
