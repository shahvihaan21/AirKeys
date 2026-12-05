#!/usr/bin/env python3
"""AirKeys laptop-side desktop control panel.

The UI uses Tkinter from the Python standard library and delegates all BLE/HID
operations to the existing CLI/service implementation.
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
SIDEBAR = "#101824"
PANEL = "#141f2d"
PANEL_ALT = "#1b2939"
BORDER = "#26374a"
TEXT = "#edf3fa"
MUTED = "#91a2b6"
ACCENT = "#75aaff"
ACCENT_DARK = "#244f86"
GREEN = "#50d6a0"
RED = "#ff7185"
AMBER = "#e8b86b"

PROFILES = {"Android": android, "iPhone": ios}


class AirKeysControlCenter:
    """Main laptop-side interface."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.platform_name: str | None = None
        self.current_page = "Overview"
        self._refresh_after_id = None
        self._action_busy = False

        root.title("AirKeys")
        root.geometry("1120x760")
        root.minsize(940, 650)
        root.configure(bg=BG)
        self._configure_style()
        self._build_shell()
        self._show_device_picker()
        self.refresh_status()

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Air.TButton", font=("Segoe UI", 9, "bold"), padding=(13, 9),
            background=PANEL_ALT, foreground=TEXT, borderwidth=0, focusthickness=0,
        )
        style.map("Air.TButton", background=[("active", "#2a4059"), ("disabled", "#1a2634")])
        style.configure(
            "Accent.TButton", font=("Segoe UI", 9, "bold"), padding=(16, 10),
            background=ACCENT_DARK, foreground="#ffffff", borderwidth=0,
        )
        style.map("Accent.TButton", background=[("active", "#3269aa"), ("disabled", "#26384c")])
        style.configure(
            "Danger.TButton", font=("Segoe UI", 9, "bold"), padding=(13, 9),
            background="#462532", foreground="#ffdce3", borderwidth=0,
        )
        style.map("Danger.TButton", background=[("active", "#633243")])
        style.configure(
            "Air.TCombobox", fieldbackground=PANEL_ALT, background=PANEL_ALT,
            foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER, padding=7,
        )
        style.map("Air.TCombobox", fieldbackground=[("readonly", PANEL_ALT)],
                  foreground=[("readonly", TEXT)])

    def _build_shell(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(shell, bg=SIDEBAR, width=224)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=SIDEBAR)
        brand.pack(fill="x", padx=22, pady=(25, 28))
        tk.Label(brand, text="A", bg=ACCENT_DARK, fg="#ffffff",
                 font=("Segoe UI", 17, "bold"), width=2, height=1).pack(side="left")
        brand_copy = tk.Frame(brand, bg=SIDEBAR)
        brand_copy.pack(side="left", padx=(10, 0))
        tk.Label(brand_copy, text="AirKeys", bg=SIDEBAR, fg=TEXT,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(brand_copy, text="DESKTOP CONTROL", bg=SIDEBAR, fg=MUTED,
                 font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(1, 0))

        tk.Label(self.sidebar, text="WORKSPACE", bg=SIDEBAR, fg="#64778d",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 9))
        self.nav_buttons = {}
        for page, glyph in (("Overview", "◫"), ("Features", "⌘")):
            button = tk.Button(
                self.sidebar, text=f"  {glyph}     {page}", anchor="w",
                command=lambda value=page: self.show_page(value),
                bg=SIDEBAR, fg=MUTED, activebackground=PANEL_ALT,
                activeforeground=TEXT, relief="flat", bd=0,
                font=("Segoe UI", 10, "bold"), padx=18, pady=12, cursor="hand2",
            )
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[page] = button

        tk.Frame(self.sidebar, bg=BORDER, height=1).pack(fill="x", padx=20, pady=20)
        tk.Label(self.sidebar, text="RECEIVER", bg=SIDEBAR, fg="#64778d",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 8))
        self.device_combo = ttk.Combobox(
            self.sidebar, values=list(PROFILES), state="disabled",
            style="Air.TCombobox", width=17,
        )
        self.device_combo.pack(fill="x", padx=17)
        self.device_combo.bind("<<ComboboxSelected>>", self._on_device_change)
        tk.Label(self.sidebar, text="Choose the phone or tablet\nreceiving keyboard input.",
                 bg=SIDEBAR, fg=MUTED, justify="left",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=20, pady=(9, 0))

        sidebar_bottom = tk.Frame(self.sidebar, bg=SIDEBAR)
        sidebar_bottom.pack(side="bottom", fill="x", padx=20, pady=20)
        tk.Frame(sidebar_bottom, bg=BORDER, height=1).pack(fill="x", pady=(0, 12))
        tk.Label(sidebar_bottom, text="Bluetooth LE  ·  HID", bg=SIDEBAR, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(sidebar_bottom, text="Local control panel", bg=SIDEBAR, fg="#64778d",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(3, 0))

        self.main = tk.Frame(shell, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.topbar = tk.Frame(self.main, bg=BG)
        self.topbar.pack(fill="x", padx=34, pady=(27, 20))
        self.page_title = tk.Label(self.topbar, text="Welcome to AirKeys", bg=BG,
                                   fg=TEXT, font=("Segoe UI", 22, "bold"))
        self.page_title.pack(anchor="w")
        self.page_subtitle = tk.Label(self.topbar, text="Your laptop is the keyboard.",
                                       bg=BG, fg=MUTED, font=("Segoe UI", 9))
        self.page_subtitle.pack(anchor="w", pady=(5, 0))
        self.page_area = tk.Frame(self.main, bg=BG)
        self.page_area.pack(fill="both", expand=True, padx=34, pady=(0, 28))

    def _set_header(self, title: str, subtitle: str):
        self.page_title.configure(text=title)
        self.page_subtitle.configure(text=subtitle)

    def _clear_page(self):
        for child in self.page_area.winfo_children():
            child.destroy()

    def _show_device_picker(self):
        self.platform_name = None
        self.device_combo.configure(state="disabled")
        self._set_header("Choose your receiver", "Select the device that will receive keyboard input.")
        self._clear_page()

        intro = tk.Frame(self.page_area, bg=BG)
        intro.pack(fill="x", pady=(30, 20))
        tk.Label(intro, text="One laptop. Your phone as a keyboard receiver.",
                 bg=BG, fg=TEXT, font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(intro, text="AirKeys will load the matching controls and guidance for your device.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(7, 0))

        cards = tk.Frame(self.page_area, bg=BG)
        cards.pack(fill="x", pady=(8, 0))
        for name, detail, symbol in (
            ("Android", "Android phone or tablet", "A"),
            ("iPhone", "Apple iPhone", "i"),
        ):
            card = tk.Frame(cards, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
            card.pack(side="left", fill="both", expand=True, padx=(0, 14), ipady=18)
            tk.Label(card, text=symbol, bg=PANEL_ALT, fg=ACCENT,
                     font=("Segoe UI", 22, "bold"), width=3, height=2).pack(anchor="w", padx=20, pady=(20, 14))
            tk.Label(card, text=name, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=20)
            tk.Label(card, text=detail, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", padx=20, pady=(5, 18))
            ttk.Button(card, text=f"Use {name}", style="Accent.TButton",
                       command=lambda value=name: self._select_platform(value)).pack(
                           anchor="w", padx=20, pady=(0, 20))

        note = tk.Frame(self.page_area, bg=PANEL_ALT)
        note.pack(fill="x", pady=(24, 0))
        tk.Label(note, text="You can switch receiver profiles later from the left sidebar.",
                 bg=PANEL_ALT, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=13)

    def _select_platform(self, platform_name: str):
        self.platform_name = platform_name
        self.device_combo.configure(state="readonly")
        self.device_combo.set(platform_name)
        self.show_page("Overview")

    def _on_device_change(self, _event=None):
        selected = self.device_combo.get()
        if selected in PROFILES:
            self.platform_name = selected
            self.show_page("Features")

    def show_page(self, page: str):
        if self.platform_name is None:
            self._show_device_picker()
            return
        self.current_page = page
        for name, button in self.nav_buttons.items():
            button.configure(
                bg=ACCENT_DARK if name == page else SIDEBAR,
                fg=TEXT if name == page else MUTED,
            )
        if page == "Features":
            self._set_header(
                f"{self.platform_name} features",
                "Tools and guidance available for the selected receiver.",
            )
            self._build_features()
        else:
            self._set_header("Control panel", "Monitor AirKeys and manage your laptop-to-device connection.")
            self._build_overview()

    def _card(self, parent, padx=0, pady=0):
        return tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)

    def _build_overview(self):
        self._clear_page()
        profile = PROFILES[self.platform_name]

        hero = self._card(self.page_area)
        hero.pack(fill="x", pady=(0, 16))
        top = tk.Frame(hero, bg=PANEL)
        top.pack(fill="x", padx=22, pady=(20, 8))
        tk.Label(top, text="AIRKEYS SERVICE", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.status_badge = tk.Label(top, text="CHECKING", bg=PANEL_ALT, fg=AMBER,
                                     font=("Segoe UI", 8, "bold"), padx=10, pady=5)
        self.status_badge.pack(side="right")
        self.status_title = tk.Label(hero, text="Checking service status…", bg=PANEL,
                                     fg=TEXT, font=("Segoe UI", 18, "bold"))
        self.status_title.pack(anchor="w", padx=22)
        self.status_detail = tk.Label(hero, text="Reading the local AirKeys service state.",
                                      bg=PANEL, fg=MUTED, font=("Segoe UI", 9))
        self.status_detail.pack(anchor="w", padx=22, pady=(6, 18))
        actions = tk.Frame(hero, bg=PANEL)
        actions.pack(fill="x", padx=22, pady=(0, 20))
        self.start_button = ttk.Button(actions, text="Start AirKeys", style="Accent.TButton",
                                       command=self.start_service)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="Stop service", style="Danger.TButton",
                                      command=self.stop_service)
        self.stop_button.pack(side="left", padx=(9, 0))
        ttk.Button(actions, text="Refresh status", style="Air.TButton",
                   command=self.refresh_status).pack(side="right")

        section = tk.Frame(self.page_area, bg=BG)
        section.pack(fill="x", pady=(0, 9))
        tk.Label(section, text="CONNECTION", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        connection = self._card(self.page_area)
        connection.pack(fill="x")
        row = tk.Frame(connection, bg=PANEL)
        row.pack(fill="x", padx=18, pady=17)
        tk.Label(row, text="⌁", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 23, "bold")).pack(side="left", padx=(0, 14))
        copy = tk.Frame(row, bg=PANEL)
        copy.pack(side="left", fill="x", expand=True)
        tk.Label(copy, text=f"Receiver profile · {profile.PLATFORM_NAME}",
                 bg=PANEL, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.connection_detail = tk.Label(copy, text="Waiting for service status…",
                                           bg=PANEL, fg=MUTED, font=("Segoe UI", 9))
        self.connection_detail.pack(anchor="w", pady=(4, 0))

        footer = tk.Frame(self.page_area, bg=BG)
        footer.pack(fill="x", pady=(20, 0))
        tk.Label(footer, text="QUICK ACCESS", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 9))
        quick = tk.Frame(footer, bg=BG)
        quick.pack(fill="x")
        for label, detail in (("Clipboard", "Send copied text"), ("Device features", "Keyboard, voice and emoji")):
            item = self._card(quick)
            item.pack(side="left", fill="both", expand=True, padx=(0, 12), ipady=12)
            tk.Label(item, text=label, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=15, pady=(10, 3))
            tk.Label(item, text=detail, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 8)).pack(anchor="w", padx=15, pady=(0, 10))
            item.bind("<Button-1>", lambda _e: self.show_page("Features"))

    def _build_features(self):
        self._clear_page()
        profile = PROFILES[self.platform_name]
        tk.Label(self.page_area, text="DEVICE FUNCTIONALITY", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 12))
        grid = tk.Frame(self.page_area, bg=BG)
        grid.pack(fill="both", expand=True)
        for index, feature in enumerate(profile.FEATURES):
            row, col = divmod(index, 2)
            card = self._card(grid)
            card.grid(row=row, column=col, sticky="nsew",
                      padx=(0, 12 if col == 0 else 0), pady=(0, 12))
            grid.grid_columnconfigure(col, weight=1, uniform="feature")
            grid.grid_rowconfigure(row, weight=1, uniform="feature")
            inner = tk.Frame(card, bg=PANEL)
            inner.pack(fill="both", expand=True, padx=18, pady=17)
            marker = {"onscreen": "⌨", "clipboard": "▤", "voice": "◉", "emoji": "☺"}.get(feature["id"], "•")
            tk.Label(inner, text=marker, bg=PANEL_ALT, fg=ACCENT,
                     font=("Segoe UI", 18, "bold"), width=3, height=1).pack(anchor="w", pady=(0, 13))
            tk.Label(inner, text=feature["title"], bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 12, "bold")).pack(anchor="w")
            tk.Label(inner, text=feature["description"], bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9), wraplength=300, justify="left").pack(
                         anchor="w", fill="x", pady=(7, 15))
            if feature["id"] == "clipboard":
                action = self.send_clipboard
            else:
                action = lambda item=feature: self.show_feature_help(item)
            ttk.Button(inner, text=feature["button"], style="Air.TButton",
                       command=action).pack(anchor="w")
        note = tk.Label(
            self.page_area,
            text="Note: the phone's operating system controls its software keyboard, dictation and emoji panel. "
                 "AirKeys provides guidance; generic Bluetooth HID cannot force those system panels open.",
            bg=BG, fg=MUTED, font=("Segoe UI", 8), wraplength=790, justify="left",
        )
        note.pack(anchor="w", pady=(5, 0))

    def _set_service_display(self, running: bool, pid=None, state=None):
        if not hasattr(self, "status_badge"):
            return
        if not running:
            self.status_badge.configure(text="● OFFLINE", bg="#3b202b", fg=RED)
            self.status_title.configure(text="AirKeys is stopped")
            self.status_detail.configure(text="Start the service to advertise your laptop as a Bluetooth keyboard.")
            self.connection_detail.configure(text="No active AirKeys service.")
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            return

        self.status_badge.configure(text="● RUNNING", bg="#18392f", fg=GREEN)
        self.status_title.configure(text="Your keyboard is ready")
        if state and state.get("connected"):
            host = state.get("subscriber_id") or f"{self.platform_name} device"
            connection = f"Connected to {host}"
        else:
            connection = "Advertising over Bluetooth · Waiting for your device"
        forwarding = "Input forwarding is active" if not state or state.get("forwarding_enabled", True) else "Input forwarding is paused · F12 to resume"
        self.status_detail.configure(text=f"{connection}  ·  {forwarding}")
        self.connection_detail.configure(text=f"{connection}. Process ID: {pid}.")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")

    def refresh_status(self):
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if hasattr(self, "status_badge"):
            self._set_service_display(bool(pid), pid, state)
        if self._refresh_after_id is not None:
            try:
                self.root.after_cancel(self._refresh_after_id)
            except tk.TclError:
                pass
        self._refresh_after_id = self.root.after(1800, self.refresh_status)

    def _run_service_action(self, action, label):
        if self._action_busy:
            return
        self._action_busy = True
        if hasattr(self, "status_title"):
            self.status_title.configure(text=label)
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="disabled")

        def worker():
            output = io.StringIO()
            error = None
            code = 1
            try:
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    code = action()
            except Exception as exc:
                error = str(exc)
            result = (code, output.getvalue().strip(), error)
            self.root.after(0, lambda: self._finish_service_action(result))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_service_action(self, result):
        self._action_busy = False
        code, output, error = result
        if error:
            messagebox.showerror("AirKeys", error, parent=self.root)
        elif code != 0:
            messagebox.showwarning("AirKeys", output or "The operation could not be completed.", parent=self.root)
        self.refresh_status()

    def start_service(self):
        self._run_service_action(cli.cmd_on, "Starting AirKeys…")

    def stop_service(self):
        self._run_service_action(cli.cmd_off, "Stopping AirKeys…")

    def send_clipboard(self):
        if self.platform_name is None:
            return
        try:
            text = cli.get_clipboard_text()
            if not text:
                messagebox.showinfo("Clipboard", "The Windows clipboard does not contain plain text.",
                                    parent=self.root)
                return
            ok, detail = cli.send_text_ipc(text)
            if ok:
                messagebox.showinfo("Clipboard", "Clipboard text sent to the connected device.",
                                    parent=self.root)
            else:
                messagebox.showwarning("Clipboard", detail, parent=self.root)
        except Exception as exc:
            messagebox.showerror("Clipboard", str(exc), parent=self.root)
        self.refresh_status()

    def show_feature_help(self, feature):
        messagebox.showinfo(feature["help_title"], feature["help_text"], parent=self.root)


def main():
    if sys.platform != "win32":
        print("AirKeys Control Center requires Windows 10/11.")
        raise SystemExit(1)
    if len(sys.argv) > 1 and sys.argv[1] == "__service__":
        cli.main()
        raise SystemExit(0)
    root = tk.Tk()
    AirKeysControlCenter(root)
    root.mainloop()


if __name__ == "__main__":
    main()
