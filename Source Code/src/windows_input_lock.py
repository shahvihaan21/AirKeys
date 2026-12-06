"""Windows-only conditional keyboard suppression for AirKeys Phone-only Mode.

The hook is installed before pynput's listener. That ordering lets pynput capture
physical key events for BLE forwarding first; this hook then prevents Windows
applications from receiving those same events while Phone-only Mode is enabled.
"""
from __future__ import annotations

import ctypes
import sys
import threading
from ctypes import wintypes


class WindowsKeyboardBlocker:
    """Install a low-level Windows keyboard hook with a live enable switch."""

    WH_KEYBOARD_LL = 13
    HC_ACTION = 0
    WM_QUIT = 0x0012
    PM_NOREMOVE = 0x0000
    VK_F12 = 0x7B
    KEYDOWN_MESSAGES = {0x0100, 0x0104}
    KEYUP_MESSAGES = {0x0101, 0x0105}

    def __init__(self, enabled, on_error=None):
        self._enabled = enabled
        self._on_error = on_error
        self._ready = threading.Event()
        self._unlock_key_pending = threading.Event()
        self._thread = None
        self._thread_id = None
        self._hook = None
        self._hook_proc = None
        self._error = None
        self._user32 = None

    def start(self, timeout: float = 4.0):
        if sys.platform != "win32":
            raise RuntimeError("Phone-only Mode keyboard suppression requires Windows.")
        if self._thread and self._thread.is_alive():
            return
        self._ready.clear()
        self._error = None
        self._thread = threading.Thread(
            target=self._run_hook, name="AirKeysKeyboardBlocker", daemon=True
        )
        self._thread.start()
        if not self._ready.wait(timeout):
            raise RuntimeError("Windows keyboard hook did not initialise in time.")
        if self._error:
            raise RuntimeError(f"Could not initialise keyboard suppression: {self._error}")

    def request_unlock_key(self):
        """Consume the F12 event used by the emergency unlock shortcut."""
        self._unlock_key_pending.set()

    def stop(self, timeout: float = 2.0):
        thread = self._thread
        if not thread:
            return
        if thread.is_alive() and self._thread_id and self._user32:
            try:
                self._user32.PostThreadMessageW(
                    self._thread_id, self.WM_QUIT, 0, 0
                )
            except Exception:
                pass
            thread.join(timeout)
        self._thread = None
        self._thread_id = None
        self._hook = None
        self._hook_proc = None
        self._user32 = None

    def _run_hook(self):
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            self._user32 = user32
            kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
            kernel32.GetModuleHandleW.restype = ctypes.c_void_p
            self._thread_id = kernel32.GetCurrentThreadId()

            lresult = ctypes.c_ssize_t
            hookproc_type = ctypes.WINFUNCTYPE(
                lresult, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            )

            class KBDLLHOOKSTRUCT(ctypes.Structure):
                _fields_ = [
                    ("vkCode", wintypes.DWORD),
                    ("scanCode", wintypes.DWORD),
                    ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.c_size_t),
                ]

            user32.SetWindowsHookExW.argtypes = [
                ctypes.c_int, hookproc_type, wintypes.HINSTANCE, wintypes.DWORD
            ]
            user32.SetWindowsHookExW.restype = wintypes.HANDLE
            user32.CallNextHookEx.argtypes = [
                wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            ]
            user32.CallNextHookEx.restype = lresult
            user32.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
            user32.UnhookWindowsHookEx.restype = wintypes.BOOL
            user32.GetMessageW.argtypes = [
                ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                wintypes.UINT, wintypes.UINT
            ]
            user32.GetMessageW.restype = ctypes.c_int
            user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
            user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
            user32.PostThreadMessageW.argtypes = [
                wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
            ]
            user32.PeekMessageW.argtypes = [
                ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                wintypes.UINT, wintypes.UINT, wintypes.UINT
            ]

            def hook_callback(code, wparam, lparam):
                if code == self.HC_ACTION:
                    try:
                        event = ctypes.cast(
                            lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)
                        ).contents
                        # pynput handles F12 first. If it requested emergency
                        # unlock, consume the same event so it cannot leak to
                        # the foreground Windows application.
                        if (
                            event.vkCode == self.VK_F12
                            and self._unlock_key_pending.is_set()
                        ):
                            self._unlock_key_pending.clear()
                            return 1
                        if self._enabled():
                            return 1
                    except Exception as exc:
                        if self._on_error:
                            self._on_error(f"Keyboard hook callback: {exc}")
                return user32.CallNextHookEx(
                    self._hook, code, wparam, lparam
                )

            self._hook_proc = hookproc_type(hook_callback)
            module_handle = kernel32.GetModuleHandleW(None)
            self._hook = user32.SetWindowsHookExW(
                self.WH_KEYBOARD_LL, self._hook_proc, module_handle, 0
            )
            if not self._hook:
                raise ctypes.WinError(ctypes.get_last_error())

            # Force creation of this thread's message queue before reporting
            # readiness, so stop() can reliably post WM_QUIT.
            message = wintypes.MSG()
            user32.PeekMessageW(
                ctypes.byref(message), None, 0, 0, self.PM_NOREMOVE
            )
            self._ready.set()

            while True:
                result = user32.GetMessageW(
                    ctypes.byref(message), None, 0, 0
                )
                if result <= 0:
                    break
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
        except Exception as exc:
            self._error = exc
            self._ready.set()
            if self._on_error:
                self._on_error(f"Windows keyboard hook stopped: {exc}")
        finally:
            if self._hook and self._user32:
                try:
                    self._user32.UnhookWindowsHookEx(self._hook)
                except Exception:
                    pass
            self._hook = None
            self._ready.set()
