#!/usr/bin/env python3
"""
PythonCraft Launcher (Minecraft Launcher style)
-----------------------------------------------
Scans the folder next to launcher.py for version folders
(e.g. inf100a, inf101a, pc-20261219a...) containing main.py,
lets you select one from the sidebar, and launches it with PLAY.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = BASE_DIR / ".pythoncraft_launcher.json"
ENTRY_CANDIDATES = ["main.py", "app.py", "run.py"]

# Minecraft-launcher inspired colors
BG_DARK = "#1e1e1e"
BG_PANEL = "#2b2b2b"
BG_SELECTED = "#3c8527"   # Minecraft grass green
BG_HOVER = "#3a3a3a"
FG_TEXT = "#ffffff"
FG_MUTED = "#a0a0a0"
BTN_PLAY = "#3c8527"
BTN_PLAY_HOVER = "#4fa836"
BTN_DISABLED = "#555555"


# ---------------------------------------------------------------------------
# Version discovery
# ---------------------------------------------------------------------------

def find_versions(base_dir: Path) -> list[Path]:
    """Find immediate subfolders containing a runnable entry script."""
    versions = []
    for folder in sorted(base_dir.iterdir(), key=lambda p: p.name.lower()):
        if not folder.is_dir():
            continue
        if folder.name.startswith(".") or folder.name == "__pycache__":
            continue
        if any((folder / name).is_file() for name in ENTRY_CANDIDATES):
            versions.append(folder)
    return versions


def get_entry_point(project: Path) -> Path | None:
    for name in ENTRY_CANDIDATES:
        candidate = project / name
        if candidate.is_file():
            return candidate
    return None


def folder_modified(project: Path) -> str:
    try:
        ts = max(
            f.stat().st_mtime
            for f in project.rglob("*")
            if f.is_file()
        )
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return "Unknown"


def count_py_files(project: Path) -> int:
    return sum(1 for f in project.rglob("*.py") if f.is_file())


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def load_settings() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    try:
        SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Launcher GUI
# ---------------------------------------------------------------------------

class PythonCraftLauncher(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PythonCraft Launcher")
        self.geometry("820x520")
        self.minsize(720, 460)
        self.configure(bg=BG_DARK)

        self.settings = load_settings()
        self.versions: list[Path] = find_versions(BASE_DIR)
        self.selected: Path | None = None
        self.running_process: subprocess.Popen | None = None

        self._build_ui()
        self._populate_versions()

        # Re-select last used version if still present
        last = self.settings.get("last_version")
        if last:
            for i, v in enumerate(self.versions):
                if v.name == last:
                    self.listbox.selection_set(i)
                    self.listbox.activate(i)
                    self._on_select()
                    break
        elif self.versions:
            self.listbox.selection_set(0)
            self._on_select()

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        # Header bar
        header = tk.Frame(self, bg=BG_PANEL, height=50)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="⛏  PythonCraft Launcher",
            bg=BG_PANEL,
            fg=FG_TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=16)

        tk.Button(
            header,
            text="⟳ Refresh",
            command=self._refresh,
            bg="#444444",
            fg=FG_TEXT,
            activebackground="#555555",
            activeforeground=FG_TEXT,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=12)

        # Main area
        main = tk.Frame(self, bg=BG_DARK)
        main.pack(fill="both", expand=True, padx=14, pady=12)

        # --- Sidebar (versions) ---
        sidebar = tk.Frame(main, bg=BG_PANEL, width=240)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="VERSIONS",
            bg=BG_PANEL,
            fg=FG_MUTED,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(10, 6))

        list_frame = tk.Frame(sidebar, bg=BG_PANEL)
        list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.listbox = tk.Listbox(
            list_frame,
            bg=BG_PANEL,
            fg=FG_TEXT,
            selectbackground=BG_SELECTED,
            selectforeground=FG_TEXT,
            activestyle="none",
            highlightthickness=0,
            bd=0,
            font=("Segoe UI", 11),
            exportselection=False,
        )
        self.listbox.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        self.listbox.bind("<<ListboxSelect>>", lambda _e: self._on_select())
        self.listbox.bind("<Double-Button-1>", lambda _e: self._play())

        # --- Details pane ---
        details = tk.Frame(main, bg=BG_DARK)
        details.pack(side="left", fill="both", expand=True, padx=(18, 0))

        # Version banner
        self.banner = tk.Canvas(details, bg="#243b1c", height=130, highlightthickness=0)
        self.banner.pack(fill="x")

        self.title_label = tk.Label(
            details,
            text="Select a version",
            bg=BG_DARK,
            fg=FG_TEXT,
            font=("Segoe UI", 20, "bold"),
            anchor="w",
        )
        self.title_label.pack(fill="x", pady=(14, 2))

        self.subtitle_label = tk.Label(
            details,
            text="",
            bg=BG_DARK,
            fg=FG_MUTED,
            font=("Segoe UI", 10),
            anchor="w",
        )
        self.subtitle_label.pack(fill="x")

        # Info card
        info = tk.Frame(details, bg=BG_PANEL)
        info.pack(fill="x", pady=(16, 0))

        self.info_vars = {
            "entry": self._info_row(info, "Entry point"),
            "files": self._info_row(info, "Python files"),
            "modified": self._info_row(info, "Last modified"),
            "path": self._info_row(info, "Folder"),
        }

        # Status / console output
        self.status_label = tk.Label(
            details,
            text="",
            bg=BG_DARK,
            fg=FG_MUTED,
            font=("Consolas", 9),
            anchor="w",
            justify="left",
        )
        self.status_label.pack(fill="x", pady=(14, 0))

        # Bottom bar with PLAY button
        bottom = tk.Frame(self, bg=BG_PANEL, height=74)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)

        self.play_btn = tk.Button(
            bottom,
            text="▶  PLAY",
            command=self._play,
            bg=BTN_PLAY,
            fg=FG_TEXT,
            activebackground=BTN_PLAY_HOVER,
            activeforeground=FG_TEXT,
            font=("Segoe UI", 14, "bold"),
            relief="flat",
            cursor="hand2",
            state="disabled",
        )
        self.play_btn.pack(side="right", padx=18, pady=12, ipadx=28, ipady=8)

        self.play_btn.bind("<Enter>", lambda _e: self._hover_play(True))
        self.play_btn.bind("<Leave>", lambda _e: self._hover_play(False))

        self.footer_label = tk.Label(
            bottom,
            text=f"Projects folder: {BASE_DIR}",
            bg=BG_PANEL,
            fg=FG_MUTED,
            font=("Segoe UI", 9),
        )
        self.footer_label.pack(side="left", padx=18)

    def _info_row(self, parent: tk.Frame, label: str) -> tk.StringVar:
        row = tk.Frame(parent, bg=BG_PANEL)
        row.pack(fill="x", padx=14, pady=5)
        tk.Label(
            row, text=label, bg=BG_PANEL, fg=FG_MUTED,
            font=("Segoe UI", 9), width=14, anchor="w",
        ).pack(side="left")
        var = tk.StringVar(value="—")
        tk.Label(
            row, textvariable=var, bg=BG_PANEL, fg=FG_TEXT,
            font=("Segoe UI", 10), anchor="w",
        ).pack(side="left", fill="x", expand=True)
        return var

    def _hover_play(self, inside: bool) -> None:
        if self.play_btn["state"] == "normal":
            self.play_btn.config(bg=BTN_PLAY_HOVER if inside else BTN_PLAY)

    # -------------------------------------------------------- Data / updates

    def _populate_versions(self) -> None:
        self.listbox.delete(0, "end")
        for v in self.versions:
            self.listbox.insert("end", f"  {v.name}")

        if not self.versions:
            self.title_label.config(text="No versions found")
            self.subtitle_label.config(
                text=f"Put folders with main.py next to launcher.py ({BASE_DIR})"
            )
            self.play_btn.config(state="disabled", bg=BTN_DISABLED)
            for var in self.info_vars.values():
                var.set("—")
            self._draw_banner("")

    def _refresh(self) -> None:
        current_name = self.selected.name if self.selected else None
        self.versions = find_versions(BASE_DIR)
        self._populate_versions()

        for i, v in enumerate(self.versions):
            if v.name == current_name:
                self.listbox.selection_set(i)
                self.listbox.activate(i)
                self._on_select()
                return
        if self.versions:
            self.listbox.selection_set(0)
            self._on_select()
        else:
            self.selected = None

    def _on_select(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            self.selected = None
            self.play_btn.config(state="disabled", bg=BTN_DISABLED)
            return

        self.selected = self.versions[sel[0]]
        entry = get_entry_point(self.selected)

        self.title_label.config(text=self.selected.name)
        if self.selected.name.startswith("pc"):
            subtitle = "PythonCraft release"
        elif self.selected.name.startswith("inf"):
            subtitle = "PythonCraft infinite world release"
        elif self.selected.name.startswith("nht"):
            subtitle = "Nightly release"
        else:
            subtitle = "Development / internal build"
        self.subtitle_label.config(text=subtitle)
        self.info_vars["entry"].set(entry.name if entry else "missing")
        self.info_vars["files"].set(str(count_py_files(self.selected)))
        self.info_vars["modified"].set(folder_modified(self.selected))
        self.info_vars["path"].set(str(self.selected))

        self._draw_banner(self.selected.name)

        if entry:
            self.play_btn.config(state="normal", bg=BTN_PLAY)
            self.status_label.config(text="Ready.")
        else:
            self.play_btn.config(state="disabled", bg=BTN_DISABLED)
            self.status_label.config(text="No main.py found in this folder.")

        self.settings["last_version"] = self.selected.name
        save_settings(self.settings)

    def _draw_banner(self, name: str) -> None:
        self.banner.delete("all")
        w = max(self.banner.winfo_width(), 480)
        h = 130
        # simple green gradient-ish stripes
        for i in range(0, h, 4):
            shade = 36 + int(30 * (i / h))
            color = f"#{shade:02x}{shade + 60:02x}{shade:02x}"
            self.banner.create_rectangle(0, i, w, i + 4, outline="", fill=color)

        if name:
            self.banner.create_text(
                22, h // 2, anchor="w",
                text=name,
                fill="#e8ffe0",
                font=("Segoe UI", 26, "bold"),
            )

    # -------------------------------------------------------------- Launch

    def _play(self) -> None:
        if not self.selected:
            return
        if self.running_process and self.running_process.poll() is None:
            messagebox.showinfo("PythonCraft", "A version is already running.")
            return

        entry = get_entry_point(self.selected)
        if not entry:
            messagebox.showerror("PythonCraft", f"main.py not found in {self.selected.name}")
            return

        self.play_btn.config(state="disabled", bg=BTN_DISABLED, text="⏳  RUNNING...")
        self.status_label.config(text=f"Running {self.selected.name}/{entry.name} ...")

        def worker() -> None:
            try:
                proc = subprocess.Popen(
                    [sys.executable, entry.name],
                    cwd=str(self.selected),
                )
                self.running_process = proc
                code = proc.wait()
                self.after(0, lambda: self._on_finished(code))
            except Exception as exc:  # noqa: BLE001
                self.after(0, lambda: self._on_finished(-1, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_finished(self, code: int, err: str | None = None) -> None:
        self.play_btn.config(text="▶  PLAY", state="normal", bg=BTN_PLAY)
        if err:
            self.status_label.config(text=f"Error: {err}", fg="#ff6b6b")
            messagebox.showerror("PythonCraft", f"Failed to launch:\n{err}")
        elif code == 0:
            self.status_label.config(text="Process exited normally (code 0).", fg=FG_MUTED)
        else:
            self.status_label.config(text=f"Process exited with code {code}.", fg=FG_MUTED)


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

def main() -> int:
    try:
        app = PythonCraftLauncher()
        app.mainloop()
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Launcher error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())