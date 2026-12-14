"""Deterministic Critical Path Method (CPM) engine.

Durations and lags are integer working-time units supplied by the caller.
This module deliberately does not infer calendars, productivity, or resources.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Iterable, Mapping

_RELATIONSHIPS = {"FS", "SS", "FF", "SF"}


@dataclass(frozen=True)
class Dependency:
    predecessor_id: str
    relationship: str = "FS"
    lag: int = 0


@dataclass(frozen=True)
class Activity:
    activity_id: str
    duration: int
    dependencies: tuple[Dependency, ...] = ()


@dataclass(frozen=True)
class ScheduleItem:
    activity_id: str
    early_start: int
    early_finish: int
    late_start: int
    late_finish: int
    total_float: int
    critical: bool


@dataclass(frozen=True)
class ScheduleResult:
    project_duration: int
    activities: Mapping[str, ScheduleItem]
    critical_path: tuple[str, ...]


def _relationship_offset(predecessor_duration: int, successor_duration: int,
                         relationship: str, lag: int) -> int:
    """Minimum successor-start offset from predecessor start."""
    if relationship == "FS":
        return predecessor_duration + lag
    if relationship == "SS":
        return lag
    if relationship == "FF":
        return predecessor_duration + lag - successor_duration
    if relationship == "SF":
        return lag - successor_duration
    raise ValueError(f"Unsupported relationship: {relationship}")


def calculate_cpm(activities: Iterable[Activity]) -> ScheduleResult:
    """Calculate early/late dates, total float, and a representative critical path.

    Dates are zero-based integer time offsets, not calendar dates. A
    zero-duration activity is a milestone. Negative durations are invalid.
    """
    items = list(activities)
    by_id: dict[str, Activity] = {}
    for activity in items:
        key = activity.activity_id.strip()
        if not key:
            raise ValueError("Activity ID must not be blank")
        if key in by_id:
            raise ValueError(f"Duplicate activity ID: {key}")
        if isinstance(activity.duration, bool) or not isinstance(activity.duration, int):
            raise ValueError(f"Duration must be an integer for {key}")
        if activity.duration < 0:
            raise ValueError(f"Duration must be non-negative for {key}")
        by_id[key] = activity

    if not by_id:
        return ScheduleResult(0, {}, ())

    successors: dict[str, list[tuple[str, int]]] = defaultdict(list)
    indegree = {key: 0 for key in by_id}
    edges: list[tuple[str, str, int]] = []
    for successor_id, activity in by_id.items():
        seen: set[tuple[str, str, int]] = set()
        for dependency in activity.dependencies:
            predecessor_id = dependency.predecessor_id
            relation = dependency.relationship.upper()
            if predecessor_id not in by_id:
                raise ValueError(f"Unknown predecessor {predecessor_id!r} for {successor_id}")
            if predecessor_id == successor_id:
                raise ValueError(f"Activity cannot depend on itself: {successor_id}")
            if relation not in _RELATIONSHIPS:
                raise ValueError(f"Unsupported relationship {relation!r} on {successor_id}")
            if isinstance(dependency.lag, bool) or not isinstance(dependency.lag, int):
                raise ValueError(f"Lag must be an integer on {successor_id}")
            signature = (predecessor_id, relation, dependency.lag)
            if signature in seen:
                raise ValueError(f"Duplicate dependency on {successor_id}: {signature}")
            seen.add(signature)
            offset = _relationship_offset(
                by_id[predecessor_id].duration, activity.duration, relation, dependency.lag
            )
            successors[predecessor_id].append((successor_id, offset))
            edges.append((predecessor_id, successor_id, offset))
            indegree[successor_id] += 1

    # Stable topological ordering makes output deterministic.
    ready = deque(sorted(key for key, degree in indegree.items() if degree == 0))
    topological: list[str] = []
    remaining = dict(indegree)
    while ready:
        current = ready.popleft()
        topological.append(current)
        for successor_id, _ in sorted(successors[current]):
            remaining[successor_id] -= 1
            if remaining[successor_id] == 0:
                ready.append(successor_id)
    if len(topological) != len(by_id):
        cyclic = sorted(key for key, degree in remaining.items() if degree > 0)
        raise ValueError(f"Dependency cycle detected involving: {', '.join(cyclic)}")

    early_start = {key: 0 for key in by_id}
    for predecessor_id in topological:
        for successor_id, offset in successors[predecessor_id]:
            early_start[successor_id] = max(
                early_start[successor_id], early_start[predecessor_id] + offset
            )
    early_finish = {
        key: early_start[key] + activity.duration for key, activity in by_id.items()
    }
    project_duration = max(early_finish.values(), default=0)

    late_start = {
        key: project_duration - activity.duration for key, activity in by_id.items()
    }
    incoming: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for predecessor_id, successor_id, offset in edges:
        incoming[successor_id].append((predecessor_id, offset))
    for successor_id in reversed(topological):
        for predecessor_id, offset in incoming[successor_id]:
            late_start[predecessor_id] = min(
                late_start[predecessor_id], late_start[successor_id] - offset
            )

    scheduled: dict[str, ScheduleItem] = {}
    for key, activity in by_id.items():
        total_float = late_start[key] - early_start[key]
        scheduled[key] = ScheduleItem(
            activity_id=key,
            early_start=early_start[key],
            early_finish=early_finish[key],
            late_start=late_start[key],
            late_finish=late_start[key] + activity.duration,
            total_float=total_float,
            critical=(total_float == 0),
        )

    # A representative path follows only tight, zero-float dependency edges.
    tight_successors: dict[str, list[str]] = defaultdict(list)
    tight_predecessors: dict[str, list[str]] = defaultdict(list)
    for predecessor_id, successor_id, offset in edges:
        if (scheduled[predecessor_id].critical and scheduled[successor_id].critical
                and early_start[successor_id] == early_start[predecessor_id] + offset):
            tight_successors[predecessor_id].append(successor_id)
            tight_predecessors[successor_id].append(predecessor_id)

    starts = sorted(
        key for key, item in scheduled.items()
        if item.critical and not tight_predecessors[key]
    )
    critical_path: list[str] = []
    if starts:
        current = starts[0]
        critical_path.append(current)
        while tight_successors[current]:
            next_id = sorted(tight_successors[current])[0]
            if next_id in critical_path:
                break
            critical_path.append(next_id)
            current = next_id

    return ScheduleResult(project_duration, scheduled, tuple(critical_path))
