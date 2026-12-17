"""HTTP integration and local-origin security tests for the Control Center bridge."""
import re
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPO_ROOT / "Frontend"
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))
import bridge


class FakeAPI:
    def __init__(self):
        self.start_service = Mock(return_value={"ok": True, "message": "started"})
        self.stop_service = Mock(return_value={"ok": True, "message": "stopped"})
        self.send_clipboard = Mock(return_value={"ok": True, "message": "queued"})
        self.enable_phone_only_mode = Mock(return_value={"ok": True})
        self.disable_phone_only_mode = Mock(return_value={"ok": True})
        self.rename_device = Mock(return_value={"ok": True, "message": "renamed"})
        self.get_profiles = Mock(return_value={"Android": [], "iPhone": []})
        self.get_status = Mock(return_value={"running": False})
        self.get_devices = Mock(return_value={"devices": [], "connected_count": 0})
        self.get_logs = Mock(return_value="log output")
        self.check_environment = Mock(return_value={"ok": True, "problems": []})


class TestControlCenterHTTPIntegration(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ui_dir = Path(self.temp_dir.name)
        (self.ui_dir / "index.html").write_text("<h1>AirKeys</h1>", encoding="utf-8")
        self.api = FakeAPI()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), bridge._make_handler(self.api, self.ui_dir))
        self.port = self.server.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def request(self, method, path, *, origin=None, host=None, body=None, extra_headers=None):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = dict(extra_headers or {})
        if host:
            headers["Host"] = host
        if origin:
            headers["Origin"] = origin
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        status = response.status
        connection.close()
        return status, payload

    def test_serves_control_center_html(self):
        status, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"AirKeys", body)

    def test_every_frontend_api_call_has_a_working_bridge_route(self):
        source = (FRONTEND_DIR / "ui" / "app.js").read_text(encoding="utf-8")
        methods = set(re.findall(r'api\("([a-z_]+)"', source))
        post_methods = {
            "start_service", "stop_service", "send_clipboard",
            "enable_phone_only_mode", "disable_phone_only_mode", "rename_device",
        }
        self.assertTrue(methods)
        for method in sorted(methods):
            with self.subTest(method=method):
                body = '{"device_id":"test","alias":"Test"}' if method == "rename_device" else None
                status, _ = self.request(
                    "POST" if method in post_methods else "GET",
                    "/api/" + method,
                    origin=self.origin if method in post_methods else None,
                    body=body,
                )
                self.assertEqual(status, 200)

    def test_cross_origin_post_is_rejected_before_api_call(self):
        status, body = self.request("POST", "/api/start_service", origin="https://attacker.example")
        self.assertEqual(status, 403)
        self.assertIn(b"Blocked request", body)
        self.api.start_service.assert_not_called()

    def test_post_without_origin_is_rejected(self):
        status, _ = self.request("POST", "/api/start_service")
        self.assertEqual(status, 403)
        self.api.start_service.assert_not_called()

    def test_untrusted_host_is_rejected(self):
        status, _ = self.request("GET", "/", host=f"attacker.example:{self.port}")
        self.assertEqual(status, 403)

    def test_cross_site_fetch_metadata_is_rejected(self):
        status, _ = self.request(
            "POST", "/api/start_service", origin=self.origin,
            extra_headers={"Sec-Fetch-Site": "cross-site"},
        )
        self.assertEqual(status, 403)
        self.api.start_service.assert_not_called()

    def test_server_refuses_non_loopback_binding(self):
        with self.assertRaises(ValueError):
            bridge.create_server(host="0.0.0.0", port=0, ui_dir=self.ui_dir)


if __name__ == "__main__":
    unittest.main()
