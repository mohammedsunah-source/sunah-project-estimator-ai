# SUNAH Project Planning & Scheduling Engine

## Scope of the first increment

The first increment provides a deterministic, dependency-driven Critical Path Method (CPM) calculation core. It accepts activities with integer durations and predecessor relationships, then calculates early dates, late dates, total float, project duration, and a representative critical path.

## Supported relationship logic

Time is represented as zero-based integer time offsets with half-open activity intervals [start, finish). The engine supports:

- FS (Finish-to-Start): successor start >= predecessor start + predecessor duration + lag
- SS (Start-to-Start): successor start >= predecessor start + lag
- FF (Finish-to-Finish): successor start >= predecessor start + predecessor duration + lag - successor duration
- SF (Start-to-Finish): successor start >= predecessor start + lag - successor duration

Lags are integer time units and may be negative. Durations must be non-negative integers; zero-duration activities represent milestones. Unknown predecessors, duplicate IDs/dependencies, self-dependencies, unsupported relationship types, invalid durations/lags, and dependency cycles are rejected.

## Current limitations

- Dates are relative offsets, not calendar dates.
- The caller is responsible for supplying durations and the time unit consistently.
- No workweek, holiday, shift, or project-specific calendar is applied yet.
- No resource leveling, productivity-based duration calculation, cost loading, baseline management, progress update, earned value, or delay analysis is included in this increment.
- Critical-path output is a deterministic representative path; total-float values and the complete activity map must be reviewed where multiple critical paths exist.

## Validation

Run:

```bash
python -m unittest discover -s tests -p 'test_planning_*.py' -v
```

The tests cover chain and parallel-path examples, all four dependency relationships, milestones, empty schedules, invalid inputs, and cycle detection.

## Engineering governance

The engine calculates schedule logic; it does not invent durations or productivity rates. Future duration-estimation inputs must retain their source, unit, assumptions, and confidence/status. Contractual calendars, constraints, and approved baseline changes must be represented explicitly before the engine is used for a live contractual programme.
