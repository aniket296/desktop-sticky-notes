"""Alarm configuration dialog and topmost alarm alert popup with snooze controls."""

from __future__ import annotations

from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable, Optional

from src.gui.styles import DASHBOARD_THEME, PRIORITY_COLORS
from src.models.note_model import Recurrence, StickyNote


class AlarmEditorDialog(tk.Toplevel):
    """Modal dialog to configure a sticky note's reminder date, time, and recurrence."""

    def __init__(
        self,
        master: tk.Misc,
        note: StickyNote,
        on_saved: Optional[Callable[[StickyNote], None]] = None,
    ) -> None:
        super().__init__(master)
        self.note = note
        self.on_saved = on_saved

        c = DASHBOARD_THEME
        self.title(f"Alarm Settings — {note.title}")
        self.configure(bg=c["bg_canvas"])
        self.resizable(False, False)
        self.attributes("-topmost", True)

        default_dt = self._initial_datetime()
        self.enabled_var = tk.BooleanVar(value=bool(note.alarm.enabled))
        self.date_var = tk.StringVar(value=default_dt.strftime("%Y-%m-%d"))
        self.time_var = tk.StringVar(value=default_dt.strftime("%H:%M"))
        self.recurrence_var = tk.StringVar(value=note.alarm.recurrence.value)

        self._build_ui()
        self.geometry("380x310")

    def _initial_datetime(self) -> datetime:
        raw = self.note.alarm.snoozed_until_iso or self.note.alarm.due_iso
        if raw:
            try:
                return datetime.fromisoformat(raw)
            except ValueError:
                pass
        return (datetime.now() + timedelta(minutes=30)).replace(second=0, microsecond=0)

    def _build_ui(self) -> None:
        c = DASHBOARD_THEME

        container = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=14)
        container.pack(fill="both", expand=True)

        tk.Label(
            container,
            text=f"Reminder for: {self.note.title}",
            font=("Segoe UI", 11, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_primary"],
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        # Enable toggle
        tk.Checkbutton(
            container,
            text="Enable Alarm Notification",
            variable=self.enabled_var,
            font=("Segoe UI", 10, "bold"),
            bg=c["bg_canvas"],
            fg=c["accent_amber"],
            selectcolor=c["bg_surface"],
            activebackground=c["bg_canvas"],
            activeforeground=c["accent_amber"],
        ).pack(anchor="w", pady=(0, 10))

        # Date & Time inputs
        form = tk.Frame(container, bg=c["bg_surface"], padx=12, pady=10)
        form.pack(fill="x", pady=(0, 10))

        tk.Label(
            form,
            text="Date (YYYY-MM-DD)",
            font=("Segoe UI", 9),
            bg=c["bg_surface"],
            fg=c["text_muted"],
        ).grid(row=0, column=0, sticky="w", pady=4)
        tk.Entry(
            form,
            textvariable=self.date_var,
            font=("Segoe UI", 10),
            bg=c["bg_canvas"],
            fg=c["text_primary"],
            insertbackground=c["text_primary"],
            relief="flat",
            width=16,
        ).grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=4)

        tk.Label(
            form,
            text="Time (HH:MM, 24h)",
            font=("Segoe UI", 9),
            bg=c["bg_surface"],
            fg=c["text_muted"],
        ).grid(row=1, column=0, sticky="w", pady=4)
        tk.Entry(
            form,
            textvariable=self.time_var,
            font=("Segoe UI", 10),
            bg=c["bg_canvas"],
            fg=c["text_primary"],
            insertbackground=c["text_primary"],
            relief="flat",
            width=16,
        ).grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=4)

        tk.Label(
            form,
            text="Recurrence",
            font=("Segoe UI", 9),
            bg=c["bg_surface"],
            fg=c["text_muted"],
        ).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Combobox(
            form,
            textvariable=self.recurrence_var,
            values=[r.value for r in Recurrence],
            state="readonly",
            style="Dark.TCombobox",
            width=14,
        ).grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=4)
        form.columnconfigure(1, weight=1)

        # Quick presets
        presets_frame = tk.Frame(container, bg=c["bg_canvas"])
        presets_frame.pack(fill="x", pady=(0, 12))

        tk.Label(
            presets_frame,
            text="Quick Presets:",
            font=("Segoe UI", 8, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
        ).pack(side="left", padx=(0, 6))

        for label, action in (
            ("+15 min", lambda: self.apply_preset_minutes(15)),
            ("+1 hour", lambda: self.apply_preset_minutes(60)),
            ("Tomorrow 9:00 AM", self.apply_preset_tomorrow_morning),
        ):
            tk.Button(
                presets_frame,
                text=label,
                command=action,
                font=("Segoe UI", 8),
                bg=c["bg_surface"],
                fg=c["text_primary"],
                activebackground=c["bg_surface_alt"],
                activeforeground=c["text_primary"],
                relief="flat",
                padx=6,
                pady=3,
                cursor="hand2",
            ).pack(side="left", padx=2)

        # Action buttons
        btn_row = tk.Frame(container, bg=c["bg_canvas"])
        btn_row.pack(fill="x", side="bottom")

        ttk.Button(
            btn_row,
            text="Save Alarm",
            command=self.save_alarm,
            style="Accent.TButton",
        ).pack(side="right", padx=(6, 0))

        ttk.Button(
            btn_row,
            text="Cancel",
            command=self.destroy,
            style="Secondary.TButton",
        ).pack(side="right")

    def apply_preset_minutes(self, minutes: int) -> None:
        target = (datetime.now() + timedelta(minutes=minutes)).replace(second=0, microsecond=0)
        self.enabled_var.set(True)
        self.date_var.set(target.strftime("%Y-%m-%d"))
        self.time_var.set(target.strftime("%H:%M"))

    def apply_preset_tomorrow_morning(self) -> None:
        tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
        self.enabled_var.set(True)
        self.date_var.set(tomorrow.strftime("%Y-%m-%d"))
        self.time_var.set(tomorrow.strftime("%H:%M"))

    def save_alarm(self) -> bool:
        """Validate and persist alarm configuration onto the note."""
        enabled = bool(self.enabled_var.get())
        if enabled:
            date_str = self.date_var.get().strip()
            time_str = self.time_var.get().strip()
            try:
                parsed = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            except ValueError:
                messagebox.showerror(
                    "Invalid Date/Time",
                    "Please enter Date as YYYY-MM-DD and Time as HH:MM (24-hour).",
                    parent=self,
                )
                return False
            self.note.alarm.enabled = True
            self.note.alarm.due_iso = parsed.isoformat(timespec="seconds")
            self.note.alarm.recurrence = Recurrence.from_value(self.recurrence_var.get())
            self.note.alarm.snoozed_until_iso = ""
            self.note.alarm.triggered = False
        else:
            self.note.alarm.enabled = False
            self.note.alarm.snoozed_until_iso = ""
            self.note.alarm.triggered = False

        self.note.touch()
        if self.on_saved is not None:
            self.on_saved(self.note)
        self.destroy()
        return True


class AlarmAlertPopup(tk.Toplevel):
    """Topmost notification card fired when a sticky note alarm becomes due."""

    def __init__(
        self,
        master: tk.Misc,
        note: StickyNote,
        on_snooze: Optional[Callable[[StickyNote, int], None]] = None,
        on_open_note: Optional[Callable[[StickyNote], None]] = None,
        on_dismiss: Optional[Callable[[StickyNote], None]] = None,
    ) -> None:
        super().__init__(master)
        self.note = note
        self.on_snooze = on_snooze
        self.on_open_note = on_open_note
        self.on_dismiss = on_dismiss

        c = DASHBOARD_THEME
        self.title("Sticky Note Reminder")
        self.configure(bg=c["accent_amber"])
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.geometry("390x210+120+120")

        self._build_ui()

    def _build_ui(self) -> None:
        c = DASHBOARD_THEME
        card = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=14)
        card.pack(fill="both", expand=True, padx=2, pady=2)

        top_row = tk.Frame(card, bg=c["bg_canvas"])
        top_row.pack(fill="x", pady=(0, 8))

        tk.Label(
            top_row,
            text="🔔 REMINDER DUE",
            font=("Segoe UI", 9, "bold"),
            bg=c["bg_canvas"],
            fg=c["accent_amber"],
        ).pack(side="left")

        p_bg, p_fg = PRIORITY_COLORS[self.note.priority]
        tk.Label(
            top_row,
            text=self.note.priority.value,
            font=("Segoe UI", 8, "bold"),
            bg=p_bg,
            fg=p_fg,
            padx=6,
            pady=1,
        ).pack(side="right")

        tk.Label(
            card,
            text=self.note.title,
            font=("Segoe UI", 13, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_primary"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        due_display = (self.note.alarm.snoozed_until_iso or self.note.alarm.due_iso).replace("T", " ")
        tk.Label(
            card,
            text=f"Due: {due_display}   |   Repeat: {self.note.alarm.recurrence.value}",
            font=("Segoe UI", 9),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        # Snooze buttons row
        snooze_row = tk.Frame(card, bg=c["bg_canvas"])
        snooze_row.pack(fill="x", pady=(0, 8))

        for label, mins in (("Snooze 5m", 5), ("Snooze 15m", 15), ("Snooze 1h", 60)):
            ttk.Button(
                snooze_row,
                text=label,
                command=lambda m=mins: self._trigger_snooze(m),
                style="Secondary.TButton",
            ).pack(side="left", padx=(0, 6))

        # Open / Dismiss row
        action_row = tk.Frame(card, bg=c["bg_canvas"])
        action_row.pack(fill="x", side="bottom")

        ttk.Button(
            action_row,
            text="Open Note",
            command=self._trigger_open,
            style="Secondary.TButton",
        ).pack(side="left")

        ttk.Button(
            action_row,
            text="Dismiss",
            command=self._trigger_dismiss,
            style="Accent.TButton",
        ).pack(side="right")

    def _trigger_snooze(self, minutes: int) -> None:
        if self.on_snooze is not None:
            self.on_snooze(self.note, minutes)
        self.destroy()

    def _trigger_open(self) -> None:
        if self.on_open_note is not None:
            self.on_open_note(self.note)

    def _trigger_dismiss(self) -> None:
        if self.on_dismiss is not None:
            self.on_dismiss(self.note)
        self.destroy()
