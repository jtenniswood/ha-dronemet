"""Config and options flows for DroneMet."""

from __future__ import annotations

from typing import Any, Literal

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    AIRCRAFT_LIMIT_OPTIONS,
    CONF_CLOUD_CLEARANCE_REQUIRED,
    CONF_CUSTOM_DRONE_NAME,
    CONF_DAYLIGHT_REQUIRED,
    CONF_DRONE_MODEL,
    CONF_KP_REQUIRED,
    CONF_LATITUDE,
    CONF_LOCAL_CLOUD_BASE_ENTITY,
    CONF_LOCAL_CLOUD_COVER_ENTITY,
    CONF_LOCAL_GUST_ENTITY,
    CONF_LOCAL_ILLUMINANCE_ENTITY,
    CONF_LOCAL_LOW_CLOUD_COVER_ENTITY,
    CONF_LOCAL_PRECIPITATION_ENTITY,
    CONF_LOCAL_PRECIPITATION_PROBABILITY_ENTITY,
    CONF_LOCAL_SATELLITE_ENTITY,
    CONF_LOCAL_TEMPERATURE_ENTITY,
    CONF_LOCAL_VISIBILITY_ENTITY,
    CONF_LOCAL_WIND_ENTITY,
    CONF_LOCATION_NAME,
    CONF_LONGITUDE,
    CONF_SATELLITES_REQUIRED,
    CONF_WEATHER_ENTITY,
    CONF_WEATHER_PROVIDER,
    DEFAULT_CLOUD_CLEARANCE_REQUIRED,
    DEFAULT_DAYLIGHT_REQUIRED,
    DEFAULT_KP_REQUIRED,
    DEFAULT_PROVIDER,
    DEFAULT_SATELLITES_REQUIRED,
    DOMAIN,
    LIMIT_OPTIONS,
    WEATHER_PROVIDERS,
)
from .models import (
    DEFAULT_DRONE_MODEL,
    DRONE_CUSTOM,
    DRONE_PROFILES,
    get_profile,
    get_thresholds,
    thresholds_as_options,
    validate_thresholds,
)

USE_PRESET_LIMITS = "use_preset_limits"


def _number_box(
    minimum: float,
    maximum: float,
    step: float | Literal["any"] = 0.1,
) -> Any:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _core_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the location, profile and provider schema."""
    return vol.Schema(
        {
            vol.Required(
                CONF_LOCATION_NAME,
                default=defaults.get(CONF_LOCATION_NAME, "Home"),
            ): vol.All(str, vol.Length(min=1, max=64)),
            vol.Required(
                CONF_LATITUDE,
                default=defaults[CONF_LATITUDE],
            ): _number_box(-90, 90, "any"),
            vol.Required(
                CONF_LONGITUDE,
                default=defaults[CONF_LONGITUDE],
            ): _number_box(-180, 180, "any"),
            vol.Required(
                CONF_DRONE_MODEL,
                default=defaults.get(CONF_DRONE_MODEL, DEFAULT_DRONE_MODEL),
            ): vol.In({key: profile.name for key, profile in DRONE_PROFILES.items()}),
            vol.Required(
                CONF_WEATHER_PROVIDER,
                default=defaults.get(CONF_WEATHER_PROVIDER, DEFAULT_PROVIDER),
            ): vol.In(WEATHER_PROVIDERS),
        }
    )


def _limits_schema(
    defaults: dict[str, float], *, custom_name: str | None = None
) -> vol.Schema:
    """Build editable operational limits."""
    fields: dict[Any, Any] = {}
    if custom_name is not None:
        fields[vol.Required(CONF_CUSTOM_DRONE_NAME, default=custom_name)] = vol.All(
            str, vol.Length(min=1, max=64)
        )

    validators = {
        "wind_good_max": _number_box(0, 30),
        "wind_hard_max": _number_box(0, 30),
        "gust_good_max": _number_box(0, 40),
        "gust_hard_max": _number_box(0, 40),
        "temperature_good_min": _number_box(-40, 60),
        "temperature_good_max": _number_box(-40, 60),
        "temperature_hard_min": _number_box(-40, 60),
        "temperature_hard_max": _number_box(-40, 60),
        "visibility_good_min": _number_box(0, 100),
        "visibility_hard_min": _number_box(0, 100),
        "precipitation_probability_good_max": _number_box(0, 100, 1),
        "precipitation_probability_caution_max": _number_box(0, 100, 1),
        "daylight_good_lux": _number_box(0, 150_000, 10),
        "daylight_caution_lux": _number_box(0, 150_000, 10),
        "kp_caution_min": _number_box(0, 9),
        "kp_bad_min": _number_box(0, 9),
        "satellites_good_min": _number_box(0, 100, 1),
        "satellites_caution_min": _number_box(0, 100, 1),
        "flight_altitude_max": _number_box(1, 500, 1),
        "cloud_clearance_buffer": _number_box(0, 1000, 1),
    }
    for option_key in LIMIT_OPTIONS:
        fields[vol.Required(option_key, default=defaults[option_key])] = validators[
            option_key
        ]
    return vol.Schema(fields)


def _suggested_optional(key: str, current: dict[str, Any]) -> vol.Optional:
    value = current.get(key)
    if value:
        return vol.Optional(key, description={"suggested_value": value})
    return vol.Optional(key)


def _local_inputs_schema(current: dict[str, Any]) -> vol.Schema:
    """Build local-entity precedence and policy options."""
    sensor = selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
    fields: dict[Any, Any] = {
        _suggested_optional(CONF_WEATHER_ENTITY, current): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="weather")
        ),
        _suggested_optional(CONF_LOCAL_WIND_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_GUST_ENTITY, current): sensor,
        _suggested_optional(
            CONF_LOCAL_PRECIPITATION_ENTITY, current
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["binary_sensor", "sensor"])
        ),
        _suggested_optional(
            CONF_LOCAL_PRECIPITATION_PROBABILITY_ENTITY, current
        ): sensor,
        _suggested_optional(CONF_LOCAL_TEMPERATURE_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_VISIBILITY_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_CLOUD_COVER_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_LOW_CLOUD_COVER_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_CLOUD_BASE_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_ILLUMINANCE_ENTITY, current): sensor,
        _suggested_optional(CONF_LOCAL_SATELLITE_ENTITY, current): sensor,
        vol.Required(
            CONF_DAYLIGHT_REQUIRED,
            default=current.get(CONF_DAYLIGHT_REQUIRED, DEFAULT_DAYLIGHT_REQUIRED),
        ): bool,
        vol.Required(
            CONF_KP_REQUIRED,
            default=current.get(CONF_KP_REQUIRED, DEFAULT_KP_REQUIRED),
        ): bool,
        vol.Required(
            CONF_SATELLITES_REQUIRED,
            default=current.get(CONF_SATELLITES_REQUIRED, DEFAULT_SATELLITES_REQUIRED),
        ): bool,
        vol.Required(
            CONF_CLOUD_CLEARANCE_REQUIRED,
            default=current.get(
                CONF_CLOUD_CLEARANCE_REQUIRED, DEFAULT_CLOUD_CLEARANCE_REQUIRED
            ),
        ): bool,
    }
    if current.get(CONF_DRONE_MODEL) == DRONE_CUSTOM:
        fields[
            vol.Required(
                CONF_CUSTOM_DRONE_NAME,
                default=current.get(CONF_CUSTOM_DRONE_NAME, "Custom drone"),
            )
        ] = vol.All(str, vol.Length(min=1, max=64))
    return vol.Schema(fields)


def _clean_optional_values(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value not in (None, "")}


class DroneMetConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle setup and location/profile reconfiguration."""

    VERSION = 1

    def __init__(self) -> None:
        self._pending_data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Set up a flight-condition location."""
        defaults = {
            CONF_LATITUDE: self.hass.config.latitude,
            CONF_LONGITUDE: self.hass.config.longitude,
        }
        if user_input is not None:
            self._pending_data = user_input
            if user_input[CONF_DRONE_MODEL] == DRONE_CUSTOM:
                return await self.async_step_custom_limits()
            return self.async_create_entry(
                title=user_input[CONF_LOCATION_NAME], data=user_input
            )

        return self.async_show_form(step_id="user", data_schema=_core_schema(defaults))

    async def async_step_custom_limits(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Collect a custom profile name and starting limits."""
        errors: dict[str, str] = {}
        defaults = thresholds_as_options(get_thresholds(self._pending_data))
        if user_input is not None:
            candidate = {**self._pending_data, **user_input}
            if validate_thresholds(get_thresholds(candidate)):
                return self.async_create_entry(
                    title=candidate[CONF_LOCATION_NAME], data=candidate
                )
            errors["base"] = "invalid_limits"
            defaults.update(user_input)

        return self.async_show_form(
            step_id="custom_limits",
            data_schema=_limits_schema(
                defaults,
                custom_name=(
                    user_input.get(CONF_CUSTOM_DRONE_NAME, "Custom drone")
                    if user_input is not None
                    else self._pending_data.get(CONF_CUSTOM_DRONE_NAME, "Custom drone")
                ),
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Reconfigure location, profile or cloud provider."""
        entry = self._get_reconfigure_entry()
        current = {**entry.data, **entry.options}
        if user_input is not None:
            data = {**entry.data, **user_input}
            use_preset_limits = data.pop(USE_PRESET_LIMITS, True)
            options = dict(entry.options)
            if (
                use_preset_limits
                and data[CONF_DRONE_MODEL] != DRONE_CUSTOM
                and data[CONF_DRONE_MODEL] != get_profile(current).key
            ):
                # The options form saves all displayed limits, including defaults.
                # Clear old aircraft values from both possible storage locations.
                for key in AIRCRAFT_LIMIT_OPTIONS:
                    data.pop(key, None)
                    options.pop(key, None)
            if update_and_abort := getattr(self, "async_update_and_abort", None):
                return update_and_abort(entry, data=data, options=options)
            return self.async_update_reload_and_abort(entry, data=data, options=options)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_core_schema(current).extend(
                {vol.Required(USE_PRESET_LIMITS, default=True): bool}
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> DroneMetOptionsFlow:
        """Return the options flow."""
        return DroneMetOptionsFlow()


class DroneMetOptionsFlow(config_entries.OptionsFlow):
    """Configure local sources, policy and operating limits."""

    def __init__(self) -> None:
        self._pending_options: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Collect local entities and required-condition policy."""
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            self._pending_options = _clean_optional_values(user_input)
            return await self.async_step_limits()

        return self.async_show_form(
            step_id="init", data_schema=_local_inputs_schema(current)
        )

    async def async_step_limits(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Collect and validate operating limits."""
        current = {**self.config_entry.data, **self.config_entry.options}
        defaults = thresholds_as_options(get_thresholds(current))
        errors: dict[str, str] = {}
        if user_input is not None:
            candidate = {
                **self.config_entry.data,
                **self._pending_options,
                **user_input,
            }
            if validate_thresholds(get_thresholds(candidate)):
                return self.async_create_entry(
                    title="",
                    data={**self._pending_options, **user_input},
                )
            errors["base"] = "invalid_limits"
            defaults.update(user_input)

        return self.async_show_form(
            step_id="limits",
            data_schema=_limits_schema(defaults),
            errors=errors,
        )
