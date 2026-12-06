#!/usr/bin/env python3
"""
cli.py — AirKeys Master CLI & On/Off Switch

Commands:
  python cli.py on          Turn ON AirKeys in background
  python cli.py off         Turn OFF AirKeys cleanly
  python cli.py switch      Toggle ON/OFF switch
  python cli.py status      Show current status and connection
  python cli.py logs        Show recent log output
  python cli.py check       Check Bluetooth adapter capabilities
  python cli.py restart     Restart the service
"""
import argparse
import asyncio
import ctypes
from ctypes import wintypes
import importlib.util
import os
import platform
import subprocess
import sys
import time

# Ensure Windows console handles UTF-8 / emojis gracefully
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _get_runtime_dir() -> str:
    """Return directory for runtime state, IPC sentinels, and logs."""
    if getattr(sys, "frozen", False):
        base = os.environ.get("LOCALAPPDATA") or os.path.dirname(sys.executable)
        runtime_dir = os.path.join(base, "AirKeys")
        os.makedirs(runtime_dir, exist_ok=True)
        return runtime_dir
    return os.path.dirname(os.path.abspath(__file__))


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
RUNTIME_DIR = _get_runtime_dir()

# When running as a frozen exe, show 'AirKeys.exe' in user-facing messages;
# when running in dev mode, show 'python cli.py'.
_EXE_NAME = "AirKeys.exe" if getattr(sys, "frozen", False) else "python cli.py"
MAIN_PY = os.path.join(ROOT_DIR, "src", "main.py")
PID_FILE = os.path.join(RUNTIME_DIR, ".airkeys.pid")
LEGACY_PID_FILE = os.path.join(RUNTIME_DIR, ".laptopkey.pid")
STATE_FILE = os.path.join(RUNTIME_DIR, ".airkeys.state")
STOP_FILE = os.path.join(RUNTIME_DIR, ".airkeys.stop")
LEGACY_STOP_FILE = os.path.join(RUNTIME_DIR, ".laptopkey.stop")
CMD_FILE = os.path.join(RUNTIME_DIR, ".airkeys.cmd")
LEGACY_CMD_FILE = os.path.join(RUNTIME_DIR, ".laptopkey.cmd")
LOG_FILE = os.path.join(RUNTIME_DIR, "airkeys.log")
LEGACY_LOG_FILE = os.path.join(RUNTIME_DIR, "laptopkey.log")


def get_runtime_state() -> dict | None:
    """Read live .airkeys.state if present and valid."""
    if os.path.exists(STATE_FILE):
        try:
            import json
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None


def environment_problems() -> list[str]:
    """Return actionable prerequisites that prevent AirKeys from starting."""
    problems = []
    if sys.platform != "win32":
        problems.append("AirKeys requires Windows 10/11; this operating system is unsupported.")
    if sys.version_info < (3, 10):
        problems.append(f"Python 3.10 or newer is required (found {platform.python_version()}).")

    required_modules = {
        "pynput": "pynput",
        "winrt.windows.devices.bluetooth": "winrt-Windows.Devices.Bluetooth",
        "winrt.windows.devices.bluetooth.genericattributeprofile": (
            "winrt-Windows.Devices.Bluetooth.GenericAttributeProfile"
        ),
        "winrt.windows.storage.streams": "winrt-Windows.Storage.Streams",
    }
    for module, package in required_modules.items():
        if importlib.util.find_spec(module) is None:
            problems.append(f"Missing dependency: {package}. Run setup.bat or pip install -r requirements.txt.")
    return problems


def print_environment_problems(problems: list[str]) -> None:
    print("\n  AirKeys cannot start until these setup issues are fixed:")
    for problem in problems:
        print(f"  - {problem}")
    if getattr(sys, "frozen", False):
        print("  Redownload AirKeys or contact support if this error persists.\n")
    else:
        print("  Run setup.bat from the project folder, then run: python cli.py check\n")


# =====================================================================
# Windows Process Helpers (using ctypes, no external psutil required)
# =====================================================================

def is_pid_airkeys(pid: int, expected_create_time: int | None = None) -> bool:
    """
    Verify process exists, is STILL_ACTIVE, is a Python interpreter,
    and matches expected creation time to prevent terminating unrelated recycled PIDs.
    """
    if pid <= 0:
        return False

    if sys.platform != "win32":
        return True

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    SYNCHRONIZE = 0x00100000
    handle = ctypes.windll.kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid
    )
    if not handle:
        return False

    try:
        # 1. Verify process exit code is STILL_ACTIVE (259)
        exit_code = wintypes.DWORD()
        if not ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
            return False
        if exit_code.value != 259:
            return False

        # 2. Verify process executable name (python.exe/pythonw.exe or frozen executable)
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if ctypes.windll.kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            exe_path = buf.value.lower()
            exe_name = os.path.basename(exe_path)
            valid_names = {"python.exe", "pythonw.exe"}
            if getattr(sys, "frozen", False):
                # The CLI and Control Center are separate packaged entry points,
                # but either one may have launched the shared BLE service.
                valid_names.update({
                    os.path.basename(sys.executable).lower(),
                    "airkeys.exe",
                    "airkeys-controlcenter.exe",
                })
            if exe_name not in valid_names:
                return False

        # 3. If expected_create_time is provided, verify creation time
        if expected_create_time is not None:
            ft_c = wintypes.FILETIME()
            ft_e = wintypes.FILETIME()
            ft_k = wintypes.FILETIME()
            ft_u = wintypes.FILETIME()
            if ctypes.windll.kernel32.GetProcessTimes(
                handle, ctypes.byref(ft_c), ctypes.byref(ft_e), ctypes.byref(ft_k), ctypes.byref(ft_u)
            ):
                actual_create_time = (ft_c.dwHighDateTime << 32) | ft_c.dwLowDateTime
                if abs(actual_create_time - expected_create_time) > 10000:
                    return False

        return True
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def is_pid_running(pid: int) -> bool:
    """Check if process with given PID exists, is active, and is an AirKeys Python process."""
    return is_pid_airkeys(pid)


def get_current_pid() -> int | None:
    """Read PID from PID_FILE (or fallback LEGACY_PID_FILE) if process is verified alive."""
    # Check primary PID_FILE
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
            if content:
                pid = None
                expected_create_time = None
                if content.startswith("{"):
                    import json
                    try:
                        data = json.loads(content)
                        pid = int(data.get("pid", 0))
                        expected_create_time = data.get("create_time")
                    except Exception:
                        pass
                else:
                    try:
                        pid = int(content)
                    except ValueError:
                        pass

                if pid and is_pid_airkeys(pid, expected_create_time):
                    return pid
                else:
                    # Stale or recycled PID file
                    try:
                        os.remove(PID_FILE)
                    except Exception:
                        pass
        except Exception:
            pass

    # Fallback to LEGACY_PID_FILE
    if os.path.exists(LEGACY_PID_FILE):
        try:
            with open(LEGACY_PID_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
            if content:
                try:
                    pid = int(content)
                    if is_pid_airkeys(pid):
                        return pid
                except ValueError:
                    pass
                try:
                    os.remove(LEGACY_PID_FILE)
                except Exception:
                    pass
        except Exception:
            pass

    return None


def terminate_pid(pid: int) -> bool:
    """
    Safely terminate process ONLY after verifying it is the AirKeys Python process.
    Refuses to terminate unrelated processes if Windows recycled the PID.
    """
    if not is_pid_airkeys(pid):
        print(f"  ⚠️ Refusing to terminate PID {pid}: verified not to be AirKeys process (possible PID reuse).")
        return False

    PROCESS_TERMINATE = 0x0001
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
    if handle:
        try:
            ctypes.windll.kernel32.TerminateProcess(handle, 1)
            return True
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    return False


# =====================================================================
# Commands
# =====================================================================

def cmd_on(args=None):
    """Turn ON AirKeys."""
    problems = environment_problems()
    if problems:
        print_environment_problems(problems)
        return 2

    pid = get_current_pid()
    if pid is not None:
        state = get_runtime_state()
        conn_str = " (Connected to Phone)" if (state and state.get("connected")) else " (Waiting for connection)"
        print()
        print("  🟢 AirKeys is ALREADY RUNNING!")
        print(f"     PID:      {pid}")
        print(f"     Status:   Broadcasting BLE Keyboard (AirKeys){conn_str}")
        print(f"     To turn OFF: {_EXE_NAME} off   (or run scripts/switch.bat)")
        print()
        return 0

    # Clean up any leftover stop files or stale runtime state
    for s_path in (STOP_FILE, LEGACY_STOP_FILE, STATE_FILE):
        if os.path.exists(s_path):
            try:
                os.remove(s_path)
            except Exception:
                pass

    foreground = getattr(args, "foreground", False)
    is_frozen = getattr(sys, "frozen", False)

    if is_frozen:
        fg_cmd = [sys.executable, "__service__"]
        bg_cmd = [sys.executable, "__service__"]
        work_dir = RUNTIME_DIR
    else:
        fg_cmd = [sys.executable, MAIN_PY]
        python_dir = os.path.dirname(sys.executable)
        pythonw = os.path.join(python_dir, "pythonw.exe")
        executable = pythonw if os.path.exists(pythonw) else sys.executable
        bg_cmd = [executable, MAIN_PY]
        work_dir = ROOT_DIR

    if foreground:
        print()
        print("  🟢 Starting AirKeys in FOREGROUND mode...")
        print("     (Press Ctrl+C or Scroll Lock to exit)")
        print()
        try:
            subprocess.run(fg_cmd, cwd=work_dir)
        except KeyboardInterrupt:
            print("\n  Stopped.")
        return 0

    # Windows process creation flags for detached background process
    DETACHED_PROCESS = 0x00000008
    CREATE_NEW_PROCESS_GROUP = 0x00000200
    CREATE_NO_WINDOW = 0x08000000

    print()
    print("  ⏳ Starting AirKeys service in background...")
    try:
        log_f = open(LOG_FILE, "a", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(
            bg_cmd,
            cwd=work_dir,
            creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW,
            close_fds=True,
            stdout=log_f,
            stderr=log_f,
            stdin=subprocess.DEVNULL,
        )
        log_f.close()
    except Exception as e:
        print(f"  ❌ Error starting process: {e}")
        return 1

    # Wait up to 4 seconds for PID file confirmation
    confirmed_pid = None
    for _ in range(20):
        time.sleep(0.2)
        confirmed_pid = get_current_pid()
        if confirmed_pid is not None:
            break

    if confirmed_pid is not None:
        machine_name = platform.node()
        print("  ╔════════════════════════════════════════════════════════════════╗")
        print("  ║                   🟢 AIRKEYS IS NOW ON                         ║")
        print("  ╠════════════════════════════════════════════════════════════════╣")
        print(f"  ║  Process PID:   {confirmed_pid:<46} ║")
        print(f"  ║  BLE Broadcast: AirKeys / {machine_name:<34} ║")
        print("  ║  Pairing:       Settings -> Bluetooth -> Pair 'AirKeys' / PC   ║")
        print("  ║  Mute Switch:   Press [F12] anytime to pause/resume forwarding ║")
        print(f"  ║  Turn OFF:      {_EXE_NAME} off   (or run scripts/switch.bat)║")
        print("  ╚════════════════════════════════════════════════════════════════╝")
        print()
        return 0
    else:
        # Check if proc exited immediately
        if proc.poll() is not None:
            print(f"  ❌ AirKeys failed to start. (Exit code: {proc.returncode})")
            print(f"     Check logs with: {_EXE_NAME} logs")
        else:
            # Terminate orphaned startup process to prevent zombie processes!
            print("  ❌ AirKeys startup timed out. Terminating orphaned background process...")
            try:
                proc.terminate()
                proc.wait(timeout=2.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            for path in (PID_FILE, LEGACY_PID_FILE, STATE_FILE):
                if os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception:
                        pass
            print(f"     Check logs with: {_EXE_NAME} logs")
        print()
        return 1


def cmd_off(args=None):
    """Stop AirKeys, verify process exit, and preserve state if shutdown fails."""
    pid = get_current_pid()
    if pid is None:
        print("\n  AirKeys is already stopped.\n")
        return 0

    print(f"\n  Sending graceful stop signal to AirKeys (PID: {pid})...")
    for path in (STOP_FILE, LEGACY_STOP_FILE):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("stop")
        except OSError as exc:
            print(f"  Could not write stop signal ({path}): {exc}")

    stopped = False
    for _ in range(30):
        time.sleep(0.2)
        if not is_pid_running(pid):
            stopped = True
            break

    if not stopped:
        print("  Graceful shutdown timed out; attempting verified process termination...")
        if not terminate_pid(pid):
            print("  ERROR: AirKeys is still running and could not be stopped safely.")
            return 1
        for _ in range(15):
            time.sleep(0.2)
            if not is_pid_running(pid):
                stopped = True
                break

    if not stopped and is_pid_running(pid):
        print("  ERROR: AirKeys did not exit. Runtime files were preserved for diagnosis.")
        return 1

    for path in (PID_FILE, LEGACY_PID_FILE, STATE_FILE, STOP_FILE, LEGACY_STOP_FILE):
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass

    print("  AirKeys stopped successfully; the BLE service is no longer running.\n")
    return 0

def queue_phone_only_mode(enabled: bool) -> dict:
    """Queue a Phone-only Mode change for the background BLE service."""
    pid = get_current_pid()
    if pid is None:
        if not enabled:
            return {"ok": True, "message": "AirKeys is stopped; laptop keyboard input is already restored."}
        return {"ok": False, "message": "Start AirKeys before enabling Phone-only Mode."}
    state = get_runtime_state() or {}
    if enabled and not state.get("connected"):
        return {"ok": False, "message": "Connect your phone before enabling Phone-only Mode."}
    if enabled and not state.get("forwarding_enabled", True):
        return {"ok": False, "message": "Resume BLE forwarding with F12 before enabling Phone-only Mode."}
    try:
        with open(CMD_FILE, "a", encoding="utf-8") as handle:
            handle.write("phone_only:on\n" if enabled else "phone_only:off\n")
        return {
            "ok": True,
            "message": "Phone-only Mode change queued. The dashboard will update when applied.",
        }
    except OSError as exc:
        return {"ok": False, "message": f"Could not queue Phone-only Mode change: {exc}"}


def cmd_switch(args=None):
    """Toggle the ON/OFF switch."""
    interactive = getattr(args, "interactive", False)

    if interactive:
        return _interactive_switch()

    pid = get_current_pid()
    print()
    print("  ================================================================")
    print("                      [ AIRKEYS POWER SWITCH ]                   ")
    print("  ================================================================")
    if pid is not None:
        print(f"  Current State:  🟢 ON  (PID: {pid})")
        print("  Action:         Flipping switch to OFF...")
        cmd_off()
    else:
        print("  Current State:  🔴 OFF")
        print("  Action:         Flipping switch to ON...")
        cmd_on()
    return 0


def _interactive_switch():
    """Interactive visual switch dashboard in terminal."""
    print("\nStarting Interactive Switch Dashboard (Press Ctrl+C to exit)...")
    try:
        while True:
            pid = get_current_pid()
            state_str = "🟢 [  ON  ]" if pid is not None else "🔴 [  OFF ]"
            status_text = f"RUNNING (PID: {pid})" if pid is not None else "STOPPED"
            
            os.system("cls" if os.name == "nt" else "clear")
            print()
            print("  ╔══════════════════════════════════════════════════════════════╗")
            print("  ║                AIRKEYS INTERACTIVE SWITCH                    ║")
            print("  ╠══════════════════════════════════════════════════════════════╣")
            print(f"  ║   SWITCH:   {state_str}           STATUS: {status_text:<15} ║")
            print("  ╠══════════════════════════════════════════════════════════════╣")
            print("  ║   Options:                                                   ║")
            print("  ║     [1] Flip Switch (Toggle ON / OFF)                        ║")
            print("  ║     [2] View Status & Logs                                   ║")
            print("  ║     [3] Check Bluetooth Adapter                              ║")
            print("  ║     [0] Exit Switch Menu                                     ║")
            print("  ╚══════════════════════════════════════════════════════════════╝")
            print()
            choice = input("  Select option [1, 2, 3, 0] (or press Enter to Toggle): ").strip()
            
            if choice == "0":
                print("  Exiting switch dashboard.")
                break
            elif choice in ("1", ""):
                if pid is not None:
                    cmd_off()
                else:
                    cmd_on()
                time.sleep(1.2)
            elif choice == "2":
                cmd_status()
                input("\n  Press Enter to return to menu...")
            elif choice == "3":
                cmd_check()
                input("\n  Press Enter to return to menu...")
            else:
                pass
    except KeyboardInterrupt:
        print("\n  Exited.")
    return 0


def cmd_status(args=None):
    """Display verified system, connection, and delivery status."""
    pid = get_current_pid()
    machine_name = platform.node()
    state = get_runtime_state() if pid is not None else None

    print()
    print("  ================================================================")
    print("                        AIRKEYS STATUS                            ")
    print("  ================================================================")
    if pid is not None:
        print(f"  Service State:    🟢 RUNNING (PID: {pid})")
        print("  Bluetooth Role:   BLE Peripheral Keyboard (HOGP)")
        print(f"  Advertised Name:  AirKeys / {machine_name}")

        # Accurate Connection Status
        if state and state.get("connected"):
            sub_id = state.get("subscriber_id")
            sub_text = f"Host: {sub_id}" if sub_id else "Verified connection"
            print(f"  Connection State: 🟢 CONNECTED & SUBSCRIBED ({sub_text})")
        else:
            print("  Connection State: 🟡 ADVERTISING (Broadcasting — Waiting for device to pair/connect)")

        # Typing Forwarding Status
        if state and not state.get("forwarding_enabled", True):
            print("  Typing Control:   ⏸ MUTED (Press [F12] to resume forwarding to phone)")
        else:
            print("  Typing Control:   🟢 FORWARDING ACTIVE (Press [F12] to mute)")

        # Notification Delivery Metrics
        if state:
            sent = state.get("reports_sent", 0)
            failed = state.get("reports_failed", 0)
            print(f"  Keystroke Stats:  Reports Delivered: {sent} | Delivery Failures: {failed}")

        print(f"  Stop Switch:      {_EXE_NAME} off  (or run scripts/switch.bat)")
    else:
        print("  Service State:    🔴 STOPPED (Not running)")
        print("  Connection State: 🔴 DISCONNECTED")
        print(f"  Start Switch:     {_EXE_NAME} on   (or run scripts/switch.bat)")

    # Log tail (check current log file, or fallback to legacy)
    active_log = LOG_FILE if os.path.exists(LOG_FILE) else (LEGACY_LOG_FILE if os.path.exists(LEGACY_LOG_FILE) else None)
    if active_log:
        try:
            with open(active_log, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
                print("\n  Recent Logs (Last 5 lines):")
                print("  " + "-" * 60)
                for line in lines[-5:]:
                    print(f"    {line.strip()}")
        except Exception:
            pass
    print("  ================================================================")
    print()
    return 0


def cmd_logs(args=None):
    """View recent logs."""
    lines_count = getattr(args, "lines", 30)
    active_log = LOG_FILE if os.path.exists(LOG_FILE) else (LEGACY_LOG_FILE if os.path.exists(LEGACY_LOG_FILE) else None)
    if not active_log:
        print("\n  No log file found yet (airkeys.log).\n")
        return 0

    print()
    print(f"  Recent Logs ({active_log}) — Last {lines_count} lines:")
    print("  " + "=" * 64)
    try:
        with open(active_log, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
            for line in lines[-lines_count:]:
                print("  " + line.rstrip())
    except Exception as e:
        print(f"  Error reading log file: {e}")
    print("  " + "=" * 64)
    print()
    return 0


def cmd_check(args=None):
    """Verify Bluetooth hardware capabilities for BLE HID."""
    print()
    print("  Checking Bluetooth Adapter & BLE Peripheral Capabilities...")
    print("  " + "-" * 60)

    problems = environment_problems()
    if problems:
        print_environment_problems(problems)
        return 2

    async def _probe():
        try:
            from winrt.windows.devices.bluetooth import BluetoothAdapter
            adapter = await BluetoothAdapter.get_default_async()
            if adapter is None:
                print("  ❌ No Bluetooth adapter found.")
                return False

            print(f"  ✓ Bluetooth Adapter: Found (Address: {adapter.bluetooth_address:#014x})")
            
            peri = adapter.is_peripheral_role_supported
            print(f"  {'✓' if peri else '❌'} BLE Peripheral Role: {'Supported' if peri else 'Not Supported'}")
            
            offload = adapter.is_advertisement_offload_supported
            print(f"  {'✓' if offload else '⚠️'} BLE Advertisement Offload: {'Supported' if offload else 'Not Supported'}")

            # Check GattServiceProvider for HOGP
            import uuid as _uuid
            from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProvider
            hid_uuid = _uuid.UUID("00001812-0000-1000-8000-00805f9b34fb")
            res = await GattServiceProvider.create_async(hid_uuid)
            gatt_ok = res.service_provider is not None
            print(f"  {'✓' if gatt_ok else '❌'} GattServiceProvider HOGP: {'Supported' if gatt_ok else 'Failed'}")
            if gatt_ok:
                try:
                    res.service_provider.stop_advertising()
                except Exception:
                    pass
            
            print("  " + "-" * 60)
            if peri and gatt_ok:
                print("  🎉 Your laptop fully supports AirKeys BLE HID!")
            else:
                print("  ⚠️ Hardware or driver limitations detected.")
            print()
            return True
        except Exception as e:
            print(f"  ❌ Check failed with error: {e}\n")
            return False

    return 0 if asyncio.run(_probe()) else 1


def cmd_restart(args=None):
    """Restart AirKeys."""
    print("\n  Restarting AirKeys...")
    cmd_off(args)
    time.sleep(1)
    return cmd_on(args)


def send_shortcut_ipc(shortcut: str) -> tuple[bool, str]:
    """
    Send a shortcut command to running AirKeys service via IPC.
    Returns (success, message).
    """
    pid = get_current_pid()
    if pid is None:
        return False, f"AirKeys is not running. Turn it ON first with: {_EXE_NAME} on"

    # Validate shortcut format
    try:
        sys.path.insert(0, os.path.join(ROOT_DIR, "src"))
        from hid_report import parse_shortcut
        parse_shortcut(shortcut)
    except Exception as e:
        return False, f"Invalid shortcut: {e}"

    try:
        with open(CMD_FILE, "a", encoding="utf-8") as f:
            f.write(f"shortcut:{shortcut}\n")
        return True, f"Sent shortcut '{shortcut}' to AirKeys (PID: {pid})."
    except Exception as e:
        return False, f"Could not write to command queue: {e}"


def cmd_shortcut(args=None):
    """Send a shortcut key (e.g. ctrl+c, ctrl+v) to the connected device."""
    combo = getattr(args, "combo", None)
    if not combo:
        print("\n  Available Shortcut Examples:")
        print(f"    {_EXE_NAME} shortcut ctrl+c     (Copy)")
        print(f"    {_EXE_NAME} shortcut ctrl+v     (Paste)")
        print(f"    {_EXE_NAME} shortcut ctrl+x     (Cut)")
        print(f"    {_EXE_NAME} shortcut ctrl+a     (Select All)")
        print(f"    {_EXE_NAME} shortcut ctrl+z     (Undo)")
        print(f"    {_EXE_NAME} shortcut copy       (Alias for ctrl+c)")
        print(f"    {_EXE_NAME} shortcut paste      (Alias for ctrl+v)")
        print(f"    {_EXE_NAME} shortcut alt+tab    (Switch apps)")
        print(f"    {_EXE_NAME} shortcut win+d      (Show desktop)")
        print()
        return 0

    success, msg = send_shortcut_ipc(combo)
    if success:
        print(f"\n  ✓ {msg}\n")
        return 0
    else:
        print(f"\n  ❌ {msg}\n")
        return 1


def get_clipboard_text() -> str | None:
    """Read plain text from Windows clipboard using ctypes without external dependencies."""
    if sys.platform != "win32":
        return None
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.OpenClipboard.argtypes = [ctypes.c_void_p]
        user32.GetClipboardData.restype = ctypes.c_void_p
        user32.GetClipboardData.argtypes = [ctypes.c_uint]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]

        CF_UNICODETEXT = 13
        if not user32.OpenClipboard(None):
            return None
        try:
            h_glb = user32.GetClipboardData(CF_UNICODETEXT)
            if not h_glb:
                return None
            p_data = kernel32.GlobalLock(h_glb)
            if not p_data:
                return None
            try:
                return ctypes.wstring_at(p_data)
            finally:
                kernel32.GlobalUnlock(h_glb)
        finally:
            user32.CloseClipboard()
    except Exception:
        return None


def send_text_ipc(text: str) -> tuple[bool, str]:
    """
    Send text to running AirKeys service via IPC.
    Returns (success, message).
    """
    pid = get_current_pid()
    if pid is None:
        return False, f"AirKeys is not running. Turn it ON first with: {_EXE_NAME} on"

    if not text:
        return False, "Cannot send empty text."

    try:
        import json
        payload = json.dumps(text)
        with open(CMD_FILE, "a", encoding="utf-8") as f:
            f.write(f"text:{payload}\n")
        preview = text[:30] + ("..." if len(text) > 30 else "")
        return True, f"Sent text ({len(text)} chars: '{preview}') to AirKeys (PID: {pid})."
    except Exception as e:
        return False, f"Could not write to command queue: {e}"


def cmd_type(args=None):
    """Send / type text on the connected device (from argument or clipboard)."""
    use_clipboard = getattr(args, "clipboard", False)
    text_parts = getattr(args, "text", None)

    if use_clipboard:
        text = get_clipboard_text()
        if not text:
            print("\n  ❌ Clipboard is empty or does not contain text.\n")
            return 1
    elif text_parts:
        if isinstance(text_parts, list):
            text = " ".join(text_parts)
        else:
            text = str(text_parts)
    else:
        print("\n  AirKeys Text Typer:")
        print(f"    {_EXE_NAME} type \"Hello world!\"    (Send custom text)")
        print(f"    {_EXE_NAME} type --clipboard        (Send clipboard content)")
        print()
        return 0

    success, msg = send_text_ipc(text)
    if success:
        print(f"\n  ✓ {msg}\n")
        return 0
    else:
        print(f"\n  ❌ {msg}\n")
        return 1


# =====================================================================
# Main Parser
# =====================================================================

def main():
    # Internal service entry point used when AirKeys runs as a frozen executable
    if len(sys.argv) > 1 and sys.argv[1] == "__service__":
        src_dir = os.path.join(ROOT_DIR, "src")
        if os.path.isdir(src_dir) and src_dir not in sys.path:
            sys.path.insert(0, src_dir)
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            meipass_src = os.path.join(sys._MEIPASS, "src")
            if os.path.isdir(meipass_src) and meipass_src not in sys.path:
                sys.path.insert(0, meipass_src)
        import main as service_main
        try:
            sys.exit(asyncio.run(service_main._main()) or 0)
        except KeyboardInterrupt:
            service_main._remove_pid()
            sys.exit(0)

    parser = argparse.ArgumentParser(
        description="AirKeys — Turn your laptop keyboard into a wireless Bluetooth keyboard for mobile devices.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Examples:
  {_EXE_NAME} on                  Turn ON in background
  {_EXE_NAME} off                 Turn OFF cleanly
  {_EXE_NAME} switch              Toggle ON/OFF switch
  {_EXE_NAME} shortcut ctrl+c     Send Ctrl+C shortcut to phone
  {_EXE_NAME} shortcut ctrl+v     Send Ctrl+V shortcut to phone
  {_EXE_NAME} type "Hello phone"  Type text onto phone
  {_EXE_NAME} type --clipboard    Type clipboard text onto phone
  {_EXE_NAME} status              View current status
  {_EXE_NAME} logs                View recent log entries
  {_EXE_NAME} check               Check Bluetooth adapter
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # on
    parser_on = subparsers.add_parser("on", aliases=["start"], help="Turn ON AirKeys")
    parser_on.add_argument("-f", "--foreground", action="store_true", help="Run attached in the foreground")

    # off
    subparsers.add_parser("off", aliases=["stop"], help="Turn OFF AirKeys")

    # switch / toggle
    parser_switch = subparsers.add_parser("switch", aliases=["toggle"], help="Toggle ON/OFF switch")
    parser_switch.add_argument("-i", "--interactive", action="store_true", help="Open interactive switch menu")

    # status
    subparsers.add_parser("status", aliases=["st"], help="Show current service status")

    # logs
    parser_logs = subparsers.add_parser("logs", aliases=["log"], help="Show recent log output")
    parser_logs.add_argument("-n", "--lines", type=int, default=30, help="Number of log lines to show (default: 30)")

    # check
    subparsers.add_parser("check", help="Check Bluetooth hardware compatibility")

    # restart
    subparsers.add_parser("restart", help="Restart AirKeys")

    # shortcut
    parser_shortcut = subparsers.add_parser(
        "shortcut", aliases=["send", "sc", "key"], help="Send a keyboard shortcut (e.g. ctrl+c, ctrl+v)"
    )
    parser_shortcut.add_argument(
        "combo", nargs="?", default=None, help="Shortcut combination (e.g. ctrl+c, ctrl+v, copy, paste)"
    )

    # type / send-text / paste-text
    parser_type = subparsers.add_parser(
        "type", aliases=["send-text", "paste-text"], help="Type/send text or clipboard content to connected device"
    )
    parser_type.add_argument(
        "text", nargs="*", default=None, help="Text to type onto the connected device"
    )
    parser_type.add_argument(
        "-c", "--clipboard", action="store_true", help="Send current clipboard contents"
    )

    args = parser.parse_args()

    command = args.command
    if command in ("on", "start"):
        sys.exit(cmd_on(args))
    elif command in ("off", "stop"):
        sys.exit(cmd_off(args))
    elif command in ("switch", "toggle"):
        sys.exit(cmd_switch(args))
    elif command in ("status", "st"):
        sys.exit(cmd_status(args))
    elif command in ("logs", "log"):
        sys.exit(cmd_logs(args))
    elif command == "check":
        sys.exit(cmd_check(args))
    elif command == "restart":
        sys.exit(cmd_restart(args))
    elif command in ("shortcut", "send", "sc", "key"):
        sys.exit(cmd_shortcut(args))
    elif command in ("type", "send-text", "paste-text"):
        sys.exit(cmd_type(args))
    else:
        # Default with no arguments: show status and quick toggle option
        pid = get_current_pid()
        state = "🟢 ON (Running)" if pid is not None else "🔴 OFF (Stopped)"
        print()
        print("  ================================================================")
        print("                         AIRKEYS CLI                            ")
        print("  ================================================================")
        print(f"  Current Switch State: {state}")
        print()
        print("  Available Commands:")
        print(f"    {_EXE_NAME} switch            <-- Flip the ON / OFF switch")
        print(f"    {_EXE_NAME} on                <-- Turn ON")
        print(f"    {_EXE_NAME} off               <-- Turn OFF")
        print(f"    {_EXE_NAME} shortcut ctrl+c   <-- Send shortcut (Ctrl+C, Ctrl+V, etc.)")
        print(f"    {_EXE_NAME} type \"Hello\"      <-- Type text on phone")
        print(f"    {_EXE_NAME} type --clipboard  <-- Type clipboard text on phone")
        print(f"    {_EXE_NAME} status            <-- View detailed status")
        print(f"    {_EXE_NAME} logs              <-- View recent logs")
        print(f"    {_EXE_NAME} check             <-- Check Bluetooth hardware")
        print("  ================================================================")
        print()
        sys.exit(0)


if __name__ == "__main__":
    main()

