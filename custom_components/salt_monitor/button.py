"""Buttons for Salt Monitor."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SaltMonitorConfigEntry
from .entity import SaltMonitorEntity
from .monitor import SaltMonitor


@dataclass(frozen=True, kw_only=True)
class SaltButtonDescription(ButtonEntityDescription):
    press_fn: Callable[[SaltMonitor], Awaitable[None]]


BUTTONS: tuple[SaltButtonDescription, ...] = (
    SaltButtonDescription(
        key="mark_refilled",
        translation_key="mark_refilled",
        press_fn=lambda m: m.async_mark_refilled(),
    ),
    SaltButtonDescription(
        key="test_notification",
        translation_key="test_notification",
        entity_category=EntityCategory.DIAGNOSTIC,
        press_fn=lambda m: m.async_send_test(),
    ),
    SaltButtonDescription(
        key="reset_forecast",
        translation_key="reset_forecast",
        entity_category=EntityCategory.CONFIG,
        press_fn=lambda m: m.async_reset_forecast(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaltMonitorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    monitor = entry.runtime_data
    async_add_entities(SaltButton(monitor, d) for d in BUTTONS)


class SaltButton(SaltMonitorEntity, ButtonEntity):
    entity_description: SaltButtonDescription

    def __init__(self, monitor: SaltMonitor, description: SaltButtonDescription) -> None:
        super().__init__(monitor, description, "button")

    async def async_press(self) -> None:
        await self.entity_description.press_fn(self.monitor)
