#!/usr/bin/env python3
"""AirKeys desktop control centre (Windows 10/11)."""
from __future__ import annotations

import contextlib
import io
import sys
import tkinter as tk
from tkinter import messagebox, ttk

import cli

# The packaged GUI executable also hosts the background BLE service process.
# cli.cmd_on() relaunches this executable with the internal __service__ argument.
if len(sys.argv) > 1 and sys.argv[1] == "__service__":
    cli.main()
    raise SystemExit(0)


BG = "#10151d"
PANEL = "#171f2b"
PANEL_ALT = "#1d2938"
TEXT = "#edf2f7"
MUTED = "#9aa9ba"
ACCENT = "#75a7ff"
GREEN = "#5bd49a"
RED = "#ff7777"
BORDER = "#2a3748"


class AirKeysControlCenter:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("AirKeys Control Center")
        self.root.geometry("800x760")
        self.root.minsize(720, 680)
        self.root.configure(bg=BG)
        self._refresh_after_id = None
        self._configure_style()
        self._build()
        self.refresh_status()

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL_ALT, foreground=MUTED,
                        padding=(20, 11), borderwidth=0, font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", PANEL)],
                  foreground=[("selected", TEXT)])
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED,
                        font=("Segoe UI", 9))
        style.configure("PanelTitle.TLabel", background=PANEL, foreground=TEXT,
                        font=("Segoe UI", 12, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(13, 9),
                        background=PANEL_ALT, foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#2a3a50"), ("disabled", "#202a36")])
        style.configure("Accent.TButton", background="#2e67bd", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#3979d6")])
        style.configure("Danger.TButton", background="#512c36", foreground="#ffdce1")
        style.map("Danger.TButton", background=[("active", "#713746")])

    def _build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 12))
        tk.Label(header, text="AirKeys", bg=BG, fg=TEXT,
                 font=("Segoe UI", 23, "bold")).pack(anchor="w")
        tk.Label(header, text="WIRELESS KEYBOARD CONTROL CENTER",
                 bg=BG, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(1, 0))

        self.status_card = tk.Frame(self.root, bg=PANEL, highlightbackground=BORDER,
                                    highlightthickness=1)
        self.status_card.pack(fill="x", padx=28, pady=(4, 18))
        top = tk.Frame(self.status_card, bg=PANEL)
        top.pack(fill="x", padx=18, pady=(14, 4))
        tk.Label(top, text="SERVICE STATUS", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.status_value = tk.Label(top, text="Checking…", bg=PANEL, fg=ACCENT,
                                     font=("Segoe UI", 11, "bold"))
        self.status_value.pack(side="right")
        self.connection_value = tk.Label(self.status_card, text="Reading connection state…",
                                          bg=PANEL, fg=TEXT, font=("Segoe UI", 10))
        self.connection_value.pack(anchor="w", padx=18, pady=(2, 14))

        controls = tk.Frame(self.status_card, bg=PANEL)
        controls.pack(fill="x", padx=18, pady=(0, 15))
        ttk.Button(controls, text="Start AirKeys", style="Accent.TButton",
                   command=self.start_service).pack(side="left")
        ttk.Button(controls, text="Stop", style="Danger.TButton",
                   command=self.stop_service).pack(side="left", padx=(8, 0))
        ttk.Button(controls, text="Refresh", command=self.refresh_status).pack(side="right")

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        self.android_tab = tk.Frame(self.tabs, bg=BG)
        self.iphone_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.android_tab, text="  Android  ")
        self.tabs.add(self.iphone_tab, text="  iPhone  ")
        self._build_android_tab()
        self._build_iphone_tab()

    def _section_intro(self, parent, title, subtitle):
        tk.Label(parent, text=title, bg=BG, fg=TEXT,
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(18, 3))
        tk.Label(parent, text=subtitle, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9), wraplength=650, justify="left").pack(anchor="w", pady=(0, 14))

    def _action_card(self, parent, title, description, button_text, command, note=None):
        card = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x", pady=5)
        body = tk.Frame(card, bg=PANEL)
        body.pack(fill="x", padx=15, pady=12)
        text_area = tk.Frame(body, bg=PANEL)
        text_area.pack(side="left", fill="x", expand=True)
        tk.Label(text_area, text=title, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(text_area, text=description, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9), wraplength=440, justify="left").pack(anchor="w", pady=(3, 0))
        ttk.Button(body, text=button_text, command=command).pack(side="right", padx=(12, 0))
        if note:
            tk.Label(card, text=note, bg=PANEL, fg=MUTED, font=("Segoe UI", 8),
                     wraplength=640, justify="left").pack(anchor="w", padx=15, pady=(0, 10))

    def _build_android_tab(self):
        self._section_intro(self.android_tab, "Android functionality",
                            "Existing AirKeys controls remain available here.")
        row = tk.Frame(self.android_tab, bg=BG)
        row.pack(fill="x", pady=(0, 8))
        for label, combo in [("Copy", "ctrl+c"), ("Paste", "ctrl+v"),
                             ("Cut", "ctrl+x"), ("Select all", "ctrl+a"),
                             ("Undo", "ctrl+z")]:
            ttk.Button(row, text=label, command=lambda c=combo: self.send_shortcut(c)).pack(
                side="left", padx=(0, 6))
        self._action_card(self.android_tab, "Clipboard",
                          "Send plain text from the Windows clipboard to the connected device.",
                          "Send clipboard", self.send_clipboard)

    def _build_iphone_tab(self):
        self._section_intro(self.iphone_tab, "iPhone functionality",
                            "A focused set of four iPhone controls. AirKeys acts as a Bluetooth keyboard; iOS controls some system UI itself.")
        self._action_card(
            self.iphone_tab, "On-screen keyboard",
            "Learn how to show or switch back to the iPhone software keyboard while an external keyboard is connected.",
            "How it works", self.show_onscreen_help)
        self._action_card(
            self.iphone_tab, "Clipboard",
            "Send the current Windows clipboard text to the iPhone through the active AirKeys connection.",
            "Send clipboard", self.send_clipboard,
            "One-way transfer: Windows → iPhone. AirKeys cannot read the iPhone clipboard.")
        self._action_card(
            self.iphone_tab, "Voice input",
            "Dictation is controlled by iOS and your iPhone keyboard settings. AirKeys cannot launch Siri or Dictation remotely.",
            "Dictation help", self.show_voice_help)
        self._action_card(
            self.iphone_tab, "Emoji keyboard",
            "Use the iPhone keyboard's own language/emoji switch. A remote HID shortcut is not enabled until verified on your iPhone 13.",
            "Emoji help", self.show_emoji_help)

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

    def send_shortcut(self, combo):
        self._run_cli_action(lambda: 0 if cli.send_shortcut_ipc(combo)[0] else 1,
                             f"Shortcut sent: {combo}")

    def send_clipboard(self):
        text = cli.get_clipboard_text()
        if not text:
            messagebox.showinfo("Clipboard", "The Windows clipboard does not contain plain text.", parent=self.root)
            return
        ok, message = cli.send_text_ipc(text)
        if ok:
            self.connection_value.configure(text="Clipboard text sent to the connected device.")
        else:
            messagebox.showwarning("Clipboard", message, parent=self.root)
        self.refresh_status()

    def show_onscreen_help(self):
        messagebox.showinfo(
            "On-screen keyboard",
            "iOS controls the software keyboard when a Bluetooth keyboard is connected. "
            "AirKeys cannot force the iPhone keyboard to appear through a standard HID command.\n\n"
            "On your iPhone, use the keyboard control shown by iOS (when available), or disconnect "
            "the external keyboard temporarily to return to the software keyboard.",
            parent=self.root)

    def show_voice_help(self):
        messagebox.showinfo(
            "Voice input",
            "Dictation must be enabled on the iPhone.\n\n"
            "On iPhone, open Settings → General → Keyboard and enable Enable Dictation. "
            "Then use the microphone control on the iPhone's software keyboard when it is visible.\n\n"
            "AirKeys does not remotely activate the microphone or Siri.",
            parent=self.root)

    def show_emoji_help(self):
        messagebox.showinfo(
            "Emoji keyboard",
            "Use the Globe / Emoji key on the iPhone's on-screen keyboard to switch to Emoji. "
            "If the software keyboard is hidden, bring it back using iOS controls first.\n\n"
            "AirKeys does not send an unverified emoji-switch shortcut. We can enable a direct "
            "shortcut after it has been tested on your iPhone 13 and iOS version.",
            parent=self.root)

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
            self.connection_value.configure(text="AirKeys is off. Start the service to advertise the Bluetooth keyboard.")
        else:
            self.status_value.configure(text=f"● RUNNING  ·  PID {pid}", fg=GREEN)
            if state and state.get("connected"):
                host = state.get("subscriber_id") or "iPhone / Android device"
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
    root = tk.Tk()
    AirKeysControlCenter(root)
    root.mainloop()


if __name__ == "__main__":
    main()
