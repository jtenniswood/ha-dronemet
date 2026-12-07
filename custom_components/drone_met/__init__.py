"""DroneMet integration setup."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.typing import ConfigType

from .const import DERIVED_UPDATE_INTERVAL, LOCAL_ENTITY_OPTIONS, PLATFORMS
from .coordinator import DroneMetCoordinator


@dataclass(slots=True)
class DroneMetRuntimeData:
    """Runtime data attached to a config entry."""

    coordinator: DroneMetCoordinator


DroneMetConfigEntry = ConfigEntry[DroneMetRuntimeData]


async def async_setup(hass: HomeAssistant, _config: ConfigType) -> bool:
    """Serve the dashboard card bundled with the integration."""
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/drone_met/dronemet-card.js",
                str(Path(__file__).parent / "frontend" / "dronemet-card.js"),
                cache_headers=False,
            )
        ]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: DroneMetConfigEntry) -> bool:
    """Set up DroneMet from a config entry."""
    config = {**entry.data, **entry.options}
    coordinator = DroneMetCoordinator(hass, config)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = DroneMetRuntimeData(coordinator=coordinator)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    tracked_entities = {
        entity_id
        for key in LOCAL_ENTITY_OPTIONS
        if isinstance((entity_id := config.get(key)), str) and entity_id
    }

    if tracked_entities:

        @callback
        def _handle_local_update(event: Event) -> None:
            hass.async_create_task(coordinator.async_refresh_derived_data())

        entry.async_on_unload(
            async_track_state_change_event(hass, tracked_entities, _handle_local_update)
        )

    async def _handle_derived_update(now: datetime) -> None:
        await coordinator.async_refresh_derived_data()

    entry.async_on_unload(
        async_track_time_interval(hass, _handle_derived_update, DERIVED_UPDATE_INTERVAL)
    )
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: DroneMetConfigEntry
) -> None:
    """Reload after configuration options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: DroneMetConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
