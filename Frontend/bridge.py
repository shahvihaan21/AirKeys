#!/usr/bin/env python3
"""Local HTTP server and API bridge for the AirKeys HTML/CSS/JS Control Center."""
from __future__ import annotations

import argparse
import contextlib
import io
import ipaddress
import json
import mimetypes
import os
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

# Source Code contains the existing BLE/CLI backend; keep it separate from UI.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SOURCE_DIR = _REPO_ROOT / "Source Code"
if str(_SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(_SOURCE_DIR))

import cli
from app.platforms import android, ios

PROFILES = {"Android": android, "iPhone": ios}
_DEVICE_STORE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AirKeys" / "devices.json"
_DEVICE_STORE_LOCK = threading.RLock()
_LEGACY_DEVICE_ALIASES = {
    "bluetoothle#bluetoothle28:0c:50:dd:43:38-73:2a:8c:f9:49:c1": "VPhone",
}
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


class AirKeysAPI:
    """Thread-safe backend operations exposed to the Control Center UI."""

    def __init__(self):
        self._operation_lock = threading.Lock()

    def get_profiles(self):
        return {name: [dict(item) for item in profile.FEATURES] for name, profile in PROFILES.items()}

    def _load_device_aliases(self):
        with _DEVICE_STORE_LOCK:
            try:
                data = json.loads(_DEVICE_STORE.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    data = {}
            except (OSError, ValueError):
                data = {}
            return {**_LEGACY_DEVICE_ALIASES, **data}

    def _save_device_aliases(self, aliases):
        with _DEVICE_STORE_LOCK:
            _DEVICE_STORE.parent.mkdir(parents=True, exist_ok=True)
            temporary = _DEVICE_STORE.with_suffix(".tmp")
            temporary.write_text(json.dumps(aliases, indent=2), encoding="utf-8")
            temporary.replace(_DEVICE_STORE)

    def get_devices(self):
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if state and state.get("pid") not in (None, pid):
            state = None
        aliases = self._load_device_aliases()
        devices = []
        for device in (state or {}).get("devices", []):
            device_id = str(device.get("id") or "")
            if not device_id:
                continue
            devices.append({
                "id": device_id,
                "name": str(device.get("name") or ""),
                "alias": str(aliases.get(device_id) or device.get("name") or "Connected device"),
                "connected": True,
            })
        return {"devices": devices, "connected_count": len(devices)}

    def rename_device(self, device_id, alias):
        device_id = str(device_id or "").strip()
        alias = str(alias or "").strip()
        if not device_id or len(device_id) > 512:
            return {"ok": False, "message": "Invalid Bluetooth device identifier."}
        if not alias or len(alias) > 32:
            return {"ok": False, "message": "Device alias must contain 1–32 characters."}
        active_ids = {item["id"] for item in self.get_devices()["devices"]}
        if device_id not in active_ids:
            return {"ok": False, "message": "That device is no longer connected. Refresh the device list."}
        aliases = self._load_device_aliases()
        aliases[device_id] = alias
        try:
            self._save_device_aliases(aliases)
        except OSError as exc:
            return {"ok": False, "message": f"Could not save device alias: {exc}"}
        return {"ok": True, "message": f"Device renamed to {alias}."}

    def get_status(self):
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if state and state.get("pid") not in (None, pid):
            state = None
        devices = self.get_devices()["devices"]
        connected = bool(state and state.get("connected"))
        return {
            "running": bool(pid),
            "connected": connected,
            "pid": pid,
            "subscriber": (state or {}).get("subscriber_id"),
            "devices": devices,
            "device_count": len(devices),
            "forwarding": (state or {}).get("forwarding_enabled", True),
            "phone_only_enabled": (state or {}).get("phone_only_enabled", False),
            "phone_only_supported": (state or {}).get("phone_only_supported", False),
            "reports_sent": (state or {}).get("reports_sent", 0),
            "reports_failed": (state or {}).get("reports_failed", 0),
        }

    def _run_operation(self, function, success_text, failure_text):
        if not self._operation_lock.acquire(blocking=False):
            return {"ok": False, "message": "Another AirKeys operation is already running."}
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                code = function()
            message = output.getvalue().strip()
            return {"ok": code == 0, "message": message or (success_text if code == 0 else failure_text)}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}
        finally:
            self._operation_lock.release()

    def start_service(self):
        return self._run_operation(cli.cmd_on, "AirKeys started.", "AirKeys could not start.")

    def stop_service(self):
        return self._run_operation(cli.cmd_off, "AirKeys stopped.", "AirKeys could not stop.")

    def enable_phone_only_mode(self):
        return cli.queue_phone_only_mode(True)

    def disable_phone_only_mode(self):
        # Disabling is always safe; if the service is already stopped, Windows
        # has already released its process-owned keyboard hook.
        return cli.queue_phone_only_mode(False)

    def send_clipboard(self):
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if not pid:
            return {"ok": False, "message": "Start AirKeys before sending clipboard text."}
        if not state or not state.get("connected"):
            return {"ok": False, "message": "No phone is connected. Pair your receiver over Bluetooth first."}
        clipboard_text = cli.get_clipboard_text()
        if not clipboard_text:
            return {"ok": False, "message": "The Windows clipboard does not contain plain text."}
        ok, message = cli.send_text_ipc(clipboard_text)
        return {
            "ok": ok,
            "message": message if not ok else f"Clipboard text queued ({len(clipboard_text)} characters).",
        }

    def get_logs(self):
        try:
            with open(cli.LOG_FILE, "r", encoding="utf-8", errors="replace") as handle:
                return "".join(handle.readlines()[-250:])
        except OSError:
            return "No AirKeys log file found yet. Start the service to create one."

    def check_environment(self):
        problems = cli.environment_problems()
        return {"ok": not problems, "problems": problems}


def _make_handler(api: AirKeysAPI, ui_dir: Path):
    """Create a request handler serving Frontend/ui static assets and JSON API routes."""
    ui_root = ui_dir.resolve()
    get_routes = {
        "/api/get_profiles": api.get_profiles,
        "/api/get_status": api.get_status,
        "/api/get_devices": api.get_devices,
        "/api/get_logs": api.get_logs,
        "/api/check_environment": api.check_environment,
    }
    post_routes = {
        "/api/start_service": api.start_service,
        "/api/stop_service": api.stop_service,
        "/api/send_clipboard": api.send_clipboard,
        "/api/enable_phone_only_mode": api.enable_phone_only_mode,
        "/api/disable_phone_only_mode": api.disable_phone_only_mode,
    }

    class ControlCenterHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _is_loopback_name(self, hostname):
            if not hostname:
                return False
            if hostname.lower() == "localhost":
                return True
            try:
                return ipaddress.ip_address(hostname).is_loopback
            except ValueError:
                return False

        def _is_local_request(self, require_origin=False):
            host_header = self.headers.get("Host", "")
            try:
                host = urlparse("//" + host_header)
                if not self._is_loopback_name(host.hostname) or host.port != self.server.server_address[1]:
                    return False
            except ValueError:
                return False
            if require_origin:
                origin_header = self.headers.get("Origin", "")
                if not origin_header:
                    return False
                origin = urlparse(origin_header)
                if (origin.scheme != "http" or origin.netloc.lower() != host_header.lower()
                    or not self._is_loopback_name(origin.hostname)
                    or origin.port != self.server.server_address[1]
                    or self.headers.get("Sec-Fetch-Site", "").lower() == "cross-site"):
                    return False
            return True

        def _send_json(self, payload, status=HTTPStatus.OK):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _handle_api(self, routes):
            handler = routes.get(urlparse(self.path).path)
            if handler is None:
                self._send_json({"ok": False, "message": "Unknown API endpoint."}, HTTPStatus.NOT_FOUND)
                return
            try:
                self._send_json(handler())
            except Exception as exc:
                self._send_json({"ok": False, "message": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

        def do_GET(self):
            if not self._is_local_request():
                self._send_json({"ok": False, "message": "AirKeys accepts requests only from its local Control Center."}, HTTPStatus.FORBIDDEN)
                return
            path = urlparse(self.path).path
            if path.startswith("/api/"):
                self._handle_api(get_routes)
                return

            rel = "index.html" if path in ("", "/") else unquote(path.lstrip("/"))
            target = (ui_root / rel).resolve()
            if not target.is_relative_to(ui_root) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return

            content_type, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{content_type or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            if not self._is_local_request(require_origin=True):
                self._send_json({"ok": False, "message": "Blocked request: use the local AirKeys Control Center."}, HTTPStatus.FORBIDDEN)
                return
            path = urlparse(self.path).path
            if path == "/api/rename_device":
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if length < 0 or length > 8192:
                        self._send_json({"ok": False, "message": "Request body is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                        return
                    payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                    result = api.rename_device(payload.get("device_id"), payload.get("alias"))
                    self._send_json(result, HTTPStatus.OK if result.get("ok") else HTTPStatus.BAD_REQUEST)
                except (ValueError, UnicodeDecodeError) as exc:
                    self._send_json({"ok": False, "message": f"Invalid request: {exc}"}, HTTPStatus.BAD_REQUEST)
                return
            if path.startswith("/api/"):
                self._handle_api(post_routes)
                return
            self.send_error(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")

    return ControlCenterHandler


def create_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, ui_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only Control Center server."""
    try:
        is_loopback = host.lower() == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        is_loopback = False
    if not is_loopback:
        raise ValueError("AirKeys Control Center must bind to a loopback address (127.0.0.1, ::1, or localhost).")
    if not 0 <= port <= 65535:
        raise ValueError("Port must be between 0 and 65535.")
    bundle_root = Path(getattr(sys, "_MEIPASS", _REPO_ROOT))
    resolved_ui = ui_dir or (bundle_root / "Frontend" / "ui")
    if not (resolved_ui / "index.html").is_file():
        raise SystemExit("AirKeys frontend assets are missing: " + str(resolved_ui / "index.html"))

    handler_cls = _make_handler(AirKeysAPI(), resolved_ui)
    try:
        return ThreadingHTTPServer((host, port), handler_cls)
    except OSError:
        return ThreadingHTTPServer((host, 0), handler_cls)


def main(argv=None):
    if sys.platform != "win32":
        raise SystemExit("AirKeys Control Center requires Windows 10/11.")
    if len(sys.argv) > 1 and sys.argv[1] == "__service__":
        cli.main()
        return

    parser = argparse.ArgumentParser(description="AirKeys Control Center local server")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true", help="Do not open the browser automatically.")
    args = parser.parse_args(argv)

    server = create_server(host=args.host, port=args.port)
    actual_host, actual_port = server.server_address
    url = f"http://{actual_host}:{actual_port}/"
    print(f"AirKeys Control Center running at {url}")
    print("Press Ctrl+C to stop the server.")

    if not args.no_browser:
        threading.Timer(0.25, webbrowser.open, args=(url,)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping AirKeys Control Center server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
