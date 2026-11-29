import random

from custom_components.salt_monitor.const import (
    BASIS_BLENDED,
    BASIS_MEASURED,
    BASIS_PREVIOUS,
    CONFIDENCE_HIGH,
    CONFIDENCE_LOW,
    CONFIDENCE_MEDIUM,
    DETAIL_INCONSISTENT,
    DETAIL_INSUFFICIENT,
    DETAIL_LEARNING,
    DETAIL_LOW,
    DETAIL_MEASURED,
    DETAIL_PREVIOUS,
    FORECAST_AVAILABLE,
    FORECAST_INSUFFICIENT,
    FORECAST_LEARNING,
    FORECAST_LOW,
    FORECAST_WAITING,
)
from custom_components.salt_monitor.forecast import compute, daily_values, trend

HOUR = 3600.0


def _line(days, start, per_day):
    """Hourly samples dropping `per_day` % per day."""
    return [[h * HOUR, start - per_day * h / 24] for h in range(int(days * 24))]


def test_trend_from_straight_line():
    tr = trend(_line(10, 90, 1.5))
    assert tr.days == 10
    assert round(tr.rate, 3) == 1.5
    assert tr.residual < 0.01


def test_days_with_too_few_samples_are_skipped():
    samples = _line(3, 90, 1) + [[5 * 24 * HOUR + h * HOUR, 80] for h in range(3)]
    assert len(daily_values(samples)) == 3


def test_trend_ignores_bad_days():
    samples = _line(12, 90, 2)
    for s in samples:
        if 5 * 24 * HOUR <= s[0] < 6 * 24 * HOUR:
            s[1] = 20  # a salt bridge or shifted lid for one whole day
    assert abs(trend(samples).rate - 2) < 0.1


def test_waiting_without_level():
    assert compute([], None, 20, 7).status == FORECAST_WAITING


def test_learning_reports_progress():
    fc = compute(_line(4, 90, 1), 86, 20, 7)
    assert fc.status == FORECAST_LEARNING
    assert fc.detail == DETAIL_LEARNING
    assert (fc.days_collected, fc.days_needed) == (4, 7)
    assert fc.days_low is None


def test_available_forecast():
    fc = compute(_line(10, 90, 2), 70, 20, 7)
    assert fc.status == FORECAST_AVAILABLE
    assert fc.basis == BASIS_MEASURED
    assert fc.detail == DETAIL_MEASURED
    assert fc.days_collected == 10
    assert fc.confidence == CONFIDENCE_MEDIUM
    assert round(fc.days_low, 1) == 25.0
    assert round(fc.days_empty, 1) == 35.0


def test_high_confidence_needs_long_smooth_trend():
    fc = compute(_line(20, 95, 2), 55, 20, 7)
    assert fc.confidence == CONFIDENCE_HIGH


def test_learned_rate_bridges_learning():
    fc = compute(_line(1, 100, 2), 98, 20, 7, learned_rate=2.0)
    assert fc.status == FORECAST_AVAILABLE
    assert fc.basis == BASIS_PREVIOUS
    assert fc.detail == DETAIL_PREVIOUS
    assert fc.confidence == CONFIDENCE_LOW
    assert round(fc.days_low, 1) == 39.0
    assert fc.measured_rate is None


def test_current_cycle_is_blended_with_learned_rate():
    # 10 days at 3 %/day, earlier cycles said 1 %/day.
    fc = compute(_line(10, 90, 3), 60, 20, 7, learned_rate=1.0)
    assert fc.basis == BASIS_BLENDED
    assert 1.0 < fc.rate < 3.0
    assert round(fc.measured_rate, 2) == 3.0
    # After the blend window the current cycle stands alone.
    fc = compute(_line(25, 95, 3), 20.5, 20, 7, learned_rate=1.0)
    assert fc.basis == BASIS_MEASURED
    assert round(fc.rate, 2) == 3.0


def test_insufficient_change():
    fc = compute(_line(10, 80, 0.1), 79, 20, 7)
    assert fc.status == FORECAST_INSUFFICIENT
    assert fc.detail == DETAIL_INSUFFICIENT
    assert fc.days_low is None


def test_inconsistent_readings():
    rng = random.Random(3)
    samples = []
    for day in range(12):
        level = 60 + rng.choice([-25, 25, -18, 18])
        samples += [[(day * 24 + h) * HOUR, level] for h in range(24)]
    fc = compute(samples, 60, 20, 7)
    assert fc.status == FORECAST_INSUFFICIENT
    assert fc.detail == DETAIL_INCONSISTENT


def test_low_reports_zero_days():
    fc = compute(_line(10, 35, 2), 15, 20, 7)
    assert fc.status == FORECAST_LOW
    assert fc.detail == DETAIL_LOW
    assert fc.days_low == 0
    assert round(fc.days_empty, 1) == 7.5
