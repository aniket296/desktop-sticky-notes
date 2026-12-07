"""Multi-window coordinator for Desktop Sticky Notes, Master Manager Dashboard, and Alarms."""

from __future__ import annotations

import logging
import queue
import tkinter as tk
from tkinter import messagebox
from typing import Optional

from src.core.alarm_scheduler import AlarmScheduler
from src.core.json_store import StickyJsonStore
from src.gui.components.alarm_dialog import AlarmAlertPopup, AlarmEditorDialog
from src.gui.components.manager_panel import ManagerPanel
from src.gui.components.sticky_window import StickyWindow
from src.gui.styles import DASHBOARD_THEME, configure_dashboard_ttk_styles
from src.gui.tray_manager import TrayManager
from src.models.note_model import (
    Priority,
    StickyNote,
    WindowGeometry,
    generate_id,
)
from src.utils.config import AppConfig, get_asset_path, load_config
from src.utils.logger import setup_logger
from src.utils.sound_alert import play_alarm_chime


class StickyNotesApp:
    """Top-level Tkinter application coordinating floating stickies, dashboard, alarms, and tray."""

    AUTO_SAVE_DEBOUNCE_MS = 400

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        enable_tray: bool = True,
        start_scheduler: bool = True,
    ) -> None:
        self.config = config or load_config()
        self.status_queue: queue.Queue[str] = queue.Queue()
        self.logger: logging.Logger = setup_logger(
            log_file=self.config.log_file,
            level_name=self.config.log_level,
            status_queue=self.status_queue,
        )

        self.store = StickyJsonStore(
            storage_path=self.config.notes_file,
            backup_dir=self.config.backups_dir,
            max_backups=self.config.max_backup_files,
        )

        self.notes: list[StickyNote] = []
        self.sticky_windows: dict[str, StickyWindow] = {}
        self._save_after_id: Optional[str] = None
        self._status_poll_id: Optional[str] = None
        self._is_shutting_down = False

        # Initialize primary Master Manager Dashboard window
        self.root = tk.Tk()
        self.root.title("Desktop Sticky Notes — Master Manager Dashboard")
        self.root.configure(bg=DASHBOARD_THEME["bg_canvas"])
        self.root.geometry("920x580+140+90")
        self.root.minsize(780, 480)
        self._apply_window_icon()
        configure_dashboard_ttk_styles(self.root)

        self.manager_panel = ManagerPanel(
            self.root,
            on_new_note=self.create_new_note,
            on_show_all=self.show_all_open_stickies,
            on_hide_all=self.hide_all_stickies,
            on_focus_note=self.focus_or_open_note,
            on_toggle_archive=self.toggle_archive_note,
            on_delete_note=self.delete_note_permanently,
        )
        self.manager_panel.pack(fill="both", expand=True)

        # Closing the Manager Dashboard minimizes to the System Tray while keeping stickies alive
        self.root.protocol("WM_DELETE_WINDOW", self.minimize_manager_to_tray)

        # Load persisted notes (or seed 3 starter notes on first run)
        self._load_initial_notes()
        self._spawn_open_stickies()
        self.manager_panel.set_notes(self.notes)

        # Background Alarm Scheduler
        self.scheduler = AlarmScheduler(
            notes_provider=lambda: self.notes,
            on_alarm_due=self._on_alarm_due_from_worker,
            poll_interval_sec=self.config.alarm_poll_interval_sec,
        )
        if start_scheduler:
            self.scheduler.start()

        # Windows System Tray Daemon
        self.tray = TrayManager(
            icon_path=get_asset_path("app_icon.ico"),
            on_new_note=lambda: self._dispatch_ui(self.create_new_note),
            on_open_manager=lambda: self._dispatch_ui(self.open_manager_dashboard),
            on_show_all=lambda: self._dispatch_ui(self.show_all_open_stickies),
            on_hide_all=lambda: self._dispatch_ui(self.hide_all_stickies),
            on_exit=lambda: self._dispatch_ui(self.shutdown),
        )
        if enable_tray:
            self.tray.start()

        self._schedule_status_queue_poll()
        self.logger.info("Desktop Sticky Notes ready (%d notes loaded).", len(self.notes))

    def _apply_window_icon(self) -> None:
        icon_path = get_asset_path("app_icon.ico")
        if icon_path.exists():
            try:
                self.root.iconbitmap(default=str(icon_path))
            except tk.TclError:
                pass

    def _load_initial_notes(self) -> None:
        loaded = self.store.load_notes()
        if not loaded and not self.config.notes_file.exists():
            self.notes = self.store.seed_starter_notes()
            self.store.save_notes(self.notes)
            self.logger.info("Seeded %d starter sticky notes on first launch.", len(self.notes))
        else:
            self.notes = loaded

    def _spawn_open_stickies(self) -> None:
        for note in self.notes:
            if note.is_open and not note.is_archived:
                self._ensure_sticky_window(note)

    def _ensure_sticky_window(self, note: StickyNote) -> StickyWindow:
        existing = self.sticky_windows.get(note.note_id)
        if existing is not None and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            return existing

        window = StickyWindow(
            self.root,
            note=note,
            on_note_changed=self._on_note_mutated,
            on_hide_requested=self._on_hide_sticky,
            on_alarm_requested=self._open_alarm_editor,
        )
        self.sticky_windows[note.note_id] = window
        return window

    def _find_note(self, note_id: str) -> Optional[StickyNote]:
        for note in self.notes:
            if note.note_id == note_id:
                return note
        return None

    # --- Public User Actions ---
    def create_new_note(self) -> StickyNote:
        offset = (len(self.notes) % 7) * 32
        note = StickyNote(
            note_id=generate_id("note_"),
            title=f"Sticky Note #{len(self.notes) + 1}",
            body_text="",
            priority=Priority.MEDIUM,
            theme=self.config.default_sticky_theme,
            geometry=WindowGeometry(
                x=140 + offset,
                y=120 + offset,
                width=self.config.default_sticky_width,
                height=self.config.default_sticky_height,
                is_pinned=True,
                opacity=0.96,
            ),
            is_open=True,
            is_archived=False,
        )
        self.notes.append(note)
        self._ensure_sticky_window(note)
        self._on_note_mutated(note)
        self.logger.info("Created new sticky note '%s'.", note.title)
        return note

    def show_all_open_stickies(self) -> None:
        for note in self.notes:
            if not note.is_archived:
                note.is_open = True
                self._ensure_sticky_window(note)
        self.manager_panel.set_notes(self.notes)
        self.schedule_save()
        self.logger.info("Displayed all active sticky notes.")

    def hide_all_stickies(self) -> None:
        for note in self.notes:
            if not note.is_archived:
                note.is_open = False
        for window in list(self.sticky_windows.values()):
            if window.winfo_exists():
                window.withdraw()
        self.manager_panel.set_notes(self.notes)
        self.schedule_save()
        self.logger.info("Hid all sticky notes to Manager Dashboard.")

    def focus_or_open_note(self, note_id: str) -> None:
        note = self._find_note(note_id)
        if note is None:
            return
        if note.is_archived:
            note.is_archived = False
        note.is_open = True
        win = self._ensure_sticky_window(note)
        win.deiconify()
        win.lift()
        win.focus_force()
        self.manager_panel.set_notes(self.notes)
        self.schedule_save()

    def toggle_archive_note(self, note_id: str) -> None:
        note = self._find_note(note_id)
        if note is None:
            return
        note.is_archived = not note.is_archived
        if note.is_archived:
            note.is_open = False
            win = self.sticky_windows.pop(note.note_id, None)
            if win is not None and win.winfo_exists():
                win.destroy()
            self.logger.info("Archived note '%s'.", note.title)
        else:
            note.is_open = True
            self._ensure_sticky_window(note)
            self.logger.info("Restored note '%s' from archive.", note.title)
        note.touch()
        self.manager_panel.set_notes(self.notes)
        self.schedule_save()

    def delete_note_permanently(self, note_id: str, confirm: bool = True) -> bool:
        note = self._find_note(note_id)
        if note is None:
            return False
        if confirm:
            approved = messagebox.askyesno(
                "Delete Sticky Note",
                f"Permanently delete '{note.title}' and all its tasks?",
                parent=self.root,
            )
            if not approved:
                return False

        win = self.sticky_windows.pop(note_id, None)
        if win is not None and win.winfo_exists():
            win.destroy()
        self.notes = [n for n in self.notes if n.note_id != note_id]
        self.manager_panel.set_notes(self.notes)
        self.save_now()
        self.logger.info("Deleted note '%s'.", note.title)
        return True

    def open_manager_dashboard(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def minimize_manager_to_tray(self) -> None:
        self.save_now()
        self.root.withdraw()
        self.logger.info("Manager Dashboard minimized to System Tray.")

    # --- Sticky & Alarm Callbacks ---
    def _on_note_mutated(self, _note: StickyNote) -> None:
        self.manager_panel.set_notes(self.notes)
        self.schedule_save()

    def _on_hide_sticky(self, note: StickyNote) -> None:
        note.is_open = False
        win = self.sticky_windows.get(note.note_id)
        if win is not None and win.winfo_exists():
            win.withdraw()
        self.manager_panel.set_notes(self.notes)
        self.schedule_save()
        self.logger.info("Hidden sticky note '%s'.", note.title)

    def _open_alarm_editor(self, note: StickyNote) -> None:
        def _after_saved(updated_note: StickyNote) -> None:
            win = self.sticky_windows.get(updated_note.note_id)
            if win is not None and win.winfo_exists():
                win.refresh_alarm_indicator()
            self.manager_panel.set_notes(self.notes)
            self.save_now()
            self.logger.info("Updated alarm for '%s'.", updated_note.title)

        AlarmEditorDialog(self.root, note=note, on_saved=_after_saved)

    def _on_alarm_due_from_worker(self, note: StickyNote) -> None:
        self._dispatch_ui(lambda: self._show_alarm_popup(note))

    def _show_alarm_popup(self, note: StickyNote) -> None:
        if self._is_shutting_down:
            return
        play_alarm_chime(async_play=True)
        self.save_now()
        AlarmAlertPopup(
            self.root,
            note=note,
            on_snooze=self._handle_alarm_snooze,
            on_open_note=lambda n: self.focus_or_open_note(n.note_id),
            on_dismiss=self._handle_alarm_dismiss,
        )

    def _handle_alarm_snooze(self, note: StickyNote, minutes: int) -> None:
        AlarmScheduler.snooze_alarm(note, minutes=minutes)
        win = self.sticky_windows.get(note.note_id)
        if win is not None and win.winfo_exists():
            win.refresh_alarm_indicator()
        self.manager_panel.set_notes(self.notes)
        self.save_now()
        self.logger.info("Snoozed '%s' for %d minutes.", note.title, minutes)

    def _handle_alarm_dismiss(self, note: StickyNote) -> None:
        AlarmScheduler.dismiss_alarm(note)
        win = self.sticky_windows.get(note.note_id)
        if win is not None and win.winfo_exists():
            win.refresh_alarm_indicator()
        self.manager_panel.set_notes(self.notes)
        self.save_now()
        self.logger.info("Dismissed alarm for '%s'.", note.title)

    # --- Persistence & Lifecycle ---
    def schedule_save(self) -> None:
        if self._is_shutting_down:
            return
        if self._save_after_id is not None:
            try:
                self.root.after_cancel(self._save_after_id)
            except tk.TclError:
                pass
        self._save_after_id = self.root.after(self.AUTO_SAVE_DEBOUNCE_MS, self.save_now)

    def save_now(self) -> None:
        self._save_after_id = None
        try:
            self.store.save_notes(self.notes)
        except Exception as exc:
            self.logger.exception("Failed to save notes atomically: %s", exc)

    def _dispatch_ui(self, callback) -> None:
        if self._is_shutting_down:
            return
        try:
            self.root.after(0, callback)
        except tk.TclError:
            pass

    def _schedule_status_queue_poll(self) -> None:
        if self._is_shutting_down:
            return
        try:
            while True:
                msg = self.status_queue.get_nowait()
                self.manager_panel.set_status(msg)
        except queue.Empty:
            pass
        self._status_poll_id = self.root.after(300, self._schedule_status_queue_poll)

    def run(self) -> None:
        """Start the Tkinter main event loop."""
        self.root.mainloop()

    def shutdown(self) -> None:
        """Persist all notes, stop background threads, and exit cleanly."""
        if self._is_shutting_down:
            return
        self._is_shutting_down = True

        if self._save_after_id is not None:
            try:
                self.root.after_cancel(self._save_after_id)
            except tk.TclError:
                pass
        if self._status_poll_id is not None:
            try:
                self.root.after_cancel(self._status_poll_id)
            except tk.TclError:
                pass

        self.save_now()
        self.scheduler.stop()
        self.tray.stop()

        for win in list(self.sticky_windows.values()):
            try:
                if win.winfo_exists():
                    win.destroy()
            except tk.TclError:
                pass
        self.sticky_windows.clear()

        try:
            self.root.quit()
            self.root.destroy()
        except tk.TclError:
            pass
