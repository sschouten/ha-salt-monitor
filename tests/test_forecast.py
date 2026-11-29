from custom_components.salt_monitor.const import (
    BASIS_MEASURED,
    BASIS_PREVIOUS,
    FORECAST_AVAILABLE,
    FORECAST_INSUFFICIENT,
    FORECAST_LEARNING,
    FORECAST_LOW,
    FORECAST_WAITING,
)
from custom_components.salt_monitor.forecast import compute, usage_rate

HOUR = 3600.0


def _line(days, start, per_day):
    """Hourly samples dropping `per_day` % per day."""
    return [[h * HOUR, start - per_day * h / 24] for h in range(int(days * 24) + 1)]


def test_rate_from_straight_line():
    assert round(usage_rate(_line(10, 90, 1.5)), 3) == 1.5


def test_rate_needs_two_samples():
    assert usage_rate([[0, 50]]) is None


def test_waiting_without_level():
    assert compute([], None, 20, 7).status == FORECAST_WAITING


def test_learning_details_match_card_format():
    fc = compute(_line(4.5, 90, 1), 85.5, 20, 7)
    assert fc.status == FORECAST_LEARNING
    assert fc.details == "4 of 7 days collected"
    assert fc.days_low is None


def test_available_forecast():
    samples = _line(10, 90, 2)
    fc = compute(samples, 70, 20, 7)
    assert fc.status == FORECAST_AVAILABLE
    assert fc.basis == BASIS_MEASURED
    assert round(fc.days_low, 1) == 25.0
    assert round(fc.days_empty, 1) == 35.0


def test_previous_cycle_rate_bridges_learning():
    fc = compute(_line(1, 100, 2), 98, 20, 7, previous_rate=2.0)
    assert fc.status == FORECAST_AVAILABLE
    assert fc.basis == BASIS_PREVIOUS
    assert round(fc.days_low, 1) == 39.0


def test_insufficient_change():
    fc = compute(_line(10, 80, 0), 80, 20, 7)
    assert fc.status == FORECAST_INSUFFICIENT
    assert fc.days_low is None


def test_low_reports_zero_days():
    fc = compute(_line(10, 35, 2), 15, 20, 7)
    assert fc.status == FORECAST_LOW
    assert fc.days_low == 0
    assert round(fc.days_empty, 1) == 7.5
