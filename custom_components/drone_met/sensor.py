"""Sensor platform for DroneMet."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.unit_conversion import SpeedConverter

from . import DroneMetConfigEntry
from .const import (
    CONDITION_CLOUD_CLEARANCE,
    CONDITION_DAYLIGHT,
    CONDITION_GUSTS,
    CONDITION_KP,
    CONDITION_PRECIPITATION,
    CONDITION_SATELLITES,
    CONDITION_TEMPERATURE,
    CONDITION_VISIBILITY,
    CONDITION_WIND,
    CONF_CLOUD_CLEARANCE_REQUIRED,
    CONF_DAYLIGHT_REQUIRED,
    CONF_KP_REQUIRED,
    CONF_LOCAL_CLOUD_BASE_ENTITY,
    CONF_LOCAL_SATELLITE_ENTITY,
    CONF_SATELLITES_REQUIRED,
    CONF_WEATHER_ENTITY,
    CONF_WEATHER_PROVIDER,
    CORE_CONDITIONS,
    DEFAULT_CLOUD_CLEARANCE_REQUIRED,
    DEFAULT_DAYLIGHT_REQUIRED,
    DEFAULT_KP_REQUIRED,
    DEFAULT_PROVIDER,
    DEFAULT_SATELLITES_REQUIRED,
    PROVIDER_DMI,
    PROVIDER_NONE,
    SCORE_GOOD,
    SCORE_OPTIONS,
    SCORE_UNKNOWN,
)
from .entity import DroneMetEntity
from .models import FlightData, get_thresholds


@dataclass(frozen=True, kw_only=True)
class ConditionSensorDescription(SensorEntityDescription):
    """Description of a scored flight condition."""

    condition_key: str
    raw_field: str


CONDITION_DESCRIPTIONS = (
    ConditionSensorDescription(
        key="condition_wind",
        translation_key="condition_wind",
        icon="mdi:weather-windy",
        condition_key=CONDITION_WIND,
        raw_field="wind_speed",
    ),
    ConditionSensorDescription(
        key="condition_gusts",
        translation_key="condition_gusts",
        icon="mdi:weather-windy-variant",
        condition_key=CONDITION_GUSTS,
        raw_field="gust_speed",
    ),
    ConditionSensorDescription(
        key="condition_precipitation",
        translation_key="condition_precipitation",
        icon="mdi:weather-pouring",
        condition_key=CONDITION_PRECIPITATION,
        raw_field="precipitation_probability",
    ),
    ConditionSensorDescription(
        key="condition_temperature",
        translation_key="condition_temperature",
        icon="mdi:thermometer",
        condition_key=CONDITION_TEMPERATURE,
        raw_field="temperature",
    ),
    ConditionSensorDescription(
        key="condition_visibility",
        translation_key="condition_visibility",
        icon="mdi:eye",
        condition_key=CONDITION_VISIBILITY,
        raw_field="visibility",
    ),
    ConditionSensorDescription(
        key="condition_daylight",
        translation_key="condition_daylight",
        icon="mdi:weather-sunset",
        condition_key=CONDITION_DAYLIGHT,
        raw_field="illuminance",
    ),
    ConditionSensorDescription(
        key="condition_kp",
        translation_key="condition_kp",
        icon="mdi:magnet",
        condition_key=CONDITION_KP,
        raw_field="kp_index",
    ),
    ConditionSensorDescription(
        key="condition_cloud_clearance",
        translation_key="condition_cloud_clearance",
        icon="mdi:cloud-arrow-down-outline",
        condition_key=CONDITION_CLOUD_CLEARANCE,
        raw_field="cloud_base",
    ),
    ConditionSensorDescription(
        key="condition_satellites",
        translation_key="condition_satellites",
        icon="mdi:satellite-variant",
        condition_key=CONDITION_SATELLITES,
        raw_field="satellite_count",
    ),
)


@dataclass(frozen=True, kw_only=True)
class RawSensorDescription(SensorEntityDescription):
    """Description of a raw flight input."""

    value_fn: Callable[[FlightData], Any]
    source_key: str | None = None


RAW_DESCRIPTIONS = (
    RawSensorDescription(
        key="wind_speed",
        translation_key="wind_speed",
        icon="mdi:weather-windy",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.wind_speed,
        source_key="wind_speed",
    ),
    RawSensorDescription(
        key="gust_speed",
        translation_key="gust_speed",
        icon="mdi:weather-windy-variant",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.gust_speed,
        source_key="gust_speed",
    ),
    RawSensorDescription(
        key="wind_direction",
        translation_key="wind_direction",
        icon="mdi:compass-rose",
        device_class=SensorDeviceClass.WIND_DIRECTION,
        native_unit_of_measurement=DEGREE,
        state_class=SensorStateClass.MEASUREMENT_ANGLE,
        suggested_display_precision=0,
        value_fn=lambda data: data.wind_direction,
        source_key="wind_direction",
    ),
    RawSensorDescription(
        key="temperature",
        translation_key="temperature",
        icon="mdi:thermometer",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.temperature,
        source_key="temperature",
    ),
    RawSensorDescription(
        key="precipitation_probability",
        translation_key="precipitation_probability",
        icon="mdi:weather-pouring",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.precipitation_probability,
        source_key="precipitation_probability",
    ),
    RawSensorDescription(
        key="precipitation_amount",
        translation_key="precipitation_amount",
        icon="mdi:water",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda data: data.precipitation_amount,
        source_key="precipitation_amount",
    ),
    RawSensorDescription(
        key="visibility",
        translation_key="visibility",
        icon="mdi:eye",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.visibility,
        source_key="visibility",
    ),
    RawSensorDescription(
        key="illuminance",
        translation_key="illuminance",
        icon="mdi:brightness-5",
        device_class=SensorDeviceClass.ILLUMINANCE,
        native_unit_of_measurement="lx",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.illuminance,
        source_key="illuminance",
    ),
    RawSensorDescription(
        key="solar_elevation",
        translation_key="solar_elevation",
        icon="mdi:weather-sunset-up",
        native_unit_of_measurement=DEGREE,
        state_class=SensorStateClass.MEASUREMENT_ANGLE,
        suggested_display_precision=1,
        value_fn=lambda data: data.solar_elevation,
        source_key="solar_elevation",
    ),
    RawSensorDescription(
        key="cloud_cover",
        translation_key="cloud_cover",
        icon="mdi:weather-cloudy",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.cloud_cover,
        source_key="cloud_cover",
    ),
    RawSensorDescription(
        key="low_cloud_cover",
        translation_key="low_cloud_cover",
        icon="mdi:weather-fog",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.low_cloud_cover,
        source_key="low_cloud_cover",
    ),
    RawSensorDescription(
        key="fog_cover",
        translation_key="fog_cover",
        icon="mdi:weather-fog",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.fog_cover,
        source_key="fog_cover",
    ),
    RawSensorDescription(
        key="cloud_base",
        translation_key="cloud_base",
        icon="mdi:cloud-arrow-down-outline",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.cloud_base,
        source_key="cloud_base",
    ),
    RawSensorDescription(
        key="kp_index",
        translation_key="kp_index",
        icon="mdi:magnet",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.kp_index,
        source_key="kp_index",
    ),
    RawSensorDescription(
        key="satellite_count",
        translation_key="satellite_count",
        icon="mdi:satellite-variant",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.satellite_count,
        source_key="satellite_count",
    ),
    RawSensorDescription(
        key="last_update",
        translation_key="last_update",
        icon="mdi:clock-check-outline",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.retrieved_at,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DroneMetConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DroneMet sensors."""
    coordinator = entry.runtime_data.coordinator
    satellite_enabled = bool(
        coordinator.config.get(CONF_LOCAL_SATELLITE_ENTITY)
        or coordinator.config.get(CONF_SATELLITES_REQUIRED, DEFAULT_SATELLITES_REQUIRED)
    )
    cloud_clearance_enabled = bool(
        coordinator.config.get(CONF_LOCAL_CLOUD_BASE_ENTITY)
        or coordinator.config.get(
            CONF_CLOUD_CLEARANCE_REQUIRED, DEFAULT_CLOUD_CLEARANCE_REQUIRED
        )
        or coordinator.config.get(CONF_WEATHER_PROVIDER) == PROVIDER_DMI
    )

    entities: list[SensorEntity] = [
        FlightConditionsSensor(coordinator, entry),
        *(
            ConditionSensor(coordinator, entry, description)
            for description in CONDITION_DESCRIPTIONS
            if description.condition_key != CONDITION_SATELLITES or satellite_enabled
            if description.condition_key != CONDITION_CLOUD_CLEARANCE
            or cloud_clearance_enabled
        ),
        *(
            RawSensor(coordinator, entry, description)
            for description in RAW_DESCRIPTIONS
            if description.key != "satellite_count" or satellite_enabled
            if description.key != "cloud_base" or cloud_clearance_enabled
        ),
    ]
    if (
        coordinator.config.get(CONF_WEATHER_ENTITY)
        or coordinator.config.get(CONF_WEATHER_PROVIDER, DEFAULT_PROVIDER)
        != PROVIDER_NONE
    ):
        entities.append(FlightForecastSensor(coordinator, entry))
    async_add_entities(entities)


class FlightConditionsSensor(DroneMetEntity, SensorEntity):
    """Overall weather and environment condition."""

    _attr_translation_key = "flight_conditions"
    _attr_icon = "mdi:drone"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(SCORE_OPTIONS)

    def __init__(self, coordinator, entry: DroneMetConfigEntry) -> None:
        super().__init__(coordinator, entry, "flight_conditions")

    @property
    def native_value(self) -> str | None:
        value = self.coordinator.data.overall
        return None if value == SCORE_UNKNOWN else value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        issues = {key: value for key, value in data.scores.items() if value != "good"}
        return {
            "issues": issues,
            "weather_condition": data.weather_condition,
            "provider_observed_at": data.provider_observed_at,
            "retrieved_at": data.retrieved_at,
            "data_errors": data.errors or None,
        }


class FlightForecastSensor(DroneMetEntity, SensorEntity):
    """Count forecast hours with good flight weather and expose hourly scores."""

    _attr_translation_key = "flight_forecast"
    _attr_icon = "mdi:calendar-clock"
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _unrecorded_attributes = frozenset({"hourly"})

    def __init__(self, coordinator, entry: DroneMetConfigEntry) -> None:
        super().__init__(coordinator, entry, "flight_forecast")

    @property
    def native_value(self) -> int | None:
        forecast = self.coordinator.data.forecast
        if not forecast:
            return None
        return sum(hour.condition == SCORE_GOOD for hour in forecast)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        forecast = self.coordinator.data.forecast
        units = self.hass.config.units
        native_unit = UnitOfSpeed.METERS_PER_SECOND
        display_unit = (
            units.get_converted_unit(SensorDeviceClass.WIND_SPEED, native_unit)
            or units.wind_speed_unit
        )
        display_speed = SpeedConverter.converter_factory_allow_none(
            native_unit, display_unit
        )
        return {
            "retrieved_at": self.coordinator.data.retrieved_at,
            "wind_speed_unit": display_unit,
            "next_good_hour": next(
                (
                    hour.start.isoformat()
                    for hour in forecast
                    if hour.condition == SCORE_GOOD
                ),
                None,
            ),
            "hourly": [
                {
                    "start": hour.start.isoformat(),
                    "condition": hour.condition,
                    "issues": dict(hour.issues),
                    "weather_condition": hour.weather_condition,
                    "is_daytime": hour.is_daytime,
                    "wind_speed": display_speed(hour.wind_speed),
                    "gust_speed": display_speed(hour.gust_speed),
                    "precipitation_probability": hour.precipitation_probability,
                }
                for hour in forecast
            ],
        }


class ConditionSensor(DroneMetEntity, SensorEntity):
    """One scored operating condition."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(SCORE_OPTIONS)

    entity_description: ConditionSensorDescription

    def __init__(
        self,
        coordinator,
        entry: DroneMetConfigEntry,
        description: ConditionSensorDescription,
    ) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | None:
        score = self.coordinator.data.scores.get(
            self.entity_description.condition_key, SCORE_UNKNOWN
        )
        return None if score == SCORE_UNKNOWN else score

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        description = self.entity_description
        attributes: dict[str, Any] = {
            "raw_value": getattr(data, description.raw_field),
            "source": data.sources.get(description.raw_field),
            "source_updated_at": data.source_updated_at.get(description.raw_field),
            "required": self._is_required(description.condition_key),
        }
        if description.condition_key == CONDITION_DAYLIGHT:
            attributes.update(
                {
                    "solar_elevation": data.solar_elevation,
                    "estimated": data.illuminance_estimated,
                }
            )
        if description.condition_key == CONDITION_PRECIPITATION:
            attributes.update(
                {
                    "precipitation_active": data.precipitation_active,
                    "precipitation_amount_mm": data.precipitation_amount,
                    "active_source": data.sources.get("precipitation_active"),
                    "active_source_updated_at": data.source_updated_at.get(
                        "precipitation_active"
                    ),
                    "amount_source": data.sources.get("precipitation_amount"),
                    "amount_source_updated_at": data.source_updated_at.get(
                        "precipitation_amount"
                    ),
                    "probability_source": data.sources.get("precipitation_probability"),
                    "probability_source_updated_at": data.source_updated_at.get(
                        "precipitation_probability"
                    ),
                }
            )
        if description.condition_key == CONDITION_WIND:
            attributes["wind_by_height_ms"] = data.wind_speed_levels
        if description.condition_key == CONDITION_CLOUD_CLEARANCE:
            attributes.update(
                {
                    "low_cloud_cover": data.low_cloud_cover,
                    "clear_sky_inferred": (
                        data.cloud_base is None and data.low_cloud_cover == 0
                    ),
                }
            )
            if attributes["source"] is None and data.low_cloud_cover == 0:
                attributes["source"] = data.sources.get("low_cloud_cover")
                attributes["source_updated_at"] = data.source_updated_at.get(
                    "low_cloud_cover"
                )
        attributes["thresholds"] = self._condition_thresholds(description.condition_key)
        return attributes

    def _is_required(self, condition_key: str) -> bool:
        config = self.coordinator.config
        if condition_key in CORE_CONDITIONS:
            if condition_key == CONDITION_DAYLIGHT:
                return config.get(CONF_DAYLIGHT_REQUIRED, DEFAULT_DAYLIGHT_REQUIRED)
            return True
        if condition_key == CONDITION_KP:
            return config.get(CONF_KP_REQUIRED, DEFAULT_KP_REQUIRED)
        if condition_key == CONDITION_SATELLITES:
            return config.get(CONF_SATELLITES_REQUIRED, DEFAULT_SATELLITES_REQUIRED)
        if condition_key == CONDITION_CLOUD_CLEARANCE:
            return config.get(
                CONF_CLOUD_CLEARANCE_REQUIRED, DEFAULT_CLOUD_CLEARANCE_REQUIRED
            )
        return False

    def _condition_thresholds(self, condition_key: str) -> dict[str, float]:
        thresholds = get_thresholds(self.coordinator.config)
        mapping = {
            CONDITION_WIND: {
                "good_max": thresholds.wind_good_max,
                "hard_max": thresholds.wind_hard_max,
            },
            CONDITION_GUSTS: {
                "good_max": thresholds.gust_good_max,
                "hard_max": thresholds.gust_hard_max,
            },
            CONDITION_TEMPERATURE: {
                "good_min": thresholds.temperature_good_min,
                "good_max": thresholds.temperature_good_max,
                "hard_min": thresholds.temperature_hard_min,
                "hard_max": thresholds.temperature_hard_max,
            },
            CONDITION_VISIBILITY: {
                "good_min": thresholds.visibility_good_min,
                "hard_min": thresholds.visibility_hard_min,
            },
            CONDITION_PRECIPITATION: {
                "probability_good_max": (thresholds.precipitation_probability_good_max),
                "probability_caution_max": (
                    thresholds.precipitation_probability_caution_max
                ),
            },
            CONDITION_DAYLIGHT: {
                "good_lux": thresholds.daylight_good_lux,
                "caution_lux": thresholds.daylight_caution_lux,
            },
            CONDITION_KP: {
                "caution_min": thresholds.kp_caution_min,
                "bad_min": thresholds.kp_bad_min,
            },
            CONDITION_SATELLITES: {
                "good_min": thresholds.satellites_good_min,
                "caution_min": thresholds.satellites_caution_min,
            },
            CONDITION_CLOUD_CLEARANCE: {
                "flight_altitude_max_m": thresholds.flight_altitude_max,
                "caution_buffer_m": thresholds.cloud_clearance_buffer,
            },
        }
        return mapping.get(condition_key, {})


class RawSensor(DroneMetEntity, SensorEntity):
    """Raw merged local/provider input."""

    entity_description: RawSensorDescription

    def __init__(
        self,
        coordinator,
        entry: DroneMetConfigEntry,
        description: RawSensorDescription,
    ) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | datetime | None:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        source_key = self.entity_description.source_key
        if source_key is None:
            return {}
        attributes: dict[str, Any] = {
            "source": self.coordinator.data.sources.get(source_key),
            "source_updated_at": self.coordinator.data.source_updated_at.get(
                source_key
            ),
        }
        if self.entity_description.key == "wind_speed":
            attributes["wind_by_height_ms"] = self.coordinator.data.wind_speed_levels
        if self.entity_description.key == "illuminance":
            attributes["estimated"] = self.coordinator.data.illuminance_estimated
        return attributes
