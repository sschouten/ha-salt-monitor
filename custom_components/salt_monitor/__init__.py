"""Salt Monitor: salt level forecast and refill tracking for water softeners."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_ACTION_2,
    CONF_NOTIFY_EVENTS,
    CONF_NOTIFY_TARGET,
    CONF_NOTIFY_TARGET_2,
    CONF_NOTIFY_TARGETS,
    DOMAIN,
    OLD_NOTIFY_SWITCHES,
)
from .monitor import SaltMonitor

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_FILE = "salt-monitor-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILE}"

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.BUTTON,
]

type SaltMonitorConfigEntry = ConfigEntry[SaltMonitor]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the bundled dashboard card and load it in every dashboard."""
    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                CARD_URL,
                str(Path(__file__).parent / "frontend" / CARD_FILE),
                cache_headers=False,
            )
        ]
    )
    # The version in the URL makes browsers fetch the card again after an update.
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    return True


def _migrate_targets(data: dict) -> dict:
    """Version 1 had two action/target pairs; version 2 has one list."""
    data = dict(data)
    targets: list[str] = list(data.get(CONF_NOTIFY_TARGETS) or [])
    for action_key, target_key in (
        (CONF_NOTIFY_ACTION, CONF_NOTIFY_TARGET),
        (CONF_NOTIFY_ACTION_2, CONF_NOTIFY_TARGET_2),
    ):
        action = (data.pop(action_key, "") or "").strip()
        target = (data.pop(target_key, "") or "").strip()
        if not action:
            continue
        if action == "notify.send_message":
            item = target  # the notify entity itself
        else:
            item = f"{action} {target}".strip()
        if item and item not in targets:
            targets.append(item)
    if targets or CONF_NOTIFY_TARGETS in data:
        data[CONF_NOTIFY_TARGETS] = targets
    return data


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate old config entries."""
    if entry.version == 1:
        old_keys = (CONF_NOTIFY_ACTION, CONF_NOTIFY_ACTION_2)
        data = _migrate_targets(entry.data)
        options = dict(entry.options)
        if any(key in options for key in old_keys):
            # Options overrule data, also when the action was emptied there.
            options = _migrate_targets(options)
            options.setdefault(CONF_NOTIFY_TARGETS, [])
        hass.config_entries.async_update_entry(entry, data=data, options=options, version=2)

    if entry.version == 2:
        # Seven notification switches became one list of wanted notifications.
        merged = {**entry.data, **entry.options}
        events = [kind for kind, key in OLD_NOTIFY_SWITCHES.items() if merged.get(key, True)]
        data = {k: v for k, v in entry.data.items() if k not in OLD_NOTIFY_SWITCHES.values()}
        options = {
            k: v for k, v in entry.options.items() if k not in OLD_NOTIFY_SWITCHES.values()
        }
        options[CONF_NOTIFY_EVENTS] = events
        hass.config_entries.async_update_entry(entry, data=data, options=options, version=3)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SaltMonitorConfigEntry) -> bool:
    """Set up Salt Monitor from a config entry."""
    monitor = SaltMonitor(hass, entry)
    await monitor.async_start()
    entry.runtime_data = monitor
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SaltMonitorConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_stop()
    return unloaded


async def _async_update_listener(hass: HomeAssistant, entry: SaltMonitorConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
