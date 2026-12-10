"""Tests for the Control Center's live multi-device API."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPO_ROOT / "Frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

import bridge


class TestDeviceManagerAPI(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = Path(self.temp_dir.name) / "devices.json"
        self.api = bridge.AirKeysAPI()
        self.pid_patch = patch.object(bridge.cli, "get_current_pid", return_value=4321)
        self.state_patch = patch.object(
            bridge.cli,
            "get_runtime_state",
            return_value={
                "pid": 4321,
                "connected": True,
                "devices": [
                    {"id": "ble-phone-a", "name": "", "connected": True},
                    {"id": "ble-phone-b", "name": "Tablet", "connected": True},
                ],
            },
        )
        self.store_patch = patch.object(bridge, "_DEVICE_STORE", self.store)
        self.pid_patch.start()
        self.state_patch.start()
        self.store_patch.start()

    def tearDown(self):
        self.store_patch.stop()
        self.state_patch.stop()
        self.pid_patch.stop()
        self.temp_dir.cleanup()

    def test_lists_all_live_devices(self):
        result = self.api.get_devices()
        self.assertEqual(result["connected_count"], 2)
        self.assertEqual({item["id"] for item in result["devices"]}, {"ble-phone-a", "ble-phone-b"})

    def test_renames_device_and_persists_alias(self):
        result = self.api.rename_device("ble-phone-a", "VPhone")
        self.assertTrue(result["ok"])
        devices = self.api.get_devices()["devices"]
        alias = next(item["alias"] for item in devices if item["id"] == "ble-phone-a")
        self.assertEqual(alias, "VPhone")

    def test_rejects_rename_for_disconnected_device(self):
        result = self.api.rename_device("not-connected", "Ghost")
        self.assertFalse(result["ok"])

    def test_rejects_empty_or_oversized_alias(self):
        self.assertFalse(self.api.rename_device("ble-phone-a", "")["ok"])
        self.assertFalse(self.api.rename_device("ble-phone-a", "x" * 33)["ok"])


if __name__ == "__main__":
    unittest.main()
