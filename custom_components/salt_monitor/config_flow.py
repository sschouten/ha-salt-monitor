"""Config flow for Salt Monitor."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME, PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .const import (
    CONF_BAG_KG,
    CONF_BAG_PRICE,
    CONF_BRIDGE_LITERS,
    CONF_CAPACITY_KG,
    CONF_EMPTY_LEVEL,
    CONF_HEALTH_GRACE,
    CONF_LEVEL_ENTITY,
    CONF_MIN_DAYS,
    CONF_NOTIFY_BRIDGE,
    CONF_NOTIFY_EMPTY,
    CONF_NOTIFY_FORECAST,
    CONF_NOTIFY_HEALTH,
    CONF_NOTIFY_LOW,
    CONF_NOTIFY_MONTHLY,
    CONF_NOTIFY_REFILL,
    CONF_NOTIFY_TARGETS,
    CONF_PRESENCE_ENTITY,
    CONF_REFILL_CONFIRM,
    CONF_REFILL_JUMP,
    CONF_REMIND_DAYS,
    CONF_SMOOTHING,
    CONF_TODO_ENTITY,
    CONF_TODO_ITEM,
    CONF_WARN_DAYS,
    CONF_WATER_ENTITY,
    DEFAULT_NAME,
    DEFAULTS,
    DOMAIN,
)

OPTIONAL_ENTITIES = (CONF_WATER_ENTITY, CONF_PRESENCE_ENTITY, CONF_TODO_ENTITY)
SALT_WORDS = ("salt", "zout", "salz", "sel_")


def _box(min_value: float, max_value: float, step: float = 1, unit: str | None = None):
    config = selector.NumberSelectorConfig(
        min=min_value, max=max_value, step=step, mode=selector.NumberSelectorMode.BOX
    )
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _req(key: str, defaults: dict[str, Any]) -> vol.Required:
    return vol.Required(key, default=defaults.get(key, DEFAULTS.get(key)))


def _optional(key: str, defaults: dict[str, Any]) -> vol.Optional:
    return vol.Optional(key, description={"suggested_value": defaults.get(key) or None})


def _notify_options(hass: HomeAssistant) -> list[str]:
    """Everything Home Assistant can notify through.

    Notify entities and notify actions can be picked as they are. Other
    messaging actions need a target and show up as a hint to complete.
    """
    services = hass.services.async_services()
    options = set(hass.states.async_entity_ids("notify"))
    options |= {
        f"notify.{name}"
        for name in services.get("notify", {})
        if name not in ("send_message", "persistent_notification")
    }
    return sorted(options)


def _targets_selector(hass: HomeAssistant, current: list[str] | None) -> selector.SelectSelector:
    options = _notify_options(hass)
    for item in current or []:
        if item not in options:
            options.append(item)
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            multiple=True,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _suggest_level_entity(hass: HomeAssistant) -> str | None:
    """A percentage sensor that looks like a salt level, if there is one."""
    candidates = [
        state.entity_id
        for state in hass.states.async_all("sensor")
        if state.attributes.get("unit_of_measurement") == PERCENTAGE
        and not state.entity_id.startswith(f"sensor.{DOMAIN}_")
        and any(
            word in f"{state.entity_id} {state.name}".lower()
            for word in SALT_WORDS
        )
    ]
    # Prefer one that literally says level
    candidates.sort(key=lambda e: (0 if "level" in e or "niveau" in e else 1, e))
    return candidates[0] if candidates else None


def _options_schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required("notifications"): section(
                vol.Schema(
                    {
                        vol.Optional(
                            CONF_NOTIFY_TARGETS,
                            description={"suggested_value": d.get(CONF_NOTIFY_TARGETS) or []},
                        ): _targets_selector(hass, d.get(CONF_NOTIFY_TARGETS)),
                        _req(CONF_NOTIFY_FORECAST, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_LOW, d): selector.BooleanSelector(),
                        _req(CONF_REMIND_DAYS, d): _box(0, 30, 1, "d"),
                        _req(CONF_NOTIFY_EMPTY, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_REFILL, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_BRIDGE, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_HEALTH, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_MONTHLY, d): selector.BooleanSelector(),
                    }
                ),
                {"collapsed": False},
            ),
            vol.Required("salt"): section(
                vol.Schema(
                    {
                        _req(CONF_CAPACITY_KG, d): _box(0, 500, 1, "kg"),
                        _req(CONF_BAG_KG, d): _box(1, 100, 0.5, "kg"),
                        _req(CONF_BAG_PRICE, d): _box(0, 1000, 0.01),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required("extras"): section(
                vol.Schema(
                    {
                        _optional(CONF_WATER_ENTITY, d): selector.EntitySelector(
                            selector.EntitySelectorConfig(
                                domain="sensor", device_class=SensorDeviceClass.WATER
                            )
                        ),
                        _req(CONF_BRIDGE_LITERS, d): _box(0, 100000, 100, "L"),
                        _optional(CONF_PRESENCE_ENTITY, d): selector.EntitySelector(
                            selector.EntitySelectorConfig(
                                domain=[
                                    "person",
                                    "group",
                                    "zone",
                                    "binary_sensor",
                                    "input_boolean",
                                    "device_tracker",
                                ]
                            )
                        ),
                        _optional(CONF_TODO_ENTITY, d): selector.EntitySelector(
                            selector.EntitySelectorConfig(domain="todo")
                        ),
                        _optional(CONF_TODO_ITEM, d): selector.TextSelector(),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required("advanced"): section(
                vol.Schema(
                    {
                        _req(CONF_WARN_DAYS, d): _box(0, 60, 1, "d"),
                        _req(CONF_MIN_DAYS, d): _box(1, 30, 1, "d"),
                        _req(CONF_EMPTY_LEVEL, d): _box(0, 50, 1, "%"),
                        _req(CONF_REFILL_JUMP, d): _box(2, 100, 1, "%"),
                        _req(CONF_REFILL_CONFIRM, d): _box(0, 720, 5, "min"),
                        _req(CONF_SMOOTHING, d): _box(1, 15),
                        _req(CONF_HEALTH_GRACE, d): _box(5, 1440, 5, "min"),
                    }
                ),
                {"collapsed": True},
            ),
        }
    )


def _flatten(user_input: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in user_input.items():
        if isinstance(value, dict):
            flat.update(value)
        else:
            flat[key] = value
    for key in (*OPTIONAL_ENTITIES, CONF_TODO_ITEM):
        flat.setdefault(key, "")
    flat[CONF_NOTIFY_TARGETS] = [
        str(item).strip() for item in flat.get(CONF_NOTIFY_TARGETS) or [] if str(item).strip()
    ]
    return flat


def _invalid_targets(flat: dict[str, Any]) -> bool:
    """Every target must start with domain.action or be a notify entity."""
    return any("." not in item.split()[0] for item in flat[CONF_NOTIFY_TARGETS])


class SaltMonitorConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Salt Monitor."""

    VERSION = 2

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_LEVEL_ENTITY])
            self._abort_if_unique_id_configured()
            flat = {
                key: value
                for key, value in _flatten(user_input).items()
                if key in (CONF_NAME, CONF_LEVEL_ENTITY, CONF_NOTIFY_TARGETS)
            }
            if _invalid_targets(flat):
                errors[CONF_NOTIFY_TARGETS] = "invalid_target"
            else:
                return self.async_create_entry(
                    title=flat.get(CONF_NAME) or DEFAULT_NAME, data=flat
                )

        defaults = user_input or {}
        level = defaults.get(CONF_LEVEL_ENTITY) or _suggest_level_entity(self.hass)
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)):
                    selector.TextSelector(),
                vol.Required(CONF_LEVEL_ENTITY, description={"suggested_value": level}):
                    selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
                vol.Optional(
                    CONF_NOTIFY_TARGETS,
                    description={"suggested_value": defaults.get(CONF_NOTIFY_TARGETS) or []},
                ): _targets_selector(self.hass, defaults.get(CONF_NOTIFY_TARGETS)),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SaltMonitorOptionsFlow()


class SaltMonitorOptionsFlow(OptionsFlow):
    """Options for Salt Monitor."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            flat = _flatten(user_input)
            if _invalid_targets(flat):
                errors["base"] = "invalid_target"
            else:
                return self.async_create_entry(data=flat)

        defaults = {**DEFAULTS, **self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            defaults.update(_flatten(user_input))
        return self.async_show_form(
            step_id="init", data_schema=_options_schema(self.hass, defaults), errors=errors
        )
