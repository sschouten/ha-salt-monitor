"""Pure forecast maths for Salt Monitor (no Home Assistant imports).

The approach follows the SaltWatch firmware: hourly samples are reduced to
daily values, a robust Theil-Sen trend gives the usage, and a forecast is only
published when there is enough consistent evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from .const import (
    BASIS_BLENDED,
    BASIS_MEASURED,
    BASIS_PREVIOUS,
    BLEND_DAYS,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_MEDIUM,
    DETAIL_INCONSISTENT,
    DETAIL_INSUFFICIENT,
    DETAIL_LEARNING,
    DETAIL_LOW,
    DETAIL_MEASURED,
    DETAIL_PREVIOUS,
    DETAIL_WAITING,
    FORECAST_AVAILABLE,
    FORECAST_INSUFFICIENT,
    FORECAST_LEARNING,
    FORECAST_LOW,
    FORECAST_WAITING,
    MAX_RESIDUAL,
    MIN_DECLINE,
    MIN_RATE,
    MIN_SAMPLES_PER_DAY,
)

DAY = 86400.0


@dataclass(frozen=True)
class Trend:
    """Robust trend through the daily values of the current cycle."""

    days: int = 0  # number of trustworthy daily values
    span: float = 0.0  # days between first and last daily value
    rate: float | None = None  # % per day, positive = salt going down
    residual: float | None = None  # median absolute deviation from the line

    @property
    def decline(self) -> float:
        return (self.rate or 0.0) * self.span


@dataclass(frozen=True)
class Forecast:
    """Result of one forecast calculation."""

    status: str
    detail: str | None = None  # key explaining the status, see DETAIL_* constants
    rate: float | None = None
    days_low: float | None = None
    days_empty: float | None = None
    basis: str | None = None
    confidence: str | None = None
    days_collected: int = 0
    days_needed: int = 0
    measured_rate: float | None = None  # trustworthy rate of this cycle only


def daily_values(samples: list[list[float]]) -> list[tuple[float, float]]:
    """Reduce hourly samples to one (day, level) point per day.

    A day only counts when it has enough samples, so outages and restarts
    cannot pass for salt usage. The level is the median of the day.
    """
    buckets: dict[int, list[list[float]]] = {}
    for sample in samples:
        buckets.setdefault(int(sample[0] // DAY), []).append(sample)
    points: list[tuple[float, float]] = []
    for key in sorted(buckets):
        bucket = buckets[key]
        if len(bucket) < MIN_SAMPLES_PER_DAY:
            continue
        when = sum(s[0] for s in bucket) / len(bucket) / DAY
        points.append((when, median(s[1] for s in bucket)))
    return points


def trend(samples: list[list[float]]) -> Trend:
    """Theil-Sen trend: the median of the slopes between all pairs of days."""
    points = daily_values(samples)
    if len(points) < 2:
        return Trend(days=len(points))
    slopes = [
        (y2 - y1) / (x2 - x1)
        for i, (x1, y1) in enumerate(points)
        for x2, y2 in points[i + 1 :]
        if x2 > x1
    ]
    slope = median(slopes)
    intercept = median(y - slope * x for x, y in points)
    residual = median(abs(y - (intercept + slope * x)) for x, y in points)
    return Trend(
        days=len(points),
        span=points[-1][0] - points[0][0],
        rate=-slope,
        residual=residual,
    )


def smooth(values: list[float]) -> float | None:
    """Median of the recent raw readings; rejects single outliers."""
    return median(values) if values else None


def _confidence(basis: str, tr: Trend, has_learned: bool) -> str:
    if basis == BASIS_PREVIOUS:
        return CONFIDENCE_LOW
    smooth_trend = tr.residual is not None and tr.residual <= MAX_RESIDUAL / 2
    if tr.days >= 14 and smooth_trend and (tr.decline >= 10 or has_learned):
        return CONFIDENCE_HIGH
    return CONFIDENCE_MEDIUM


def compute(
    samples: list[list[float]],
    level: float | None,
    threshold: float,
    min_days: float,
    learned_rate: float | None = None,
    tr: Trend | None = None,
) -> Forecast:
    """Work out when the level reaches the low threshold."""
    if level is None:
        return Forecast(status=FORECAST_WAITING, detail=DETAIL_WAITING)

    if tr is None:
        tr = trend(samples)
    learned = learned_rate if learned_rate and learned_rate >= MIN_RATE else None
    enough_days = tr.days >= min_days and tr.span >= min_days - 1
    consistent = tr.residual is not None and tr.residual <= MAX_RESIDUAL
    measured = (
        tr.rate
        if enough_days and consistent and tr.rate is not None and tr.decline >= MIN_DECLINE
        else None
    )

    rate: float | None = None
    basis: str | None = None
    detail: str | None = None
    if measured is not None and learned is not None:
        # Recent evidence gradually outweighs what earlier cycles taught us.
        weight = min(1.0, tr.span / BLEND_DAYS)
        rate = weight * measured + (1 - weight) * learned
        basis = BASIS_BLENDED if weight < 1 else BASIS_MEASURED
        detail = DETAIL_MEASURED
    elif measured is not None:
        rate, basis, detail = measured, BASIS_MEASURED, DETAIL_MEASURED
    elif learned is not None:
        # Right after a refill, or while this cycle is too flat or too noisy.
        rate, basis, detail = learned, BASIS_PREVIOUS, DETAIL_PREVIOUS

    common = {
        "days_collected": tr.days,
        "days_needed": int(min_days),
        "measured_rate": measured,
    }
    if rate is not None and rate < MIN_RATE:
        rate = None

    if level <= threshold:
        return Forecast(
            status=FORECAST_LOW,
            detail=DETAIL_LOW,
            rate=rate,
            days_low=0.0,
            days_empty=level / rate if rate else None,
            basis=basis if rate else None,
            confidence=_confidence(basis, tr, learned is not None) if rate and basis else None,
            **common,
        )

    if rate is None or basis is None:
        if not enough_days:
            return Forecast(
                status=FORECAST_LEARNING,
                detail=DETAIL_LEARNING,
                **common,
            )
        return Forecast(
            status=FORECAST_INSUFFICIENT,
            detail=DETAIL_INSUFFICIENT if consistent else DETAIL_INCONSISTENT,
            **common,
        )

    return Forecast(
        status=FORECAST_AVAILABLE,
        detail=detail,
        rate=rate,
        days_low=(level - threshold) / rate,
        days_empty=level / rate,
        basis=basis,
        confidence=_confidence(basis, tr, learned is not None),
        **common,
    )
