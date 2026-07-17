"""Tkinter desktop GUI for TP-Link Extender Inspector."""
from __future__ import annotations

import os
import queue
import sys
import threading
import traceback

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except Exception as tk_import_error:  # pragma: no cover - environment dependent
    raise SystemExit(
        "Tkinter is not available in this Python installation.\n\n"
        "Install the OS Tk package, then rerun the GUI. Common packages:\n"
        "  Debian/Ubuntu/Raspberry Pi OS: sudo apt install python3-tk\n"
        "  Fedora:                    sudo dnf install python3-tkinter\n"
        "  Arch:                      sudo pacman -S tk\n"
        "  openSUSE:                  sudo zypper install python3-tk\n\n"
        "You can check it with: python3 -m tkinter"
    ) from tk_import_error


def missing_dependency_message(exc: BaseException) -> str:
    text = str(exc)
    return (
        "A required dependency is missing or failed to import.\n\n"
        f"Error: {text}\n\n"
        "From the project folder run:\n"
        "  python3 -m venv .venv\n"
        "  source .venv/bin/activate\n"
        "  python3 -m pip install -r requirements.txt\n\n"
        "For the GUI, Tkinter also needs to exist in your system Python. Check with:\n"
        "  python3 -m tkinter\n\n"
        "Linux Tk packages:\n"
        "  Debian/Ubuntu/Raspberry Pi OS: sudo apt install python3-tk\n"
        "  Fedora:                    sudo dnf install python3-tkinter\n"
        "  Arch:                      sudo pacman -S tk\n"
    )


class InspectorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TP-Link Extender Inspector")
        self.geometry("1120x760")
        self.minsize(900, 620)
        self.queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.worker: threading.Thread | None = None
        self._build_style()
        self._build_ui()
        self.after(100, self._drain_queue)

    def _build_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("TkDefaultFont", 18, "bold"))
        style.configure("Subtle.TLabel", foreground="#5c6670")
        style.configure("Action.TButton", padding=(10, 6))
        style.configure("Danger.TCheckbutton", foreground="#9a3412")

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=16)
        root.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(root)
        header.pack(fill=tk.X)
        ttk.Label(header, text="TP-Link Extender Inspector", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            header,
            text="Read-only LAN inspector for TP-Link RE-series extenders. Secrets are redacted by default.",
            style="Subtle.TLabel",
        ).pack(anchor=tk.W, pady=(2, 10))

        connection = ttk.LabelFrame(root, text="Connection", padding=12)
        connection.pack(fill=tk.X, pady=(0, 12))
        connection.columnconfigure(1, weight=1)

        ttk.Label(connection, text="Extender IPs").grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=4)
        self.ip_var = tk.StringVar(value="")
        ttk.Entry(connection, textvariable=self.ip_var).grid(row=0, column=1, sticky=tk.EW, pady=4)
        ttk.Label(connection, text="comma-separated, e.g. 192.168.1.121", style="Subtle.TLabel").grid(row=0, column=2, sticky=tk.W, padx=(8, 0))

        ttk.Label(connection, text="Password").grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=4)
        self.password_var = tk.StringVar()
        ttk.Entry(connection, textvariable=self.password_var, show="*").grid(row=1, column=1, sticky=tk.EW, pady=4)

        toggles = ttk.Frame(connection)
        toggles.grid(row=2, column=1, sticky=tk.W, pady=(6, 0))
        self.show_secrets_var = tk.BooleanVar(value=False)
        self.debug_var = tk.BooleanVar(value=False)
        self.allow_public_var = tk.BooleanVar(value=False)
        self.decode_hex_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toggles, text="Show secrets", variable=self.show_secrets_var).pack(side=tk.LEFT, padx=(0, 16))
        ttk.Checkbutton(toggles, text="Debug HTTP", variable=self.debug_var).pack(side=tk.LEFT, padx=(0, 16))
        ttk.Checkbutton(toggles, text="Decode hex fields", variable=self.decode_hex_var).pack(side=tk.LEFT, padx=(0, 16))
        ttk.Checkbutton(toggles, text="Allow public target", variable=self.allow_public_var, style="Danger.TCheckbutton").pack(side=tk.LEFT)

        actions = ttk.LabelFrame(root, text="Actions", padding=12)
        actions.pack(fill=tk.X, pady=(0, 12))
        for idx in range(8):
            actions.columnconfigure(idx, weight=1)

        buttons = [
            ("Summary", "summary"),
            ("Devices", "devices"),
            ("Wi-Fi", "wifi"),
            ("Network", "network"),
            ("Firmware", "firmware"),
            ("Check Upgrade", "check-upgrade"),
            ("LED", "led"),
            ("Dump All", "all"),
        ]
        for idx, (label, command) in enumerate(buttons):
            ttk.Button(actions, text=label, style="Action.TButton", command=lambda c=command: self.run_action(c)).grid(
                row=0, column=idx, sticky=tk.EW, padx=4, pady=4
            )

        output_frame = ttk.LabelFrame(root, text="Output", padding=8)
        output_frame.pack(fill=tk.BOTH, expand=True)
        output_frame.rowconfigure(0, weight=1)
        output_frame.columnconfigure(0, weight=1)

        self.output = tk.Text(output_frame, wrap=tk.NONE, font=("TkFixedFont", 11), undo=False)
        self.output.grid(row=0, column=0, sticky=tk.NSEW)
        y_scroll = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.output.yview)
        y_scroll.grid(row=0, column=1, sticky=tk.NS)
        x_scroll = ttk.Scrollbar(output_frame, orient=tk.HORIZONTAL, command=self.output.xview)
        x_scroll.grid(row=1, column=0, sticky=tk.EW)
        self.output.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        footer = ttk.Frame(root)
        footer.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(footer, text="Clear", command=self.clear_output).pack(side=tk.LEFT)
        ttk.Button(footer, text="Copy", command=self.copy_output).pack(side=tk.LEFT, padx=6)
        ttk.Button(footer, text="Save Log...", command=self.save_output).pack(side=tk.LEFT)
        ttk.Button(footer, text="Doctor", command=self.run_doctor).pack(side=tk.LEFT, padx=6)
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(footer, textvariable=self.status_var, style="Subtle.TLabel").pack(side=tk.RIGHT)

    def ips(self) -> list[str]:
        raw = self.ip_var.get().replace("\n", ",")
        return [part.strip() for part in raw.split(",") if part.strip()]

    def append(self, text: str) -> None:
        self.output.insert(tk.END, text)
        self.output.see(tk.END)

    def clear_output(self) -> None:
        self.output.delete("1.0", tk.END)

    def copy_output(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.output.get("1.0", tk.END))
        self.status_var.set("Copied output to clipboard")

    def save_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save output",
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8", errors="replace") as f:
            f.write(self.output.get("1.0", tk.END))
        self.status_var.set(f"Saved {path}")

    def run_doctor(self) -> None:
        try:
            from .doctor import collect_diagnostics
            self.append("\n" + collect_diagnostics() + "\n")
            self.status_var.set("Doctor complete")
        except Exception as exc:
            self.append("\n" + missing_dependency_message(exc) + "\n")
            self.status_var.set("Doctor error")

    def run_action(self, command: str) -> None:
        if self.worker and self.worker.is_alive():
            messagebox.showinfo("Busy", "A request is already running.")
            return
        ips = self.ips()
        if not ips:
            messagebox.showerror("Missing IP", "Enter at least one extender IP address.")
            return
        password = self.password_var.get()
        if not password:
            messagebox.showerror("Missing password", "Enter the local web-panel password.")
            return

        # Snapshot Tk variables on the GUI thread. Tk variables are not safe to
        # read directly from the worker thread on every platform.
        settings = {
            "debug": bool(self.debug_var.get()),
            "show_secrets": bool(self.show_secrets_var.get()),
            "decode_hex": bool(self.decode_hex_var.get()),
            "allow_public_target": bool(self.allow_public_var.get()),
        }
        self.status_var.set(f"Running {command}...")
        self.worker = threading.Thread(target=self._worker_run, args=(command, ips, password, settings), daemon=True)
        self.worker.start()

    def _worker_run(self, command: str, ips: list[str], password: str, settings: dict[str, bool]) -> None:
        try:
            from .client import TPLinkClient
            from .maps import GROUPS
            from .reports import render_devices, render_parsed_result, render_summary, render_upgrade_result

            self.queue.put(("append", f"\n{'#' * 80}\nAction: {command}\n"))
            for idx, ip in enumerate(ips, 1):
                self.queue.put(("append", f"\n{'=' * 80}\nTarget {idx}/{len(ips)}: {ip}\n"))
                log_lines: list[str] = []
                client = TPLinkClient(
                    ip,
                    debug=settings["debug"],
                    show_secrets=settings["show_secrets"],
                    allow_public_target=settings["allow_public_target"],
                    log=lambda msg, lines=log_lines: lines.append(msg),
                )
                client.login(password)
                if log_lines:
                    self.queue.put(("append", "\n".join(log_lines) + "\n"))

                if command == "summary":
                    result = render_summary(client.get_status_summary(), show_secrets=settings["show_secrets"], decode_hex=settings["decode_hex"])
                elif command == "devices":
                    result = render_devices(client.get_connected_devices(), show_secrets=settings["show_secrets"], decode_hex=settings["decode_hex"])
                elif command == "check-upgrade":
                    result = render_upgrade_result(client.check_firmware_upgrade(), show_secrets=settings["show_secrets"], decode_hex=settings["decode_hex"])
                else:
                    names = GROUPS[command]
                    chunks = [render_parsed_result(p, show_secrets=settings["show_secrets"], decode_hex=settings["decode_hex"]) for p in client.read_group(names)]
                    result = "\n\n".join(chunks)
                self.queue.put(("append", result + "\n"))
            self.queue.put(("status", "Ready"))
        except Exception as exc:
            if isinstance(exc, ModuleNotFoundError):
                msg = missing_dependency_message(exc)
            else:
                msg = f"ERROR: {exc}\n"
                if settings.get("debug"):
                    msg += "\n" + traceback.format_exc()
            self.queue.put(("append", "\n" + msg + "\n"))
            self.queue.put(("status", "Error"))

    def _drain_queue(self) -> None:
        try:
            while True:
                action, value = self.queue.get_nowait()
                if action == "append":
                    self.append(value)
                elif action == "status":
                    self.status_var.set(value)
        except queue.Empty:
            pass
        self.after(100, self._drain_queue)


def main() -> None:
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise SystemExit(
            "No graphical display detected. Run this from a desktop session, or use the CLI instead:\n"
            "  python3 tplink.py --ip 192.168.1.121 --summary"
        )
    try:
        app = InspectorApp()
    except tk.TclError as exc:
        raise SystemExit(
            "Could not open a Tkinter window. If you are using SSH/headless mode, use the CLI instead:\n"
            "  python3 tplink.py --ip 192.168.1.121 --summary\n\n"
            f"Tk error: {exc}"
        ) from exc
    app.mainloop()


if __name__ == "__main__":
    main()
