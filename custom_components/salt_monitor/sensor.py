"""Sensors for Salt Monitor."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfMass, UnitOfTime, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .const import CONFIDENCES, FORECAST_STATES, STATUSES
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor


@dataclass(frozen=True, kw_only=True)
class SaltSensorDescription(SensorEntityDescription):
    value_fn: Callable[[SaltMonitor], Any]
    attrs_fn: Callable[[SaltMonitor], dict[str, Any]] | None = None


def _round(value: float | None, digits: int = 1) -> float | None:
    return round(value, digits) if value is not None else None


def _days(
    key: str,
    fn: Callable[[SaltMonitor], float | None],
    enabled: bool = True,
    attrs: Callable[[SaltMonitor], dict[str, Any]] | None = None,
) -> SaltSensorDescription:
    return SaltSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=0,
        entity_registry_enabled_default=enabled,
        value_fn=lambda m: _round(fn(m)),
        attrs_fn=attrs,
    )


def _level_attrs(m: SaltMonitor) -> dict[str, Any]:
    attrs: dict[str, Any] = {
        "source": m.level_entity,
        "low_threshold": m.threshold,
        "bag_kg": m.bag_kg,
    }
    if m.capacity_kg > 0:
        attrs.update(
            capacity_kg=m.capacity_kg,
            remaining_kg=_round(m.remaining_kg),
            bags_needed=m.bags_needed,
        )
    # What the forecast is built on, for the chart on the card. At most a
    # point every few hours; left out of the recorder.
    step = max(1, len(m.samples) // 120)
    attrs["chart"] = [
        [int((s[0] + m.paused_total) * 1000), s[1]] for s in m.samples[::step]
    ]
    return attrs


def _usage_attrs(m: SaltMonitor) -> dict[str, Any]:
    attrs: dict[str, Any] = {
        "basis": m.forecast.basis,
        "days_collected": m.forecast.days_collected,
        "this_cycle_usage": _round(m.forecast.measured_rate, 3),
        "learned_usage": m.previous_rate,
    }
    if m.capacity_kg > 0:
        attrs["kg_per_month"] = _round(m.kg_per_month)
        if m.bag_price > 0:
            attrs["yearly_cost"] = _round(m.yearly_cost, 2)
            attrs["currency"] = m.hass.config.currency
    return attrs


def _forecast_attrs(m: SaltMonitor) -> dict[str, Any]:
    fc = m.forecast
    return {
        "detail": m.forecast_detail,
        "detail_text": m.forecast_text,
        "days_collected": fc.days_collected,
        "days_needed": fc.days_needed,
        "basis": fc.basis,
        "confidence": fc.confidence,
        "on_vacation": m.on_vacation(),
    }


def _status_attrs(m: SaltMonitor) -> dict[str, Any]:
    attrs: dict[str, Any] = {"salt_bridge": m.salt_bridge}
    if m.water_entity:
        attrs["water_since_level_drop"] = _round(m.water_since_drop, 0)
    return attrs


SENSORS: tuple[SaltSensorDescription, ...] = (
    SaltSensorDescription(
        key="level",
        translation_key="level",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        value_fn=lambda m: _round(m.current_level),
        attrs_fn=_level_attrs,
    ),
    SaltSensorDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
        options=STATUSES,
        value_fn=lambda m: m.status,
        attrs_fn=_status_attrs,
    ),
    _days(
        "days_until_low",
        lambda m: None if m.on_vacation() else m.forecast.days_low,
        attrs=lambda m: {"days_until_empty": _round(m.forecast.days_empty)},
    ),
    SaltSensorDescription(
        key="expected_low_date",
        translation_key="expected_low_date",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda m: m.expected_low_date,
    ),
    SaltSensorDescription(
        key="usage_per_day",
        translation_key="usage_per_day",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="%/d",
        suggested_display_precision=2,
        value_fn=lambda m: _round(m.forecast.rate, 3),
        attrs_fn=_usage_attrs,
    ),
    SaltSensorDescription(
        key="forecast_status",
        translation_key="forecast_status",
        device_class=SensorDeviceClass.ENUM,
        options=FORECAST_STATES,
        value_fn=lambda m: m.forecast_status,
        attrs_fn=_forecast_attrs,
    ),
    SaltSensorDescription(
        key="last_refill",
        translation_key="last_refill",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda m: m.last_refill,
        attrs_fn=lambda m: {
            **({k: v for k, v in m.refills[-1].items() if k != "time"} if m.refills else {}),
            "history": m.refills[-10:],
        },
    ),
    # Less used; off by default to keep the device page short
    _days("days_until_empty", lambda m: m.forecast.days_empty, enabled=False),
    _days("days_since_refill", lambda m: m.days_since_refill, enabled=False),
    _days("average_refill_interval", lambda m: m.average_refill_interval, enabled=False),
    SaltSensorDescription(
        key="forecast_confidence",
        translation_key="forecast_confidence",
        device_class=SensorDeviceClass.ENUM,
        options=CONFIDENCES,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda m: m.forecast.confidence,
    ),
    SaltSensorDescription(
        key="forecast_details",
        translation_key="forecast_details",
        entity_registry_enabled_default=False,
        value_fn=lambda m: m.forecast_text,
    ),
    SaltSensorDescription(
        key="samples",
        translation_key="samples",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda m: len(m.samples),
    ),
)

# Only with a tank capacity in kilograms
KG_SENSORS: tuple[SaltSensorDescription, ...] = (
    SaltSensorDescription(
        key="remaining",
        translation_key="remaining",
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        suggested_display_precision=0,
        value_fn=lambda m: _round(m.remaining_kg),
    ),
    SaltSensorDescription(
        key="usage_per_month",
        translation_key="usage_per_month",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="kg/month",
        suggested_display_precision=1,
        value_fn=lambda m: _round(m.kg_per_month, 2),
    ),
    SaltSensorDescription(
        key="bags_needed",
        translation_key="bags_needed",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda m: m.bags_needed,
    ),
)

# Only with a water meter
WATER_SENSORS: tuple[SaltSensorDescription, ...] = (
    SaltSensorDescription(
        key="water_since_level_drop",
        translation_key="water_since_level_drop",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=0,
        value_fn=lambda m: _round(m.water_since_drop, 0),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    monitor = entry.runtime_data
    descriptions = list(SENSORS)
    if monitor.capacity_kg > 0:
        descriptions += KG_SENSORS
        if monitor.bag_price > 0:
            descriptions.append(
                SaltSensorDescription(
                    key="yearly_cost",
                    translation_key="yearly_cost",
                    device_class=SensorDeviceClass.MONETARY,
                    native_unit_of_measurement=hass.config.currency,
                    suggested_display_precision=0,
                    value_fn=lambda m: _round(m.yearly_cost, 2),
                )
            )
    if monitor.water_entity:
        descriptions += WATER_SENSORS
        descriptions.append(
            SaltSensorDescription(
                key="usage_per_m3",
                translation_key="usage_per_m3",
                state_class=SensorStateClass.MEASUREMENT,
                native_unit_of_measurement="kg/m³" if monitor.capacity_kg > 0 else "%/m³",
                suggested_display_precision=2,
                value_fn=lambda m: _round(m.usage_per_m3, 3),
            )
        )
    async_add_entities(SaltSensor(monitor, d) for d in descriptions)


class SaltSensor(SaltMonitorEntity, SensorEntity):
    entity_description: SaltSensorDescription
    _unrecorded_attributes = frozenset({"chart"})

    def __init__(self, monitor: SaltMonitor, description: SaltSensorDescription) -> None:
        super().__init__(monitor, description, "sensor")

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.monitor)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.monitor) if fn else None
