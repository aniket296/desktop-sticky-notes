"""Unit tests for AlarmScheduler evaluation, snooze, and recurrence rules."""

from __future__ import annotations

from datetime import datetime, timedelta

from src.core.alarm_scheduler import AlarmScheduler
from src.models.note_model import AlarmConfig, Recurrence, StickyNote


def test_evaluate_due_alarms_before_and_after_due_time(note_factory) -> None:
    due_time = datetime(2026, 12, 8, 9, 0, 0)
    note = note_factory(
        title="Standup Reminder",
        alarm=AlarmConfig(
            enabled=True,
            due_iso=due_time.isoformat(timespec="seconds"),
            recurrence=Recurrence.NONE,
        ),
    )

    # Before due time -> nothing triggers
    assert AlarmScheduler.evaluate_due_alarms([note], now=due_time - timedelta(seconds=1)) == []
    assert note.alarm.triggered is False

    # At due time -> triggers once
    due = AlarmScheduler.evaluate_due_alarms([note], now=due_time)
    assert len(due) == 1
    assert due[0].note_id == note.note_id
    assert note.alarm.triggered is True

    # Subsequent poll while already triggered -> does not re-trigger
    assert AlarmScheduler.evaluate_due_alarms([note], now=due_time + timedelta(minutes=2)) == []


def test_archived_and_disabled_alarms_never_trigger(note_factory) -> None:
    due_time = datetime(2026, 12, 8, 9, 0, 0)
    archived = note_factory(
        title="Archived Note",
        is_archived=True,
        alarm=AlarmConfig(enabled=True, due_iso=due_time.isoformat(timespec="seconds")),
    )
    disabled = note_factory(
        title="Disabled Alarm",
        alarm=AlarmConfig(enabled=False, due_iso=due_time.isoformat(timespec="seconds")),
    )

    assert AlarmScheduler.evaluate_due_alarms([archived, disabled], now=due_time + timedelta(hours=1)) == []


def test_snooze_alarm_defers_trigger(note_factory) -> None:
    due_time = datetime(2026, 12, 8, 9, 0, 0)
    note = note_factory(
        title="Call Vendor",
        alarm=AlarmConfig(enabled=True, due_iso=due_time.isoformat(timespec="seconds")),
    )

    assert len(AlarmScheduler.evaluate_due_alarms([note], now=due_time)) == 1

    AlarmScheduler.snooze_alarm(note, minutes=15, now=due_time)
    assert note.alarm.triggered is False
    assert note.alarm.snoozed_until_iso == "2026-12-08T09:15:00"

    # Not due yet at +10m
    assert AlarmScheduler.evaluate_due_alarms([note], now=due_time + timedelta(minutes=10)) == []

    # Triggers again at +15m
    due_again = AlarmScheduler.evaluate_due_alarms([note], now=due_time + timedelta(minutes=15))
    assert len(due_again) == 1
    assert note.alarm.triggered is True


def test_dismiss_alarm_recurrence_none_disables_alarm(note_factory) -> None:
    note = note_factory(
        alarm=AlarmConfig(
            enabled=True,
            due_iso="2026-12-08T09:00:00",
            recurrence=Recurrence.NONE,
            snoozed_until_iso="2026-12-08T09:10:00",
            triggered=True,
        )
    )
    AlarmScheduler.dismiss_alarm(note)

    assert note.alarm.enabled is False
    assert note.alarm.triggered is False
    assert note.alarm.snoozed_until_iso == ""


def test_dismiss_alarm_daily_advances_one_day(note_factory) -> None:
    note = note_factory(
        alarm=AlarmConfig(
            enabled=True,
            due_iso="2026-12-08T09:00:00",
            recurrence=Recurrence.DAILY,
            triggered=True,
        )
    )
    AlarmScheduler.dismiss_alarm(note)

    assert note.alarm.enabled is True
    assert note.alarm.triggered is False
    assert note.alarm.snoozed_until_iso == ""
    assert note.alarm.due_iso == "2026-12-09T09:00:00"


def test_dismiss_alarm_weekly_advances_seven_days(note_factory) -> None:
    note = note_factory(
        alarm=AlarmConfig(
            enabled=True,
            due_iso="2026-12-08T09:00:00",
            recurrence=Recurrence.WEEKLY,
            triggered=True,
        )
    )
    AlarmScheduler.dismiss_alarm(note)

    assert note.alarm.enabled is True
    assert note.alarm.triggered is False
    assert note.alarm.due_iso == "2026-12-15T09:00:00"
