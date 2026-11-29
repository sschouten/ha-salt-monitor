"""The history import against a real (in-memory) recorder."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.salt_monitor.history import async_load_history

LEVEL = "sensor.salt_level"


async def test_load_history_from_recorder(
    recorder_mock, hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    level = 80.0
    for _ in range(72):  # three days, one reading every 20 minutes
        for _ in range(3):
            freezer.tick(timedelta(minutes=20))
            level -= 0.02
            hass.states.async_set(LEVEL, f"{level:.2f}", {"unit_of_measurement": "%"})
            await hass.async_block_till_done()
    hass.states.async_set(LEVEL, "unavailable")
    await async_wait_recording_done(hass)

    points = await async_load_history(hass, LEVEL, 60)
    assert 70 <= len(points) <= 74
    assert points == sorted(points)
    assert abs(points[0][1] - 79.96) < 0.1
    assert abs(points[-1][1] - level) < 0.1
    # Oldest point is about three days back.
    assert abs((dt_util.utcnow().timestamp() - points[0][0]) / 3600 - 72) < 2


async def test_no_recorder_means_no_history(hass: HomeAssistant):
    assert await async_load_history(hass, LEVEL, 60) == []
