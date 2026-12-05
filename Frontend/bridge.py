#!/usr/bin/env python3
"""PyWebView host and narrow API bridge for the HTML/CSS/JS Control Center."""
from __future__ import annotations
import contextlib
import io
import sys
import threading
from pathlib import Path

# Source Code contains the existing BLE/CLI backend; keep it separate from UI.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SOURCE_DIR = _REPO_ROOT / "Source Code"
if str(_SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(_SOURCE_DIR))

import webview
import cli
from app.platforms import android, ios

PROFILES = {"Android": android, "iPhone": ios}


class AirKeysAPI:
    def __init__(self):
        self._operation_lock = threading.Lock()

    def get_profiles(self):
        return {name: [dict(item) for item in profile.FEATURES] for name, profile in PROFILES.items()}

    def get_status(self):
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if state and state.get("pid") not in (None, pid):
            state = None
        connected = bool(state and state.get("connected"))
        return {
            "running": bool(pid), "connected": connected, "pid": pid,
            "subscriber": (state or {}).get("subscriber_id"),
            "forwarding": (state or {}).get("forwarding_enabled", True),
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
        return {"ok": ok, "message": message if not ok else "Clipboard text queued (" + str(len(clipboard_text)) + " characters)."}

    def get_logs(self):
        try:
            with open(cli.LOG_FILE, "r", encoding="utf-8", errors="replace") as handle:
                return "".join(handle.readlines()[-250:])
        except OSError:
            return "No AirKeys log file found yet. Start the service to create one."

    def check_environment(self):
        problems = cli.environment_problems()
        return {"ok": not problems, "problems": problems}


def main():
    if sys.platform != "win32":
        raise SystemExit("AirKeys Control Center requires Windows 10/11.")
    if len(sys.argv) > 1 and sys.argv[1] == "__service__":
        cli.main()
        return

    # PyInstaller extracts bundled data under _MEIPASS; source runs use repo root.
    bundle_root = Path(getattr(sys, "_MEIPASS", _REPO_ROOT))
    frontend = bundle_root / "Frontend" / "ui" / "index.html"
    if not frontend.is_file():
        raise SystemExit("AirKeys frontend assets are missing: " + str(frontend))
    webview.create_window(
        "AirKeys · Control Center", url=frontend.as_uri(), js_api=AirKeysAPI(),
        width=1240, height=820, min_size=(980, 680), background_color="#080b12",
        text_select=False,
    )
    webview.start(debug=False)


if __name__ == "__main__":
    main()
