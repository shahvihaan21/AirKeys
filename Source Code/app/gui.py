#!/usr/bin/env python3
"""AirKeys desktop Control Center.

The GUI is the primary user interface; cli.py remains the shared service/IPC
backend so Bluetooth behaviour is not duplicated here.
"""
from __future__ import annotations

import contextlib
import io
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import cli
from app.platforms import android, ios

BG = "#0b1018"
PANEL = "#131c29"
PANEL_ALT = "#1b293a"
TEXT = "#edf3fb"
MUTED = "#93a4b8"
ACCENT = "#79aaff"
GREEN = "#54d6a0"
RED = "#ff7777"
BORDER = "#27364a"

PROFILES = {"Android": android, "iPhone": ios}
EMOJIS = ("😀", "😂", "🥹", "😍", "😊", "😉", "😎", "🤔", "😭", "❤️", "🔥", "👍",
          "🙏", "🎉", "✨", "💯", "🚀", "☕", "🌟", "💙", "🙌", "👏", "🥳", "😴")
SHORTCUTS = (
    ("Copy", "ctrl+c"), ("Paste", "ctrl+v"), ("Cut", "ctrl+x"),
    ("Select all", "ctrl+a"), ("Undo", "ctrl+z"), ("Redo", "ctrl+y"),
    ("Switch app", "alt+tab"), ("Show desktop", "win+d"),
)


def choose_platform(root: tk.Tk, current: str | None = None) -> str | None:
    """Show a compact receiver selector."""
    dialog = tk.Toplevel(root)
    dialog.title("Choose receiver")
    dialog.configure(bg=BG)
    dialog.resizable(False, False)
    dialog.transient(root)
    dialog.grab_set()
    selected = tk.StringVar(value=current or "Android")
    tk.Label(dialog, text="Choose your receiver", bg=BG, fg=TEXT,
             font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=24, pady=(22, 4))
    tk.Label(dialog, text="AirKeys will load the matching device controls.",
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=24, pady=(0, 15))
    for name, detail in (("Android", "Android phone or tablet"),
                         ("iPhone", "Apple iPhone")):
        card = tk.Frame(dialog, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x", padx=22, pady=5)
        tk.Radiobutton(card, text=name, value=name, variable=selected, bg=PANEL, fg=TEXT,
                       selectcolor=PANEL_ALT, activebackground=PANEL,
                       activeforeground=TEXT, font=("Segoe UI", 11, "bold")
                       ).pack(anchor="w", padx=13, pady=(9, 0))
        tk.Label(card, text=detail, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=41, pady=(0, 9))
    result = {"value": None}

    def confirm():
        result["value"] = selected.get()
        dialog.destroy()

    footer = tk.Frame(dialog, bg=BG)
    footer.pack(fill="x", padx=22, pady=(13, 20))
    ttk.Button(footer, text="Continue", style="Accent.TButton",
               command=confirm).pack(side="right")
    dialog.bind("<Return>", lambda _event: confirm())
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.update_idletasks()
    dialog.geometry(f"+{root.winfo_screenwidth() // 2 - dialog.winfo_width() // 2}"
                    f"+{root.winfo_screenheight() // 2 - dialog.winfo_height() // 2}")
    root.wait_window(dialog)
    return result["value"]


class AirKeysControlCenter:
    def __init__(self, root: tk.Tk, platform_name: str):
        self.root = root
        self.platform_name = platform_name
        self._refresh_after_id = None
        self._busy = False
        self.root.title("AirKeys · Control Center")
        self.root.geometry("980x760")
        self.root.minsize(820, 650)
        self.root.configure(bg=BG)
        self._configure_style()
        self._build()
        self._render_profile()
        self.refresh_status()

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("TButton", padding=(12, 8), background=PANEL_ALT,
                        foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#2a3d55"), ("disabled", "#202936")])
        style.configure("Accent.TButton", background="#2868bd", foreground="#ffffff",
                        font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#347bd8")])
        style.configure("Danger.TButton", background="#512c36", foreground="#ffe2e5")
        style.map("Danger.TButton", background=[("active", "#713746")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 10), background=PANEL,
                        foreground=MUTED, borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", PANEL_ALT)],
                  foreground=[("selected", TEXT)])
        style.configure("TCombobox", fieldbackground=PANEL_ALT, background=PANEL_ALT,
                        foreground=TEXT, arrowcolor=TEXT)

    def _card(self, parent, padding=16):
        return tk.Frame(parent, bg=PANEL, highlightbackground=BORDER,
                        highlightthickness=1, padx=padding, pady=padding)

    def _build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(22, 16))
        brand = tk.Frame(header, bg=BG)
        brand.pack(side="left")
        tk.Label(brand, text="AirKeys", bg=BG, fg=TEXT,
                 font=("Segoe UI", 25, "bold")).pack(anchor="w")
        tk.Label(brand, text="BLUETOOTH KEYBOARD CONTROL CENTER", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(1, 0))
        self.device_button = ttk.Button(header, text="Receiver: Android  ▾",
                                         command=self.change_platform)
        self.device_button.pack(side="right", pady=7)

        self.status_card = self._card(self.root, 18)
        self.status_card.pack(fill="x", padx=28, pady=(0, 17))
        status_top = tk.Frame(self.status_card, bg=PANEL)
        status_top.pack(fill="x")
        tk.Label(status_top, text="AIRKEYS SERVICE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.status_value = tk.Label(status_top, text="Checking…", bg=PANEL, fg=ACCENT,
                                     font=("Segoe UI", 11, "bold"))
        self.status_value.pack(side="right")
        self.connection_value = tk.Label(self.status_card, text="Checking Bluetooth service…",
                                          bg=PANEL, fg=TEXT, font=("Segoe UI", 10))
        self.connection_value.pack(anchor="w", pady=(7, 13))
        actions = tk.Frame(self.status_card, bg=PANEL)
        actions.pack(fill="x")
        self.start_button = ttk.Button(actions, text="▶  Turn AirKeys on",
                                       style="Accent.TButton", command=self.start_service)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="■  Turn off",
                                      style="Danger.TButton", command=self.stop_service)
        self.stop_button.pack(side="left", padx=(9, 0))
        ttk.Button(actions, text="↻  Refresh", command=self.refresh_status).pack(side="right")
        ttk.Button(actions, text="Restart", command=self.restart_service).pack(side="right", padx=(0, 8))

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=28, pady=(0, 24))
        self.dashboard = tk.Frame(self.tabs, bg=BG)
        self.keyboard_tab = tk.Frame(self.tabs, bg=BG)
        self.device_tab = tk.Frame(self.tabs, bg=BG)
        self.activity_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.dashboard, text="Overview")
        self.tabs.add(self.keyboard_tab, text="Type & shortcuts")
        self.tabs.add(self.device_tab, text="Phone features")
        self.tabs.add(self.activity_tab, text="Activity")
        self._build_dashboard()
        self._build_keyboard()
        self._build_activity()

    def _build_dashboard(self):
        welcome = tk.Frame(self.dashboard, bg=BG)
        welcome.pack(fill="x", padx=4, pady=(18, 12))
        tk.Label(welcome, text="Your keyboard, connected.", bg=BG, fg=TEXT,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(welcome, text="Control the service, send text and manage your phone from here.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))
        grid = tk.Frame(self.dashboard, bg=BG)
        grid.pack(fill="x", padx=4, pady=8)
        self._quick_card(grid, "01", "Send text", "Type a message and send it to your phone.",
                         "Open typing", lambda: self.tabs.select(self.keyboard_tab), 0)
        self._quick_card(grid, "02", "Clipboard", "Transfer copied Windows text to your phone.",
                         "Send clipboard", self.send_clipboard, 1)
        self._quick_card(grid, "03", "Phone controls", "Keyboard, dictation and emoji guidance.",
                         "Open controls", lambda: self.tabs.select(self.device_tab), 2)
        note = self._card(self.dashboard, 14)
        note.pack(fill="x", padx=4, pady=(10, 0))
        tk.Label(note, text="QUICK TIP", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(note, text="Pair your phone with “AirKeys” in Bluetooth settings. Keep this window "
                 "open to monitor connection state and send commands.",
                 bg=PANEL, fg=MUTED, justify="left", wraplength=800,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(5, 0))

    def _quick_card(self, parent, number, title, description, button, command, column):
        card = self._card(parent, 15)
        card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 7, 0))
        parent.grid_columnconfigure(column, weight=1)
        tk.Label(card, text=number, bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(card, text=title, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(7, 3))
        tk.Label(card, text=description, bg=PANEL, fg=MUTED, justify="left",
                 wraplength=220, height=3, font=("Segoe UI", 9)).pack(anchor="w")
        ttk.Button(card, text=button, command=command).pack(anchor="w", pady=(12, 0))

    def _build_keyboard(self):
        wrap = tk.Frame(self.keyboard_tab, bg=BG)
        wrap.pack(fill="both", expand=True, padx=5, pady=18)
        tk.Label(wrap, text="Send text to your phone", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Text is transmitted as keyboard input to the active phone.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 12))
        compose = self._card(wrap, 14)
        compose.pack(fill="x")
        tk.Label(compose, text="MESSAGE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.message_box = tk.Text(compose, height=5, wrap="word", undo=True,
                                   bg="#0d1520", fg=TEXT, insertbackground=TEXT,
                                   relief="flat", padx=10, pady=9,
                                   font=("Segoe UI", 10))
        self.message_box.pack(fill="x", pady=(7, 9))
        row = tk.Frame(compose, bg=PANEL)
        row.pack(fill="x")
        ttk.Button(row, text="Send text", style="Accent.TButton",
                   command=self.send_composed_text).pack(side="left")
        ttk.Button(row, text="Send Windows clipboard",
                   command=self.send_clipboard).pack(side="left", padx=(8, 0))
        ttk.Button(row, text="Clear", command=lambda: self.message_box.delete("1.0", "end")
                   ).pack(side="right")

        emoji_card = self._card(wrap, 14)
        emoji_card.pack(fill="x", pady=(12, 0))
        tk.Label(emoji_card, text="EMOJI PICKER", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(emoji_card, text="Choose an emoji to insert it into your message.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 8))
        emoji_row = tk.Frame(emoji_card, bg=PANEL)
        emoji_row.pack(fill="x")
        for emoji in EMOJIS:
            ttk.Button(emoji_row, text=emoji, width=3,
                       command=lambda value=emoji: self._insert_emoji(value)
                       ).pack(side="left", padx=(0, 3), pady=2)

        shortcuts = self._card(wrap, 14)
        shortcuts.pack(fill="x", pady=(12, 0))
        tk.Label(shortcuts, text="QUICK SHORTCUTS", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        shortcut_grid = tk.Frame(shortcuts, bg=PANEL)
        shortcut_grid.pack(fill="x", pady=(8, 0))
        for index, (label, combo) in enumerate(SHORTCUTS):
            ttk.Button(shortcut_grid, text=label,
                       command=lambda value=combo: self.send_shortcut(value)
                       ).grid(row=index // 4, column=index % 4, sticky="ew",
                              padx=(0, 6), pady=4)
        for column in range(4):
            shortcut_grid.grid_columnconfigure(column, weight=1)
        custom = tk.Frame(shortcuts, bg=PANEL)
        custom.pack(fill="x", pady=(9, 0))
        tk.Label(custom, text="Custom shortcut", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        self.custom_shortcut = tk.StringVar()
        ttk.Entry(custom, textvariable=self.custom_shortcut, width=24).pack(side="left", padx=8)
        ttk.Button(custom, text="Send", command=self.send_custom_shortcut).pack(side="left")

    def _build_activity(self):
        wrap = tk.Frame(self.activity_tab, bg=BG)
        wrap.pack(fill="both", expand=True, padx=5, pady=18)
        heading = tk.Frame(wrap, bg=BG)
        heading.pack(fill="x")
        tk.Label(heading, text="Service activity", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Button(heading, text="Bluetooth diagnostics", command=self.run_diagnostics).pack(side="right", padx=(8, 0))
        ttk.Button(heading, text="Refresh logs", command=self.refresh_logs).pack(side="right")
        self.log_view = tk.Text(wrap, bg="#0d1520", fg="#c5d3e4", insertbackground=TEXT,
                                relief="flat", wrap="word", state="disabled",
                                font=("Consolas", 9), padx=12, pady=12)
        self.log_view.pack(fill="both", expand=True, pady=(12, 0))
        self.refresh_logs()

    def _render_profile(self):
        for child in self.device_tab.winfo_children():
            child.destroy()
        profile = PROFILES[self.platform_name]
        self.device_button.configure(text=f"Receiver: {self.platform_name}  ▾")
        wrap = tk.Frame(self.device_tab, bg=BG)
        wrap.pack(fill="both", expand=True, padx=5, pady=18)
        tk.Label(wrap, text=f"{profile.PLATFORM_NAME} controls", bg=BG, fg=TEXT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Choose a feature to see how it works on your receiver.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 12))
        for feature in profile.FEATURES:
            card = self._card(wrap, 14)
            card.pack(fill="x", pady=5)
            body = tk.Frame(card, bg=PANEL)
            body.pack(fill="x")
            copy = tk.Frame(body, bg=PANEL)
            copy.pack(side="left", fill="x", expand=True)
            tk.Label(copy, text=feature["title"], bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(copy, text=feature["description"], bg=PANEL, fg=MUTED,
                     wraplength=590, justify="left", font=("Segoe UI", 9)
                     ).pack(anchor="w", pady=(4, 0))
            if feature["id"] == "clipboard":
                command = self.send_clipboard
            else:
                command = lambda item=feature: self.show_feature_help(item)
            ttk.Button(body, text=("Send clipboard" if feature["id"] == "clipboard"
                                   else "How to use"), command=command
                       ).pack(side="right", padx=(12, 0))
        tk.Label(wrap, text="Note: generic Bluetooth HID cannot remotely force a phone's "
                 "software keyboard, microphone/dictation or emoji panel to open. "
                 "AirKeys provides guidance for those device-side controls.",
                 bg=BG, fg=MUTED, wraplength=850, justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(9, 0))

    def change_platform(self):
        selected = choose_platform(self.root, self.platform_name)
        if selected:
            self.platform_name = selected
            self._render_profile()
            self.refresh_status()

    def _insert_emoji(self, emoji):
        self.message_box.insert("insert", emoji)
        self.message_box.focus_set()

    def _set_busy(self, busy):
        self._busy = busy
        state = "disabled" if busy else "normal"
        self.start_button.configure(state=state)
        self.stop_button.configure(state=state)

    def _run_background(self, action, success_message):
        if self._busy:
            return
        self._set_busy(True)
        self.connection_value.configure(text="Working…")
        def worker():
            output = io.StringIO()
            try:
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    code = action()
                details = output.getvalue().strip()
                error = None
            except Exception as exc:
                code, details, error = 1, output.getvalue().strip(), str(exc)
            def finish():
                self._set_busy(False)
                if error:
                    messagebox.showerror("AirKeys", error, parent=self.root)
                elif code != 0:
                    messagebox.showwarning("AirKeys", details or
                                           "The operation could not be completed.",
                                           parent=self.root)
                else:
                    self.connection_value.configure(text=success_message)
                self.refresh_status()
                self.refresh_logs()
            self.root.after(0, finish)
        threading.Thread(target=worker, daemon=True).start()

    def start_service(self):
        self._run_background(lambda: cli.cmd_on(), "AirKeys is starting. Waiting for Bluetooth status…")

    def stop_service(self):
        self._run_background(cli.cmd_off, "AirKeys has been stopped.")

    def send_composed_text(self):
        text = self.message_box.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showinfo("Send text", "Enter some text first.", parent=self.root)
            return
        ok, message = cli.send_text_ipc(text)
        if ok:
            self.connection_value.configure(text="Text queued for delivery to the connected phone.")
        else:
            messagebox.showwarning("Send text", message, parent=self.root)

    def send_clipboard(self):
        text = cli.get_clipboard_text()
        if not text:
            messagebox.showinfo("Clipboard", "The Windows clipboard has no plain text to send.",
                                parent=self.root)
            return
        ok, message = cli.send_text_ipc(text)
        if ok:
            self.connection_value.configure(text=f"Clipboard text queued · {len(text)} characters.")
        else:
            messagebox.showwarning("Clipboard", message, parent=self.root)

    def restart_service(self):
        self._run_background(cli.cmd_restart, "AirKeys restart requested.")

    def send_custom_shortcut(self):
        combo = self.custom_shortcut.get().strip()
        if not combo:
            messagebox.showinfo("Custom shortcut", "Enter a shortcut such as ctrl+shift+z.",
                                parent=self.root)
            return
        self.send_shortcut(combo)

    def run_diagnostics(self):
        if self._busy:
            return
        self._set_busy(True)
        def worker():
            output = io.StringIO()
            try:
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    code = cli.cmd_check()
                result = output.getvalue().strip() or "Bluetooth check completed."
                error = None
            except Exception as exc:
                code, result, error = 1, output.getvalue().strip(), str(exc)
            def finish():
                self._set_busy(False)
                if error:
                    result_text = f"{result}\\n\\n{error}"
                else:
                    result_text = result or ("Bluetooth check completed." if code == 0
                                             else "Bluetooth check failed.")
                dialog = tk.Toplevel(self.root)
                dialog.title("AirKeys · Bluetooth diagnostics")
                dialog.configure(bg=BG)
                dialog.geometry("650x440")
                box = tk.Text(dialog, bg="#0d1520", fg=TEXT, wrap="word",
                              relief="flat", padx=14, pady=14, font=("Consolas", 9))
                box.pack(fill="both", expand=True, padx=14, pady=14)
                box.insert("1.0", result_text)
                box.configure(state="disabled")
                ttk.Button(dialog, text="Close", command=dialog.destroy).pack(
                    anchor="e", padx=14, pady=(0, 14))
                self.refresh_status()
            self.root.after(0, finish)
        threading.Thread(target=worker, daemon=True).start()

    def send_shortcut(self, combo):
        ok, message = cli.send_shortcut_ipc(combo)
        if ok:
            self.connection_value.configure(text=f"Shortcut queued: {combo}")
        else:
            messagebox.showwarning("Shortcut", message, parent=self.root)

    def show_feature_help(self, feature):
        messagebox.showinfo(feature["help_title"], feature["help_text"], parent=self.root)

    def refresh_logs(self):
        try:
            with open(cli.LOG_FILE, "r", encoding="utf-8", errors="replace") as handle:
                lines = handle.readlines()[-250:]
            content = "".join(lines).strip() or "No AirKeys log entries yet."
        except OSError:
            content = "No AirKeys log file found yet. Start the service to create one."
        if hasattr(self, "log_view"):
            self.log_view.configure(state="normal")
            self.log_view.delete("1.0", "end")
            self.log_view.insert("1.0", content)
            self.log_view.see("end")
            self.log_view.configure(state="disabled")

    def refresh_status(self):
        if self._refresh_after_id is not None:
            try:
                self.root.after_cancel(self._refresh_after_id)
            except tk.TclError:
                pass
        self._refresh_after_id = None
        try:
            pid = cli.get_current_pid()
            state = cli.get_runtime_state() if pid else None
        except Exception:
            pid, state = None, None
        if not pid:
            self.status_value.configure(text="● OFF", fg=RED)
            self.connection_value.configure(text="Service stopped · Bluetooth keyboard is not advertising.")
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
        else:
            self.status_value.configure(text=f"● ON  ·  PID {pid}", fg=GREEN)
            self.stop_button.configure(state="normal")
            if state and state.get("connected"):
                host = state.get("subscriber_id") or f"{self.platform_name} device"
                connection = f"Connected · {host}"
            else:
                connection = "Advertising · Waiting for your phone to connect"
            forwarding = "Input forwarding active" if not state or state.get(
                "forwarding_enabled", True) else "Input forwarding paused (F12)"
            self.connection_value.configure(text=f"{connection}   ·   {forwarding}")
        if self._busy:
            self._set_busy(True)
        self._refresh_after_id = self.root.after(1600, self.refresh_status)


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
