#!/usr/bin/env python3
"""AirKeys desktop Control Center UI."""

from __future__ import annotations

import contextlib
import io
import sys
import tkinter as tk
from tkinter import messagebox, ttk

import cli
from app.platforms import android, ios

BG = "#10151d"
PANEL = "#171f2b"
PANEL_ALT = "#1d2938"
TEXT = "#edf2f7"
MUTED = "#9aa9ba"
ACCENT = "#75a7ff"
GREEN = "#5bd49a"
RED = "#ff7777"
BORDER = "#2a3748"

PROFILES = {"Android": android, "iPhone": ios}
FEATURE_IDS = ("onscreen", "clipboard", "voice", "emoji")


def choose_platform(root: tk.Tk, current: str | None = None) -> str | None:
    """Ask which receiver is being controlled. Return None if cancelled."""
    selected = tk.StringVar(value=current or "")
    dialog = tk.Toplevel(root)
    dialog.title("Choose your device")
    dialog.configure(bg=BG)
    dialog.resizable(False, False)
    dialog.transient(root)
    dialog.grab_set()

    tk.Label(dialog, text="What are you connecting to?", bg=BG, fg=TEXT,
             font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=24, pady=(22, 5))
    tk.Label(dialog, text="Choose the receiver to load its matching functionality menu.",
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=24, pady=(0, 16))

    for name, detail in (
        ("Android", "Android phone or tablet"),
        ("iPhone", "Apple iPhone"),
    ):
        item = tk.Frame(dialog, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        item.pack(fill="x", padx=24, pady=5)
        tk.Radiobutton(item, text=name, value=name, variable=selected, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL_ALT, activebackground=PANEL, activeforeground=TEXT,
                       font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(10, 0))
        tk.Label(item, text=detail, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=42, pady=(0, 10))

    result = {"platform": None}

    def confirm():
        if selected.get() in PROFILES:
            result["platform"] = selected.get()
            dialog.destroy()

    actions = tk.Frame(dialog, bg=BG)
    actions.pack(fill="x", padx=24, pady=(14, 22))
    ttk.Button(actions, text="Continue", command=confirm).pack(side="right")
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.bind("<Return>", lambda _event: confirm())
    dialog.update_idletasks()
    x = root.winfo_screenwidth() // 2 - dialog.winfo_width() // 2
    y = root.winfo_screenheight() // 2 - dialog.winfo_height() // 2
    dialog.geometry(f"+{x}+{y}")
    root.wait_window(dialog)
    return result["platform"]


class AirKeysControlCenter:
    def __init__(self, root: tk.Tk, platform_name: str):
        self.root = root
        self.platform_name = platform_name
        self._refresh_after_id = None
        self.root.title("AirKeys Control Center")
        self.root.geometry("800x760")
        self.root.minsize(720, 660)
        self.root.configure(bg=BG)
        self._configure_style()
        self._build()
        self._render_features()
        self.refresh_status()

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(13, 9),
                        background=PANEL_ALT, foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#2a3a50"), ("disabled", "#202a36")])
        style.configure("Accent.TButton", background="#2e67bd", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#3979d6")])
        style.configure("Danger.TButton", background="#512c36", foreground="#ffdce1")
        style.map("Danger.TButton", background=[("active", "#713746")])

    def _build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(22, 12))
        tk.Label(header, text="AirKeys", bg=BG, fg=TEXT,
                 font=("Segoe UI", 23, "bold")).pack(side="left")
        ttk.Button(header, text="Change device", command=self.change_platform).pack(side="right")

        self.platform_label = tk.Label(self.root, text="", bg=BG, fg=ACCENT,
                                       font=("Segoe UI", 12, "bold"))
        self.platform_label.pack(anchor="w", padx=29, pady=(0, 10))

        self.status_card = tk.Frame(self.root, bg=PANEL, highlightbackground=BORDER,
                                    highlightthickness=1)
        self.status_card.pack(fill="x", padx=28, pady=(0, 16))
        top = tk.Frame(self.status_card, bg=PANEL)
        top.pack(fill="x", padx=18, pady=(13, 4))
        tk.Label(top, text="SERVICE STATUS", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.status_value = tk.Label(top, text="Checking…", bg=PANEL, fg=ACCENT,
                                     font=("Segoe UI", 11, "bold"))
        self.status_value.pack(side="right")
        self.connection_value = tk.Label(self.status_card, text="Reading connection state…",
                                          bg=PANEL, fg=TEXT, font=("Segoe UI", 10))
        self.connection_value.pack(anchor="w", padx=18, pady=(2, 12))
        controls = tk.Frame(self.status_card, bg=PANEL)
        controls.pack(fill="x", padx=18, pady=(0, 13))
        ttk.Button(controls, text="Start AirKeys", style="Accent.TButton",
                   command=self.start_service).pack(side="left")
        ttk.Button(controls, text="Stop", style="Danger.TButton",
                   command=self.stop_service).pack(side="left", padx=(8, 0))
        ttk.Button(controls, text="Refresh", command=self.refresh_status).pack(side="right")

        self.menu_heading = tk.Label(self.root, text="", bg=BG, fg=TEXT,
                                     font=("Segoe UI", 17, "bold"))
        self.menu_heading.pack(anchor="w", padx=28, pady=(0, 3))
        self.menu_subtitle = tk.Label(self.root, text="", bg=BG, fg=MUTED,
                                      font=("Segoe UI", 9), wraplength=730, justify="left")
        self.menu_subtitle.pack(anchor="w", padx=28, pady=(0, 10))
        self.feature_area = tk.Frame(self.root, bg=BG)
        self.feature_area.pack(fill="both", expand=True, padx=28, pady=(0, 20))

    def _render_features(self):
        for child in self.feature_area.winfo_children():
            child.destroy()
        profile = PROFILES[self.platform_name]
        self.platform_label.configure(text=f"RECEIVER PROFILE  /  {profile.PLATFORM_NAME.upper()}")
        self.menu_heading.configure(text=f"{profile.PLATFORM_NAME} functionality")
        self.menu_subtitle.configure(
            text="The same four controls are available for both platforms. System keyboard and dictation behaviour is controlled by the phone."
        )
        for feature in profile.FEATURES:
            card = tk.Frame(self.feature_area, bg=PANEL, highlightbackground=BORDER,
                            highlightthickness=1)
            card.pack(fill="x", pady=5)
            body = tk.Frame(card, bg=PANEL)
            body.pack(fill="x", padx=15, pady=12)
            copy = tk.Frame(body, bg=PANEL)
            copy.pack(side="left", fill="x", expand=True)
            tk.Label(copy, text=feature["title"], bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(copy, text=feature["description"], bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9), wraplength=470, justify="left").pack(anchor="w", pady=(3, 0))
            if feature["id"] == "clipboard":
                command = self.send_clipboard
            else:
                command = lambda item=feature: self.show_feature_help(item)
            ttk.Button(body, text=feature["button"], command=command).pack(side="right", padx=(12, 0))

        if self.platform_name == "iPhone":
            tk.Label(self.feature_area, text="Clipboard transfer is one-way: Windows → iPhone. "
                     "iPhone clipboard reading is not available over generic BLE HID.",
                     bg=BG, fg=MUTED, font=("Segoe UI", 8), wraplength=700,
                     justify="left").pack(anchor="w", pady=(8, 0))
        else:
            tk.Label(self.feature_area, text="Clipboard transfer is one-way: Windows → Android. "
                     "The phone's clipboard cannot be read over generic BLE HID.",
                     bg=BG, fg=MUTED, font=("Segoe UI", 8), wraplength=700,
                     justify="left").pack(anchor="w", pady=(8, 0))

    def change_platform(self):
        selected = choose_platform(self.root, self.platform_name)
        if selected:
            self.platform_name = selected
            self._render_features()

    def _run_cli_action(self, action, success_message):
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                code = action()
        except Exception as exc:
            messagebox.showerror("AirKeys", str(exc), parent=self.root)
            return
        if code == 0:
            if success_message:
                self.connection_value.configure(text=success_message)
        else:
            details = output.getvalue().strip() or "The operation could not be completed."
            messagebox.showwarning("AirKeys", details, parent=self.root)
        self.refresh_status()

    def start_service(self):
        self._run_cli_action(lambda: cli.cmd_on(), "Starting AirKeys…")

    def stop_service(self):
        self._run_cli_action(cli.cmd_off, "AirKeys stopped.")

    def send_clipboard(self):
        text = cli.get_clipboard_text()
        if not text:
            messagebox.showinfo("Clipboard", "The Windows clipboard does not contain plain text.",
                                parent=self.root)
            return
        ok, message = cli.send_text_ipc(text)
        if ok:
            self.connection_value.configure(text="Clipboard text sent to the connected device.")
        else:
            messagebox.showwarning("Clipboard", message, parent=self.root)
        self.refresh_status()

    def show_feature_help(self, feature):
        messagebox.showinfo(feature["help_title"], feature["help_text"], parent=self.root)

    def refresh_status(self):
        if self._refresh_after_id is not None:
            try:
                self.root.after_cancel(self._refresh_after_id)
            except tk.TclError:
                pass
        self._refresh_after_id = None
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if not pid:
            self.status_value.configure(text="● STOPPED", fg=RED)
            self.connection_value.configure(
                text="AirKeys is off. Start the service to advertise the Bluetooth keyboard."
            )
        else:
            self.status_value.configure(text=f"● RUNNING  ·  PID {pid}", fg=GREEN)
            if state and state.get("connected"):
                host = state.get("subscriber_id") or f"{self.platform_name} device"
                connection = f"Connected · {host}"
            else:
                connection = "Advertising · Waiting for a device to connect"
            forwarding = "Forwarding active" if not state or state.get("forwarding_enabled", True) else "Forwarding paused (F12)"
            self.connection_value.configure(text=f"{connection}   |   {forwarding}")
        self._refresh_after_id = self.root.after(1800, self.refresh_status)


def main():
    if sys.platform != "win32":
        print("AirKeys Control Center requires Windows 10/11.")
        raise SystemExit(1)
    if len(sys.argv) > 1 and sys.argv[1] == "__service__":
        cli.main()
        raise SystemExit(0)
    root = tk.Tk()
    root.withdraw()
    platform_name = choose_platform(root)
    if platform_name is None:
        root.destroy()
        return
    root.deiconify()
    AirKeysControlCenter(root, platform_name)
    root.mainloop()


if __name__ == "__main__":
    main()
