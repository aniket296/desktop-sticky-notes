"""Unit tests for domain models and atomic StickyJsonStore persistence."""

from __future__ import annotations

import json
from pathlib import Path

from src.core.json_store import StickyJsonStore
from src.models.note_model import (
    AlarmConfig,
    Priority,
    Recurrence,
    StickyNote,
    StickyTheme,
    TaskItem,
    WindowGeometry,
)


def test_sticky_note_serialization_round_trip() -> None:
    note = StickyNote(
        note_id="note_roundtrip",
        title="Architecture Review",
        body_text="Finalize schema and backup rotation policy.",
        tasks=[
            TaskItem("tsk_1", "Review dataclasses", completed=True),
            TaskItem("tsk_2", "Write pytest suite", completed=False),
        ],
        priority=Priority.URGENT,
        tags=["#Work", "Architecture", "work"],
        theme=StickyTheme.LAVENDER,
        geometry=WindowGeometry(
            x=240,
            y=180,
            width=320,
            height=380,
            is_pinned=False,
            is_rolled_up=True,
            opacity=0.82,
        ),
        alarm=AlarmConfig(
            enabled=True,
            due_iso="2026-12-09T10:30:00",
            recurrence=Recurrence.DAILY,
            snoozed_until_iso="2026-12-09T10:45:00",
            triggered=False,
        ),
        is_open=True,
        is_archived=False,
        created_at="2026-12-07T08:00:00",
        updated_at="2026-12-07T09:00:00",
    )

    assert note.tags == ["work", "architecture"]
    assert note.completed_task_count == 1
    assert note.total_task_count == 2
    assert note.task_progress_ratio == 0.5

    raw = json.dumps(note.to_dict())
    restored = StickyNote.from_dict(json.loads(raw))
    assert restored.to_dict() == note.to_dict()
    assert restored.geometry.is_rolled_up is True
    assert restored.geometry.opacity == 0.82


def test_empty_task_progress_ratio() -> None:
    note = StickyNote(note_id="note_empty", title="Empty Tasks")
    assert note.completed_task_count == 0
    assert note.total_task_count == 0
    assert note.task_progress_ratio == 0.0


def test_json_store_load_missing_file_returns_empty(temp_store: StickyJsonStore) -> None:
    assert temp_store.load_notes() == []


def test_json_store_atomic_save_and_reload(
    temp_store: StickyJsonStore,
    sample_notes: list[StickyNote],
) -> None:
    temp_store.save_notes(sample_notes)

    assert temp_store.storage_path.exists()
    assert not temp_store.storage_path.with_name("notes.json.tmp").exists()

    reloaded = temp_store.load_notes()
    assert len(reloaded) == len(sample_notes)
    assert [n.title for n in reloaded] == [n.title for n in sample_notes]
    assert reloaded[0].tasks[0].completed is True


def test_json_store_rolling_backup_retention(
    temp_store: StickyJsonStore,
    sample_notes: list[StickyNote],
) -> None:
    # First save creates notes.json; next 5 saves should create backups, pruned to max_backups=3
    for idx in range(6):
        sample_notes[0].title = f"Revision {idx}"
        temp_store.save_notes(sample_notes)

    backups = list(temp_store.backup_dir.glob("*.bak"))
    assert len(backups) == 3


def test_json_store_recovers_from_corrupted_primary_file(
    temp_store: StickyJsonStore,
    sample_notes: list[StickyNote],
) -> None:
    temp_store.save_notes(sample_notes)
    sample_notes[0].title = "Updated Valid Title"
    temp_store.save_notes(sample_notes)

    # Corrupt the primary file
    temp_store.storage_path.write_text("{corrupted: [json", encoding="utf-8")

    recovered = temp_store.load_notes()
    assert len(recovered) == len(sample_notes)
    # Latest backup was taken right before the second save
    assert recovered[0].title == "Production Hotfix"
    # Primary file should now be repaired and readable JSON
    repaired_raw = json.loads(temp_store.storage_path.read_text(encoding="utf-8"))
    assert isinstance(repaired_raw["notes"], list)


def test_seed_starter_notes(temp_store: StickyJsonStore) -> None:
    starter = temp_store.seed_starter_notes()
    assert len(starter) == 3
    titles = [n.title for n in starter]
    assert "Today's Top Priorities" in titles
    assert "Release Checklist" in titles
    assert "Quick Scratchpad" in titles
    assert any(n.alarm.enabled for n in starter)
    assert all(n.is_open and not n.is_archived for n in starter)
