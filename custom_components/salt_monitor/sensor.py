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
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor


@dataclass(frozen=True, kw_only=True)
class SaltSensorDescription(SensorEntityDescription):
    value_fn: Callable[[SaltMonitor], Any]
    attrs_fn: Callable[[SaltMonitor], dict[str, Any]] | None = None


def _round(value: float | None, digits: int = 1) -> float | None:
    return round(value, digits) if value is not None else None


def _days(key: str, fn: Callable[[SaltMonitor], float | None]) -> SaltSensorDescription:
    return SaltSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=0,
        value_fn=lambda m: _round(fn(m)),
    )


SENSORS: tuple[SaltSensorDescription, ...] = (
    SaltSensorDescription(
        key="level",
        translation_key="level",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        value_fn=lambda m: _round(m.current_level),
        attrs_fn=lambda m: {"source": m.level_entity, "low_threshold": m.threshold},
    ),
    SaltSensorDescription(
        key="status",
        translation_key="status",
        value_fn=lambda m: m.status,
    ),
    _days("days_until_low", lambda m: m.forecast.days_low),
    _days("days_until_empty", lambda m: m.forecast.days_empty),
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
        attrs_fn=lambda m: {
            "basis": m.forecast.basis,
            "days_collected": m.forecast.days_collected,
            "this_cycle_usage": _round(m.forecast.measured_rate, 3),
            "learned_usage": m.previous_rate,
        },
    ),
    SaltSensorDescription(
        key="forecast_status",
        translation_key="forecast_status",
        value_fn=lambda m: m.forecast.status,
        attrs_fn=lambda m: {"basis": m.forecast.basis},
    ),
    SaltSensorDescription(
        key="forecast_details",
        translation_key="forecast_details",
        value_fn=lambda m: m.forecast.details,
    ),
    SaltSensorDescription(
        key="forecast_confidence",
        translation_key="forecast_confidence",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda m: m.forecast.confidence,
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
    _days("days_since_refill", lambda m: m.days_since_refill),
    _days("average_refill_interval", lambda m: m.average_refill_interval),
    SaltSensorDescription(
        key="samples",
        translation_key="samples",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda m: len(m.samples),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    monitor = entry.runtime_data
    async_add_entities(SaltSensor(monitor, d) for d in SENSORS)


class SaltSensor(SaltMonitorEntity, SensorEntity):
    entity_description: SaltSensorDescription

    def __init__(self, monitor: SaltMonitor, description: SaltSensorDescription) -> None:
        super().__init__(monitor, description, "sensor")

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.monitor)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.monitor) if fn else None
