"""Diagnostics support for DroneMet."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant

from . import DroneMetConfigEntry
from .const import REDACT_CONFIG_KEYS


def _serializable(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _serializable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serializable(item) for item in value]
    return value


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DroneMetConfigEntry
) -> dict[str, Any]:
    """Return privacy-conscious diagnostics for one config entry."""
    config = {**entry.data, **entry.options}
    redacted_config = {
        key: "REDACTED" if key in REDACT_CONFIG_KEYS else value
        for key, value in config.items()
    }
    data = asdict(entry.runtime_data.coordinator.data)
    data["sources"] = {
        field: "local Home Assistant entity"
        if isinstance(source, str)
        and source.split(".", maxsplit=1)[0] in {"binary_sensor", "sensor", "weather"}
        else source
        for field, source in data["sources"].items()
    }
    return {
        "config_entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "config": redacted_config,
        },
        "data": _serializable(data),
    }
