"""Config flow for Salt Monitor."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import selector

from .const import (
    CONF_EMPTY_LEVEL,
    CONF_HEALTH_GRACE,
    CONF_HISTORY_DAYS,
    CONF_LEVEL_ENTITY,
    CONF_MIN_DAYS,
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_ACTION_2,
    CONF_NOTIFY_EMPTY,
    CONF_NOTIFY_FORECAST,
    CONF_NOTIFY_HEALTH,
    CONF_NOTIFY_LOW,
    CONF_NOTIFY_REFILL,
    CONF_NOTIFY_TARGET,
    CONF_NOTIFY_TARGET_2,
    CONF_REFILL_CONFIRM,
    CONF_REFILL_JUMP,
    CONF_REMIND_DAYS,
    CONF_SMOOTHING,
    CONF_WARN_DAYS,
    DEFAULT_NAME,
    DEFAULTS,
    DOMAIN,
)

TEXT_KEYS = (
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_TARGET,
    CONF_NOTIFY_ACTION_2,
    CONF_NOTIFY_TARGET_2,
)
ACTION_KEYS = (CONF_NOTIFY_ACTION, CONF_NOTIFY_ACTION_2)


def _box(min_value: float, max_value: float, step: float = 1, unit: str | None = None):
    config = selector.NumberSelectorConfig(
        min=min_value, max=max_value, step=step, mode=selector.NumberSelectorMode.BOX
    )
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _req(key: str, defaults: dict[str, Any]) -> vol.Required:
    return vol.Required(key, default=defaults.get(key, DEFAULTS.get(key)))


def _action_options(hass: HomeAssistant) -> list[str]:
    """Notification actions this Home Assistant knows about."""
    services = hass.services.async_services()
    actions = {f"notify.{name}" for name in services.get("notify", {})}
    # Messaging integrations such as WhatsApp or Telegram offer <domain>.send_message
    actions |= {
        f"{domain}.send_message"
        for domain, names in services.items()
        if "send_message" in names
    }
    return sorted(actions)


def _target_options(hass: HomeAssistant) -> list[str]:
    """Notify entities, the targets of notify.send_message."""
    return sorted(hass.states.async_entity_ids("notify"))


def _dropdown(options: list[str], current: Any) -> selector.SelectSelector:
    """Dropdown that still accepts a typed value (group ids, new services)."""
    if current and current not in options:
        options = [*options, current]
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _notify(hass: HomeAssistant, defaults: dict[str, Any]) -> dict:
    actions = _action_options(hass)
    targets = _target_options(hass)
    return {
        vol.Optional(key, description={"suggested_value": defaults.get(key) or None}):
            _dropdown(actions if key in ACTION_KEYS else targets, defaults.get(key))
        for key in TEXT_KEYS
    }


def _options_schema(hass: HomeAssistant, d: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required("notifications"): section(
                vol.Schema(
                    {
                        **_notify(hass, d),
                        _req(CONF_NOTIFY_FORECAST, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_LOW, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_EMPTY, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_REFILL, d): selector.BooleanSelector(),
                        _req(CONF_NOTIFY_HEALTH, d): selector.BooleanSelector(),
                        _req(CONF_REMIND_DAYS, d): _box(0, 30, 1, "d"),
                    }
                ),
                {"collapsed": False},
            ),
            vol.Required("forecast"): section(
                vol.Schema(
                    {
                        _req(CONF_MIN_DAYS, d): _box(1, 30, 1, "d"),
                        _req(CONF_HISTORY_DAYS, d): _box(7, 365, 1, "d"),
                        _req(CONF_WARN_DAYS, d): _box(0, 60, 1, "d"),
                        _req(CONF_EMPTY_LEVEL, d): _box(0, 50, 1, "%"),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required("refill"): section(
                vol.Schema(
                    {
                        _req(CONF_REFILL_JUMP, d): _box(2, 100, 1, "%"),
                        _req(CONF_REFILL_CONFIRM, d): _box(0, 720, 5, "min"),
                        _req(CONF_SMOOTHING, d): _box(1, 15),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required("health"): section(
                vol.Schema({_req(CONF_HEALTH_GRACE, d): _box(5, 1440, 5, "min")}),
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
    for key in TEXT_KEYS:
        flat.setdefault(key, "")
    return flat


def _invalid_action(flat: dict[str, Any]) -> str | None:
    for key in ACTION_KEYS:
        action = (flat.get(key) or "").strip()
        if action and "." not in action:
            return key
    return None


class SaltMonitorConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Salt Monitor."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_LEVEL_ENTITY])
            self._abort_if_unique_id_configured()
            flat = _flatten(user_input)
            bad = _invalid_action(flat)
            if bad:
                errors[bad] = "invalid_action"
            else:
                return self.async_create_entry(
                    title=flat.get(CONF_NAME) or DEFAULT_NAME, data=flat
                )

        defaults = user_input or {}
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, DEFAULT_NAME)):
                    selector.TextSelector(),
                vol.Required(
                    CONF_LEVEL_ENTITY,
                    description={"suggested_value": defaults.get(CONF_LEVEL_ENTITY)},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
                **_notify(self.hass, defaults),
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
            if _invalid_action(flat):
                errors["base"] = "invalid_action"
            else:
                return self.async_create_entry(data=flat)

        defaults = {**DEFAULTS, **self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            defaults.update(_flatten(user_input))
        return self.async_show_form(
            step_id="init", data_schema=_options_schema(self.hass, defaults), errors=errors
        )
