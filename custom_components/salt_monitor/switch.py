"""Switch for Salt Monitor."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor

NOTIFICATIONS = SwitchEntityDescription(
    key="notifications",
    translation_key="notifications",
    entity_category=EntityCategory.CONFIG,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([NotificationsSwitch(entry.runtime_data)])


class NotificationsSwitch(SaltMonitorEntity, SwitchEntity):
    """One switch to silence every notification, for example during a repair."""

    def __init__(self, monitor: SaltMonitor) -> None:
        super().__init__(monitor, NOTIFICATIONS, "switch")

    @property
    def is_on(self) -> bool:
        return not self.monitor.muted

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.monitor.async_set_muted(False)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.monitor.async_set_muted(True)
