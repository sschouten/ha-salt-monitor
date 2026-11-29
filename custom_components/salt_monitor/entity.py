"""Base entity for Salt Monitor."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription

from .const import DOMAIN
from .monitor import SaltMonitor


class SaltMonitorEntity(Entity):
    """Common base: one service device per config entry, pushed updates."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, monitor: SaltMonitor, description: EntityDescription, platform: str) -> None:
        self.monitor = monitor
        self.entity_description = description
        entry = monitor.entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Salt Monitor",
            model="Water softener salt forecast",
            entry_type=DeviceEntryType.SERVICE,
        )
        # Predictable entity ids, independent of UI language
        self.entity_id = f"{platform}.salt_monitor_{description.key}"

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.monitor.async_add_listener(self.async_write_ha_state))
