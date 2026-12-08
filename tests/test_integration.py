from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.salt_monitor.const import DOMAIN

LEVEL = "sensor.salt_level"
WATER = "sensor.water_meter"
ATTRS = {"unit_of_measurement": "%"}
WATER_ATTRS = {"unit_of_measurement": "m³", "device_class": "water"}
TARGETS = ["whatsapp.send_message 123@g.us", "notify.mobile_app_phone"]


EVENTS = ["forecast", "low", "empty", "refill", "bridge", "health"]  # monthly off in tests


def _options(options):
    """Tests name the notifications they do not want as notify_<kind>: False."""
    options = dict(options or {})
    events = list(EVENTS)
    for key in [k for k in options if k.startswith("notify_") and isinstance(options[k], bool)]:
        kind = key.removeprefix("notify_")
        wanted = options.pop(key)
        if wanted and kind not in events:
            events.append(kind)
        if not wanted and kind in events:
            events.remove(kind)
    options.setdefault("notify_events", events)
    return options


async def _setup(hass: HomeAssistant, level="90", options=None, version=3, data=None):
    hass.states.async_set(LEVEL, level, ATTRS)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Salt Monitor",
        version=version,
        data=data
        or {"name": "Salt Monitor", "level_entity": LEVEL, "notify_targets": TARGETS},
        options={
            "smoothing_samples": 1,
            "refill_confirm": 0,
            "drop_jump": 0,
            **(_options(options) if version == 3 else (options or {})),
        },
        unique_id=LEVEL,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _mock_notify(hass):
    return (
        async_mock_service(hass, "whatsapp", "send_message"),
        async_mock_service(hass, "notify", "mobile_app_phone"),
    )


async def _feed(hass, freezer: FrozenDateTimeFactory, days: float, start: float, per_day: float):
    """Advance in 1 hour steps while the level drops."""
    level = start
    for _ in range(int(days * 24)):
        freezer.tick(timedelta(hours=1))
        level -= per_day / 24
        hass.states.async_set(LEVEL, f"{level:.2f}", ATTRS)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    return level


async def _hours(hass, freezer, hours, step_minutes=60):
    for _ in range(int(hours * 60 / step_minutes)):
        freezer.tick(timedelta(minutes=step_minutes))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()


def _state(hass, key, platform="sensor"):
    return hass.states.get(f"{platform}.salt_monitor_{key}")


def _monitor(hass):
    return hass.config_entries.async_entries(DOMAIN)[0].runtime_data


async def test_setup_and_default_entities(hass: HomeAssistant):
    await _setup(hass)
    assert float(_state(hass, "level").state) == 90
    assert _state(hass, "status").state == "good"
    forecast = _state(hass, "forecast_status")
    assert forecast.state == "learning"
    assert forecast.attributes["days_collected"] == 0
    assert forecast.attributes["days_needed"] == 7
    assert forecast.attributes["detail_text"] == "0 of 7 days collected"
    assert _state(hass, "days_until_low").state == "unknown"
    assert _state(hass, "low_threshold", "number").state == "20.0"
    assert _state(hass, "low_salt", "binary_sensor").state == "off"
    # Less used entities are off by default; optional ones are absent.
    registry = er.async_get(hass)
    for key in ("days_until_empty", "forecast_confidence", "forecast_details", "samples"):
        assert registry.async_get(f"sensor.salt_monitor_{key}").disabled
        assert _state(hass, key) is None
    assert registry.async_get("sensor.salt_monitor_remaining") is None
    assert registry.async_get("binary_sensor.salt_monitor_salt_bridge") is None


async def test_dutch_texts(hass: HomeAssistant):
    hass.config.language = "nl"
    await _setup(hass)
    assert _state(hass, "forecast_status").attributes["detail_text"] == "0 van 7 dagen verzameld"


async def test_forecast_after_learning(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    await _setup(hass)
    level = await _feed(hass, freezer, 10, 90, 2)
    assert round(level) == 70
    forecast = _state(hass, "forecast_status")
    assert forecast.state == "available"
    assert forecast.attributes["confidence"] == "medium"
    assert forecast.attributes["detail_text"].startswith("Based on 1")
    low = _state(hass, "days_until_low")
    assert abs(float(low.state) - 25) < 1
    assert abs(low.attributes["days_until_empty"] - 35) < 1
    assert abs(float(_state(hass, "usage_per_day").state) - 2) < 0.05
    assert _state(hass, "expected_low_date").state not in ("unknown", "unavailable")


async def test_forecast_warning_sent_once_to_every_target(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    whatsapp, mobile = _mock_notify(hass)
    await _setup(hass, level="50")
    await _feed(hass, freezer, 10, 50, 2)  # 30 %, 5 days until 20 %
    assert len(whatsapp) == 1
    assert whatsapp[0].data["target"] == "123@g.us"
    assert len(mobile) == 1
    assert mobile[0].data["title"] == "Salt Monitor"
    assert "target" not in mobile[0].data


async def test_notify_entity_target(hass: HomeAssistant):
    """A notify entity is addressed through notify.send_message."""
    calls = async_mock_service(hass, "notify", "send_message")
    hass.states.async_set("notify.living_room", "unknown")
    await _setup(
        hass,
        level="30",
        data={"name": "Salt Monitor", "level_entity": LEVEL, "notify_targets": ["notify.living_room"]},
        options={"notify_forecast": False},
    )
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert calls[0].data["entity_id"] in ("notify.living_room", ["notify.living_room"])


async def test_low_and_empty_alerts(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, mobile = _mock_notify(hass)
    events = []
    hass.bus.async_listen("salt_monitor_alert", lambda e: events.append(e.data["type"]))
    await _setup(hass, level="30", options={"notify_forecast": False})

    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "low"
    assert _state(hass, "forecast_status").state == "low"
    assert float(_state(hass, "days_until_low").state) == 0
    assert _state(hass, "low_salt", "binary_sensor").state == "on"
    assert len(calls) == 1
    # The phone gets a button to confirm the refill.
    action = mobile[0].data["data"]["actions"][0]
    assert action["action"].startswith("SALT_MONITOR_REFILLED_")
    assert action["title"] == "Refilled"

    hass.states.async_set(LEVEL, "18", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1  # not repeated

    hass.states.async_set(LEVEL, "4", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 2
    assert events == ["low", "empty"]


async def test_notification_button_marks_refill(hass: HomeAssistant):
    _mock_notify(hass)
    await _setup(hass, level="19")
    action = _monitor(hass).mobile_action
    hass.bus.async_fire("mobile_app_notification_action", {"action": "SOMETHING_ELSE"})
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    hass.bus.async_fire("mobile_app_notification_action", {"action": action})
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").attributes["manual"] is True


async def test_refill_detected_and_forecast_reuses_previous_rate(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    await _setup(hass, options={"notify_forecast": False})
    await _feed(hass, freezer, 10, 90, 2)

    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "100", ATTRS)
    await hass.async_block_till_done()

    refill = _state(hass, "last_refill")
    assert abs(refill.attributes["added"] - 30) <= 1
    assert refill.attributes["manual"] is False
    assert len(calls) == 1
    forecast = _state(hass, "forecast_status")
    assert forecast.state == "available"
    assert forecast.attributes["basis"] == "previous_cycle"
    assert forecast.attributes["confidence"] == "low"
    assert abs(float(_state(hass, "days_until_low").state) - 40) < 1.5
    assert abs(_state(hass, "usage_per_day").attributes["learned_usage"] - 2) < 0.1


async def test_outlier_does_not_count_as_refill(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    await _setup(hass, level="50", options={"smoothing_samples": 5})
    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "50", ATTRS)
        await hass.async_block_till_done()

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "95", ATTRS)  # one spike
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert _state(hass, "forecast_status").state == "confirming_refill"
    assert float(_state(hass, "level").state) == 50

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "50", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert _state(hass, "forecast_status").state == "learning"


async def test_refill_to_constant_value_is_confirmed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """A tank filled to 100 % keeps reporting the same value; that must still confirm."""
    _mock_notify(hass)
    await _setup(hass, level="40", options={"smoothing_samples": 5})
    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "40", ATTRS)
        await hass.async_block_till_done()
    for _ in range(2):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "100", ATTRS)
        await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "confirming_refill"
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "100", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").attributes["added"] == 60
    assert float(_state(hass, "level").state) == 100


async def test_refill_waits_for_confirmation(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="40", options={"refill_confirm": 30})
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "95", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "confirming_refill"
    assert _state(hass, "last_refill").state == "unknown"
    assert float(_state(hass, "level").state) == 95
    assert len(calls) == 0
    await _hours(hass, freezer, 35 / 60, step_minutes=5)
    assert _state(hass, "last_refill").attributes["added"] == 55
    assert len(calls) == 1


async def test_refill_confirmed_early_when_readings_are_steady(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """With the lid back on the level is steady; no need to wait the full 30 minutes."""
    _mock_notify(hass)
    await _setup(hass, level="40", options={"refill_confirm": 30, "smoothing_samples": 5})
    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "40", ATTRS)
        await hass.async_block_till_done()
    # Lid off: the sensor sees all sorts of things for two minutes.
    for value in ("97", "12", "88"):
        freezer.tick(timedelta(seconds=40))
        hass.states.async_set(LEVEL, value, ATTRS)
        await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    # Lid on: steady readings around 92.
    for minute in range(8):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "92" if minute % 2 else "91.5", ATTRS)
        await hass.async_block_till_done()
    refill = _state(hass, "last_refill")
    assert refill.state != "unknown"
    assert abs(refill.attributes["added"] - 52) <= 1


async def test_refill_candidate_is_dropped_when_level_falls_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """An open lid makes the sensor read high for a while; that is not a refill."""
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="40", options={"refill_confirm": 30})
    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "95", ATTRS)
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "41", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "learning"
    await _hours(hass, freezer, 40 / 60, step_minutes=5)
    assert _state(hass, "last_refill").state == "unknown"
    assert len(calls) == 0


async def test_low_reminder_repeats(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="30", options={"notify_forecast": False, "remind_days": 3})
    hass.states.async_set(LEVEL, "18", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1
    await _hours(hass, freezer, 7 * 24)
    assert len(calls) == 3  # first alert, then after 3 and 6 days
    assert "6" in calls[-1].data["message"]


async def test_sensor_unreachable_and_recovered(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    await _setup(hass)
    hass.states.async_set(LEVEL, "unavailable")
    await hass.async_block_till_done()
    assert float(_state(hass, "level").state) == 90  # still within grace
    assert len(calls) == 0
    freezer.tick(timedelta(minutes=36))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "sensor_fault"
    assert _state(hass, "level").state == "unknown"
    assert _state(hass, "sensor_problem", "binary_sensor").state == "on"
    assert len(calls) == 1
    hass.states.async_set(LEVEL, "89", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "good"
    assert len(calls) == 2


async def test_threshold_number_and_manual_refill(hass: HomeAssistant):
    _mock_notify(hass)
    await _setup(hass, level="30")
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.salt_monitor_low_threshold", "value": 40},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "low"
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.salt_monitor_mark_refilled"}, blocking=True
    )
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").attributes["manual"] is True


async def test_state_survives_reload(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    entry = await _setup(hass)
    await _feed(hass, freezer, 10, 90, 2)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "available"
    assert abs(float(_state(hass, "days_until_low").state) - 25) < 1


async def test_noisy_stepwise_usage(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    """Regeneration steps plus sensor noise still give a sane forecast and no false refill."""
    import random

    rng = random.Random(7)
    _mock_notify(hass)
    await _setup(hass, level="90", options={"smoothing_samples": 5, "notify_forecast": False})
    true = 90.0
    for hour in range(24 * 21):
        if hour % 72 == 0 and hour:
            true -= 4.5  # one regeneration every 3 days = 1.5 %/day
        for _ in range(4):
            freezer.tick(timedelta(minutes=15))
            noisy = round(true + rng.uniform(-2.5, 2.5))
            hass.states.async_set(LEVEL, str(noisy), ATTRS)
            async_fire_time_changed(hass, dt_util.utcnow())
            await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert _state(hass, "forecast_status").state == "available"
    usage = float(_state(hass, "usage_per_day").state)
    assert 1.2 < usage < 1.8, usage
    expected = (true - 20) / 1.5
    assert abs(float(_state(hass, "days_until_low").state) - expected) < 6


# ----------------------------------------------------------------- kilograms
async def test_kilograms_bags_and_cost(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, _ = _mock_notify(hass)
    await _setup(
        hass,
        level="90",
        options={"capacity_kg": 50, "bag_kg": 10, "bag_price": 8, "notify_forecast": False},
    )
    await _feed(hass, freezer, 10, 90, 2)  # 70 %
    assert abs(float(_state(hass, "remaining").state) - 35) < 0.6
    assert _state(hass, "bags_needed").state == "1"  # 15 kg of room, 10 kg bags
    monthly = float(_state(hass, "usage_per_month").state)
    assert abs(monthly - 2 / 100 * 50 * 30.4) < 1
    assert abs(float(_state(hass, "yearly_cost").state) - monthly * 12 / 10 * 8) < 3
    attrs = _state(hass, "level").attributes
    assert attrs["capacity_kg"] == 50 and attrs["bags_needed"] == 1

    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "100", ATTRS)
    await hass.async_block_till_done()
    assert abs(_state(hass, "last_refill").attributes["added_kg"] - 15) < 0.6
    assert "15 kg" in calls[-1].data["message"]


# --------------------------------------------------------------- salt bridge
async def test_salt_bridge_detected_from_water_usage(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    hass.states.async_set(WATER, "100.000", WATER_ATTRS)
    await _setup(
        hass,
        level="60",
        options={"water_entity": WATER, "bridge_liters": 4000, "notify_forecast": False},
    )
    assert _state(hass, "salt_bridge", "binary_sensor").state == "off"

    # 3 m3 of water, salt drops 4 points: normal, counter restarts.
    hass.states.async_set(WATER, "103.000", WATER_ATTRS)
    hass.states.async_set(LEVEL, "56", ATTRS)
    await hass.async_block_till_done()
    assert float(_state(hass, "water_since_level_drop").state) == 0
    assert abs(float(_state(hass, "usage_per_m3").state) - 4 / 3) < 0.01

    # 4.5 m3 more and the level does not move: bridge.
    hass.states.async_set(WATER, "107.500", WATER_ATTRS)
    await hass.async_block_till_done()
    assert float(_state(hass, "water_since_level_drop").state) == 4500
    assert _state(hass, "salt_bridge", "binary_sensor").state == "on"
    assert _state(hass, "status").state == "salt_bridge"
    assert len(calls) == 1 and "4500" in calls[0].data["message"]

    hass.states.async_set(WATER, "108.000", WATER_ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1  # once

    hass.states.async_set(LEVEL, "53", ATTRS)  # salt moves again
    await hass.async_block_till_done()
    assert _state(hass, "salt_bridge", "binary_sensor").state == "off"
    assert _state(hass, "status").state == "good"


# ------------------------------------------------------------------ vacation
async def test_vacation_pauses_forecast_clock(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    _mock_notify(hass)
    hass.states.async_set("person.resident", "home")
    await _setup(
        hass, options={"presence_entity": "person.resident", "notify_forecast": False}
    )
    level = await _feed(hass, freezer, 8, 90, 2)
    before = float(_state(hass, "usage_per_day").state)
    assert abs(before - 2) < 0.05

    # Ten days away: no usage, the level stays where it is.
    hass.states.async_set("person.resident", "not_home")
    await _hours(hass, freezer, 30)
    forecast = _state(hass, "forecast_status")
    assert forecast.state == "paused"
    assert forecast.attributes["on_vacation"] is True
    assert _state(hass, "days_until_low").state == "unknown"
    await _hours(hass, freezer, 9 * 24)

    hass.states.async_set("person.resident", "home")
    await hass.async_block_till_done()
    await _feed(hass, freezer, 3, level, 2)
    # Without the pause the flat ten days would drag the usage far below 2.
    assert abs(float(_state(hass, "usage_per_day").state) - 2) < 0.15
    assert _state(hass, "forecast_status").state == "available"


# ------------------------------------------------------------- shopping list
async def test_shopping_item_added_once_per_fill(hass: HomeAssistant):
    _mock_notify(hass)
    todo = async_mock_service(hass, "todo", "add_item")
    hass.states.async_set("todo.shopping_list", "0")
    await _setup(
        hass, level="30", options={"todo_entity": "todo.shopping_list", "notify_forecast": False}
    )
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    hass.states.async_set(LEVEL, "4", ATTRS)
    await hass.async_block_till_done()
    assert len(todo) == 1
    assert todo[0].data["item"] == "Buy softener salt"
    assert todo[0].data["entity_id"] in ("todo.shopping_list", ["todo.shopping_list"])

    hass.states.async_set(LEVEL, "90", ATTRS)  # refill
    await hass.async_block_till_done()
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert len(todo) == 2


# ----------------------------------------------------------- monthly summary
async def test_monthly_summary(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    freezer.move_to("2026-11-20 12:00:00+00:00")
    calls, _ = _mock_notify(hass)
    await _setup(
        hass,
        level="80",
        options={
            "capacity_kg": 50,
            "notify_monthly": True,
            "notify_forecast": False,
            "notify_low": False,
            "notify_refill": False,
        },
    )
    await _feed(hass, freezer, 5, 80, 2)  # 70 %
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "100", ATTRS)  # +30
    await hass.async_block_till_done()
    await _feed(hass, freezer, 5, 100, 2)  # 90 % on the 30th
    assert len(calls) == 0
    await _feed(hass, freezer, 2, 90, 2)  # into December, past 09:00 on the 1st
    assert len(calls) == 1
    message = calls[0].data["message"]
    # 80 + 30 - level at the end of November (about 88) is roughly 22 % used.
    assert "November" in message and "1 refill" in message
    assert any(f"{n}% used" in message for n in (20, 21, 22, 23, 24)), message
    assert "kg" in message
    await _feed(hass, freezer, 2, 86, 2)
    assert len(calls) == 1  # once a month


# -------------------------------------------------------------- config flow
async def test_config_flow_suggests_sensor_and_lists_targets(hass: HomeAssistant):
    _mock_notify(hass)
    async_mock_service(hass, "light", "turn_on")
    hass.states.async_set("notify.living_room", "unknown")
    hass.states.async_set("sensor.battery", "80", ATTRS)
    hass.states.async_set("sensor.salt_level_salt_level", "80", ATTRS)
    hass.states.async_set("sensor.salt_distance", "12", {"unit_of_measurement": "cm"})

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form"
    schema = result["data_schema"].schema
    keys = {str(key): key for key in schema}
    assert keys["level_entity"].description["suggested_value"] == "sensor.salt_level_salt_level"
    options = schema[keys["notify_targets"]].config["options"]
    assert options == ["notify.living_room", "notify.mobile_app_phone"]
    assert schema[keys["notify_targets"]].config["multiple"] is True

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"name": "Salt Monitor", "level_entity": LEVEL, "notify_targets": ["nonsense"]},
    )
    assert result["errors"] == {"notify_targets": "invalid_target"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Salt Monitor",
            "level_entity": LEVEL,
            "notify_targets": ["notify.mobile_app_phone", "whatsapp.send_message 0000000000@g.us"],
        },
    )
    assert result["type"] == "create_entry"
    assert result["data"]["notify_targets"] == [
        "notify.mobile_app_phone",
        "whatsapp.send_message 0000000000@g.us",
    ]

    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    section = {str(k): v for k, v in result["data_schema"].schema.items()}["notifications"]
    fields = {str(k): v for k, v in section.schema.schema.items()}
    # A typed target stays selectable.
    assert "whatsapp.send_message 0000000000@g.us" in fields["notify_targets"].config["options"]


async def test_migration_from_version_1(hass: HomeAssistant):
    whatsapp, mobile = _mock_notify(hass)
    entry = await _setup(
        hass,
        level="30",
        version=1,
        data={
            "name": "Salt Monitor",
            "level_entity": LEVEL,
            "notify_action": "whatsapp.send_message",
            "notify_target": "120363000000000000@g.us",
            "notify_action_2": "notify.mobile_app_phone",
            "notify_target_2": "",
        },
        options={"notify_forecast": False},
    )
    assert entry.version == 3
    # The old switches became one list; the one that was off stays off.
    assert "notify_forecast" not in entry.options
    assert entry.options["notify_events"] == [
        "low", "empty", "refill", "bridge", "health", "monthly"
    ]
    assert entry.data["notify_targets"] == [
        "whatsapp.send_message 120363000000000000@g.us",
        "notify.mobile_app_phone",
    ]
    assert "notify_action" not in entry.data
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert whatsapp[0].data["target"] == "120363000000000000@g.us"
    assert len(mobile) == 1


async def test_card_is_served_and_registered(hass: HomeAssistant, hass_client):
    await _setup(hass)
    client = await hass_client()
    response = await client.get("/salt_monitor/salt-monitor-card.js")
    assert response.status == 200
    body = await response.text()
    assert 'customElements.define("salt-monitor-card"' in body

    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL

    urls = hass.data[DATA_EXTRA_MODULE_URL].urls
    assert any(url.startswith("/salt_monitor/salt-monitor-card.js?v=") for url in urls)


# ------------------------------------------------------------ history import
async def test_history_gives_a_forecast_right_away(hass: HomeAssistant, monkeypatch):
    """Weeks of recorded levels mean no week of waiting after installing."""
    from custom_components.salt_monitor import monitor as monitor_module

    now = dt_util.utcnow().timestamp()
    points = []
    for hour in range(40 * 24, 0, -1):
        day = hour / 24
        # Refilled 15 days ago from 20 to 95, 1.5 %/day before and after.
        level = 95 - (15 - day) * 1.5 if day <= 15 else 20 + (day - 15) * 1.5
        points.append([now - hour * 3600, round(level, 2)])

    async def fake_history(hass, entity_id, days):
        assert entity_id == LEVEL
        return points

    monkeypatch.setattr(monitor_module, "async_load_history", fake_history)
    _mock_notify(hass)
    await _setup(hass, level="72.5", options={"smoothing_samples": 5, "refill_confirm": 30})

    forecast = _state(hass, "forecast_status")
    assert forecast.state == "available"
    assert forecast.attributes["days_collected"] >= 14
    assert abs(float(_state(hass, "usage_per_day").state) - 1.5) < 0.1
    assert abs(float(_state(hass, "days_until_low").state) - 35) < 2
    refill = _state(hass, "last_refill")
    assert abs(refill.attributes["added"] - 75) <= 2
    assert refill.attributes["imported"] is True
    # The fill before that one taught the usage as well.
    assert abs(_state(hass, "usage_per_day").attributes["learned_usage"] - 1.5) < 0.1


async def test_history_is_imported_only_once(hass: HomeAssistant, monkeypatch):
    from custom_components.salt_monitor import monitor as monitor_module

    calls = []

    async def fake_history(hass, entity_id, days):
        calls.append(entity_id)
        return []

    monkeypatch.setattr(monitor_module, "async_load_history", fake_history)
    entry = await _setup(hass)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert calls == [LEVEL]


def test_replay_ignores_spikes_and_waits_on_fresh_jumps():
    from custom_components.salt_monitor.history import hourly_points, replay

    raw = [(h * 3600 + 60, 50 - h * 0.05) for h in range(100)]
    raw[40] = (40 * 3600 + 60, 99)  # one bad hour
    points = hourly_points(raw)
    samples, refills, finished = replay(points, 10, 0.75)
    assert refills == [] and finished == []
    assert len(samples) == 99

    # A jump in the very last hour is left for the live monitor to confirm.
    points.append([100 * 3600 + 1800, 95])
    samples, refills, _ = replay(points, 10, 0.75)
    assert refills == [] and samples[-1][1] < 50

    # Hourly means fill the hours that have no raw readings.
    merged = hourly_points([(7200 + 10, 40)], [(0, 42), (3600, 41), (7200, 99)])
    assert [p[1] for p in merged] == [42, 41, 40]


# ----------------------------------------------------------- zero-config away
async def test_home_zone_is_used_without_configuration(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    _mock_notify(hass)
    hass.states.async_set("zone.home", "0")
    await _setup(hass)
    # Nobody has ever been seen home: a zone that always says 0 is not trusted.
    await _hours(hass, freezer, 30)
    assert _monitor(hass).on_vacation() is False

    hass.states.async_set("zone.home", "2")
    await hass.async_block_till_done()
    hass.states.async_set("zone.home", "0")
    await hass.async_block_till_done()
    await _hours(hass, freezer, 30)
    assert _monitor(hass).on_vacation() is True
    hass.states.async_set("zone.home", "1")
    await hass.async_block_till_done()
    assert _monitor(hass).on_vacation() is False


async def test_home_zone_can_be_switched_off(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    _mock_notify(hass)
    hass.states.async_set("zone.home", "1")
    await _setup(hass, options={"auto_presence": False})
    hass.states.async_set("zone.home", "0")
    await hass.async_block_till_done()
    await _hours(hass, freezer, 30)
    assert _monitor(hass).on_vacation() is False


# ------------------------------------------------------- settings on the card
async def test_mute_switch_and_warn_days_number(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    events = []
    hass.bus.async_listen("salt_monitor_alert", lambda e: events.append(e.data["type"]))
    await _setup(hass, level="30", options={"notify_forecast": False})
    assert _state(hass, "notifications", "switch").state == "on"
    assert float(_state(hass, "warn_days", "number").state) == 7

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.salt_monitor_notifications"}, blocking=True
    )
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 0  # silenced
    assert events == ["low"]  # automations still get the event

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.salt_monitor_warn_days", "value": 14},
        blocking=True,
    )
    assert _monitor(hass).warn_days == 14
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _state(hass, "notifications", "switch").state == "off"
    assert float(_state(hass, "warn_days", "number").state) == 14


async def test_capacity_is_learned_from_bags(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    _mock_notify(hass)
    await _setup(hass, level="40", options={"notify_forecast": False})
    assert hass.states.get("sensor.salt_monitor_remaining") is None
    assert _state(hass, "level").attributes["bag_kg"] == 25

    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "100", ATTRS)  # +60 points
    await hass.async_block_till_done()
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.salt_monitor_bags_added", "value": 3},
        blocking=True,
    )
    await hass.async_block_till_done()

    # 3 bags of 25 kg for 60 points: the tank holds 125 kg.
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.options["capacity_kg"] == 125
    assert entry.options["capacity_learned"] is True
    assert float(_state(hass, "remaining").state) == 125
    refill = _state(hass, "last_refill").attributes
    assert refill["bags"] == 3 and refill["added_kg"] == 75
    assert float(_state(hass, "bags_added", "number").state) == 3


async def test_options_suggest_water_meter_and_shopping_list(hass: HomeAssistant):
    hass.states.async_set(
        WATER, "100", {**WATER_ATTRS, "state_class": "total_increasing"}
    )
    hass.states.async_set("sensor.shower_water", "3", WATER_ATTRS)
    hass.states.async_set("todo.shopping_list", "0")
    hass.states.async_set("todo.chores", "0")
    entry = await _setup(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    sections = {str(k): v for k, v in result["data_schema"].schema.items()}
    extras = {str(k): k for k in sections["extras"].schema.schema}
    assert extras["water_entity"].description["suggested_value"] == WATER
    assert extras["todo_entity"].description["suggested_value"] == "todo.shopping_list"
    notifications = {str(k): v for k, v in sections["notifications"].schema.schema.items()}
    assert notifications["notify_events"].config["options"] == [
        "forecast", "low", "empty", "refill", "bridge", "health", "monthly"
    ]

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "notifications": {"notify_targets": [], "notify_events": ["low"], "remind_days": 3},
            "salt": {"capacity_kg": 0, "bag_kg": 25, "bag_price": 0},
            "extras": {"bridge_liters": 4000, "auto_presence": True},
            "advanced": {
                "min_days": 7,
                "empty_level": 5,
                "refill_jump": 10,
                "refill_confirm": 30,
                "smoothing_samples": 5,
                "health_grace": 30,
            },
        },
    )
    assert result["type"] == "create_entry"
    assert result["data"]["notify_events"] == ["low"]
    assert result["data"]["water_entity"] == ""


async def test_part_of_a_bag_teaches_the_capacity_too(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """Half a bag on top, marked by hand because it is below the automatic rise."""
    _mock_notify(hass)
    await _setup(hass, level="70", options={"notify_forecast": False})
    await _hours(hass, freezer, 3)
    hass.states.async_set(LEVEL, "78", ATTRS)  # +8 points, not detected by itself
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.salt_monitor_mark_refilled"}, blocking=True
    )
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").attributes["added"] == 8

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.salt_monitor_bags_added", "value": 0.5},
        blocking=True,
    )
    await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    # 12.5 kg for 8 points: about 156 kg in a full tank.
    assert entry.options["capacity_kg"] == 156
    assert _state(hass, "last_refill").attributes["added_kg"] == 12.5


def test_replay_does_not_take_a_creeping_rise_for_refills():
    """Measured on a real softener: a dip and a recovery spread over two days."""
    from custom_components.salt_monitor.history import replay

    levels = (
        [66] * 6 + [54, 42, 48, 13, 20, 21, 27, 29, 29, 29, 36]
        + [37] * 11 + [39, 42, 40, 39, 39, 38, 37, 35, 43, 48, 53, 52, 56] + [57] * 20
    )
    points = [[hour * 3600 + 1800, level] for hour, level in enumerate(levels)]
    samples, refills, _ = replay(points, 10, 0.75)
    assert refills == []
    assert len(samples) == len(levels)


async def test_slow_rise_is_not_a_refill_live(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="20", options={"notify_low": False, "notify_empty": False})
    level = 20.0
    for _ in range(30):  # +1.5 points an hour, 45 points in total
        freezer.tick(timedelta(hours=1))
        level += 1.5
        hass.states.async_set(LEVEL, f"{level:.1f}", ATTRS)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert len(calls) == 0


async def test_reset_rebuilds_from_history(hass: HomeAssistant, monkeypatch):
    from custom_components.salt_monitor import monitor as monitor_module

    now = dt_util.utcnow().timestamp()
    points = [[now - hour * 3600, 60 + hour * 0.05] for hour in range(20 * 24, 0, -1)]

    async def fake_history(hass, entity_id, days):
        return points

    _mock_notify(hass)
    await _setup(hass, level="60")
    monitor = _monitor(hass)
    monitor.refills = [
        {"time": "2026-11-25T08:00:00+00:00", "before": 13, "after": 27, "added": 14, "imported": True},
        {"time": "2026-11-26T08:00:00+00:00", "before": 30, "after": 80, "added": 50, "manual": False},
    ]
    monkeypatch.setattr(monitor_module, "async_load_history", fake_history)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.salt_monitor_reset_forecast"}, blocking=True
    )
    await hass.async_block_till_done()
    # The refill seen live stays, the imported one is gone, and nothing is
    # replayed over a history that already has a real refill.
    assert [r["added"] for r in monitor.refills] == [50]

    monitor.refills = [{"time": "2026-11-25T08:00:00+00:00", "added": 14, "imported": True}]
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.salt_monitor_reset_forecast"}, blocking=True
    )
    await hass.async_block_till_done()
    assert monitor.refills == []
    assert len(monitor.samples) >= 20 * 24 - 2
    assert _state(hass, "forecast_status").state == "available"
    assert len(_state(hass, "level").attributes["chart"]) <= 130


JUMP = {"drop_jump": 10, "drop_hold": 6, "drop_count": 1, "notify_forecast": False}


async def test_sudden_drop_holds_the_alerts_until_steady(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    events = []
    hass.bus.async_listen("salt_monitor_alert", lambda e: events.append(e.data["type"]))
    await _setup(hass, level="60", options=JUMP)
    await _hours(hass, freezer, 3)

    hass.states.async_set(LEVEL, "0", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "sensor_unstable"
    assert _state(hass, "low_salt", "binary_sensor").state == "off"
    assert _state(hass, "sensor_problem", "binary_sensor").state == "on"
    assert _state(hass, "forecast_status").attributes["detail"] == "unstable"
    assert len(calls) == 1
    assert "most recently from 60% to 0%" in calls[0].data["message"]

    # Jumping on does not send anything, and a rise back is not a refill.
    await _hours(hass, freezer, 4)
    hass.states.async_set(LEVEL, "16", ATTRS)
    await hass.async_block_till_done()
    await _hours(hass, freezer, 5)
    assert _state(hass, "status").state == "sensor_unstable"
    assert len(calls) == 1

    await _hours(hass, freezer, 2)
    assert _state(hass, "status").state == "low"
    assert len(calls) == 2
    assert "running low: 16%" in calls[1].data["message"]
    assert sorted(events) == ["low", "sensor_settled", "sensor_unstable"]
    # The drop is not usage: the trend starts again.
    assert len(_monitor(hass).samples) <= 2


async def test_drop_that_comes_back_changes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="60", options=JUMP)
    await _hours(hass, freezer, 5)
    samples = len(_monitor(hass).samples)

    hass.states.async_set(LEVEL, "20", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "sensor_unstable"
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "59", ATTRS)
    await hass.async_block_till_done()

    assert _state(hass, "status").state == "good"
    assert len(_monitor(hass).samples) >= samples
    assert len(calls) == 1
    assert not _monitor(hass).refills


async def test_slow_usage_is_not_a_sudden_drop(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="60", options=JUMP)
    await _feed(hass, freezer, days=3, start=60, per_day=6)
    assert _state(hass, "status").state == "good"
    assert len(calls) == 0


async def test_refill_ends_the_hold(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    _mock_notify(hass)
    await _setup(hass, level="40", options=JUMP)
    await _hours(hass, freezer, 2)
    hass.states.async_set(LEVEL, "5", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "sensor_unstable"
    hass.states.async_set(LEVEL, "95", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "good"
    assert len(_monitor(hass).refills) == 1


QUIET = {"quiet_start": "22:00:00", "quiet_end": "07:00:00", "notify_forecast": False}


def _at(freezer, hour, day=0):
    local = dt_util.now().replace(hour=hour, minute=0, second=0, microsecond=0)
    freezer.move_to(dt_util.as_utc(local) + timedelta(days=day))


async def test_quiet_hours_hold_notifications_until_morning(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    _at(freezer, 21)
    await _setup(hass, level="30", options=QUIET)

    _at(freezer, 23)
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    _at(freezer, 3, day=1)
    hass.states.async_set(LEVEL, "4", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 0
    assert _state(hass, "status").state == "low"  # only the sending waits

    _at(freezer, 7, day=1)
    freezer.tick(timedelta(minutes=5))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert len(calls) == 2
    assert "running low" in calls[0].data["message"]
    assert "empty" in calls[1].data["message"]
    assert _monitor(hass).pending == []


async def test_quiet_hours_drop_what_is_no_longer_true(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    _at(freezer, 21)
    await _setup(hass, level="30", options=QUIET)

    _at(freezer, 23)
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    _at(freezer, 2, day=1)
    hass.states.async_set(LEVEL, "90", ATTRS)
    await hass.async_block_till_done()

    _at(freezer, 8, day=1)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert "refilled" in calls[0].data["message"]


async def test_no_quiet_hours_by_default(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls, _ = _mock_notify(hass)
    _at(freezer, 3)
    await _setup(hass, level="30", options={"notify_forecast": False})
    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert not _monitor(hass).in_quiet_hours()


async def test_test_notification_ignores_quiet_hours(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    _at(freezer, 23)
    await _setup(hass, level="60", options=QUIET)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.salt_monitor_test_notification"}, blocking=True
    )
    await hass.async_block_till_done()
    assert len(calls) == 1


async def test_jumping_sensor_gives_few_notifications(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """A level that falls in steps over three days, with the default settings."""
    calls, _ = _mock_notify(hass)
    await _setup(
        hass,
        level="52.3",
        options={"drop_jump": 10, "smoothing_samples": 5, "refill_confirm": 30,
                 "notify_forecast": False},
    )
    steps = [(52.3, 6), (28.6, 3), (35.1, 29), (26.5, 11), (0.0, 4), (15.7, 12)]
    for value, hours in steps:
        for _ in range(hours * 6):
            freezer.tick(timedelta(minutes=10))
            hass.states.async_set(LEVEL, f"{value}", ATTRS, force_update=True)
            async_fire_time_changed(hass, dt_util.utcnow())
            await hass.async_block_till_done()
    messages = [c.data["message"] for c in calls]
    # Two sudden drops: below the three that give a notification.
    assert len(messages) == 1, messages
    assert "running low: 16%" in messages[0]
    assert not _monitor(hass).refills


async def test_sudden_drop_is_reported_after_the_third_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="60", options={**JUMP, "drop_count": 3})
    await _hours(hass, freezer, 2)
    for number in (1, 2, 3):
        hass.states.async_set(LEVEL, "30", ATTRS)
        await hass.async_block_till_done()
        assert _state(hass, "status").state == "sensor_unstable"  # held every time
        assert len(calls) == (1 if number == 3 else 0)
        freezer.tick(timedelta(minutes=10))
        hass.states.async_set(LEVEL, "60", ATTRS)
        await hass.async_block_till_done()
        await _hours(hass, freezer, 20)
    assert "dropped suddenly 3× in the last 7 days" in calls[0].data["message"]


async def test_sudden_drops_far_apart_are_not_reported(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls, _ = _mock_notify(hass)
    await _setup(hass, level="60", options={**JUMP, "drop_count": 3})
    await _hours(hass, freezer, 2)
    for _ in range(4):
        hass.states.async_set(LEVEL, "30", ATTRS)
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=10))
        hass.states.async_set(LEVEL, "60", ATTRS)
        await hass.async_block_till_done()
        await _hours(hass, freezer, 24 * 4, step_minutes=240)
    assert len(calls) == 0
