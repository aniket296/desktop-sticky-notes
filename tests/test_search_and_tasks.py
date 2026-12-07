"""Unit tests for search, priority/tag filtering, and KPI metrics."""

from __future__ import annotations

from src.core.search_filter import (
    compute_dashboard_metrics,
    extract_all_tags,
    filter_notes,
)
from src.models.note_model import Priority, StickyNote


def test_filter_notes_excludes_archived_by_default_and_sorts_by_priority(
    sample_notes: list[StickyNote],
) -> None:
    result = filter_notes(sample_notes)
    assert [n.title for n in result] == [
        "Production Hotfix",
        "Sprint Planning",
        "Weekend Errands",
    ]


def test_filter_notes_includes_archived_when_requested(sample_notes: list[StickyNote]) -> None:
    result = filter_notes(sample_notes, include_archived=True)
    assert [n.title for n in result] == [
        "Production Hotfix",
        "Sprint Planning",
        "Completed Tax Filing",
        "Weekend Errands",
    ]


def test_filter_notes_query_matches_title_body_task_and_tag(
    sample_notes: list[StickyNote],
) -> None:
    # Match title
    assert [n.title for n in filter_notes(sample_notes, query="hotfix")] == ["Production Hotfix"]
    # Match body
    assert [n.title for n in filter_notes(sample_notes, query="velocity")] == ["Sprint Planning"]
    # Match embedded task text
    assert [n.title for n in filter_notes(sample_notes, query="Ethiopian")] == ["Weekend Errands"]
    # Match tag with or without leading '#'
    assert [n.title for n in filter_notes(sample_notes, query="#incident")] == ["Production Hotfix"]


def test_filter_notes_by_priority_and_tag(sample_notes: list[StickyNote]) -> None:
    high_only = filter_notes(sample_notes, priority=Priority.HIGH)
    assert [n.title for n in high_only] == ["Sprint Planning"]

    work_tag = filter_notes(sample_notes, tag="#WORK")
    assert [n.title for n in work_tag] == ["Production Hotfix", "Sprint Planning"]


def test_extract_all_tags_sorted_by_frequency_then_alpha(sample_notes: list[StickyNote]) -> None:
    tags = extract_all_tags(sample_notes)
    assert tags == [
        ("personal", 2),
        ("work", 2),
        ("finance", 1),
        ("incident", 1),
        ("planning", 1),
    ]


def test_compute_dashboard_metrics(sample_notes: list[StickyNote]) -> None:
    metrics = compute_dashboard_metrics(sample_notes)
    assert metrics.total_notes == 4
    assert metrics.open_notes == 2
    assert metrics.archived_notes == 1
    assert metrics.total_tasks == 5
    assert metrics.completed_tasks == 3
    assert metrics.pending_tasks == 2
    assert metrics.urgent_notes == 1
    assert metrics.active_alarms == 2
