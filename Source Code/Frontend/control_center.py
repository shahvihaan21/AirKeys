#!/usr/bin/env python3
"""Modern laptop-side AirKeys control center.

The frontend owns presentation only. BLE/HID work remains in cli.py and src/.
"""
from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import cli
from app.platforms import android, ios

PROFILES = {"Android": android, "iPhone": ios}
C = {
    "bg": "#080b12", "sidebar": "#0d121c", "surface": "#111a27",
    "surface2": "#172335", "line": "#233247", "text": "#eef4ff",
    "muted": "#8798ae", "blue": "#718cff", "blue2": "#263a73",
    "green": "#38d996", "red": "#ff667d", "amber": "#f2bd63",
}

class AirKeysControlCenter:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.platform_name = None
        self.page = "Overview"
        self.events = queue.Queue()
        self.busy = False
        self.root.title("AirKeys · Control Center")
        self.root.geometry("1180x780")
        self.root.minsize(980, 680)
        self.root.configure(bg=C["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._style()
        self._shell()
        self._picker()
        self.root.after(120, self._drain_events)
        self.root.after(1000, self._poll_status)

    def _style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Air.TButton", background=C["surface2"], foreground=C["text"],
                    borderwidth=0, padding=(15, 10), font=("Segoe UI", 9, "bold"))
        s.map("Air.TButton", background=[("active", "#263a55"), ("disabled", "#18202c")])
        s.configure("Primary.TButton", background=C["blue2"], foreground="white",
                    borderwidth=0, padding=(17, 11), font=("Segoe UI", 9, "bold"))
        s.map("Primary.TButton", background=[("active", "#354e96"), ("disabled", "#202b43")])
        s.configure("Danger.TButton", background="#492331", foreground="#ffdce3",
                    borderwidth=0, padding=(15, 10), font=("Segoe UI", 9, "bold"))
        s.map("Danger.TButton", background=[("active", "#693044")])
        s.configure("Air.TCombobox", fieldbackground=C["surface2"], background=C["surface2"],
                    foreground=C["text"], arrowcolor=C["text"], bordercolor=C["line"], padding=8)
        s.map("Air.TCombobox", fieldbackground=[("readonly", C["surface2"])],
              foreground=[("readonly", C["text"])])

    def _shell(self):
        shell = tk.Frame(self.root, bg=C["bg"]); shell.pack(fill="both", expand=True)
        self.side = tk.Frame(shell, bg=C["sidebar"], width=218)
        self.side.pack(side="left", fill="y"); self.side.pack_propagate(False)
        brand = tk.Frame(self.side, bg=C["sidebar"]); brand.pack(fill="x", padx=22, pady=(26, 34))
        tk.Label(brand, text="A", bg=C["blue2"], fg="white", width=2,
                 font=("Segoe UI", 19, "bold"), pady=4).pack(side="left")
        b = tk.Frame(brand, bg=C["sidebar"]); b.pack(side="left", padx=11)
        tk.Label(b, text="AirKeys", bg=C["sidebar"], fg=C["text"],
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(b, text="CONTROL CENTER", bg=C["sidebar"], fg=C["muted"],
                 font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(2, 0))
        self.nav = {}
        tk.Label(self.side, text="WORKSPACE", bg=C["sidebar"], fg="#62748c",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 10))
        for name, glyph in (("Overview", "◫"), ("Features", "⌘"), ("Activity", "≋")):
            w = tk.Button(self.side, text=f"  {glyph}    {name}", anchor="w", relief="flat",
                          bd=0, cursor="hand2", padx=18, pady=13, font=("Segoe UI", 10, "bold"),
                          bg=C["sidebar"], fg=C["muted"], activebackground=C["surface2"],
                          activeforeground=C["text"], command=lambda n=name: self.show_page(n))
            w.pack(fill="x", padx=10, pady=2); self.nav[name] = w
        tk.Frame(self.side, bg=C["line"], height=1).pack(fill="x", padx=20, pady=20)
        tk.Label(self.side, text="RECEIVER PROFILE", bg=C["sidebar"], fg="#62748c",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 8))
        self.receiver = ttk.Combobox(self.side, values=list(PROFILES), state="disabled", style="Air.TCombobox")
        self.receiver.pack(fill="x", padx=17)
        self.receiver.bind("<<ComboboxSelected>>", self._receiver_changed)
        tk.Label(self.side, text="Android and iPhone have separate guidance. Switch profiles at any time.",
                 bg=C["sidebar"], fg=C["muted"], justify="left", wraplength=175,
                 font=("Segoe UI", 8)).pack(anchor="w", padx=20, pady=(10, 0))
        bottom = tk.Frame(self.side, bg=C["sidebar"]); bottom.pack(side="bottom", fill="x", padx=20, pady=20)
        tk.Frame(bottom, bg=C["line"], height=1).pack(fill="x", pady=(0, 12))
        tk.Label(bottom, text="BLUETOOTH LE  ·  HID", bg=C["sidebar"], fg=C["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.main = tk.Frame(shell, bg=C["bg"]); self.main.pack(side="left", fill="both", expand=True)
        head = tk.Frame(self.main, bg=C["bg"]); head.pack(fill="x", padx=34, pady=(28, 22))
        self.title = tk.Label(head, text="AirKeys", bg=C["bg"], fg=C["text"], font=("Segoe UI", 23, "bold"))
        self.title.pack(anchor="w")
        self.subtitle = tk.Label(head, text="Your laptop keyboard, wirelessly connected.", bg=C["bg"],
                                 fg=C["muted"], font=("Segoe UI", 9))
        self.subtitle.pack(anchor="w", pady=(5, 0))
        self.body = tk.Frame(self.main, bg=C["bg"]); self.body.pack(fill="both", expand=True, padx=34, pady=(0, 28))

    def _card(self, parent, **kwargs):
        return tk.Frame(parent, bg=C["surface"], highlightbackground=C["line"], highlightthickness=1, **kwargs)

    def _picker(self):
        self.platform_name = None; self.receiver.configure(state="disabled")
        self.title.configure(text="Choose your receiver")
        self.subtitle.configure(text="Select the phone that will receive keyboard input.")
        self._clear()
        tk.Label(self.body, text="One keyboard. Two platforms.", bg=C["bg"], fg=C["text"],
                 font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(24, 8))
        tk.Label(self.body, text="AirKeys will load the matching functionality and setup guidance.",
                 bg=C["bg"], fg=C["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 24))
        row = tk.Frame(self.body, bg=C["bg"]); row.pack(fill="x")
        for name, desc, glyph in (("Android", "Android phone or tablet", "A"), ("iPhone", "Apple iPhone", "i")):
            card = self._card(row); card.pack(side="left", fill="both", expand=True, padx=(0, 14), ipady=20)
            tk.Label(card, text=glyph, bg=C["surface2"], fg=C["blue"], width=3, pady=8,
                     font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=22, pady=(22, 16))
            tk.Label(card, text=name, bg=C["surface"], fg=C["text"],
                     font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=22)
            tk.Label(card, text=desc, bg=C["surface"], fg=C["muted"],
                     font=("Segoe UI", 9)).pack(anchor="w", padx=22, pady=(5, 20))
            ttk.Button(card, text=f"Continue with {name}", style="Primary.TButton",
                       command=lambda n=name: self._select_receiver(n)).pack(anchor="w", padx=22, pady=(0, 22))

    def _select_receiver(self, name):
        self.platform_name = name; self.receiver.configure(state="readonly"); self.receiver.set(name)
        self.show_page("Overview")

    def _receiver_changed(self, _event=None):
        name = self.receiver.get()
        if name in PROFILES:
            self.platform_name = name; self.show_page("Overview")

    def _clear(self):
        for child in self.body.winfo_children(): child.destroy()

    def show_page(self, page):
        if not self.platform_name: return self._picker()
        self.page = page
        for n, w in self.nav.items(): w.configure(bg=C["blue2"] if n == page else C["sidebar"], fg=C["text"] if n == page else C["muted"])
        self._clear()
        if page == "Features": self._features()
        elif page == "Activity": self._activity()
        else: self._overview()

    def _section(self, parent, text):
        tk.Label(parent, text=text.upper(), bg=C["bg"], fg=C["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 10))

    def _overview(self):
        self.title.configure(text="Overview")
        self.subtitle.configure(text=f"{self.platform_name} receiver · manage your Bluetooth keyboard session")
        hero = self._card(self.body); hero.pack(fill="x", pady=(0, 20))
        top = tk.Frame(hero, bg=C["surface"]); top.pack(fill="x", padx=22, pady=(20, 10))
        tk.Label(top, text="AIRKEYS SERVICE", bg=C["surface"], fg=C["muted"],
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self.badge = tk.Label(top, text="CHECKING", bg=C["surface2"], fg=C["amber"],
                              padx=12, pady=6, font=("Segoe UI", 8, "bold")); self.badge.pack(side="right")
        self.status_title = tk.Label(hero, text="Checking service…", bg=C["surface"], fg=C["text"],
                                     font=("Segoe UI", 19, "bold")); self.status_title.pack(anchor="w", padx=22)
        self.status_detail = tk.Label(hero, text="Reading verified local service state.", bg=C["surface"],
                                      fg=C["muted"], font=("Segoe UI", 9)); self.status_detail.pack(anchor="w", padx=22, pady=(7, 18))
        actions = tk.Frame(hero, bg=C["surface"]); actions.pack(fill="x", padx=22, pady=(0, 20))
        self.start_btn = ttk.Button(actions, text="Start AirKeys", style="Primary.TButton", command=self.start)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(actions, text="Stop service", style="Danger.TButton", command=self.stop)
        self.stop_btn.pack(side="left", padx=(10, 0))
        ttk.Button(actions, text="Refresh", style="Air.TButton", command=self.refresh).pack(side="right")
        self._section(self.body, "Connection diagnostics")
        grid = tk.Frame(self.body, bg=C["bg"]); grid.pack(fill="x")
        self._metric(grid, "RECEIVER", self.platform_name, 0, 0)
        self.connection_value = self._metric(grid, "BLUETOOTH LINK", "Checking…", 0, 1)
        self.pid_value = self._metric(grid, "SERVICE PROCESS", "—", 1, 0)
        self.delivery_value = self._metric(grid, "HID DELIVERY", "—", 1, 1)
        for col in range(2): grid.grid_columnconfigure(col, weight=1, uniform="metrics")
        self.refresh()

    def _metric(self, parent, label, value, row, col):
        card = self._card(parent); card.grid(row=row, column=col, sticky="nsew", padx=(0, 12 if col == 0 else 0), pady=(0, 12))
        tk.Label(card, text=label, bg=C["surface"], fg=C["muted"], font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=17, pady=(15, 6))
        v = tk.Label(card, text=value, bg=C["surface"], fg=C["text"], font=("Segoe UI", 11, "bold"))
        v.pack(anchor="w", padx=17, pady=(0, 15)); return v

    def _features(self):
        self.title.configure(text=f"{self.platform_name} features")
        self.subtitle.configure(text="Platform-specific tools and practical guidance")
        self._section(self.body, "Device functionality")
        grid = tk.Frame(self.body, bg=C["bg"]); grid.pack(fill="both", expand=True)
        for i, feature in enumerate(PROFILES[self.platform_name].FEATURES):
            row, col = divmod(i, 2); card = self._card(grid)
            card.grid(row=row, column=col, sticky="nsew", padx=(0, 12 if col == 0 else 0), pady=(0, 12))
            grid.grid_columnconfigure(col, weight=1, uniform="feature"); grid.grid_rowconfigure(row, weight=1, uniform="feature")
            inner = tk.Frame(card, bg=C["surface"]); inner.pack(fill="both", expand=True, padx=19, pady=18)
            glyph = {"onscreen":"⌨", "clipboard":"▤", "voice":"◉", "emoji":"☺"}.get(feature["id"], "•")
            tk.Label(inner, text=glyph, bg=C["surface2"], fg=C["blue"], width=3, pady=7,
                     font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(0, 13))
            tk.Label(inner, text=feature["title"], bg=C["surface"], fg=C["text"],
                     font=("Segoe UI", 12, "bold")).pack(anchor="w")
            tk.Label(inner, text=feature["description"], bg=C["surface"], fg=C["muted"],
                     font=("Segoe UI", 9), wraplength=330, justify="left").pack(anchor="w", fill="x", pady=(7, 16))
            command = self.send_clipboard if feature["id"] == "clipboard" else lambda f=feature: self.help(f)
            ttk.Button(inner, text=feature["button"], style="Air.TButton", command=command).pack(anchor="w")
        tk.Label(self.body, text="System keyboard, dictation and emoji panels remain controlled by Android/iOS. AirKeys cannot force them open over generic BLE HID.",
                 bg=C["bg"], fg=C["muted"], wraplength=850, justify="left", font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

    def _activity(self):
        self.title.configure(text="Activity & diagnostics")
        self.subtitle.configure(text="Live service state and recent AirKeys logs")
        self._section(self.body, "Recent activity")
        self.log_box = tk.Text(self.body, bg=C["surface"], fg=C["text"], insertbackground=C["text"],
                               relief="flat", bd=0, font=("Consolas", 9), wrap="word", padx=16, pady=14)
        self.log_box.pack(fill="both", expand=True)
        ttk.Button(self.body, text="Reload logs", style="Air.TButton", command=self.load_logs).pack(anchor="e", pady=(12, 0))
        self.load_logs()

    def load_logs(self):
        if not hasattr(self, "log_box") or not self.log_box.winfo_exists(): return
        try:
            with open(cli.LOG_FILE, "r", encoding="utf-8", errors="replace") as f: content = "".join(f.readlines()[-180:])
        except OSError: content = "No AirKeys log file found yet. Start the service to create one."
        self.log_box.configure(state="normal"); self.log_box.delete("1.0", "end"); self.log_box.insert("1.0", content); self.log_box.configure(state="disabled")

    def _snapshot(self):
        pid = cli.get_current_pid()
        state = cli.get_runtime_state() if pid else None
        if state and state.get("pid") not in (None, pid): state = None
        return pid, state

    def refresh(self):
        if self.page != "Overview" or not hasattr(self, "badge"): return
        pid, state = self._snapshot()
        if not pid:
            self.badge.configure(text="● OFFLINE", bg="#3b202b", fg=C["red"])
            self.status_title.configure(text="AirKeys is stopped")
            self.status_detail.configure(text="Start the service to advertise this laptop as a Bluetooth keyboard.")
            self.connection_value.configure(text="Not running", fg=C["muted"])
            self.pid_value.configure(text="No active process")
            self.delivery_value.configure(text="No reports sent")
            self.start_btn.configure(state="normal"); self.stop_btn.configure(state="disabled")
            return
        connected = bool(state and state.get("connected"))
        self.badge.configure(text="● RUNNING", bg="#163a31", fg=C["green"])
        self.status_title.configure(text="Connected and ready" if connected else "Advertising · waiting for device")
        forwarding = bool(state.get("forwarding_enabled", True)) if state else True
        self.status_detail.configure(text="Input forwarding active" if forwarding else "Input forwarding paused · F12 to resume")
        self.connection_value.configure(text=(state.get("subscriber_id") or "Connected") if connected else "Advertising · not subscribed", fg=C["green"] if connected else C["amber"])
        self.pid_value.configure(text=f"PID {pid}")
        sent = state.get("reports_sent", 0) if state else 0; failed = state.get("reports_failed", 0) if state else 0
        self.delivery_value.configure(text=f"{sent} delivered · {failed} failed")
        self.start_btn.configure(state="disabled"); self.stop_btn.configure(state="normal")

    def _poll_status(self):
        if self.root.winfo_exists():
            self.refresh(); self.root.after(1000, self._poll_status)

    def _service_action(self, fn, label):
        if self.busy: return
        self.busy = True
        if hasattr(self, "status_title"): self.status_title.configure(text=label)
        self.start_btn.configure(state="disabled"); self.stop_btn.configure(state="disabled")
        def work():
            try: code = fn(); result = (code, None)
            except Exception as exc: result = (1, str(exc))
            self.events.put(result)
        threading.Thread(target=work, name="AirKeys-Service-Action", daemon=True).start()

    def _drain_events(self):
        try:
            while True:
                code, error = self.events.get_nowait(); self.busy = False
                if error: messagebox.showerror("AirKeys", error, parent=self.root)
                elif code: messagebox.showwarning("AirKeys", "The service operation failed. Open Activity to inspect airkeys.log.", parent=self.root)
                self.refresh()
        except queue.Empty: pass
        if self.root.winfo_exists(): self.root.after(120, self._drain_events)

    def start(self): self._service_action(cli.cmd_on, "Starting Bluetooth service…")
    def stop(self): self._service_action(cli.cmd_off, "Stopping service and releasing keys…")

    def send_clipboard(self):
        pid, state = self._snapshot()
        if not pid:
            messagebox.showwarning("AirKeys is offline", "Start AirKeys before sending clipboard text.", parent=self.root)
            return
        if not state or not state.get("connected"):
            messagebox.showwarning(
                "No connected receiver",
                "AirKeys is running, but no phone is subscribed. Pair/connect your phone over Bluetooth first.",
                parent=self.root,
            )
            return
        text = cli.get_clipboard_text()
        if not text:
            messagebox.showinfo("Clipboard", "No plain text was found in the Windows clipboard.", parent=self.root)
            return
        ok, detail = cli.send_text_ipc(text)
        if ok:
            messagebox.showinfo("Clipboard", f"Clipboard queued for transfer ({len(text)} characters).", parent=self.root)
        else:
            messagebox.showwarning("Clipboard not sent", detail, parent=self.root)

    def help(self, feature): messagebox.showinfo(feature["help_title"], feature["help_text"], parent=self.root)

    def close(self):
        self.root.destroy()

def main():
    if sys.platform != "win32":
        raise SystemExit("AirKeys Control Center requires Windows 10/11.")
    if len(sys.argv) > 1 and sys.argv[1] == "__service__":
        cli.main(); return
    root = tk.Tk(); AirKeysControlCenter(root); root.mainloop()

if __name__ == "__main__": main()
