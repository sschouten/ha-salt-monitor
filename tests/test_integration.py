from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.salt_monitor.const import DOMAIN

LEVEL = "sensor.salt_level"
ATTRS = {"unit_of_measurement": "%"}


async def _setup(hass: HomeAssistant, level="90", options=None):
    hass.states.async_set(LEVEL, level, ATTRS)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Salt Monitor",
        data={
            "name": "Salt Monitor",
            "level_entity": LEVEL,
            "notify_action": "whatsapp.send_message",
            "notify_target": "123@g.us",
            "notify_action_2": "notify.mobile_app_phone",
            "notify_target_2": "",
        },
        options={"smoothing_samples": 1, "refill_confirm": 0, **(options or {})},
        unique_id=LEVEL,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _feed(hass, freezer: FrozenDateTimeFactory, days: float, start: float, per_day: float):
    """Advance in 1 hour steps while the level drops."""
    level = start
    steps = int(days * 24)
    for _ in range(steps):
        freezer.tick(timedelta(hours=1))
        level -= per_day / 24
        hass.states.async_set(LEVEL, f"{level:.2f}", ATTRS)
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    return level


def _state(hass, key, platform="sensor"):
    return hass.states.get(f"{platform}.salt_monitor_{key}")


async def test_setup_creates_card_entities(hass: HomeAssistant):
    await _setup(hass)
    assert float(_state(hass, "level").state) == 90
    assert _state(hass, "status").state == "Good"
    assert _state(hass, "forecast_status").state == "Learning"
    assert _state(hass, "forecast_details").state == "0 of 7 days collected"
    assert _state(hass, "days_until_low").state == "unknown"
    assert _state(hass, "low_threshold", "number").state == "20.0"
    assert _state(hass, "low_salt", "binary_sensor").state == "off"


async def test_forecast_after_learning(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    await _setup(hass)
    level = await _feed(hass, freezer, 10, 90, 2)
    assert round(level) == 70
    assert _state(hass, "forecast_status").state == "Available"
    assert abs(float(_state(hass, "days_until_low").state) - 25) < 1
    assert abs(float(_state(hass, "usage_per_day").state) - 2) < 0.05
    assert _state(hass, "expected_low_date").state not in ("unknown", "unavailable")


async def test_forecast_warning_sent_once_to_both_channels(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    whatsapp = async_mock_service(hass, "whatsapp", "send_message")
    mobile = async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, level="50")
    await _feed(hass, freezer, 10, 50, 2)  # 30 %, 5 days until 20 %
    assert len(whatsapp) == 1
    assert whatsapp[0].data["target"] == "123@g.us"
    assert len(mobile) == 1
    assert mobile[0].data["title"] == "Salt Monitor"
    assert "target" not in mobile[0].data


async def test_low_and_empty_alerts(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls = async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    events = []
    hass.bus.async_listen("salt_monitor_alert", lambda e: events.append(e.data["type"]))
    await _setup(hass, level="30", options={"notify_forecast": False})

    hass.states.async_set(LEVEL, "19", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "Low Salt"
    assert _state(hass, "forecast_status").state == "Low Salt"
    assert float(_state(hass, "days_until_low").state) == 0
    assert _state(hass, "low_salt", "binary_sensor").state == "on"
    assert len(calls) == 1

    hass.states.async_set(LEVEL, "18", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1  # not repeated

    hass.states.async_set(LEVEL, "4", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 2
    assert events == ["low", "empty"]


async def test_refill_detected_and_forecast_reuses_previous_rate(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls = async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, options={"notify_forecast": False})
    await _feed(hass, freezer, 10, 90, 2)

    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "100", ATTRS)
    await hass.async_block_till_done()

    refill = _state(hass, "last_refill")
    assert refill.state not in ("unknown", "unavailable")
    assert abs(refill.attributes["added"] - 30) <= 1
    assert refill.attributes["manual"] is False
    assert len(calls) == 1
    # New cycle: previous usage (2 %/day) gives a forecast straight away.
    assert _state(hass, "forecast_status").state == "Available"
    assert abs(float(_state(hass, "days_until_low").state) - 40) < 1.5


async def test_outlier_does_not_count_as_refill(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    await _setup(hass, level="50", options={"smoothing_samples": 5})
    for value in ("50", "50", "50", "50", "50"):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, value, {**ATTRS, "n": dt_util.utcnow().isoformat()})
        await hass.async_block_till_done()

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "95", ATTRS)  # one spike
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert _state(hass, "forecast_status").state == "Confirming Refill"
    assert float(_state(hass, "level").state) == 50

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "50", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert _state(hass, "forecast_status").state == "Learning"


async def test_sensor_unreachable_and_recovered(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    calls = async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)

    hass.states.async_set(LEVEL, "unavailable")
    await hass.async_block_till_done()
    assert float(_state(hass, "level").state) == 90  # still within grace
    assert len(calls) == 0

    freezer.tick(timedelta(minutes=36))
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "Sensor Fault"
    assert _state(hass, "level").state == "unknown"
    assert _state(hass, "sensor_problem", "binary_sensor").state == "on"
    assert len(calls) == 1

    hass.states.async_set(LEVEL, "89", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "Good"
    assert len(calls) == 2


async def test_threshold_number_and_manual_refill(hass: HomeAssistant):
    async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, level="30")
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.salt_monitor_low_threshold", "value": 40},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert _state(hass, "status").state == "Low Salt"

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
    assert _state(hass, "forecast_status").state == "Available"
    assert abs(float(_state(hass, "days_until_low").state) - 25) < 1


async def test_config_flow(hass: HomeAssistant):
    hass.states.async_set(LEVEL, "80", ATTRS)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"name": "Salt Monitor", "level_entity": LEVEL, "notify_action": "bad"},
    )
    assert result["errors"] == {"notify_action": "invalid_action"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"name": "Salt Monitor", "level_entity": LEVEL, "notify_action": "notify.notify"},
    )
    assert result["type"] == "create_entry"
    assert result["data"]["notify_action_2"] == ""


async def test_refill_to_constant_value_is_confirmed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """A tank filled to 100 % keeps reporting the same value; that must still confirm."""
    async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, level="40", options={"smoothing_samples": 5})
    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "40", ATTRS)  # unchanged: reported, not changed
        await hass.async_block_till_done()

    for _ in range(2):
        freezer.tick(timedelta(minutes=1))
        hass.states.async_set(LEVEL, "100", ATTRS)
        await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "Confirming Refill"

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "100", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "last_refill").attributes["added"] == 60
    assert float(_state(hass, "level").state) == 100


async def test_noisy_stepwise_usage(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    """Regeneration steps plus sensor noise still give a sane forecast and no false refill."""
    import random

    rng = random.Random(7)
    async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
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
    assert _state(hass, "forecast_status").state == "Available"
    usage = float(_state(hass, "usage_per_day").state)
    assert 1.2 < usage < 1.8, usage
    expected = (true - 20) / 1.5
    assert abs(float(_state(hass, "days_until_low").state) - expected) < 6


async def test_refill_waits_for_confirmation(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls = async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, level="40", options={"refill_confirm": 30})

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "95", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "Confirming Refill"
    assert _state(hass, "forecast_details").state == "Checking possible refill"
    assert _state(hass, "last_refill").state == "unknown"
    assert float(_state(hass, "level").state) == 95
    assert len(calls) == 0

    for _ in range(7):
        freezer.tick(timedelta(minutes=5))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    assert _state(hass, "last_refill").attributes["added"] == 55
    assert len(calls) == 1


async def test_refill_candidate_is_dropped_when_level_falls_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
):
    """An open lid makes the sensor read high for a while; that is not a refill."""
    calls = async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, level="40", options={"refill_confirm": 30})

    freezer.tick(timedelta(minutes=1))
    hass.states.async_set(LEVEL, "95", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "Confirming Refill"

    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "41", ATTRS)
    await hass.async_block_till_done()
    assert _state(hass, "forecast_status").state == "Learning"

    for _ in range(8):
        freezer.tick(timedelta(minutes=5))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    assert _state(hass, "last_refill").state == "unknown"
    assert len(calls) == 0


async def test_low_reminder_repeats(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    calls = async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, level="30", options={"notify_forecast": False, "remind_days": 3})
    hass.states.async_set(LEVEL, "18", ATTRS)
    await hass.async_block_till_done()
    assert len(calls) == 1

    for _ in range(7 * 24):
        freezer.tick(timedelta(hours=1))
        async_fire_time_changed(hass, dt_util.utcnow())
        await hass.async_block_till_done()
    assert len(calls) == 3  # first alert, then after 3 and 6 days
    assert "6" in calls[-1].data["message"]


async def test_second_cycle_learns_from_first(hass: HomeAssistant, freezer: FrozenDateTimeFactory):
    async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass, options={"notify_forecast": False})
    await _feed(hass, freezer, 10, 90, 2)
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(LEVEL, "100", ATTRS)
    await hass.async_block_till_done()
    usage = _state(hass, "usage_per_day")
    assert usage.attributes["basis"] == "previous_cycle"
    assert abs(usage.attributes["learned_usage"] - 2) < 0.1
    assert _state(hass, "forecast_details").state == "Based on previous refill cycle"
    assert _state(hass, "forecast_confidence").state == "Low"


async def test_notification_dropdown_lists_known_actions(hass: HomeAssistant):
    async_mock_service(hass, "whatsapp", "send_message")
    async_mock_service(hass, "notify", "mobile_app_phone")
    async_mock_service(hass, "light", "turn_on")
    hass.states.async_set("notify.my_notifier", "unknown")
    hass.states.async_set(LEVEL, "80", ATTRS)

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    schema = result["data_schema"].schema
    by_key = {str(key): value for key, value in schema.items()}
    actions = by_key["notify_action"].config["options"]
    assert "whatsapp.send_message" in actions
    assert "notify.mobile_app_phone" in actions
    assert "light.turn_on" not in actions
    assert by_key["notify_action"].config["custom_value"] is True
    assert by_key["notify_target"].config["options"] == ["notify.my_notifier"]

    # A typed group id that is not in the list is still accepted.
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "name": "Salt Monitor",
            "level_entity": LEVEL,
            "notify_action": "whatsapp.send_message",
            "notify_target": "120363@g.us",
            "notify_action_2": "notify.mobile_app_phone",
        },
    )
    assert result["type"] == "create_entry"
    assert result["data"]["notify_target"] == "120363@g.us"

    # The options form keeps the typed value selectable.
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    result = await hass.config_entries.options.async_init(entry.entry_id)
    section = {str(k): v for k, v in result["data_schema"].schema.items()}["notifications"]
    fields = {str(k): v for k, v in section.schema.schema.items()}
    assert "120363@g.us" in fields["notify_target"].config["options"]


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
