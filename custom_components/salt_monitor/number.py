"""Number entities for Salt Monitor."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor


@dataclass(frozen=True, kw_only=True)
class SaltNumberDescription(NumberEntityDescription):
    value_fn: Callable[[SaltMonitor], float | None]
    set_fn: Callable[[SaltMonitor, float], Awaitable[None]]


NUMBERS: tuple[SaltNumberDescription, ...] = (
    # Level at which the salt counts as low; also the marker on the card.
    SaltNumberDescription(
        key="low_threshold",
        translation_key="low_threshold",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=100,
        native_step=1,
        native_unit_of_measurement=PERCENTAGE,
        mode=NumberMode.BOX,
        value_fn=lambda m: m.threshold,
        set_fn=lambda m, v: m.async_set_threshold(v),
    ),
    # How many days ahead the early warning is sent.
    SaltNumberDescription(
        key="warn_days",
        translation_key="warn_days",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=60,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.DAYS,
        mode=NumberMode.BOX,
        value_fn=lambda m: m.warn_days,
        set_fn=lambda m, v: m.async_set_warn_days(v),
    ),
    # Bags put in at the last refill; the tank capacity is learned from it.
    SaltNumberDescription(
        key="bags_added",
        translation_key="bags_added",
        entity_category=EntityCategory.CONFIG,
        native_min_value=0,
        native_max_value=20,
        native_step=0.25,
        mode=NumberMode.BOX,
        value_fn=lambda m: m.last_refill_bags,
        set_fn=lambda m, v: m.async_set_bags(v),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    monitor = entry.runtime_data
    async_add_entities(SaltNumber(monitor, d) for d in NUMBERS)


class SaltNumber(SaltMonitorEntity, NumberEntity):
    entity_description: SaltNumberDescription

    def __init__(self, monitor: SaltMonitor, description: SaltNumberDescription) -> None:
        super().__init__(monitor, description, "number")

    @property
    def native_value(self) -> float | None:
        return self.entity_description.value_fn(self.monitor)

    async def async_set_native_value(self, value: float) -> None:
        await self.entity_description.set_fn(self.monitor, value)
