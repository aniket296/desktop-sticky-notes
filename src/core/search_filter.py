"""Search, priority/#tag filtering, and task completion KPI calculations."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Optional

from src.models.note_model import Priority, StickyNote

_PRIORITY_RANK: dict[Priority, int] = {
    Priority.URGENT: 0,
    Priority.HIGH: 1,
    Priority.MEDIUM: 2,
    Priority.LOW: 3,
}


@dataclass(frozen=True)
class DashboardMetrics:
    """Aggregate KPI statistics for the Master Manager Dashboard."""

    total_notes: int
    open_notes: int
    archived_notes: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    urgent_notes: int
    active_alarms: int


def filter_notes(
    notes: list[StickyNote],
    query: str = "",
    priority: Optional[Priority] = None,
    tag: Optional[str] = None,
    include_archived: bool = False,
) -> list[StickyNote]:
    """Filter sticky notes by query, priority, tag, and archive state.

    Matches `query` (case-insensitive) across title, body text, task descriptions,
    and `#tags`. Sorts by priority (`URGENT` -> `HIGH` -> `MEDIUM` -> `LOW`) and
    then by `updated_at` descending.
    """
    normalized_query = query.strip().lower()
    normalized_tag = tag.strip().lstrip("#").lower() if tag else ""

    matched: list[StickyNote] = []
    for note in notes:
        if not include_archived and note.is_archived:
            continue

        if priority is not None and note.priority != priority:
            continue

        if normalized_tag:
            note_tags_lower = {t.lower().lstrip("#") for t in note.tags}
            if normalized_tag not in note_tags_lower:
                continue

        if normalized_query:
            if not _matches_query(note, normalized_query):
                continue

        matched.append(note)

    # Sort by updated_at descending first, then stable sort by priority rank ascending
    matched.sort(key=lambda n: n.updated_at or "", reverse=True)
    matched.sort(key=lambda n: _PRIORITY_RANK.get(n.priority, 99))
    return matched


def _matches_query(note: StickyNote, query_lower: str) -> bool:
    if query_lower in note.title.lower():
        return True
    if query_lower in note.body_text.lower():
        return True
    for task in note.tasks:
        if query_lower in task.text.lower():
            return True
    stripped_query = query_lower.lstrip("#")
    for tag in note.tags:
        tag_lower = tag.lower().lstrip("#")
        if stripped_query and stripped_query in tag_lower:
            return True
        if query_lower in f"#{tag_lower}":
            return True
    return False


def extract_all_tags(notes: list[StickyNote]) -> list[tuple[str, int]]:
    """Return sorted `(tag, count)` pairs across all notes (count desc, tag asc)."""
    counts: Counter[str] = Counter()
    for note in notes:
        for tag in note.tags:
            cleaned = tag.strip().lstrip("#").lower()
            if cleaned:
                counts[cleaned] += 1
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))


def compute_dashboard_metrics(notes: list[StickyNote]) -> DashboardMetrics:
    """Compute live KPI counts across all notes and embedded checklists."""
    total_notes = len(notes)
    archived_notes = sum(1 for n in notes if n.is_archived)
    active_notes = [n for n in notes if not n.is_archived]
    open_notes = sum(1 for n in active_notes if n.is_open)

    total_tasks = sum(n.total_task_count for n in active_notes)
    completed_tasks = sum(n.completed_task_count for n in active_notes)
    pending_tasks = total_tasks - completed_tasks

    urgent_notes = sum(1 for n in active_notes if n.priority == Priority.URGENT)
    active_alarms = sum(1 for n in active_notes if n.alarm.enabled)

    return DashboardMetrics(
        total_notes=total_notes,
        open_notes=open_notes,
        archived_notes=archived_notes,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        urgent_notes=urgent_notes,
        active_alarms=active_alarms,
    )
