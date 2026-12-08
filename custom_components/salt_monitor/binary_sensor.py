"""Binary sensors for Salt Monitor."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor


@dataclass(frozen=True, kw_only=True)
class SaltBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[SaltMonitor], bool | None]


BINARY_SENSORS: tuple[SaltBinaryDescription, ...] = (
    SaltBinaryDescription(
        key="low_salt",
        translation_key="low_salt",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda m: None if m.current_level is None else m.low,
    ),
    SaltBinaryDescription(
        key="sensor_problem",
        translation_key="sensor_problem",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda m: m.faulted() or m.unstable is not None,
    ),
)


SALT_BRIDGE = SaltBinaryDescription(
    key="salt_bridge",
    translation_key="salt_bridge",
    device_class=BinarySensorDeviceClass.PROBLEM,
    value_fn=lambda m: m.salt_bridge,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    monitor = entry.runtime_data
    descriptions = list(BINARY_SENSORS)
    if monitor.water_entity:
        descriptions.append(SALT_BRIDGE)
    async_add_entities(SaltBinarySensor(monitor, d) for d in descriptions)


class SaltBinarySensor(SaltMonitorEntity, BinarySensorEntity):
    entity_description: SaltBinaryDescription

    def __init__(self, monitor: SaltMonitor, description: SaltBinaryDescription) -> None:
        super().__init__(monitor, description, "binary_sensor")

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.monitor)
