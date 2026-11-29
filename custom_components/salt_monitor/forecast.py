"""Pure forecast maths for Salt Monitor (no Home Assistant imports)."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from .const import (
    BASIS_MEASURED,
    BASIS_PREVIOUS,
    DETAIL_INSUFFICIENT,
    DETAIL_WAITING,
    FORECAST_AVAILABLE,
    FORECAST_INSUFFICIENT,
    FORECAST_LEARNING,
    FORECAST_LOW,
    FORECAST_WAITING,
    MIN_RATE,
)

DAY = 86400.0


@dataclass(frozen=True)
class Forecast:
    """Result of one forecast calculation."""

    status: str
    details: str | None = None
    rate: float | None = None  # % per day, positive = salt going down
    days_low: float | None = None
    days_empty: float | None = None
    basis: str | None = None
    days_collected: float = 0.0


def span_days(samples: list[list[float]]) -> float:
    """Time covered by the samples, in days."""
    if len(samples) < 2:
        return 0.0
    return (samples[-1][0] - samples[0][0]) / DAY


def usage_rate(samples: list[list[float]]) -> float | None:
    """Salt usage in % per day from a least-squares line through the samples.

    Positive means the level is dropping. Returns None when there is no
    usable trend (too few samples or no time between them).
    """
    if len(samples) < 2:
        return None
    t0 = samples[0][0]
    xs = [(s[0] - t0) / DAY for s in samples]
    ys = [s[1] for s in samples]
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    var_x = sum((x - mean_x) ** 2 for x in xs)
    if var_x <= 0:
        return None
    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    return -(cov / var_x)


def smooth(values: list[float]) -> float | None:
    """Median of the recent raw readings; rejects single outliers."""
    return median(values) if values else None


def compute(
    samples: list[list[float]],
    level: float | None,
    threshold: float,
    min_days: float,
    previous_rate: float | None = None,
) -> Forecast:
    """Work out when the level reaches the low threshold."""
    if level is None:
        return Forecast(status=FORECAST_WAITING, details=DETAIL_WAITING)

    collected = span_days(samples)
    rate: float | None = None
    basis: str | None = None

    if collected >= min_days:
        measured = usage_rate(samples)
        if measured is not None and measured >= MIN_RATE:
            rate, basis = measured, BASIS_MEASURED
    elif previous_rate is not None and previous_rate >= MIN_RATE:
        # Right after a refill: reuse what the previous cycle taught us.
        rate, basis = previous_rate, BASIS_PREVIOUS

    days_empty = level / rate if rate else None

    if level <= threshold:
        return Forecast(
            status=FORECAST_LOW,
            rate=rate,
            days_low=0.0,
            days_empty=days_empty,
            basis=basis,
            days_collected=collected,
        )

    if rate is None:
        if collected < min_days:
            return Forecast(
                status=FORECAST_LEARNING,
                details=f"{int(collected)} of {int(min_days)} days collected",
                days_collected=collected,
            )
        return Forecast(
            status=FORECAST_INSUFFICIENT,
            details=DETAIL_INSUFFICIENT,
            days_collected=collected,
        )

    return Forecast(
        status=FORECAST_AVAILABLE,
        rate=rate,
        days_low=(level - threshold) / rate,
        days_empty=days_empty,
        basis=basis,
        days_collected=collected,
    )
