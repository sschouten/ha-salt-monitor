"""Number entities for Salt Monitor."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor

LOW_THRESHOLD = NumberEntityDescription(
    key="low_threshold",
    translation_key="low_threshold",
    entity_category=EntityCategory.CONFIG,
    native_min_value=0,
    native_max_value=100,
    native_step=1,
    native_unit_of_measurement=PERCENTAGE,
    mode=NumberMode.BOX,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([LowThresholdNumber(entry.runtime_data)])


class LowThresholdNumber(SaltMonitorEntity, NumberEntity):
    """Level at which the salt counts as low; also the marker on the card."""

    def __init__(self, monitor: SaltMonitor) -> None:
        super().__init__(monitor, LOW_THRESHOLD, "number")

    @property
    def native_value(self) -> float:
        return self.monitor.threshold

    async def async_set_native_value(self, value: float) -> None:
        await self.monitor.async_set_threshold(value)
