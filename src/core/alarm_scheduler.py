"""Background alarm scheduler with recurrence rollover and snooze management."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
import threading
from typing import Callable, Optional

from src.models.note_model import Recurrence, StickyNote

logger = logging.getLogger("desktop_sticky_notes.alarm_scheduler")


def _parse_iso(timestamp: str) -> Optional[datetime]:
    if not timestamp or not timestamp.strip():
        return None
    try:
        return datetime.fromisoformat(timestamp.strip())
    except ValueError:
        return None


class AlarmScheduler:
    """Evaluates sticky note alarms on a background daemon thread."""

    def __init__(
        self,
        notes_provider: Optional[Callable[[], list[StickyNote]]] = None,
        on_alarm_due: Optional[Callable[[StickyNote], None]] = None,
        poll_interval_sec: int = 5,
    ) -> None:
        self._notes_provider = notes_provider
        self._on_alarm_due = on_alarm_due
        self.poll_interval_sec = max(1, int(poll_interval_sec))
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

    @staticmethod
    def evaluate_due_alarms(
        notes: list[StickyNote],
        now: Optional[datetime] = None,
    ) -> list[StickyNote]:
        """Return all newly due notes and mark their alarms as triggered."""
        current_time = now or datetime.now()
        due_notes: list[StickyNote] = []

        for note in notes:
            if note.is_archived or not note.alarm.enabled or note.alarm.triggered:
                continue

            effective_iso = note.alarm.snoozed_until_iso or note.alarm.due_iso
            trigger_dt = _parse_iso(effective_iso)
            if trigger_dt is None:
                continue

            if current_time >= trigger_dt:
                note.alarm.triggered = True
                due_notes.append(note)

        return due_notes

    @staticmethod
    def snooze_alarm(
        note: StickyNote,
        minutes: int = 10,
        now: Optional[datetime] = None,
    ) -> None:
        """Snooze a note's alarm for `minutes` from `now`."""
        current_time = now or datetime.now()
        snooze_target = current_time + timedelta(minutes=max(1, int(minutes)))
        note.alarm.enabled = True
        note.alarm.snoozed_until_iso = snooze_target.isoformat(timespec="seconds")
        note.alarm.triggered = False
        note.touch()

    @staticmethod
    def dismiss_alarm(note: StickyNote) -> None:
        """Dismiss a triggered alarm, advancing due time for recurring schedules."""
        note.alarm.snoozed_until_iso = ""
        note.alarm.triggered = False

        if note.alarm.recurrence == Recurrence.DAILY:
            base_dt = _parse_iso(note.alarm.due_iso) or datetime.now()
            note.alarm.due_iso = (base_dt + timedelta(days=1)).isoformat(timespec="seconds")
            note.alarm.enabled = True
        elif note.alarm.recurrence == Recurrence.WEEKLY:
            base_dt = _parse_iso(note.alarm.due_iso) or datetime.now()
            note.alarm.due_iso = (base_dt + timedelta(days=7)).isoformat(timespec="seconds")
            note.alarm.enabled = True
        else:
            note.alarm.enabled = False

        note.touch()

    def start(self) -> None:
        """Start the background polling daemon thread."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._run_loop,
                name="StickyAlarmScheduler",
                daemon=True,
            )
            self._thread.start()
            logger.info("Alarm scheduler started (poll interval=%ss).", self.poll_interval_sec)

    def stop(self) -> None:
        """Signal the polling daemon to stop cleanly."""
        with self._lock:
            self._stop_event.set()
            thread = self._thread
            self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
            logger.info("Alarm scheduler stopped.")

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._poll_once()
            except Exception as exc:
                logger.exception("Unexpected error during alarm poll: %s", exc)
            self._stop_event.wait(timeout=self.poll_interval_sec)

    def _poll_once(self) -> None:
        if self._notes_provider is None:
            return
        notes = list(self._notes_provider())
        due_notes = self.evaluate_due_alarms(notes)
        for note in due_notes:
            logger.info("Alarm triggered for note '%s' (%s).", note.title, note.note_id)
            if self._on_alarm_due is not None:
                try:
                    self._on_alarm_due(note)
                except Exception as exc:
                    logger.exception("Error in on_alarm_due callback for '%s': %s", note.note_id, exc)
