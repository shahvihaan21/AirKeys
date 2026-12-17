"""Regression tests for AirKeys cleanup after normal or partial startup."""
import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
import main


class TestServiceLifecycle(unittest.TestCase):
    def test_shutdown_releases_listener_blocker_ble_and_runtime_files(self):
        listener = Mock()
        blocker = Mock()
        service = Mock()
        service.ensure_keys_released = AsyncMock()
        service.stop = AsyncMock()

        with patch.object(main, "_keyboard_blocker", blocker), \
             patch.object(main, "_ble_service", service), \
             patch.object(main, "_remove_pid") as remove_pid, \
             patch.object(main, "_release_instance_mutex") as release_mutex, \
             patch.object(main.os.path, "exists", return_value=False), \
             patch.object(main._report_builder, "release_all") as release_reports:
            main._is_phone_only_enabled = True
            main._is_forwarding_enabled = True
            asyncio.run(main._shutdown_runtime(listener))

        listener.stop.assert_called_once()
        blocker.stop.assert_called_once()
        service.ensure_keys_released.assert_awaited_once_with(retries=3, delay=0.03)
        service.stop.assert_awaited_once()
        release_reports.assert_called_once()
        remove_pid.assert_called_once()
        release_mutex.assert_called_once()
        self.assertFalse(main._is_phone_only_enabled)
        self.assertFalse(main._is_forwarding_enabled)
        self.assertIsNone(main._keyboard_blocker)

    def test_shutdown_continues_when_listener_stop_fails(self):
        listener = Mock()
        listener.stop.side_effect = RuntimeError("listener already stopped")
        service = Mock()
        service.ensure_keys_released = AsyncMock()
        service.stop = AsyncMock()

        with patch.object(main, "_keyboard_blocker", None), \
             patch.object(main, "_ble_service", service), \
             patch.object(main, "_remove_pid"), \
             patch.object(main, "_release_instance_mutex"), \
             patch.object(main.os.path, "exists", return_value=False):
            asyncio.run(main._shutdown_runtime(listener))

        service.ensure_keys_released.assert_awaited_once()
        service.stop.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
