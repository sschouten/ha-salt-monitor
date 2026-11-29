"""Start with a forecast right away by replaying the level sensor's own history."""

from __future__ import annotations

from datetime import timedelta
from functools import partial
from statistics import median
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .forecast import DAY

HOUR = 3600.0


def hourly_points(
    raw: list[tuple[float, float]], means: list[tuple[float, float]] | None = None
) -> list[list[float]]:
    """One [timestamp, level] per hour.

    Raw readings win; hours without raw readings fall back to the hourly mean
    from the long-term statistics, which reach further back.
    """
    buckets: dict[int, list[float]] = {}
    for ts, value in raw:
        if 0 <= value <= 100:
            buckets.setdefault(int(ts // HOUR), []).append(value)
    points = {hour: median(values) for hour, values in buckets.items()}
    for ts, value in means or []:
        hour = int(ts // HOUR)
        if hour not in points and 0 <= value <= 100:
            points[hour] = value
    return [[hour * HOUR + HOUR / 2, round(points[hour], 2)] for hour in sorted(points)]


def replay(
    points: list[list[float]], jump: float, keep: float
) -> tuple[list[list[float]], list[dict[str, Any]], list[list[list[float]]]]:
    """Walk through hourly points the way the live monitor would.

    Returns the samples of the current fill, the refills that were found and
    the samples of every finished fill (to learn the usage from).
    """
    samples: list[list[float]] = []
    refills: list[dict[str, Any]] = []
    finished: list[list[list[float]]] = []
    last_refill_ts: float | None = None

    for index, (ts, value) in enumerate(points):
        if samples:
            # Same rule as the live monitor: a refill is a rise within the hour.
            reference = samples[-1][1]
            if value - reference >= jump:
                if index + 1 >= len(points):
                    break  # too fresh to judge; the live monitor takes over
                if points[index + 1][1] - reference < jump * keep:
                    continue  # a spike, for example an open lid
                lasted = (ts - last_refill_ts) / DAY if last_refill_ts else None
                refills.append(
                    {
                        "time": dt_util.utc_from_timestamp(ts).isoformat(),
                        "before": round(reference, 1),
                        "after": round(value, 1),
                        "added": round(value - reference, 1),
                        "lasted_days": round(lasted, 1) if lasted is not None else None,
                        "manual": False,
                        "imported": True,
                    }
                )
                finished.append(samples)
                samples = [[ts, value]]
                last_refill_ts = ts
                continue
        samples.append([ts, value])
    return samples, refills, finished


async def async_load_history(
    hass: HomeAssistant, entity_id: str, days: float
) -> list[list[float]]:
    """Hourly levels of the source sensor from the recorder, oldest first."""
    if "recorder" not in hass.config.components:
        return []
    from homeassistant.components.recorder import get_instance, history, statistics

    start = dt_util.utcnow() - timedelta(days=days)
    instance = get_instance(hass)

    means: list[tuple[float, float]] = []
    stats = await instance.async_add_executor_job(
        statistics.statistics_during_period, hass, start, None, {entity_id}, "hour", None, {"mean"}
    )
    for row in stats.get(entity_id, []):
        if row.get("mean") is not None:
            means.append((float(row["start"]), float(row["mean"])))

    raw: list[tuple[float, float]] = []
    states = await instance.async_add_executor_job(
        partial(
            history.state_changes_during_period,
            hass,
            start,
            None,
            entity_id,
            no_attributes=True,
            include_start_time_state=False,
        )
    )
    for state in states.get(entity_id, []):
        try:
            value = float(state.state)
        except (TypeError, ValueError):
            continue
        if value == value:
            raw.append((state.last_updated.timestamp(), value))

    return hourly_points(raw, means)
